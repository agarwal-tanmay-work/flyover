"""The measuring itself, tested on made-up roads where the right answer is known."""

import numpy as np
import pytest

from flyover import average, brakes, missed, plant, strips, verdict
from flyover.finder import find


def quiet_road(days=30, points=2400, seed=0):
    """A road without traffic: fixed texture, a different brightness every day, a little noise."""
    rng = np.random.default_rng(seed)
    texture = 1500 * np.exp(np.convolve(rng.normal(0, 0.09, points + 24), np.ones(25) / 25, "valid"))
    haze = rng.uniform(0.9, 1.15, (3, days, 1))
    noise = np.apply_along_axis(lambda row: np.convolve(row, np.ones(4) / 4, "same"), 2, rng.normal(0, 0.022, (3, days, points)))
    return (texture * haze * np.exp(noise)).astype("float32")


def test_nothing_is_found_on_an_empty_road():
    assert len(find(quiet_road())) <= 3


def matched(found, truth):
    """The speeds read at the places where vehicles were planted."""
    out = []
    for day, metres, _speed, _way in truth:
        near = np.nonzero((found.day == day) & (np.abs(found.at * 2.5 - metres) < 14))[0]
        if len(near):
            out.append(found.speed[near[found.score[near].argmax()]])
    return np.array(out)


@pytest.mark.parametrize("speed", [44, 50, 57, 64, 70, 80, 95, 108])
def test_planted_vehicles_come_back_with_their_speed(speed):
    road, truth = plant.plant(quiet_road(), np.ones(2400), speed, 0.5, np.random.default_rng(1), gap=900)
    read = matched(find(road), truth)
    assert len(read) > (0.3 if speed < 50 else 0.55) * len(truth)  # most planted vehicles are faint, like real ones
    assert np.median(read) == pytest.approx(speed, abs=1.5)


def test_a_parked_vehicle_is_not_a_moving_one():
    road, _ = plant.plant(quiet_road(), np.ones(2400), 0.1, 0.01, np.random.default_rng(2), gap=900)
    assert (np.abs(find(road).speed) > 25).sum() <= 4


def test_clouds_are_left_out():
    road = quiet_road()
    road[:, 3, 800:1500] *= 1.6
    assert not find(road).usable[3, 1100]
    assert find(road).usable[4, 1100]


def test_new_asphalt_does_not_hide_the_vehicles():
    old, new = quiet_road(days=20, seed=1), quiet_road(days=20, seed=2)  # the same road before and after resurfacing
    road, truth = plant.plant(np.concatenate([old, new], 1), np.ones(2400), 70, 6, np.random.default_rng(6), gap=900)
    close, all_years = find(road), find(road, around=99)
    assert len(close) > 0.45 * len(truth)
    assert len(all_years) < 0.85 * len(close)


def test_a_crowd_at_a_toll_gate_is_not_fast_traffic():
    rng = np.random.default_rng(12)
    road = quiet_road(days=30, seed=4)
    for day in range(30):  # queueing vehicles, somewhere else every day, standing still
        for at in rng.uniform(1150, 1290, 5):
            road[:, day] *= 1 + 0.25 * np.exp(-((np.arange(2400) - at) ** 2) / (2 * 2.6**2))
    found = find(road)
    crowd = (found.at > 1100) & (found.at < 1340) & (np.abs(found.speed) > 25)
    assert crowd.sum() <= 8


def test_the_sensor_strip_change_is_found():
    rng = np.random.default_rng(3)
    x = rng.uniform(0, 17_000, 400)
    speed = np.where(x > 8_000, 1, -1) * rng.normal(75, 10, 400)
    strip = strips.from_traffic(x, speed)
    assert strip.sign == 1
    assert strip.change_x == pytest.approx(8_000, abs=300)
    assert strip.at(np.array([1_000, 8_100, 15_000])).tolist() == [-1, 0, 1]


def test_no_change_is_invented_on_an_ordinary_road():
    rng = np.random.default_rng(4)
    speed = rng.normal(70, 10, 200) * np.where(rng.random(200) < 0.06, -1, 1)
    assert strips.from_traffic(rng.uniform(0, 9_000, 200), speed) == strips.Strip(1, None)


def test_strip_numbers_give_the_direction():
    assert [strips.predicted_sign(n) for n in (5, 6, 11)] == [1, -1, 1]


@pytest.mark.parametrize("speed", [40, 55, 70, 85, 100])
def test_the_road_average_needs_no_single_vehicle(speed):
    road, _ = plant.plant(quiet_road(days=40), np.ones(2400), speed, 4, np.random.default_rng(5), gap=260)
    curve, _ = average.match_curves(road)
    measured = average.solve(curve.sum(1))
    assert measured.speed == pytest.approx(speed, abs=3)


