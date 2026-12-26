"""Do photos from 2018 to 2020 work as well as new ones? (needs internet, about 0.5 GB)

One busy road, 52 photos from 2018 to 2026. Measured twice: as the photos come, and with both
corrections (one brightness scale, photos laid exactly on top of each other).

    python tools/old_photos.py            writes data/validation/old_photos.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flyover import catalog, photos, store  # noqa: E402
from flyover.measure import from_stack  # noqa: E402
from flyover.places import DATA, get  # noqa: E402
from flyover.verdict import period_of  # noqa: E402

SPLIT = "2021-01-01"


def summary(stretch) -> dict:
    out = {}
    for name, start, end in (("old", "", SPLIT), ("new", SPLIT, "9999")):
        p = period_of(stretch, start, end)
        right = sum(start <= v.day < end for v in stretch.vehicles)
        wrong = sum(start <= v.day < end for v in stretch.mistakes)
        out[name] = {"photos": p.looked, "right": right, "wrong": wrong, "per_photo": round((right - wrong) / p.looked, 1), "average": None if p.average() != p.average() else round(p.average(), 1)}
    return out


def main(place_id: str = "nh44-shadnagar") -> None:
    place = get(place_id)
    _, known, lines = store.load_parts(place_id)

    def pick(start: str, end: str, count: int):
        found = [s for s in catalog.search(place.lat, place.lon, start, end, 6.0) if s.tile == known[0].tile and s.orbit == known[0].orbit]
        return catalog.spread(found, count)

    scenes = pick("2018-01-01", "2020-12-31", 28) + pick("2021-04-10", "2022-12-31", 10) + pick("2024-06-01", "2026-12-24", 14)
    stack = photos.read_stack(scenes, photos.bounds_of(lines))
    metres = np.hypot(*(stack.offsets * 10).T)
    corrected = summary(from_stack(stack, lines))
    for i, scene in enumerate(stack.scenes):  # take the corrections out again
        if scene.lift:
            day = stack.pixels[stack.keep[i]]
            stack.pixels[stack.keep[i]] = np.where(day > 0, day - scene.lift, 0)
    stack.offsets[:] = 0
    first = summary(from_stack(stack, lines))
    stack.close()
    out = {"road": f"{place.ref} {place.name}", "first_version": first, "corrected": corrected, "furthest_off_m": round(float(metres.max()), 1)}
    (DATA / "validation" / "old_photos.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
