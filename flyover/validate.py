"""Check the satellite against Finnish road sensors that log every vehicle. Works offline.

data/validation/finland/<sensor>.npz holds, for each photo of a motorway near one sensor: the
brightness along both carriageways, and every vehicle the sensor counted in the 15 minutes before
and after (time, length, direction, class, speed). Source: Fintraffic / digitraffic.fi, CC BY 4.0.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.ndimage import gaussian_filter1d

from . import average
from .constants import KMH, MAX_SPEED, MIN_SPEED, STEP
from .finder import clean, find
from .missed import weights
from .places import DATA
from .store import light_of

FOLDER = DATA / "validation" / "finland"
TRUCK = 9.0  # metres; longer than this counts as a truck or bus
MOTORWAYS = ("levanto", "janakkala", "kruusila", "riihimaki", "jarvenpaa", "box", "lakiamaki")
NEAR = 1700.0  # metres from the sensor; further away a vehicle may have changed its speed


@dataclass
class Station:
    name: str
    light: list[np.ndarray]  # per carriageway: colour x photo x distance
    sensor_at: np.ndarray  # per carriageway: where the sensor stands, metres along the line
    code: np.ndarray  # per carriageway: the sensor's number for this direction
    orbit: np.ndarray  # per photo
    seconds: np.ndarray  # per photo: local time of day
    passed: list[np.ndarray]  # per photo: rows of time, length, direction, class, speed


def load(name: str) -> Station:
    with np.load(FOLDER / f"{name}.npz") as raw:
        edges = raw["passed_edges"]
        rows = raw["passed"]
        light = [light_of(raw, int(key[4:])) for key in sorted(raw.files) if key.startswith("bend")]
        return Station(name, light, raw["sensor_at"], raw["code"],
                       raw["orbit"], raw["seconds"], [rows[a:b] for a, b in zip(edges, edges[1:])])


def clock_shift(station: Station) -> np.ndarray:
    """The sensor clock and the photo time differ by a few seconds. Find that shift from the trucks.

    One shift for all photos of an orbit, fine-tuned by at most 2.5 seconds per photo.
    """
    shifts = np.arange(-9, 9.1, 0.25)
    sharp, usable = zip(*(clean(light) for light in station.light))
    green = [gaussian_filter1d(s[1], 2.6, axis=1) for s in sharp]
    length = green[0].shape[1]
    score = np.zeros((len(station.seconds), len(shifts)))
    trucks = np.zeros(len(station.seconds), int)
    for photo, now in enumerate(station.seconds):
        for side in range(len(station.light)):
            rows = station.passed[photo]
            rows = rows[(rows[:, 2] == station.code[side]) & (rows[:, 1] > TRUCK) & (np.abs(rows[:, 0] - now) < 110)]
            for time, _, _, _, speed in rows:
                at = np.round((station.sensor_at[side] + speed / KMH * (now + shifts - time)) / STEP).astype(int)
                inside = (at >= 20) & (at < length - 20)
                at = np.clip(at, 0, length - 1)
                light = np.where(inside & usable[side][photo, at], np.clip(np.abs(green[side][photo, at]), 0, 6), np.nan)
                if np.isfinite(light).any():
                    score[photo] += np.where(np.isfinite(light), light - np.nanmean(light), 0)
                    trucks[photo] += 1
    out = np.zeros(len(station.seconds))
    for orbit in np.unique(station.orbit):
        these = np.nonzero(station.orbit == orbit)[0]
        common = shifts[gaussian_filter1d(score[these].sum(0), 1.5).argmax()]
        close = np.abs(shifts - common) <= 2.5
        for photo in these:
            own = gaussian_filter1d(score[photo], 1.5)
            out[photo] = shifts[close][own[close].argmax()] if trucks[photo] >= 3 else common
    return out


def match(station: Station, found, shift: np.ndarray, late: float = 0.0) -> dict:
    """Pair what the satellite found with the trucks that must have been there."""
    pairs, trucks, seen = [], 0, 0
    for photo, now in enumerate(station.seconds + shift + late):
        for side in range(len(station.light)):
            rows = station.passed[photo]
            rows = rows[rows[:, 2] == station.code[side]]
            place = station.sensor_at[side] + rows[:, 4] / KMH * (now - rows[:, 0])
            length = station.light[side].shape[2] * STEP
            inside = (np.abs(place - station.sensor_at[side]) < NEAR) & (place > 120) & (place < length - 120)
            rows, place = rows[inside], place[inside]
            if len(rows):
                clear = found[side].usable[photo, np.clip((place / STEP).astype(int), 0, found[side].usable.shape[1] - 1)]
                rows, place = rows[clear], place[clear]
            if not len(rows):
                continue
            big = rows[:, 1] > TRUCK
            trucks += int(big.sum())
            f = found[side]
            mine = np.nonzero((f.day == photo) & (np.abs(f.at * STEP - station.sensor_at[side]) < NEAR))[0]
            seen += len(mine)
            taken = np.zeros(len(rows), bool)
            for i in sorted(mine, key=lambda i: -f.score[i]):
                metres = f.at[i] * STEP
                far = np.abs(place - metres)
                fits = np.nonzero((far < 22 + 0.03 * abs(metres - station.sensor_at[side])) & big & ~taken)[0]
                if len(fits):
                    j = fits[far[fits].argmin()]
                    taken[j] = True
                    pairs.append((station.orbit[photo], f.speed[i], rows[j, 4]))
    return {"pairs": np.array(pairs, float).reshape(-1, 3), "trucks": trucks, "found": seen}


def check(name: str) -> dict:
    station = load(name)
    found = [find(light, threshold=6.0) for light in station.light]
    shift = clock_shift(station)
    real = match(station, found, shift)
    luck = np.mean([len(match(station, found, shift, late)["pairs"]) for late in (-90, -75, -60, -45, 45, 60, 75, 90)])
    pairs = real["pairs"]
    sign = {o: np.sign(np.median(pairs[pairs[:, 0] == o, 1])) for o in np.unique(pairs[:, 0])}
    way = np.array([sign[o] for o in pairs[:, 0]])
    miss = way * pairs[:, 1] - pairs[:, 2]
    return {"name": name, "trucks": real["trucks"], "matched": len(pairs), "luck": float(luck),
            "right_way": float((np.sign(pairs[:, 1]) == way).mean()) if len(pairs) else 0.0, "miss": miss[np.abs(miss) < 60]}


def who(name: str) -> dict:
    """What are the vehicles that the satellite finds? Compare every find with all traffic at the sensor.

    A find is explained by a vehicle that must have been within 90 m of it. Many vehicles pass, so some
    are near by luck. How many is known from the traffic 200 to 1,100 m away, and is taken off.
    """
    station = load(name)
    found = [find(light) for light in station.light]
    shift = clock_shift(station)
    pairs = match(station, found, shift)["pairs"]
    sign = {o: np.sign(np.median(pairs[pairs[:, 0] == o, 1])) for o in np.unique(pairs[:, 0])}
    out = {key: {"finds": 0, "explained": np.zeros(3), "speeds": [], "least": []} for key in ("trucks", "faster")}
    sensor: list[float] = []
    for photo, now in enumerate(station.seconds + shift):
        for side, f in enumerate(found):
            rows = station.passed[photo]
            rows = rows[rows[:, 2] == station.code[side]]
            place = station.sensor_at[side] + rows[:, 4] / KMH * (now - rows[:, 0])
            kind = np.digitize(rows[:, 1], (6.0, TRUCK))  # 0 car, 1 van, 2 truck or bus
            sensor += rows[(kind == 2) & (np.abs(place - station.sensor_at[side]) < 1200), 4].tolist()
            speed = f.speed * sign.get(station.orbit[photo], 1)
            for i in np.nonzero((f.day == photo) & (np.abs(f.at * STEP - station.sensor_at[side]) < 1200) & (speed > MIN_SPEED))[0]:
                away, group = np.abs(place - f.at[i] * STEP), out["trucks" if speed[i] <= MAX_SPEED else "faster"]
                group["explained"] += np.bincount(kind[away < 90], minlength=3) - np.bincount(kind[(away >= 200) & (away < 1100)], minlength=3) / 10
                group["finds"] += 1
                group["speeds"].append(float(speed[i]))
                group["least"].append(float(f.least[i]))
    return {**out, "sensor": sensor}


def composition(names=MOTORWAYS) -> dict:
    """Shares of cars, vans, and trucks or buses among the finds, below and above the speed limit for finds."""
    parts, out = [who(n) for n in names], {}
    for key in ("trucks", "faster"):
        finds = sum(p[key]["finds"] for p in parts)
        cars, vans, trucks = (float(sum(p[key]["explained"][k] for p in parts) / finds) for k in range(3))
        out[key] = {"finds": finds, "trucks": trucks, "vans": vans, "cars": cars, "unknown": 1 - cars - vans - trucks}
    speeds, least = (np.concatenate([p["trucks"][k] for p in parts]) for k in ("speeds", "least"))
    weight = weights(speeds, least, np.ones(len(speeds)))
    out["satellite"] = float((weight * speeds).sum() / weight.sum())
    sensor = np.concatenate([p["sensor"] for p in parts])
    out["sensor"] = float(sensor[(sensor > MIN_SPEED) & (sensor <= MAX_SPEED)].mean())  # the same range of speeds
    return out


def road_averages(name: str) -> list[dict]:
    """The average of all traffic from space against the same average from the sensor."""
    station, out = load(name), []
    for orbit in np.unique(station.orbit):
        photos = np.nonzero(station.orbit == orbit)[0]
        if len(photos) < 5:
            continue
        curves, rows = [], []
        for side in range(len(station.light)):
            curve, _ = average.match_curves(station.light[side], photos)
            near = np.abs(np.arange(curve.shape[1]) * STEP - station.sensor_at[side]) < NEAR
            curves.append(curve[:, near].sum(1))
            for photo in photos:
                r = station.passed[photo]
                rows.append(r[(r[:, 2] == station.code[side]) & (np.abs(r[:, 0] - station.seconds[photo]) < 150)])
        total = sum(curves)
        total = total * (np.sign(sum(c[10:28].sum() for c in curves)) or 1)
        measured, rows = average.solve(total), np.concatenate(rows)
        # Large vehicles reflect more light, so they weigh more in the photo. Weigh the sensor's the same way.
        weight = rows[:, 1] ** 2 / rows[:, 4]
        out.append({"name": name, "orbit": int(orbit), "photos": len(photos), "satellite": measured.speed,
                    "sensor": float((rows[:, 4] * weight).sum() / weight.sum()), "reliable": measured.reliable})
    return out


def report() -> dict:
    names = sorted(p.stem for p in FOLDER.glob("*.npz"))
    trucks = [check(n) for n in names if n in MOTORWAYS]
    roads = [r for n in names for r in road_averages(n)]
    miss = np.concatenate([t["miss"] for t in trucks])
    busy = [r for r in roads if r["reliable"]]
    return {
        "sensors": len(trucks), "trucks": sum(t["trucks"] for t in trucks), "matched": sum(t["matched"] for t in trucks),
        "luck": sum(t["luck"] for t in trucks), "bias": float(miss.mean()), "typical": float(np.abs(miss).mean()),
        "busy": len(busy), "busy_miss": float(np.mean([abs(r["satellite"] - r["sensor"]) for r in busy])), "roads": roads,
        "each": [{k: v for k, v in t.items() if k != "miss"} for t in trucks],
    }
