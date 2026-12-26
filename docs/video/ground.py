"""The real satellite photos in the film (needs internet, about 200 MB, once).

    python docs/video/ground.py

- far.jpg    110 km around Solapur, for the flight from space down to one truck
- near.jpg   the same morning at full sharpness, 38 km wide, with the truck in the middle
- back/      the Mumbai\u2013Pune Expressway near Kamshet on 24 clear mornings, from 2026 back to 2022
"""

from __future__ import annotations

import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image, ImageFilter
from rasterio.enums import Resampling
from rasterio.warp import transform
from rasterio.windows import from_bounds

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))

from flyover import catalog, store  # noqa: E402
from flyover.photos import token  # noqa: E402

WORK = HERE / "work"
COLOURS = ("B04", "B03", "B02")


def read(scene, box=None, shape=None) -> np.ndarray:
    """Red, green and blue of a part of one photo, or of all of it, as measured."""
    def one(band: str) -> np.ndarray:
        for attempt in range(4):  # a dropped connection must not stop the whole film
            try:
                with rasterio.open(f"{scene.assets[band]['href']}?{token()}") as photo:
                    window = from_bounds(*box, transform=photo.transform).round_offsets().round_lengths() if box else None
                    return photo.read(1, window=window, out_shape=shape, resampling=Resampling.average).astype("float32")
            except rasterio.errors.RasterioError:
                if attempt == 3:
                    raise
                time.sleep(2 * (attempt + 1))

    with ThreadPoolExecutor(3) as pool:
        return np.stack(list(pool.map(one, COLOURS)), -1) + scene.lift


def grade(light: np.ndarray, low=None, high=None) -> np.ndarray:
    """Natural colours with the haze taken out."""
    seen = light[light.min(-1) > 0]
    low = np.percentile(seen, 0.5, axis=0) if low is None else low
    high = np.percentile(seen, 99.5, axis=0) if high is None else high
    v = np.clip((light - low) / (high - low), 0, 1) ** 0.62
    grey = v.mean(-1, keepdims=True)
    return (np.clip((grey + (v - grey) * 1.18 - 0.03) * 1.03, 0, 1) * 255).astype("uint8")


def flight() -> None:
    truck = json.loads((ROOT / "docs" / "deck" / "truck.json").read_text())
    scene = next(s for s in store.load_parts("nh52-solapur")[1] if s.day == truck["day"])
    scene = next(s for s in catalog.search(truck["lat"], truck["lon"], truck["day"], truck["day"], 60) if s.id == scene.id)
    x, y = (v[0] for v in transform("EPSG:4326", f"EPSG:{scene.epsg}", [truck["lon"]], [truck["lat"]]))
    near = read(scene, (x - 19200, y - 10800, x + 19200, y + 10800))
    low, high = np.percentile(near, 0.5, axis=(0, 1)), np.percentile(near, 99.5, axis=(0, 1))
    Image.fromarray(grade(near, low, high)).save(WORK / "near.jpg", quality=93)
    with rasterio.open(f"{scene.assets['B04']['href']}?{token()}") as photo:
        left, top = photo.bounds.left, photo.bounds.top
    far = read(scene, shape=(2745, 2745))
    Image.fromarray(grade(far, low, high)).save(WORK / "far.jpg", quality=92)
    where = {"far": {"x": (x - left) / 40, "y": (top - y) / 40, "metres": 40}, "near": {"x": 1920, "y": 1080, "metres": 10}, "day": scene.day, "time": scene.time}
    (WORK / "flight.json").write_text(json.dumps(where), encoding="utf-8")
    print("flight", near.shape, far.shape, where, flush=True)


def back(count: int = 24) -> None:
    folder = WORK / "back"
    folder.mkdir(parents=True, exist_ok=True)
    scenes = store.load_parts("mumbai-pune")[1]
    wanted = [scenes[i] for i in np.linspace(len(scenes) - 1, 0, count).round().astype(int)]
    known = {s.id: s for s in catalog.search(18.7365, 73.54, scenes[0].day, scenes[-1].day, 60)}
    x, y = (v[0] for v in transform("EPSG:4326", f"EPSG:{wanted[0].epsg}", [73.507], [18.7455]))
    days = []
    for i, s in enumerate(w for w in wanted if w.id in known):
        try:
            light = read(known[s.id], (x - 4800, y - 2700, x + 4800, y + 2700))
        except Exception as error:
            print("left out", s.day, error)
            continue
        Image.fromarray(grade(light)).resize((1920, 1080), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 70, 2)).save(folder / f"{len(days):02d}.jpg", quality=88)
        days.append(s.day)
        print(s.day, end=" ", flush=True)
    (WORK / "back.json").write_text(json.dumps(days), encoding="utf-8")
    print(len(days), "mornings")


if __name__ == "__main__":
    WORK.mkdir(exist_ok=True)
    flight()
    back()
