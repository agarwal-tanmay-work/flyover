"""Trace a divided highway from OpenStreetMap and turn it into evenly spaced points."""

from __future__ import annotations

import json
import math
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import numpy as np
from rasterio.warp import transform
from scipy.ndimage import uniform_filter1d

from .constants import STEP, USER_AGENT

OSM = "https://api.openstreetmap.org/api/0.6/"
MAIN = ("motorway", "trunk", "primary")

Point = tuple[float, float]  # latitude, longitude


class RoadNotFound(LookupError):
    """No divided highway close to the chosen point."""


@dataclass
class Line:
    """One carriageway in metres, a point every 2.5 m, in the direction of travel."""

    s: np.ndarray  # distance along the road
    x: np.ndarray
    y: np.ndarray
    tx: np.ndarray  # unit vector of the direction of travel
    ty: np.ndarray
    epsg: int

    @property
    def km(self) -> float:
        return float(self.s[-1]) / 1000

    def latlon(self, index) -> tuple[np.ndarray, np.ndarray]:
        lon, lat = transform(f"EPSG:{self.epsg}", "EPSG:4326", self.x[index].tolist(), self.y[index].tolist())
        return np.array(lat), np.array(lon)


def make_line(points: list[Point], epsg: int) -> Line:
    x, y = transform("EPSG:4326", f"EPSG:{epsg}", [p[1] for p in points], [p[0] for p in points])
    x, y = np.array(x), np.array(y)
    along = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
    keep = np.r_[True, np.diff(along) > 0.01]
    s = np.arange(0, along[-1], STEP)
    x, y = np.interp(s, along[keep], x[keep]), np.interp(s, along[keep], y[keep])
    tx, ty = uniform_filter1d(np.gradient(x), 9), uniform_filter1d(np.gradient(y), 9)
    length = np.hypot(tx, ty)
    return Line(s, x, y, tx / length, ty / length, epsg)


def distance(a: Point, b: Point) -> float:
    """Metres between two points, good enough over a few hundred kilometres."""
    return math.hypot((a[0] - b[0]) * 110_600, (a[1] - b[1]) * 111_320 * math.cos(math.radians(a[0])))


def length_km(points: list[Point]) -> float:
    return sum(distance(a, b) for a, b in zip(points, points[1:])) / 1000


def _heading(a: Point, b: Point) -> float:
    return math.atan2(b[0] - a[0], (b[1] - a[1]) * math.cos(math.radians(a[0])))


def _turn(a: float, b: float) -> float:
    return abs(math.remainder(a - b, 2 * math.pi))


def _get(path: str) -> list[dict]:
    for attempt in range(3):
        try:
            request = urllib.request.Request(OSM + path, headers=USER_AGENT)
            with urllib.request.urlopen(request, timeout=20) as reply:
                return json.load(reply)["elements"]
        except Exception:
            if attempt == 2:
                raise
            time.sleep(1 + attempt)
    return []


def _is_main(way: dict) -> bool:
    tags = way.get("tags", {})
    one_way = tags.get("oneway") == "yes" or tags.get("highway") == "motorway"
    return tags.get("highway") in MAIN and one_way and tags.get("junction") != "roundabout"


def _way(way_id: int) -> tuple[dict, list[Point]]:
    elements = _get(f"way/{way_id}/full.json")
    nodes = {e["id"]: (e["lat"], e["lon"]) for e in elements if e["type"] == "node"}
    way = next(e for e in elements if e["type"] == "way")
    return way, [nodes[n] for n in way["nodes"]]


def _follow(way: dict, points: list[Point], km_each_way: float, centre: Point) -> list[Point]:
    """Walk the map piece by piece, always taking the straightest continuation."""
    seen = {way["id"]}
    for forward in (True, False):
        current, begun = way, time.time()
        while distance(points[-1] if forward else points[0], centre) < km_each_way * 1000 and time.time() - begun < 60:
            node = current["nodes"][-1] if forward else current["nodes"][0]
            options = [
                w for w in _get(f"node/{node}/ways.json")
                if w["id"] not in seen and _is_main(w) and (w["nodes"][0] if forward else w["nodes"][-1]) == node
            ]
            best = None
            for option in options:
                candidate, piece = _way(option["id"])
                here = _heading(points[-2], points[-1]) if forward else _heading(points[0], points[1])
                there = _heading(piece[0], piece[1]) if forward else _heading(piece[-2], piece[-1])
                if best is None or _turn(there, here) < best[0]:
                    best = (_turn(there, here), candidate, piece)
            if best is None or best[0] > 1.0:
                break
            current = best[1]
            seen.add(current["id"])
            points = points + best[2][1:] if forward else best[2][:-1] + points
    return points


def _trim(points: list[Point], centre: Point, km_each_way: float) -> list[Point]:
    nearest = min(range(len(points)), key=lambda i: distance(points[i], centre))
    first = last = nearest
    run = 0.0
    while first > 0 and run < km_each_way * 1000:
        run += distance(points[first], points[first - 1])
        first -= 1
    run = 0.0
    while last < len(points) - 1 and run < km_each_way * 1000:
        run += distance(points[last], points[last + 1])
        last += 1
    return points[first:last + 1]


def trace(lat: float, lon: float, km_each_way: float = 5.0) -> dict:
    """Both carriageways of the divided highway nearest to a point.

    Returns {"ref", "name", "sides": [points, points]}. Raises RoadNotFound when there is none.
    """
    centre = (lat, lon)
    pad = 0.006
    elements = _get(f"map.json?bbox={lon - pad:.5f},{lat - pad:.5f},{lon + pad:.5f},{lat + pad:.5f}")
    nodes = {e["id"]: (e["lat"], e["lon"]) for e in elements if e["type"] == "node"}
    ways = [e for e in elements if e["type"] == "way" and _is_main(e) and all(n in nodes for n in e["nodes"])]
    if not ways:
        raise RoadNotFound("No divided highway within about 600 m of this point.")
    ranked = sorted(ways, key=lambda w: min(distance(nodes[n], centre) for n in w["nodes"]))
    first = ranked[0]
    ref = first["tags"].get("ref", "")
    points = [nodes[n] for n in first["nodes"]]
    middle = min(range(len(points)), key=lambda i: distance(points[i], centre))
    heading = _heading(points[max(0, middle - 1)], points[min(len(points) - 1, middle + 1)])
    second = None
    for way in ranked[1:]:
        p = [nodes[n] for n in way["nodes"]]
        i = min(range(len(p)), key=lambda k: distance(p[k], centre))
        other = _heading(p[max(0, i - 1)], p[min(len(p) - 1, i + 1)])
        if abs(_turn(other, heading) - math.pi) < 0.6 and way["tags"].get("ref", "") == ref:
            second = (way, p)
            break
    starts = [(first, points)] + ([second] if second else [])
    with ThreadPoolExecutor(2) as pool:
        sides = list(pool.map(lambda w: _trim(_follow(w[0], w[1], km_each_way, centre), centre, km_each_way), starts))
    sides = [s for s in sides if length_km(s) > 1.5]
    if not sides:
        raise RoadNotFound("The divided highway here is too short to measure.")
    return {"ref": ref, "name": first["tags"].get("name", ""), "sides": sides}
