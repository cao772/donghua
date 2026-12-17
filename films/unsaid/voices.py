"""Render the 80 s dialogue stem with the offline sherpa-onnx Kokoro 1.1 model."""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy import signal
import sherpa_onnx
import soundfile as sf


RATE = 48000
LINES = Path(__file__).with_name("lines.json")
# Speaker, delivery speed, playback pitch. The second voice is the bedside box.
CAST = {"我": (15, .96, .985), "妈妈": (15, .89, .86),
        "系统": (3, .94, 1.00), "它": (67, .92, .89)}

# A lone syllable can produce stray phonemes in Kokoro 1.1. Record a full
# phrase, then cut in the gap before the next consonant, in source seconds.
MOTHER_TAKES = {
    "开窗。": ("开窗，外面下雨了。", .88),
    "不。": ("不，今天陪我坐一会儿。", .535),
}


def load_model(folder):
    kokoro = sherpa_onnx.OfflineTtsKokoroModelConfig(
        model=str(next(folder.glob("*.onnx"))),
        voices=str(folder/"voices.bin"), tokens=str(folder/"tokens.txt"),
        data_dir=str(folder/"espeak-ng-data"), lexicon=str(folder/"lexicon-zh.txt"))
    model = sherpa_onnx.OfflineTtsModelConfig(kokoro=kokoro, num_threads=3)
    return sherpa_onnx.OfflineTts(sherpa_onnx.OfflineTtsConfig(model=model))


def voiced(samples, rate):
    """Remove model padding, keeping breath and unvoiced consonants."""
    active = np.flatnonzero(np.abs(samples) > .003 * np.max(np.abs(samples)))
    if not len(active):
        raise RuntimeError("Silent line from synthesizer")
    return samples[max(0, active[0] - int(.03*rate)):active[-1]+int(.085*rate)]


def dialogue(tts, character, text, duration):
    sid, speed, pitch = CAST[character]
    take, stop = text, None
    if character == "妈妈" and text in MOTHER_TAKES:
        take, stop = MOTHER_TAKES[text]
    result = tts.generate(take, sid=sid, speed=speed)
    sample = np.asarray(result.samples)
    if stop:
        sample = sample[:round(stop * result.sample_rate)].copy()
        fade = round(.045 * result.sample_rate)
        sample[-fade:] *= np.linspace(1, 0, fade)
    sample = voiced(sample, result.sample_rate)
    dry = signal.resample_poly(sample, RATE, round(result.sample_rate*pitch))
    # Tempo matching never cuts a voiced syllable off at the end of a cue.
    ratio = len(dry) / (RATE * (duration - .06))
    if ratio > 1. or ratio < .84:
        speed = max(.88, ratio)
        process = subprocess.run(
            ["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1",
             "-i", "pipe:0", "-af", f"atempo={speed}", "-f", "f32le", "pipe:1"],
            input=dry.astype("<f4").tobytes(), stdout=subprocess.PIPE, check=True)
        dry = np.frombuffer(process.stdout, dtype="<f4")
    if len(dry) > round(RATE*duration):
        raise RuntimeError(f"Cue overrun: {text}")
    return dry


def timbre(dry, character, proxy):
    electronic = proxy or character == "系统"
    machine = character == "它"
    low = 155 if electronic else (57 if machine else 87)
    high = 6000 if electronic else (7650 if character == "妈妈" else 10200)
    band = signal.butter(2, [low, high], "bandpass", fs=RATE, output="sos")
    dry = signal.sosfilt(band, dry)
    if electronic:
        dry *= 1. + .065*np.sin(2*np.pi*39*np.arange(len(dry))/RATE)

    # Match gated RMS before adding the stereo room response.
    frame = RATE//50
    energy = np.mean(dry[:len(dry)//frame*frame].reshape(-1, frame)**2, axis=1)
    level = np.sqrt(np.mean(energy[energy > energy.max() * .003]))
    dry *= (.104 if character == "妈妈" else .117)/level
    dry = .81 * np.tanh(dry/.81)
    decay = .44 if machine else (.12 if electronic else .065)
    tail = np.arange(int(RATE*decay)) / RATE
    out = np.zeros((len(dry)+len(tail),2))
    for ear in range(2):
        rng = np.random.default_rng(955+ear)
        response = rng.standard_normal(len(tail))*np.exp(-tail*6/decay)
        response[tail < .012] = 0.
        response *= (.23 if machine else .056)/np.linalg.norm(response)
        if machine or electronic:
            response[round((.019 + ear*.009)*RATE)] += .14 if machine else .08
        response[0] = 1.
        wave = signal.fftconvolve(dry, response)
        out[:len(wave),ear] = wave
    return out


def render(model_folder, destination):
    tts = load_model(model_folder)
    stem = np.zeros((80*RATE, 2))
    recordings = {}
    for start, end, role, text in json.loads(LINES.read_text(encoding="utf-8")):
        key = role, text, round((end-start)*RATE)
        if key not in recordings:
            dry = dialogue(tts, role, text, end-start)
            recordings[key] = timbre(dry, role, text == "我同意。")
            print(f"{start:05.2f}–{start+len(dry)/RATE:05.2f} {text}", flush=True)
        clip = recordings[key]
        first = round(start*RATE)
        stem[first:first+len(clip)] += clip
    peak = np.max(np.abs(stem))
    if peak > .82:
        stem *= .82/peak
    sf.write(destination, stem, RATE, subtype="PCM_16")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model_folder", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    render(args.model_folder, args.destination)
