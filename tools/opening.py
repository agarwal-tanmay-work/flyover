"""Cut the photo for the top of the website: one real pass over NH-16 near Kharagpur.

The ground is shown in dim grey. What changed since the other days keeps its colour, so moving
vehicles stand out as the red, green and blue dots that the satellite recorded.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from affine import Affine
from PIL import Image
from scipy.ndimage import gaussian_filter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from flyover import catalog, photos  # noqa: E402

WIDTH, HEIGHT, ROAD_ROW = 216, 140, 36
OTHER_DAYS = 24


def frame(line, km: float) -> tuple[float, float]:
    """Left and top edge of the picture on the map, in metres."""
    along = slice(int(km * 400), int((km + WIDTH / 100) * 400))
    return round(float(line.x[along].mean()) - WIDTH * 5, -1), round(float(np.median(line.y[along])), -1) + ROAD_ROW * 10


def write_rings(place, stretch, day: str, km: float) -> None:
    """Where each vehicle is in the picture, with its speed. Works offline."""
    left, top = frame(stretch.lines[0], km)
    vehicles = []
    for v in sorted((v for v in stretch.vehicles if v.day == day), key=lambda v: -v.score):
        line, at = stretch.lines[v.side], int(round(v.km * 400))
        px, py = (line.x[at] - left) / 10, (top - line.y[at]) / 10
        if 0 < px < WIDTH and 0 < py < HEIGHT and all(abs(px - w["x"]) > 15 for w in vehicles):
            vehicles.append({"x": round(float(px), 1), "y": round(float(py), 1), "speed": round(v.speed)})
    time = next(s.time for s in stretch.scenes if s.day == day)
    data = {"src": "/data/opening.webp", "width": WIDTH, "height": HEIGHT, "road": ROAD_ROW, "time": time[:19] + "Z",
            "place": f"{place.ref} at {place.name}, {place.state}", "vehicles": vehicles}
    (ROOT / "web" / "public" / "data" / "opening.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    print(len(vehicles), "vehicles in the picture", vehicles)


def main(place_id: str = "nh16-debra", day: str = "2025-06-07", km: float = 1.05) -> None:
    from flyover import store
    from flyover.places import get

    place = get(place_id)
    stretch = store.load(place_id)
    scenes, lines = stretch.scenes, stretch.lines
    write_rings(place, stretch, day, km)
    if "--rings" in sys.argv:
        return
    left, top = frame(lines[0], km)
    near = [s for s in catalog.search(place.lat, place.lon, "2024-11-01", "2026-12-24", 6)
            if s.tile == scenes[0].tile and s.orbit == scenes[0].orbit]
    scene = next(s for s in near if s.day == day)
    near = catalog.spread([s for s in near if s.day != day], OTHER_DAYS) + [scene]
    stack = photos.read_stack(near, (left, top - HEIGHT * 10, left + WIDTH * 10, top))
    days = np.array([stack.day(i)[::-1] for i in range(len(stack.scenes))], "float32")  # red, green, blue
    stack.close()
    usual, today = np.median(days, 0), days[-1]
    grey = np.log(usual.mean(0))
    low, high = np.percentile(grey, (1, 99.5))
    ground = 16 + 122 * np.clip((grey - low) / (high - low), 0, 1) ** 1.05
    change = np.log(np.clip(today, 1, None)) - np.log(np.clip(usual, 1, None))
    change -= np.median(change, axis=(1, 2), keepdims=True)
    change -= gaussian_filter(change, (0, 7, 7))  # slow changes: crops, shade, haze
    where = Affine(10, 0, left, 0, -10, top)
    road = np.zeros((HEIGHT, WIDTH), bool)
    for each in lines:
        c, r = np.floor((each.x - where.c) / where.a).astype(int), np.floor((each.y - where.f) / where.e).astype(int)
        inside = (c >= 1) & (c < WIDTH - 1) & (r >= 1) & (r < HEIGHT - 1)
        for dr in (-1, 0, 1):
            road[r[inside] + dr, c[inside]] = True
    # The road itself is a little brighter or darker every day; take that out along the road.
    for colour in range(3):
        for column in range(WIDTH):
            near_by = slice(max(0, column - 16), column + 17)
            usual_shift = np.median(change[colour][:, near_by][road[:, near_by]]) if road[:, near_by].any() else 0
            change[colour][road[:, column], column] -= usual_shift
    glow = np.clip((change - 0.055) / 0.17, 0, 1) * 245 * road
    picture = np.clip(ground[None] * (1 - 0.45 * road) + glow, 0, 255).astype("uint8").transpose(1, 2, 0)
    Image.fromarray(picture).save(ROOT / "web" / "public" / "data" / "opening.webp", lossless=True, method=6)


if __name__ == "__main__":
    main()
