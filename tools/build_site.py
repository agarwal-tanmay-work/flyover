"""Turn the measurements into the small files the website reads (web/public/data). Works offline."""

from __future__ import annotations

import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flyover import chips, report, settlement, store, villages  # noqa: E402
from flyover.constants import STEP  # noqa: E402
from flyover.places import DATA, Place, load  # noqa: E402
from flyover.report import clean  # noqa: E402

REBUILD = "--all" in sys.argv
WORKERS = 3  # each needs about 400 MB of memory
OUT = Path(__file__).resolve().parent.parent / "web" / "public" / "data"

# India's own map projection: Lambert conformal conic, 24 N 80 E, parallels 12.47 and 35.17.
_R = 6371.0
_p1, _p2, _p0, _l0 = map(math.radians, (12.472955, 35.172806, 24.0, 80.0))
_n = math.log(math.cos(_p1) / math.cos(_p2)) / math.log(math.tan(math.pi / 4 + _p2 / 2) / math.tan(math.pi / 4 + _p1 / 2))
_f = math.cos(_p1) * math.tan(math.pi / 4 + _p1 / 2) ** _n / _n
_r0 = _R * _f / math.tan(math.pi / 4 + _p0 / 2) ** _n


def project(lat: float, lon: float) -> tuple[float, float]:
    r = _R * _f / math.tan(math.pi / 4 + math.radians(lat) / 2) ** _n
    angle = _n * (math.radians(lon) - _l0)
    return r * math.sin(angle), -(_r0 - r * math.cos(angle))


def build_map(source: Path) -> dict:
    """Outline of India as the Survey of India draws it, and the main highways."""
    from shapely.geometry import LineString, shape
    from shapely.ops import unary_union

    land = unary_union([shape(f["geometry"]) for f in json.loads((source / "india-composite.geojson").read_text())["features"]])
    parts = []
    for piece in getattr(land, "geoms", [land]):
        if piece.area < 0.004:
            continue
        ring = [project(lat, lon) for lon, lat in piece.simplify(0.012).exterior.coords]
        line = LineString(ring).simplify(2.2)
        if len(line.coords) > 3:
            parts.append([(x, y) for x, y in line.coords])
    xs, ys = [x for p in parts for x, _ in p], [y for p in parts for _, y in p]
    x0, y0 = min(xs) - 20, min(ys) - 20
    scale = 1000 / (max(ys) - min(ys) + 40)

    def fit(x, y):
        return round((x - x0) * scale, 1), round((y - y0) * scale, 1)

    routes = json.loads((source / "routes.json").read_text())
    roads = {name: [fit(*project(lat, lon)) for lon, lat in line] for name, line in routes.items() if line}
    return {
        "width": round((max(xs) - min(xs) + 40) * scale, 1),
        "height": 1000,
        "land": ["M" + "L".join(f"{a} {b}" for a, b in (fit(*q) for q in p)) + "Z" for p in parts],
        "roads": {name: "M" + "L".join(f"{a} {b}" for a, b in line) for name, line in roads.items()},
        "origin": [x0, y0, scale],
    }


def sprite(place_id: str, stretch):
    """Write the sheet of vehicle photos of one road.

    Returns a function (vehicle -> photo number) and the vehicles with the clearest photos.
    """
    path = DATA / "chips" / f"{place_id}.npz"
    if not path.exists():
        return (lambda v: -1), []
    album = chips.Album.load(path)
    number, pictures, shown = {}, [], {}
    for i, v in enumerate(stretch.vehicles):
        chip = album.find(v)
        if chip is None:
            continue
        line, at = stretch.lines[v.side], int(round(v.km * 1000 / STEP))
        number[id(v)] = len(pictures)
        pictures.append(report.highlight(chip, float(line.tx[at]), float(line.ty[at])))
        shown[i] = report.clarity(pictures[-1])
    if not pictures:
        return (lambda v: -1), []
    (OUT / "chips").mkdir(parents=True, exist_ok=True)
    report.sheet(pictures).save(OUT / "chips" / f"{place_id}.webp", lossless=True, method=6)
    return (lambda v: number.get(id(v), -1)), report.clearest(shown)


def houses(place_id: str, stretch) -> list[np.ndarray] | None:
    path = DATA / "houses" / f"{place_id}.npz"
    if not path.exists():
        return None
    with np.load(path) as raw:
        return [raw[f"side{i}"] for i in range(len(stretch.lines))]


def names() -> dict[str, dict]:
    return json.loads((DATA / "village_names.json").read_text(encoding="utf-8"))


def name_kilometres(rows: list[dict], stretch, built) -> None:
    """Write the name of the village beside the road on its kilometre."""
    known = names()
    for part in settlement.parts(stretch, built):
        lat, lon = settlement.middle_of(stretch, part)
        entry = known.get(f"{lat:.3f},{lon:.3f}", {})
        if part.side == 0 and entry.get("kind") == "village" and entry.get("name"):
            km = int((part.a + part.b) / 2 * STEP / 1000)
            if km < len(rows):
                rows[km].setdefault("place", entry["name"])