def seen_only_above_its_own_limit(mean, seed, count=6000, spread=13):
    """Bell-curve traffic of which slow vehicles are missed, faint ones more often than bright ones."""
    rng = np.random.default_rng(seed)
    speed, limit = rng.normal(mean, spread, count), rng.uniform(35, 72, count)
    seen = speed > limit
    return speed[seen], limit[seen], speed[(speed > 35) & (speed <= 100)].mean()


@pytest.mark.parametrize("mean", [50, 55, 62, 70, 80])
def test_missed_slow_vehicles_are_put_back(mean):
    speed, limit, truth = seen_only_above_its_own_limit(mean, 5)
    period = verdict.Period(speed, np.arange(len(speed)) % 50, 50, least=limit)
    assert speed[speed <= 100].mean() > truth + 0.6  # the plain average is too high
    assert period.average() == pytest.approx(truth, abs=0.8)


def test_a_slow_down_has_its_full_size():
    before, after = (verdict.Period(v, np.arange(len(v)) % 50 + 100 * i, 50, least=limit)
                     for i, (v, limit, _) in enumerate([seen_only_above_its_own_limit(65, 6), seen_only_above_its_own_limit(60, 7)]))
    assert before.speeds.mean() - after.speeds.mean() < 4.2  # a plain comparison loses a part of it
    assert verdict.compare(before, after).change == pytest.approx(-5, abs=0.9)
    assert verdict.compare(after, before).change == pytest.approx(5, abs=0.9)


def test_the_slowest_findable_speed_is_really_the_limit():
    road, truth = plant.plant(quiet_road(), np.ones(2400), 80, 1, np.random.default_rng(8), gap=900)
    found = find(road)
    limit = np.median(found.least[found.speed > 60])
    kept = [len(matched(find(brakes.slowed(road, np.ones(2400), 80 - v)), truth)) for v in (limit + 9, limit - 9)]
    assert kept[0] > 1.6 * kept[1]


def test_slowed_photos_show_slower_vehicles():
    road, truth = plant.plant(quiet_road(), np.ones(2400), 75, 1, np.random.default_rng(9), gap=900)
    assert np.median(matched(find(brakes.slowed(road, np.ones(2400), 10.0)), truth)) == pytest.approx(65, abs=1.5)


def traffic(mean, days, per_day, seed, spread=13):
    rng = np.random.default_rng(seed)
    day = np.repeat(np.arange(days), per_day)
    return verdict.Period(rng.normal(mean, spread, len(day)), day + seed * 1000, days)


def test_a_real_slow_down_is_called_slower():
    result = verdict.compare(traffic(76, 40, 9, 1), traffic(68, 40, 9, 2))
    assert result.answer == verdict.SLOWER
    assert result.high < 0
    assert result.risk_change == pytest.approx((result.after / result.before) ** 4 - 1)


def test_the_same_traffic_is_called_no_change():
    assert verdict.compare(traffic(75, 60, 10, 3), traffic(75, 60, 10, 4)).answer == verdict.SAME


def test_few_photos_give_no_verdict_but_a_number_of_days():
    result = verdict.compare(traffic(75, 9, 3, 5), traffic(70, 9, 3, 6))
    assert result.answer == verdict.UNSURE
    assert result.more_days > 0


def test_mistakes_are_taken_out():
    speeds = np.r_[np.full(100, 70.0), np.full(20, 95.0), np.full(20, 95.0)]
    count = np.r_[np.ones(120), -np.ones(20)]
    period = verdict.Period(speeds, np.arange(140) % 20, 20, count)
    assert period.vehicles == 100
    assert period.average() == pytest.approx(70.0, abs=0.3)


def test_too_few_vehicles_give_no_average():
    few = verdict.Period(np.full(19, 60.0), np.arange(19), 19)
    assert np.isnan(few.average())
    noisy = verdict.Period(np.full(100, 60.0), np.arange(100) % 20, 20, np.r_[np.ones(65), -np.ones(35)])
    assert np.isnan(noisy.average())
    result = verdict.compare(few, traffic(70, 30, 10, 9))
    assert result.answer == verdict.UNSURE and np.isnan(result.change)


def test_one_lucky_way_does_not_decide():
    slower, same = verdict.compare(traffic(76, 40, 9, 1), traffic(68, 40, 9, 2)), verdict.compare(traffic(75, 60, 10, 3), traffic(75, 60, 10, 4))
    assert verdict.settle([(str(i), slower) for i in range(6)]).answer == verdict.SLOWER
    mixed = [("a", slower)] + [(str(i), same) for i in range(5)]
    assert verdict.settle(mixed).answer != verdict.SLOWER


