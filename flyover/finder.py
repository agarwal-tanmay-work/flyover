"""Find moving vehicles: one bright (or dark) spot that sits in three places in the three colours."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.ndimage import gaussian_filter1d, maximum_filter, uniform_filter1d

from .constants import AROUND, DELAYS, KMH, SPEED_GRID, STEP


@dataclass
class Found:
    """Vehicles as columns. `speed` keeps its sign; see strips.py for what the sign means."""

    day: np.ndarray  # index into the list of days
    at: np.ndarray  # index along the line
    speed: np.ndarray  # km/h
    score: np.ndarray  # how far above the noise
    least: np.ndarray  # the slowest speed, km/h, at which this same vehicle would still have been found
    usable: np.ndarray  # day x distance: False under cloud or haze

    def __len__(self) -> int:
        return len(self.day)

    def stronger(self, threshold: float) -> Found:
        """Only the finds above a higher threshold. The same as searching again with it, but faster."""
        keep = self.score > threshold
        return Found(self.day[keep], self.at[keep], self.speed[keep], self.score[keep], self.least[keep], self.usable)


def background(light: np.ndarray, around: int) -> np.ndarray:
    """What the road looks like without traffic: the median of the `around` photos closest in time.

    `light` is colour x day x distance, with the days in the order of time.
    """
    days = light.shape[1]
    if days <= around:
        return np.median(light, axis=1, keepdims=True)
    out = np.empty_like(light)
    for day in range(days):
        first = min(max(0, day - around // 2), days - around)
        out[:, day] = np.median(light[:, first:first + around], axis=1)
    return out


def clean(profile: np.ndarray, cloud: float = 0.13, shadow: float = -0.22, around: int = AROUND) -> tuple[np.ndarray, np.ndarray]:
    """Remove the day's haze, then the road itself, and mark cloudy parts.

    `profile` is colour x day x distance. What is left is measured in units of that day's noise.
    """
    light = np.log(np.clip(profile, 1, None))
    light -= np.median(light, axis=2, keepdims=True)  # the day's brightness
    change = light - background(light, around)
    broad = uniform_filter1d(change, 161, axis=2)
    bad = (broad[0] > cloud) | (broad[0] < shadow) | (np.abs(broad[0] - broad[2]) > 0.10)
    bad = maximum_filter(bad, size=(1, 241))
    day_light = np.median(profile[0], axis=1)
    bad |= (day_light > 1.45 * np.median(day_light))[:, None]  # whole hazy days
    sharp = change - uniform_filter1d(change, 33, axis=2)
    noise = 1.4826 * np.median(np.abs(sharp), axis=2, keepdims=True) + 1e-6
    return sharp / noise, ~bad


def restless(sharp: np.ndarray) -> np.ndarray:
    """How much more than usual each place changes from day to day, 1 for ordinary road.

    Beside a toll gate vehicles queue in other spots every day. Their light mixes into patterns that
    look like fast vehicles, in both directions alike. There the evidence has to be stronger.
    """
    spot = uniform_filter1d(np.median(np.abs(sharp), axis=1), 25, axis=1)
    return np.maximum(1, spot / np.median(spot, axis=1, keepdims=True))[:, None]


def _shift(rows: np.ndarray, metres: float) -> np.ndarray:
    """Read every row `metres` further along the road."""
    n = rows.shape[1]
    at = np.arange(n) + metres / STEP
    low = np.clip(np.floor(at).astype(int), 0, n - 2)
    part = np.clip(at - low, 0, 1)
    return rows[:, low] * (1 - part) + rows[:, low + 1] * part


def _between(row: np.ndarray, at: np.ndarray) -> np.ndarray:
    """Read a row between its points, with a curve through the four nearest ones."""
    low = np.clip(np.floor(at).astype(int), 1, len(row) - 3)
    t = np.clip(at - low, 0, 1)
    return (-row[low - 1] * t * (t - 1) * (t - 2) / 6 + row[low] * (t + 1) * (t - 1) * (t - 2) / 2
            - row[low + 1] * (t + 1) * t * (t - 2) / 2 + row[low + 2] * (t + 1) * t * (t - 1) / 6)


def finest(colours: np.ndarray, day: int, at: int, speed: float, reach: float = 16.0) -> float:
    """Fit the speed of one vehicle again, in steps of 1 km/h around the first reading.

    The search reads between two points along a straight line. That flattens the top of the curve
    and pulls readings towards a few favourite speeds. Reading along a curve removes this.
    """
    way = np.sign(colours[1, day, at])
    trial = np.arange(speed - reach, speed + reach + 0.1, 1.0)
    metres = trial / KMH / STEP
    where = at + np.arange(-2, 2.1, 0.5)[:, None]  # the place itself is not exact either
    match = way * (_between(colours[0, day], where - (DELAYS[1] - DELAYS[0]) * metres) + _between(colours[1, day], where)
                   + _between(colours[2, day], where + (DELAYS[2] - DELAYS[1]) * metres))
    match = match.max(0)
    i = int(match.argmax())
    if not 0 < i < len(trial) - 1:
        return float(trial[i])
    left, middle, right = match[i - 1:i + 2]
    return float(trial[i] + 0.5 * (left - right) / (left - 2 * middle + right - 1e-9))


def slowest(colours: np.ndarray, day: np.ndarray, at: np.ndarray, speed: np.ndarray, score: np.ndarray, margin: float) -> np.ndarray:
    """How slow could each vehicle have been and still be told from a parked one?

    A slow vehicle leaves three dots that nearly touch. Strong light is still told apart then, weak
    light is not. So each vehicle has its own limit. It is found by moving its own dots closer together,
    step by step, until the finder would have called it "standing still".
    """
    n = colours.shape[2]
    row, way = np.arange(len(day)), np.sign(colours[1, day, at])
    out, open_ = np.abs(speed).copy(), np.ones(len(day), bool)
    for slower in range(1, 160):
        trial = np.abs(speed) - slower
        gap = np.sign(speed) * slower / KMH / STEP
        total = way * colours[1, day, at]
        for colour in (0, 2):
            where = np.clip(at + (DELAYS[colour] - DELAYS[1]) * gap, 0, n - 2.001)
            low = where.astype(int)
            total = total + way * (colours[colour, day, low] * (1 - where + low) + colours[colour, day, low + 1] * (where - low))
        open_ &= (score - total / np.sqrt(3) >= margin) & (trial > 0)
        if not open_.any():
            break
        out[row[open_]] = trial[open_]
    return out


def find(
    profile: np.ndarray,
    threshold: float = 5.5,
    each: float = 1.3,
    margin: float = 1.6,
    blur: float = 6.5,
    around: int = AROUND,
) -> Found:
    """Every vehicle that stands out in all three colours at one speed, and not at zero speed.

    threshold  combined strength of the three colours
    each       the weakest single colour must still be this strong
    margin     how much better the best speed must be than "standing still"
    around     how many photos make the background
    """
    sharp, usable = clean(profile, around=around)
    sharp = sharp / restless(sharp)
    colours = np.array([gaussian_filter1d(c, blur / STEP, axis=1) for c in sharp])
    colours /= 1.4826 * np.median(np.abs(colours), axis=2, keepdims=True) + 1e-9
    exact = np.clip(colours, -40, 40)
    colours = np.clip(colours, -9, 9)  # one very bright colour must not make up for the others
    speeds = np.array(SPEED_GRID, float)
    still = len(speeds) // 2
    n = colours.shape[2]
    rows = []
    for first in range(0, colours.shape[1], 12):  # a few days at a time: less memory, and faster
        blue, green, red = colours[:, first:first + 12]
        total = np.empty((len(speeds), *green.shape), "float32")
        lowest, highest = np.empty_like(total), np.empty_like(total)
        for i, speed in enumerate(speeds):
            v = speed / KMH
            b = _shift(blue, -(DELAYS[1] - DELAYS[0]) * v)
            r = _shift(red, (DELAYS[2] - DELAYS[1]) * v)
            total[i] = (b + green + r) / np.sqrt(3)
            lowest[i] = np.minimum(np.minimum(b, green), r)
            highest[i] = np.maximum(np.maximum(b, green), r)
        for bright, weakest in ((total, lowest), (-total, -highest)):  # bright vehicles, then dark ones
            best = bright.max(0)
            which = bright.argmax(0)
            peaks = (best > threshold) & (best == maximum_filter(best, size=(1, 17))) & usable[first:first + 12]
            for day, at in zip(*np.nonzero(peaks)):
                i = which[day, at]
                if not 40 <= at <= n - 41 or i in (0, len(speeds) - 1):
                    continue
                if weakest[i, day, at] < each or best[day, at] - bright[still, day, at] < margin:
                    continue
                y0, y1, y2 = bright[i - 1:i + 2, day, at]
                fine = np.clip(0.5 * (y0 - y2) / (y0 - 2 * y1 + y2 - 1e-9), -0.5, 0.5)
                rows.append((first + day, at, speeds[i] + 4 * fine, float(best[day, at])))
    rows.sort(key=lambda row: -row[3])
    kept: list[tuple] = []
    taken: dict[int, list[int]] = {}
    for row in rows:  # one vehicle, one row: drop weaker finds within 25 m
        if all(abs(row[1] - other) > 9 for other in taken.get(row[0], [])):
            taken.setdefault(row[0], []).append(row[1])
            kept.append(row)
    kept = [(day, at, finest(exact, day, at, speed), score) for day, at, speed, score in kept]
    table = np.array(kept, float).reshape(-1, 4)
    day, at = table[:, 0].astype(int), table[:, 1].astype(int)
    return Found(day, at, table[:, 2], table[:, 3], slowest(colours, day, at, table[:, 2], table[:, 3], margin), usable)
