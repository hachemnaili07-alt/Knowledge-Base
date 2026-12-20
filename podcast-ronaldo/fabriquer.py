#!/usr/bin/env python3
"""
Fabrique l'épisode « Le Vestiaire : Cristiano Ronaldo » :
voix de synthèse (Piper) pour chaque réplique, puis vidéo 16:9 avec
les deux animateurs, celui qui parle s'allume, et l'onde sonore.

Usage : python3 fabriquer.py episode.txt --voix DOSSIER_VOIX --sortie DOSSIER
"""
import argparse
import json
import subprocess
import wave
from pathlib import Path

POLICE = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
POLICE_FINE = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
PAUSE = 0.35  # silence entre deux répliques
TAUX = 22050


def lire_repliques(chemin: Path) -> list[tuple[str, str]]:
    repliques = []
    for ligne in chemin.read_text(encoding="utf-8").splitlines():
        if ":" in ligne:
            qui, texte = ligne.split(":", 1)
            repliques.append((qui.strip(), texte.strip()))
    return repliques


def synthese(texte: str, modele: Path, sortie: Path, vitesse: float) -> None:
    subprocess.run(
        ["python3", "-m", "piper", "-m", str(modele), "-f", str(sortie),
         "--length-scale", str(vitesse)],
        input=texte.encode(), check=True, capture_output=True,
    )
    # Les voix n'ont pas toutes la même fréquence : on met tout au même format.
    brut = sortie.with_suffix(".brut.wav")
    sortie.rename(brut)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(brut), "-ac", "1",
                    "-ar", str(TAUX), "-c:a", "pcm_s16le", str(sortie)], check=True)
    brut.unlink()


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("episode", type=Path)
    p.add_argument("--voix", type=Path, required=True)
    p.add_argument("--sortie", type=Path, required=True)
    a = p.parse_args()
    a.sortie.mkdir(parents=True, exist_ok=True)
    tmp = a.sortie / "repliques"
    tmp.mkdir(exist_ok=True)

    voix = {
        "LÉA": (a.voix / "fr/fr_FR/siwis/medium/fr_FR-siwis-medium.onnx", 0.95),
        "KARIM": (a.voix / "fr/fr_FR/tom/medium/fr_FR-tom-medium.onnx", 0.95),
    }

    # 1. Une piste par réplique, puis tout bout à bout avec des petites pauses.
    timeline, morceaux, t = [], [], 0.0
    for i, (qui, texte) in enumerate(lire_repliques(a.episode)):
        f = tmp / f"{i:03d}.wav"
        modele, vitesse = voix[qui]
        synthese(texte, modele, f, vitesse)
        with wave.open(str(f)) as w:
            assert w.getframerate() == TAUX
            duree = w.getnframes() / TAUX
            morceaux.append(w.readframes(w.getnframes()))
        timeline.append({"qui": qui, "debut": round(t, 3), "fin": round(t + duree, 3),
                         "texte": texte})
        t += duree + PAUSE
        print(f"  {qui:5s} {duree:5.1f}s  {texte[:60]}")

    silence = b"\x00\x00" * int(PAUSE * TAUX)
    audio = a.sortie / "episode.wav"
    with wave.open(str(audio), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TAUX)
        w.writeframes(silence.join(morceaux))
    (a.sortie / "timeline.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=1),
                                            encoding="utf-8")
    total = t
    print(f"→ Audio : {total/60:.1f} min")

    # 2. Vidéo : fond sombre, titre, deux cartes animateurs, onde sonore.
    def actif(qui: str) -> str:
        return "+".join(f"between(t,{s['debut']},{s['fin']})" for s in timeline if s["qui"] == qui)

    def carte(x: int, nom: str, couleur: str) -> str:
        on = actif(nom)
        return (
            f"drawbox=x={x}:y=330:w=520:h=420:color=0x1c2030:t=fill,"
            f"drawbox=x={x}:y=330:w=520:h=420:color={couleur}:t=10:enable='{on}',"
            f"drawbox=x={x}:y=330:w=520:h=420:color=0x2a3045:t=4:enable='not({on})',"
            f"drawtext=fontfile={POLICE}:text='{nom}':fontsize=96:x={x}+(520-tw)/2:y=470:"
            f"fontcolor=0x5a6078,"
            f"drawtext=fontfile={POLICE}:text='{nom}':fontsize=96:x={x}+(520-tw)/2:y=470:"
            f"fontcolor={couleur}:enable='{on}',"
            f"drawtext=fontfile={POLICE_FINE}:text='EN TRAIN DE PARLER':fontsize=30:"
            f"x={x}+(520-tw)/2:y=620:fontcolor=white:enable='{on}'"
        )

    titre = a.sortie / "titre.txt"
    titre.write_text("Épisode : Cristiano Ronaldo, l'obsession", encoding="utf-8")
    filtre = (
        f"color=c=0x0d0f17:s=1920x1080:r=30:d={total:.2f}[fond];"
        f"[0:a]volume=3,showwaves=s=1920x200:mode=cline:scale=sqrt:colors=0xff3b3b|0xffcc00:rate=30,"
        f"format=rgba,colorchannelmixer=aa=0.85[onde];"
        f"[fond]drawtext=fontfile={POLICE}:text='LE VESTIAIRE':fontsize=110:"
        f"x=(w-tw)/2:y=70:fontcolor=white,"
        f"drawtext=fontfile={POLICE_FINE}:textfile={titre}:"
        f"fontsize=46:x=(w-tw)/2:y=205:fontcolor=0xffcc00,"
        f"{carte(300, 'LÉA', '0xff3b6b')},"
        f"{carte(1100, 'KARIM', '0x3bc8ff')}[decor];"
        f"[decor][onde]overlay=0:820,"
        f"drawtext=fontfile={POLICE_FINE}:text='Podcast original • voix de synthèse':"
        f"fontsize=26:x=(w-tw)/2:y=1035:fontcolor=0x6a7088[v]"
    )
    video = a.sortie / "le_vestiaire_ronaldo.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-stats", "-i", str(audio),
         "-filter_complex", filtre, "-map", "[v]", "-map", "0:a",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-shortest",
         "-movflags", "+faststart", str(video)],
        check=True,
    )
    print(f"→ Vidéo : {video}")


if __name__ == "__main__":
    main()
