"""Synthesize 42 bars and export matching animation envelopes. Run in a temporary directory."""
import numpy as np
from scipy.signal import butter, sosfilt
from scipy.io.wavfile import write
from functools import lru_cache
from math import exp
import json
K, G, L, Sweep = ([], [], [], [])
S = 48000
rng = np.random.default_rng(565)
N = 168 * 22400
out = np.zeros((N, 2))
keys = out.copy()
echoes = out.copy()

def filt(a, hz, typ='lowpass', n=2):
    return sosfilt(butter(n, hz, typ, fs=S, output='sos'), a)

def T(l):
    return np.arange(round(l * S)) / S

def sin(p):
    return np.sin(2 * np.pi * p)

def env(t, d, a=0.003, r=0.07):
    return np.minimum(1, t / a) * np.minimum(1, (t[-1] - t) / r) * np.exp(-d * t)

def put(b, y, v, p=0, bus=out, delay=0):
    if y is kick:
        K.append((b, v / 0.64))
    i = round(b * 22400)
    k = min(len(y), N - i)
    if k <= 0:
        return
    sig = y[:k, None] * v * np.sqrt([1 - p, 1 + p])
    bus[i:i + k] += sig
    if delay:
        echoes[i:i + k] += sig * delay

def noise(t):
    return rng.normal(size=len(t))
t = T(0.46)
kick = np.tanh(1.65 * sin(48 * t + 2.2 * (1 - np.exp(-t * 43)) + 0.25 * (1 - np.exp(-t * 200))) * np.exp(-t * 8)) * env(t, 0, 0.0006) + 0.12 * noise(t) * env(t, 320, 0.0003)
t = T(0.3)
clap = (filt(noise(t), [1100, 9100], 'band') * 0.45 + filt(noise(t), [850, 1770], 'band')) * (sum((np.exp(-235 * (t - d)) * (t >= d) for d in [0, 0.009, 0.018])) + 0.9 * np.exp(-21 * np.maximum(0, t - 0.028)) * (t > 0.028)) * env(t, 0, 0.001)
snare = sin(177 * t + 0.4 * (1 - np.exp(-t * 85))) * env(t, 23, 0.0008) + filt(noise(t), [1700, 13000], 'band') * 0.37 * env(t, 21, 0.001)

def hat(b, v, d=60, p=0.15):
    t = T(0.32)
    put(b, filt(noise(t), [6700, 15500], 'band') * env(t, d, 0.002), v, p)

def freq(n):
    return 440 * 2 ** ((n - 69) / 12)

def sweep(b, d=0.75, v=0.13):
    Sweep.append((b, 1))
    t = T(d)
    a = filt(noise(t), [450, 7400], 'band')
    put(b - d * 15 / 7, a * env(t, 0, 0.06, 0.04) * (t / d) ** 3, v, -0.3)
    put(b, a[::-1] * np.exp(-8 * t), v * 0.67, 0.33)

@lru_cache(None)
def synth(n, l, k):
    t = T(l)
    x = t * freq(n)
    w = x + 0.025 * sin(0.76 * t) + 0.015 * sin(3.2 * t)
    if k == 'glass':
        y = (sin(w + 0.11 * sin(2.003 * w) * np.exp(-t * 14)) + 0.22 * sin(2.006 * w) + 0.18 * sin(3.98 * w) * np.exp(-t * 9) + 0.13 * sin(5.02 * w) * np.exp(-t * 7)) * env(t, 3.95, 0.002, 0.25)
    if k == 'haze':
        y = sum((sin((w * (1 + dt) + 0.006 * sin(0.4 * t)) * j + 0.06 * j) / j ** 1.32 for dt in [-0.005, 0.001, 0.005] for j in range(1, 6))) / 2.45
        y = filt(y, 1400) * env(t, 0.15, 0.23, 0.58)
    if k == 'choir':
        w = w - 0.3 * (1 - np.exp(-t * 45))
        y = sum(((sin(w * j) + 0.42 * sin(w * j * 1.006)) * (0.56 * np.exp(-((freq(n) * j - 850) / 325) ** 2) + 0.39 * np.exp(-((freq(n) * j - 1390) / 270) ** 2) + 0.28 / j) for j in range(1, 10))) * 0.62 * env(t, 2.6, 0.027, 0.138)
    if k == 'pulse':
        w = w + 0.09 * (1 - np.exp(-85 * t))
        y = np.tanh(1.56 * sin(w) + 0.5 * sin(2 * w) + 0.38 * sin(3 * w) * np.exp(-7 * t) + 0.19 * sin(4 * w) * np.exp(-10 * t)) * env(t, 1.1, 0.011, 0.047)
    if k == 'keys':
        y = (0.86 * sin(w + 0.08 * sin(3 * w) * np.exp(-t * 9)) + 0.15 * sin(2 * w) + 0.11 * sin(3 * w) + 0.19 * sin(1.004 * w)) * env(t, 2.1, 0.005, 0.28)
    return y