def test_many_small_places_give_one_answer():
    small = [(traffic(74, 14, 1, 100 + i), traffic(66, 14, 1, 200 + i)) for i in range(20)]
    assert verdict.compare(*small[0]).answer == verdict.UNSURE
    together = verdict.compare_many(small)
    assert together.answer == verdict.SLOWER
    assert together.change == pytest.approx(-8, abs=3.5)


def test_more_photos_of_a_fast_road_do_not_fake_a_change():
    fast_later = (traffic(90, 10, 2, 301), traffic(90, 60, 2, 302))
    slow_earlier = (traffic(60, 60, 2, 303), traffic(60, 10, 2, 304))
    assert abs(verdict.compare_many([fast_later, slow_earlier]).change) < 4


def test_random_days_rarely_cry_wolf():
    whole, rng = traffic(74, 60, 10, 7), np.random.default_rng(3)
    ways = [(str(i), whole) for i in range(6)]
    answers = [brakes.trial(ways, ways, np.unique(whole.days), 30, rng)[0] for _ in range(40)]
    assert sum(a in (verdict.SLOWER, verdict.FASTER) for a in answers) <= 4


def test_radar_offset_and_speed_undo_each_other():
    from flyover.radar import Look

    view = Look(np.array([-0.18, -0.98]), np.array([-0.98, 0.18]), 75.0)
    offset = view.offset(60, 0.95, -0.31)
    assert abs(offset) == pytest.approx(75 * 60 / 3.6 * abs(0.95 * 0.98 + 0.31 * 0.18), rel=0.01)
    assert view.speed(offset, 0.95, -0.31) == pytest.approx(60)


def test_radar_ignores_places_that_flicker():
    from flyover.radar import moving_dots

    rng = np.random.default_rng(8)
    pictures = rng.gamma(4.4, 1 / 4.4, (20, 80, 80)).astype("float32")
    pictures[5, 40:43, 40:43] = 40  # one bright vehicle, once
    pictures[::2, 20:23, 20:23] = 40  # a mast that lights up every other time
    dots = moving_dots(pictures, np.ones((80, 80), bool))
    assert [(i, r, c) for i, r, c, _ in dots if abs(r - 41) < 3 and abs(c - 41) < 3] == [(5, 41, 41)]
    assert not [d for d in dots if abs(d[1] - 21) < 4 and abs(d[2] - 21) < 4]


def test_old_and_new_photos_end_up_on_the_same_brightness_scale(monkeypatch):
    from affine import Affine

    from flyover import catalog, photos

    assert [catalog.brightness_lift(v) for v in ("02.12", "03.00", "04.00", "05.11")] == [1000, 1000, 0, 0]
    ground = np.full((40, 60), 900, "uint16")
    ground[0, 0] = 0  # no data stays no data

    def read(scene, _band, _bounds):
        newer = scene.lift == 0
        return np.where(ground > 0, ground + (1000 if newer else 0), 0).astype("uint16"), Affine(10, 0, 0, 0, -10, 0)

    monkeypatch.setattr(photos, "_read", read)
    scenes = [catalog.Scene(str(i), f"202{i}-05-01T05:20:00Z", "43QXX", 5, 0.0, (0, 0, 0, 0), {}, lift) for i, lift in enumerate((1000, 1000, 0, 0))]
    stack = photos.read_stack(scenes, (0, 0, 1, 1))
    days = [stack.day(i).copy() for i in range(4)]
    stack.close()
    assert all((d == days[0]).all() for d in days)
    assert days[0][0, 5, 5] == 1900 and days[0][0, 0, 0] == 0


def test_photos_that_sit_beside_each_other_are_found_out():
    from scipy.ndimage import gaussian_filter, shift

    from flyover import align

    rng = np.random.default_rng(9)
    ground = 1500 * np.exp(gaussian_filter(rng.normal(0, 1, (220, 180)), 1.1) * 0.9)
    moved = {0: (0.8, -0.35), 1: (-0.5, 0.9)}  # rows, columns
    days = [shift(ground, moved.get(d, (0, 0)), order=3, mode="nearest") * rng.uniform(0.9, 1.1) + rng.normal(0, 25, ground.shape) for d in range(14)]
    stack = np.stack([np.stack([d, d * 1.1, d * 0.9]) for d in days])
    found = align.offsets(lambda i: stack[i], [f"20{18 + d}-01-01" for d in range(14)], [0, 1])
    for day, truth in moved.items():
        assert found[day] == pytest.approx(truth, abs=0.12)
    assert (found[2:] == 0).all()


def test_a_day_seen_by_the_neighbour_strip_is_turned_and_ordinary_mistakes_are_not():
    from flyover.measure import turned_days

    day = np.array([0] * 6 + [1] * 8 + [2] * 3)
    speed = np.array([-70.0] * 6 + [70.0] * 6 + [-70.0] * 2 + [-70.0] * 3)
    assert turned_days(day, speed, 4).tolist() == [-1, 1, 1, 1]
