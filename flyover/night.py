"""Evidence for the night eye, recomputed from the stored radar finds. Works offline."""

from __future__ import annotations

import numpy as np
from scipy.ndimage import gaussian_filter

from .places import DATA

FOLDER = DATA / "validation" / "radar"
EDGES = np.arange(10, 131, 5)
EMPTY = slice(13, None)  # 75 km/h and faster: no loaded truck drives there, so this is background


def _roads() -> list[dict]:
    out = []
    for path in sorted(FOLDER.glob("india_*.npz")):
        with np.load(path) as raw:
            out.append({k: raw[k] for k in raw.files})
    return out


def _density(roads: list[dict], brighter: float) -> np.ndarray:
    """Dots per open land looked at, for each speed, relative to the background."""
    dots, land = np.zeros(len(EDGES) - 1), np.zeros(len(EDGES) - 1)
    for road in roads:
        for side in (0, 1):
            mine = road["dots"][(road["dots"][:, 1] == side) & (road["dots"][:, 3] >= brighter)]
            dots += np.histogram(mine[:, 2], EDGES)[0]
            share = road["land"][side] * int(road["photos"])
            land += np.array([share[a:b].sum() for a, b in zip(EDGES, EDGES[1:])])
    return dots / land / (dots[EMPTY].sum() / land[EMPTY].sum())


def india(brighter: float = 8.0, draws: int = 300) -> dict:
    """How crowded each speed is over many highways, with a range from redrawing the roads."""
    roads, rng = _roads(), np.random.default_rng(0)
    out = {"roads": len({(float(r["lat"]), float(r["lon"])) for r in roads})}
    for name, state in (("all", None), ("morning", "descending"), ("evening", "ascending")):
        some = [r for r in roads if state in (None, str(r["orbit_state"]))]
        redrawn = np.array([_density([some[i] for i in rng.integers(0, len(some), len(some))], brighter) for _ in range(draws)])
        low, high = np.nanpercentile(redrawn, [2.5, 97.5], axis=0)
        out[name] = {"speed": ((EDGES[:-1] + EDGES[1:]) / 2).tolist(), "times": _density(some, brighter).round(2).tolist(),
                     "low": low.round(2).tolist(), "high": high.round(2).tolist(),
                     "dots": int(sum((r["dots"][:, 3] >= brighter).sum() for r in some)), "photos": int(sum(int(r["photos"]) for r in some))}
    return out


def finland() -> dict:
    """Radar brightness around the places where real, sensor-counted trucks should be drawn."""
    with np.load(FOLDER / "finland_box.npz") as raw:
        chips, meta = raw["chips"].astype("float32"), raw["meta"]
    trucks = chips[meta[:, 2] == 1]
    mean = gaussian_filter(trucks.mean(0), 1.2)
    noise = mean[:25].std()
    centre = mean[30:51, 30:51]
    row, column = np.unravel_index(centre.argmax(), centre.shape)
    return {"trucks": len(trucks), "strength": float(centre.max() / noise), "offset_m": float(10 * np.hypot(row - 10, column - 10)),
            "cars": int(-meta[meta[:, 2] < 0, 2].sum())}
