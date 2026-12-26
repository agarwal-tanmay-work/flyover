"""Did the fix slow the big vehicles down? Compare two periods and say how sure we are."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

from .constants import MAX_SPEED, MIN_SPEED
from .missed import SLOWER_BY, slowed, weights

SLOWER, FASTER, SAME, UNSURE = "slower", "faster", "no change", "cannot tell yet"

# A change this small is not worth a public claim, in km/h.
MATTERS = 5.0
MIN_FOR_AVERAGE = 20
MIN_CHANGE = 3.0  # smaller changes are never called slower or faster
MIN_VEHICLES = 60
MIN_DAYS = 8


@dataclass
class Period:
    """Vehicles seen in one period.

    `count` is +1 for a vehicle going the right way and -1 for one that seems to go the wrong way.
    False finds point either way equally often, so the wrong-way ones show how many false finds
    hide among the right-way ones, and at which speeds. Counting them as -1 takes those out.
    """

    speeds: np.ndarray  # as read, km/h
    days: np.ndarray  # the day of each vehicle
    looked: int  # number of clear days, including days without a vehicle
    count: np.ndarray | None = None
    least: np.ndarray | None = None  # the slowest speed at which each one would still have been found
    stands: np.ndarray | None = None  # how many vehicles each find stands for, see missed.py

    def __post_init__(self):
        self.speeds = np.asarray(self.speeds, float)
        self.days = np.asarray(self.days)
        self.count = np.ones(len(self.speeds)) if self.count is None else np.asarray(self.count, float)
        self.least = np.full(len(self.speeds), MIN_SPEED) if self.least is None else np.asarray(self.least, float)
        # Faster finds are kept, because in slower traffic they would be counted. For now they do not count.
        self.inside = self.speeds <= MAX_SPEED
        if self.stands is None:
            self.stands = np.zeros(len(self.speeds))
            self.stands[self.inside] = weights(self.speeds[self.inside], self.least[self.inside], self.count[self.inside])

    def only(self, chosen: np.ndarray, looked: int) -> Period:
        """Some of the vehicles, for example those of certain days."""
        return Period(self.speeds[chosen], self.days[chosen], looked, self.count[chosen], self.least[chosen])

    @property
    def vehicles(self) -> int:
        """Vehicles after taking out the likely mistakes."""
        return int(self.count[self.inside].sum())

    @property
    def enough(self) -> bool:
        """Too few vehicles, or too many mistakes among them, give no trustworthy average."""
        return self.vehicles >= MIN_FOR_AVERAGE and self.vehicles >= 0.35 * int(self.inside.sum())

    def average(self) -> float:
        """Average speed: mistakes taken out, and slow vehicles that were missed put back in."""
        return self.plain() if self.enough else float("nan")

    def plain(self) -> float:
        """The same without asking whether there are enough vehicles."""
        weight = self.count * self.stands
        return float((self.speeds * weight).sum() / weight.sum())


def period_of(stretch, start: str = "", end: str = "9999", side: int | None = None) -> Period:
    """The vehicles of a measured stretch between two dates."""
    groups = ((stretch.vehicles, 1), (stretch.mistakes, -1), (stretch.faster, 1), (stretch.faster_mistakes, -1))
    rows = [(v.speed, v.day, count, v.least) for group, count in groups for v in group if start <= v.day <= end and side in (None, v.side)]
    speeds, days, count, least = zip(*rows) if rows else ((), (), (), ())
    return Period(speeds, days, len({s.day for s in stretch.scenes if start <= s.day <= end}), count, least)


@dataclass
class Verdict:
    answer: str
    before: float
    after: float
    change: float
    low: float  # 95% range of the change
    high: float
    vehicles_before: int
    vehicles_after: int
    days_before: int
    days_after: int
    risk_change: float  # change in the risk of a fatal crash, -0.15 means 15% lower
    more_days: int  # further clear days needed for a clear answer, 0 when there is one

    def as_dict(self) -> dict:
        return asdict(self)


def _sums(period: Period, *columns: np.ndarray) -> list[np.ndarray]:
    """Add up the vehicles of each day."""
    names, day = np.unique(period.days, return_inverse=True)
    out = []
    for column in columns:
        total = np.zeros((len(names), *column.shape[1:]))
        np.add.at(total, day, column)
        out.append(total)
    return out


def _redraw(days: int, count: int, rng) -> np.ndarray:
    """How often each day is drawn. The first row is the period as it is, the others are redrawn at random.

    Vehicles seen on one day are not independent, so whole days are drawn, not single vehicles."""
    return np.vstack([np.ones(days), rng.multinomial(days, np.full(days, 1 / days), count)])


def _draws(period: Period, count: int, rng) -> np.ndarray:
    """Average speeds of randomly redrawn days."""
    weight = period.count * period.stands
    total, number = _sums(period, period.speeds * weight, weight)
    pick = _redraw(len(total), count, rng)[1:]
    vehicles = pick @ number
    usable = vehicles > 0.4 * number.sum()  # a draw that is nearly all mistakes says nothing
    return np.where(usable, pick @ total / np.where(usable, vehicles, 1), np.nan)


def _curves(period: Period, count: int, rng) -> np.ndarray:
    """What the plain average would be with all traffic slower by 0, 1, 2 ... km/h (draw x slower by)."""
    now, counted = slowed(period.speeds, period.least)
    weight = counted * period.count[:, None]
    total, number = _sums(period, now * weight, weight)
    pick = _redraw(len(total), count, rng)
    vehicles = pick @ number
    usable = vehicles > 0.15 * number[:, 0].sum()
    return np.where(usable, pick @ total / np.where(usable, vehicles, 1), np.nan)


def _change(before: np.ndarray, after: np.ndarray) -> np.ndarray:
    """By how much must one period drive slower to look like the other? Below zero: slower after the fix."""
    out = np.full(len(before), np.nan)
    for slow, fast, sign in ((after, before, -1), (before, after, 1)):
        falling = np.minimum.accumulate(np.where(np.isfinite(fast), fast, np.inf), axis=1)
        falling = np.where(np.isfinite(falling), falling, np.nan)
        target = slow[:, 0]
        for row in np.flatnonzero((slow[:, 0] <= fast[:, 0]) & np.isfinite(target)):
            known = np.isfinite(falling[row])
            out[row] = sign * np.interp(-target[row], -falling[row, known], SLOWER_BY[known])
    return out


def fatal_risk_change(before: float, after: float) -> float:
    """Nilsson's power model: the risk of a fatal crash follows the fourth power of average speed.

    The World Health Organization states the same rule as 4% more risk for every 1% more speed.
    """
    return (after / before) ** 4 - 1


def compare(before: Period, after: Period, draws: int = 2000, seed: int = 1) -> Verdict:
    counts = (before.vehicles, after.vehicles, before.looked, after.looked)
    if not (before.enough and after.enough) or min(counts[2:]) < 3:
        nan = float("nan")
        return Verdict(UNSURE, before.average(), after.average(), nan, nan, nan, *counts, nan, MIN_DAYS)
    rng = np.random.default_rng(seed)
    return _answer(before.average(), _change(_curves(before, draws, rng), _curves(after, draws, rng)), counts)


def compare_many(places: list[tuple[Period, Period]], draws: int = 2000, seed: int = 1) -> Verdict:
    """One answer for many places that got the same kind of fix.

    Each place is compared with itself and gets the same weight before and after. So a busy, fast
    road that happens to have more photos after the fix cannot fake a change.
    """
    places = [(b, a) for b, a in places if min(b.vehicles, a.vehicles) >= 5 and min(b.looked, a.looked) >= 3]
    counts = tuple(sum(c) for c in zip(*[(b.vehicles, a.vehicles, b.looked, a.looked) for b, a in places])) or (0, 0, 0, 0)
    if min(counts[:2]) < MIN_FOR_AVERAGE:
        nan = float("nan")
        return Verdict(UNSURE, nan, nan, nan, nan, nan, *counts, nan, MIN_DAYS)
    weight = np.array([b.vehicles * a.vehicles / (b.vehicles + a.vehicles) for b, a in places])
    weight = weight / weight.sum()
    rng = np.random.default_rng(seed)
    before, after = (sum(w * _curves(pair[i], draws, rng) for w, pair in zip(weight, places)) for i in (0, 1))
    return _answer(float(sum(w * b.plain() for w, (b, _) in zip(weight, places))), _change(before, after), counts)


def _answer(before: float, changes: np.ndarray, counts: tuple[int, int, int, int]) -> Verdict:
    """Turn the change, and how much it moves when days are redrawn, into words."""
    change, (low, high) = float(changes[0]), np.nanpercentile(changes[1:], [2.5, 97.5])
    enough = min(counts[:2]) >= MIN_VEHICLES and min(counts[2:]) >= MIN_DAYS
    if enough and high < 0 and change <= -MIN_CHANGE:
        answer = SLOWER
    elif enough and low > 0 and change >= MIN_CHANGE:
        answer = FASTER
    elif enough and -MATTERS < low and high < MATTERS:
        answer = SAME
    else:
        answer = UNSURE
    half = (high - low) / 2
    wanted = max(0.0, (half / 2.5) ** 2 - 1) * max(min(counts[2:]), 1)
    more = int(np.ceil(max(wanted, MIN_DAYS - min(counts[2:]), 0))) if answer == UNSURE else 0
    return Verdict(answer, before, before + change, change, float(low), float(high), *counts, fatal_risk_change(before, before + change), more)


@dataclass
class Agreement:
    """The same question answered six ways. One lucky setting must never decide a verdict."""

    answer: str
    change: float  # middle of the six
    low: float
    high: float
    before: float
    after: float
    ways: list[dict]


def settle(ways: list[tuple[str, Verdict]], needed: float = 0.8) -> Agreement:
    """Call it slower or faster only when nearly all ways agree."""
    results = [v for _, v in ways]
    votes = [v.answer for v in results]
    known = [v for v in results if not np.isnan(v.change)]
    if not known:
        nan = float("nan")
        return Agreement(UNSURE, nan, nan, nan, results[0].before, results[0].after,
                         [{"way": name, "answer": v.answer, "change": nan, "low": nan, "high": nan} for name, v in ways])
    results, changes = known, np.array([v.change for v in known])
    middle = results[int(np.argsort(changes)[len(changes) // 2])]
    low, high = float(np.median([v.low for v in results])), float(np.median([v.high for v in results]))
    answer = UNSURE
    for word in (SLOWER, FASTER):
        if votes.count(word) >= needed * len(votes):
            answer = word
    if answer == UNSURE and votes.count(UNSURE) < len(votes) / 2 and np.abs(changes).max() < MATTERS:
        answer = SAME
    return Agreement(answer, float(np.median(changes)), low, high, middle.before, middle.after,
                     [{"way": name, "answer": v.answer, "change": v.change, "low": v.low, "high": v.high} for name, v in ways])
