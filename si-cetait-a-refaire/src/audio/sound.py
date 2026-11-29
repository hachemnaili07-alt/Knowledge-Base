"""Musique et bruitages synthétisés localement (numpy), sans échantillon externe.

- piano(): piano doux par synthèse additive + réverbération à convolution
- Ambiances : café, pluie, ville la nuit
- Bruitages : clochette de porte, éclaboussure, tasse, notification

Tout est déterministe (graines fixes) pour que les rendus soient reproductibles.
"""
import numpy as np

SR = 48000


def _t(d):
    return np.arange(int(d * SR)) / SR


def note_freq(name):
    names = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6,
             "Gb": 6, "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}
    n, o = name[:-1], int(name[-1])
    midi = 12 * (o + 1) + names[n]
    return 440.0 * 2 ** ((midi - 69) / 12)


def piano_note(freq, dur, vel=0.6):
    t = _t(dur + 1.5)
    out = np.zeros_like(t)
    for h, a in enumerate([1.0, 0.45, 0.22, 0.12, 0.07, 0.04], start=1):
        detune = 1 + 0.0007 * h * h
        dec = 1.2 + 0.9 * h + freq / 600
        out += a * np.sin(2 * np.pi * freq * h * detune * t) * np.exp(-dec * t)
    att = np.minimum(1, t / 0.006)
    rel = np.where(t > dur, np.exp(-(t - dur) * 6), 1.0)
    return out * att * rel * vel * (0.9 if freq < 200 else 0.6)


def reverb(x, seconds=2.2, mix=0.28, seed=1):
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    ir = rng.standard_normal(n) * np.exp(-np.linspace(0, 7, n))
    ir[: int(0.012 * SR)] = 0
    ir /= np.sqrt(np.sum(ir ** 2))
    L = len(x) + n
    nfft = 1 << (L - 1).bit_length()
    wet = np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(ir, nfft), nfft)[: len(x)]
    return (1 - mix) * x + mix * wet * 0.6


CHORDS = {
    "F": ["F2", "C3", "F3", "A3", "C4"],
    "C/E": ["E2", "C3", "G3", "C4", "E4"],
    "Dm": ["D2", "A2", "D3", "F3", "A3"],
    "Bb": ["Bb1", "F2", "Bb2", "D3", "F3"],
    "F/A": ["A1", "F2", "C3", "F3", "A3"],
    "Gm7": ["G1", "D2", "F2", "Bb2", "D3"],
    "C": ["C2", "G2", "C3", "E3", "G3"],
    "Am": ["A1", "E2", "A2", "C3", "E3"],
}

THEME = ["F", "C/E", "Dm", "Bb", "F/A", "Gm7", "C", "C"]
MELODY = [  # (temps en noires, note) sur 2 mesures par accord
    [(0, "A4"), (2, "C5"), (3, "A4")], [(0, "G4"), (2, "E4")],
    [(0, "F4"), (1.5, "A4"), (3, "D5")], [(0, "D5"), (2, "C5"), (3, "Bb4")],
    [(0, "A4"), (2, "C5")], [(0, "Bb4"), (1, "A4"), (2, "G4")],
    [(0, "G4"), (2, "E4"), (3, "F4")], [(0, "G4")],
]


def piano_theme(duration, bpm=72, melody_from=1, seed=3, gain=0.18):
    """Thème romantique au piano (arpèges main gauche + mélodie)."""
    beat = 60 / bpm
    bar = 4 * beat
    out = np.zeros(int((duration + 3) * SR))
    rng = np.random.default_rng(seed)

    def add(sig, start):
        i = int(start * SR)
        if i >= len(out):
            return
        j = min(len(out), i + len(sig))
        out[i:j] += sig[: j - i]

    t = 0.0
    k = 0
    while t < duration:
        ch = CHORDS[THEME[k % len(THEME)]]
        # arpège en croches
        pattern = [0, 2, 3, 4, 3, 2, 1, 2]
        for i, p in enumerate(pattern):
            v = 0.42 + rng.uniform(-0.05, 0.05) + (0.12 if i == 0 else 0)
            add(piano_note(note_freq(ch[p]), beat * 1.6, v), t + i * beat / 2)
        if k >= melody_from:
            for b, n in MELODY[k % len(MELODY)]:
                add(piano_note(note_freq(n), beat * 1.5, 0.55), t + b * beat + rng.uniform(0, 0.02))
        t += bar
        k += 1
    out = reverb(out[: int(duration * SR)])
    fade = int(2.5 * SR)
    out[-fade:] *= np.linspace(1, 0, fade)
    out[: int(0.5 * SR)] *= np.linspace(0, 1, int(0.5 * SR))
    return out / (np.abs(out).max() + 1e-9) * gain * 4


