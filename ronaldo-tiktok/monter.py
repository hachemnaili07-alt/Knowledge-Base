#!/usr/bin/env python3
"""
Monte une vidéo TikTok « histoire racontée » à partir d'un petit script texte :

  - voix off (Piper, en local) ;
  - un fond par scène : tes images / extraits vidéo (dossier --medias), sinon
    un dégradé animé aux couleurs choisies ;
  - un gros « chiffre choc » animé par scène ;
  - sous-titres mot par mot, exactement le texte du script, calés sur la voix ;
  - titre d'accroche les 3 premières secondes, flash à chaque coupe,
    barre de progression.

Format du script :
  TITRE: LE TITRE D'ACCROCHE
  [CHIFFRE CHOC] Phrase dite par la voix off pendant cette scène.
  [AUTRE] Phrase suivante…

Usage :
  python3 monter.py scripts/01_coeur.txt --voix fr_FR-tom-medium.onnx
  python3 monter.py scripts/01_coeur.txt --voix ... --medias mes_images_ronaldo/
"""
from __future__ import annotations

import argparse
import difflib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tiktok-clipper"))
from clipper import Mot, echapper_ass, groupes_mots, normaliser_mot, recoller, temps_ass  # noqa: E402

L, H, FPS, TAUX = 1080, 1920, 30, 44100
PAUSE = 0.18
EXT_IMAGES = {".jpg", ".jpeg", ".png", ".webp"}
EXT_VIDEOS = {".mp4", ".mov", ".mkv", ".webm", ".m4v"}

PALETTES = {
    "portugal": [("0x7a0010", "0x002b12", "0xc8102e", "0x006a35"),
                 ("0x1a0004", "0x3d0008", "0xffcc00", "0x7a0010"),
                 ("0x002b12", "0x00140a", "0x006a35", "0xc8102e")],
    "nuit": [("0x0b0d1a", "0x1b1f3b", "0x3a2d7a", "0x0b0d1a"),
             ("0x120818", "0x2b0f3a", "0x6a1b9a", "0x120818")],
}
COULEURS_ASS = {"jaune": "&H00F0FF", "vert": "&H5CFF3D", "rose": "&HB469FF",
                "cyan": "&HFFE100", "blanc": "&HFFFFFF"}


# ---------------------------------------------------------------- script

def lire_script(chemin: Path) -> tuple[str, list[tuple[str, str]]]:
    titre, scenes = "", []
    for ligne in chemin.read_text(encoding="utf-8").splitlines():
        ligne = ligne.strip()
        if not ligne:
            continue
        if ligne.upper().startswith("TITRE:"):
            titre = ligne.split(":", 1)[1].strip()
            continue
        m = re.match(r"^\[([^\]]*)\]\s*(.+)$", ligne)
        scenes.append((m.group(1).strip(), m.group(2).strip()) if m else ("", ligne))
    if not scenes:
        sys.exit("Erreur : le script ne contient aucune scène.")
    return titre, scenes


# ---------------------------------------------------------------- voix

def voix_off(texte: str, modele: Path, sortie: Path, vitesse: float) -> float:
    brut = sortie.with_suffix(".brut.wav")
    subprocess.run([sys.executable, "-m", "piper", "-m", str(modele), "-f", str(brut),
                    "--length-scale", str(vitesse)],
                   input=texte.encode(), check=True, capture_output=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(brut),
                    "-af", f"apad=pad_dur={PAUSE}", "-ac", "1", "-ar", str(TAUX),
                    "-c:a", "pcm_s16le", str(sortie)], check=True)
    brut.unlink()
    return duree_media(sortie)


def duree_media(chemin: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(chemin)], capture_output=True, text=True)
    return float(out.stdout.strip())


# ------------------------------------------------- calage des mots du script

