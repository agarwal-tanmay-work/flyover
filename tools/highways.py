"""List the named toll plazas on divided highways, so people can find a road by typing its name.

Input: two OpenStreetMap extracts (toll booths; roads around them). Output: data/highways.json
"""

from __future__ import annotations

import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main(folder: str) -> None:
    source = Path(folder)
    booths = [e for e in json.loads((source / "toll.json").read_text(encoding="utf-8"))["elements"] if "lat" in e]
    ways = [w for w in json.loads((source / "tways.json").read_text(encoding="utf-8"))["elements"]
            if w["tags"].get("highway") in ("trunk", "motorway", "primary") and w["tags"].get("oneway") == "yes"]
    grid = defaultdict(list)
    for way in ways:
        for p in way["geometry"]:
            grid[(round(p["lat"], 2), round(p["lon"], 2))].append((p["lat"], p["lon"], way["tags"].get("ref", "")))
    out = []
    for booth in booths:
        name = re.sub(r"\s+", " ", booth["tags"].get("name", "")).strip()
        if len(name) < 4 or "started" in name.lower() or not re.search(r"[A-Za-z]{3}", name):
            continue
        lat, lon = booth["lat"], booth["lon"]
        near = [p for a in (-0.01, 0, 0.01) for b in (-0.01, 0, 0.01) for p in grid[(round(lat + a, 2), round(lon + b, 2))]]
        if not near:
            continue
        metres = lambda p: math.hypot((p[0] - lat) * 110_600, (p[1] - lon) * 111_320 * math.cos(math.radians(lat)))  # noqa: E731
        best = min(near, key=metres)
        if metres(best) > 250:
            continue
        ref = re.sub(r"^NH\s*(\d+)", r"NH-\1", best[2].split(";")[0])
        name = re.sub(r"(?i)\b(toll|fee)\s*(plaza|gate|booth|tax|naka)?\b", "", name)
        name = re.sub(r"\s*[-–(,]*\s*$", "", name).strip(" -,") or "Toll plaza"
        if any(abs(o["lat"] - lat) < 0.03 and abs(o["lon"] - lon) < 0.03 for o in out):
            continue
        out.append({"name": f"{name} toll plaza", "ref": ref, "lat": round(lat, 5), "lon": round(lon, 5)})
    places = json.loads((ROOT / "data" / "places.json").read_text(encoding="utf-8"))
    out = [{"name": p["name"], "ref": p["ref"], "lat": p["lat"], "lon": p["lon"], "state": p["state"], "id": p["id"]} for p in places] + sorted(out, key=lambda o: o["name"])
    (ROOT / "data" / "highways.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    print(len(out), "places;", out[25:31])


if __name__ == "__main__":
    main(sys.argv[1])
