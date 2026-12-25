"""《试击 07》第二回合。帧号从 1 起，四条 Sound 原始音效沿用上一段。"""

from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt

HERE = Path(__file__).resolve().parent
SR = 48_000
SPF = SR // 24
N = 192 * SPF


def source(name):
    rate, x = wavfile.read(HERE.parent / "foley" / (name + ".wav"))
    if rate != SR or x.dtype != np.int16:
        raise ValueError(f"{name}: expected 48 kHz PCM16")
    return x.reshape(len(x), -1).mean(axis=1) / 32768


def band(x, low=35, high=None):
    x = sosfilt(butter(2, low, btype="highpass", fs=SR, output="sos"), x)
    if high:
        x = sosfilt(butter(2, high, btype="lowpass", fs=SR, output="sos"), x)
    return x


def fade(x, attack, release):
    for view, duration in ((x, attack), (x[::-1], release)):
        n = min(len(view), round(SR * duration))
        view[:n] *= np.sin(np.linspace(0, np.pi / 2, n)) ** 2
    return x


def mix():
    bus = np.zeros((N, 2))
    boot, servo, air, pad = map(source, ("boots", "servo", "air", "punch"))
    rng = np.random.default_rng(2707)

    def place(x, frame, level, pan, offset=0):
        # pan 可传入横扫途中多个定位点。用等功率声像贴到实际动作时刻。
        p = np.interp(np.linspace(0, 1, len(x)), np.linspace(0, 1, np.size(pan)), np.atleast_1d(pan))
        x = x * (10 ** (level / 20) / max(np.max(np.abs(x)), 1e-9))
        stereo = x[:, None] * np.sqrt(np.column_stack((1 - p, 1 + p)))
        k = round((frame - 1) * SPF - offset * SR)
        start, end = max(0, k), min(N, k + len(x))
        bus[start:end] += stereo[start - k : end - k]

    def cue(src, a, b, at, frame, level, pan, rate=1, low=35, high=None, edge=(0.009, 0.024)):
        x = src[round(a * SR) : round(b * SR)]
        if rate < 0:
            x = x[::-1]
        y = resample_poly(x, 100, round(100 * abs(rate)))
        offset = abs(at - (a if rate > 0 else b)) / abs(rate)
        place(fade(band(y, low, high), *edge), frame, level, pan, offset)

    def detent(frame, db, pan, speed):
        cue(servo, 0.405, 0.552, 0.445, frame, db, pan, speed, 190)

    def whiff(frame, db, pan, speed, top=None):
        cue(air, 0.11, 0.52, 0.307, frame, db, pan, speed, 88, top)

    def signal(frame, hz, end_hz, duration, level):
        # 测力器短促的蜂鸣器，起音、转速和释放单独控制。
        t = np.arange(round(SR * duration)) / SR
        phase = 2 * np.pi * (hz * t + (end_hz - hz) * t**2 / (2 * duration))
        x = (np.sin(phase) + 0.16 * np.sin(2.01 * phase)) * np.exp(-1.6 * t / duration)
        place(fade(x, 0.005, 0.022), frame, level, 0.37)

    def ring(frame, level, scale, decay):
        # 把原电机的制动点击送入几组非整数比的衰减共振，模拟滑台和金属回簧。
        t = np.arange(round(SR * decay * 6)) / SR
        ir = np.zeros_like(t)
        for i, f in enumerate((152, 333, 572, 945, 1726, 2661)):
            ir += np.sin(2 * np.pi * f * scale * t) * np.exp(-t * (1 + i * 0.24) / decay)
        click = servo[round(0.443 * SR) : round(0.488 * SR)]
        x = fftconvolve(band(click, 115), ir)
        place(fade(x, 0.002, 0.03), frame, level, 0.33)

    # 保持第一段训练馆换气和待机电流声，交替左右，无硬切。
    for i in range(11):
        cue(
            servo,
            0.63,
            1.63,
            0.63 if not i % 2 else 1.63,
            -5 + 19 * i,
            -36,
            0.34 * (-1) ** i,
            0.77 * (-1) ** i,
            80,
            2450,
            (0.32, 0.41),
        )
    cue(servo, 2.70, 3.78, 2.81, 3, -22, (-0.25, -0.09), 1.36, edge=(0.14, 0.23))
    detent(4, -18, -0.25, 0.93)
    for f in (7, 12):
        signal(f, 1270, 1230, 0.067, -24)
    cue(servo, 1.94, 2.19, 2.055, 16.4, -17, -0.3, 1.12)

    # 两步进，后脚先撤。分别安排踝部加载和鞋底两段接触。
    for i, (f, p, speed, gain) in enumerate(
        ((26, -0.19, 1.14, -9), (35, -0.26, 1.03, -8), (159, -0.30, 0.92, -8), (172, -0.36, 0.99, -10))
    ):
        a, b, heel = (0.16, 0.59, 0.225) if i in (0, 3) else (1.98, 2.46, 2.044)
        cue(servo, 3.17, 3.87, 3.76, f - 0.3, -21, (p + 0.08, p), 1.88 - i * 0.19, 270, edge=(0.08, 0.052))
        whiff(f - 1.85, -27, (p - 0.18, p + 0.14), speed * 0.81, 4600)
        cue(boot, a, b, heel, f, gain, p, speed)
        cue(boot, a, b, heel, f + 0.78 + i * 0.12, gain - 9, p, speed * 1.41, 125)
        detent(f + 0.23, gain - 4, p, 1.42 - i * 0.17)
        cue(servo, 1.94, 2.29, 2.056, f + 1.43, -19, p, speed * 1.19, 190)

    # 前手刺拳截短爆破尾音，后手保留冲击和导轨反弹。
    cue(servo, 3.54, 4.48, 4.22, 40, -22, (-0.32, 0.06), 2.18, 340, edge=(0.08, 0.09))
    whiff(41.1, -13, (-0.41, 0.54), 1.52)
    cue(pad, 0.018, 0.227, 0.074, 42, -6.5, 0.20, 1.38, 108, edge=(0.01, 0.055))
    cue(boot, 0.17, 0.46, 0.225, 42.05, -14, 0.1, 1.17)
    detent(42.58, -14, 0.33, 1.64)
    ring(43, -20, 1.2, 0.059)
    cue(servo, 1.73, 2.15, 1.81, 46.8, -16, 0.26, 1.62, 140)
    whiff(49, -24, (0.4, -0.22), -1.25)
    cue(servo, 3.07, 3.91, 3.77, 56, -17, (-0.25, 0.12), 1.7, 230, edge=(0.09, 0.07))
    whiff(57.88, -10, (-0.49, 0.61), 0.98)
    cue(pad, 0.012, 0.58, 0.074, 59, -3.7, 0.22, 1.13)
    cue(boot, 1.98, 2.46, 2.044, 59.09, -10, 0.14, 0.86)
    cue(servo, 1.7, 2.28, 1.809, 59.4, -12, 0.28, 1.29, 470)
    ring(59.64, -18, 1.03, 0.092)
    cue(servo, 2.45, 2.89, 2.59, 65.3, -15.7, 0.34, 1.34)
    cue(servo, 3.05, 4.31, 3.94, 66, -21, (0.18, -0.31), -2.04, 180, edge=(0.14, 0.28))
    detent(70, -17, -0.32, 0.84)

    # 横扫。下潜电机落在左侧，贴近头部的气流跨越整个声场，过顶后音高降低。
    for f in (74, 78):
        signal(f, 968, 516, 0.117, -20)
    cue(servo, 2.25, 2.88, 2.59, 81, -14, -0.58, 0.97)
    cue(servo, 3.19, 4.57, 3.98, 91, -15, (-0.8, -0.8, -0.58, 0.76), 1.61, 160, 4300, (0.22, 0.13))
    cue(servo, 2.83, 3.84, 3.63, 88, -17, (-0.02, -0.28), -1.66, 130, edge=(0.073, 0.19))
    cue(boot, 0.16, 0.62, 0.225, 91, -14, -0.19, 0.77, 35, 330)
    detent(91.48, -17, -0.33, 0.76)
    whiff(96, -7, (-0.94, -0.94, -0.94, -0.94, -0.88, 0.01, 0.9, 0.94, 0.94, 0.94, 0.94), 0.41, 6500)
    whiff(95.66, -13, (-0.88, -0.88, -0.75, -0.03, 0.74, 0.88, 0.88), 0.69)
    whiff(96.29, -11, (-0.9, -0.9, -0.9, -0.9, -0.82, 0.09, 0.89, 0.9, 0.9, 0.9, 0.9), -0.29, 1340)
    cue(servo, 3.46, 4.56, 4.06, 101, -21, (0.19, 0.9), -1.57, 160, edge=(0.15, 0.21))
    cue(servo, 1.67, 2.27, 1.807, 108, -14, 0.56, 0.93)
    ring(108.13, -24, 1.33, 0.104)

    # 反击留出短暂的静区。最后一拳另叠低频触底、框架颤动和两次返回限位。
    cue(servo, 2.79, 4.52, 4.01, 116, -13, (-0.29, -0.12), 1.68, 160, edge=(0.26, 0.16))
    detent(119, -14, -0.25, 0.66)
    cue(servo, 3.23, 3.94, 3.78, 124, -19, (-0.36, 0.09), 2.61, 400, edge=(0.068, 0.061))
    whiff(125.89, -10, (-0.56, 0.72), 0.77)
    cue(pad, 0.005, 1.03, 0.074, 127, 0, 0.19, 0.9)
    cue(boot, 1.97, 2.43, 2.044, 127.06, -5.5, 0.11, 0.68)
    cue(pad, 0.04, 0.32, 0.074, 127.24, -9, 0.06, 0.5, 29, 126)
    cue(servo, 1.74, 2.34, 1.807, 127.51, -10.5, 0.37, 1.01, 270)
    ring(127.36, -14, 0.9, 0.21)
    cue(servo, 2.42, 2.99, 2.592, 133.13, -13, 0.38, 0.91)
    whiff(137.4, -22, (0.41, -0.33), -0.94, 4100)
    cue(servo, 3.14, 4.43, 4.15, 135.7, -19, (0.28, -0.22), -1.94, 200, edge=(0.15, 0.2))
    detent(140.8, -16, 0.42, 0.74)
    ring(141, -24, 1.14, 0.119)
    cue(servo, 2.38, 3.44, 2.592, 146, -21, -0.24, 1.56, edge=(0.06, 0.19))

    cue(servo, 2.64, 3.62, 3.21, 178, -24, -0.2, -1.36, edge=(0.16, 0.2))
    detent(179, -18, -0.12, 1.11)
    signal(183, 1175, 1695, 0.174, -22)
    cue(servo, 1.64, 2.20, 1.81, 186, -21, 0.32, 1.51)

    # 训练馆的离散早反射和漫反射。低频收向中央。
    dry = bus.mean(axis=1)
    t = np.arange(SR) / SR
    for ch in range(2):
        ir = rng.normal(size=SR) * np.exp(-t * 8.5)
        ir[: round(SR * 0.043)] = 0
        ir *= 0.33 / np.linalg.norm(ir)
        for delay, level in zip((0.016, 0.028, 0.041, 0.071), (0.15, -0.12, 0.095, 0.063)):
            ir[round(SR * (delay + rng.uniform(-0.004, 0.004)))] += level
        bus[:, ch] += band(fftconvolve(dry, ir)[:N], 95, 6200)
        bus[:, ch] -= band(bus[:, ch] - dry, 15, 112)
        fade(bus[:, ch], 0.03, 0.18)
    result = np.tanh(bus * 1.22)
    result *= 0.86 / np.max(np.abs(resample_poly(result, 4, 1, axis=0)))
    wavfile.write(HERE / "round2.wav", SR, np.round(result * 32767).astype(np.int16))


if __name__ == "__main__":
    mix()