def caler_mots(texte: str, wav: Path, modele_whisper, decalage: float, duree: float) -> list[Mot]:
    """Horodatage de chaque mot DU SCRIPT (pas de la transcription), pour des
    sous-titres sans faute : Whisper donne les temps, le script donne le texte."""
    import numpy as np

    brut = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-ac", "1", "-ar", "16000",
                           "-f", "s16le", "-"], capture_output=True, check=True).stdout
    audio = np.frombuffer(brut, dtype=np.int16).astype(np.float32) / 32768.0
    segs, _ = modele_whisper.transcribe(audio, language="fr", word_timestamps=True,
                                        initial_prompt=texte)
    entendus = recoller([Mot(w.start, w.end, w.word.strip())
                         for s in segs for w in (s.words or []) if w.word.strip()])
    script = texte.split()

    temps: list[tuple[float, float] | None] = [None] * len(script)
    a = [normaliser_mot(m) for m in script]
    b = [normaliser_mot(m.texte) for m in entendus]
    for bloc in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_matching_blocks():
        for k in range(bloc.size):
            e = entendus[bloc.b + k]
            temps[bloc.a + k] = (e.debut, e.fin)

    # Mots non reconnus : on les répartit entre les voisins connus.
    connus = [i for i, t in enumerate(temps) if t]
    fin_parole = max(duree - PAUSE, 0.1)
    if not connus:
        pas = fin_parole / len(script)
        temps = [(i * pas, (i + 1) * pas) for i in range(len(script))]
    else:
        i = 0
        while i < len(script):
            if temps[i]:
                i += 1
                continue
            j = i
            while j < len(script) and not temps[j]:
                j += 1
            debut = temps[i - 1][1] if i > 0 else 0.0
            fin = temps[j][0] if j < len(script) else fin_parole
            pas = max(fin - debut, 0.05 * (j - i)) / (j - i)
            for k in range(i, j):
                temps[k] = (debut + (k - i) * pas, debut + (k - i + 1) * pas)
            i = j
    return [Mot(t[0] + decalage, t[1] + decalage, mot) for mot, t in zip(script, temps)]


# ---------------------------------------------------------------- fonds

def fond_degrade(sortie: Path, duree: float, couleurs: tuple[str, ...], graine: int) -> list[str]:
    c0, c1, c2, c3 = couleurs
    return ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
            f"gradients=s={L}x{H}:r={FPS}:d={duree:.3f}:c0={c0}:c1={c1}:c2={c2}:c3={c3}"
            f":nb_colors=4:speed=0.012:seed={graine}",
            "-vf", "noise=alls=6:allf=t,vignette=PI/4",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            str(sortie)]


def fond_image(sortie: Path, duree: float, image: Path, sens: int) -> list[str]:
    images = int(duree * FPS) + 1
    zoom = "min(1+0.0009*on,1.25)" if sens % 2 == 0 else "max(1.25-0.0009*on,1)"
    return ["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", str(image),
            "-vf", f"scale={L * 2}:{H * 2}:force_original_aspect_ratio=increase,"
                   f"crop={L * 2}:{H * 2},"
                   f"zoompan=z='{zoom}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                   f":d={images}:s={L}x{H}:fps={FPS},"
                   f"eq=brightness=-0.12:saturation=1.15,vignette=PI/4",
            "-frames:v", str(images),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            str(sortie)]


def fond_video(sortie: Path, duree: float, video: Path, depart: float) -> list[str]:
    return ["ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-ss", f"{depart:.2f}",
            "-i", str(video), "-t", f"{duree:.3f}", "-an",
            "-vf", f"scale={L}:{H}:force_original_aspect_ratio=increase,crop={L}:{H},"
                   f"fps={FPS},eq=brightness=-0.12:saturation=1.15,vignette=PI/4",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            str(sortie)]


# ---------------------------------------------------------------- sous-titres

