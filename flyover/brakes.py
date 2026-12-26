"""Slow down the real traffic in real photos, and see whether the software notices. Works offline.

A false alarm test shows that nothing is invented. This is its counterpart: a change that is really
there must be found, and its size must be right. A vehicle that drives 5 km/h slower stands 0.7 m
less far ahead in the blue photo and 0.7 m less far in the red one. So the moving light of every
photo is shifted by exactly that much, for every vehicle at once, known or not. The road stays as it is.
"""

from __future__ import annotations

import numpy as np
from scipy.ndimage import map_coordinates

from . import store
from .constants import AROUND, DELAYS, KMH, MIN_SPEED, STEP
from .finder import background
from .measure import Stretch, six_ways
from .verdict import FASTER, SAME, SLOWER, Period, compare, period_of, settle

ROADS = ("mumbai-pune", "bengaluru-mysuru", "nh44-shadnagar", "nh52-solapur", "nh44-karnal", "yamuna")
SLOWED = (0.0, 3.0, 5.0, 8.0)  # km/h
TRIES = 60


def slowed(profile: np.ndarray, sign: np.ndarray, by: float) -> np.ndarray:
    """The same photos with all traffic `by` km/h slower."""
    if not by:
        return profile
    calm = np.exp(background(np.log(np.clip(profile, 1, None)), AROUND))
    moving, at = profile / calm, np.arange(profile.shape[2], dtype=float)
    out = profile.astype("float32")
    for colour in (0, 2):
        back = at - by / KMH * (DELAYS[1] - DELAYS[colour]) / STEP * sign
        for day in range(profile.shape[1]):
            out[colour, day] = map_coordinates(moving[colour, day], [back], order=3, mode="nearest") * calm[colour, min(day, calm.shape[1] - 1)]
    return out


def vehicles(road: Stretch, by: float) -> Period:
    """The vehicles in slowed photos.

    Shifting the light also moves false finds, which no fix would do. Those that seem to go the wrong
    way get faster by it instead of slower. They are put back in step, so that they still cancel out
    the false finds among the right-way ones.
    """
    p = period_of(road)
    speeds = np.where(p.count < 0, p.speeds - 2 * by, p.speeds)
    keep = speeds >= np.maximum(p.least, MIN_SPEED)
    return Period(speeds[keep], p.days[keep], p.looked, p.count[keep], p.least[keep])


def measured(name: str, by: float) -> tuple[np.ndarray, list]:
    """All clear days of one road, and its vehicles with all traffic slowed, once for each of the six ways."""
    road = store.load(name)
    profiles = [slowed(p, road.strip.at(line.x), by) for p, line in zip(road.profiles, road.lines)]
    ways = [(way, vehicles(again, by)) for way, again in six_ways(profiles, road.scenes, road.lines, road.strip)]
    return np.unique([s.day for s in road.scenes]), ways


def trial(before: list, after: list, days: np.ndarray, each: int, rng) -> tuple[str, float]:
    """One pretend fix: some days from the real photos, some other days from the slowed ones."""
    order, ways = rng.permutation(days), []
    for (way, a), (_, b) in zip(before, after):
        first, second = np.isin(a.days, order[:each]), np.isin(b.days, order[each:2 * each])
        ways.append((way, compare(a.only(first, each), b.only(second, each), draws=300, seed=int(rng.integers(1e9)))))
    result = settle(ways)
    return result.answer, result.change


def exam(name: str) -> list[dict]:
    """What the software says when nothing, a little and a lot has changed."""
    rows = []
    days, before = measured(name, 0.0)
    for by in SLOWED:
        after = measured(name, by)[1] if by else before
        each, rng = len(days) // 2, np.random.default_rng(11)
        answers = [trial(before, after, days, each, rng) for _ in range(TRIES)]
        words = [a for a, _ in answers]
        changes = np.array([c for _, c in answers])
        rows.append({"road": name, "slowed": by, "days": each, "tries": TRIES, "slower": words.count(SLOWER), "same": words.count(SAME),
                     "faster": words.count(FASTER), "measured": float(np.nanmean(changes)), "spread": float(np.nanstd(changes))})
    return rows
