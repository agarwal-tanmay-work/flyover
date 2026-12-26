"""A natural experiment: every truck must slow down at a toll gate. Do they, in our numbers? Offline.

Nobody told the finder where the gates are.
"""

from __future__ import annotations

import numpy as np

from . import store
from .constants import STEP
from .places import DATA, get
from .roads import make_line

FOLDER = DATA / "validation" / "gates"
# The gate stands at the middle point of each of these stretches.
STORED = ("nh19-etawah", "nh19-kaushambi", "nh19-mohania", "nh52-tonk", "nh52-shajapur", "nh52-khalghat", "nh52-shirpur", "nh52-solapur")
EXTRA = {"gate-mundiyar": (25.209, 77.136), "gate-jhansi": (25.637, 78.875), "gate-lakhnadon": (23.217, 79.043), "gate-dewas": (22.975, 76.218)}
EDGES = np.arange(-1700, 1701, 200)


def around_gates() -> dict:
    """Fast vehicles per 100 km of road looked at, by distance from the gate."""
    counts, looked = np.zeros(len(EDGES) - 1), np.zeros(len(EDGES) - 1)
    open_count = open_km = 0.0
    names = [(n, None, (get(n).lat, get(n).lon)) for n in STORED] + [(n, FOLDER, at) for n, at in EXTRA.items()]
    for name, folder, (lat, lon) in names:
        stretch = store.load(name, folder) if folder else store.load(name)
        for side, line in enumerate(stretch.lines):
            point = make_line([(lat, lon), (lat + 0.001, lon)], line.epsg)
            gate = float(line.s[np.hypot(line.x - point.x[0], line.y - point.y[0]).argmin()])
            for group, sign in ((stretch.vehicles, 1), (stretch.mistakes, -1)):
                away = np.array([v.km * 1000 - gate for v in group if v.side == side])
                counts += sign * np.histogram(away, EDGES)[0]
                open_count += sign * float((np.abs(away) > 700).sum())
            km = stretch.usable[side].sum(0) * STEP / 1000
            place = line.s - gate
            looked += np.array([km[(place >= a) & (place < b)].sum() for a, b in zip(EDGES, EDGES[1:])])
            open_km += float(km[np.abs(place) > 700].sum())
    return {"edges": EDGES.tolist(), "rate": (counts / looked * 100).round(2).tolist(), "open": round(open_count / open_km * 100, 1), "gates": len(names)}
