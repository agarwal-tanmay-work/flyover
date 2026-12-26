"""The night eye: moving vehicles in Sentinel-1 radar images. Experimental, not used for verdicts.

A radar image is built up while the satellite flies past. The radar places everything by its
Doppler shift, so a vehicle that moves towards or away from the satellite is drawn in the wrong
place along the flight track:

    offset = - slant range / satellite speed x speed towards the far side

For a road that runs east to west this is about 20 metres for every km/h. Radar needs no
daylight and sees through cloud. The satellites cross India at about 6 am and 6 pm.
"""

from __future__ import annotations

import math
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass

import numpy as np
import rasterio
from rasterio.windows import Window
from scipy.ndimage import gaussian_filter, map_coordinates, maximum_filter

from .catalog import STAC, _json, token
from .constants import KMH, USER_AGENT

COLLECTION = "sentinel-1-grd"
SATELLITE_SPEED = 7550.0  # m/s, relative to the turning Earth
LIGHT = 299_792_458.0


def _terms(a, b):
    return np.stack([np.ones_like(a), a, b, a * a, a * b, b * b, a**3, a * a * b, a * b * b, b**3], -1)


def passes(lat: float, lon: float, start: str, end: str, orbit: int | None = None) -> list[dict]:
    body = {"collections": [COLLECTION], "intersects": {"type": "Point", "coordinates": [lon, lat]},
            "datetime": f"{start}T00:00:00Z/{end}T00:00:00Z", "limit": 250}
    items = _json(STAC, body)["features"]
    return sorted((i for i in items if orbit in (None, i["properties"]["sat:relative_orbit"])), key=lambda i: i["properties"]["datetime"])


class Geometry:
    """Where a point on the ground is in the image, when it was seen, from how far and how steeply."""

    def __init__(self, item: dict):
        base = item["assets"]["vv"]["href"].split("/measurement/")[0]
        url = f"{base}/annotation/iw-vv.xml?{token(COLLECTION)}"
        with urllib.request.urlopen(urllib.request.Request(url, headers=USER_AGENT), timeout=60) as reply:
            points = list(ET.fromstring(reply.read()).iter("geolocationGridPoint"))

        def column(name):
            return np.array([float(p.find(name).text) for p in points])

        lat, lon = column("latitude"), column("longitude")
        self.lat0, self.lon0 = lat.mean(), lon.mean()
        system = _terms(lat - self.lat0, lon - self.lon0)
        values = {"line": column("line"), "pixel": column("pixel"), "incidence": column("incidenceAngle"), "range": column("slantRangeTime") * LIGHT / 2}
        self.fit = {name: np.linalg.lstsq(system, v, rcond=None)[0] for name, v in values.items()}

    def __call__(self, name: str, lat, lon):
        return _terms(np.asarray(lat, float) - self.lat0, np.asarray(lon, float) - self.lon0) @ self.fit[name]


@dataclass
class Look:
    """How the satellite sees one place: unit vectors on the ground (east, north), and the lever."""

    along: np.ndarray  # flight direction
    away: np.ndarray  # from the satellite to the far side
    lever: float  # metres of offset per m/s towards the far side, on flat ground

    def offset(self, speed_kmh, heading_east, heading_north):
        """Metres along the flight track by which a vehicle is drawn in the wrong place."""
        towards_far = speed_kmh / KMH * (heading_east * self.away[0] + heading_north * self.away[1])
        return -self.lever * towards_far

    def speed(self, offset, heading_east, heading_north):
        """The other way round: from the wrong place back to the speed, km/h."""
        return -offset / (self.lever * (heading_east * self.away[0] + heading_north * self.away[1])) * KMH


def look(geometry: Geometry, lat: float, lon: float) -> Look:
    east, north = 1 / (111_320 * math.cos(math.radians(lat))), 1 / 111_320

    def slope(name):
        return np.array([
            (geometry(name, lat, lon + 50 * east) - geometry(name, lat, lon - 50 * east)) / 100,
            (geometry(name, lat + 50 * north, lon) - geometry(name, lat - 50 * north, lon)) / 100,
        ])

    back = np.linalg.inv(np.array([slope("line"), slope("pixel")]))
    along, away = back[:, 0] / np.hypot(*back[:, 0]), back[:, 1] / np.hypot(*back[:, 1])
    steep = math.sin(math.radians(float(geometry("incidence", lat, lon))))
    return Look(along, away, float(geometry("range", lat, lon)) / SATELLITE_SPEED * steep)


def picture(item: dict, geometry: Geometry, lat: float, lon: float, half: int = 4200, step: int = 10) -> np.ndarray | None:
    """Radar brightness on a square east-north grid around a point."""
    axis = np.arange(-half, half + 1, step)
    e, n = np.meshgrid(axis, axis)
    la, lo = lat + n / 111_320, lon + e / (111_320 * math.cos(math.radians(lat)))
    line, pixel = geometry("line", la, lo), geometry("pixel", la, lo)
    top, bottom, left, right = int(line.min()) - 3, int(line.max()) + 4, int(pixel.min()) - 3, int(pixel.max()) + 4
    with rasterio.open(f"{item['assets']['vv']['href']}?{token(COLLECTION)}") as image:
        if top < 0 or left < 0 or bottom > image.height or right > image.width:
            return None
        raw = image.read(1, window=Window(left, top, right - left, bottom - top)).astype("float32")
    return map_coordinates(raw * raw, [line - top, pixel - left], order=1, mode="nearest")


def moving_dots(pictures: np.ndarray, open_land: np.ndarray, brighter: float = 8.0, flicker: int = 3) -> list[tuple[int, int, int, float]]:
    """Spots brighter than anything that place normally shows, on open land, leaving out places
    that light up again and again by themselves. Returns (photo, row, column, times brighter)."""
    level = pictures / np.median(pictures, axis=(1, 2), keepdims=True)
    usual = gaussian_filter(np.median(level, 0) + 1e-3, 0.7)
    rise = np.stack([gaussian_filter(p, 0.7) / usual for p in level])
    often = sum(maximum_filter(r, 5) >= 4 for r in rise)
    allowed = open_land & (often <= flicker)
    out = []
    for i, r in enumerate(rise):
        rows, columns = np.nonzero((r >= brighter) & (r == maximum_filter(r, 5)) & allowed)
        out += [(i, int(y), int(x), float(r[y, x])) for y, x in zip(rows, columns)]
    return out
