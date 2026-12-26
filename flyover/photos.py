"""Read only the part of each satellite photo that holds the road."""

from __future__ import annotations

import os
import shutil
import tempfile

os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
os.environ.setdefault("GDAL_HTTP_MULTIRANGE", "YES")
os.environ.setdefault("GDAL_HTTP_MERGE_CONSECUTIVE_RANGES", "YES")
os.environ.setdefault("GDAL_CACHEMAX", "64")
os.environ.setdefault("GDAL_HTTP_TIMEOUT", "25")
os.environ.setdefault("GDAL_HTTP_MAX_RETRY", "2")

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass

import numpy as np
import rasterio
from affine import Affine
from rasterio.windows import from_bounds
from scipy.ndimage import map_coordinates

from . import align
from .catalog import Scene, token
from .constants import BANDS
from .roads import Line


@dataclass
class Stack:
    """The same patch of ground on many days, in blue, green and red."""

    scenes: list[Scene]
    pixels: np.ndarray  # every requested day, colour, row, column (kept on disk)
    keep: np.ndarray  # which of those days are usable, in the order of `scenes`
    transform: Affine
    folder: str
    offsets: np.ndarray  # rows and columns by which each usable day is off, see align.py

    def day(self, index: int) -> np.ndarray:
        """Blue, green and red pixels of one usable day."""
        return self.pixels[self.keep[index]]

    def close(self) -> None:
        """Delete the temporary file."""
        self.pixels = np.empty((0, 3, 1, 1), "uint16")
        shutil.rmtree(self.folder, ignore_errors=True)


def bounds_of(lines: list[Line], pad: float = 130) -> tuple[float, float, float, float]:
    return (
        min(line.x.min() for line in lines) - pad,
        min(line.y.min() for line in lines) - pad,
        max(line.x.max() for line in lines) + pad,
        max(line.y.max() for line in lines) + pad,
    )


def _read(scene: Scene, band: str, bounds) -> tuple[np.ndarray, Affine] | None:
    try:
        with rasterio.open(f"{scene.assets[band]['href']}?{token()}") as photo:
            window = from_bounds(*bounds, transform=photo.transform).round_offsets().round_lengths()
            return photo.read(1, window=window), photo.window_transform(window)
    except Exception:
        return None  # one bad download must not stop a run; the day is left out


def read_stack(
    scenes: list[Scene],
    bounds,
    threads: int = 10,
    progress: Callable[[int, int], None] | None = None,
) -> Stack:
    """Download the patch for every day. Days with missing or empty pixels are dropped.

    The pixels live in a temporary file, not in memory, so a long road also fits on a small laptop.
    """
    first = next((part for scene in scenes[:6] if (part := _read(scene, BANDS[0], bounds))), None)
    if first is None:
        raise RuntimeError("No photo could be downloaded. Check the internet connection and try again.")
    shape, where = first[0].shape, first[1]
    folder = tempfile.mkdtemp(prefix="flyover-")
    pixels = np.lib.format.open_memmap(
        os.path.join(folder, "pixels.npy"), mode="w+", dtype="uint16", shape=(len(scenes), len(BANDS), *shape)
    )

    def fetch(job: tuple[int, int]) -> tuple[int, bool]:
        day, colour = job
        part = _read(scenes[day], BANDS[colour], bounds)
        if part is None or part[0].shape != shape or (part[0] == 0).mean() > 0.3:
            return day, False
        lift = scenes[day].lift
        pixels[day, colour] = np.where(part[0] > 0, np.minimum(part[0].astype("uint32") + lift, 65535), 0) if lift else part[0]
        return day, True

    good = np.zeros(len(scenes), int)
    with ThreadPoolExecutor(threads) as pool:
        jobs = [(day, colour) for day in range(len(scenes)) for colour in range(len(BANDS))]
        for done, job in enumerate(as_completed([pool.submit(fetch, job) for job in jobs]), start=1):
            day, fine = job.result()
            good[day] += fine
            if progress and done % len(BANDS) == 0:
                progress(done // len(BANDS), len(scenes))
    keep = np.nonzero(good == len(BANDS))[0]
    if len(keep) < 3:
        raise RuntimeError("Too few usable photos could be downloaded. Check the internet connection and try again.")
    kept = [scenes[i] for i in keep]
    # Photos in the older format (before 2022) can sit a pixel beside the newer ones.
    older = [i for i, scene in enumerate(kept) if scene.lift]
    return Stack(kept, pixels, keep, where, folder, align.offsets(lambda i: pixels[keep[i]], [s.day for s in kept], older))


def along_road(stack: Stack, line: Line, side: float = 0.0, half_width: float = 3.0) -> np.ndarray:
    """Brightness along the carriageway: colour x day x distance. Averages a strip a few metres wide."""
    total = 0.0
    offsets = np.arange(-half_width, half_width + 0.1, 3)
    for offset in offsets:
        x = line.x + (offset + side) * line.ty
        y = line.y - (offset + side) * line.tx
        column = (x - stack.transform.c) / stack.transform.a - 0.5
        row = (y - stack.transform.f) / stack.transform.e - 0.5
        total = total + np.stack([
            np.stack([
                map_coordinates(stack.day(d)[b].astype("float32"), [row + stack.offsets[d, 0], column + stack.offsets[d, 1]], order=1, mode="nearest")
                for d in range(len(stack.scenes))
            ])
            for b in range(len(BANDS))
        ])
    return total / len(offsets)
