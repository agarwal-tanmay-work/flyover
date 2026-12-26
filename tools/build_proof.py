"""Run every check again and write the numbers for the Proof page. Works offline, about two minutes."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from flyover import gates, night, plant, validate  # noqa: E402
from flyover.places import DATA  # noqa: E402
from flyover.report import clean  # noqa: E402

NAMES = {"jarvenpaa": "Järvenpää", "box": "Box", "levanto": "Levanto", "riihimaki": "Riihimäki", "janakkala": "Janakkala",
         "tampere": "Tampere", "jyvaskyla": "Jyväskylä"}
TOWNS = ("paasikiventie", "tampere", "kotka", "jyvaskyla", "rovaniemi")


def direction() -> dict:
    """Every direction check: one or two places on each measured road, and the extra toll-gate roads."""
    folder = DATA / "validation"
    roads = json.loads((folder / "direction_roads.json").read_text(encoding="utf-8"))
    gates_only = [r for r in json.loads((folder / "direction.json").read_text(encoding="utf-8"))["rows"] if any(w in r["road"] for w in ("Dewas", "Lakhnadon", "Mundiyar", "Jhansi"))]
    right = sum(r["predicted"] == r["seen"] for r in roads) + sum((r["plus"] > r["minus"]) == (r["predicted"] == "+") and r["plus"] != r["minus"] for r in gates_only)
    return {"checks": len(roads) + len(gates_only), "right": right, "expressway": [r for r in roads if r["road"].startswith("Mumbai")]}


def main() -> None:
    sensors = validate.report()
    towns = [validate.check(name) for name in TOWNS]
    miss = [abs(r["satellite"] - r["sensor"]) for r in sensors["roads"] if r["satellite"] == r["satellite"]]
    quiet = [abs(r["satellite"] - r["sensor"]) for r in sensors["roads"] if not r["reliable"]]
    radar_photos = night.india()
    out = {
        "sensors": {
            "roads": [{"name": NAMES[r["name"]], "orbit": r["orbit"], "satellite": r["satellite"], "sensor": r["sensor"], "days": r["photos"]}
                      for r in sensors["roads"] if r["reliable"]],
            "trucks": {"passed": sensors["trucks"], "found": sensors["matched"], "luck": round(sensors["luck"]), "bias": sensors["bias"],
                       "miss": sensors["typical"], "stations": sensors["sensors"]},
            "slow_roads": {"passed": sum(t["trucks"] for t in towns), "found": sum(t["matched"] for t in towns), "stations": len(towns)},
            "all_checks": {"count": len(miss), "miss": sum(miss) / len(miss), "worst": max(miss)},
            "quiet": {"count": len(quiet), "miss": sum(quiet) / len(quiet)},
            "busy": {"count": sensors["busy"], "miss": sensors["busy_miss"]},
            "who": validate.composition(),
        },
        "toll": gates.around_gates(),
        "direction": direction(),
        "old_photos": json.loads((DATA / "validation" / "old_photos.json").read_text(encoding="utf-8")),
        "planted": plant.exam(3),
        "brakes": json.loads((DATA / "validation" / "brakes.json").read_text(encoding="utf-8")),  # tools/exams.py
        "satellites": json.loads((DATA / "validation" / "satellites.json").read_text(encoding="utf-8")),
        "speed_gun": json.loads((DATA / "validation" / "speed_gun.json").read_text(encoding="utf-8")),  # tools/speed_gun.py
        "radar": {"finland": night.finland(), "photos": radar_photos["all"]["photos"], "roads": radar_photos["roads"]},
    }
    site = ROOT / "web" / "public" / "data"
    text = json.dumps(clean(out), ensure_ascii=False, indent=1)
    (DATA / "validation" / "summary.json").write_text(text, encoding="utf-8")
    (site / "proof.json").write_text(json.dumps(clean(out), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (site / "night.json").write_text(json.dumps(clean(radar_photos), separators=(",", ":")), encoding="utf-8")
    s = out["sensors"]
    print(f"sensors: {s['trucks']['found']} of {s['trucks']['passed']} trucks (luck {s['trucks']['luck']}), busy roads off by {s['busy']['miss']:.1f} km/h, quiet by {s['quiet']['miss']:.1f}, worst {s['all_checks']['worst']:.0f}")
    print(f"trucks and buses: satellite {s['who']['satellite']:.1f}, sensors {s['who']['sensor']:.1f} km/h; cars among the finds {s['who']['trucks']['cars']:.0%}")
    print(f"planted: true {out['planted']['true']}, corrected {out['planted']['corrected']}")
    print(f"toll gates: {out['toll']['rate']} (open road {out['toll']['open']})")
    print(f"radar: {out['radar']}")


if __name__ == "__main__":
    main()
