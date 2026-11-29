"""Fiches personnages : rendu de face et de trois-quarts de chaque personnage,
plus une planche de comparaison des tailles. Sortie : bible/*.png

    python3 src/charsheet.py
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import bpy  # noqa: E402

import config  # noqa: E402
import scenekit as K  # noqa: E402
from characters import material, ellipsoid  # noqa: E402
from human import Human as Character  # noqa: E402
import anim as A  # noqa: E402
from bible import CHARACTERS  # noqa: E402

OUTDIR = config.ROOT / "bible"


def studio(sc):
    K.world(sc, "#2B2F3A", 0.5)
    floor = ellipsoid("floor", (12, 12, 0.01), material("#D8D2C8", 0.7), None, (0, 0, -0.01))
    floor.name = "floor"
    K.light("AREA", "key", (-2.5, -3.5, 3.2), 600, "#FFF1E0", 2.5, (0, 0, 1.2))
    K.light("AREA", "fill", (3, -2.5, 1.8), 220, "#DDE6FF", 3, (0, 0, 1.2))
    K.light("AREA", "rim", (0.5, 3.5, 3.0), 400, "#FFFFFF", 2, (0, 0, 1.4))


def main():
    sc = K.reset()
    K.setup_render(sc, 1, OUTDIR, dict(res=(1600, 900), samples=48))
    sc.cycles.transparent_max_bounces = 24
    sc.render.use_overwrite = True
    sc.render.use_placeholder = False
    studio(sc)
    keys = list(CHARACTERS)
    chars = {}
    xs = [-1.6, -0.8, 0.0, 0.8, 1.6]
    for x, k in zip(xs, ["yanis", "adam", "fille", "lina", "ines"]):
        c = Character(k)
        c.j["root"].location = (x, 0, 0)
        A.pose(c, 1, "neutral")
        A.expr(c, 1, smile=0.3)
        chars[k] = c
    # Planche de groupe
    cam, tgt = K.camera("cam_group", (0, -7.0, 1.25), (0, 0, 0.95), lens=40)
    sc.camera = cam
    sc.render.filepath = str(OUTDIR / "lineup.png")
    bpy.ops.render.render(write_still=True)

    # Fiches individuelles (face + 3/4)
    sc.render.resolution_x, sc.render.resolution_y = 1200, 900
    for k, c in chars.items():
        for other in chars.values():
            other.j["root"].location.z = 0 if other is c else -50
        x = c.j["root"].location.x
        h = c.spec["height"]
        for view, ang in (("face", 0), ("34", 35)):
            a = math.radians(ang)
            d = 2.4 * h / 1.8 + 0.6
            cam.location = (x + d * math.sin(a), -d * math.cos(a), h * 0.62)
            tgt.location = (x, 0, h * 0.55)
            cam.data.lens = 40
            sc.render.filepath = str(OUTDIR / f"{k}_{view}.png")
            bpy.ops.render.render(write_still=True)
        # Gros plan visage
        hz = c.head_z
        cam.location = (x + 0.25, -0.85, hz + 0.02)
        cam.data.lens = 70
        tgt.location = (x, 0, hz)
        sc.render.filepath = str(OUTDIR / f"{k}_visage.png")
        bpy.ops.render.render(write_still=True)
    print("fiches OK")


if __name__ == "__main__":
    main()