def inputs(place: Place) -> list[Path]:
    """Every file the result of one road depends on."""
    code = [*Path(report.__file__).parent.glob("*.py"), Path(__file__), DATA / "village_names.json"]
    data = [store.PROFILES / f"{place.id}.npz", DATA / "chips" / f"{place.id}.npz", DATA / "houses" / f"{place.id}.npz", DATA / "strips" / f"{place.id}.webp"]
    return code + data + ([DATA / "verdicts.json"] if place.change else [])


def fresh(place: Place) -> dict | None:
    """Reuse the last result when nothing it depends on has changed."""
    kept = OUT.parent.parent / ".cache" / f"{place.id}.json"
    needs = inputs(place)
    if REBUILD or not kept.exists() or not (OUT / "roads" / f"{place.id}.json").exists():
        return None
    old = json.loads(kept.read_text(encoding="utf-8"))
    stamp = [n.stat().st_mtime if n.exists() else 0 for n in needs] + [json.dumps(vars(place), sort_keys=True)]
    return old["row"] if old["stamp"] == json.loads(json.dumps(stamp)) else None


def keep(place: Place, row: dict) -> None:
    folder = OUT.parent.parent / ".cache"
    folder.mkdir(exist_ok=True)
    stamp = [n.stat().st_mtime if n.exists() else 0 for n in inputs(place)] + [json.dumps(vars(place), sort_keys=True)]
    (folder / f"{place.id}.json").write_text(json.dumps({"stamp": stamp, "row": row}, ensure_ascii=False), encoding="utf-8")


def build_place(place: Place, origin) -> dict:
    if (row := fresh(place)) is not None:
        return row
    stretch = store.load(place.id)
    built = houses(place.id, stretch)
    if built is not None and not place.expressway:
        known = names()
        built = settlement.without_junctions(stretch, built, lambda lat, lon: known.get(f"{lat:.3f},{lon:.3f}", {}).get("kind"))
    photo_of, best = sprite(place.id, stretch)
    detail = report.detail(place, stretch, photo_of, built, (DATA / "strips" / f"{place.id}.webp").exists())
    detail["clearest"] = best
    hot = None
    if built is not None and not place.expressway:
        name_kilometres(detail["kilometres"], stretch, built)
        if spot := report.fastest_by_houses(detail["kilometres"]):
            hot = {k: spot.get(k, "") for k in ("km", "average", "low", "high", "vehicles", "houses", "place")}
    if place.change:
        if calm := [r for r in json.loads((DATA / "validation" / "brakes.json").read_text(encoding="utf-8")) if r["road"] == place.id and not r["slowed"]]:
            detail["fake"] = {"tries": calm[0]["tries"], "false_alarms": calm[0]["slower"] + calm[0]["faster"]}
        detail["settled"] = json.loads((DATA / "verdicts.json").read_text(encoding="utf-8")).get(place.part_of or place.id)
    days = sorted({s.day for s in stretch.scenes})
    (OUT / "roads").mkdir(parents=True, exist_ok=True)
    (OUT / "roads" / f"{place.id}.json").write_text(json.dumps(clean(detail), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    x0, y0, scale = origin
    x, y = project(place.lat, place.lon)
    row = {k: detail[k] for k in ("id", "name", "ref", "state", "lat", "lon", "average", "low", "high", "count", "looked", "everyone", "next")}
    row.update(
        km=max(detail["km"]), days=len(days), first=days[0], last=days[-1], x=round((x - x0) * scale, 1), y=round((y - y0) * scale, 1),
        verdict=(detail.get("settled") or {}).get("answer"),
        change=place.change, hot=hot,
    )
    print(place.id, len(days), "days", detail["count"], "vehicles", f"{detail['average']:.0f} km/h", (detail.get("settled") or {}).get("answer", ""), flush=True)
    keep(place, clean(row))
    return clean(row)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    mapfile = DATA / "map.json"
    source = next((a for a in sys.argv[1:] if not a.startswith("--")), None)
    if source:  # folder with india-composite.geojson and routes.json
        mapfile.write_text(json.dumps(build_map(Path(source)), separators=(",", ":")))
    india = json.loads(mapfile.read_text())
    (OUT / "map.json").write_text(json.dumps(india, separators=(",", ":")))
    wanted = [p for p in load() if (store.PROFILES / f"{p.id}.npz").exists()]
    with ProcessPoolExecutor(WORKERS) as pool:  # the roads do not need each other
        rows = list(pool.map(build_place, wanted, [india["origin"]] * len(wanted)))
    (OUT / "roads.json").write_text(json.dumps(rows, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (OUT / "cases.json").write_text(json.dumps(clean(json.loads((DATA / "verdicts.json").read_text(encoding="utf-8"))), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (OUT / "villages.json").write_text(json.dumps(clean(villages.report()), separators=(",", ":")), encoding="utf-8")
    for strip in (DATA / "strips").glob("*.webp") if (DATA / "strips").exists() else []:
        (OUT / "strips").mkdir(exist_ok=True)
        (OUT / "strips" / strip.name).write_bytes(strip.read_bytes())
    print(len(rows), "roads,", sum(r["count"] for r in rows), "vehicles")


if __name__ == "__main__":
    main()
