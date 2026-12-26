"""Cut the real photo of a single vehicle, so nobody has to take a number on trust."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import numpy as np
import rasterio
from rasterio.windows import Window

from .catalog import Scene, token
from .photos import Stack

SIZE = 25  # pixels of 10 m, so a chip shows 250 m x 250 m


def colour(patch: np.ndarray) -> np.ndarray:
    """Blue, green, red raw values to an ordinary colour picture. Each colour is stretched the same way."""
    rgb = patch[::-1].astype("float32").transpose(1, 2, 0)
    low, high = np.percentile(rgb, 1, axis=(0, 1)), np.percentile(rgb, 99.6, axis=(0, 1))
    scaled = np.clip((rgb - low) / np.maximum(high - low, 60), 0, 1)
    return (255 * scaled**0.85).astype("uint8")


def from_stack(stack: Stack, day: int, x: float, y: float, size: int = SIZE) -> np.ndarray | None:
    column = int((x - stack.transform.c) / stack.transform.a + stack.offsets[day, 1])
    row = int((y - stack.transform.f) / stack.transform.e + stack.offsets[day, 0])
    half = size // 2
    height, width = stack.pixels.shape[2:]
    if not (half <= row < height - half and half <= column < width - half):
        return None
    return colour(stack.day(day)[:, row - half:row + half + 1, column - half:column + half + 1])


def fetch(jobs: list[tuple[Scene, float, float]], size: int = SIZE, threads: int = 6) -> list[np.ndarray | None]:
    """Download single chips for scenes whose photos are no longer in memory.

    All vehicles of one day are read from the same open photo, so shared parts are downloaded once.
    """
    days: dict[str, list[int]] = {}
    for i, (scene, _, _) in enumerate(jobs):
        days.setdefault(scene.id, []).append(i)
    out: list[np.ndarray | None] = [None] * len(jobs)

    def one(numbers: list[int]) -> None:
        scene, bands = jobs[numbers[0]][0], []
        try:
            for band in ("B02", "B03", "B04"):
                with rasterio.open(f"{scene.assets[band]['href']}?{token()}") as photo:
                    parts = []
                    for i in sorted(numbers, key=lambda n: jobs[n][1]):
                        row, column = photo.index(jobs[i][1], jobs[i][2])
                        parts.append((i, photo.read(1, window=Window(column - size // 2, row - size // 2, size, size), boundless=True)))
                    bands.append(dict(parts))
        except Exception:
            return  # one day that cannot be read only costs its own photos
        for i in numbers:
            out[i] = colour(np.stack([b[i] for b in bands]))

    with ThreadPoolExecutor(threads) as pool:
        list(pool.map(one, days.values()))
    return out


class Album:
    """Stored photos of vehicles. A small shift of the measured place still finds the same photo."""

    def __init__(self, keys=(), pictures=()):
        self.parts: dict[tuple[str, str], list[tuple[float, np.ndarray]]] = {}
        for key, picture in zip(keys, pictures):
            scene, side, km = str(key).split("|")
            self.parts.setdefault((scene, side), []).append((float(km), picture))

    @classmethod
    def load(cls, path) -> Album:
        if not path.exists():
            return cls()
        with np.load(path) as raw:
            return cls(raw["keys"], raw["pictures"])

    def find(self, vehicle, reach: float = 0.02) -> np.ndarray | None:
        """The photo of this vehicle, if one was stored within 20 metres."""
        near = [p for name in (vehicle.scene, vehicle.day) for p in self.parts.get((name, str(vehicle.side)), []) if abs(p[0] - vehicle.km) <= reach]
        return min(near, key=lambda p: abs(p[0] - vehicle.km))[1] if near else None
