"""《未说出口》 · 80-second stereo music and effects stem, without dialogue."""
import wave
from math import tau
from pathlib import Path

import numpy as np


RATE = 48_000
DURATION = 80


def clock(seconds):
    return np.arange(round(seconds * RATE)) / RATE


def fade(x, length):
    return 0.5 - 0.5 * np.cos(np.pi * np.clip(x / length, 0, 1))


def envelope(t, attack, release):
    return fade(t, attack) * fade(t[-1] - t, release)


def hz(note):
    return 440 * 2 ** ((note - 69) / 12)


def noise(rng, count, low, high):
    size = 1 << (count - 1).bit_length()
    freq = np.fft.rfftfreq(size, 1 / RATE)
    shape = (1 - np.exp(-(freq / low) ** 2)) / (1 + (freq / high) ** 3)
    samples = np.fft.irfft(np.fft.rfft(rng.normal(size=size)) * shape)[:count]
    return samples / samples.std()


class Stage:
    def __init__(self):
        self.rng = np.random.default_rng(2032047)
        self.mix = np.zeros((RATE * DURATION, 2))
        self.send = np.zeros(RATE * DURATION)

    def add(self, start, samples, gain, pan=0.0, room=0.0):
        offset = round(start * RATE)
        region = slice(offset, offset + len(samples))
        sound = gain * samples[:len(self.mix[region])]
        self.mix[region, 0] += sound * np.sqrt((1 - pan) / 2)
        self.mix[region, 1] += sound * np.sqrt((1 + pan) / 2)
        self.send[region] += sound * room

    def piano(self, start, note, gain, duration=3.4):
        # Slightly mismatched strings beat against one another as the felt releases.
        t = clock(duration)
        phase = tau * hz(note) * t
        body = np.zeros_like(t)
        for partial, level in enumerate([1, 0.44, 0.24, 0.09, 0.056, 0.023], 1):
            p = phase * partial * (1 + 0.00011 * partial ** 2)
            strings = 0.65 * np.sin(p) + 0.35 * np.sin(p * 1.0018)
            body += level * strings * np.exp(-t * (0.71 + 0.44 * partial))
        body += 0.085 * noise(self.rng, len(t), 250, 1700) * np.exp(-t * 55)
        self.add(start, body * envelope(t, 0.006, 0.27), gain, (note - 62) / 52, 0.34)

    def strings(self, start, end, notes, gain, attack=0.9, release=1.1):
        t = clock(end - start)
        for index, note in enumerate(notes):
            a = attack * self.rng.uniform(0.83, 1.14)
            freq = hz(note) * self.rng.uniform(0.9986, 1.0014)
            phase = tau * (freq * t + self.rng.random())
            phase += 0.16 * np.sin(tau * self.rng.uniform(4.2, 5.2) * t) * fade(t, a)
            phase += 0.32 * np.sin(tau * 0.63 * t + index)
            sound = np.sin(phase) + 0.35 * np.sin(phase * 2) + 0.23 * np.sin(phase * 3)
            sound += 0.083 * np.sin(phase * 5) + 0.052 * np.sin(phase * 7)
            sound *= envelope(t, a, release) * (0.88 + 0.12 * np.sin(3 * t + index))
            pan = (-0.2, 0.45, -0.6, 0.15, 0.7)[index % 5]
            self.add(start, sound, gain / (1 + index * 0.19), pan, 0.22)

    def rain(self, start, end, gain, opening=False):
        t = clock(end - start)
        # The opened window admits the higher patter, a little after the latch clicks.
        window = 1 + 1.22 * fade(t - 7.5, 0.7) if opening else 1
        for side in [-0.88, 0.88]:
            air = noise(self.rng, len(t), 115, 540)
            spray = noise(self.rng, len(t), 680, 4900)
            gust = 0.95 + 0.12 * np.sin(t * 1.82 + side) + 0.18 * np.sin(t * 0.67)
            self.add(start, (0.77 * air + 0.52 * spray * window) * gust *
                     envelope(t, 0.42, 0.65), gain, side)
        drop = clock(0.065)
        for at in self.rng.uniform(start + 0.28, end - 0.38, round(18 * (end - start))):
            splat = self.rng.standard_normal(len(drop)) * np.exp(-170 * drop)
            splash = np.sin(tau * self.rng.uniform(900, 3100) * drop * (1 + 8 * drop))
            sound = (splat + 0.6 * splash * np.exp(-123 * drop)) * fade(drop, 0.0004)
            self.add(at, sound, gain * self.rng.uniform(0.25, 2.4), self.rng.uniform(-1, 1))

    def contact(self, start, gain, pan, pitch=1.0):
        t = clock(0.125)
        click = 0.38 * noise(self.rng, len(t), 500, 6700) * np.exp(-235 * t)
        for freq, level, decay in [(228, 0.6, 55), (925, 0.42, 110), (3200, 0.23, 180)]:
            click += level * np.sin(tau * freq * pitch * t) * np.exp(-decay * t)
        self.add(start, click * envelope(t, 0.0004, 0.025), gain, pan, 0.085)

    def cue(self, start):
        for step, note in enumerate((79, 73)):
            t = clock(0.33)
            phase = tau * hz(note) * t
            tone = np.sin(phase) + 0.18 * np.sin(2 * phase) + 0.09 * np.sin(3 * phase)
            self.add(start + step * 0.138, tone * envelope(t, 0.006, 0.22) *
                     np.exp(-9 * t), 0.145, 0.17, 0.135)

    def impact(self, start, gain, root, duration=1.7):
        t = clock(duration)
        phase = tau * (root * t + 2.1 * (1 - np.exp(-36 * t)))
        drum = (np.sin(phase) + 0.34 * np.sin(2.02 * phase)) * np.exp(-3.75 * t / duration)
        drum += 0.25 * noise(self.rng, len(t), 84, 880) * np.exp(-19 * t)
        self.add(start, drum * envelope(t, 0.001, 0.2), gain, 0, 0.12)

    def reverb(self):
        # Overlap-add convolution keeps the full 80-second render small in memory.
        t = clock(1.8)
        size = 262_144
        hop = size - len(t) + 1
        for channel in range(2):
            tail = noise(self.rng, len(t), 140, 3400)
            tail *= fade(t - 0.021, 0.048) * np.exp(-4.3 * t)
            impulse = np.fft.rfft(tail / np.linalg.norm(tail), size)
            for start in range(0, len(self.send), hop):
                block = np.fft.rfft(self.send[start:start + hop], size)
                dst = self.mix[start:start + size, channel]
                dst += np.fft.irfft(block * impulse)[:len(dst)]