def ecrire_ass(chemin: Path, titre: str, scenes: list[dict], mots: list[Mot], total: float,
               couleur: str, police: str, mots_par_ligne: int) -> None:
    accent = COULEURS_ASS.get(couleur, COULEURS_ASS["jaune"])
    ev = []

    def ajoute(debut, fin, style, texte, couche=0):
        ev.append(f"Dialogue: {couche},{temps_ass(debut)},{temps_ass(fin)},{style},,0,0,0,,{texte}")

    # Titre d'accroche (3 premières secondes), bandeau rouge.
    if titre:
        ajoute(0, min(3.0, total), "Titre",
               "{\\fad(0,250)\\fscx85\\fscy85\\t(0,180,\\fscx100\\fscy100)}"
               + echapper_ass(titre.upper()), 3)

    for i, sc in enumerate(scenes):
        # Chiffre choc qui « pop » au centre.
        if sc["choc"]:
            d0 = sc["debut"] + (0.0 if i else 3.0 if titre else 0.0)
            if d0 < sc["fin"] - 0.3:
                ajoute(d0, sc["fin"], "Choc",
                       "{\\an5\\pos(540,780)\\fad(60,120)\\fscx40\\fscy40"
                       "\\t(0,160,\\fscx112\\fscy112)\\t(160,260,\\fscx100\\fscy100)}"
                       + echapper_ass(sc["choc"].upper()), 2)
        # Flash blanc à chaque coupe.
        if i:
            ajoute(sc["debut"], sc["debut"] + 0.18, "Flash",
                   "{\\an7\\pos(0,0)\\1c&HFFFFFF&\\alpha&H60&\\fad(0,170)\\p1}"
                   f"m 0 0 l {L} 0 {L} {H} 0 {H}{{\\p0}}", 5)

    # Sous-titres mot par mot.
    groupes = groupes_mots(mots, mots_par_ligne)
    for g, groupe in enumerate(groupes):
        suivant = groupes[g + 1][0].debut if g + 1 < len(groupes) else total
        for k, mot in enumerate(groupe):
            fin = groupe[k + 1].debut if k + 1 < len(groupe) else min(mot.fin + 0.12, suivant)
            if fin <= mot.debut:
                continue
            morceaux = []
            for idx, autre in enumerate(groupe):
                t = echapper_ass(autre.texte.upper())
                morceaux.append(f"{{\\c{accent}&\\fscx110\\fscy110}}{t}{{\\r}}" if idx == k else t)
            pop = "{\\fscx85\\fscy85\\t(0,80,\\fscx100\\fscy100)}" if k == 0 else ""
            ajoute(mot.debut, fin, "Mot", pop + " ".join(morceaux), 4)

    ajoute(0, total, "Mention", "voix IA", 1)

    entete = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {L}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Titre,{police},70,&H00FFFFFF,&H00FFFFFF,&H002E10C8,&H002E10C8,-1,0,0,0,100,100,0,0,3,18,0,8,90,90,230,1
