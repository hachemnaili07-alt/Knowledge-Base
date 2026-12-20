#!/usr/bin/env python3
"""
Chaîne automatique de clips TikTok / Reels / Shorts.

Une vidéo longue en entrée -> plusieurs clips verticaux 9:16 avec sous-titres
animés mot par mot, prêts à publier.

Étapes :
  1. Transcription avec horodatage de chaque mot (Whisper, en local).
  2. Découpage en phrases, puis recherche des meilleurs passages
     (accroche au début, rythme de parole, énergie de la voix, fin propre).
  3. Rendu de chaque clip : recadrage vertical, sous-titres incrustés,
     volume normalisé.
  4. Un fichier RESUME.md avec les extraits, leurs horaires et une
     proposition de description + hashtags.

Exemple :
  python3 clipper.py ma_video.mp4 --clips 5 --langue fr
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass, asdict
from pathlib import Path

LARGEUR, HAUTEUR = 1080, 1920

MOTS_ACCROCHE = {
    # français
    "secret", "secrets", "personne", "jamais", "attention", "voici", "pourquoi",
    "comment", "incroyable", "erreur", "erreurs", "astuce", "astuces", "vérité",
    "arrête", "arrêtez", "regarde", "regardez", "imagine", "imaginez", "truc",
    "problème", "meilleur", "meilleure", "pire", "vraiment", "fou", "folle",
    "argent", "gratuit", "simple", "rapide", "choquant", "avoue", "honnêtement",
    # anglais
    "secret", "nobody", "never", "why", "how", "mistake", "mistakes", "stop",
    "imagine", "truth", "crazy", "insane", "best", "worst", "money", "free",
    "honestly", "actually", "wait", "listen",
}

MOTS_VIDES = set("""
le la les un une des de du d l et ou mais donc or ni car que qui quoi dont où ce
cet cette ces c ça ca je tu il elle on nous vous ils elles me te se m t s y en
mon ma mes ton ta tes son sa ses notre nos votre vos leur leurs à au aux dans par
pour sur avec sans sous chez est es suis sont être avoir a ai as avons avez ont
fait faire pas ne n plus très bien alors voilà oui non si tout tous toute toutes
comme aussi juste vraiment ben bah euh hein quand même là ici chaque monde
quelque quelques chose choses peu beaucoup encore toujours après avant depuis

