"""Draw the pitch deck: FLYOVER-pitch-deck.pptx and, with PowerPoint on Windows, FLYOVER-pitch-deck.pdf.

    python docs/deck/make.py

Every slide is made of real text, shapes and charts that can be edited in PowerPoint. All numbers come
from the measured data in web/public/data. The two satellite photos were read with photo.py.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))

from pen import LEFT, MSO_SHAPE, WIDE, XL_CHART_TYPE, XL_LABEL_POSITION, XL_MARKER_STYLE, CategoryChartData, Pt, Slide, XyChartData, new_deck, paint, style_series  # noqa: E402

DATA = ROOT / "web" / "public" / "data"
SITE = "flyover-india.vercel.app"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def indian(n: float) -> str:
    """1234567 -> 12,34,567"""
    text = str(int(round(n)))
    head, tail = text[:-3], text[-3:]
    parts = []
    while head:
        parts.insert(0, head[-2:])
        head = head[:-2]
    return ",".join(parts + [tail])


def signed(v: float, digits: int = 1) -> str:
    return "0" if abs(v) < 0.05 else f"{'+' if v > 0 else '\u2212'}{abs(v):.{digits}f}"


TEAM = json.loads((HERE / "team.json").read_text(encoding="utf-8"))
ROADS, PROOF, HOMES = load("roads.json"), load("proof.json"), load("villages.json")
CAMERA, SOLAPUR = load("roads/mumbai-pune.json"), load("roads/nh52-solapur.json")
PARTS = [CAMERA, load("roads/mumbai-pune-west.json"), load("roads/mumbai-pune-east.json")]
CASE, SECOND = CAMERA["settled"], load("cases.json")["bengaluru-mysuru"]
STATES, VEHICLES = len({r["state"] for r in ROADS}), sum(r["count"] for r in ROADS)
SEEN, SEEN_TOO = (sum(p["vehicles_before"] + p["vehicles_after"] for p in c["places"]) for c in (CASE, SECOND))
INSIDE, OUTSIDE = HOMES["between_houses"]["average"], HOMES["open_road"]["average"]
NOW, TARGET = round(INSIDE), round(INSIDE) - 5
LESS = round((1 - (TARGET / NOW) ** 4) * 100)
WHO = PROOF["sensors"]["who"]
GUN = PROOF["speed_gun"]["debra"]


def slowed(by: float) -> dict:
    rows = [r for r in PROOF["brakes"] if r["slowed"] == by]
    return {"measured": -sum(r["measured"] for r in rows) / len(rows), **{k: sum(r[k] for r in rows) for k in ("tries", "slower", "same", "faster")}}


def cover(deck):
    s = Slide(deck, "photo", notes="India has thousands of flyovers. This one is 786 kilometres up. FLYOVER reads the speed of trucks from free satellite photos, even from years ago, and shows whether a road-safety fix really worked. "
              "This is a real photo of the Mumbai\u2013Pune Expressway near Lonavala, taken on 20 October 2025. The white numbers are real trucks that we measured in it.")
    s.picture(HERE / "cover.jpg", 0, 0, 13.333, 7.5, "Satellite photo of the Mumbai\u2013Pune Expressway between hills and lakes near Lonavala")
    scale = 13.333 / 1920
    trucks = json.loads((HERE / "cover.json").read_text())["trucks"]
    for m in trucks:
        x, y = m["x"] * scale, m["y"] * scale
        up = m.get("up", True)
        s.dot(x, y, 0.13, "", "FFFFFF", 1.5, "Truck")
        s.line(x, y + (-0.065 if up else 0.065), x, y + (-0.3 if up else 0.3), "FFFFFF", 1)
        s.say(x - 0.5, y + (-0.55 if up else 0.3), 1, 0.25, f"*{m['speed']}*" + (" km/h" if m is trucks[0] else ""), size=13, colour="FFFFFF", align="c", anchor="b" if up else "t", name="Speed of a real truck")
    s.big(LEFT, 4.42, 11.5, 1.75, "India has thousands of flyovers.\nThis one is 786 km up", size=58, colour="FFFFFF")
    s.say(LEFT, 6.3, 8.6, 0.6, "FLYOVER reads truck speeds from free satellite photos, old and new, and shows whether a road-safety fix worked.", size=17, colour="FFFFFF")
    s.say(9.6, 6.3, 3.03, 0.8, f"*{TEAM['name']}*", *TEAM["about"].split(", "), size=12, colour="FFFFFF", align="r")
    s.logo(LEFT, 0.42, 30)
    s.say(7.6, 0.48, 5.03, 0.5, "Road Safety Hackathon 2027", "Theme 1: Safer Speeds on Rural Roads and Highways", size=12, colour="FFFFFF", align="r")


def novelty(deck):
    s = Slide(deck, "light", "Novelty", "Others measure from today. FLYOVER can look back",
              "Every other tool starts measuring on the day you switch it on. So after a fix there is often no before. The satellite has photographed every Indian highway since long before the fix. "
              "The thin lines are the 120 real photos that we used for the Mumbai\u2013Pune Expressway. That is the new part: we can go back, and we know which trucks we miss. We found nobody else who judges past road-safety fixes this way.")
    left, right, first = LEFT + 2.05, LEFT + WIDE, 2018
    at = lambda year: left + (year - first) / 9 * (right - left)  # noqa: E731
    fix = at(2024 + 200 / 366)
    s.say(LEFT, 2.42, 1.9, 0.6, "Speed gun, camera", size=16, colour="grey", anchor="m")
    s.box(left, 2.47, fix - left - 0.03, 0.5, "", "mid", 1, dash=True, name="Nothing before")
    s.say(left, 2.47, fix - left - 0.03, 0.5, "no speeds from before", size=15, colour="grey", align="c", anchor="m")
    s.box(fix + 0.03, 2.47, right - fix - 0.03, 0.5, "orange", name="After")
    s.say(fix + 0.03, 2.47, right - fix - 0.03, 0.5, "*after*", size=16, colour="FFFFFF", align="c", anchor="m")
    s.say(LEFT, 3.18, 1.9, 0.62, "FLYOVER", size=22, font="+mj-lt", anchor="m")
    s.box(left, 3.18, fix - left - 0.03, 0.62, "blue", name="Before")
    s.say(left + 0.18, 3.18, 3.6, 0.62, "*before,* back to 2018", size=17, colour="FFFFFF", anchor="m")
    s.box(fix + 0.03, 3.18, right - fix - 0.03, 0.62, "orange", name="After")
    s.say(fix + 0.03, 3.18, right - fix - 0.03, 0.62, "*after*", size=17, colour="FFFFFF", align="c", anchor="m")

    def photos():
        for scene in CAMERA["scenes"]:
            y, m, d = map(int, scene["time"][:10].split("-"))
            x = at(y + (m - 1 + d / 31) / 12)
            s.line(x, 3.86, x, 4.02, "blue" if scene["time"][:10] < CAMERA["change"]["date"] else "orange", 1)
    s.group("120 real photos", photos)
    s.line(fix, 2.2, fix, 4.02, "ink", 1.75)
    s.say(fix - 3, 1.87, 6, 0.3, "*July 2024:* speed cameras on the Mumbai\u2013Pune Expressway", size=14, align="c")
    for year in range(2018, 2027):
        s.say(at(year), 4.1, 0.9, 0.25, str(year), size=13, colour="grey")
        s.line(at(year), 4.05, at(year), 4.12, "mid", 1)
    s.say(LEFT, 3.86, 1.95, 0.5, "each line is one", "clear photo we used", size=12, colour="grey", line=0.95)
    column = 3.7
    for i, (head, text) in enumerate((
        ("It has the \u201cbefore\u201d", "The satellite already photographed every highway in India. No pole, no power, no people on the road."),
        ("It knows what it misses", "Slow, faint trucks are easily missed. For each truck it works out from which speed on it can be seen. So averages come out right."),
        ("It judges many places at once", "Ten villages with the same fix get one common answer, much sooner than one village alone.")
    )):
        x = LEFT + i * (column + 0.415)
        s.say(x, 4.78, column, 0.35, head, size=22, font="+mj-lt")
        s.say(x, 5.2, column, 1.1, text, size=15, colour="grey")
    s.say(LEFT, 6.38, WIDE, 0.3, "Known before us: moving trucks leave coloured dots in satellite photos (Fisser 2022, HeiGIT 2026). New is what we do with them.", size=12, colour="grey")


def pixels(s, x, y, size, grid):
    """A cut-out of the satellite photo, drawn square by square."""
    n, step = grid.shape[0], size / grid.shape[0]

    def draw():
        for r in range(n):
            for c in range(n):
                s.box(x + c * step, y + r * step, step + 0.004, step + 0.004, "%02X%02X%02X" % tuple(int(v) for v in grid[r, c]), name="Pixel")
    s.group("Satellite photo, 19 x 19 pixels of 10 m", draw)
    return step


def how(deck):
    truck = json.loads((HERE / "truck.json").read_text())
    s = Slide(deck, "dark", "The solution: how it works", "A moving truck leaves three dots",
              "The satellite does not take its colours at the same moment. Between blue and red one second goes by. A parked truck looks normal. A moving truck is caught in three places. This is a real truck near Solapur: blue, green, red, one pixel each. "
              "Twenty metres in one second is 72 kilometres per hour. No artificial intelligence was trained for this. It is physics and statistics, and every step can be checked.")
    size, top = 4.75, 1.85
    step = pixels(s, LEFT, top, size, np.array(truck["pixels"]))
    tx = LEFT + size + 0.35
    for (row, column), colour, head, text in zip(truck["dots"], ("6EA3FF", "5BD37B", "FF7466"), ("Blue photo", "Green photo", "Red photo"), ("0 s", "0.53 s later", "1.01 s later")):
        y = top + (row + 0.5) * step
        k = truck["dots"].index([row, column]) - 1
        s.line(LEFT + (column + 1) * step + 0.05, y, tx - 0.42, y + k * 0.42, colour, 1.75)
        s.line(tx - 0.42, y + k * 0.42, tx - 0.1, y + k * 0.42, colour, 1.75)
        s.say(tx, y + k * 0.42 - 0.24, 2.2, 0.28, f"*{head}*", size=16, colour=colour)
        s.say(tx, y + k * 0.42 + 0.02, 2.2, 0.25, text, size=13, colour="grey")
    s.big(tx, 5.35, 2.3, 0.5, "20 m in 1 s", size=30)
    s.big(tx, 5.8, 2.3, 0.6, "= 72 km/h", size=38, colour="yellow")
    s.say(LEFT, top + size + 0.09, 6.4, 0.25, "A real truck on NH-52 near Solapur, 30 May 2024. One square is 10 m of ground.", size=11, colour="grey")
    x = 8.35
    for i, (head, text) in enumerate((
        ("Follow the road", "Trace the highway on the map and lay all photos of it exactly on top of each other."),
        ("Remove what stands still", "Compare each photo with the nine closest in time. Road, fields and houses vanish."),
        ("Read the gap", "The distance between the dots is the speed, vehicle by vehicle."),
        ("Clean up", "Take out mistakes and cars, and put missed slow trucks back in."),
    )):
        y = top + i * 1.03
        s.big(x, y - 0.03, 0.5, 0.6, str(i + 1), size=34, colour="yellow")
        s.say(x + 0.55, y, 3.75, 0.3, f"*{head}*", size=18)
        s.say(x + 0.55, y + 0.33, 3.75, 0.6, text, size=14, colour="grey")
    s.say(x, 6.03, 4.28, 0.6, "*No AI model was trained.* This is physics and statistics. Every step can be checked.", size=15)


def swarm(speeds, stands, width, dot, step=0.9):
    """Put equal speeds side by side, so that every truck is seen. Returns the places of the trucks that
    were seen, and outside of them those of the slow ones that were missed. How many are missed at each
    speed is an estimate, so it is spread smoothly over the speeds next to it."""
    rng, bins = np.random.default_rng(4), np.arange(round(35 / step), round(100 / step) + 1)
    near = np.exp(-0.5 * ((bins[:, None] * step - speeds) / 2.5) ** 2)
    expected = (near / near.sum(0) * (stands - 1)).sum(1)
    pale = np.diff(np.round(np.r_[0, np.cumsum(expected)])).astype(int)
    rows = {b: [] for b in bins}
    for v in speeds:
        rows[min(max(round(v / step), bins[0]), bins[-1])].append(float(v))
    pitch = min(dot, width / max(len(rows[b]) + n for b, n in zip(bins, pale)))
    real, missed = [], []
    for b, n in zip(bins, pale):
        seen = rng.permutation(rows[b])
        real += [((k - (len(seen) - 1) / 2) * pitch, v) for k, v in enumerate(seen)]
        missed += [((1 if k % 2 else -1) * (len(seen) / 2 + k // 2 + 0.5) * pitch, b * step + rng.uniform(-0.3, 0.3)) for k in range(n)]
    return real, missed


def case(deck):
    s = Slide(deck, "light", "The solution: a real verdict", "The cameras went up. The trucks did not slow down",
              f"Here is a real case. Every dot is one real truck or bus on the Mumbai\u2013Pune Expressway, {indian(SEEN)} of them on 52 kilometres. Blue is before the speed cameras, orange is after. "
              "We measured the change six different ways. The trucks did not get slower, if anything a little faster. We do not say that the cameras failed: deaths on the expressway did fall, and we do not see cars. But for trucks, something else is needed. That fits a report by the news agency PTI after the first year: most fines went to cars, 17 of 28 lakh, and only about a tenth of the money had been paid. "
              f"The Bengaluru\u2013Mysuru Expressway got more than 60 cameras in the same month. There we measured {indian(SEEN_TOO)} trucks and buses, and found no change either. Nobody had to stand on the road to learn this.")
    x, y, w, h = LEFT - 0.05, 1.66, 8.2, 4.95
    inner = (0.075, 0.075, 0.915, 0.815)
    seasons = [p["label"] for p in CAMERA["periods"]]
    data = XyChartData()
    for k, name in enumerate(seasons):
        rows = [(v, w) for road in PARTS for p in road["periods"] if p["label"] == name
                for v, d, w in zip(road["vehicles"]["speed"], road["vehicles"]["day"], road["vehicles"]["stands"]) if p["start"] <= road["scenes"][d]["time"][:10] <= p["end"]]
        for words, dots in zip((f"{name}, seen", f"{name}, missed"), swarm(*np.array(rows).T, 0.96, 0.0225)):
            series = data.add_series(words)
            for dx, v in dots:
                series.add_data_point(round(k + 0.5 + dx, 4), round(v, 1))
    chart = s.chart(XL_CHART_TYPE.XY_SCATTER, data, x, y, w, h, inner, "Every truck by season", f"{indian(SEEN)} trucks and buses by speed in four seasons, two before and two after the speed cameras. The average does not fall.")
    s.axis(chart.category_axis, 0, 4, 1, labels=False)
    s.axis(chart.value_axis, 30, 100, 10, grid=True, line=False)
    for k, series in enumerate(chart.plots[0].series):
        seen, before = k % 2 == 0, k < 4
        style_series(series, XL_MARKER_STYLE.CIRCLE, 3, ("blue" if before else "orange") if seen else ("BAD2FA" if before else "FACBB0"))
    px = lambda v: x + w * (inner[0] + inner[2] * v / 4)  # noqa: E731
    py = lambda v: y + h * (inner[1] + inner[3] * (100 - v) / 70)  # noqa: E731
    for a, b, v in ((0.03, 1.97, CASE["before"]), (2.03, 3.97, CASE["after"])):
        s.line(px(a), py(v), px(b), py(v), "ink", 2.5, name="Average")
    for v, at, tone in ((CASE["before"], 1.0, "blue"), (CASE["after"], 3.0, "orange")):
        s.box(px(at) - 0.62, py(v) - 0.19, 1.24, 0.38, "ink", kind=MSO_SHAPE.ROUNDED_RECTANGLE, name="Average")
        s.say(px(at) - 0.62, py(v) - 0.19, 1.24, 0.38, f"*{v:.0f} km/h*", size=16, colour="FFFFFF", align="c", anchor="m")
    for k, name in enumerate(seasons):
        s.say(px(k), y + h * 0.9, px(1) - px(0), 0.3, name, size=14, colour="grey", align="c")
    s.line(px(2), y + 0.32, px(2), y + h * 0.89, "ink", 1.5, dash=True)
    s.say(px(2) - 1.5, y - 0.02, 3, 0.3, "*speed cameras, July 2024*", size=14, align="c", anchor="m")
    s.say(px(0) - 0.55, y, 0.5, 0.25, "km/h", size=12, colour="grey", align="r")
    s.say(LEFT + 0.55, 6.62, 7.6, 0.25, "Pale dots: slow trucks that are too faint to see. FLYOVER works out how many there are.", size=12, colour="grey")
    tx = 9.15
    s.say(tx, 1.72, 3.5, 0.4, "Mumbai\u2013Pune Expressway", size=20, font="+mj-lt")
    s.say(tx, 2.06, 3.5, 0.5, f"{indian(SEEN)} trucks and buses on {CASE['km']:.0f} km, late mornings, October to May", size=13, colour="grey")
    s.big(tx, 2.62, 3.6, 0.75, f"{signed(CASE['change'], 0)} km/h", size=50)
    s.say(tx, 3.38, 3.5, 0.7, f"after the cameras, likely {signed(CASE['low'])} to {signed(CASE['high'])}. Measured six ways. *A slow-down can be ruled out.*", size=14)
    s.say(tx, 4.28, 3.5, 0.4, "Bengaluru\u2013Mysuru: no change either", size=17, font="+mj-lt")
    s.say(tx, 4.6, 3.5, 0.7, f"More than 60 cameras, same month. {indian(SEEN_TOO)} trucks and buses on {SECOND['km']:.0f} km: *{signed(SECOND['change'], 0)} km/h,* likely {signed(SECOND['low'])} to {signed(SECOND['high'])}.", size=13)
    s.say(tx, 5.45, 3.5, 0.28, "*Read this with care*", size=13)
    s.say(tx, 5.7, 3.5, 1.1, "We see trucks and buses, hardly any cars, and only late mornings. On the Mumbai\u2013Pune Expressway deaths did fall, from 82 to 61 (January to November, 2024 to 2025), so cameras may help in other ways.", size=12, colour="grey")


def next_fix(deck):
    s = Slide(deck, "light", "The solution: where the next fix is needed", "Between the houses, trucks drive as fast as on open road",
              f"FLYOVER also shows where to act next. This is NH-52 near Solapur, seen from above, with the average speed on every kilometre. Orange means houses beside the road. The trucks do not slow down for them. "
              f"It is the same over {HOMES['villages']} villages on {HOMES['roads']} National Highways. One click makes a page for the District Highway Safety Task Force, and after the work FLYOVER measures again.")
    stones = [k for k in SOLAPUR["kilometres"] if k["average"]][:9]
    x, w = LEFT, WIDE
    data = CategoryChartData()
    data.categories = [str(k["km"] + 1) for k in stones]
    data.add_series("Average speed", [round(k["average"], 1) for k in stones])
    chart = s.chart(XL_CHART_TYPE.COLUMN_CLUSTERED, data, x, 1.72, w, 2.05, (0, 0.1, 1, 0.9), "Speed on every kilometre", "Average truck speed on nine kilometres of NH-52: " + ", ".join(f"{k['average']:.0f}" for k in stones) + " km/h")
    s.axis(chart.value_axis, 0, 66, 20, labels=False, line=False)
    chart.category_axis.tick_labels.font.size = Pt(1)
    chart.category_axis.format.line.fill.background()
    from pptx.enum.chart import XL_TICK_LABEL_POSITION, XL_TICK_MARK
    chart.category_axis.tick_label_position, chart.category_axis.major_tick_mark = XL_TICK_LABEL_POSITION.NONE, XL_TICK_MARK.NONE
    plot = chart.plots[0]
    plot.gap_width = 6
    for i, k in enumerate(stones):
        fill = plot.series[0].points[i].format.fill
        fill.solid()
        paint(fill.fore_color, "orange" if (k["houses"] or 0) >= 0.3 else "mid")
    plot.has_data_labels = True
    labels = plot.data_labels
    labels.position, labels.number_format, labels.number_format_is_linked = XL_LABEL_POSITION.INSIDE_END, "0", False
    labels.font.size, labels.font.name = Pt(26), "+mj-lt"
    paint(labels.font.color, "FFFFFF")
    s.picture(HERE / "strip.jpg", x, 3.77, w, 0.86, "NH-52 near Solapur from above, unrolled to a straight line, nine kilometres")
    for i, k in enumerate(stones):
        s.say(x + i * w / 9, 4.68, w / 9, 0.22, f"km {k['km'] + 1}", size=12, colour="grey", align="c")
    names = {}
    for i, k in enumerate(stones):
        if k.get("place"):
            names.setdefault(k["place"], []).append(i)
    for name, at in names.items():
        a, b = x + at[0] * w / 9, x + (at[-1] + 1) * w / 9
        s.say(a, 4.9, b - a, 0.25, f"*{name}*", size=13, align="c")
    s.dot(x + 0.08, 5.3, 0.15, "orange")
    s.say(x + 0.24, 5.18, 2.8, 0.25, "km/h, houses beside the road", size=12, colour="grey", anchor="m")
    s.dot(x + 3.0, 5.3, 0.15, "mid")
    s.say(x + 3.16, 5.18, 2, 0.25, "km/h, open land", size=12, colour="grey", anchor="m")
    s.big(x, 5.6, 1.5, 0.9, f"{INSIDE:.0f}", size=60, colour="orange")
    s.say(x + 0.98, 5.72, 1.9, 0.8, "km/h between", "the houses of", f"{HOMES['villages']} villages", size=14, line=0.98)
    s.big(x + 2.85, 5.6, 1.5, 0.9, f"{OUTSIDE:.0f}", size=60, colour="grey")
    s.say(x + 3.83, 5.72, 2.2, 0.8, "km/h on open road,", f"same {HOMES['roads']} National", "Highways", size=14, line=0.98)
    s.say(6.75, 5.3, 5.9, 0.3, "What the District Highway Safety Task Force gets", size=20, font="+mj-lt")
    s.say(6.75, 5.68, 5.3, 1.0, "A page to print: the place, the evidence, the next steps", "Every single vehicle as a table for Excel", "After the work, the same measurement again", size=15, colour="grey", gap=3)


def stage(deck):
    five, none = slowed(5), slowed(0)
    s = Slide(deck, "light", "Current stage: working proof of concept", "It works today, and it passed its exams",
              f"This is a working proof of concept, and everybody can use it online. Can you trust it? We gave it exams with known answers. The hardest one: we slowed down all real traffic in real photos by three, five and eight kilometres per hour. FLYOVER measured {slowed(3)['measured']:.1f}, {five['measured']:.1f} and {slowed(8)['measured']:.1f}. "
              f"In Finland, where every vehicle is logged, trucks drove {WHO['sensor']:.0f} by the road sensors and {WHO['satellite']:.0f} by our satellite method. IIT Kharagpur has measured trucks with a speed gun on NH-16 near Debra. Eighty-five of a hundred stayed below {GUN['gun']:.0f}. We read {GUN['fast']:.0f} there, with a likely range from {GUN['low']:.0f} to {GUN['high']:.0f}. So we may be a little high. Their survey is from another year, and we also count buses. Our own hour with a speed gun is step one of the pilot.")
    x, y, w, h = LEFT - 0.05, 2.2, 5.0, 3.95
    inner = (0.12, 0.03, 0.85, 0.84)
    data = XyChartData()
    ideal = data.add_series("Exactly right")
    ideal.add_data_point(0, 0)
    ideal.add_data_point(9.5, 9.5)
    dots = data.add_series("Measured on one road")
    steps = [0, 3, 5, 8]
    for by in steps:
        rows = [r for r in PROOF["brakes"] if r["slowed"] == by]
        for i, r in enumerate(rows):
            dots.add_data_point(round(by + (i - 2.5) * 0.13, 2), round(max(-r["measured"], 0), 2))
    chart = s.chart(XL_CHART_TYPE.XY_SCATTER_LINES, data, x, y, w, h, inner, "The brake exam", "Slow-down put into the photos against slow-down measured. All points lie near the line where both are equal.")
    s.axis(chart.category_axis, 0, 10, 1, labels=False)
    s.axis(chart.value_axis, 0, 10, 2, grid=True, line=False)
    a, b = chart.plots[0].series
    style_series(a, None, line="mid", width=2, dash=True)
    style_series(b, XL_MARKER_STYLE.CIRCLE, 9, "orange", edge="paper")
    px = lambda v: x + w * (inner[0] + inner[2] * v / 10)  # noqa: E731
    for by in steps:
        s.say(px(by) - 0.4, y + h * 0.885, 0.8, 0.28, f"{by}", size=14, colour="ink", align="c")
    s.say(px(0), y + h * 0.95, w * inner[2], 0.3, "real slow-down put into the photos, km/h", size=12, colour="grey", align="c")
    s.say(LEFT, 1.72, 5.2, 0.3, "*The brake exam.* All traffic in real photos, slowed", size=15)
    s.say(LEFT + 0.75, 2.42, 1.9, 0.5, "slow-down measured,", "km/h, one dot per road", size=12, colour="grey", line=0.95)
    s.say(LEFT, 6.27, 5.0, 0.5, f"6 Indian roads. At 5 km/h it wrongly said \u201cno change\u201d", f"in {five['same']} of {five['tries']} tries, and never \u201cfaster\u201d.", size=12, colour="grey", line=0.98)
    tx = 6.15
    gate = [r for edge, r in zip(PROOF["toll"]["edges"], PROOF["toll"]["rate"]) if -300 <= edge < 300]
    fewer = round((1 - sum(gate) / len(gate) / PROOF["toll"]["open"]) * 100)
    off = max(abs(p - q) for p, q in zip(PROOF["planted"]["true"], PROOF["planted"]["corrected"]))
    s.table(tx, 1.68, (3.55, 2.95), [
        ("Exam", "Result"),
        ("Trucks at 7 road sensors in Finland", f"*{WHO['satellite']:.0f}* km/h, sensors say *{WHO['sensor']:.0f}*"),
        (f"{indian(sum(PROOF['planted']['planted']))} planted trucks, speed known", f"right within *{off:.1f}* km/h"),
        ("Pretend fixes on random days", f"*{none['slower'] + none['faster']}* false alarm in {none['tries']}"),
        (f"At {PROOF['toll']['gates']} Indian toll gates", f"*{fewer}%* fewer fast trucks"),
        ("IIT Kharagpur\u2019s speed gun, NH-16 \u00b9", f"gun *{GUN['gun']:.0f}*, we *{GUN['fast']:.0f}* ({GUN['low']:.0f} to {GUN['high']:.0f})"),
        ("Our own speed gun hour in India", "*not yet:* step one of the pilot"),
    ], height=0.355, size=15)
    s.say(tx, 4.28, 6.4, 0.35, "What exists", size=22, font="+mj-lt")
    s.say(tx, 4.68, 4.75, 1.75, f"Website: {len(ROADS)} stretches in {STATES} states, {indian(VEHICLES)} trucks and buses, each with date, place and photo",
          "Live check of any divided highway in India in about 15 seconds", "One verdict for up to ten places with the same fix", f"Open code, runs on a laptop too, {tests()} automatic tests", size=14, colour="grey", gap=3)
    s.say(LEFT + 2.2, 6.86, 8.9, 0.42, "\u00b9 85 of 100 trucks stay below this speed, km/h. Kumar and Maitra, IIT Kharagpur, 2024, on 5 km near Debra. Other year, and we count buses too.", size=11, colour="grey")
    code(s, 11.33, 4.72, 1.3)
    s.say(10.6, 6.07, 2.03, 0.28, SITE, size=12, colour="blue", align="r", link=f"https://{SITE}")


def tests() -> int:
    """How many automatic tests there are."""
    said = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q"], cwd=ROOT, capture_output=True, text=True).stdout
    return sum(int(n) for n in re.findall(r"^tests\S+: (\d+)$", said, re.M))


def code(s, x, y, size):
    """The address of the website as a square code for phones, drawn as shapes."""
    import segno

    rows = [list(r) for r in segno.make(f"https://{SITE}", error="m").matrix]
    n = len(rows)
    step = size / n

    def draw():
        for r, row in enumerate(rows):
            c = 0
            while c < n:
                if row[c]:
                    e = c
                    while e < n and row[e]:
                        e += 1
                    s.box(x + c * step, y + r * step, (e - c) * step + 0.002, step + 0.002, "000000", name="Code")
                    c = e
                c += 1
    s.group(f"Code for {SITE}", draw)


def impact(deck):
    s = Slide(deck, "light", "Road safety impact", f"5 km/h slower: about {LESS}% less risk of a deadly crash",
              f"Speeding is linked to seven in ten road deaths. One per cent less speed means about four per cent less risk of a fatal crash. That is the rule the World Health Organization uses. For trucks and buses alone, one per cent is about eighteen hundred lives a year. "
              f"From {NOW} to {TARGET} kilometres per hour it is about {LESS} per cent less risk. So speed is the earliest honest sign that a fix saves lives. Nobody has to wait three years for the death figures.")
    s.big(LEFT, 1.72, 5, 1.0, "1,30,134", size=72)
    s.say(LEFT, 2.75, 4.9, 0.6, "people died in crashes linked to speeding in India in 2025. That is 70% of all road deaths.", size=15, colour="grey")
    s.big(LEFT, 3.55, 5, 0.8, "45,990", size=50)
    s.say(LEFT, 4.3, 4.9, 0.6, "of all who died were struck by a truck or a bus. Those are the vehicles FLYOVER sees.", size=15, colour="grey")
    s.big(LEFT, 5.02, 5, 0.8, "1,800 lives a year", size=50, colour="blue")
    s.say(LEFT, 5.77, 4.9, 0.6, "if trucks and buses drove just 1% slower: 4% of those 45,990 deaths.", size=15, colour="grey")
    x, y, w, h = 6.35, 1.62, 6.3, 3.05
    inner = (0.02, 0.05, 0.96, 0.78)
    data = XyChartData()
    curve = data.add_series("Risk of a fatal crash")
    for v in np.arange(40, 70.1, 1):
        curve.add_data_point(float(v), round(float((v / NOW) ** 4), 3))
    two = data.add_series("Today and after a good fix")
    two.add_data_point(NOW, 1.0)
    two.add_data_point(TARGET, round((TARGET / NOW) ** 4, 3))
    chart = s.chart(XL_CHART_TYPE.XY_SCATTER_LINES, data, x, y, w, h, inner, "Risk and speed", f"The risk of a fatal crash rises with the fourth power of the average speed. From {NOW} to {TARGET} km/h it falls by {LESS}%.")
    s.axis(chart.category_axis, 40, 70, 10)
    s.axis(chart.value_axis, 0, 2.2, 1, labels=False, line=False)
    a, b = chart.plots[0].series
    style_series(a, None, line="ink", width=3, smooth=True)
    style_series(b, XL_MARKER_STYLE.CIRCLE, 13, "orange", edge="paper")
    fill = b.points[1].marker
    fill.style, fill.size = XL_MARKER_STYLE.CIRCLE, 13
    fill.format.fill.solid()
    paint(fill.format.fill.fore_color, "blue")
    paint(fill.format.line.color, "paper")
    px = lambda v: x + w * (inner[0] + inner[2] * (v - 40) / 30)  # noqa: E731
    py = lambda r: y + h * (inner[1] + inner[3] * (2.2 - r) / 2.2)  # noqa: E731
    s.say(px(NOW) + 0.18, py(1.0) - 0.02, 2.0, 0.5, f"*{NOW} km/h* today", "between the houses", size=13, line=0.95)
    s.say(px(TARGET) - 2.15, py((TARGET / NOW) ** 4) - 0.55, 2.0, 0.5, f"*{TARGET} km/h*", f"{LESS}% less risk", size=13, align="r", line=0.95)
    s.say(x + 0.15, y + 0.12, 3.2, 0.3, "risk of a fatal crash", size=13, colour="grey")
    s.say(px(70) - 2.6, y + h * 0.985, 2.6, 0.25, "average speed, km/h", size=12, colour="grey", align="r")
    s.table(6.45, 4.92, (4.95, 1.23), [
        ("Target of the pilot, and how it is measured", ""),
        ("Trucks where a weak fix is replaced, by FLYOVER", "*\u22125 km/h*"),
        ("Risk of a fatal crash there, by the WHO rule", f"*\u2212{LESS}%*"),
        ("Verdicts on kinds of fixes that India already pays for", "*3*"),
    ], height=0.36, size=13, last="r")
    s.say(LEFT + 2.2, 6.62, 8.9, 0.42, "Road Accidents in India 2025, MoRTH. WHO: 1% more speed, about 4% more fatal risk. Fixes can work: IIT Kharagpur measured heavy vehicles 29 to 33% slower on NH-16 after physical measures (June 2026).", size=10, colour="grey")


def pilot(deck):
    s = Slide(deck, "light", "Feasibility and adoption", "A pilot takes 90 days and about \u20b91 lakh",
              "A pilot takes ninety days and about one lakh rupees. In week three we stand at five spots with a speed gun. If satellite and speed gun do not agree, we stop. If they do, we judge past fixes, because those photos already exist, and then help to choose the next one. Nothing is built, nothing is bought for the road, and no number plate or face can be seen.")
    left, right, weeks = LEFT, LEFT + WIDE, 13
    at = lambda week: left + week / weeks * (right - left)  # noqa: E731
    for i in range(weeks):
        s.say(at(i), 1.72, at(1) - at(0), 0.25, f"Week {i + 1}" if i == 0 else str(i + 1), size=12, colour="grey", align="c")
    for a, b, tone, head, text in ((0, 2, "blue", "List the fixes", "One corridor, thirty past fixes with their dates"), (2, 3, "yellow", "Check", ""),
                                   (3, 8, "blue", "Judge the past", "Three kinds of fixes, ten places each. The photos already exist"), (8, 13, "orange", "Fix the next place", "The brief goes to the Task Force, FLYOVER keeps watching")):
        s.box(at(a) + 0.02, 2.05, at(b) - at(a) - 0.04, 0.62, tone, name=head)
        if text:
            s.say(at(a) + 0.15, 2.05, at(b) - at(a) - 0.25, 0.62, f"*{head}*", size=17, colour="FFFFFF", anchor="m")
            s.say(at(a) + 0.15, 2.76, at(b) - at(a) - 0.3, 0.6, text, size=13, colour="grey", line=0.98)
    s.say(at(2), 2.05, at(3) - at(2), 0.62, "*Check*", size=16, colour="14171C", align="c", anchor="m")
    s.line(at(2.5), 2.67, at(2.5), 3.5, "ink", 1.5)
    s.say(at(2) + 0.02, 3.55, 4.5, 0.62, "*Week 3, the stop rule.* One hour with a speed gun at five spots. Satellite and speed gun agree within 5 km/h at four of them, or the pilot ends here.", size=13)
    y = 4.5
    s.say(LEFT, y, 5, 0.35, "Who does what", size=22, font="+mj-lt")
    s.table(LEFT, y + 0.38, (2.65, 3.5), [("Road agency (NHAI, PWD)", "names the corridor and the fixes"), ("One student or engineer", "runs FLYOVER, measures at five spots"), ("Traffic police", "lends the speed gun"), ("District Task Force", "decides on the next fix")], height=0.36, size=14, head=False)
    x = 7.6
    s.say(x, y, 5, 0.35, "What it costs, by our own estimate", size=22, font="+mj-lt")
    s.table(x, y + 0.38, (3.8, 1.23), [("Photos, software, anything on the road", "*\u20b90*"), ("One student for three months", "*\u20b960,000*"), ("Travel to five spots", "*\u20b925,000*"), ("Internet, printing, reserve", "*\u20b915,000*")], height=0.36, size=14, head=False, last="r")
    s.say(LEFT + 2.2, 6.6, 9, 0.42, "Adoption is easy: nobody wears, installs or learns anything new. It answers a question that road agencies must answer anyway, and it works inside the District Highway Safety Task Forces that already exist.", size=12, colour="grey")


def scale(deck):
    s = Slide(deck, "dark", "Scalability", "The next road only needs a line on the map",
              f"The next road needs no new equipment, only another line on the map. We measured {len(ROADS)} stretches in {STATES} states, from Kutch to Assam. All four-lane National Highways of India would be about six days of work for one laptop. In the cloud, one check takes about fifteen seconds. The satellite already photographs all of them, every few days, for free.")
    m = load("map.json")
    size, ox, oy = 5.2, 0.95, 1.65
    k = size / m["height"]

    def land():
        for path in m["land"]:
            points = [tuple(float(v) for v in p.split()) for p in re.findall(r"[ML]([\d. -]+)", path)]
            if len(points) > 8:
                s.outline([(ox + x * k, oy + y * k) for x, y in points], "242A33", "4B525C", 0.75, "India")
    s.group("India", land)

    def highways():
        for path in m["roads"].values():
            points = [tuple(float(v) for v in p.split()) for p in re.findall(r"[ML]([\d. -]+)", path)]
            for (x1, y1), (x2, y2) in zip(points[::3], points[3::3]):
                s.line(ox + x1 * k, oy + y1 * k, ox + x2 * k, oy + y2 * k, "5B6470", 0.75, name="Highway")
    s.group("Main highways", highways)
    for r in ROADS:
        if "part_of" not in r:
            s.dot(ox + r["x"] * k, oy + r["y"] * k, 0.15, "yellow", "14171C", 1, r["name"])
    s.say(3.2, 5.78, 1.75, 1.0, f"*{len(ROADS)} stretches*", f"in {STATES} states,", f"{indian(VEHICLES)} trucks", "and buses", size=13, colour="grey", line=0.98)
    x = 6.75
    for i, (big, head, text) in enumerate((
        ("\u20b90", "of equipment for the next road", "The satellite already photographs every highway, every few days."),
        ("15 s", "for a live check online", "About 9 km of any divided highway in India, from any browser."),
        ("6 days", "of one laptop for all of India", "43,500 km of National Highways with four or more lanes, 3 hours for 1,000 km."),
        ("2018", "is how far it can look back", "The old photos exist for every place, so any fix since 2019 can be judged."),
    )):
        y = 1.78 + i * 1.17
        s.big(x, y, 2.05, 0.85, big, size=46, colour="yellow")
        s.say(x + 2.1, y + 0.04, 3.8, 0.3, f"*{head}*", size=17)
        s.say(x + 2.1, y + 0.36, 3.8, 0.6, text, size=14, colour="grey")
    s.say(x, 6.45, 5.3, 0.3, "It works in any country with divided highways. Length of highways: Year End Review 2025, MoRTH.", size=11, colour="grey")


def team(deck):
    s = Slide(deck, "light", "Team and roadmap", "First comes one hour with a speed gun",
              "We are honest about the limits. It sees big vehicles, on clear mornings. The first step is one hour with a speed gun. What we ask for is one corridor, a list of past fixes with their dates, a speed gun for five mornings, and advice from CoERS on the first verdicts. Thank you.")
    s.say(LEFT, 1.75, 3.4, 0.4, TEAM["name"], size=26, font="+mj-lt")
    s.say(LEFT, 2.2, 3.35, 0.6, TEAM["about"], size=15, colour="grey")
    s.say(LEFT, 2.95, 3.35, 0.3, "*Skills*", size=14)
    s.say(LEFT, 3.22, 3.35, 0.9, TEAM["skills"], size=14, colour="grey")
    s.say(LEFT, 4.12, 3.35, 0.3, "*Who did what*", size=14)
    s.say(LEFT, 4.39, 3.35, 1.2, TEAM["work"], size=14, colour="grey")
    x = 4.75
    steps = (("January 2027", "Speed gun at five spots in India. Correct the method if needed."), ("February, March", "Verdicts on three kinds of past fixes, ten places each."),
             ("April to June", "Hand over to one road agency. A yearly list: this worked, this did not, look here next."), ("After that", "The night eye: radar satellites also see in the dark, through cloud and rain."))
    s.say(x, 1.75, 4, 0.4, "Next steps", size=26, font="+mj-lt")
    s.line(x + 0.09, 2.45, x + 0.09, 5.62, "mid", 2)
    for i, (when, what) in enumerate(steps):
        y = 2.3 + i * 0.95
        s.dot(x + 0.09, y + 0.14, 0.2, ("yellow", "blue", "blue", "orange")[i], "paper", 2)
        s.say(x + 0.38, y, 3.55, 0.28, f"*{when}*", size=15)
        s.say(x + 0.38, y + 0.27, 3.55, 0.7, what, size=13, colour="grey", line=1.0)
    x = 9.25
    s.box(x, 1.68, 3.38, 3.42, "yellow", name="Support needed")
    s.say(x + 0.25, 1.85, 2.9, 0.4, "Support needed", size=26, colour="14171C", font="+mj-lt")
    s.say(x + 0.25, 2.4, 2.9, 2.5, "*One corridor* with a road agency", "*A list of past fixes* with their dates", "*A speed gun* for five mornings", "*Advice from CoERS* on the first verdicts", size=15, colour="14171C", gap=8)
    s.say(LEFT, 6.2, 11.3, 0.62, "*Honest limits.* It sees trucks and buses, hardly any cars and no two-wheelers. It works on clear mornings between 10 and 11. One single kilometre needs 60 to 100 clear photos. A published speed gun survey on NH-16 fits roughly. Our own check comes first.", size=13)
    s.say(9.25, 5.3, 3.38, 0.3, f"*{SITE}*", size=15, colour="blue", link=f"https://{SITE}")
    s.say(9.25, 5.6, 3.38, 0.3, "Try it on any highway in India", size=13, colour="grey")


def main() -> None:
    deck = new_deck()
    for draw in (cover, novelty, how, case, next_fix, stage, impact, pilot, scale, team):
        draw(deck)
    about = deck.core_properties
    about.title, about.author, about.subject = "FLYOVER: truck speeds from free satellite photos", TEAM["name"], "Road Safety Hackathon 2027, theme 1"
    out = ROOT.parent / "FLYOVER-pitch-deck.pptx"
    deck.save(out)
    print(out.name, len(deck.slides), "slides")
    if sys.platform == "win32":
        subprocess.run([sys.executable, str(HERE / "export.py"), str(out), str(out.with_suffix(".pdf")), str(HERE / "slides")], check=True)


if __name__ == "__main__":
    main()
