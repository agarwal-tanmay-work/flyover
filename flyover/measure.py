"""Measure one stretch of highway over one period, from the map to a list of vehicles."""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field

import numpy as np
from scipy.stats import binom

from . import average, catalog, photos, strips
from .constants import AROUND, MAX_SPEED, MIN_SPEED, STEP
from .finder import Found, find
from .roads import Line, Point, make_line


@dataclass
class Vehicle:
    day: str
    time: str  # UTC time of the photo
    side: int  # 0 or 1: which carriageway
    km: float  # along that carriageway
    lat: float
    lon: float
    speed: float  # km/h, as read
    score: float
    scene: str
    least: float = MIN_SPEED  # km/h: driving slower than this, it would have been missed


@dataclass
class Stretch:
    """Everything measured on one road in one go."""

    lines: list[Line]
    scenes: list[catalog.Scene]
    strip: strips.Strip
    vehicles: list[Vehicle]
    mistakes: list[Vehicle]  # seem to drive the wrong way: nearly always false finds
    looked_km: float  # clear road looked at, both sides, all days
    usable: list[np.ndarray] = field(repr=False, default_factory=list)
    profiles: list[np.ndarray] = field(repr=False, default_factory=list)
    stack: photos.Stack | None = field(repr=False, default=None)
    turned: list[int] = field(default_factory=list)  # days seen by the neighbouring sensor strip
    faster: list[Vehicle] = field(repr=False, default_factory=list)  # above MAX_SPEED: mostly cars, not counted
    faster_mistakes: list[Vehicle] = field(repr=False, default_factory=list)

    @property
    def days(self) -> list[str]:
        return [s.day for s in self.scenes]

    def average(self, days: list[int] | None = None) -> average.Average:
        """Average speed of all moving traffic, both sides together."""
        total = 0.0
        if days is None and self.turned:
            days = [i for i in range(len(self.scenes)) if i not in self.turned]
        for line, profile in zip(self.lines, self.profiles):
            curve, _ = average.match_curves(profile, days)
            total = total + (curve * self.strip.at(line.x)[None]).sum(1)
        return average.solve(total)


def _order(found: list[Found], lines: list[Line]) -> strips.Strip:
    x = np.concatenate([line.x[f.at] for f, line in zip(found, lines)])
    return strips.from_traffic(x, np.concatenate([f.speed for f in found]))


def from_stack(stack: photos.Stack, lines: list[Line], strip: strips.Strip | None = None) -> Stretch:
    """The measuring itself, once the photos are here. Works offline."""
    profiles = [photos.along_road(stack, line) for line in lines]
    return from_profiles(profiles, stack.scenes, lines, strip, stack)


def turned_days(day: np.ndarray, speed: np.ndarray, days: int) -> np.ndarray:
    """+1 for every day, -1 for days on which nearly everything seems to drive the wrong way.

    Close to the border between two sensor strips the satellite's path decides which strip sees the
    road. On a few days it is the neighbour, and all traffic seems to run backwards. That needs at
    least 4 vehicles, and must be out of reach for ordinary mistakes (up to 30% of the finds).
    """
    moving = np.abs(speed) > MIN_SPEED
    wrong = np.bincount(day[moving & (speed < 0)], minlength=days)
    every = np.bincount(day[moving], minlength=days)
    return np.where((wrong >= 4) & (binom.sf(wrong - 1, every, 0.3) < 0.01), -1, 1)


def from_profiles(profiles, scenes, lines, strip=None, stack=None, threshold: float = 5.5, around: int = AROUND) -> Stretch:
    return from_found([find(p, threshold=threshold, around=around) for p in profiles], profiles, scenes, lines, strip, stack)