def scanner_and_city(stage):
    for i in range(4):
        t = clock(1.9)
        sweep = np.sin(tau * (135 * t + 153 * t ** 2 + 40 * i * t))
        moving = (-1) ** i * np.linspace(-0.78, 0.78, len(t))
        stage.add(14.06 + i * 1.85, sweep * envelope(t, 0.59, 0.83), 0.022, moving, 0.28)
    stage.strings(14.6, 22.95, [35, 54, 61, 62], 0.04, 2.8, 1.2)
    for i in range(18):
        at = 14.46 + 0.51 * i - 0.0058 * i ** 2
        stage.contact(at, 0.04, 0.65 * np.sin(i * 1.2), 1.16 + i / 42)
        if i % 3 == 0:
            stage.piano(at, [78, 81, 76, 73, 78, 76][i // 3], 0.042, 1.1)

    stage.rain(21.5, 34.1, 0.018)
    stage.impact(22.03, 0.24, 46.25)
    # Doppler shift and the recurring axle pairs move across the stereo field.
    t = clock(6.8)
    crossing = np.tanh((t - 3) * 1.35)
    phase = tau * np.cumsum(185 - 26 * crossing) / RATE
    rail = 0.6 * np.sin(phase) + 0.19 * np.sin(phase * 5.015)
    rail += stage.rng.normal(size=len(t)) * 0.055 + noise(stage.rng, len(t), 90, 960)
    stage.add(22.12, rail * envelope(t, 2.92, 3.76), 0.039, crossing * 0.94)
    for i in range(10):
        for offset in (0, 0.107):
            stage.contact(23.36 + i * 0.382 + offset, 0.056, -0.85 + i * 0.18, 0.4)
    stage.strings(22.25, 27.4, [35, 42, 50, 61], 0.043)
    stage.strings(26.45, 30.97, [31, 38, 47, 54], 0.053)
    stage.strings(29.85, 34.03, [30, 37, 49, 55, 61], 0.064, 1.45, 0.48)
    for i in range(24):
        at = 22.51 + 0.465 * i
        pitch = [47, 54, 59, 61, 55, 50, 54, 61][i % 8]
        stage.piano(at, pitch, 0.04 + i * 0.0024, 0.68)
        if i % 4 == 0 or (i > 15 and i % 2 == 0):
            stage.impact(at, 0.124, 61.74 if i < 16 else 46.25, 0.53)


def render_audio(path: Path):
    stage = Stage()
    stage.strings(0, 3.55, [38, 45, 51], 0.031, 0.36, 0.14)
    stage.cue(1.0)
    stage.rain(4.0, 14.56, 0.012, opening=True)
    stage.strings(4.62, 10.6, [50, 57, 64], 0.027, 2.2, 1.8)
    stage.strings(9.1, 14.49, [43, 50, 59, 66], 0.031, 1.34, 1.51)
    # The first occurrence leaves the last note unanswered until the bedside coda.
    for at, note, gain in [(5.03, 66, 0.14), (6.43, 69, 0.115), (8.37, 64, 0.103),
                           (10.21, 59, 0.084), (11.57, 62, 0.1), (12.43, 69, 0.081)]:
        stage.piano(at, note, gain)
    stage.contact(11.45, 0.165, -0.34)
    t = clock(0.88)
    slide = noise(stage.rng, len(t), 160, 1120) + 0.42 * np.sin(tau * 278 * t)
    stage.add(11.51, slide * envelope(t, 0.13, 0.29), 0.026, -0.44)
    scanner_and_city(stage)

    stage.rain(34, 42.8, 0.009)
    stage.strings(34.8, 42.79, [35, 54, 60], 0.029, 3.1, 0.18)
    stage.piano(35.76, 66, 0.087)
    stage.piano(37.16, 69, 0.063)
    stage.cue(39.55)
    stage.contact(42.8, 0.32, -0.25, 0.79)
    stage.contact(42.855, 0.2, 0.08, 1.3)
    t = clock(0.34)
    power = np.sin(tau * (29 * t + 22 * (1 - np.exp(-22 * t))))
    stage.add(42.81, power * envelope(t, 0.004, 0.24), 0.19)
    for i in range(8):
        at = 43.93 + 0.625 * i - 0.021 * i ** 2
        stage.contact(at, 0.087 + i * 0.014, -0.78 + i * 0.215, 0.77 + i * 0.12)
        stage.impact(at, 0.105 + i * 0.009, 61.74, 0.38)
    stage.strings(44.32, 48.41, [35, 48, 54, 61], 0.053, 2.71, 0.29)
    stage.impact(48.08, 0.34, 43.65, 1.3)
    stage.strings(48.12, 51.13, [29, 36, 47], 0.022, 0.29, 0.61)
    stage.impact(51.47, 0.23, 49, 0.9)
    stage.strings(52.45, 57.12, [30, 42, 49, 55], 0.04, 2.3, 0.45)
    stage.impact(55.47, 0.27, 46.25, 1.48)

    stage.rain(57.1, 64.5, 0.009)
    for at, gain, pitch in [(57.64, 0.14, 0.64), (58.18, 0.083, 1.3), (59.57, 0.12, 1.55),
                            (59.629, 0.07, 1.1), (61.49, 0.28, 0.75), (61.56, 0.18, 1.22)]:
        stage.contact(at, gain, -0.29, pitch)
    stage.piano(61.74, 50, 0.095)
    stage.strings(62.45, 69.76, [38, 45, 57, 64, 66], 0.043, 3.06, 2.41)
    for at, note in [(64.2, 66), (65.48, 69), (67.21, 64)]:
        stage.piano(at, note, 0.1, 2.2)

    stage.rain(68.36, 80, 0.008)
    stage.contact(74.2, 0.34, -0.19, 1.1)
    stage.contact(74.265, 0.15, -0.19, 0.76)
    stage.strings(75.06, 80, [38, 50, 57, 66], 0.042, 1.6, 1.97)
    for at, note, gain in [(75.5, 66, 0.103), (76.24, 69, 0.11), (77.12, 64, 0.087),
                           (77.94, 50, 0.114), (77.99, 62, 0.146)]:
        stage.piano(at, note, gain)
    stage.reverb()
    for cut, resume in [(3.55, 4), (43.15, 43.9), (51.14, 51.43)]:
        start, end = round(cut * RATE), round(resume * RATE)
        stage.mix[start - 720:start] *= fade(clock(0.015)[::-1], 0.015)[:, None]
        stage.mix[start:end] = 0
        stage.mix[end:end + 720] *= fade(clock(0.015), 0.015)[:, None]
    stage.mix[-RATE:] *= fade(clock(1)[::-1], 1)[:, None]
    samples = np.rint(np.tanh(stage.mix * 1.55) * 30_000).astype("<i2")
    with wave.open(str(path), "wb") as wav:
        wav.setparams((2, 2, RATE, RATE * DURATION, "NONE", "not compressed"))
        wav.writeframes(samples.tobytes())
