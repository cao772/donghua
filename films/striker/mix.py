"""《试击 07》24 fps 现场音。输入是本地保留的四条 Sound 录音。"""

from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt


HERE = Path(__file__).resolve().parent
SR = 48_000
SPF = SR // 24
N = 192 * SPF
bus = np.zeros((N, 2))


def read(name):
    rate, data = wavfile.read(HERE / "foley" / (name + ".wav"))
    if rate != SR or data.dtype != np.int16:
        raise ValueError(f"{name}: expected 48 kHz PCM16")
    return data.astype(float).reshape(len(data), -1).mean(axis=1) / 32768


def filt(x, hz, kind="highpass"):
    return sosfilt(butter(2, hz, fs=SR, btype=kind, output="sos"), x)


def fade(x, attack, tail):
    for t, view in [(attack, x), (tail, x[::-1])]:
        n = min(len(x), round(t * SR))
        view[:n] *= np.sin(np.linspace(0, np.pi / 2, n)) ** 2
    return x


def cue(src, cut, frame, gain, pan=0, rate=1, anchor=None, hp=32, lp=None, edge=(0.007, 0.026), reverse=False):
    """以源素材内的起音秒数 anchor 贴帧，变速时一起换算起音偏移。"""
    a, b = cut
    x = src[round(a * SR) : round(b * SR)]
    if reverse:
        x = x[::-1]
    x = resample_poly(x, 100, round(rate * 100))
    x = filt(x, hp)
    if lp:
        x = filt(x, lp, "lowpass")
    fade(x, *edge)
    x *= 10 ** (gain / 20) / np.max(abs(x))
    p = np.linspace(*pan, len(x)) if isinstance(pan, tuple) else np.full(len(x), pan)
    stereo = x[:, None] * np.sqrt(np.array([1 - p, 1 + p]).T)
    offset = 0 if anchor is None else abs(anchor - (b if reverse else a)) / rate
    i = round((frame - 1) * SPF - offset * SR)
    j, k = max(0, i), min(N, i + len(x))
    bus[j:k] += stereo[j - i : k - i]


boots, motor, air, punch = map(read, ["boots", "servo", "air", "punch"])
brake = (0.399, 0.551)
lift = (3.23, 4.575)
swish = (0.14, 0.55)

# 从静止的驱动器录音截取底噪，交叉淡入，给镜头留出室内空间。
for i in range(9):
    cue(
        motor,
        (0.53, 1.69),
        1 + 23 * i,
        -35,
        (-1) ** i * 0.22,
        rate=0.79,
        hp=65,
        lp=2200,
        edge=(0.39, 0.42),
        reverse=bool(i % 2),
    )
cue(motor, (2.68, 3.8), 1, -21, -0.29, 1.31, edge=(0.12, 0.28))
cue(motor, brake, 7, -17, -0.24, 0.92, 0.469)
cue(motor, (1.58, 2.195), 16, -15, -0.24, 1.14, 2.056)

# 脚跟、脚掌和踝关节分三拍，各步有独立的俯仰与声像。
for i, f in enumerate((34, 50, 66, 78)):
    p = (-0.44, -0.23, -0.21, -0.045)[i]
    speed = (1.08, 0.94, 1.0, 0.87)[i]
    section, heel = ((1.985, 2.48), 2.044) if i % 2 else ((0.175, 0.61), 0.225)
    cue(
        motor,
        (3.1 + 0.05 * i, 3.86),
        f - 0.65,
        -19 + 0.5 * i,
        (p - 0.10, p),
        1.39 * speed,
        3.81,
        hp=260,
        edge=(0.1, 0.06),
    )
    cue(motor, (2.74, 3.4), f - 0.2, -24 + 0.6 * i, p, 2.09 / speed, 3.33, hp=200, edge=(0.074, 0.052))
    cue(air, swish, f - 2, -28, p, 0.86 * speed, 0.31, hp=240)
    cue(boots, section, f, -9 + 0.85 * i, p, speed, heel)
    cue(boots, section, f + 0.94, -18, p, speed * 1.37, heel, hp=160)
    cue(motor, brake, f + 0.32, -12, p, speed * 0.8, 0.469)
    cue(motor, (1.915, 2.21), f + 1.38, -20, p, speed, 2.05, hp=140)

# 手指依次扣紧，肩轴提速。收拳前把高频让给空气掠过的瞬间。
cue(motor, (2.61, 3.9), 78, -15, (-0.3, 0.19), 1.65, hp=225, edge=(0.08, 0.08))
for i in range(5):
    cue(motor, brake, 89 + i * 1.4, -18 + i, 0.18 - i * 0.06, 1.38 - i * 0.11, 0.469)
cue(motor, (2.27, 2.93), 97, -12, 0.045, 0.86, 2.596)
cue(motor, (2.84, 3.82), 99, -17, (0.07, -0.2), 1.61, edge=(0.14, 0.061))
cue(motor, brake, 111, -15, -0.24, 0.58, 0.469)
cue(motor, (3.13, 4.09), 111, -17, (-0.28, 0.32), 2.86, hp=310, edge=(0.06, 0.081))
cue(air, swish, 118.85, -9, (-0.49, 0.64), 0.76, 0.314, hp=54)

# 第 120 帧锁定皮革破音，压力瞬态之后是低频和弹簧回程、限位卡扣。
cue(punch, (0.01, 1.3), 120, 0, 0.22, 1, 0.074)
cue(boots, (1.998, 2.51), 120.1, -7, 0.1, 0.75, 2.044)
cue(motor, (1.69, 2.38), 120.45, -9, 0.38, 1.17, 1.808, hp=450)
cue(motor, (2.25, 2.93), 126, -14, 0.43, 1.82, 2.596)
cue(air, swish, 131, -22, (0.3, -0.32), 0.68, 0.314, hp=80, reverse=True)
cue(motor, lift, 124, -22, (0.26, -0.24), 1.77, reverse=True, edge=(0.15, 0.09))
cue(motor, (1.692, 2.25), 137, -15, 0.41, 0.75, 2.05)
cue(motor, brake, 144, -18, -0.12, 0.82, 0.469)
cue(motor, (2.32, 3.82), 144, -19, -0.07, 1.08, edge=(0.08, 0.18))
cue(motor, brake, 160, -21, 0.36, 0.67, 0.469)
cue(motor, (1.7, 2.31), 178, -22, -0.15, 1.25, 2.056)

# 训练馆的离散早反射和向两侧扩散的短混响。低频保持在中间。
dry = bus.mean(axis=1)
rng = np.random.default_rng(707)
time = np.arange(SR) / SR
for channel in range(2):
    ir = rng.normal(size=SR) * np.exp(-time * 8.5)
    ir[: round(SR * 0.043)] = 0
    ir *= 0.33 / np.linalg.norm(ir)
    for delay, level in zip((0.016, 0.028, 0.041, 0.071), (0.15, -0.12, 0.095, 0.063)):
        ir[round(SR * (delay + rng.uniform(-0.004, 0.004)))] += level
    wet = fftconvolve(dry, ir)[:N]
    bus[:, channel] += filt(filt(wet, 95), 6200, "lowpass")
    bus[:, channel] -= filt(bus[:, channel] - dry, 112, "lowpass")
    fade(bus[:, channel], 0.03, 0.28)

mix = np.tanh(bus * 1.62)
mix *= 0.87 / abs(resample_poly(mix, 4, 1, axis=0)).max()
wavfile.write(HERE / "impact.wav", SR, np.round(mix * 32767).astype(np.int16))
