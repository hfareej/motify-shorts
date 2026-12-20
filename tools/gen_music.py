"""
Procedurally generates ORIGINAL background music (no samples, no copyright):
  energetic/  - driving beat + bass + arp that BUILDS up in layers
  sad/        - slow, soft plucked-piano arpeggios + string pad + reverb
Run:  python tools/gen_music.py   -> writes mp3s into content/music/<mood>/
"""
import os
import subprocess
import tempfile
import wave

import numpy as np

SR = 44100
OUT = os.path.join(os.path.dirname(__file__), "..", "content", "music")
rng = np.random.default_rng(7)


def hz(m):  # midi note -> Hz
    return 440.0 * 2 ** ((m - 69) / 12)


def adsr(n, a=0.01, d=0.1, s=0.6, r=0.1):
    e = np.ones(n)
    a_n, d_n, r_n = int(a * SR), int(d * SR), int(r * SR)
    a_n = min(a_n, n); e[:a_n] = np.linspace(0, 1, a_n) if a_n else 1
    d_end = min(a_n + d_n, n)
    if d_end > a_n: e[a_n:d_end] = np.linspace(1, s, d_end - a_n)
    e[d_end:] = s
    r_n = min(r_n, n)
    if r_n: e[-r_n:] *= np.linspace(1, 0, r_n)
    return e


def place(buf, sig, start):
    i = int(start * SR)
    if i >= len(buf): return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i]


def saw(f, n):
    t = np.arange(n) / SR
    return 2 * ((t * f) % 1.0) - 1


def lowpass(x, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR)
    y = np.empty_like(x); acc = 0.0
    # vectorised one-pole via lfilter-free loop in chunks (fast enough for 40s)
    for i in range(len(x)):
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y


def reverb(x, secs=1.8, wet=0.3):
    n = int(secs * SR)
    ir = rng.standard_normal(n) * np.exp(-np.linspace(0, 6, n))
    ir[0] = 0
    L = len(x) + n
    y = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(ir, L), L)[: len(x)]
    y /= (np.max(np.abs(y)) + 1e-9)
    return (1 - wet) * x + wet * y * np.max(np.abs(x))


def kick(): 
    n = int(0.28 * SR); t = np.arange(n) / SR
    f = 50 + 110 * np.exp(-t * 28)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)


def hat():
    n = int(0.05 * SR); t = np.arange(n) / SR
    x = rng.standard_normal(n); x = np.diff(x, prepend=0)
    return x * np.exp(-t * 90) * 0.5


def clap():
    n = int(0.18 * SR); t = np.arange(n) / SR
    x = rng.standard_normal(n)
    return x * (np.exp(-t * 28) + 0.6 * np.exp(-((t - 0.012) ** 2) * 9e4)) * 0.6


def riser(secs):
    n = int(secs * SR); t = np.linspace(0, 1, n)
    return rng.standard_normal(n) * t ** 2 * 0.35


def finalize(x, name, mood, fade=1.5):
    f = int(fade * SR)
    x[:int(0.05 * SR)] *= np.linspace(0, 1, int(0.05 * SR))
    x[-f:] *= np.linspace(1, 0, f)
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.9
    d = os.path.join(OUT, mood); os.makedirs(d, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        wp = tf.name
    with wave.open(wp, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())
    out = os.path.join(d, name + ".mp3")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wp, "-codec:a", "libmp3lame", "-qscale:a", "3", out], check=True)
    os.remove(wp); print("wrote", out)


