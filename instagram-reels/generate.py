#!/usr/bin/env python3
"""Génère des réels Instagram verticaux (1080x1920, 30 i/s, MP4 H.264 + AAC).

Usage :
    python3 generate.py            # génère les 5 réels dans videos/
    python3 generate.py 2          # génère seulement le réel n°2
    python3 generate.py --preview  # images de contrôle seulement (pas de vidéo)

Dépendances : Python 3, Pillow, numpy, ffmpeg, polices Inter et JetBrains Mono.
"""
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from reels import HANDLE, REELS

W, H = 1080, 1920
FPS = 30
HOOK_DUR = 3.2
TIP_DUR = 4.6
CTA_DUR = 3.4
SR = 44100

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "videos")
COVER_DIR = os.path.join(HERE, "covers")

INTER = "/usr/share/fonts/opentype/inter/"
JB = "/usr/share/fonts/truetype/jetbrains-mono/"


def font(path, size, _cache={}):
    key = (path, size)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(path, size)
    return _cache[key]


F_HOOK = font(INTER + "InterDisplay-Black.otf", 104)
F_SUB = font(INTER + "Inter-SemiBold.otf", 46)
F_PILL = font(INTER + "Inter-Bold.otf", 34)
F_NUM = font(INTER + "InterDisplay-Black.otf", 200)
F_NUM_SM = font(INTER + "InterDisplay-Bold.otf", 64)
F_DESC = font(INTER + "Inter-Bold.otf", 64)
F_CMD = font(JB + "JetBrainsMono-Bold.ttf", 48)
F_BAR = font(JB + "JetBrainsMono-Medium.ttf", 28)
F_CTA = font(INTER + "InterDisplay-Black.otf", 96)
F_CTA_ITEM = font(INTER + "Inter-Bold.otf", 50)

WHITE = (245, 247, 250)
GREY = (139, 148, 158)
CARD = (22, 27, 34)
CARD_BAR = (33, 38, 46)
GREEN = (63, 220, 120)
WARN = (255, 196, 61)
BG_TOP = (9, 12, 20)


# ---------------------------------------------------------------- helpers
def ease_out(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def ease_back(x):
    x = max(0.0, min(1.0, x))
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def clamp01(x):
    return max(0.0, min(1.0, x))


def mix(c1, c2, a):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * a) for i in range(3))


def text_w(f, s):
    return f.getlength(s)


def wrap(f, text, max_w):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        trial = (cur + " " + w_).strip()
        if text_w(f, trial) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines


_mask_cache = {}


def draw_text(img, xy, text, f, fill, alpha=1.0, anchor="la", scale=1.0):
    """Texte avec opacité (et échelle optionnelle) collé via un masque."""
    if alpha <= 0.01 or not text:
        return
    key = (text, id(f))
    if key not in _mask_cache:
        l, t, r, b = f.getbbox(text, anchor="ls")
        asc, desc = f.getmetrics()
        m = Image.new("L", (int(r - min(l, 0)) + 4, asc + desc + 4), 0)
        ImageDraw.Draw(m).text((-min(l, 0) + 2, asc + 2), text, font=f, fill=255, anchor="ls")
        _mask_cache[key] = m
    m = _mask_cache[key]
    if scale != 1.0:
        m = m.resize((max(1, int(m.width * scale)), max(1, int(m.height * scale))), Image.BILINEAR)
    if alpha < 1.0:
        m = m.point(lambda v: int(v * alpha))
    x, y = xy
    if anchor[0] == "m":
        x -= m.width / 2
    elif anchor[0] == "r":
        x -= m.width
    if anchor[1] == "m":
        y -= m.height / 2
    img.paste(fill, (int(x), int(y), int(x) + m.width, int(y) + m.height), m)