def touch(b, n, l, k, v, p=0, d=0.35):
    if k == 'glass':
        G.append((b, min(1, v / 0.11)))
    if k == 'pulse':
        L.append((b, min(1, v / 0.24)))
    put(b, synth(n, l, k), v, p, keys, d)
chords = [[51, 55, 58, 62, 65], [50, 53, 57, 60, 65], [46, 50, 53, 57, 62], [48, 51, 55, 58, 62], [51, 55, 58, 62, 67], [53, 57, 60, 62, 69], [50, 53, 58, 62, 65], [50, 55, 57, 62, 67]]
roots = [39, 41, 34, 36, 39, 41, 38, 31]
motifs = [[(0, 79), (0.78, 82), (1.55, 86), (2.53, 89), (3.28, 86)], [(0.02, 84), (1.26, 81), (2.49, 77), (3.26, 81)], [(0, 82), (0.51, 81), (1.29, 77), (2.27, 74), (3.48, 77)], [(0, 79), (1.52, 75), (2.26, 74), (3.26, 72)], [(0, 79), (0.74, 82), (1.5, 86), (2.54, 89), (3.5, 91)], [(0, 89), (1.27, 84), (2.26, 81), (3.48, 77)], [(0, 82), (0.78, 81), (1.5, 77), (2, 74), (2.75, 70)], [(0.01, 74), (0.76, 77), (1.53, 81), (2.26, 79)]]
for bar in range(42):
    b = 4 * bar
    i = (bar + 1) % 8
    if bar >= 33:
        i = [0, 1, 2, 3, 4, 5, 6, 0, 7][bar - 33]
    ch = chords[i]
    root = roots[i]
    sparse = bar in [0, 1, 2, 3, 6, 12, 13, 20, 21, 25, 26, 27, 33, 34, 35, 36, 40, 41]
    end = {1: 3.5, 6: 3.2, 11: 3.5, 17: 3.53, 20: 1.6, 21: 3, 24: 3.24, 25: 0, 28: 3.24, 32: 3, 36: 3.25, 39: 3.34, 40: 2, 41: 0}.get(bar, 4)
    if bar == 25:
        continue
    for j, n in enumerate(ch):
        touch(b + j * 0.011, n, 2.43, 'haze', 0.069 if sparse else 0.052, (j - 2) * 0.39, 0.38)
        touch(b + j * 0.021, n, 1.35, 'keys', 0.053, (2 - j) * 0.23, 0.38)
        if not sparse:
            for k in [0.77, 2.52]:
                touch(b + k + j * 0.003, n, 0.33, 'keys', 0.037, 0.23 * (j - 2), 0.23)
    if bar == 41:
        for j, n in enumerate([43, 50, 58, 62, 67, 69, 74, 79]):
            touch(b + 0.078 * j, n, 1.79, 'glass', 0.095, j * 0.13 - 0.39, 0.52)
        touch(b, 31, 1.55, 'pulse', 0.21)
    if bar in [0, 2, 12, 13, 26, 27, 33, 34, 35, 36, 40]:
        touch(b, root, 1.67, 'pulse', 0.2, 0, 0.07)
    else:
        pattern = [(0, 0, 0.63), (1.53, 12, 0.24), (2.27, 0, 0.33), (3.29, 7, 0.22)] if bar % 2 else [(0, 0, 0.32), (0.8, 0, 0.25), (1.8, 12, 0.2), (2.54, 0, 0.48), (3.73, 7, 0.17)]
        for k, n, l in pattern:
            if k < end:
                touch(b + k, root + n, l, 'pulse', 0.29 if not n else 0.16, 0, 0.03)
    if bar in (0, 1, 2, 3, 4, 5, 6, 12, 13, 14, 15, 16, 17, 26, 27, 28, 33, 34, 35, 36, 37, 38, 39):
        for j, z in enumerate([0, 0.52, 0.77, 1.52, 2.0, 2.52, 3.02, 3.77]):
            if bar in (0, 1, 2, 33, 34, 35, 36) and j % 2:
                continue
            n = ch[[0, 2, 3, 4, 2, 3, 1, 4][j]] + 12
            touch(b + z, n, 0.67, 'glass', 0.073 if j % 2 == 0 else 0.047, 0.47 * sin(0.12 * b + j), 0.74)
    if bar in (2, 3, 7, 8, 9, 10, 11, 18, 19, 20, 21, 29, 30, 31, 32, 37, 38, 39, 40):
        for j, (z, n) in enumerate(motifs[i]):
            if z >= end:
                continue
            touch(b + z, n, 0.67, 'glass', 0.12, 0.24 * sin(j + b), 0.63)
            touch(b + z + 0.007, n - 12, 0.36 if j % 2 else 0.58, 'choir', 0.116, -0.2 * sin(j + b), 0.67)
    if bar not in (1, 13, 33, 34, 35, 36, 41):
        kk = [0, 1.77, 2.5] if bar % 2 else [0, 0.78, 2.26, 3.74]
        if bar in [7, 8, 9, 10, 11, 18, 19, 22, 23, 24, 29, 30, 31, 32, 37, 38, 39]:
            kk = [0, 1, 2, 3]
        if sparse:
            kk = [0, 2] if bar in [2, 3, 26, 27] else [0]
        for z in kk:
            if z < end:
                put(b + z, kick, 0.64 if z % 1 == 0 else 0.47)
        for j in range(4):
            if j >= end:
                continue
            if j % 2 and (not sparse or bar in [3, 6, 12, 21, 27]):
                put(b + j + 0.013, clap, 0.26, 0.12)
                put(b + j, snare, 0.163, -0.09)
            if not sparse:
                hat(b + j + 0.53, 0.121 if j % 2 == 0 else 0.095, 36 if j % 2 else 20, 0.28)
                hat(b + j + 0.29, 0.059, 85, -0.48)
                hat(b + j + 0.8, 0.047, 99, 0.51)
                if j == 3 or j == 1:
                    put(b + j - 0.229, snare, 0.043, -0.48)
            elif bar not in [0, 40]:
                hat(b + j + 0.52, 0.055, 51, -0.27)
    if bar in [3, 6, 11, 17, 21, 28, 36, 39]:
        for j in range(4):
            put(b + 3 + j * 0.248, snare, 0.053 + j * 0.026, -0.35 + 0.2 * j)
