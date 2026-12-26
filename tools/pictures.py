"""Make the pictures for the website: the highway unrolled into a strip, and photos of vehicles.

    python tools/pictures.py            all places that still miss a picture
    python tools/pictures.py yamuna     one place
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flyover import catalog, chips, photos, report, store  # noqa: E402
from flyover.constants import STEP  # noqa: E402
from flyover.places import DATA, load  # noqa: E402

STRIP = DATA / "strips"
PAD = 380  # metres of ground around the road


def make(place) -> None:
    begun = time.time()
    profiles, scenes, lines = store.load_parts(place.id)
    middle = place.lat, place.lon
    clear = [s for s in catalog.search(*middle, "2025-01-01", "2026-12-24", 3.0) if s.tile == scenes[0].tile and s.orbit == scenes[0].orbit]
    STRIP.mkdir(parents=True, exist_ok=True)
    out = STRIP / f"{place.id}.webp"
    if not out.exists() and len(clear) >= 5:
        stack = photos.read_stack(catalog.spread(clear, 5), photos.bounds_of(lines[:1], pad=PAD))
        report.strip_picture(lines[0], stack).save(out, quality=86, method=6)
        stack.close()
    chipfile = DATA / "chips" / f"{place.id}.npz"
    if not chipfile.exists():
        stretch = store.load(place.id)
        known = {s.id: s for s in catalog.search(*middle, scenes[0].time[:10], scenes[-1].time[:10], 8.0)}
        by_time = {s.time[:10]: s for s in known.values() if s.tile == scenes[0].tile}
        best = sorted(stretch.vehicles, key=lambda v: -v.score)[:36]
        jobs, keys = [], []
        for v in best:
            scene = by_time.get(v.day)
            if scene:
                line, at = stretch.lines[v.side], int(round(v.km * 1000 / STEP))
                jobs.append((scene, line.x[at], line.y[at]))
                keys.append(f"{v.day}|{v.side}|{v.km:.3f}")
        cut = chips.fetch(jobs)
        pairs = [(k, c) for k, c in zip(keys, cut) if c is not None and c.shape == (chips.SIZE, chips.SIZE, 3)]
        chipfile.parent.mkdir(exist_ok=True)
        np.savez_compressed(chipfile, keys=[k for k, _ in pairs], pictures=np.array([c for _, c in pairs], "uint8"))
        print(place.id, len(pairs), "vehicle photos", flush=True)
    print(place.id, "done", f"{time.time() - begun:.0f} s", flush=True)


if __name__ == "__main__":
    wanted = sys.argv[1:]
    for place in load():
        if (wanted and place.id not in wanted) or not (store.PROFILES / f"{place.id}.npz").exists():
            continue
        if not wanted and (STRIP / f"{place.id}.webp").exists() and (DATA / "chips" / f"{place.id}.npz").exists():
            continue
        try:
            make(place)
        except Exception as error:
            print(place.id, "failed:", type(error).__name__, str(error)[:160], flush=True)