the a an and or but so to of in on at for with is are was were be been it this
that i you he she we they me my your his her our their not no yes just like
really very do does did have has had can will would um uh
""".split())


DEBUTS_DEPENDANTS = (
    r"^(et|mais|sauf|donc|alors|puis|ensuite|bon|résultat|d'ailleurs|du coup|"
    r"c'est|c’est|ça|ce|cela|il|elle|ils|elles|lui|eux|là|aussi|"
    r"and|but|so|then|that|this|it|he|she|they)\b"
)


@dataclass
class Mot:
    debut: float
    fin: float
    texte: str


@dataclass
class Phrase:
    debut: float
    fin: float
    mots: list[Mot]

    @property
    def texte(self) -> str:
        return " ".join(m.texte for m in self.mots).strip()


@dataclass
class Clip:
    debut: float
    fin: float
    score: float
    texte: str
    phrases: list[Phrase]

    @property
    def duree(self) -> float:
        return self.fin - self.debut


# --------------------------------------------------------------------------
# Outils
# --------------------------------------------------------------------------

def verifier_ffmpeg() -> None:
    for outil in ("ffmpeg", "ffprobe"):
        if shutil.which(outil) is None:
            sys.exit(f"Erreur : '{outil}' est introuvable. Installe ffmpeg d'abord "
                     "(voir README.md).")


def infos_video(chemin: Path) -> dict:
    sortie = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_streams",
         "-show_format", str(chemin)],
        capture_output=True, text=True, check=True,
    )
    data = json.loads(sortie.stdout)
    video = next((s for s in data["streams"] if s["codec_type"] == "video"), None)
    if video is None:
        sys.exit("Erreur : ce fichier ne contient pas de piste vidéo.")
    if not any(s["codec_type"] == "audio" for s in data["streams"]):
        sys.exit("Erreur : ce fichier n'a pas de son, impossible de trouver les "
                 "meilleurs passages.")
    return {
        "largeur": int(video["width"]),
        "hauteur": int(video["height"]),
        "duree": float(data["format"]["duration"]),
    }


def hms(secondes: float) -> str:
    m, s = divmod(int(round(secondes)), 60)
    h, m = divmod(m, 60)
    return f"{h:d}:{m:02d}:{s:02d}" if h else f"{m:d}:{s:02d}"


# --------------------------------------------------------------------------
# 1. Transcription
# --------------------------------------------------------------------------

def transcrire(video: Path, modele: str, langue: str | None, cache: Path) -> list[Mot]:
    if cache.exists():
        print(f"→ Transcription déjà faite, je réutilise {cache.name}")
        return recoller([Mot(**m) for m in json.loads(cache.read_text(encoding="utf-8"))])

    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    from faster_whisper import WhisperModel  # import tardif : chargement lent

    import numpy as np

    print(f"→ Transcription avec Whisper '{modele}' (ça peut prendre quelques minutes)…")
    # On décode le son nous-mêmes avec ffmpeg (16 kHz mono), plus fiable que PyAV.
    brut = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000",
         "-f", "s16le", "-"],
        capture_output=True, check=True,
    ).stdout
    audio = np.frombuffer(brut, dtype=np.int16).astype(np.float32) / 32768.0
    model = WhisperModel(modele, device="cpu", compute_type="int8")
    segments, info = model.transcribe(
        audio, language=langue, word_timestamps=True, vad_filter=True,
    )
    print(f"  Langue détectée : {info.language}")
    mots: list[Mot] = []
    for seg in segments:
        for w in seg.words or []:
            texte = w.word.strip()
            if texte:
                mots.append(Mot(round(w.start, 3), round(w.end, 3), texte))
        print(f"  … {hms(seg.end)} / {hms(info.duration)}", end="\r", flush=True)
    print()
    if not mots:
        sys.exit("Erreur : aucune parole détectée dans la vidéo.")
    cache.write_text(json.dumps([asdict(m) for m in mots], ensure_ascii=False),
                     encoding="utf-8")
    return recoller(mots)


def recoller(mots: list[Mot]) -> list[Mot]:
    """Recolle les morceaux coupés par Whisper : « aujourd » + « 'hui », « est » + « -ce »,
    « 10 » + « % »."""
    resultat: list[Mot] = []
    for mot in mots:
        colle_avant = mot.texte[:1] in "'’-%" or mot.texte in {".", ",", "!", "?", "…"}
        colle_apres = bool(resultat) and resultat[-1].texte.endswith(("'", "’"))
        if resultat and (colle_avant or colle_apres):
            precedent = resultat[-1]
            resultat[-1] = Mot(precedent.debut, mot.fin, precedent.texte + mot.texte)
        else:
            resultat.append(mot)
    return resultat


# --------------------------------------------------------------------------
# 2. Choix des meilleurs passages
# --------------------------------------------------------------------------

def decouper_phrases(mots: list[Mot], pause_max: float = 0.7, mots_max: int = 40) -> list[Phrase]:
    phrases, courant = [], []
    for i, mot in enumerate(mots):
        courant.append(mot)
        suivant = mots[i + 1] if i + 1 < len(mots) else None
        fin_ponctuation = mot.texte.endswith((".", "!", "?", "…"))
        grande_pause = suivant is not None and suivant.debut - mot.fin > pause_max
        if suivant is None or fin_ponctuation or grande_pause or len(courant) >= mots_max:
            phrases.append(Phrase(courant[0].debut, courant[-1].fin, courant))
            courant = []
    return phrases


def energie_audio(video: Path, duree: float) -> list[float]:
    """Volume moyen (RMS) par seconde, via ffmpeg -> PCM mono 8 kHz."""
    taux = 8000
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(video), "-vn", "-ac", "1",
         "-ar", str(taux), "-f", "s16le", "-"],
        capture_output=True, check=True,
    )
    import array
    echantillons = array.array("h", proc.stdout)
    par_seconde = []
    for s in range(int(math.ceil(duree))):
        bloc = echantillons[s * taux:(s + 1) * taux]
        if not bloc:
            par_seconde.append(0.0)
            continue
        par_seconde.append(math.sqrt(sum(x * x for x in bloc[::4]) / len(bloc[::4])))
    return par_seconde


def normaliser_mot(texte: str) -> str:
    return re.sub(r"[^\w'’-]", "", texte.lower()).strip("'’-")


def noter(phrases: list[Phrase], energie: list[float], energie_moy: float,
          duree_ideale: float) -> tuple[float, dict]:
    debut, fin = phrases[0].debut, phrases[-1].fin
    duree = fin - debut
    mots = [m for p in phrases for m in p.mots]

    # Accroche : la première phrase doit donner envie de rester.
    premiere = phrases[0].texte
    premiers_mots = {normaliser_mot(m.texte) for m in phrases[0].mots[:15]}
    accroche = 0.0
    accroche += 1.5 * len(premiers_mots & MOTS_ACCROCHE)
    accroche += 1.5 if "?" in premiere else 0
    accroche += 1.0 if "!" in premiere else 0
    accroche += 1.0 if re.search(r"\d", premiere) else 0
    accroche += 0.5 if re.match(r"^(tu|vous|you)\b", premiere.lower()) else 0
    # Un clip qui commence par « Et… », « Mais… », « C'est fou… » dépend de ce qui
    # précède : le spectateur ne comprend pas, il scrolle.
    if re.match(DEBUTS_DEPENDANTS, premiere.lower()):
        accroche -= 2.5
    accroche = min(accroche, 5.0)

    # Intensité tout au long du clip.
    tous = [normaliser_mot(m.texte) for m in mots]
    intensite = sum(1 for t in tous if t in MOTS_ACCROCHE) * 0.4
    intensite += sum(p.texte.count("!") + p.texte.count("?") for p in phrases) * 0.5
    intensite = min(intensite, 4.0)

    # Rythme : beaucoup de paroles, peu de silences.
    temps_parole = sum(m.fin - m.debut for m in mots)
    densite = temps_parole / duree if duree else 0
    debit = len(mots) / duree if duree else 0
    rythme = 3.0 * min(densite / 0.75, 1.0) + 1.0 * min(debit / 2.8, 1.0)

    # Énergie de la voix par rapport à la moyenne de la vidéo.
    tranche = energie[int(debut):max(int(debut) + 1, int(fin))]
    rapport = (sum(tranche) / len(tranche)) / energie_moy if tranche and energie_moy else 1.0
    voix = max(min((rapport - 0.8) * 5.0, 3.0), 0.0)

    # Fin propre.
    fin_propre = 1.0 if phrases[-1].texte.endswith((".", "!", "?", "…")) else 0.0

    # Durée proche de l'idéal.
    ecart = abs(duree - duree_ideale) / duree_ideale
    bonus_duree = max(1.5 - 3.0 * ecart, 0.0)

    detail = {
        "accroche": round(accroche, 2), "intensite": round(intensite, 2),
        "rythme": round(rythme, 2), "voix": round(voix, 2),
        "fin_propre": fin_propre, "duree": round(bonus_duree, 2),
    }
    return sum(detail.values()), detail


def trouver_clips(phrases: list[Phrase], energie: list[float], nb: int,
                  duree_min: float, duree_max: float, qualite_min: float = 0.6) -> list[Clip]:
    energie_moy = sum(energie) / len(energie) if energie else 1.0
    duree_ideale = (duree_min + duree_max) / 2
    candidats: list[tuple[float, Clip]] = []
    for i in range(len(phrases)):
        for j in range(i, len(phrases)):
            duree = phrases[j].fin - phrases[i].debut
            if duree > duree_max:
                break
            if duree < duree_min:
                continue
            groupe = phrases[i:j + 1]
            score, _ = noter(groupe, energie, energie_moy, duree_ideale)
            texte = " ".join(p.texte for p in groupe)
            candidats.append((score, Clip(groupe[0].debut, groupe[-1].fin, round(score, 2),
                                          texte, groupe)))

    candidats.sort(key=lambda c: c[0], reverse=True)
    if not candidats:
        return []
    # On ne garde pas les passages nettement moins bons que le meilleur :
    # mieux vaut 2 bons clips que 5 dont 3 ennuyeux.
    seuil = candidats[0][0] * qualite_min
    choisis: list[Clip] = []
    for score, clip in candidats:
        if score < seuil:
            break
        if all(clip.fin <= c.debut or clip.debut >= c.fin for c in choisis):
            choisis.append(clip)
        if len(choisis) == nb:
            break
    return sorted(choisis, key=lambda c: c.debut)


# --------------------------------------------------------------------------
# 3. Sous-titres animés (format ASS)
# --------------------------------------------------------------------------

def temps_ass(t: float) -> str:
    t = max(t, 0)
    h = int(t // 3600)
    m = int(t % 3600 // 60)
    s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def echapper_ass(texte: str) -> str:
    return texte.replace("\\", "").replace("{", "(").replace("}", ")")


def groupes_mots(mots: list[Mot], taille: int) -> list[list[Mot]]:
    groupes, courant = [], []
    for i, mot in enumerate(mots):
        courant.append(mot)
        suivant = mots[i + 1] if i + 1 < len(mots) else None
        coupure = (
            suivant is None
            or len(courant) >= taille
            or mot.texte.endswith((".", "!", "?", ",", "…"))
            or suivant.debut - mot.fin > 0.5
        )
        if coupure:
            groupes.append(courant)
            courant = []
    return groupes


def ecrire_ass(clip: Clip, chemin: Path, couleur: str, mots_par_ligne: int,
               police: str) -> None:
    # Couleurs ASS : &HBBGGRR
    couleurs = {"jaune": "&H00F0FF", "vert": "&H5CFF3D", "rose": "&HB469FF",
                "cyan": "&HFFE100", "blanc": "&HFFFFFF"}
    accent = couleurs.get(couleur, couleurs["jaune"])
    entete = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {LARGEUR}
PlayResY: {HAUTEUR}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Mot,{police},88,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,7,4,2,80,80,560,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lignes = []
    mots = [m for p in clip.phrases for m in p.mots]
    groupes = groupes_mots(mots, mots_par_ligne)
    for g, groupe in enumerate(groupes):
        suivant = groupes[g + 1][0].debut if g + 1 < len(groupes) else clip.fin + 0.35
        for k, mot in enumerate(groupe):
            debut = mot.debut - clip.debut
            fin = (groupe[k + 1].debut if k + 1 < len(groupe)
                   else min(mot.fin + 0.15, suivant)) - clip.debut
            if fin <= debut:
                continue
            morceaux = []
            for idx, autre in enumerate(groupe):
                t = echapper_ass(autre.texte.upper())
                if idx == k:
                    morceaux.append(f"{{\\c{accent}&\\fscx112\\fscy112}}{t}{{\\r}}")
                else:
                    morceaux.append(t)
            # petit effet "pop" à l'apparition du groupe
            pop = "{\\fscx80\\fscy80\\t(0,90,\\fscx100\\fscy100)}" if k == 0 else ""
            lignes.append(
                f"Dialogue: 0,{temps_ass(debut)},{temps_ass(fin)},Mot,,0,0,0,,{pop}{' '.join(morceaux)}"
            )
    chemin.write_text(entete + "\n".join(lignes) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------
# 4. Rendu vidéo
# --------------------------------------------------------------------------

def filtre_cadrage(mode: str, largeur: int, hauteur: int) -> str:
    if mode == "flou":
        return (
            f"[0:v]split=2[a][b];"
            f"[a]scale={LARGEUR}:{HAUTEUR}:force_original_aspect_ratio=increase,"
            f"crop={LARGEUR}:{HAUTEUR},boxblur=25:2,eq=brightness=-0.08[fond];"
            f"[b]scale={LARGEUR}:-2[devant];"
            f"[fond][devant]overlay=(W-w)/2:(H-h)/2"
        )
    # mode "centre" : on garde le centre de l'image (idéal pour une personne face caméra)
    return (
        f"[0:v]scale={LARGEUR}:{HAUTEUR}:force_original_aspect_ratio=increase,"
        f"crop={LARGEUR}:{HAUTEUR}"
    )


def rendre_clip(video: Path, clip: Clip, sortie: Path, ass: Path, mode: str,
                infos: dict, dossier_polices: Path | None) -> None:
    marge = 0.15
    debut = max(clip.debut - marge, 0)
    duree = clip.fin - debut + 0.35
    sous_titres = f"subtitles={ass.name}"
    if dossier_polices:
        sous_titres += f":fontsdir={dossier_polices}"
    filtre = f"{filtre_cadrage(mode, infos['largeur'], infos['hauteur'])},{sous_titres},fps=30[v]"
    commande = [
        "ffmpeg", "-y", "-v", "error", "-stats",
        "-ss", f"{debut:.3f}", "-i", str(video.resolve()), "-t", f"{duree:.3f}",
        "-filter_complex", filtre, "-map", "[v]", "-map", "0:a:0",
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
        "-movflags", "+faststart", sortie.name,
    ]
    subprocess.run(commande, check=True, cwd=sortie.parent)


# --------------------------------------------------------------------------
# 5. Résumé + description
# --------------------------------------------------------------------------

def hashtags(texte: str, nb: int = 4) -> list[str]:
    mots = [normaliser_mot(m) for m in texte.split()]
    mots = [m for m in mots if len(m) > 3 and m not in MOTS_VIDES and m.isalpha()]
    frequents = [m for m, _ in Counter(mots).most_common(nb)]
    return [f"#{m}" for m in frequents] + ["#fyp", "#pourtoi"]


def ecrire_resume(clips: list[Clip], fichiers: list[Path], dossier: Path, video: Path) -> Path:
    lignes = [f"# Clips générés depuis `{video.name}`", ""]
    for i, (clip, fichier) in enumerate(zip(clips, fichiers), 1):
        accroche = clip.phrases[0].texte
        description = accroche if len(accroche) < 120 else accroche[:117] + "…"
        lignes += [
            f"## Clip {i} : `{fichier.name}`",
            "",
            f"- **Moment dans la vidéo :** {hms(clip.debut)} → {hms(clip.fin)} "
            f"({clip.duree:.0f} s)",
            f"- **Score :** {clip.score}",
            f"- **Description proposée :** {description} {' '.join(hashtags(clip.texte))}",
            "",
            f"> {clip.texte}",
            "",
        ]
    chemin = dossier / "RESUME.md"
    chemin.write_text("\n".join(lignes), encoding="utf-8")
    return chemin


# --------------------------------------------------------------------------

def main() -> None:
    p = argparse.ArgumentParser(
        description="Transforme une vidéo longue en clips TikTok verticaux sous-titrés.")
    p.add_argument("video", type=Path, help="la vidéo longue (mp4, mov, mkv…)")
    p.add_argument("--clips", type=int, default=5, help="nombre de clips (défaut : 5)")
    p.add_argument("--min", type=float, default=20, help="durée minimum en secondes (défaut : 20)")
    p.add_argument("--max", type=float, default=60, help="durée maximum en secondes (défaut : 60)")
    p.add_argument("--langue", default=None,
                   help="langue parlée : fr, en, es… (défaut : détection automatique)")
    p.add_argument("--modele", default="small",
                   help="modèle Whisper : tiny, base, small, medium, large-v3 (défaut : small)")
    p.add_argument("--cadrage", choices=["centre", "flou"], default="centre",
                   help="centre = zoom sur le centre (face caméra) ; "
                        "flou = toute l'image avec fond flouté (jeux vidéo, écrans)")
    p.add_argument("--couleur", default="jaune",
                   choices=["jaune", "vert", "rose", "cyan", "blanc"],
                   help="couleur du mot prononcé (défaut : jaune)")
    p.add_argument("--mots", type=int, default=3, help="mots affichés à la fois (défaut : 3)")
    p.add_argument("--tout", action="store_true",
                   help="toujours sortir le nombre de clips demandé, même les passages faibles")
    p.add_argument("--police", default="DejaVu Sans", help="police des sous-titres")
    p.add_argument("--dossier-polices", type=Path, default=None,
                   help="dossier contenant des polices .ttf à utiliser")
    p.add_argument("--sortie", type=Path, default=None,
                   help="dossier de sortie (défaut : clips_<nom de la vidéo>)")
    args = p.parse_args()

    verifier_ffmpeg()
    if not args.video.exists():
        sys.exit(f"Erreur : fichier introuvable : {args.video}")
    if args.min >= args.max:
        sys.exit("Erreur : --min doit être plus petit que --max.")

    infos = infos_video(args.video)
    dossier = args.sortie or args.video.with_name(f"clips_{args.video.stem}")
    dossier.mkdir(parents=True, exist_ok=True)
    for ancien in dossier.glob("clip_*.mp4"):  # on repart propre à chaque lancement
        ancien.unlink()
    print(f"Vidéo : {args.video.name} ({hms(infos['duree'])}, "
          f"{infos['largeur']}x{infos['hauteur']})")

    mots = transcrire(args.video, args.modele, args.langue, dossier / "transcription.json")
    phrases = decouper_phrases(mots)
    print(f"→ {len(mots)} mots, {len(phrases)} phrases")

    print("→ Analyse de l'énergie de la voix…")
    energie = energie_audio(args.video, infos["duree"])

    qualite = 0.0 if args.tout else 0.6
    clips = trouver_clips(phrases, energie, args.clips, args.min, args.max, qualite)
    if not clips:
        # vidéo trop courte pour la durée minimum : on prend tout ce qu'on peut
        clips = trouver_clips(phrases, energie, args.clips, 3, args.max, qualite)
    if not clips:
        sys.exit("Erreur : pas assez de paroles pour faire un clip.")
    print(f"→ {len(clips)} meilleur(s) passage(s) trouvé(s)")
    if len(clips) < args.clips and not args.tout:
        print(f"  (les autres passages étaient trop faibles ; ajoute --tout pour en avoir "
              f"{args.clips} quand même)")

    fichiers = []
    for i, clip in enumerate(clips, 1):
        nom = f"clip_{i:02d}"
        ass = dossier / f"{nom}.ass"
        sortie = dossier / f"{nom}.mp4"
        ecrire_ass(clip, ass, args.couleur, args.mots, args.police)
        print(f"→ Rendu {sortie.name} ({hms(clip.debut)} → {hms(clip.fin)}, score {clip.score})")
        rendre_clip(args.video, clip, sortie, ass, args.cadrage, infos, args.dossier_polices)
        ass.unlink()
        fichiers.append(sortie)

    resume = ecrire_resume(clips, fichiers, dossier, args.video)
    print(f"\nTerminé ! {len(fichiers)} clips dans : {dossier}")
    print(f"Descriptions et hashtags proposés : {resume}")


if __name__ == "__main__":
    main()
