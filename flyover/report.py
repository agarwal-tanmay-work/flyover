"""Turn a measured stretch into the plain data that the website and the API show."""

from __future__ import annotations

import datetime as dt
import math

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates

from . import verdict
from .chips import SIZE
from .constants import STEP
from .measure import Stretch
from .places import Place
from .settlement import SHARE

COMPASS = ("North", "East", "South", "West")
HALF = 320  # metres shown on each side of the unrolled road
GRID = 8  # metres per picture pixel
PER_ROW = 20  # vehicle photos per row of the sheet


def clean(value):
    """JSON has no NaN, and three decimals are plenty."""
    if isinstance(value, (np.floating, np.integer)):
        value = value.item()
    if isinstance(value, float):
        return None if math.isnan(value) or math.isinf(value) else round(value, 5)
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    return value


def direction(line) -> str:
    """The way this carriageway leads, for example Northbound."""
    angle = math.degrees(math.atan2(line.x[-1] - line.x[0], line.y[-1] - line.y[0])) % 360
    return COMPASS[round(angle / 90) % 4] + "bound"


def next_passes(scenes) -> list[dict]:
    """The last time each satellite was here. It returns after exactly ten days."""
    last: dict[str, str] = {}
    for scene in scenes:
        last[scene.id[:3]] = max(last.get(scene.id[:3], ""), scene.time)
    last.pop("", None)
    newest = max(last.values(), default="")
    recent = {
        name: time for name, time in last.items()
        if (dt.date.fromisoformat(newest[:10]) - dt.date.fromisoformat(time[:10])).days < 90
    }
    return [{"satellite": name, "seen": time[:19] + "Z"} for name, time in sorted(recent.items())]


def average_range(period: verdict.Period, draws: int = 2000) -> tuple[float, float]:
    if not period.enough or len(np.unique(period.days)) < 4:
        return float("nan"), float("nan")
    values = verdict._draws(period, draws, np.random.default_rng(5))
    low, high = np.nanpercentile(values, [2.5, 97.5])
    return float(low), float(high)


