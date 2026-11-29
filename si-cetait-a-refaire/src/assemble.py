"""Assemblage final d'une scène : images + mix audio + sous-titres + titre.

    python3 src/assemble.py s01

Produit dans output/ :
  <scène>.mp4      vidéo H.264 + AAC, sous-titres français incrustés
  <scène>.srt      sous-titres français séparés
Refuse d'assembler s'il manque des images (jamais de vidéo « incomplète »).
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import config  # noqa: E402
from audio.mix import mix  # noqa: E402

FONT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"


def ts(t, sep=","):
    h, r = divmod(max(0.0, t), 3600)
    m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d}{sep}{int(round((s % 1) * 1000)):03d}"


def write_srt(subs, path):
    lines = []
    for i, s in enumerate(subs, 1):
        lines += [str(i), f"{ts(s['t0'])} --> {ts(s['t1'])}", s["text"], ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def title_png(text, size, path, sub=None):
    W, H = size
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT_SERIF, int(H * 0.085))
    tw = d.textlength(text, font=f)
    d.text(((W - tw) / 2, H * 0.42), text, font=f, fill=(244, 232, 214, 255))
    if sub:
        f2 = ImageFont.truetype(FONT_SERIF, int(H * 0.035))
        sw = d.textlength(sub, font=f2)
        d.text(((W - sw) / 2, H * 0.56), sub, font=f2, fill=(200, 185, 165, 255))
    img.save(path)


def assemble(scene_id, name=None):
    d = config.BUILD / scene_id
    tl = json.loads((d / "timeline.json").read_text())
    frames = config.FRAMES / scene_id
    missing = [f for f in range(1, tl["frame_end"] + 1)
               if not (frames / f"f_{f:04d}.png").exists()
               or (frames / f"f_{f:04d}.png").stat().st_size == 0]
    if missing:
        sys.exit(f"[assemble] {len(missing)} images manquantes (ex. {missing[:5]}) : rendu incomplet.")
    mix(scene_id)
    name = name or scene_id
    out = config.OUT / f"{name}.mp4"
    srt = config.OUT / f"{name}.srt"
    write_srt(tl["subs"], srt)
    W, H = tl["resolution"]
    fc = []
    inputs = ["-framerate", str(tl["fps"]), "-i", str(frames / "f_%04d.png"), "-i", str(d / "mix.wav")]
    style = (f"FontName=DejaVu Sans,FontSize=20,PrimaryColour=&H00FFFFFF,OutlineColour=&H80000000,"
             f"BorderStyle=1,Outline=1.5,Shadow=0,MarginV=22")
    v = f"[0:v]subtitles='{srt}':force_style='{style}'"
    et = tl.get("end_title")
    if et:
        png = d / "title.png"
        title_png(et["text"], (W, H), png, "Un film d'animation")
        inputs += ["-loop", "1", "-t", f"{et['t1'] - et['t0']:.2f}", "-i", str(png)]
        dur = et["t1"] - et["t0"]
        v += f",fade=t=out:st={et['t0']:.2f}:d=1.2[base];"
        v += (f"[2:v]format=rgba,fade=t=in:st=0.8:d=1.4:alpha=1,"
              f"fade=t=out:st={dur - 0.8:.2f}:d=0.8:alpha=1,setpts=PTS+{et['t0']:.2f}/TB[ttl];"
              f"[base][ttl]overlay=eof_action=pass[v]")
    else:
        v += "[v]"
    fc.append(v)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(fc),
           "-map", "[v]", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", "18",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
           "-shortest", str(out)]
    subprocess.run(cmd, check=True)
    print(f"[assemble] {out}")
    return out


if __name__ == "__main__":
    assemble(sys.argv[1] if len(sys.argv) > 1 else "s01",
             sys.argv[2] if len(sys.argv) > 2 else None)