Style: Choc,{police},150,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,-1,0,0,0,100,100,2,0,1,9,8,5,60,60,0,1
Style: Mot,{police},86,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,7,4,2,80,80,520,1
Style: Flash,{police},10,&H00FFFFFF,&H00FFFFFF,&H00FFFFFF,&H00FFFFFF,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: Mention,{police},30,&H90FFFFFF,&H90FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,2,0,3,40,40,60,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    chemin.write_text(entete + "\n".join(ev) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- main

def main() -> None:
    p = argparse.ArgumentParser(description="Monte une vidéo TikTok racontée à partir d'un script.")
    p.add_argument("script", type=Path)
    p.add_argument("--voix", type=Path, required=True, help="modèle Piper .onnx")
    p.add_argument("--vitesse", type=float, default=0.88, help="<1 = plus rapide (défaut 0.88)")
    p.add_argument("--medias", type=Path, default=None,
                   help="dossier d'images / extraits vidéo pour les fonds (sinon dégradés)")
    p.add_argument("--musique", type=Path, default=None, help="musique de fond (mp3, wav…)")
    p.add_argument("--palette", choices=list(PALETTES), default="portugal")
    p.add_argument("--couleur", choices=list(COULEURS_ASS), default="jaune")
    p.add_argument("--mots", type=int, default=3)
    p.add_argument("--police", default="DejaVu Sans")
    p.add_argument("--modele", default="small", help="modèle Whisper pour caler les mots")
    p.add_argument("--sortie", type=Path, default=None)
    a = p.parse_args()

    titre, scenes_txt = lire_script(a.script)
    sortie = a.sortie or a.script.with_suffix(".mp4")
    tmp = Path(tempfile.mkdtemp(prefix="tiktok_"))
    print(f"Vidéo : {titre or a.script.stem}  ({len(scenes_txt)} scènes)")

    # 1. Voix off scène par scène.
    print("→ Voix off…")
    scenes, t = [], 0.0
    for i, (choc, texte) in enumerate(scenes_txt):
        wav = tmp / f"voix_{i:02d}.wav"
        d = voix_off(texte, a.voix, wav, a.vitesse)
        scenes.append({"choc": choc, "texte": texte, "wav": wav, "debut": t, "fin": t + d})
        t += d
    total = t
    liste = tmp / "voix.txt"
    liste.write_text("".join(f"file '{s['wav']}'\n" for s in scenes))
    voix = tmp / "voix.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(liste),
                    "-c", "copy", str(voix)], check=True)
    print(f"  durée : {total:.1f} s")

    # 2. Calage des mots.
    print("→ Calage des sous-titres sur la voix…")
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    from faster_whisper import WhisperModel
    w = WhisperModel(a.modele, device="cpu", compute_type="int8")
    mots: list[Mot] = []
    for sc in scenes:
        mots += caler_mots(sc["texte"], sc["wav"], w, sc["debut"], sc["fin"] - sc["debut"])

    # 3. Fonds.
    print("→ Fonds animés…")
    medias = []
    if a.medias:
        medias = sorted(f for f in a.medias.iterdir()
                        if f.suffix.lower() in EXT_IMAGES | EXT_VIDEOS)
        if not medias:
            print("  (aucune image/vidéo trouvée dans --medias, j'utilise des dégradés)")
    palette = PALETTES[a.palette]
    morceaux = []
    for i, sc in enumerate(scenes):
        d = sc["fin"] - sc["debut"]
        f = tmp / f"fond_{i:02d}.mp4"
        if medias:
            m = medias[i % len(medias)]
            if m.suffix.lower() in EXT_IMAGES:
                cmd = fond_image(f, d, m, i)
            else:
                depart = min(i * 7.0, max(duree_media(m) - d, 0))
                cmd = fond_video(f, d, m, depart)
        else:
            cmd = fond_degrade(f, d, palette[i % len(palette)], i + 1)
        subprocess.run(cmd, check=True)
        morceaux.append(f)
    liste_f = tmp / "fonds.txt"
    liste_f.write_text("".join(f"file '{f}'\n" for f in morceaux))

    # 4. Assemblage final.
    print("→ Assemblage final…")
    ass = tmp / "texte.ass"
    ecrire_ass(ass, titre, scenes, mots, total, a.couleur, a.police, a.mots)
    entrees = ["-f", "concat", "-safe", "0", "-i", str(liste_f), "-i", str(voix)]
    filtre_audio = "[1:a]loudnorm=I=-14:TP=-1.5:LRA=11[a]"
    if a.musique:
        entrees += ["-stream_loop", "-1", "-i", str(a.musique)]
        filtre_audio = ("[1:a]loudnorm=I=-14:TP=-1.5:LRA=11[v];"
                        "[2:a]volume=0.12,afade=t=out:st={:.2f}:d=1.5[m];"
                        "[v][m]amix=inputs=2:duration=first:normalize=0[a]").format(max(total - 1.5, 0))
    filtre = (f"[0:v]subtitles={ass.name},"
              f"drawbox=x=0:y={H - 14}:w='iw*t/{total:.3f}':h=14:color=0xffcc00:t=fill[v];"
              + filtre_audio)
    sortie = sortie.resolve()
    subprocess.run(["ffmpeg", "-y", "-v", "error", *entrees, "-filter_complex", filtre,
                    "-map", "[v]", "-map", "[a]", "-t", f"{total:.3f}",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
                    "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-movflags", "+faststart", str(sortie)], check=True, cwd=tmp)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"Terminé : {sortie}")


if __name__ == "__main__":
    main()
