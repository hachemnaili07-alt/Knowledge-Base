"""Soundtrack for the One Shape loop.

1. Compose an original 120 BPM track (so it is royalty-free by construction) with a pickup before bar 1.
2. Analyse it with numpy only: onset envelope -> tempo by autocorrelation -> beat phase -> downbeat.
3. Cut 7 bars starting on the measured downbeat, wrapped so the loop is seamless.
4. Place every UI sound so that its *measured* peak lands on its UI event.

    python3 audio.py <out_dir>
"""
import sys, wave
import numpy as np

SR = 48000
rng = np.random.default_rng(7)
out_dir = sys.argv[1] if len(sys.argv) > 1 else '.'

# ───────────── 1. compose ─────────────
BPM, BEATS = 120, 28
B = 60 / BPM
PICKUP = 0.83                     # odd offset on purpose: the analysis has to find bar 1
LOOP = BEATS * B
n_song = int(SR * (PICKUP + 2 * LOOP + 1))
song = np.zeros(n_song)

def add(buf, t, x, gain=1.0):
    i = int(round(t * SR))
    j = min(len(buf), i + len(x))
    if j > i: buf[i:j] += gain * x[:j - i]

def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)

def kick():
    n = int(0.45 * SR); t = np.arange(n) / SR
    f = 46 + 110 * np.exp(-t * 32)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.2) + 0.25 * np.tanh(rng.standard_normal(n) * env(n, 0, 0.004))

def clap():
    n = int(0.25 * SR); x = rng.standard_normal(n)
    x = np.convolve(x, [1, -0.6], 'same')
    e = sum(env(n, 0.0005, 0.012) * (np.arange(n) >= k * 0.009 * SR) for k in range(3)) + 0.6 * env(n, 0.002, 0.07)
    return 0.45 * x * e

def hat(open_=False):
    n = int((0.22 if open_ else 0.05) * SR); x = rng.standard_normal(n)
    x = x - np.convolve(x, np.ones(6) / 6, 'same')
    return 0.22 * x * env(n, 0.0005, 0.07 if open_ else 0.012)

def tone(freq, dur, kind='saw', a=0.005, d=0.3):
    n = int(dur * SR); t = np.arange(n) / SR
    ph = (freq * t) % 1
    if kind == 'saw':
        x = sum(np.sin(2 * np.pi * freq * k * t) / k for k in range(1, 9))
    elif kind == 'sq':
        x = sum(np.sin(2 * np.pi * freq * k * t) / k for k in range(1, 9, 2))
    else:
        x = np.sin(2 * np.pi * freq * t)
    return x * env(n, a, d)

def lp(x, k=6):
    return np.convolve(x, np.ones(k) / k, 'same')

hz = lambda m: 440 * 2 ** ((m - 69) / 12)
# A minor: Am  F  C  G  Am  F  E   (one chord per bar)
CHORDS = [[57, 60, 64], [53, 57, 60], [55, 60, 64], [55, 59, 62], [57, 60, 64], [53, 57, 60], [52, 56, 59]]

def compose(buf, t0):
    for bar in range(7):
        ch = CHORDS[bar]
        for beat in range(4):
            tb = t0 + (bar * 4 + beat) * B
            add(buf, tb, kick(), 0.9)
            if beat in (1, 3): add(buf, tb, clap(), 0.8)
            for s in range(4):
                add(buf, tb + s * B / 4, hat(open_=(s == 2)), 0.5 + 0.5 * (s == 2))
            # offbeat bass, root
            add(buf, tb + B / 2, lp(tone(hz(ch[0] - 24), B / 2 * 0.9, 'sq', 0.003, 0.18), 10), 0.32)
            # sixteenth pluck arpeggio
            for s in range(4):
                m = ch[(beat * 4 + s) % 3] + 12 * ((s + beat) % 2)
                add(buf, tb + s * B / 4, lp(tone(hz(m), 0.2, 'saw', 0.002, 0.06), 4), 0.07)
        # soft pad per bar
        pad = sum(lp(tone(hz(m), 4 * B, 'saw', 0.25, 1.6), 18) for m in ch)
        add(buf, t0 + bar * 4 * B, pad, 0.035)
        if bar == 0:  # crash on bar 1
            n = int(1.2 * SR); add(buf, t0, rng.standard_normal(n) * env(n, 0.001, 0.4) * 0.12)
    # fill into the loop point: snare roll on the last beat
    for s in range(4): add(buf, t0 + (BEATS - 1) * B + s * B / 4, clap(), 0.35 + 0.15 * s)

# pickup: a short noise riser, then two passes of the 7-bar phrase
n = int(PICKUP * SR); r = rng.standard_normal(n) * np.linspace(0, 1, n) ** 2
add(song, 0, lp(r, 3) * 0.12)
compose(song, PICKUP); compose(song, PICKUP + LOOP)
song /= np.max(np.abs(song)) * 1.12

