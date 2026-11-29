"""Pilote de production : construit une scène, la sauvegarde, la rend.

    python3 src/render.py s01                 # construit + rend toute la scène
    python3 src/render.py s01 --build-only    # .blend + timeline seulement
    python3 src/render.py s01 --frames 1-48   # une plage d'images
    python3 src/render.py s01 --still 400     # une image isolée (contrôle)

Relançable : les images déjà rendues dans build/frames/<scène>/ sont gardées.
Qualité : variable QUALITY=preview|pilot|final|uhd (voir config.py).
"""
import argparse
import importlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import bpy  # noqa: E402

import config  # noqa: E402
import scenekit as K  # noqa: E402

SCENES = {
    "s01": "scenes.s01_rencontre",
}


def build(scene_id):
    mod = importlib.import_module(SCENES[scene_id])
    sc = K.reset()
    info = mod.build(sc)
    out_dir = config.FRAMES / scene_id
    out_dir.mkdir(parents=True, exist_ok=True)
    K.setup_render(sc, info["frame_end"], out_dir)
    markers = sorted(sc.timeline_markers, key=lambda m: m.frame)
    if markers:
        sc.camera = markers[0].camera
    sc.frame_set(1)
    blend = config.BLENDS / f"{scene_id}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    tl = dict(scene=scene_id, title=getattr(mod, "TITLE", scene_id), fps=config.FPS,
              frame_end=info["frame_end"], duration=info["duration"], events=info["events"],
              subs=info["subs"], end_title=info.get("title"), quality=config.QUALITY,
              resolution=list(config.PRESET["res"]))
    tdir = config.BUILD / scene_id
    tdir.mkdir(parents=True, exist_ok=True)
    (tdir / "timeline.json").write_text(json.dumps(tl, indent=1, ensure_ascii=False))
    print(f"[build] {scene_id}: {info['frame_end']} images, {info['duration']:.1f} s -> {blend}")
    return sc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scene")
    ap.add_argument("--build-only", action="store_true")
    ap.add_argument("--frames")
    ap.add_argument("--still", help="images isolées, ex. 120,400,800")
    a = ap.parse_args()
    sc = build(a.scene)
    if a.build_only:
        return
    if a.still:
        sc.render.use_overwrite = True
        for f in (int(x) for x in a.still.split(",")):
            sc.frame_set(f)
            sc.render.filepath = str(config.BUILD / a.scene / f"still_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        return
    if a.frames:
        f0, f1 = (int(x) for x in a.frames.split("-"))
        sc.frame_start, sc.frame_end = f0, f1
    t = time.time()
    bpy.ops.render.render(animation=True)
    print(f"[render] terminé en {(time.time() - t) / 60:.1f} min")


if __name__ == "__main__":
    main()
