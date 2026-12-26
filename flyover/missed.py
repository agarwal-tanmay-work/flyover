"""Slow vehicles are missed more often than fast ones. Two ways to make up for it, without any tuning.

The finder must be sure that a vehicle is not parked. For a bright truck that is easy even at 35 km/h,
for a faint one only above 60 or 70. So a plain average runs too high, and a real slow-down looks too
small. Astronomers have the same problem with faint stars. Their way out (Lynden-Bell, 1971) is to work
out, for every object, the limit up to which it would still have been found. Here that limit is a speed,
and finder.slowest() works it out for every vehicle.

1. weights(): how many vehicles does each find stand for? Used for the average speed of a road.
2. slowed(): what would the finds of one period look like if all of them drove slower? Some would drop
   below their own limit and vanish, as in real photos. Used to compare two periods.
"""

from __future__ import annotations

import numpy as np

from .constants import MAX_SPEED, MIN_SPEED

MOST = 12.0  # one find never stands for more vehicles than this
SLOWER_BY = np.arange(0.0, 31.0)  # km/h


def weights(speed, least, count, rounds: int = 60) -> np.ndarray:
    """How many vehicles each find stands for: 1 when none like it are missed, more for slow ones.

    `least` is the slowest speed at which each vehicle would still have been found. `count` is -1 for
    finds that go the wrong way (see verdict.Period).
    """
    speed, count = np.asarray(speed, float), np.asarray(count, float)
    if len(speed) < 3:
        return np.ones(len(speed))
    limit = np.minimum(np.maximum(np.asarray(least, float), MIN_SPEED), speed)
    by_speed, by_limit = np.argsort(speed), np.argsort(limit)
    first = np.searchsorted(speed[by_speed], limit)  # vehicles from here on are inside this one's range
    known = np.searchsorted(limit[by_limit], speed, side="right")  # so many ranges include this speed
    each = np.ones(len(speed))
    for _ in range(rounds):
        above = np.cumsum((count * each)[by_speed][::-1])[::-1]
        ranges = np.cumsum((count / np.maximum(above[first], 0.5))[by_limit])[known - 1]
        new = 1 / np.maximum(ranges, 1e-9)
        new = np.clip(new / new[by_speed[-1]], 1, MOST)
        done = np.abs(new - each).max() < 1e-3
        each = new
        if done:
            break
    return each


def slowed(speed, least) -> tuple[np.ndarray, np.ndarray]:
    """Every vehicle with all traffic slower by 0, 1, 2 ... 30 km/h: its speed, and whether it would still be counted."""
    now = np.asarray(speed, float)[:, None] - SLOWER_BY
    limit = np.minimum(np.maximum(np.asarray(least, float), MIN_SPEED), np.asarray(speed, float))
    return now, (now >= limit[:, None]) & (now <= MAX_SPEED)