def kilometres(stretch: Stretch, built=None) -> list[dict]:
    """The average speed of every single kilometre, both directions together."""
    first = stretch.lines[0]
    length = [line.km for line in stretch.lines]

    def place(v) -> float:
        return v.km if v.side == 0 else length[0] * (1 - v.km / length[1])

    whole = verdict.period_of(stretch)
    rows = [(place(v), v.speed, v.day, c, w) for v, c, w in zip(stretch.vehicles + stretch.mistakes, whole.count, whole.stands)]
    out = []
    for km in range(int(length[0] + 0.3)):
        here = [r for r in rows if km <= r[0] < km + 1]
        period = verdict.Period([r[1] for r in here], [r[2] for r in here], 0, [r[3] for r in here], stands=np.array([r[4] for r in here]))
        low, high = average_range(period, 800)
        a, b = int(km * 1000 / STEP), int((km + 1) * 1000 / STEP)
        lat, lon = first.latlon(np.array([min((a + b) // 2, len(first.x) - 1)]))
        out.append({"km": km, "vehicles": period.vehicles, "average": period.average(), "low": low, "high": high, "lat": round(float(lat[0]), 5),
                    "lon": round(float(lon[0]), 5), "houses": round(float((built[0][a:b] > SHARE).mean()), 2) if built is not None else None})
    return out


def fastest_by_houses(rows: list[dict]) -> dict | None:
    """The kilometre to look at first: houses beside at least 30% of it, and the highest speed.

    "Highest" means the lower end of the likely range, so a kilometre with few vehicles and a lucky
    average does not win.
    """
    lived_in = [r for r in rows if r["average"] and not math.isnan(r["low"]) and (r["houses"] or 0) >= 0.3]
    return max(lived_in, key=lambda r: r["low"], default=None)


def columns(group, where: dict[str, int], photo_of) -> dict:
    return {
        "day": [where[v.day] for v in group], "side": [v.side for v in group], "km": [v.km for v in group],
        "lat": [v.lat for v in group], "lon": [v.lon for v in group], "speed": [v.speed for v in group],
        "score": [v.score for v in group], "chip": [photo_of(v) for v in group],
    }


def detail(place: Place, stretch: Stretch, photo_of=lambda v: -1, built=None, strip: bool = False) -> dict:
    whole = verdict.period_of(stretch)
    low, high = average_range(whole)
    everyone = stretch.average()
    where = {s.day: i for i, s in enumerate(stretch.scenes)}
    out = {
        "id": place.id, "name": place.name, "ref": place.ref, "state": place.state, "lat": place.lat, "lon": place.lon,
        "km": [round(line.km, 2) for line in stretch.lines], "sides": [direction(line) for line in stretch.lines],
        "scenes": [{"id": s.id, "time": s.time[:19] + "Z"} for s in stretch.scenes],
        "vehicles": columns(stretch.vehicles, where, photo_of), "mistakes": columns(stretch.mistakes, where, lambda v: -1),
        "looked": round(stretch.looked_km), "too_fast": len(stretch.faster), "average": whole.average(), "low": low, "high": high, "count": whole.vehicles,
        "everyone": everyone.speed if everyone.reliable else None, "next": next_passes(stretch.scenes), "strip": strip, "fenced": place.expressway,
    }
    out["vehicles"]["stands"] = whole.stands[:len(stretch.vehicles)].round(1).tolist()  # for how many vehicles each one stands
    out["kilometres"] = kilometres(stretch, built)
    if built is not None:
        step = int(100 / STEP)
        out["houses"] = [[round(float(b[i:i + step].mean()), 2) for i in range(0, len(b), step)] for b in built]
    if len(place.periods) > 1:
        out["periods"] = []
        for label, start, end in place.periods:
            p = verdict.period_of(stretch, start, end)
            a, b = average_range(p)
            out["periods"].append({"label": label, "start": start, "end": end, "average": p.average(), "low": a, "high": b,
                                   "vehicles": p.vehicles, "days": p.looked})
    if place.change:
        date = place.change["date"]
        result = verdict.compare(verdict.period_of(stretch, "", date), verdict.period_of(stretch, date, "9999"))
        out["change"], out["verdict"] = place.change, result.as_dict()
    return out


def sheet(pictures: list[np.ndarray]) -> Image.Image:
    """All vehicle photos in one picture, 20 per row."""
    size = pictures[0].shape[0]
    out = np.zeros((math.ceil(len(pictures) / PER_ROW) * size, PER_ROW * size, 3), "uint8")
    for i, picture in enumerate(pictures):
        r, c = divmod(i, PER_ROW)
        out[r * size:(r + 1) * size, c * size:(c + 1) * size] = picture
    return Image.fromarray(out)


def highlight(chip: np.ndarray, tx: float, ty: float, crop: int = 19) -> np.ndarray:
    """Dim the ground and let the moving vehicle keep its colours.

    The road looks alike along its own direction, so the road 40 to 80 m ahead and behind tells
    what the middle would look like without the vehicle. What remains is the vehicle.
    """
    size = chip.shape[0]
    middle = size // 2
    row, column = np.mgrid[0:size, 0:size].astype(float)
    across = (column - middle) * ty + (row - middle) * tx  # pixels from the road's axis; rows grow southwards
    picture = chip.astype("float32")
    samples = []
    for step in (4, 5, 6, 7, 8):
        for way in (1, -1):
            at = [np.clip(row - way * step * ty, 0, size - 1), np.clip(column + way * step * tx, 0, size - 1)]
            samples.append(np.stack([map_coordinates(picture[..., c], at, order=1) for c in range(3)], -1))
    usual = np.median(samples, 0)
    extra = np.clip(picture - usual - 9, 0, None) * (np.abs(across) < 2.6)[..., None]
    extra = np.clip(extra * 255 / max(np.percentile(extra.max(-1), 99.4), 34), 0, 255)
    grey = picture.mean(-1, keepdims=True)
    out = np.clip(grey * 0.42 + 14 + extra, 0, 255)
    cut = (size - crop) // 2
    return out[cut:size - cut, cut:size - cut].astype("uint8")


def clarity(picture: np.ndarray) -> float:
    """How well a vehicle stands out in its photo: colour in the middle against light everywhere else."""
    p = picture.astype("float32")
    colour = p.max(-1) - p.min(-1)
    middle = p.shape[0] // 2
    row, column = np.mgrid[0:p.shape[0], 0:p.shape[1]]
    near = np.maximum(abs(row - middle), abs(column - middle)) <= 3
    inside = np.sort(colour[near])[-4:].mean()
    return float(inside / (40 + np.sort(p.max(-1)[~near])[-12:].mean()))


def clearest(shown: dict[int, float], count: int = 24) -> list[int]:
    """The vehicles whose photos show the three dots best, as examples to look at."""
    return sorted(shown, key=lambda i: -shown[i])[:count]


def strip_picture(line, stack) -> Image.Image:
    """Unroll the road: left to right is the direction of travel, up is its left side."""
    s = np.arange(0, line.s[-1], GRID)
    at = np.clip((s / STEP).astype(int), 0, len(line.x) - 1)
    offset = np.arange(-HALF, HALF + 1, GRID)
    x = line.x[at][None] + offset[:, None] * line.ty[at][None]
    y = line.y[at][None] - offset[:, None] * line.tx[at][None]
    column = (x - stack.transform.c) / stack.transform.a - 0.5
    row = (y - stack.transform.f) / stack.transform.e - 0.5
    days = [
        np.stack([map_coordinates(stack.day(d)[c].astype("float32"), [row, column], order=1, mode="nearest") for c in range(3)])
        for d in range(max(0, len(stack.scenes) - 9), len(stack.scenes))
    ]
    calm = np.median(days, axis=0)[::-1]  # red, green, blue without any traffic
    low = np.percentile(calm, 0.5, axis=(1, 2), keepdims=True)
    high = np.percentile(calm, 99.3, axis=(1, 2), keepdims=True)
    return Image.fromarray((255 * np.clip((calm - low) / (high - low), 0, 1) ** 0.8).astype("uint8").transpose(1, 2, 0))


__all__ = ["SIZE", "average_range", "clarity", "clean", "clearest", "detail", "fastest_by_houses", "highlight", "kilometres", "next_passes", "sheet", "strip_picture"]
