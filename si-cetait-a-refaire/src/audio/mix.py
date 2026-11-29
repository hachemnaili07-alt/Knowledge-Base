"""Mixage d'une scène à partir de build/<scène>/timeline.json.

Pistes : musique (atténuée automatiquement sous les dialogues), ambiance,
bruitages, voix (légère réverbération de pièce). Sortie : build/<scène>/mix.wav
(48 kHz stéréo) + stems séparés dans build/<scène>/stems/.
"""
import json
import sys
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config  # noqa: E402
from audio import sound as S  # noqa: E402
from audio.tts import read_wav  # noqa: E402

SR = S.SR

SFX = {
    "door_bell": S.door_bell,
    "splash": S.splash,
    "cup_clink": lambda: S.cup_clink(0.6),
    "phone_ding": S.phone_ding,
    "whoosh": S.whoosh,
}


def resample(x, sr):
    if sr == SR:
        return x
    n = int(len(x) * SR / sr)
    return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x)


def write_stereo(path, L, R):
    st = np.stack([L, R], axis=1)
    st = np.clip(st, -1, 1)
    with wave.open(str(path), "w") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())


def mix(scene_id):
    d = config.BUILD / scene_id
    tl = json.loads((d / "timeline.json").read_text())
    n = int((tl["duration"] + 0.5) * SR)
    voice, music, amb, fx = (np.zeros(n) for _ in range(4))

    for e in tl["events"]:
        if e["type"] == "voice":
            x, sr = read_wav(e["path"])
            S.add_at(voice, resample(x, sr) * e.get("gain", 1.0), e["t"])
        elif e["type"] == "sfx" and e["name"] in SFX:
            S.add_at(fx, SFX[e["name"]]() * e.get("gain", 1.0), e["t"])
        elif e["type"] == "steps":
            times = list(np.arange(0, e["t1"] - e["t0"], 0.42))
            S.add_at(fx, S.footsteps(times) * e.get("gain", 1.0), e["t0"])
        elif e["type"] == "music":
            S.add_at(music, S.piano_theme(e["dur"]) * e.get("gain", 1.0), e["t"])
        elif e["type"] == "ambience":
            S.add_at(amb, S.cafe_ambience(e["dur"]) * e.get("gain", 1.0), e["t"])

    voice = S.reverb(voice, seconds=0.6, mix=0.12, seed=2)
    # ducking : musique -8 dB quand quelqu'un parle
    env = np.abs(voice)
    k = int(0.3 * SR)
    env = np.convolve(env, np.ones(k) / k, mode="same")
    duck = 1 - 0.6 * np.clip(env / (env.max() * 0.15 + 1e-9), 0, 1)
    music *= duck

    stems = d / "stems"
    stems.mkdir(exist_ok=True)
    # légère largeur stéréo : musique/ambiance décorrélées, voix au centre
    delay = int(0.012 * SR)
    mus_r = np.concatenate([np.zeros(delay), music[:-delay]])
    amb_r = np.concatenate([amb[delay:], np.zeros(delay)])
    L = voice * 0.9 + music + amb + fx * 0.8
    R = voice * 0.9 + mus_r + amb_r + fx * 0.8
    peak = max(np.abs(L).max(), np.abs(R).max())
    g = 0.89 / peak if peak > 0.89 else 1.0
    write_stereo(d / "mix.wav", L * g, R * g)
    for name, x in (("voix", voice), ("musique", music), ("ambiance", amb), ("bruitages", fx)):
        write_stereo(stems / f"{name}.wav", x * g, x * g)
    print(f"[mix] {scene_id}: {tl['duration']:.1f} s -> {d / 'mix.wav'}")


if __name__ == "__main__":
    mix(sys.argv[1] if len(sys.argv) > 1 else "s01")
