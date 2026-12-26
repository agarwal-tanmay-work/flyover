"""Speeds per kilometre and between the houses, on a made-up road where the answer is known."""

import math

import numpy as np

from flyover import report, settlement
from flyover.catalog import Scene
from flyover.constants import STEP
from flyover.measure import Stretch, Vehicle
from flyover.roads import Line
from flyover.strips import Strip

POINTS = int(5000 / STEP) + 1


def road(vehicles, mistakes=(), days=30):
    """Two carriageways, 5 km long, running north and south at 78 degrees east."""
    s = np.arange(POINTS) * STEP
    ones, zeros = np.ones(POINTS), np.zeros(POINTS)
    lines = [Line(s, 500_000 + zeros, 2_200_000 + s, zeros, ones, 32643), Line(s, 500_020 + zeros, 2_200_000 + s[::-1], zeros, -ones, 32643)]
    scenes = [Scene(f"S2A_{d}", f"2025-01-{d + 1:02d}T05:20:00Z", "43QXX", 5, 0.0, (0, 0, 0, 0), {}) for d in range(days)]
    usable = [np.ones((days, POINTS), bool)] * 2
    return Stretch(lines, scenes, Strip(1, None), list(vehicles), list(mistakes), 300.0, usable, [])


def at(km, speed, day, side=0):
    return Vehicle(f"2025-01-{day + 1:02d}", "05:20:00", side, km, 0.0, 0.0, speed, 8.0, f"S2A_{day}")


def test_each_kilometre_gets_its_own_average_from_both_directions():
    quick = [at(1.5, 90.0, d % 30) for d in range(30)] + [at(3.5, 90.0, d % 30, side=1) for d in range(30)]
    calm = [at(3.4, 60.0, d % 30) for d in range(40)]
    rows = report.kilometres(road(quick + calm))
    assert [r["vehicles"] for r in rows] == [0, 60, 0, 40, 0]
    assert rows[1]["average"] - rows[3]["average"] > 25
    assert math.isnan(rows[0]["average"])


def test_the_place_to_look_at_first_has_houses_and_enough_vehicles():
    rows = [{"km": 0, "average": 80.0, "low": 76.0, "houses": 0.0}, {"km": 1, "average": 70.0, "low": 66.0, "houses": 0.6},
            {"km": 2, "average": 74.0, "low": 58.0, "houses": 0.9}, {"km": 3, "average": math.nan, "low": math.nan, "houses": 1.0}]
    assert report.fastest_by_houses(rows)["km"] == 1
    assert report.fastest_by_houses(rows[:1]) is None


def test_trucks_that_keep_their_speed_are_seen_as_often_between_the_houses():
    built = [np.zeros(POINTS), np.zeros(POINTS)]
    built[0][int(1000 / STEP):int(2000 / STEP)] = 0.8
    everywhere = [at(round(0.05 + 0.1 * (i % 49), 3), 70.0, i % 30) for i in range(490)]
    (part,) = settlement.parts(road(everywhere), built)
    assert (part.b - part.a) * STEP == 1000
    assert part.seen / part.expected == np.clip(part.seen / part.expected, 0.9, 1.1)
    fewer = [v for i, v in enumerate(everywhere) if not 1 <= v.km < 2 or i % 2]
    (part,) = settlement.parts(road(fewer), built)
    assert part.seen / part.expected < 0.65


def test_a_junction_is_not_a_village():
    built = [np.zeros(POINTS), np.zeros(POINTS)]
    built[0][400:800] = 0.8
    built[0][1200:1600] = 0.8
    stretch = road([])
    first = settlement.middle_of(stretch, settlement.parts(stretch, built)[0])
    left = settlement.without_junctions(stretch, built, lambda lat, lon: "junction" if (lat, lon) == first else "village")
    assert left[0][400:800].max() == 0 and left[0][1200:1600].min() > 0
    assert built[0][400:800].min() > 0  # the original map stays as it was
