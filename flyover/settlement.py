"""Where do houses stand beside the road?

The European Space Agency's land map marks built-up land every 10 m. A stretch with built-up land
on a quarter of the ground beside it, for at least 250 m, is a candidate. OpenStreetMap then tells
villages from big junctions, which the land map also calls built-up.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import rasterio
from rasterio.warp import transform
from rasterio.windows import from_bounds
from scipy.ndimage import uniform_filter1d

from .catalog import STAC, _json, token
from .constants import STEP
from .measure import Stretch
from .roads import Line

BUILT = 50  # class number of built-up land
SHARE = 0.25  # of the land beside the road is built-up: houses stand here
SHORTEST = 250.0  # metres


def what_is_here(lat: float, lon: float) -> str:
    """The land map also calls wide concrete "built-up", for example a cloverleaf junction. Ask the
    street map what it really is: "village", "junction" or "unclear"."""
    from .roads import _get

    pad = 0.0032
    elements = _get(f"map.json?bbox={lon - pad:.5f},{lat - pad:.5f},{lon + pad:.5f},{lat + pad:.5f}")
    tags = [e.get("tags", {}) for e in elements if e["type"] != "relation"]
    ramps = sum(t.get("highway", "").endswith("_link") for t in tags)
    homes = sum("building" in t for t in tags)
    lanes = sum(t.get("highway") in ("residential", "living_street") for t in tags)
    named = sum(t.get("place") in ("village", "hamlet", "town", "suburb", "neighbourhood") or t.get("landuse") == "residential" for t in tags)
    if ramps >= 4 and homes < 25:
        return "junction"
    if homes >= 8 or lanes >= 3 or named:
        return "village"
    return "unclear"


def houses_beside(line: Line) -> np.ndarray:
    """Share of land with buildings, 25 to 120 m from the road on both sides, smoothed over 300 m."""
    lat, lon = line.latlon(np.arange(0, len(line.x), 40))
    body = {"collections": ["esa-worldcover"], "bbox": [lon.min(), lat.min(), lon.max(), lat.max()], "limit": 10}
    items = _json(STAC, body)["features"]
    items = [i for i in items if "2021" in i["id"]] or items
    total = np.zeros(len(line.x))
    offsets = [side * d for side in (1, -1) for d in range(25, 121, 15)]
    points = []
    for offset in offsets:
        x, y = line.x + offset * line.ty, line.y - offset * line.tx
        lo, la = transform(f"EPSG:{line.epsg}", "EPSG:4326", x.tolist(), y.tolist())
        points.append((np.array(la), np.array(lo)))
    for item in items:
        with rasterio.open(f"{item['assets']['map']['href']}?{token('esa-worldcover')}") as land:
            pad = 0.003
            window = from_bounds(lon.min() - pad, lat.min() - pad, lon.max() + pad, lat.max() + pad, transform=land.transform)
            window = window.round_offsets().round_lengths()
            grid = land.read(1, window=window, boundless=True)
            where = land.window_transform(window)
        for la, lo in points:
            column = np.clip(((lo - where.c) / where.a).astype(int), 0, grid.shape[1] - 1)
            row = np.clip(((la - where.f) / where.e).astype(int), 0, grid.shape[0] - 1)
            total += grid[row, column] == BUILT
    return uniform_filter1d(total / len(offsets), int(300 / STEP))


@dataclass
class Part:
    """One stretch between houses, on one carriageway."""

    side: int
    a: int
    b: int
    x: float
    y: float
    seen: float  # vehicles found here, mistakes taken out
    expected: float  # vehicles there would be at the open-road rate, on the same days


def parts(stretch: Stretch, built: list[np.ndarray]) -> list[Part]:
    """All stretches between houses, with what was found there and what open road would give."""
    out = []
    for side, (line, houses) in enumerate(zip(stretch.lines, built)):
        inside = houses > SHARE
        looked = stretch.usable[side].sum(0) * STEP / 1000
        net = np.zeros(len(line.x))
        for group, count in ((stretch.vehicles, 1), (stretch.mistakes, -1)):
            for v in group:
                if v.side == side:
                    net[int(round(v.km * 1000 / STEP))] += count
        open_km = looked[~inside].sum()
        rate = max(net[~inside].sum(), 0) / open_km if open_km > 50 else 0.0
        edges = np.flatnonzero(np.diff(np.r_[0, inside.astype(int), 0]))
        for a, b in zip(edges[::2], edges[1::2]):
            if (b - a) * STEP >= SHORTEST:
                middle = (a + b) // 2
                out.append(Part(side, int(a), int(b), float(line.x[middle]), float(line.y[middle]), max(float(net[a:b].sum()), 0.0), float(rate * looked[a:b].sum())))
    return out


def middle_of(stretch: Stretch, part: Part) -> tuple[float, float]:
    lat, lon = stretch.lines[part.side].latlon(np.array([(part.a + part.b) // 2]))
    return float(lat[0]), float(lon[0])


def without_junctions(stretch: Stretch, built: list[np.ndarray], what=None) -> list[np.ndarray]:
    """The same map without the concrete of big junctions. `what` tells what stands at a point."""
    ask = what or what_is_here
    built = [b.copy() for b in built]
    for part in parts(stretch, built):
        if ask(*middle_of(stretch, part)) == "junction":
            built[part.side][part.a:part.b] = 0
    return built
