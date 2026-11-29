"""Configuration globale du projet « Si c'était à refaire ».

La qualité se règle avec la variable d'environnement QUALITY :
  preview  : 640x360, 8 échantillons  (tests rapides)
  pilot    : 960x540, 10 échantillons + débruitage (~7 s/image sur 4 CPU)
  final    : 1920x1080, 64 échantillons
  uhd      : 3840x2160, 96 échantillons (4K, demande un GPU ou une ferme de rendu)
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
BUILD = ROOT / "build"
AUDIO_BUILD = BUILD / "audio"
FRAMES = BUILD / "frames"
BLENDS = BUILD / "blend"
OUT = ROOT / "output"

FPS = 24

QUALITY_PRESETS = {
    "preview": dict(res=(640, 360), samples=6, fast=True),
    "pilot": dict(res=(960, 540), samples=10, fast=True),
    "final": dict(res=(1920, 1080), samples=64),
    "uhd": dict(res=(3840, 2160), samples=96),
}
QUALITY = os.environ.get("QUALITY", "pilot")
PRESET = QUALITY_PRESETS[QUALITY]

for d in (BUILD, AUDIO_BUILD, FRAMES, BLENDS, OUT):
    d.mkdir(parents=True, exist_ok=True)


def sec(t):
    """Secondes -> numéro d'image (les images commencent à 1)."""
    return int(round(t * FPS)) + 1