def _smooth_noise(n, cutoff_hz, rng):
    """Bruit filtré passe-bas dans le domaine fréquentiel (rapide)."""
    x = rng.standard_normal(n)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    X *= 1 / (1 + (f / cutoff_hz) ** 4)
    y = np.fft.irfft(X, n)
    return y / (np.abs(y).max() + 1e-9)


def cafe_ambience(duration, seed=5, gain=0.06):
    rng = np.random.default_rng(seed)
    n = int(duration * SR)
    room = _smooth_noise(n, 400, rng) * 0.5
    # murmures : bruit bande voix modulé lentement
    voice = _smooth_noise(n, 900, rng) - _smooth_noise(n, 250, rng) * 0.7
    mod = np.interp(np.arange(n), np.linspace(0, n, int(duration * 3) + 2),
                    rng.uniform(0.3, 1.0, int(duration * 3) + 2))
    out = room + voice * mod * 0.8
    out = out / (np.abs(out).max() + 1e-9)
    # tintements de tasses aléatoires
    t = rng.uniform(0.5, 2.5)
    while t < duration - 1:
        add_at(out, cup_clink(rng.uniform(0.15, 0.35), rng), t)
        t += rng.uniform(1.5, 5.0)
    return out * gain * 3


def add_at(buf, sig, t):
    i = int(t * SR)
    if i >= len(buf) or i < 0:
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i]


def cup_clink(vel=0.5, rng=None):
    rng = rng or np.random.default_rng(0)
    t = _t(0.6)
    f = rng.uniform(2400, 3600)
    s = sum(np.sin(2 * np.pi * f * m * t) * np.exp(-t * (18 + 6 * m)) for m in (1, 1.51, 2.32))
    return s * vel * 0.3


def door_bell():
    t = _t(2.5)
    out = np.zeros_like(t)
    for k, f in enumerate([1568, 2093, 1568, 2349]):
        d = k * 0.07
        tt = np.clip(t - d, 0, None)
        out += (t >= d) * (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * f * 2.7 * tt)) \
            * np.exp(-tt * 3.0) * 0.25
    return out


def splash(seed=7):
    rng = np.random.default_rng(seed)
    n = int(0.9 * SR)
    x = _smooth_noise(n, 2500, rng)
    env = np.exp(-np.linspace(0, 9, n)) * np.minimum(1, np.arange(n) / (0.01 * SR))
    drops = np.zeros(n)
    for _ in range(6):
        add_at(drops, cup_clink(0.15, rng) * 0.3, rng.uniform(0.1, 0.6))
    return (x * env * 0.8 + drops)


def whoosh(d=0.5, seed=9):
    rng = np.random.default_rng(seed)
    n = int(d * SR)
    x = _smooth_noise(n, 1200, rng)
    env = np.sin(np.linspace(0, np.pi, n)) ** 2
    return x * env * 0.3


def phone_ding():
    t = _t(0.8)
    return (np.sin(2 * np.pi * 1318.5 * t) * np.exp(-t * 6) * (t < 0.4)
            + np.sin(2 * np.pi * 1760 * np.clip(t - 0.12, 0, None)) * np.exp(-np.clip(t - 0.12, 0, None) * 5)
            * (t >= 0.12)) * 0.25


def footsteps(times, seed=11, gain=0.25):
    """Pas : petits chocs sourds aux instants donnés (secondes, relatifs)."""
    rng = np.random.default_rng(seed)
    out = np.zeros(int((max(times) + 0.5) * SR)) if times else np.zeros(1)
    for t in times:
        n = int(0.12 * SR)
        x = _smooth_noise(n, rng.uniform(500, 900), rng)
        x *= np.exp(-np.linspace(0, 12, n))
        add_at(out, x * gain * rng.uniform(0.7, 1.0), t)
    return out
