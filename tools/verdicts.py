"""Answer "did the fix work?" six ways for every road that has a known change. Works offline.

    python tools/verdicts.py mumbai-pune

Some roads are measured in several parts that got the same fix. Then one verdict is given for all parts
together, in the same way as for a list of villages (see flyover/pool.py).
"""

from __future__ import annotations

import datetime as dt
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flyover import check, pool, store, verdict  # noqa: E402
from flyover.places import DATA, Place, load  # noqa: E402


def six(place: Place) -> tuple[str, float, list, dict]:
    """The vehicles of one part before and after the fix, measured six ways, and its numbers as shown on the website."""
    stretch, date = store.load(place.id), place.change["date"]
    a, b = verdict.period_of(stretch, "", date), verdict.period_of(stretch, date, "9999")
    shown = {"name": place.name, "before": a.average(), "after": b.average(), "vehicles_before": a.vehicles, "vehicles_after": b.vehicles, "days_before": a.looked, "days_after": b.looked}
    return place.name, stretch.lines[0].km, check.six_pairs(stretch, dt.date.fromisoformat(date), lambda *_: None), shown


def main(wanted: list[str]) -> None:
    path = DATA / "verdicts.json"
    known = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    places = [p for p in load() if p.change and (store.PROFILES / f"{p.id}.npz").exists()]
    groups = {p.id: [p, *(q for q in places if q.part_of == p.id)] for p in places if not p.part_of and (not wanted or p.id in wanted)}
    with ProcessPoolExecutor(3) as workers:  # the parts do not need each other
        done = dict(zip([p.id for g in groups.values() for p in g], workers.map(six, [p for g in groups.values() for p in g])))
    for place_id, parts in groups.items():
        out = pool.settle({f"{i}. {done[p.id][0]}": done[p.id][2] for i, p in enumerate(parts, start=1)})
        out["km"], out["places"] = round(sum(done[p.id][1] for p in parts), 1), [done[p.id][3] for p in parts]
        for w in out["ways"]:
            print(f"  {place_id}: {w['way']:34s} {w['change']:+.1f} ({w['low']:+.1f} to {w['high']:+.1f})  {w['answer']}")
        for p in out["places"]:
            print(f"    {p['name']}: {p['before']:.1f} -> {p['after']:.1f}, {p['vehicles_before']} + {p['vehicles_after']} vehicles, {p['days_before']} + {p['days_after']} days")
        print(f"{place_id}: {out['answer']}, {out['change']:+.1f} km/h ({out['low']:+.1f} to {out['high']:+.1f}), {out['km']} km")
        known[place_id] = out
    path.write_text(json.dumps(known, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
