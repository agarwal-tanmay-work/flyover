"""Which kind of fix works? One answer from many places that got the same fix.

A single village sees too few trucks for a quick answer. Ten villages with the same fix see ten
times as many. The list is an ordinary table (CSV) with one line per fix:

    name,lat,lon,date,kind
    Choryasi toll plaza,21.3034,72.9542,2026-05-01,barrier-free toll
"""

from __future__ import annotations

import csv
import datetime as dt
from collections import defaultdict
from pathlib import Path

from . import check, verdict
from .measure import measure


def read_list(path: Path) -> list[dict]:
    """Read the table and complain about the exact line that is wrong."""
    rows = []
    with open(path, newline="", encoding="utf-8-sig") as file:
        for number, row in enumerate(csv.DictReader(file), start=2):
            row = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items() if not isinstance(v, list)}
            try:
                rows.append({"name": row.get("name") or f"Line {number}", "lat": float(row["lat"]), "lon": float(row["lon"]),
                             "date": dt.date.fromisoformat(row["date"]), "kind": row.get("kind") or "all fixes"})
            except (KeyError, ValueError) as error:
                raise check.NotPossible(f"Line {number} needs a lat, a lon and a date like 2026-05-01 ({error}).") from error
    if not rows:
        raise check.NotPossible("The list is empty. It needs the columns name, lat, lon, date and kind.")
    return rows


def one_place(row: dict, today: dt.date, tell: check.Tell) -> list[tuple[str, verdict.Period, verdict.Period]]:
    periods, months = check.periods_for(row["date"], today)
    road = check.follow(row["lat"], row["lon"])
    stretch = measure(road["sides"], [p[1:] for p in periods], photos_per_period=26, months=months, progress=tell)
    try:
        return check.six_pairs(stretch, row["date"], tell)
    finally:
        stretch.stack.close()


def settle(places: dict[str, list]) -> dict:
    """The six-way verdict over all places of one kind, and a line for each place."""
    names = list(places)
    ways = []
    for i in range(6):
        ways.append((places[names[0]][i][0], verdict.compare_many([places[n][i][1:] for n in names])))
    each = []
    for name in names:
        _, before, after = places[name][3]  # a middle setting
        each.append({"name": name.split(". ", 1)[-1], "before": before.average(), "after": after.average(), "vehicles_before": before.vehicles, "vehicles_after": after.vehicles,
                     "days_before": before.looked, "days_after": after.looked})
    return {**vars(verdict.settle(ways)), "places": each}


def run(rows: list[dict], tell: check.Tell, today: dt.date | None = None, note=lambda text: None) -> dict:
    """Measure every place of the list, then answer once for every kind of fix."""
    today = today or dt.date.today()
    kinds: dict[str, dict] = defaultdict(dict)
    skipped = []
    for number, row in enumerate(rows, start=1):
        note(f"Place {number} of {len(rows)}: {row['name']}")
        try:
            kinds[row["kind"]][f"{number}. {row['name']}"] = one_place(row, today, tell)
        except (check.NotPossible, RuntimeError) as error:  # one bad place must not stop the list
            skipped.append({"name": row["name"], "why": str(error)})
    return {"kinds": {kind: settle(places) for kind, places in kinds.items()}, "skipped": skipped}