def overlay_rect(img, box, radius, fill, alpha=1.0):
    """Rectangle arrondi semi-transparent."""
    if alpha <= 0.01:
        return
    x0, y0, x1, y1 = [int(v) for v in box]
    if x1 - x0 < 2 or y1 - y0 < 2:
        return
    radius = min(radius, (x1 - x0) // 2, (y1 - y0) // 2)
    m = Image.new("L", (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, x1 - x0 - 1, y1 - y0 - 1), radius, fill=int(255 * alpha))
    img.paste(fill, (x0, y0, x1, y1), m)


def make_background(accent):
    """Dégradé sombre teinté de la couleur d'accent + grille de points + halo."""
    y = np.linspace(0, 1, H)[:, None]
    top = np.array(BG_TOP, float)
    bottom = np.array(mix(BG_TOP, accent, 0.22), float)
    grad = top + (bottom - top) * (y ** 1.6)[..., None]
    arr = np.repeat(grad, W, axis=1)
    # halo d'accent en haut à droite
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt((xx - 900) ** 2 + (yy - 300) ** 2)
    halo = np.clip(1 - d / 900, 0, 1) ** 2 * 0.18
    arr = arr + (np.array(accent, float) - arr) * halo[..., None]
    img = Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(img)
    dot = mix(BG_TOP, (255, 255, 255), 0.07)
    for gy in range(40, H, 60):
        for gx in range(30, W, 60):
            dr.ellipse((gx - 2, gy - 2, gx + 2, gy + 2), fill=dot)
    return img


# ---------------------------------------------------------------- layout
def cmd_lines(cmd, max_w):
    """Découpe la commande en lignes qui tiennent dans la carte terminal."""
    out = []
    for raw in cmd.split("\n"):
        if text_w(F_CMD, "$ " + raw) <= max_w:
            out.append(raw)
            continue
        cur = ""
        for part in raw.split(" "):
            trial = (cur + " " + part).strip() if cur else part
            if text_w(F_CMD, "$ " + trial) <= max_w:
                cur = trial
            else:
                out.append(cur)
                cur = "  " + part
        out.append(cur)
    return out


def is_shell(cmd):
    return "\n" not in cmd and not cmd.startswith("[")


def card_title(cmd):
    if "\n" in cmd:
        return "~/.ssh/config"
    return "bash — terminal"


# ---------------------------------------------------------------- scenes
def draw_header(img, reel, t, total, tip_idx):
    acc = reel["accent"]
    a = ease_out(t / 0.5)
    label = reel["topic"]
    pw = text_w(F_PILL, label) + 64
    overlay_rect(img, (80, 230, 80 + pw, 296), 33, acc, a)
    draw_text(img, (80 + pw / 2, 263), label, F_PILL, (255, 255, 255), a, anchor="mm")
    draw_text(img, (80 + pw + 24, 263), "Astuce DevOps", F_PILL, GREY, a, anchor="lm")
    # barre de progression des astuces
    if tip_idx is not None:
        seg_w, gap, x = (920 - 4 * 14) / 5, 14, 80
        for i in range(5):
            x0 = x + i * (seg_w + gap)
            overlay_rect(img, (x0, 330, x0 + seg_w, 340), 5, (255, 255, 255), 0.15)
            if i < tip_idx[0]:
                fill = 1.0
            elif i == tip_idx[0]:
                fill = clamp01(tip_idx[1])
            else:
                fill = 0
            if fill > 0:
                overlay_rect(img, (x0, 330, x0 + max(10, seg_w * fill), 340), 5, acc, 1.0)


def scene_hook(img, reel, lt):
    acc = reel["accent"]
    # icône terminal "$_"
    s = ease_back(lt / 0.5)
    if s > 0:
        size = 170 * s
        cx, cy = 540, 620
        overlay_rect(img, (cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2), int(40 * s), acc)
        blink = 1.0 if int(lt * 2.5) % 2 == 0 else 0.25
        draw_text(img, (cx - 8, cy), "$", F_NUM_SM, (255, 255, 255), 1, anchor="rm", scale=s)
        draw_text(img, (cx + 4, cy + 4), "_", F_NUM_SM, (255, 255, 255), blink, anchor="lm", scale=s)
    lines = wrap(F_HOOK, reel["hook"], 900)
    lh = 118
    y0 = 880
    for i, line in enumerate(lines):
        p = ease_out((lt - 0.25 - i * 0.14) / 0.45)
        draw_text(img, (540, y0 + i * lh + (1 - p) * 60), line, F_HOOK, WHITE, p, anchor="ma")
    # soulignement accent
    yb = y0 + len(lines) * lh + 40
    p = ease_out((lt - 0.8) / 0.5)
    if p > 0:
        overlay_rect(img, (540 - 160 * p, yb, 540 + 160 * p, yb + 12), 6, acc)
    p = ease_out((lt - 1.1) / 0.5)
    for i, line in enumerate(wrap(F_SUB, reel["hook_sub"], 860)):
        draw_text(img, (540, yb + 60 + i * 60 + (1 - p) * 30), line, F_SUB, GREY, p, anchor="ma")
    # sortie
    return lines


def scene_tip(img, reel, idx, lt):
    acc = reel["accent"]
    cmd, desc = reel["tips"][idx]
    warn = desc.startswith("!")
    desc = desc.lstrip("!")
    out = clamp01((lt - (TIP_DUR - 0.3)) / 0.3)  # fondu de sortie
    vis = 1 - out
    slide = (1 - ease_out(lt / 0.45)) * 700 - out * 120

    # grand numéro
    pn = ease_back((lt - 0.05) / 0.45)
    num = f"{idx + 1:02d}"
    draw_text(img, (80 + slide * 0.4, 430), num, F_NUM, acc, vis * clamp01(pn), scale=max(0.01, pn))
    nw = text_w(F_NUM, num) * max(0.01, pn)
    draw_text(img, (80 + nw + 16 + slide * 0.4, 550), "/05", F_NUM_SM, GREY, vis * clamp01(pn))

    # carte terminal
    inner = 920 - 2 * 46
    lines = cmd_lines(cmd, inner)
    shell = is_shell(cmd)
    lh = 66
    cx0, cy0 = 80 + slide, 720
    ch = 78 + 50 + len(lines) * lh + 34
    overlay_rect(img, (cx0 + 8, cy0 + 14, cx0 + 928, cy0 + ch + 14), 28, (0, 0, 0), 0.35 * vis)
    overlay_rect(img, (cx0, cy0, cx0 + 920, cy0 + ch), 28, CARD, vis)
    overlay_rect(img, (cx0, cy0, cx0 + 920, cy0 + 78), 28, CARD_BAR, vis)
    overlay_rect(img, (cx0, cy0 + 50, cx0 + 920, cy0 + 78), 0, CARD_BAR, vis)
    for k, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        overlay_rect(img, (cx0 + 36 + k * 38, cy0 + 28, cx0 + 58 + k * 38, cy0 + 50), 11, c, vis)
    draw_text(img, (cx0 + 460, cy0 + 39), card_title(cmd), F_BAR, GREY, vis, anchor="mm")
    overlay_rect(img, (cx0, cy0 + ch - 8, cx0 + 920, cy0 + ch), 4, acc, vis * 0.9)

    # frappe au clavier
    total_chars = sum(len(l) for l in lines)
    t0, type_dur = 0.45, min(1.5, 0.05 * total_chars + 0.2)
    shown = int(total_chars * clamp01((lt - t0) / type_dur))
    y = cy0 + 78 + 50
    remaining = shown
    cursor_pos = None
    for i, line in enumerate(lines):
        x = cx0 + 46
        if shell and i == 0:
            draw_text(img, (x, y), "$", F_CMD, GREEN, vis)
            x += text_w(F_CMD, "$ ")
        elif shell:
            x += text_w(F_CMD, "  ")
        part = line[: max(0, remaining)]
        remaining -= len(line)
        color = acc if (not shell and i == 0 and "\n" in cmd) else WHITE
        if part.strip():
            draw_text(img, (x, y), part, F_CMD, color, vis)
        if cursor_pos is None and (remaining < 0 or i == len(lines) - 1):
            cursor_pos = (x + text_w(F_CMD, part), y)
        y += lh
    if cursor_pos and vis > 0:
        typing = lt < t0 + type_dur
        if typing or int(lt * 2.4) % 2 == 0:
            cx, cyy = cursor_pos
            overlay_rect(img, (cx + 4, cyy + 6, cx + 30, cyy + 58), 3, acc, vis)

    # explication
    dy0 = cy0 + ch + 80
    dt = t0 + type_dur + 0.1
    dlines = wrap(F_DESC, desc, 900 if not warn else 820)
    for i, line in enumerate(dlines):
        p = ease_out((lt - dt - i * 0.08) / 0.4)
        xoff = 0
        if warn:
            xoff = 80
        draw_text(img, (80 + xoff + slide * 0.6, dy0 + i * 82 + (1 - p) * 40), line, F_DESC,
                  WHITE, p * vis)
    if warn:
        p = ease_back((lt - dt) / 0.4)
        if p > 0:
            s = 56 * p
            overlay_rect(img, (80 + slide * 0.6, dy0 + 8, 80 + s + slide * 0.6, dy0 + 8 + s), int(14 * p), WARN, vis)
            draw_text(img, (80 + 28 * p + slide * 0.6, dy0 + 8 + 28 * p), "!", F_DESC, BG_TOP, vis,
                      anchor="mm", scale=max(0.01, p * 0.85))
    return (t0, type_dur, total_chars)


def scene_cta(img, reel, lt):
    acc = reel["accent"]
    p = ease_back(lt / 0.5)
    lines = wrap(F_CTA, "Tu les connaissais toutes ?", 900)
    for i, line in enumerate(lines):
        draw_text(img, (540, 560 + i * 110), line, F_CTA, WHITE, clamp01(p), anchor="ma",
                  scale=max(0.01, 0.8 + 0.2 * p))
    items = [
        ("1", "Enregistre ce réel pour plus tard"),
        ("2", "Partage-le à un collègue"),
        ("3", "Abonne-toi : une astuce DevOps par jour"),
    ]
    y = 560 + len(lines) * 110 + 120
    for i, (n, txt) in enumerate(items):
        q = ease_out((lt - 0.45 - i * 0.2) / 0.45)
        x = 100 + (1 - q) * 120
        overlay_rect(img, (x, y - 4, x + 920 - 40, y + 116), 30, CARD, q)
        overlay_rect(img, (x + 22, y + 20, x + 98, y + 96), 22, acc, q)
        draw_text(img, (x + 60, y + 58), n, F_CTA_ITEM, (255, 255, 255), q, anchor="mm")
        for j, l in enumerate(wrap(F_CTA_ITEM, txt, 720)[:2]):
            draw_text(img, (x + 126, y + 58 + (j - 0.5 * (len(wrap(F_CTA_ITEM, txt, 720)[:2]) - 1)) * 54),
                      l, F_CTA_ITEM, WHITE, q, anchor="lm")
        y += 150
    if HANDLE:
        q = ease_out((lt - 1.2) / 0.5)
        draw_text(img, (540, y + 50), HANDLE, F_SUB, acc, q, anchor="ma")


# ---------------------------------------------------------------- timeline
def duration():
    return HOOK_DUR + 5 * TIP_DUR + CTA_DUR


def render_frame(reel, bg, t):
    img = bg.copy()
    total = duration()
    if t < HOOK_DUR:
        lt = t
        fade = clamp01((HOOK_DUR - lt) / 0.3)
        layer = bg.copy()
        scene_hook(layer, reel, lt)
        img = Image.blend(bg, layer, fade) if fade < 1 else layer
        draw_header(img, reel, t, total, None)
    elif t < HOOK_DUR + 5 * TIP_DUR:
        idx = int((t - HOOK_DUR) // TIP_DUR)
        lt = t - HOOK_DUR - idx * TIP_DUR
        scene_tip(img, reel, idx, lt)
        draw_header(img, reel, t, total, (idx, lt / TIP_DUR))
    else:
        lt = t - HOOK_DUR - 5 * TIP_DUR
        scene_cta(img, reel, lt)
        draw_header(img, reel, t, total, (5, 0))
    return img


# ---------------------------------------------------------------- audio
def synth_audio(reel, path):
    """Petit beat lo-fi + clics de clavier synchronisés + whoosh aux transitions."""
    total = duration()
    n = int(total * SR)
    out = np.zeros(n)
    rng = np.random.default_rng(42)
    tt = np.arange(n) / SR

    # beat 96 BPM
    beat = 60 / 96
    kick_len = int(0.25 * SR)
    kt = np.arange(kick_len) / SR
    kick = np.sin(2 * np.pi * (50 + 90 * np.exp(-kt * 30)) * kt) * np.exp(-kt * 14)
    hat_len = int(0.05 * SR)
    hat = rng.standard_normal(hat_len) * np.exp(-np.arange(hat_len) / SR * 90)
    hat = np.diff(hat, prepend=0)  # passe-haut grossier
    b = 0.0
    k = 0
    while b < total - 0.3:
        i = int(b * SR)
        if k % 2 == 0:
            seg = kick[: n - i]
            out[i:i + len(seg)] += 0.35 * seg
        j = int((b + beat / 2) * SR)
        if j < n:
            seg = hat[: n - j]
            out[j:j + len(seg)] += 0.06 * seg
        b += beat
        k += 1

    # nappe douce (accord mineur), suit la tonalité de chaque réel
    base = 110 * 2 ** ((sum(reel["accent"]) % 5) / 12)
    pad = sum(np.sin(2 * np.pi * base * r * tt) for r in (1, 1.189, 1.498, 2))
    pad *= 0.025 * (0.6 + 0.4 * np.sin(2 * np.pi * tt / 4))
    out += pad

    # clics de clavier pendant la frappe
    click_len = int(0.018 * SR)
    for idx, (cmd, _) in enumerate(reel["tips"]):
        lines = cmd_lines(cmd, 920 - 2 * 46)
        chars = sum(len(l) for l in lines)
        t0, td = 0.45, min(1.5, 0.05 * chars + 0.2)
        start = HOOK_DUR + idx * TIP_DUR + t0
        for c in range(chars):
            ts = start + td * c / chars + rng.uniform(-0.006, 0.006)
            i = int(ts * SR)
            click = rng.standard_normal(click_len) * np.exp(-np.arange(click_len) / SR * 400)
            click = np.diff(click, prepend=0)
            out[i:i + click_len] += 0.12 * rng.uniform(0.6, 1.0) * click[: n - i]

    # whoosh aux transitions
    wl = int(0.4 * SR)
    wn = rng.standard_normal(wl)
    env = np.sin(np.linspace(0, np.pi, wl)) ** 2
    whoosh = np.convolve(wn, np.ones(30) / 30, mode="same") * env
    for ts in [HOOK_DUR + i * TIP_DUR - 0.15 for i in range(6)]:
        i = int(ts * SR)
        out[i:i + wl] += 0.5 * whoosh[: n - i]

    # fondu entrée/sortie + normalisation
    fade = int(0.4 * SR)
    out[:fade] *= np.linspace(0, 1, fade)
    out[-fade:] *= np.linspace(1, 0, fade)
    out = out / (np.abs(out).max() + 1e-9) * 0.8
    pcm = (out * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


# ---------------------------------------------------------------- main
def render_reel(reel, preview=False):
    bg = make_background(reel["accent"])
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(COVER_DIR, exist_ok=True)
    cover = render_frame(reel, bg, HOOK_DUR - 0.5)
    cover.save(os.path.join(COVER_DIR, reel["slug"] + ".png"))
    if preview:
        return
    wav = os.path.join(OUT_DIR, reel["slug"] + ".wav")
    mp4 = os.path.join(OUT_DIR, reel["slug"] + ".mp4")
    synth_audio(reel, wav)
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", wav,
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-profile:v", "high", "-c:a", "aac", "-b:a", "128k", "-shortest",
        "-movflags", "+faststart", mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    frames = int(duration() * FPS)
    for f in range(frames):
        proc.stdin.write(render_frame(reel, bg, f / FPS).tobytes())
    proc.stdin.close()
    proc.wait()
    os.remove(wav)
    if proc.returncode != 0:
        raise SystemExit(f"ffmpeg a échoué pour {reel['slug']}")
    print(f"OK  {mp4}  ({duration():.1f} s)")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    preview = "--preview" in sys.argv
    selected = [REELS[int(a) - 1] for a in args] if args else REELS
    for r in selected:
        render_reel(r, preview)
