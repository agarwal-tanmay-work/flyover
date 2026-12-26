"""Add older photos to a stored road, for example to see every single kilometre clearly (needs internet).

    python tools/extend.py nh44-shadnagar 2021-11-01 2024-10-31 75
    python tools/extend.py nh44-shadnagar              only fetch missing vehicle photos
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flyover import catalog, chips, photos, store  # noqa: E402
from flyover.constants import STEP  # noqa: E402
from flyover.measure import Stretch, from_profiles  # noqa: E402
from flyover.places import DATA, Place, get  # noqa: E402

PHOTOS = 4000  # at most this many vehicle photos per road


def vehicle_photos(place: Place, stretch: Stretch, stack: photos.Stack | None) -> None:
    """Keep a photo of the clearest vehicles. New ones are cut from the pixels in memory, others are downloaded."""
    path = DATA / "chips" / f"{place.id}.npz"
    album = chips.Album.load(path)
    index = {s.id: i for i, s in enumerate(stack.scenes)} if stack else {}
    kept, missing = {}, []
    for v in sorted(stretch.vehicles, key=lambda v: -v.score)[:PHOTOS]:
        key = f"{v.scene}|{v.side}|{v.km:.3f}"
        line, at = stretch.lines[v.side], int(round(v.km * 1000 / STEP))
        picture = album.find(v)
        if picture is None and v.scene in index:
            picture = chips.from_stack(stack, index[v.scene], line.x[at], line.y[at])
        if picture is None:
            missing.append((key, v.scene, line.x[at], line.y[at]))
        else:
            kept[key] = picture
    if missing:
        first, last = stretch.scenes[0].time[:10], stretch.scenes[-1].time[:10]
        known = {s.id: s for s in catalog.search(place.lat, place.lon, first, last, 100.0)}
        missing = [m for m in missing if m[1] in known]
        for (key, *_), picture in zip(missing, chips.fetch([(known[scene], x, y) for _, scene, x, y in missing])):
            if picture is not None and picture.shape == (chips.SIZE, chips.SIZE, 3):
                kept[key] = picture
    np.savez_compressed(path, keys=list(kept), pictures=np.array(list(kept.values()), "uint8"))
    print(place.id, len(kept), "vehicle photos,", len(missing), "of them downloaded one by one", flush=True)


def note_period(place_id: str, start: str) -> None:
    path = DATA / "places.json"
    places = json.loads(path.read_text(encoding="utf-8"))
    for place in places:
        if place["id"] == place_id and len(place["periods"]) == 1:
            end = place["periods"][0][2]
            place["periods"] = [[f"{start[:4]}\u2013{end[2:4]}", start, end]]
    path.write_text(json.dumps(places, ensure_ascii=False, indent=1), encoding="utf-8")


def main(place_id: str, start: str = "", end: str = "", count: int = 0) -> None:
    begun = time.time()
    place = get(place_id)
    if not count:
        return vehicle_photos(place, store.load(place_id), None)
    old, scenes, lines = store.load_parts(place_id)
    have = {s.day for s in scenes}
    new = [s for s in catalog.search(place.lat, place.lon, start, end, 8.0)
           if s.tile == scenes[0].tile and s.orbit == scenes[0].orbit and s.day not in have]
    new = catalog.spread(new, count)
    print(place_id, len(new), "older photos", flush=True)
    stack = photos.read_stack(new, photos.bounds_of(lines))
    fresh = [photos.along_road(stack, line) for line in lines]
    found = stack.scenes
    strip = from_profiles(old, scenes, lines).strip
    everything = [np.concatenate([a, b], 1) for a, b in zip(fresh, old)]
    order = np.argsort([s.time for s in found + scenes])
    joined = from_profiles([e[:, order] for e in everything], [(found + scenes)[i] for i in order], lines, strip)
    store.save(place_id, joined)
    note_period(place_id, start)
    vehicle_photos(place, joined, stack)
    stack.close()
    print(place_id, len(joined.scenes), "photos,", len(joined.vehicles), "vehicles,", len(joined.mistakes), f"mistakes, {time.time() - begun:.0f} s", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:4], *(int(n) for n in sys.argv[4:5]))