# ---------------------------------------------------------------- ENERGETIC
def energetic(name, bpm, root, prog, dur=40):
    beat = 60 / bpm; bar = beat * 4
    buf = np.zeros(int(dur * SR))
    bars = int(dur / bar)
    k, h, c = kick(), hat(), clap()
    for b in range(bars):
        chord_root = root + prog[(b // 2) % len(prog)]
        t0 = b * bar
        layer = 0 if b < 2 else (1 if b < 5 else 2)   # build-up
        # pad (always, swells in)
        n = int(bar * SR)
        pad = sum(saw(hz(chord_root + iv), n) for iv in (0, 3, 7, 12)) / 4
        pad = lowpass(pad, 1200 + 250 * b) * adsr(n, 0.2, 0.2, 0.8, 0.3) * (0.10 + 0.01 * min(b, 10))
        place(buf, pad, t0)
        # arp 16ths
        for s in range(16):
            if layer == 0 and s % 2: continue
            note = chord_root + 12 + (0, 3, 7, 12, 7, 3, 10, 5)[s % 8]
            m = int(0.14 * SR)
            pl = saw(hz(note), m) * np.exp(-np.arange(m) / SR * 14) * (0.13 + 0.02 * layer)
            place(buf, lowpass(pl, 3500), t0 + s * beat / 4)
        if layer >= 1:
            for q in range(4):
                place(buf, k * 0.95, t0 + q * beat)
                place(buf, h * 0.55, t0 + q * beat + beat / 2)
        if layer >= 2:
            for q in (1, 3): place(buf, c * 0.55, t0 + q * beat)
            for e in range(8):  # driving 8th bass
                m = int(beat / 2 * SR)
                bs = np.sin(2 * np.pi * hz(chord_root - 12) * np.arange(m) / SR)
                place(buf, bs * adsr(m, .005, .05, .7, .04) * 0.42, t0 + e * beat / 2)
            for s in range(16): place(buf, h * 0.25, t0 + s * beat / 4)
        if b == 4:  # riser into the drop
            rs = riser(bar); place(buf, lowpass(rs, 6000), t0)
    return finalize(reverb(buf, 0.9, 0.14), name, "energetic")


# --------------------------------------------------------------------- SAD
def sad(name, bpm, root, prog, dur=40):
    beat = 60 / bpm; bar = beat * 4
    buf = np.zeros(int(dur * SR)); bars = int(dur / bar)
    for b in range(bars):
        cr = root + prog[b % len(prog)]
        t0 = b * bar
        n = int((bar + 0.6) * SR)
        pad = sum(saw(hz(cr + iv - 12), n) for iv in (0, 3, 7, 10)) / 4
        pad = lowpass(pad, 700) * adsr(n, 1.0, 0.5, 0.8, 1.2) * 0.16
        place(buf, pad, t0)
        # soft piano-like plucks, slow arpeggio (8ths)
        pat = (0, 7, 12, 15, 12, 7, 3, 7)
        for s, iv in enumerate(pat):
            m = int(1.6 * SR); t = np.arange(m) / SR
            f = hz(cr + 12 + iv)
            tone = (np.sin(2 * np.pi * f * t) + 0.45 * np.sin(4 * np.pi * f * t)
                    + 0.2 * np.sin(6 * np.pi * f * t)) * np.exp(-t * 2.6)
            tone *= 0.22 * (1.0 if s % 4 == 0 else 0.75)
            place(buf, tone, t0 + s * beat / 2 + rng.uniform(0, 0.012))
        if b % 2 == 0:  # low melody note
            m = int(2 * bar * SR // 2); t = np.arange(m) / SR
            place(buf, np.sin(2 * np.pi * hz(cr - 12) * t) * np.exp(-t * 0.9) * 0.3, t0)
    return finalize(reverb(buf, 2.6, 0.38), name, "sad", fade=2.5)


if __name__ == "__main__":
    # energetic: (name, bpm, root midi, chord-root offsets per 2 bars)
    energetic("drive_am", 128, 57, [0, -4, -2, -5])      # A minor feel
    energetic("rise_fm", 124, 53, [0, 3, -2, 5])
    energetic("push_dm", 132, 50, [0, -2, 3, -4])
    energetic("fire_em", 126, 52, [0, -4, -5, -2])
    sad("rain_am", 66, 57, [0, -4, -9, -7])
    sad("empty_dm", 62, 50, [0, -2, -4, -5])
    sad("fade_em", 70, 52, [0, -4, -2, -7])
    sad("goodbye_cm", 64, 48, [0, -3, -7, -5])
