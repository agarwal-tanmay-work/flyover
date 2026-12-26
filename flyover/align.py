"""Lay all photos exactly on top of each other.

Until 2021 the satellite's photos could sit up to 12 m away from each other, more than one pixel.
Then the road of one day lies beside the road of another, and vehicles drown in the difference.
The ground itself tells how far a photo is off: fields, houses and rivers do not move.
"""

from __future__ import annotations

import numpy as np
from scipy.ndimage import gaussian_filter

BANDS = (1, 2)  # green and red; both must agree
LIMIT = 2.5  # pixels: nothing real is further off
CLEAR = 18.0  # how far the match must stand out


def _texture(patch: np.ndarray) -> np.ndarray:
    """Edges and patterns of the ground, without light and haze."""
    light = np.log(np.clip(patch.astype("float32"), 1, None))
    light = gaussian_filter(light, 0.7) - gaussian_filter(light, 6)
    top = np.percentile(np.abs(light), 98)
    return np.clip(light, -top, top)


def _offset(reference: np.ndarray, other: np.ndarray, window: np.ndarray) -> tuple[float, float, float]:
    """How many rows and columns `other` is moved, to a tenth of a pixel, and how clear that is."""
    a, b = np.fft.rfft2(reference * window), np.fft.rfft2(other * window)
    product = b * np.conj(a)
    match = np.fft.fftshift(np.fft.irfft2(product / (np.sqrt(np.abs(product)) + 1e-9), s=reference.shape))
    row, column = reference.shape[0] // 2, reference.shape[1] // 2
    near = match[row - 4:row + 5, column - 4:column + 5]
    i, j = np.unravel_index(near.argmax(), near.shape)
    if not (0 < i < 8 and 0 < j < 8):
        return 0.0, 0.0, 0.0

    def between(left, middle, right):  # top of the parabola through three points
        return (left - right) / (2 * (left - 2 * middle + right))

    return (i - 4 + between(near[i - 1, j], near[i, j], near[i + 1, j]), j - 4 + between(near[i, j - 1], near[i, j], near[i, j + 1]),
            float(near.max() / match.std()))


def offsets(day_patch, dates: list[str], check: list[int], newest: int = 12, size: int = 480) -> np.ndarray:
    """Rows and columns by which each day is off, measured against the newest photos.

    `day_patch(i)` gives the pixels of one day: colour x row x column. Only the days in `check` are
    measured, the others stay at zero. A piece of 4.8 km from the middle is enough.
    """
    out = np.zeros((len(dates), 2))
    if not check or len(dates) < 5:
        return out
    rows, columns = day_patch(0).shape[1:]
    if min(rows, columns) < 40:
        return out  # too little ground to compare
    top, left = max(0, (rows - size) // 2), max(0, (columns - size) // 2)
    piece = np.s_[top:top + size, left:left + size]
    shape = day_patch(0)[0][piece].shape
    window = np.hanning(shape[0])[:, None] * np.hanning(shape[1])[None]
    recent = np.argsort(dates)[-newest:]
    results = []
    for band in BANDS:
        reference = np.median(np.stack([_texture(day_patch(int(i))[band][piece]) for i in recent]), 0)
        results.append([_offset(reference, _texture(day_patch(i)[band][piece]), window) for i in check])
    a, b = np.array(results)
    sure = (np.minimum(a[:, 2], b[:, 2]) > CLEAR) & (np.abs(a[:, :2] - b[:, :2]).max(1) < 0.25) & (np.abs(a[:, :2]).max(1) < LIMIT)
    out[np.array(check)[sure]] = (a[sure, :2] + b[sure, :2]) / 2
    return out
