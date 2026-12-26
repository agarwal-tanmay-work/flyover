"""Does the satellite's design predict which way traffic seems to move? One question per road (needs internet).

The photo's metadata names the sensor strip that saw each place. Odd strips see red after blue, even
strips before it. So the strip number alone says whether vehicles seem to drive forwards or
backwards, before any vehicle is looked at. Then the traffic is counted.

    python tools/direction.py            writes data/validation/direction_roads.json
    python tools/direction.py --again    counts the traffic again, with the strip numbers already known (offline)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flyover import catalog, store, strips  # noqa: E402
from flyover.constants import STEP  # noqa: E402
from flyover.places import DATA, load  # noqa: E402

NEAR = 1.6  # km to each side of the point


def ask(place, known: dict) -> list[dict]:
    """`known` holds strip numbers from an earlier run: (road, km) -> strip."""
    stretch = store.load(place.id)
    road = place.name if place.expressway else f"{place.ref} {place.name}"
    scene = None
    if not known:
        first = stretch.scenes[len(stretch.scenes) // 2]
        scene = next(s for s in catalog.search(place.lat, place.lon, first.day, first.day, 100.0) if s.tile == first.tile)
    line, rows = stretch.lines[0], []
    points = [line.km / 2] if stretch.strip.change_x is None else [2.0, line.km - 2.0]
    for km in points:
        at = int(km * 1000 / STEP)
        numbers = [known[road, round(km, 1)]] if (road, round(km, 1)) in known else [] if known else strips.detector_numbers(scene, line.x[at], line.y[at])
        if len(numbers) != 1:
            continue  # two strips overlap here, so nothing can be predicted
        x = line.x[at]

        def count(group, x=x) -> int:
            return sum(int(abs(stretch.lines[v.side].x[int(round(v.km * 1000 / STEP))] - x) < NEAR * 1000 or stretch.strip.change_x is None) for v in group)

        sign = int(stretch.strip.at(np.array([x]))[0])
        right, wrong = count(stretch.vehicles), count(stretch.mistakes)
        rows.append({"road": road, "km": round(km, 1), "strip": numbers[0], "predicted": strips.predicted_sign(numbers[0]),
                     "seen": sign, "forwards": right if sign > 0 else wrong, "backwards": wrong if sign > 0 else right})
    return rows


if __name__ == "__main__":
    path = DATA / "validation" / "direction_roads.json"
    earlier = {(r["road"], r["km"]): r["strip"] for r in json.loads(path.read_text(encoding="utf-8"))} if "--again" in sys.argv else {}
    out = []
    for place in load():
        try:
            for row in ask(place, earlier):
                out.append(row)
                print("ok   " if row["predicted"] == row["seen"] else "WRONG", row, flush=True)
        except Exception as error:
            print(place.id, type(error).__name__, str(error)[:120], flush=True)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(sum(r["predicted"] == r["seen"] for r in out), "of", len(out), "right")
