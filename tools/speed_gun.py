"""Compare FLYOVER with published speed gun surveys on Indian highways. Works offline.

    python tools/speed_gun.py

1. NH-16 between Debra and Buramala, West Bengal. Kumar and Maitra (IIT Kharagpur, 2024) measured with
   a laser speed gun: 85 of 100 trucks drove 58 km/h or less.
   https://doi.org/10.11175/easts.15.271
2. Delhi to Karnal, today NH-44. Velmurugan, Madhu and Reddy (CRRI, World Conference on Transport
   Research 2004) measured averages with a laser speed gun in 2001.
   https://wctrs-society.com/wp-content/uploads/abstracts/istanbul/2165.pdf

3. Ratulia Bazar, a market on NH-16. By the first paper, barricades and guards hold 85 of 100 trucks to 30 km/h
   there. Below 35 km/h FLYOVER finds nothing, so few trucks should be seen near the market. This did NOT come out:
   see market(). The place is known only from its kilometre mark and a football ground of that name on the map.

The surveys were not made for us, so three things differ: the year, the hour, and that FLYOVER counts
buses and a few cars together with the trucks.

One single speed from the satellite scatters more than one from a speed gun. That does not change an
average, but it pushes the "85 of 100" speed up. The scatter is known from the Finnish road sensors,
and is taken off. Both numbers are reported.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flyover import store, validate  # noqa: E402
from flyover.constants import STEP  # noqa: E402
from flyover.places import DATA  # noqa: E402
from flyover.report import average_range  # noqa: E402
from flyover.roads import make_line  # noqa: E402
from flyover.verdict import Period, period_of  # noqa: E402

FOLDER = DATA / "validation" / "speed_gun"
IDEAL = 5400.0  # metres west of the start of our stretch, which lies 0.4 km east of Debra
RATULIA = (22.4009, 87.6694)
ABOVE = 1.036  # 85 of 100 lie below the average plus this many standard deviations


def scatter() -> float:
    """How far one speed from the satellite is off, as a standard deviation that single mix-ups do not spoil."""
    miss = np.concatenate([validate.check(name)["miss"] for name in validate.MOTORWAYS])
    return float(1.4826 * np.median(np.abs(miss - np.median(miss))))


def part(stretch, metres: float) -> Period:
    """The vehicles on the first metres of the stretch, counted from its eastern end."""
    east = max(line.x.max() for line in stretch.lines)
    groups = ((stretch.vehicles, 1), (stretch.mistakes, -1), (stretch.faster, 1), (stretch.faster_mistakes, -1))
    rows = [(v.speed, v.day, count, v.least) for group, count in groups for v in group
            if stretch.lines[v.side].x[int(round(v.km * 1000 / STEP))] > east - metres]
    speeds, days, count, least = zip(*rows)
    return Period(speeds, days, len(stretch.scenes), count, least)


def fast(speeds: np.ndarray, weight: np.ndarray, noise: float) -> tuple[float, float]:
    """The speed that 85 of 100 stay below: as read, and with the scatter of single readings taken off."""
    order = np.argsort(speeds)
    share = np.maximum.accumulate(np.cumsum(weight[order]))
    average = (speeds * weight).sum() / weight.sum()
    spread = (weight * (speeds - average) ** 2).sum() / weight.sum()
    return float(np.interp(0.85, share / share[-1], speeds[order])), float(average + ABOVE * np.sqrt(max(spread - noise**2, 0)))


def debra(noise: float, metres: float) -> dict:
    period = part(store.load("nh16-debra", FOLDER), metres)
    weight = period.count * period.stands
    raw, clean = fast(period.speeds, weight, noise)
    names, day = np.unique(period.days, return_inverse=True)
    rng, draws = np.random.default_rng(5), []
    for _ in range(2000):  # redraw whole days, as everywhere else
        again = weight * rng.multinomial(len(names), np.full(len(names), 1 / len(names)))[day]
        if again.sum() > 0.4 * weight.sum():
            draws.append(fast(period.speeds, again, noise)[1])
    low, high = np.percentile(draws, [2.5, 97.5])
    return {"vehicles": int(period.vehicles), "average": period.average(), "fast": clean, "low": float(low), "high": float(high), "fast_as_read": raw}


def market() -> dict:
    """Trucks found within 300 m of Ratulia Bazar, and how many it would be if nothing were special there."""
    stretch = store.load("nh16-ratulia", FOLDER)
    seen = np.zeros(2)
    looked = np.zeros(2)
    for side, line in enumerate(stretch.lines):
        point = make_line([RATULIA, (RATULIA[0] + 0.001, RATULIA[1])], line.epsg)
        at = float(line.s[np.hypot(line.x - point.x[0], line.y - point.y[0]).argmin()])
        for group, count in ((stretch.vehicles, 1), (stretch.mistakes, -1)):
            away = np.array([abs(v.km * 1000 - at) for v in group if v.side == side])
            seen += count * np.array([(away < 300).sum(), (away > 700).sum()])
        km, away = stretch.usable[side].sum(0) * STEP / 1000, np.abs(line.s - at)
        looked += [km[away < 300].sum(), km[away > 700].sum()]
    return {"seen": int(seen[0]), "expected": float(seen[1] / looked[1] * looked[0]), "photos": len(stretch.scenes)}


def main() -> None:
    noise = scatter()
    karnal = period_of(store.load("nh44-karnal"))
    low, high = average_range(karnal)
    out = {
        "scatter": noise,
        "debra": {"gun": 58.0, "km": 5, **debra(noise, IDEAL), "whole_stretch": debra(noise, 1e6)},
        "karnal": {"loaded": 62.9, "empty": 67.7, "buses": 75.4, "year": 2001, "average": karnal.average(), "low": low, "high": high, "vehicles": int(karnal.vehicles)},
        "ratulia": market(),
    }
    out = json.loads(json.dumps(out), parse_float=lambda v: round(float(v), 1))
    (DATA / "validation" / "speed_gun.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    d, k = out["debra"], out["karnal"]
    print(f"NH-16 near Debra, {d['km']} km: 85 of 100 trucks stay below {d['gun']:.0f} km/h by the speed gun")
    print(f"  FLYOVER: {d['fast']} ({d['low']} to {d['high']}), as read {d['fast_as_read']}, {d['vehicles']} vehicles, average {d['average']}")
    print(f"Delhi to Karnal: speed gun in {k['year']}: loaded trucks {k['loaded']}, empty {k['empty']}, buses {k['buses']} km/h on average")
    print(f"  FLYOVER: {k['average']} ({k['low']} to {k['high']}), {k['vehicles']} vehicles")
    m = out["ratulia"]
    print(f"Ratulia Bazar: {m['seen']} trucks found within 300 m, {m['expected']} expected without a slow-down. Not confirmed")


if __name__ == "__main__":
    main()
