"""Look up what stands beside the roads: a village, with its name, or only a big junction.

Uses OpenStreetMap, one question per second. The answers are stored in data/village_names.json.
"""

from __future__ import annotations

import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flyover import store  # noqa: E402
from flyover.constants import USER_AGENT  # noqa: E402
from flyover.places import DATA, load  # noqa: E402
from flyover.settlement import parts, what_is_here  # noqa: E402

OUT = DATA / "village_names.json"


def name(lat: float, lon: float) -> str:
    query = urllib.parse.urlencode({"lat": lat, "lon": lon, "zoom": 14, "format": "jsonv2", "accept-language": "en"})
    request = urllib.request.Request(f"https://nominatim.openstreetmap.org/reverse?{query}", headers=USER_AGENT)
    with urllib.request.urlopen(request, timeout=20) as reply:
        address = json.load(reply).get("address", {})
    return next((address[k] for k in ("village", "hamlet", "suburb", "town", "neighbourhood", "city_district", "city") if k in address), "")


def main() -> None:
    known = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    for place in load():
        path = DATA / "houses" / f"{place.id}.npz"
        if place.expressway or not path.exists() or not (store.PROFILES / f"{place.id}.npz").exists():
            continue
        stretch = store.load(place.id)
        with np.load(path) as raw:
            built = [raw[f"side{i}"] for i in range(len(stretch.lines))]
        for s in parts(stretch, built):
            lat, lon = (float(q[0]) for q in stretch.lines[s.side].latlon(np.array([(s.a + s.b) // 2])))
            key = f"{lat:.3f},{lon:.3f}"
            entry = known.get(key)
            if isinstance(entry, dict):
                continue
            try:
                known[key] = {"name": entry if entry is not None else name(lat, lon), "kind": what_is_here(lat, lon)}
            except Exception as error:
                print(key, type(error).__name__, flush=True)
            time.sleep(1.1)
        OUT.write_text(json.dumps(known, ensure_ascii=False, indent=0), encoding="utf-8")
        print(place.id, len(known), flush=True)


if __name__ == "__main__":
    main()
