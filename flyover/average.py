"""The average speed of all traffic on a stretch, without having to pick out single vehicles.

Line up the three colours at every possible speed and add up how well they match, over all days
and the whole stretch. Anything that stands still matches equally well forwards and backwards, so
"forwards minus backwards" leaves only the moving traffic. That curve is then explained as a mix
of speeds.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from scipy.ndimage import gaussian_filter1d, uniform_filter1d
from scipy.optimize import nnls

from .constants import DELAYS, KMH, STEP
from .finder import _shift, clean

TRIAL = np.arange(0, 141, 4.0)  # speeds tried
MIX = np.arange(10, 146, 5.0)  # speeds the traffic can be made of
SMOOTH = 0.2  # how alike neighbouring speeds in the mix must be
BLUR = 6.0  # metres of smoothing along the road

# How wide a vehicle looks after the camera's blur, in metres. Chosen so that artificial traffic
# at 40 to 100 km/h is read back exactly (tests/test_engine.py). It was never fitted to the
# Finnish road sensors, so those remain an independent check.
SPOT = 6.0

# Below this the stretch had too little traffic for a trustworthy average.
MIN_SIGNAL = 400.0


@dataclass
class Average:
    speed: float  # km/h
    signal: float
    mix: np.ndarray  # share of the moving traffic at each speed in MIX

    @property
    def reliable(self) -> bool:
        return self.signal >= MIN_SIGNAL


def match_curves(profile: np.ndarray, days=None) -> tuple[np.ndarray, np.ndarray]:
    """Forwards minus backwards match, for every trial speed and every point of the road."""
    sharp, usable = clean(profile)
    colours = np.array([gaussian_filter1d(c, BLUR / STEP, axis=1) for c in sharp]).astype("float32")
    colours /= 1.4826 * np.median(np.abs(colours), axis=2, keepdims=True) + 1e-6
    colours = np.clip(colours, -8, 8) * usable
    if days is not None:
        colours, usable = colours[:, days], usable[days]
    blue, green, red = colours
    curve = np.zeros((len(TRIAL), green.shape[1]), "float32")
    for i, speed in enumerate(TRIAL):
        for way in (1, -1):
            v = way * speed / KMH
            b = _shift(blue, -(DELAYS[1] - DELAYS[0]) * v)
            r = _shift(red, (DELAYS[2] - DELAYS[1]) * v)
            curve[i] += way * (b * green + green * r + b * r).sum(0)
    return curve, usable.sum(0)


@lru_cache(maxsize=1)
def _kernel() -> np.ndarray:
    """The curve that traffic at one single speed gives, for every speed in MIX.

    A model vehicle is sent through the same filters as the real photos. How well its picture
    matches a shifted copy of itself is then known for every shift.
    """
    along = np.arange(-400, 400) * STEP
    vehicle = np.exp(-(along**2) / (2 * SPOT**2))
    vehicle = gaussian_filter1d(vehicle - uniform_filter1d(vehicle, 33), BLUR / STEP)
    shifts = np.arange(-60, 61)
    match = np.array([(vehicle * np.roll(vehicle, k)).sum() for k in shifts])
    match /= match.max()

    def likeness(metres):
        return np.interp(metres, shifts * STEP, match, left=0, right=0)

    out = np.zeros((len(TRIAL), len(MIX)))
    for gap in (DELAYS[1] - DELAYS[0], DELAYS[2] - DELAYS[1], DELAYS[2] - DELAYS[0]):
        out += likeness(gap * (TRIAL[:, None] - MIX[None]) / KMH) - likeness(gap * (TRIAL[:, None] + MIX[None]) / KMH)
    return out


def solve(curve: np.ndarray, smooth: float = SMOOTH) -> Average:
    """Explain one curve as a mix of speeds, none of them negative, neighbours alike."""
    curve = np.asarray(curve, float)
    size = np.abs(curve).max() + 1e-9
    bend = np.zeros((len(MIX) - 2, len(MIX)))
    for i in range(len(MIX) - 2):
        bend[i, i:i + 3] = (1, -2, 1)
    system = np.r_[_kernel(), smooth * np.sqrt(len(TRIAL)) * bend]
    share, _ = nnls(system, np.r_[curve / size, np.zeros(len(bend))])
    if share.sum() == 0:
        return Average(float("nan"), 0.0, share)
    share = share / share.sum()
    return Average(float((share * MIX).sum()), float(curve.max() / 100), share)
