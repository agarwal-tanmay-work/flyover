"""Speak the script, cut the pauses short, and lay the scenes on the beat of the music.

    python docs/video/voice.py

Uses Microsoft's free online voices (edge-tts). To use your own voice: record every scene as
docs/video/work/<id>-own.wav, then run    python docs/video/voice.py --own
"""

from __future__ import annotations

import asyncio
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
WORK = HERE / "work"
RATE = 48000
BEAT = 60 / 105  # seconds; the track runs at 105 beats a minute
COMMA, STOP = 0.14, 0.30  # the longest pause inside a sentence, and between two sentences
LEAD = 0.12  # the first word comes this soon


def read(path: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(RATE), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<f4").copy()


async def speak(text: str, voice: str, rate: str, path: Path) -> list[dict]:
    import edge_tts

    for attempt in range(6):  # the free service sometimes does not answer
        try:
            words = []
            with open(path, "wb") as sound:
                async for part in edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary").stream():
                    if part["type"] == "audio":
                        sound.write(part["data"])
                    elif part["type"] == "WordBoundary":
                        words.append({"word": part["text"], "at": part["offset"] / 1e7, "end": (part["offset"] + part["duration"]) / 1e7})
            return words
        except Exception:
            if attempt == 5:
                raise
            await asyncio.sleep(3 * (attempt + 1))
    return []


def longest(quiet: np.ndarray) -> tuple[int, int]:
    """The longest silence. A "t" inside a word is silent too, for a moment, and must stay as it is."""
    edges = np.flatnonzero(np.diff(np.r_[0, quiet.astype(int), 0]))
    runs = edges.reshape(-1, 2)
    return tuple(runs[np.argmax(runs[:, 1] - runs[:, 0])]) if len(runs) else (0, 0)


def tighten(sound: np.ndarray, words: list[dict], text: str) -> tuple[np.ndarray, list[dict]]:
    """Cut every pause down to what a lively speaker needs."""
    loud = np.sqrt(np.convolve(sound**2, np.ones(480) / 480, "same"))
    quiet = loud < 0.012
    out, moved, at = [], [], 0.0
    rest, spot = text, 0
    keep_from = max(0, int(words[0]["at"] * RATE) - int(0.02 * RATE))
    position = 0  # samples written so far
    for i, w in enumerate(words):
        k = rest.find(w["word"], spot)
        spot = k + len(w["word"]) if k >= 0 else spot
        ends = rest[spot:spot + 1] in ".?!"
        nxt = words[i + 1]["at"] if i + 1 < len(words) else len(sound) / RATE
        # Where the voice really stops and starts again between the two words
        a, b = int((w["at"] + w["end"]) / 2 * RATE), int(nxt * RATE) + int(0.05 * RATE)
        begin, stop = longest(quiet[a:b])
        begin, stop = (a + begin, a + stop) if stop > begin else (b, b)
        moved.append({"word": w["word"], "at": round((position + max(0, int(w["at"] * RATE) - keep_from)) / RATE, 3), "end": round((position + max(0, min(int(w["end"] * RATE), begin) - keep_from)) / RATE, 3)})
        limit = int((STOP if ends else COMMA) * RATE)
        if i + 1 == len(words):
            out.append(sound[keep_from:min(begin + int(0.06 * RATE), len(sound))])
        elif stop - begin > max(limit, int(0.13 * RATE)):
            half = limit // 2
            piece = sound[keep_from:begin + half].copy()
            fade = min(240, len(piece))
            piece[-fade:] *= np.linspace(1, 0, fade)
            out.append(piece)
            position += len(piece)
            keep_from = stop - (limit - half)
    return np.concatenate(out), moved


async def main() -> None:
    script = json.loads((HERE / "script.json").read_text(encoding="utf-8"))
    WORK.mkdir(exist_ok=True)
    own, plan, at = "--own" in sys.argv, [], LEAD
    for scene in script["scenes"]:
        if own:
            sound = read(WORK / f"{scene['id']}-own.wav")
            parts = scene["text"].split()
            letters, words, t = sum(len(w) + 1 for w in parts), [], 0.0
            for w in parts:  # words spread evenly over the recording
                d = len(sound) / RATE * (len(w) + 1) / letters
                words.append({"word": w.strip(".,?"), "at": round(t, 3), "end": round(t + d * 0.9, 3)})
                t += d
        else:
            raw = WORK / f"{scene['id']}.mp3"
            words = await speak(scene["text"], script["voice"], script["rate"], raw)
            sound, words = tighten(read(raw), words, scene["text"])
        sf.write(WORK / f"{scene['id']}.wav", sound, RATE)
        length = len(sound) / RATE
        plan.append({**scene, "start": round(at, 3), "speech": round(length, 3), "words": words})
        print(f"{at:6.2f}  {scene['id']:8s} {length:5.2f} s, {len(words) / length * 60:.0f} words a minute", flush=True)
        # The next scene starts on a beat, a short breath later.
        beats = np.ceil((at - LEAD + length + 0.22) / BEAT)
        at = float(beats * BEAT + LEAD)
    total = float(np.ceil((plan[-1]["start"] + plan[-1]["speech"] + 2.6) / BEAT) * BEAT)
    for a, b in zip(plan, plan[1:]):
        a["until"] = round(b["start"] - LEAD, 3)
    plan[-1]["until"] = round(total, 3)
    (WORK / "plan.json").write_text(json.dumps({"seconds": round(total, 3), "beat": BEAT, "lead": LEAD, "scenes": plan}, indent=1), encoding="utf-8")
    print(f"{total:6.2f} s in all")
    lines = ["# What is said in the film", "", "Say it lively, as to a friend. Record every part as its own file, for example `work/hook-own.wav`, and run `python docs/video/voice.py --own`, then `python docs/video/film.py`.", "",
             "| Starts at | File | Length | Words |", "|---|---|---|---|"]
    lines += [f"| {int(s['start']) // 60}:{int(s['start']) % 60:02d} | `{s['id']}-own.wav` | {s['speech']:.0f} s | {s['text']} |" for s in plan]
    (HERE / "SCRIPT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    asyncio.run(main())
