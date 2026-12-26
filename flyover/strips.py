"""Which way did it move? The answer depends on the sensor strip.

Sentinel-2's camera is made of twelve strips. In odd strips red is photographed after blue, in
even strips before it. So the same truck looks as if it drives backwards in every second strip.
India drives on the left and each carriageway has one direction, which gives a free check: with
the right sign, nearly every vehicle drives the right way.
"""

from __future__ import annotations

import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass

import numpy as np

from .catalog import Scene, token
from .constants import MIN_SPEED, USER_AGENT


@dataclass
class Strip:
    """`sign` east of `change_x`, minus `sign` west of it. No change on this road: change_x is None."""

    sign: int
    change_x: float | None

    def at(self, x: np.ndarray, margin: float = 800.0) -> np.ndarray:
        """+1 or -1 for every map position, 0 close to the change where the two strips overlap."""
        x = np.asarray(x, float)
        if self.change_x is None:
            return np.full(x.shape, self.sign, float)
        side = np.where(x > self.change_x, self.sign, -self.sign).astype(float)
        return np.where(np.abs(x - self.change_x) > margin, side, 0.0)


def from_traffic(x: np.ndarray, speed: np.ndarray) -> Strip:
    """Learn the strip from the traffic itself. `speed` is signed along each side's direction of travel."""
    moving = np.abs(speed) > MIN_SPEED
    x, way = np.asarray(x)[moving], np.sign(speed[moving])
    if len(x) == 0:
        return Strip(1, None)
    whole = int(way.sum())
    single = Strip(1 if whole >= 0 else -1, None)
    if len(x) < 30:
        return single
    cuts = np.arange(x.min(), x.max(), 100.0)
    score = np.array([way[x > cut].sum() - way[x <= cut].sum() for cut in cuts])
    best = int(np.abs(score).argmax())
    # A change must explain clearly more vehicles than no change does.
    if abs(score[best]) <= abs(whole) + max(14, 0.1 * len(x)):
        return single
    return Strip(int(np.sign(score[best])), float(cuts[best]))


def detector_numbers(scene: Scene, x: float, y: float) -> list[int]:
    """The sensor strips that saw a map position, from the photo's own metadata."""
    url = f"{scene.assets['granule-metadata']['href']}?{token()}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=USER_AGENT), timeout=40) as reply:
        root = ET.fromstring(reply.read())

    def tag(element):
        return element.tag.split("}")[-1]

    corner = next(e for e in root.iter() if tag(e) == "Geoposition" and e.get("resolution") == "10")
    left = float(next(c.text for c in corner if tag(c) == "ULX"))
    top = float(next(c.text for c in corner if tag(c) == "ULY"))
    column, row = min(22, round((x - left) / 5000)), min(22, round((top - y) / 5000))
    strips = set()
    for grid in root.iter():
        if tag(grid) != "Viewing_Incidence_Angles_Grids" or grid.get("bandId") != "1":
            continue
        azimuth = next(a for a in grid if tag(a) == "Azimuth")
        values = [v.text.split() for v in azimuth.iter() if tag(v) == "VALUES"]
        if values[row][column] != "NaN":
            strips.add(int(grid.get("detectorId")))
    return sorted(strips)


def predicted_sign(strip_number: int) -> int:
    """What the satellite's design says, before looking at any traffic."""
    return 1 if strip_number % 2 else -1
