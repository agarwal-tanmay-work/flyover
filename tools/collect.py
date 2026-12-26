"""Download and measure one or more places from data/places.json (needs internet).

    python tools/collect.py nh16-cuttack nh48-surat
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flyover import chips, roads, store  # noqa: E402
from flyover.measure import measure  # noqa: E402
from flyover.places import DATA, get  # noqa: E402


def collect(place_id: str) -> None:
    begun = time.time()
    place = get(place_id)
    cache = DATA / "roads" / f"{place_id}.json"
    if cache.exists():
        road = json.loads(cache.read_text(encoding="utf-8"))
    else:
        road = roads.trace(place.lat, place.lon, place.km_each_way)
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(road), encoding="utf-8")
    print(place_id, road["ref"], road["name"], [round(roads.length_km(s), 1) for s in road["sides"]], f"road traced {time.time() - begun:.0f} s", flush=True)
    periods = [(a, b) for _, a, b in place.periods]
    stretch = measure(road["sides"], periods, photos_per_period=place_photos(place), months=set(place.months) if place.months else None)
    store.save(place_id, stretch)
    cut = {}
    best = sorted(range(len(stretch.vehicles)), key=lambda i: -stretch.vehicles[i].score)[:4000]
    index = {s.id: i for i, s in enumerate(stretch.scenes)}
    for i in best:
        v = stretch.vehicles[i]
        line = stretch.lines[v.side]
        at = int(round(v.km * 1000 / 2.5))
        picture = chips.from_stack(stretch.stack, index[v.scene], line.x[at], line.y[at])
        if picture is not None:
            cut[f"{v.scene}|{v.side}|{v.km:.3f}"] = picture
    (DATA / "chips").mkdir(exist_ok=True)
    stretch.stack.close()
    np.savez_compressed(DATA / "chips" / f"{place_id}.npz", keys=list(cut), pictures=np.array(list(cut.values()), "uint8"))
    average = stretch.average()
    speeds = np.array([v.speed for v in stretch.vehicles])
    print(place_id, len(stretch.scenes), "days", len(speeds), "right way", len(stretch.mistakes), "wrong way",
          f"plain {speeds.mean() if len(speeds) else 0:.0f} road average {average.speed:.0f} signal {average.signal:.0f}",
          stretch.strip, len(cut), "chips", f"{time.time() - begun:.0f} s", flush=True)


def place_photos(place) -> int:
    return 34 if len(place.periods) > 1 else 70 if place.id == "nh27-assam" else 30


if __name__ == "__main__":
    for wanted in sys.argv[1:]:
        try:
            collect(wanted)
        except Exception as error:  # keep going with the other places
            print(wanted, "failed:", type(error).__name__, str(error)[:200], flush=True)
