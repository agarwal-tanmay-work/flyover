"""The sound of the film: the voice in front, the music under it, and a sound for every movement.

The music is "Close Up" from Mixkit (free licence for videos). It and the recorded sounds come from the
library of Teaser, the author's own tool for product films. The other sounds are made here from plain waves.

The licence allows the music inside a film, but not to pass it on as a file. So the project ZIP comes without
the folder sound/, and the film is then made without them. To hear the music: get "Close Up" by Michael
Ramir C. from https://mixkit.co/free-stock-music/ and save it as docs/video/sound/close-up.mp3
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
WORK, SOUND = HERE / "work", HERE / "sound"
RATE = 48000
ALONE, UNDER = 0.62, 0.25  # loudness of the music by itself, and while somebody speaks
LOUD = -14.0  # LUFS of the whole film, as on the big video sites


def read(path: Path, channels: int = 2) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-f", "f32le", "-ac", str(channels), "-ar", str(RATE), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<f4").reshape(-1, channels).copy()


def loudness(path: Path) -> float:
    said = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, errors="ignore").stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", said)[-1])


# ---------------------------------------------------------------- sounds made from waves


def t(seconds: float) -> np.ndarray:
    return np.arange(int(seconds * RATE)) / RATE


def noise(seconds: float, low: float, high: float, seed: int = 1) -> np.ndarray:
    """Hiss between two pitches."""
    x = np.fft.rfft(np.random.default_rng(seed).normal(0, 1, int(seconds * RATE)))
    f = np.fft.rfftfreq(int(seconds * RATE), 1 / RATE)
    x[(f < low) | (f > high)] = 0
    y = np.fft.irfft(x, int(seconds * RATE))
    return y / np.abs(y).max()


def sweep(seconds: float, a: float, b: float) -> np.ndarray:
    """A tone that slides from one pitch to another."""
    f = a * (b / a) ** (t(seconds) / seconds)
    return np.sin(2 * np.pi * np.cumsum(f) / RATE)


def boom() -> np.ndarray:
    x = t(0.9)
    return sweep(0.9, 120, 38) * np.exp(-x * 6) + 0.25 * noise(0.9, 200, 3000) * np.exp(-x * 40)


def hit() -> np.ndarray:
    x = t(0.4)
    return sweep(0.4, 210, 70) * np.exp(-x * 14) + 0.35 * noise(0.4, 900, 8000, 2) * np.exp(-x * 45)


def shutter(pitch: float = 1.0) -> np.ndarray:
    x = t(0.16)
    click = noise(0.16, 1500 * pitch, 9000, 3) * (np.exp(-x * 190) + 0.8 * np.where(x > 0.055, np.exp(-(x - 0.055) * 150), 0))
    return click + 0.25 * np.sin(2 * np.pi * 420 * pitch * x) * np.exp(-x * 60)


def rise(seconds: float = 1.1) -> np.ndarray:
    x = t(seconds) / seconds
    return (0.5 * noise(seconds, 700, 7000, 4) + 0.35 * sweep(seconds, 220, 880)) * x**2 * np.clip((1 - x) * 18, 0, 1)


def dive(seconds: float = 1.15) -> np.ndarray:
    """The fall from space: a growing rush that stops at the truck."""
    x = t(seconds) / seconds
    return (0.75 * noise(seconds, 180, 5200, 5) * x**1.6 + 0.5 * sweep(seconds, 70, 480) * x) * np.clip((1 - x) * 26, 0, 1)


def rewind(seconds: float = 3.3) -> np.ndarray:
    x = t(seconds)
    flutter = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * (6 + 9 * np.sin(np.pi * x / seconds)) * x))
    return (noise(seconds, 900, 6000, 6) * 0.35 + 0.22 * sweep(seconds, 900, 380)) * flutter * np.clip(np.minimum(x, seconds - x) * 6, 0, 1)


def rain(seconds: float = 2.4) -> np.ndarray:
    """Many small dots landing."""
    rng, out = np.random.default_rng(7), np.zeros(int(seconds * RATE))
    for at in np.sort(rng.beta(1.6, 2.2, 230)) * (seconds - 0.08):
        x = t(0.05)
        i = int(at * RATE)
        out[i:i + len(x)] += np.sin(2 * np.pi * rng.uniform(900, 2600) * x) * np.exp(-x * 130) * rng.uniform(0.15, 0.5)
    return out


def brake(seconds: float = 1.7) -> np.ndarray:
    x = t(seconds)
    return (0.5 * noise(seconds, 300, 2600, 8) + 0.16 * sweep(seconds, 1500, 700)) * np.clip(x * 6, 0, 1) * np.exp(-x * 1.7)


MADE = {"boom": (boom, 0.85), "hit": (hit, 0.5), "shutter": (shutter, 0.5), "shutter0": (lambda: shutter(0.8), 0.8), "shutter1": (lambda: shutter(1.0), 0.8), "shutter2": (lambda: shutter(1.25), 0.8),
        "rise": (rise, 0.34), "dive": (dive, 0.62), "rewind": (rewind, 0.42), "rain": (rain, 0.3), "brake": (brake, 0.34)}
RECORDED = {"click": 0.7, "type": 0.62, "whoosh": 0.55, "swish": 0.42, "pop": 0.36}


def smooth(x: np.ndarray, seconds: float) -> np.ndarray:
    n = max(1, int(seconds * 100))
    kernel = np.hanning(n + 2)[1:-1]
    return np.convolve(np.pad(x, n, mode="edge"), kernel / kernel.sum(), "same")[n:-n]


def longer(track: np.ndarray, length: int, beat: float) -> np.ndarray:
    """Make the track long enough: go back by whole bars in its last third, with a soft join on the beat."""
    fade = int(beat * RATE)
    jump = int(round(16 * 4 * beat * RATE))
    while len(track) < length + 2 * RATE:
        cut = len(track) - int(6 * RATE)  # before the ending
        cut -= cut % int(round(4 * beat * RATE))
        ramp = np.linspace(0, 1, fade)[:, None]
        joined = track[cut:cut + fade] * (1 - ramp) + track[cut - jump:cut - jump + fade] * ramp
        track = np.concatenate([track[:cut], joined, track[cut - jump + fade:]])
    return track


def mix(seconds: float) -> Path:
    plan = json.loads((WORK / "plan.json").read_text(encoding="utf-8"))
    length = int(seconds * RATE)
    voice = np.zeros((length, 2), "float32")
    talking = np.zeros(int(seconds * 100) + 2)
    for s in plan["scenes"]:
        clip, a = read(WORK / f"{s['id']}.wav", 1), int(s["start"] * RATE)
        clip = clip[: length - a]
        voice[a:a + len(clip)] += clip
        talking[int((s["start"] - 0.1) * 100):int((s["start"] + s["speech"] + 0.05) * 100)] = 1
    voice *= 10 ** (-17 / 20) / np.sqrt(np.mean(voice[np.abs(voice[:, 0]) > 0.01] ** 2))
    if (SOUND / "close-up.mp3").exists():
        track = read(SOUND / "close-up.mp3")
        begin = int(np.argmax(np.abs(track).max(1) > 0.02))
        track = longer(track[begin:], length, plan["beat"])[:length]
        track *= 10 ** (-17 / 20) / np.sqrt(np.mean(track**2))
    else:
        print("no music: see the first lines of sound.py", flush=True)
        track = np.zeros((length, 2), "float32")
    level = smooth(ALONE + (UNDER - ALONE) * talking, 0.35)
    x = np.arange(length) / RATE
    gain = np.interp(x, np.arange(len(level)) / 100, level) * np.clip((seconds - x) / 2.4, 0, 1) ** 1.3
    sounds = np.zeros((length, 2), "float32")
    for at, name, loud in json.loads((WORK / "cues.json").read_text(encoding="utf-8")):
        if name in MADE:
            make, strength = MADE[name]
            clip = np.repeat((make() * strength * loud * 0.42)[:, None], 2, 1)
        elif not (SOUND / f"{name}.wav").exists():
            continue
        else:
            clip = read(SOUND / f"{name}.wav") * RECORDED[name] * loud
            if name == "type":
                clip = clip[: int(0.85 * RATE)]
                clip[-4000:] *= np.linspace(1, 0, 4000)[:, None]
        a = max(0, int(at * RATE))
        clip = clip[: max(0, length - a)]
        sounds[a:a + len(clip)] += clip.astype("float32")
    everything = voice + track * gain[:, None] + sounds
    raw, done = WORK / "raw.wav", WORK / "mix.wav"
    sf.write(raw, everything * 0.5, RATE, subtype="FLOAT")
    lift = LOUD - loudness(raw)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af", f"volume={lift:.2f}dB,alimiter=limit=0.84:attack=4:release=60:level=false", "-ar", str(RATE), "-c:a", "pcm_s16le", str(done)], check=True)
    print(f"sound: {loudness(done):.1f} LUFS", flush=True)
    return done