def from_found(found: list[Found], profiles, scenes, lines, strip=None, stack=None) -> Stretch:
    """Turn the finds of both carriageways into vehicles with a place, a day and a direction."""
    strip = strip or _order(found, lines)
    groups: dict[tuple[bool, bool], list[Vehicle]] = {(right, truck): [] for right in (True, False) for truck in (True, False)}
    looked, usable = 0.0, []
    turn = turned_days(np.concatenate([f.day for f in found]), np.concatenate([f.speed * strip.at(line.x)[f.at] for f, line in zip(found, lines)]), len(scenes))
    for side, (line, f) in enumerate(zip(lines, found)):
        sign = strip.at(line.x)
        usable.append(f.usable & (sign != 0)[None])
        looked += float(usable[-1].sum()) * STEP / 1000
        speed = f.speed * sign[f.at] * turn[f.day]
        moving = np.abs(speed) > MIN_SPEED
        lat, lon = line.latlon(f.at[moving])
        for day, at, v, score, least, la, lo in zip(f.day[moving], f.at[moving], speed[moving], f.score[moving], f.least[moving], lat, lon):
            scene = scenes[day]
            groups[v > 0, abs(v) <= MAX_SPEED].append(
                Vehicle(scene.day, scene.time[11:19], side, round(at * STEP / 1000, 3), round(float(la), 5),
                        round(float(lo), 5), round(abs(float(v)), 1), round(float(score), 1), scene.id, round(float(least), 1)))
    for group in groups.values():
        group.sort(key=lambda v: (v.day, v.side, v.km))
    return Stretch(lines, scenes, strip, groups[True, True], groups[False, True], looked, usable, profiles, stack, np.flatnonzero(turn < 0).tolist(),
                   groups[True, False], groups[False, False])


SIX = [(name, threshold, around) for name, threshold in (("loose", 5.0), ("standard", 5.5), ("strict", 6.5)) for around in (7, 15)]


def six_ways(profiles, scenes, lines, strip) -> Iterator[tuple[str, Stretch]]:
    """Measure again with other settings: three thresholds, each with a small and a large background.

    The background is what the road looks like without traffic. Its size should not decide a
    verdict, and here we find out.
    """
    loosest = min(threshold for _, threshold, _ in SIX)
    every = {around: [find(p, threshold=loosest, around=around) for p in profiles] for around in {around for *_, around in SIX}}
    for name, threshold, around in SIX:  # a stricter threshold only keeps the stronger ones of the same finds
        yield f"{name}, {around} photos as background", from_found([f.stronger(threshold) for f in every[around]], profiles, scenes, lines, strip)


def measure(
    sides: list[list[Point]],
    periods: list[tuple[str, str]],
    photos_per_period: int = 36,
    max_cloud: float = 8.0,
    months: set[int] | None = None,
    progress: Callable[[str, int, int], None] | None = None,
) -> Stretch:
    """Download and measure. Several periods share one background, so they are treated alike."""
    tell = progress or (lambda *_: None)
    points = [p for side in sides for p in side]
    middle = sides[0][len(sides[0]) // 2]
    box = (min(p[1] for p in points), min(p[0] for p in points), max(p[1] for p in points), max(p[0] for p in points))
    tell("Finding satellite passes", 0, 1)
    passes = []
    for start, end in periods:
        found = catalog.search(*middle, start, end, max_cloud)
        if months:
            found = [s for s in found if dt.date.fromisoformat(s.day).month in months]
        passes.append(found)
    everything = catalog.best_tile([s for group in passes for s in group], box)
    if not everything:
        raise RuntimeError("No clear satellite photo of this place in the chosen dates.")
    tile = everything[0].tile
    chosen: dict[str, catalog.Scene] = {}
    for group in passes:
        for scene in catalog.spread([s for s in group if s.tile == tile], photos_per_period):
            chosen[scene.id] = scene
    scenes = sorted(chosen.values(), key=lambda s: s.time)
    # One orbit only: another orbit sees the road from another strip and another angle.
    orbits = [s.orbit for s in scenes]
    main = max(set(orbits), key=orbits.count)
    scenes = [s for s in scenes if s.orbit == main]
    lines = [make_line(side, scenes[0].epsg) for side in sides]
    stack = photos.read_stack(scenes, photos.bounds_of(lines), progress=lambda a, b: tell("Reading photos", a, b))
    tell("Finding vehicles", 0, 1)
    return from_stack(stack, lines)
