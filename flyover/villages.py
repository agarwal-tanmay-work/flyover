"""Do trucks slow down where people live? One answer from all measured highways together. Offline."""

from __future__ import annotations

import json

import numpy as np

from . import settlement, store
from .constants import STEP
from .places import DATA, load
from .verdict import Period, _draws


def report(draws: int = 2000) -> dict:
    names = json.loads((DATA / "village_names.json").read_text(encoding="utf-8"))
    inside, outside, roads, per_road, places = [], [], 0, [], []
    for place in load():
        path = DATA / "houses" / f"{place.id}.npz"
        if place.expressway or not path.exists():
            continue
        stretch = store.load(place.id)
        with np.load(path) as raw:
            built = [raw[f"side{i}"] for i in range(len(stretch.lines))]
        zones = [np.zeros(len(line.x), bool) for line in stretch.lines]
        found, seen, expected = 0, 0.0, 0.0
        for part in settlement.parts(stretch, built):
            lat, lon = settlement.middle_of(stretch, part)
            if names.get(f"{lat:.3f},{lon:.3f}", {}).get("kind") != "village":
                continue
            zones[part.side][part.a:part.b] = True
            found += 1
            seen += part.seen
            expected += part.expected
            places.append((lat, lon))
        if not found:
            continue
        roads += 1
        per_road.append({"id": place.id, "seen": int(seen), "expected": round(expected, 1)})
        for group, count in ((stretch.vehicles, 1), (stretch.mistakes, -1)):
            for v in group:
                at = int(round(v.km * 1000 / STEP))
                day = f"{place.id} {v.day}"
                if zones[v.side][at]:
                    inside.append((v.speed, day, count, v.least))
                elif built[v.side][at] <= settlement.SHARE:
                    outside.append((v.speed, day, count, v.least))

    def together(rows) -> Period:
        return Period([r[0] for r in rows], [r[1] for r in rows], 1, [r[2] for r in rows], [r[3] for r in rows])

    a, b = together(inside), together(outside)
    rng = np.random.default_rng(3)
    low_a, high_a = np.nanpercentile(_draws(a, draws, rng), [2.5, 97.5])
    low_b, high_b = np.nanpercentile(_draws(b, draws, rng), [2.5, 97.5])
    ratio = [sum(per_road[i]["seen"] for i in ix) / sum(per_road[i]["expected"] for i in ix) for ix in rng.integers(0, len(per_road), (draws, len(per_road)))]
    # The same village seen from both carriageways counts once.
    villages: list[tuple[float, float]] = []
    for lat, lon in places:
        if all(abs(lat - a) > 0.004 or abs(lon - b) > 0.004 for a, b in villages):
            villages.append((lat, lon))
    return {
        "roads": roads, "villages": len(villages),
        "between_houses": {"average": a.average(), "low": float(low_a), "high": float(high_a), "vehicles": a.vehicles},
        "open_road": {"average": b.average(), "low": float(low_b), "high": float(high_b), "vehicles": b.vehicles},
        "seen": sum(r["seen"] for r in per_road), "expected": round(sum(r["expected"] for r in per_road)),
        "ratio": sum(r["seen"] for r in per_road) / sum(r["expected"] for r in per_road),
        "ratio_low": float(np.percentile(ratio, 2.5)), "ratio_high": float(np.percentile(ratio, 97.5)), "per_road": per_road,
    }
