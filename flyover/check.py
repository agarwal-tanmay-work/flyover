"""Check any divided highway in India, live: from a point on the map to the finished answer."""

from __future__ import annotations

import datetime as dt
import json
import re
from collections.abc import Callable
from pathlib import Path

from . import chips, report, roads, settlement, verdict
from .constants import STEP
from .measure import measure, six_ways
from .places import Place

Tell = Callable[[str, int, int], None]
YEARS = 2
MAX_PHOTOS = 1000


class NotPossible(ValueError):
    """The question cannot be answered, with a reason a person can act on."""


def months_between(start: dt.date, end: dt.date) -> set[int]:
    out, day = set(), start.replace(day=1)
    while day <= end:
        out.add(day.month)
        day = (day.replace(day=28) + dt.timedelta(days=5)).replace(day=1)
    return out


def periods_for(date: dt.date | None, today: dt.date) -> tuple[list[tuple[str, str, str]], set[int] | None]:
    """Which photos to use. Before and after always cover the same months, so that seasons match."""
    if date is None:
        return [("Last 18 months", (today - dt.timedelta(days=548)).isoformat(), today.isoformat())], None
    if date > today - dt.timedelta(days=45):
        raise NotPossible("The fix is less than 45 days old. Too few flyovers since then. Try again later.")
    if date < dt.date(2019, 1, 1):
        raise NotPossible("Regular photos start in 2018, so the fix must be from 2019 or later.")
    end = min(today, date + dt.timedelta(days=365 * YEARS))
    start = max(dt.date(2018, 1, 1), date - dt.timedelta(days=365 * YEARS))
    months = months_between(date + dt.timedelta(days=1), end) if (end - date).days < 330 else None
    before = (date - dt.timedelta(days=1)).isoformat()
    return [("Before", start.isoformat(), before), ("After", date.isoformat(), end.isoformat())], months


def six_pairs(stretch, date: dt.date, tell: Tell) -> list[tuple[str, verdict.Period, verdict.Period]]:
    """The vehicles before and after the fix, measured with six different settings."""
    iso, out = date.isoformat(), []
    for i, (way, again) in enumerate(six_ways(stretch.profiles, stretch.scenes, stretch.lines, stretch.strip)):
        tell("Answering six ways", i + 1, 6)
        out.append((way, verdict.period_of(again, "", iso), verdict.period_of(again, iso, "9999")))
    return out


def follow(lat: float, lon: float, km_each_way: float = 4.4) -> dict:
    """The road at this point, or a reason a person can act on."""
    if not (6 < lat < 37.5 and 68 < lon < 97.6):
        raise NotPossible("This point is outside India.")
    try:
        return roads.trace(lat, lon, km_each_way)
    except roads.RoadNotFound as error:
        raise NotPossible(f"{error} FLYOVER needs a highway with separate carriageways.") from error


def run(lat: float, lon: float, date: dt.date | None, name: str, key: str, folder: Path, tell: Tell, today: dt.date | None = None) -> dict:
    if not (6 < lat < 37.5 and 68 < lon < 97.6):
        raise NotPossible("This point is outside India.")
    today = today or dt.date.today()
    periods, months = periods_for(date, today)
    tell("Following the road on the map", 0, 1)
    road = follow(lat, lon)
    stretch = measure(road["sides"], [p[1:] for p in periods], photos_per_period=26, months=months, progress=tell)
    ref = re.sub(r"^([A-Z]{2})\s*(\d)", r"\1-\2", (road["ref"] or "Highway").split(";")[0])
    known = name or (road["name"] if road["name"] not in ("", road["ref"]) else "")
    place = Place(
        id=key, name=known or f"{ref}, at {lat:.3f} {lon:.3f}", ref=ref, state="India", lat=lat, lon=lon, periods=periods,
        change={"date": date.isoformat(), "what": "Fix finished", "months": None} if date else None,
    )
    tell("Cutting out the vehicles", 0, 1)
    number, pictures, shown = {}, [], {}
    index = {s.id: i for i, s in enumerate(stretch.scenes)}
    for i, v in sorted(enumerate(stretch.vehicles), key=lambda pair: -pair[1].score)[:MAX_PHOTOS]:
        line, at = stretch.lines[v.side], int(round(v.km * 1000 / STEP))
        chip = chips.from_stack(stretch.stack, index[v.scene], line.x[at], line.y[at])
        if chip is not None:
            number[id(v)] = len(pictures)
            pictures.append(report.highlight(chip, float(line.tx[at]), float(line.ty[at])))
            shown[i] = report.clarity(pictures[-1])
    for part in ("chips", "strips", "roads"):
        (folder / part).mkdir(parents=True, exist_ok=True)
    if pictures:
        report.sheet(pictures).save(folder / "chips" / f"{key}.webp", lossless=True)
    strip = False
    try:
        report.strip_picture(stretch.lines[0], stretch.stack).save(folder / "strips" / f"{key}.webp", quality=84)
        strip = True
    finally:
        stretch.stack.close()
    tell("Looking for houses beside the road", 0, 1)
    try:
        built = settlement.without_junctions(stretch, [settlement.houses_beside(line) for line in stretch.lines])
    except Exception:
        built = None  # the land map is a bonus; the speeds do not need it
    out = report.detail(place, stretch, lambda v: number.get(id(v), -1), built, strip)
    out["clearest"] = report.clearest(shown)
    if date:
        ways = [(way, verdict.compare(before, after)) for way, before, after in six_pairs(stretch, date, tell)]
        out["settled"] = vars(verdict.settle(ways))
    out = report.clean(out)
    (folder / "roads" / f"{key}.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return out
