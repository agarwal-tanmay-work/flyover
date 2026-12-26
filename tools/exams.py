"""The long exams, about five minutes together. Their results are kept in data/validation and shown on the Proof page.

    python tools/exams.py brakes         slow down all real traffic by known amounts, on six roads
    python tools/exams.py satellites     do the three satellites read the same speeds?
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flyover import brakes, satellites  # noqa: E402
from flyover.places import DATA  # noqa: E402


def main(wanted: list[str]) -> None:
    folder = DATA / "validation"
    if "brakes" in wanted or not wanted:
        with ProcessPoolExecutor(3) as pool:  # the roads do not need each other
            rows = [row for road in pool.map(brakes.exam, brakes.ROADS) for row in road]
        for r in rows:
            print(f"{r['road']:17s} slowed {r['slowed']:.0f} km/h: measured {-r['measured']:+.1f}, {r['slower']} slower, {r['same']} no change, {r['faster']} faster of {r['tries']}")
        (folder / "brakes.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    if "satellites" in wanted or not wanted:
        rows = satellites.compare_all()
        for r in rows:
            print(f"{r['one']} against {r['other']} on {r['roads']} roads, {r['vehicles']} vehicles: {r['difference']:+.1f} km/h ({r['low']:+.1f} to {r['high']:+.1f})")
        (folder / "satellites.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
