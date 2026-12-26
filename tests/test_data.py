"""The numbers on the website must come out of the stored measurements again."""

import json

import pytest

from flyover import report, store, validate, verdict
from flyover.places import DATA, load

SITE = DATA.parent / "web" / "public" / "data"
QUICK = ["nh48-surat", "nh16-debra", "nh52-solapur"]


def test_every_place_is_complete():
    places = load()
    assert len({p.id for p in places}) == len(places)
    for p in places:
        assert 6 < p.lat < 37.5 and 68 < p.lon < 97.6, p.id
        assert p.periods and all(a < b for _, a, b in p.periods), p.id


@pytest.mark.parametrize("place_id", QUICK)
def test_the_website_shows_what_the_engine_measures(place_id):
    shown = json.loads((SITE / "roads" / f"{place_id}.json").read_text(encoding="utf-8"))
    stretch = store.load(place_id)
    period = verdict.period_of(stretch)
    assert period.vehicles == shown["count"]
    assert period.average() == pytest.approx(shown["average"], abs=0.01)
    assert len(stretch.scenes) == len(shown["scenes"])


def test_the_two_methods_agree_on_indian_roads():
    rows = json.loads((SITE / "roads.json").read_text(encoding="utf-8"))
    gaps = [abs(r["average"] - r["everyone"]) for r in rows if r["everyone"] and r["count"] > 60]
    assert len(gaps) >= 10
    assert sum(gaps) / len(gaps) < 6


def test_finnish_road_sensors_confirm_the_trucks():
    result = validate.check("jarvenpaa")
    assert result["trucks"] >= 55  # a few of the 60 stand under a cloud, depending on the cloud limits
    assert result["matched"] >= 0.5 * result["trucks"]
    assert result["matched"] > 4 * result["luck"]
    assert abs(result["miss"].mean()) < 5


def test_finnish_road_averages():
    for row in validate.road_averages("levanto"):
        assert row["satellite"] == pytest.approx(row["sensor"], abs=6)


def test_no_number_is_missing_or_infinite():
    text = (SITE / "roads.json").read_text(encoding="utf-8")
    assert "NaN" not in text and "Infinity" not in text
    assert report.clean({"a": float("nan"), "b": [1.23456789]}) == {"a": None, "b": [1.23457]}


def test_the_small_files_lose_nothing():
    import numpy as np

    rng = np.random.default_rng(8)
    light = rng.integers(0, 65536, (3, 4, 500)).astype("uint16")
    assert (store.unsqueeze(store.squeeze(light)) == light).all()


def test_vehicles_have_their_photos():
    """All on the expressway of the main case, and a part on the other roads. The others open with a click."""
    for path in (SITE / "roads").glob("*.json"):
        found = json.loads(path.read_text(encoding="utf-8"))["vehicles"]["chip"]
        assert sum(c >= 0 for c in found) >= (0.97 if path.stem == "mumbai-pune" else 0.2) * len(found), path.name


def test_a_photo_is_found_again_after_a_small_shift():
    from types import SimpleNamespace

    import numpy as np

    from flyover.chips import Album

    album = Album(["S2A_X|0|3.100", "S2A_X|0|3.130"], [np.zeros((25, 25, 3)), np.ones((25, 25, 3))])
    truck = SimpleNamespace(scene="S2A_X", day="2025-01-01", side=0, km=3.122)
    assert album.find(truck).max() == 1
    truck.km = 3.2
    assert album.find(truck) is None


def test_example_vehicles_have_believable_speeds():
    for path in (SITE / "roads").glob("*.json"):
        road = json.loads(path.read_text(encoding="utf-8"))
        assert all(35 <= road["vehicles"]["speed"][i] <= 105 for i in road["clearest"]), path.name


def test_the_speed_gun_comparison_is_the_one_we_publish():
    """The website, the README and the stored result must say the same, and the measured vehicles must ship with it."""
    gun = json.loads((DATA / "validation" / "speed_gun.json").read_text(encoding="utf-8"))
    assert json.loads((SITE / "proof.json").read_text(encoding="utf-8"))["speed_gun"] == gun
    d = gun["debra"]
    assert d["low"] < d["fast"] < d["high"] and d["vehicles"] >= 60
    assert f"speed gun {d['gun']:.0f} km/h, satellite {d['fast']:.0f}" in (SITE.parents[2] / "README.md").read_text(encoding="utf-8")
    assert len(store.load("nh16-debra", DATA / "validation" / "speed_gun").scenes) > 80