for b in [8, 16, 28, 32, 36, 40, 44, 48, 54, 60, 66, 72, 81, 88, 100, 104, 109.25, 116, 120, 124, 128, 132, 138, 144, 148, 160, 164]:
    sweep(b, 0.32 if b in [32, 36, 40, 44, 54, 60, 66, 120, 124, 128] else 0.93, 0.082 if b % 4 else 0.115)
    if b in [8, 28, 48, 72, 104, 116, 132, 148, 160]:
        touch(b, 86, 1.3, 'glass', 0.109, 0.12, 0.78)
for j in range(6):
    b = 88 + j * 2
    f = [784, 932, 1175, 1397, 1175, 932][j]
    t = T(0.14)
    put(b, sin(f * t + 0.1 * sin(f * 2 * t)) * env(t, 31, 0.001), 0.141, 0.26 * (-1) ** j, keys, 0.43)
for b in [100, 101, 102]:
    t = T(0.2)
    put(b, (filt(noise(t), [600, 5200], 'band') + 0.5 * sin(t * 283)) * env(t, 42, 0.001), 0.22, 0.3 * (-1) ** b, keys, 0.71)
for j in range(16):
    b = 114 + j / 8
    touch(b, [62, 65, 67, 69, 70, 74, 77, 79][j // 2], 0.33, 'glass', 0.037 + 0.003 * j, 0.7 * sin(j), 0.23)
for j in range(1, 8):
    shift = round(0.75 * 22400 * j)
    keys[shift:] += echoes[:-shift, ::-1 if j % 2 else 1] * 0.58 ** j
for dt in [0.038, 0.069, 0.098, 0.141, 0.225, 0.316, 0.407]:
    k = int(dt * S)
    keys[k:] += keys[:-k, ::-1] * 0.049
duck = 1 - 0.32 * np.exp(-(np.arange(N) % 22400) / (0.097 * S))
out += keys * duck[:, None]
out = filt(out.T, 27, 'high').T
out = 0.94 * np.tanh(out * 1.47)
out[-67200:] *= np.linspace(1, 0, 67200)[:, None] ** 1.5
write('score.wav', S, (out * 32767).astype(np.int16))

def ease(x):
    x = min(max(x, 0), 1)
    return x * x * (3 - 2 * x)

def easeon(t, ls, atk):
    return sum((a * ease((t - b) / atk) for b, a in ls))

def envAt(t, ls, atk, rel):
    return 1 - exp(-1.27 * sum((a * ease((t - b) / atk) * (1 - ease((t - b - atk) / rel)) for b, a in ls if b <= t < b + atk + rel)))
print('cues', *[len(ls) for ls in (K, G, L, Sweep)])
data = []
for i in range(2352):
    t = i / 14
    travel = t * 0.122 + 0.151 * easeon(t, K, 0.73) + 0.083 * easeon(t, G, 0.86) + 0.15 * easeon(t, Sweep, 1.12)
    bloom = envAt(t, K, 0.4, 1.23) * 0.76 + envAt(t, L, 0.54, 1.83) * 0.56
    second = envAt(t, G, 0.45, 1.37)
    sweep = envAt(t, Sweep, 0.88, 2.93)
    data.append([travel, bloom, second, sweep])
json.dump(data, open('cues.json', 'w'))
