"""Find and open Sentinel-2 photos on Microsoft's Planetary Computer (free, no account)."""

from __future__ import annotations

import json
import time
import urllib.request
from dataclasses import dataclass, field

from .constants import USER_AGENT

STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
TOKEN = "https://planetarycomputer.microsoft.com/api/sas/v1/token/{}"


@dataclass
class Scene:
    """One satellite pass over one 110 km tile."""

    id: str
    time: str  # UTC, ISO
    tile: str
    orbit: int
    cloud: float
    bbox: tuple[float, float, float, float]
    assets: dict = field(repr=False)
    lift: int = 0  # to be added to every pixel, see brightness_lift

    @property
    def day(self) -> str:
        return self.time[:10]

    @property
    def epsg(self) -> int:
        """The map projection of the tile, for example T43QCA is UTM zone 43 north."""
        return (32600 if self.tile[3] >= "N" else 32700) + int(self.tile[1:3])


def _json(url: str, body: dict | None = None, timeout: int = 40, tries: int = 3):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(url, data=data, headers={**USER_AGENT, "Content-Type": "application/json"})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as reply:
                return json.load(reply)
        except Exception:
            if attempt == tries - 1:
                raise
            time.sleep(1.5 * (attempt + 1))


_tokens: dict[str, tuple[float, str]] = {}


def token(collection: str = "sentinel-2-l2a") -> str:
    """A short-lived read key. Anyone gets one; it is reused for half an hour."""
    made, value = _tokens.get(collection, (0.0, ""))
    if time.time() - made > 1800:
        value = _json(TOKEN.format(collection), timeout=20)["token"]
        _tokens[collection] = (time.time(), value)
    return value


def brightness_lift(version: str) -> int:
    """Since January 2022 the space agency adds 1000 to every pixel. Older photos do not have that.

    Without evening this out, photos from before and after that day look different to the finder,
    and it misses most vehicles in whichever kind is rarer.
    """
    try:
        return 0 if float(version) >= 4 else 1000
    except ValueError:
        return 0


def search(lat: float, lon: float, start: str, end: str, max_cloud: float = 8.0) -> list[Scene]:
    """All passes over a point between two dates. If a photo was processed twice, keep the newest."""
    pad = 0.003
    body = {
        "collections": ["sentinel-2-l2a"],
        "bbox": [lon - pad, lat - pad, lon + pad, lat + pad],
        "datetime": f"{start}T00:00:00Z/{end}T23:59:59Z",
        "query": {"eo:cloud_cover": {"lt": max_cloud}},
        "limit": 250,
    }
    found: dict[tuple[str, str], Scene] = {}
    url: str | None = STAC
    while url:
        page = _json(url, body)
        for item in sorted(page["features"], key=lambda f: f["id"]):
            props = item["properties"]
            scene = Scene(
                id=item["id"],
                time=props["datetime"],
                tile=item["id"].split("_")[-2],
                orbit=props["sat:relative_orbit"],
                cloud=props["eo:cloud_cover"],
                bbox=tuple(item["bbox"]),
                assets=item["assets"],
                lift=brightness_lift(props.get("s2:processing_baseline", "04.00")),
            )
            found[(scene.day, scene.tile)] = scene
        following = next((link for link in page.get("links", []) if link["rel"] == "next"), None)
        url, body = (following["href"], following.get("body", body)) if following else (None, body)
    return sorted(found.values(), key=lambda s: s.time)


def best_tile(scenes: list[Scene], box: tuple[float, float, float, float]) -> list[Scene]:
    """Neighbouring tiles overlap. Keep the tile that holds the whole road and has the most photos."""
    tiles: dict[str, list[Scene]] = {}
    for scene in scenes:
        tiles.setdefault(scene.tile, []).append(scene)
    if not tiles:
        return []

    def rank(tile: str):
        west, south, east, north = tiles[tile][0].bbox
        margin = min(box[0] - west, east - box[2], box[1] - south, north - box[3])
        return (margin > 0.002, len(tiles[tile]))

    return tiles[max(tiles, key=rank)]


def spread(scenes: list[Scene], count: int) -> list[Scene]:
    """At most `count` photos, evenly spread over the period."""
    if len(scenes) <= count:
        return scenes
    keep = {round(i * (len(scenes) - 1) / (count - 1)) for i in range(count)}
    return [scenes[i] for i in sorted(keep)]
