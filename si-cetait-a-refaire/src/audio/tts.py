"""Voix françaises : synthèse locale avec espeak-ng + voix MBROLA.

Aucune API de voix n'est configurée sur cette machine : la synthèse est donc
locale et reste robotique. Le module est conçu pour être remplacé : il suffit
de déposer un enregistrement réel (comédien ou TTS neuronal) dans
build/audio/voices/<id>.wav (ou assets/voices/<id>.wav) et il sera utilisé à
la place, avec la même synchro labiale (calculée à partir du fichier).
"""
import json
import subprocess
import wave
from pathlib import Path

import numpy as np

import config
from bible import CHARACTERS

VOICES = config.AUDIO_BUILD / "voices"
VOICES.mkdir(parents=True, exist_ok=True)
OVERRIDES = config.ROOT / "assets" / "voices"


def read_wav(path):
    with wave.open(str(path)) as w:
        sr = w.getframerate()
        n = w.getnframes()
        ch = w.getnchannels()
        data = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768
    if ch > 1:
        data = data.reshape(-1, ch).mean(axis=1)
    return data, sr


def write_wav(path, data, sr):
    data = np.clip(data, -1, 1)
    with wave.open(str(path), "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((data * 32767).astype(np.int16).tobytes())


def envelope(data, sr, fps=config.FPS):
    hop = sr // fps
    n = int(np.ceil(len(data) / hop))
    env = np.array([np.sqrt(np.mean(data[i * hop:(i + 1) * hop] ** 2) + 1e-12) for i in range(n)])
    if env.max() > 0:
        env = env / np.percentile(env, 95)
    # lissage léger et seuil de silence
    env = np.convolve(env, [0.25, 0.5, 0.25], mode="same")
    env[env < 0.12] = 0
    return [float(min(1.0, e)) for e in env]


def say(line_id, who, text):
    """Génère (ou réutilise) la réplique et renvoie {path, duration, envelope}."""
    out = VOICES / f"{line_id}.wav"
    meta = VOICES / f"{line_id}.json"
    override = OVERRIDES / f"{line_id}.wav"
    src = override if override.exists() else out
    if not override.exists():
        cached = json.loads(meta.read_text()) if meta.exists() else None
        if not out.exists() or not cached or cached.get("text") != text:
            v = CHARACTERS[who]["voice"]
            raw = VOICES / f"{line_id}.raw.wav"
            subprocess.run(["espeak-ng", "-v", v["voice"], "-p", str(v["pitch"]),
                            "-s", str(v["speed"]), "-w", str(raw), text], check=True)
            data, sr = read_wav(raw)
            raw.unlink()
            # adoucit : léger passe-bas + fondu, normalisation
            k = np.ones(3) / 3
            data = np.convolve(data, k, mode="same")
            nz = np.nonzero(np.abs(data) > 0.01)[0]
            if len(nz):
                data = data[max(0, nz[0] - 200): nz[-1] + 800]
            data = data / (np.abs(data).max() + 1e-9) * 0.85
            write_wav(out, data, sr)
    data, sr = read_wav(src)
    info = dict(text=text, who=who, path=str(src), duration=len(data) / sr,
                envelope=envelope(data, sr))
    if not override.exists():
        meta.write_text(json.dumps(dict(text=text)))
    return info
