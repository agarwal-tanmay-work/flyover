"""Paint vehicles of known speed into real photos and see whether their average comes back right. Offline.

Nothing is learned or tuned from this. It is an exam: the average speed is worked out in the same way as
for real vehicles (missed.py), and here the right answer is known.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import numpy as np

from . import store
from .constants import DELAYS, KMH, MAX_SPEED, MIN_SPEED, STEP
from .finder import find
from .measure import from_profiles
from .missed import weights

ROADS = ("mumbai-pune", "nh19-kaushambi")
AVERAGES = (45, 53, 60, 68, 76)
PHOTOS = 30


def plant(profile: np.ndarray, sign: np.ndarray, mean: float, spread: float, rng, gap: float = 700.0):
    """Return a copy with planted vehicles, and the list of (day, metres, speed, sign).

    A vehicle is 9 to 17 m long, 3 to 22% brighter than the road, more often faint than bright, and
    blurred like the camera does.
    """
    out = profile.copy()
    length = profile.shape[2] * STEP
    truth = []
    for day in range(profile.shape[1]):
        spots = np.arange(400, length - 400, gap)
        for metres in spots + rng.uniform(-200, 200, len(spots)):
            at = int(metres / STEP)
            if sign[at] == 0:
                continue
            speed = max(8.0, rng.normal(mean, spread))
            contrast, size = 0.03 + 0.19 * rng.random() ** 2, rng.uniform(9, 17)
            width = np.sqrt(5.5**2 + size**2 / 12)
            truth.append((day, metres, speed, sign[at]))
            for colour in range(3):
                centre = metres + sign[at] * speed / KMH * (DELAYS[colour] - DELAYS[1])
                a, b = int((centre - 40) / STEP), int((centre + 40) / STEP)
                along = np.arange(a, b) * STEP
                out[colour, day, a:b] *= 1 + contrast * np.exp(-((along - centre) ** 2) / (2 * width**2))
    return out, truth


def one(name: str, mean: float, spread: float = 12.0) -> tuple[np.ndarray, np.ndarray]:
    """Planted speeds on one road, and what was found of them: speed, slowest findable speed, strength."""
    light, scenes, lines = store.load_parts(name)
    few = np.arange(len(scenes))[-PHOTOS:]  # photos that follow each other, like in a real check
    light, scenes = [p[:, few] for p in light], [scenes[i] for i in few]
    strip, rng = from_profiles(light, scenes, lines).strip, np.random.default_rng(int(mean) * 10 + len(name))
    true, found = [], []
    for profile, line in zip(light, lines):
        with_vehicles, truth = plant(profile, strip.at(line.x), mean, spread, rng)
        f = find(with_vehicles)
        for day, metres, speed, way in truth:
            if not f.usable[day, int(metres / STEP)] or not MIN_SPEED < speed <= MAX_SPEED:
                continue
            true.append(speed)
            near = np.nonzero((f.day == day) & (np.abs(f.at * STEP - metres) < 14))[0]
            if len(near):
                best = near[f.score[near].argmax()]
                if MIN_SPEED < way * f.speed[best] <= MAX_SPEED:
                    found.append((way * f.speed[best], f.least[best], f.score[best]))
    return np.array(true), np.array(found)


def exam(workers: int = 2) -> dict:
    """For traffic with a known average: the plain average of the finds, and the corrected one."""
    jobs = [(name, mean) for mean in AVERAGES for name in ROADS]
    with ProcessPoolExecutor(workers) as pool:
        parts = list(pool.map(one, *zip(*jobs)))
    table = {"true": [], "plain": [], "corrected": [], "planted": [], "found": [], "strength": []}
    for mean in AVERAGES:
        mine = [p for p, job in zip(parts, jobs) if job[1] == mean]
        true, found = np.concatenate([t for t, _ in mine]), np.concatenate([f for _, f in mine])
        weight = weights(found[:, 0], found[:, 1], np.ones(len(found)))
        table["true"].append(round(float(true.mean()), 1))
        table["plain"].append(round(float(found[:, 0].mean()), 1))
        table["corrected"].append(round(float((weight * found[:, 0]).sum() / weight.sum()), 1))
        table["planted"].append(len(true))
        table["found"].append(len(found))
        table["strength"].append(round(float(np.median(found[:, 2])), 1))
    return table
