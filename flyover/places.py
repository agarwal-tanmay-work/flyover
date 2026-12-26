"""The highway stretches that come with FLYOVER, all over India."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"


@dataclass
class Place:
    id: str
    name: str  # what people call it
    ref: str  # NH-44
    state: str
    lat: float
    lon: float
    km_each_way: float = 4.4
    periods: list[tuple[str, str, str]] = field(default_factory=list)  # label, first day, last day
    months: list[int] | None = None  # only these months, so that seasons match
    change: dict | None = None  # {"date": ..., "what": ..., "source": ...}
    note: str = ""
    expressway: bool = False  # fenced off, so houses beside it do not matter
    part_of: str = ""  # another stretch of the same road with the same fix: their verdict is given together


def load() -> list[Place]:
    raw = json.loads((DATA / "places.json").read_text(encoding="utf-8"))
    return [Place(**{**p, "periods": [tuple(x) for x in p.get("periods", [])]}) for p in raw]


def get(place_id: str) -> Place:
    for place in load():
        if place.id == place_id:
            return place
    raise KeyError(place_id)
