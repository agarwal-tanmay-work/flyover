"""Do the three satellites read the same speeds? If one read faster, it could fake a change. Works offline.

Sentinel-2A, 2B and 2C pass over the same roads on different days. Every road is compared with itself.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

from . import store
from .places import load
from .verdict import Period, compare_many

PAIRS = (("S2A", "S2B", "2017"), ("S2C", "S2B", "2025"))  # the third one takes photos since 2025


def seen(place_id: str) -> tuple[list[tuple], list[tuple[str, str]]]:
    """Every vehicle of a road with the satellite that saw it, and the days of each satellite."""
    road = store.load(place_id)
    groups = ((road.vehicles, 1), (road.mistakes, -1), (road.faster, 1), (road.faster_mistakes, -1))
    return [(v.scene[:3], v.day, v.speed, count, v.least) for group, count in groups for v in group], [(s.id[:3], s.day) for s in road.scenes]


def _period(rows, scenes, satellite: str, since: str) -> Period:
    mine = [r for r in rows if r[0] == satellite and r[1] >= since]
    days = len({day for name, day in scenes if name == satellite and day >= since})
    return Period([r[2] for r in mine], [r[1] for r in mine], days, [r[3] for r in mine], [r[4] for r in mine])


def compare_all(workers: int = 3) -> list[dict]:
    with ProcessPoolExecutor(workers) as pool:
        roads = list(pool.map(seen, [p.id for p in load() if (store.PROFILES / f"{p.id}.npz").exists()]))
    out = []
    for one, other, since in PAIRS:
        pairs = [(_period(*road, other, since), _period(*road, one, since)) for road in roads]
        pairs = [p for p in pairs if min(p[0].vehicles, p[1].vehicles) >= 15 and min(p[0].looked, p[1].looked) >= 4]
        v = compare_many(pairs)
        out.append({"one": one, "other": other, "roads": len(pairs), "vehicles": v.vehicles_before + v.vehicles_after, "difference": v.change, "low": v.low, "high": v.high})
    return out