# ───────────── 2. analyse (numpy only) ─────────────
hop, nfft = 480, 2048                                   # 100 frames per second
frames = np.lib.stride_tricks.sliding_window_view(np.pad(song, (nfft // 2, nfft)), nfft)[::hop]
spec = np.abs(np.fft.rfft(frames * np.hanning(nfft), axis=1))
logs = np.log1p(spec * 10)
flux = np.maximum(0, np.diff(logs, axis=0, prepend=logs[:1])).sum(1)
low = np.maximum(0, np.diff(logs[:, :12], axis=0, prepend=logs[:1, :12])).sum(1)   # < ~280 Hz: kick band
fps = SR / hop
onset = flux - np.convolve(flux, np.ones(16) / 16, 'same'); onset = np.maximum(onset, 0)

# tempo: autocorrelation peak between 90 and 160 BPM
ac = np.correlate(onset - onset.mean(), onset - onset.mean(), 'full')[len(onset) - 1:]
lags = np.arange(len(ac)); lo, hi = int(fps * 60 / 160), int(fps * 60 / 90)
lag = lo + np.argmax(ac[lo:hi])
# refine to sub-frame with a parabola
y0, y1, y2 = ac[lag - 1], ac[lag], ac[lag + 1]
lag_f = lag + 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2)
bpm = 60 * fps / lag_f
period = lag_f / fps

# beat phase: comb that maximises onset energy
phases = np.arange(0, period, 1 / fps / 4)
def comb(sig, ph):
    idx = np.round((ph + np.arange(0, len(sig) / fps - period, period)) * fps).astype(int)
    return sig[idx[idx < len(sig)]].sum()
phase = phases[np.argmax([comb(onset, p) for p in phases])]
beats = phase + np.arange(0, len(song) / SR / period) * period
# downbeat: the beat of the bar with most kick-band energy over the whole song (kick + bass + crash on bar 1)
lowb = np.array([low[int(round(b * fps))] if int(round(b * fps)) < len(low) else 0 for b in beats])
bar_phase = int(np.argmax([lowb[k::4].sum() + 2 * lowb[k::28].sum() for k in range(4)]))
first_down = beats[bar_phase]
# the first downbeat after the pickup
while first_down < 0.3: first_down += 4 * period
# refine to the sample: STFT frames are ~20 ms wide, so snap to the transient in the waveform itself
w0 = int((first_down - 0.04) * SR); seg = np.abs(song[w0:w0 + int(0.08 * SR)])
envs = np.convolve(seg, np.ones(48) / 48, 'same')
first_down = (w0 + np.argmax(envs > 0.5 * envs.max())) / SR
print(f'tempo {bpm:.2f} BPM, beat {period*1000:.1f} ms, first downbeat {first_down:.3f}s (true {PICKUP:.3f}s)')

# ───────────── 3. cut the loop on the measured grid ─────────────
L = int(round(28 * period * SR))
i0 = int(round(first_down * SR))
loop = song[i0:i0 + L].copy()
# wrap the tail of the phrase (fill + decays from pass 2) onto the head so the loop is seamless
tail = song[i0 + L:i0 + L + int(0.2 * SR)] * np.linspace(1, 0, int(0.2 * SR))

# ───────────── 4. UI sounds placed by their measured peak ─────────────
def click():
    n = int(0.06 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 2600 * t) * env(n, 0.0004, 0.006) + 0.5 * rng.standard_normal(n) * env(n, 0.0002, 0.002)) * 0.5
def tick():
    n = int(0.04 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * 4200 * t) * env(n, 0.0003, 0.004) * 0.28
def morph():
    n = int(0.16 * SR); t = np.arange(n) / SR
    f = 520 * np.exp(-t * 9) + 140
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.012, 0.05) * 0.35
def chime():
    return 0.22 * (tone(hz(88), 0.5, 'sine', 0.002, 0.18) + 0.7 * np.pad(tone(hz(93), 0.43, 'sine', 0.002, 0.2), (int(0.07 * SR), 0)))

S = {'click': click(), 'tick': tick(), 'morph': morph(), 'chime': chime()}
peak = {k: int(np.argmax(np.abs(v))) for k, v in S.items()}   # measured, not assumed

beat = lambda b: b * period
EV = [('click', 0.5), ('chime', 1.5), ('morph', 2.0), ('morph', 2.5), ('click', 3.0), ('click', 3.5), ('click', 4.5),
      ('morph', 5.0), ('click', 5.5), ('tick', 6.0), ('tick', 6.5), ('click', 7.0), ('morph', 7.5), ('click', 8.0),
      ('morph', 8.5), ('click', 9.0), ('click', 9.5), ('morph', 10.0), ('tick', 11.0), ('morph', 11.5), ('click', 12.0),
      ('tick', 12.25), ('tick', 12.375), ('tick', 12.5), ('tick', 12.625), ('click', 13.0), ('morph', 13.5)]
ui = np.zeros(L + SR)
for name, t in EV:
    t = t / 0.5 * period                  # UI timeline is in beats of 0.5 s → measured grid
    add(ui, t - peak[name] / SR, S[name], 1.0)
ui_wrap = ui[L:]; ui = ui[:L]; ui[:len(ui_wrap)] += ui_wrap

mix = loop * 0.85 + ui
mix[:len(tail)] += tail * 0.85
mix /= max(1.0, np.max(np.abs(mix)) * 1.05)

def write(path, x):
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())
write(f'{out_dir}/song-120bpm.wav', song)
write(f'{out_dir}/soundtrack.wav', mix)
print('wrote', f'{out_dir}/soundtrack.wav', f'{len(mix)/SR:.3f}s')
