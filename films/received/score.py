"""Original ten-second stereo score for 收到. Only NumPy and the stdlib are needed."""
import wave
from math import pi
from pathlib import Path

import numpy as np

RATE = 48_000
FRAMES = RATE * 10
TAU = 2 * pi
NOTES = (587.33, 880.00, 739.99)


def rise(t, seconds):
    return 0.5 - 0.5 * np.cos(pi * np.clip(t / seconds, 0, 1))


def band_noise(rng, count, low, high):
    frequency = np.fft.rfftfreq(count, 1 / RATE)
    spectrum = np.fft.rfft(rng.standard_normal(count))
    spectrum *= (1 - np.exp(-(frequency / low) ** 2)) / (1 + (frequency / high) ** 3)
    audio = np.fft.irfft(spectrum, n=count)
    return audio / audio.std()


def signal(rng, t, pitch, length, reply=False):
    phase = TAU * pitch * t
    if reply:
        # The answer is the same tune an octave lower, with a soft breath on attack.
        phase = phase / 2 + 0.34 * np.sin(TAU * 4.2 * t) - 0.7 * np.exp(-t * 19)
        voice = np.sin(phase) + 0.38 * np.sin(phase / 2) + 0.14 * np.sin(phase * 2)
        return voice * rise(t, 0.062) * np.exp(-t / (length * 1.45))
    glass = np.sin(phase) + 0.23 * np.sin(2.014 * phase) * np.exp(-t * 9)
    glass += 0.13 * np.sin(3.83 * phase) * np.exp(-t * 19)
    relay = band_noise(rng, len(t), 430, 3900) * np.exp(-t * 160)
    return glass * rise(t, 0.007) * np.exp(-t / length) + 0.26 * relay * rise(t, 0.001)


def render_audio(path: Path):
    rng = np.random.default_rng(1727)
    clock = np.arange(FRAMES) / RATE
    music = np.zeros((FRAMES, 2))

    def place(start, sound, gain, pan):
        offset = round(start * RATE)
        clip = music[offset:offset + len(sound)]
        stereo = np.sqrt([(1 - pan) / 2, (1 + pan) / 2])
        clip += gain * sound[:len(clip), None] * stereo

    for start, pan, reply in [(0.86, -0.50, False), (4.12, 0.52, True)]:
        for i, pitch in enumerate(NOTES):
            length = 0.13 if i < 2 else 0.32
            tone = signal(rng, clock[:2 * RATE], pitch, length, reply)
            place(start + 0.5 * i, tone, 0.39 if reply else 0.36, pan)
    place(9.0, signal(rng, clock[:RATE], NOTES[0] * 2, 0.28), 0.16, -0.5)

    # Stagger bowed voices as more of the whale emerges from the dark.
    for i, pitch in enumerate([73.416, 110, 146.83, 220, 329.63, 369.99, 554.37]):
        start = 5.18 + i * 0.22
        t = clock[:FRAMES - round(start * RATE)]
        envelope = rise(t, 1.55) * rise(10 - start - t, 1.95)
        for side in (-1, 1):
            phase = TAU * (pitch * (1 + side * 0.0017) * t + rng.random())
            phase += 0.12 * np.sin(TAU * (3.1 + rng.random()) * t)
            bow = np.sin(phase) + 0.22 * np.sin(phase * 2) + 0.11 * np.sin(phase * 3)
            place(start, bow * envelope, 0.105 / (1 + 0.21 * i), side * 0.74)

    t = clock[:4 * RATE]
    pitch = 113 + 107 * rise(t, 1.25) - 74 * rise(t - 1.55, 1.92)
    phase = TAU * np.cumsum(pitch * (1 + 0.009 * np.sin(18 * t))) / RATE
    song = np.sin(phase) + 0.31 * np.sin(2 * phase) + 0.14 * np.sin(3 * phase)
    place(5.6, song * rise(t, 1.04) * rise(3.95 - t, 1.8), 0.18, 0.24)
    for start, pitch in zip([6.44, 6.89, 7.68, 8.03], [880, 1174.66, 1479.98, 1760]):
        sparkle = np.sin(TAU * pitch * t) * rise(t, 0.045) * np.exp(-t * 2.4)
        place(start, sparkle, 0.047, rng.uniform(-0.74, 0.74))

    # A different diffuse tail in each ear leaves the original pulse easy to locate.
    mix = music.copy()
    mono = music.mean(axis=1)
    tail_time = clock[:2 * RATE]
    fft_size = 1 << (FRAMES + len(tail_time) - 1).bit_length()
    spectrum = np.fft.rfft(mono, fft_size)
    for channel in range(2):
        tail = band_noise(rng, len(tail_time), 70, 4400)
        tail *= rise(tail_time - 0.035, 0.08) * np.exp(-tail_time * 3.6)
        tail /= np.linalg.norm(tail)
        echo = np.fft.irfft(spectrum * np.fft.rfft(tail, fft_size), fft_size)
        mix[:, channel] += echo[:FRAMES] * 0.16
        swell = 0.5 + 0.5 * np.cos(TAU * (clock / 5.8 - 0.22 + channel * 0.06))
        foam = band_noise(rng, FRAMES, 250, 3800)
        tide = band_noise(rng, FRAMES, 54, 360)
        mix[:, channel] += (0.014 + swell * 0.029) * tide + (0.005 + swell**2 * 0.015) * foam

    mix *= (rise(clock, 0.23) * rise(10 - clock, 0.74))[:, None]
    mix = np.tanh(mix * 1.6)
    samples = np.rint(mix * (28_000 / np.max(np.abs(mix)))).astype("<i2")
    with wave.open(str(path), "wb") as wav:
        wav.setparams((2, 2, RATE, FRAMES, "NONE", "not compressed"))
        wav.writeframes(samples.tobytes())
