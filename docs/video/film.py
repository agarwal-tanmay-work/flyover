"""Make the demo film: pictures from film.html, voice, music and sounds, joined to FLYOVER-demo.mp4.

    python docs/video/ground.py        once: the satellite photos
    python docs/video/voice.py         the voice, and when each word is said
    python docs/video/clips.py         the website, photographed while it runs (needs `python -m flyover serve`)
    python docs/video/film.py          all pictures, the sound, the finished film
    python docs/video/film.py sheet 0 1.5 3 ...   a look at single moments, in seconds
    python docs/video/film.py sheet every 0.75    a look at the whole film

film.html paints any second of the film. Three browsers paint a third each, frame by frame.
"""

from __future__ import annotations

import asyncio
import base64
import functools
import http.server
import io
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

from playwright.async_api import async_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
WORK = HERE / "work"
FPS, PARTS = 30, 3


def serve() -> int:
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *_args):
            pass

    class Patient(http.server.ThreadingHTTPServer):
        request_queue_size = 128  # the browser asks for many pictures at once

    server = Patient(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server.server_address[1]


async def stage(browser, port: int):
    page = await browser.new_page(viewport={"width": 1920, "height": 1080})
    page.on("pageerror", lambda e: print("ERROR", e, flush=True))
    await page.goto(f"http://127.0.0.1:{port}/docs/video/film.html")
    return page, await page.evaluate("window.ready")


async def sheet(port: int, times: list[float], out: Path, columns: int = 5) -> None:
    from PIL import Image, ImageDraw

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page, info = await stage(browser, port)
        times = times or [i * 1.0 for i in range(int(info["seconds"]))]
        w, h = 500, 281
        board = Image.new("RGB", (columns * (w + 6), -(-len(times) // columns) * (h + 6)), (90, 90, 90))
        for i, t in enumerate(times):
            shot = Image.open(io.BytesIO(base64.b64decode(await page.evaluate("(t) => frame(t, 0.9)", t)))).resize((w, h), Image.LANCZOS)
            ImageDraw.Draw(shot).text((6, 4), f"{t:.2f}", fill=(255, 255, 0))
            board.paste(shot, ((i % columns) * (w + 6), (i // columns) * (h + 6)))
        board.save(out)
        await browser.close()


async def part(port: int, first: int, last: int, out: Path) -> None:
    """Paint the frames first to last and hand them to ffmpeg."""
    pipe = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-r", str(FPS), "-i", "-", "-vf", "scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p",
                             "-c:v", "libx264", "-preset", "veryfast", "-crf", "13", "-r", str(FPS), str(out)], stdin=subprocess.PIPE)
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page, _ = await stage(browser, port)
        for n in range(first, last):
            pipe.stdin.write(base64.b64decode(await page.evaluate("(t) => frame(t)", n / FPS)))
        await browser.close()
    pipe.stdin.close()
    pipe.wait()


def join(seconds: float) -> None:
    from sound import mix

    track = mix(seconds)
    lines = WORK / "parts.txt"
    lines.write_text("".join(f"file 'part{i}.mp4'\n" for i in range(PARTS)), encoding="utf-8")
    out = ROOT.parent / "FLYOVER-demo.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lines), "-i", str(track), "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "12M", "-bufsize", "24M", "-pix_fmt", "yuv420p",
                    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-t", f"{seconds:.3f}", str(out)], check=True)
    print("written", out.name, f"{out.stat().st_size / 1e6:.1f} MB", flush=True)


async def main() -> None:
    port, words = serve(), sys.argv[1:]
    seconds = json.loads((WORK / "plan.json").read_text(encoding="utf-8"))["seconds"]
    if words[:1] == ["sheet"]:
        every = float(words[2]) if words[1:2] == ["every"] else 0
        times = [i * every for i in range(int(seconds / every) + 1)] if every else [float(w) for w in words[1:]]
        await sheet(port, times, WORK / "sheet.png")
        return
    if words != ["join"]:
        begun, frames = time.time(), round(seconds * FPS)
        cuts = [round(frames * i / PARTS) for i in range(PARTS + 1)]
        jobs = [subprocess.Popen([sys.executable, str(HERE / "film.py"), "part", str(i), str(cuts[i]), str(cuts[i + 1])]) for i in range(PARTS)] if words[:1] != ["part"] else []
        if words[:1] == ["part"]:
            await part(port, int(words[2]), int(words[3]), WORK / f"part{words[1]}.mp4")
            return
        if any(job.wait() for job in jobs):
            raise SystemExit("One part of the pictures failed.")
        print(f"{frames} frames in {time.time() - begun:.0f} s", flush=True)
    async with async_playwright() as p:  # the stage knows when each sound belongs
        browser = await p.chromium.launch()
        _, info = await stage(browser, port)
        (WORK / "cues.json").write_text(json.dumps(info["cues"]), encoding="utf-8")
        await browser.close()
    join(seconds)


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    asyncio.run(main())
