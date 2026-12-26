"""Set the idea document: FLYOVER-idea.pdf (two pages, A4) and FLYOVER-idea.txt with the same words for a form.

    python docs/idea/make.py

Set like a printed report: real text, drawn figures, all numbers from web/public/data.
"""

from __future__ import annotations

import asyncio
import base64
import json
import re
import sys
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "docs" / "deck"))

import make as deck  # noqa: E402  the same numbers as in the pitch deck
import numpy as np  # noqa: E402

BLUE, ORANGE, INK, GREY, LINE = "#1f6feb", "#f2641a", "#14171c", "#4b525c", "#c9ced5"
five, none = deck.slowed(5), deck.slowed(0)
case, homes, who = deck.CASE, deck.HOMES, deck.WHO
gate = [r for edge, r in zip(deck.PROOF["toll"]["edges"], deck.PROOF["toll"]["rate"]) if -300 <= edge < 300]
fewer = round((1 - sum(gate) / len(gate) / deck.PROOF["toll"]["open"]) * 100)
planted = deck.PROOF["planted"]
off = max(abs(a - b) for a, b in zip(planted["true"], planted["corrected"]))
SITE = deck.SITE

EVIDENCE = [
    ("All traffic in photos of 6 Indian roads, slowed by 5 km/h", f"FLYOVER measured {five['measured']:.1f} km/h"),
    (f"Trucks and buses at {deck.PROOF['sensors']['trucks']['stations']} road sensors in Finland", f"{who['satellite']:.0f} km/h, the sensors say {who['sensor']:.0f}"),
    (f"IIT Kharagpur\u2019s speed gun on NH-16: 85 of 100 trucks below {deck.GUN['gun']:.0f} km/h", f"FLYOVER: {deck.GUN['fast']:.0f} km/h ({deck.GUN['low']:.0f} to {deck.GUN['high']:.0f})"),
    ("Pretend fixes on random days, when nothing had changed", f"{none['slower'] + none['faster']} false alarm in {none['tries']} tries"),
    (f"{deck.indian(sum(planted['planted']))} artificial trucks with known speeds", f"averages right within {off:.1f} km/h"),
    (f"300 m around {deck.PROOF['toll']['gates']} Indian toll gates", f"{fewer}% fewer fast trucks"),
    (f"Cameras, Mumbai\u2013Pune Expressway, {deck.indian(deck.SEEN)} trucks and buses on {case['km']:.0f} km", f"not slower: {deck.signed(case['low'])} to {deck.signed(case['high'])} km/h"),
    (f"Cameras, Bengaluru\u2013Mysuru Expressway, {deck.indian(deck.SEEN_TOO)} trucks and buses on {deck.SECOND['km']:.0f} km", f"no change: {deck.signed(deck.SECOND['low'])} to {deck.signed(deck.SECOND['high'])} km/h"),
    (f"{homes['villages']} villages on {homes['roads']} National Highways", f"{deck.INSIDE:.0f} km/h at the houses, {deck.OUTSIDE:.0f} outside"),
]

POINTS: list[tuple[str, list]] = [
    ("Theme", ["Theme 1: Safer Speeds on Rural Roads and Highways."]),
    ("Problem definition", [
        "Speeding was linked to 1,30,134 road deaths in India in 2025, 70% of all. India spends crores on cameras, bar markings and signs, but speeds are rarely measured before and after. So nobody can say which fix works.",
        "And a place officially becomes a black spot only after 5 serious crashes or 10 deaths in three years. Speed can be seen long before that."]),
    ("Road users and place", [
        "Two-wheeler riders (88,070 deaths in 2025) and people on foot (37,681) make up 68% of all road deaths. 72% of the deaths happen in rural areas, where many highways run through villages. Trucks and buses are the striking vehicle in one of four deaths.",
        f"FLYOVER works on any highway in India with separate carriageways. We have measured {len(deck.ROADS)} stretches in {deck.STATES} states, from Kutch to Assam."]),
    ("Proposed solution", [
        "FLYOVER reads the speed of trucks and buses from free satellite photos, old and new. The Sentinel-2 satellite takes its blue, green and red photo about half a second apart. A parked truck looks normal. A moving truck leaves three coloured dots, and the gap between them is its speed.",
        [("Did the fix work?", "Pick a road and the day of the fix. The answer is \u201cslower\u201d, \u201cfaster\u201d, \u201cno clear change\u201d or \u201ccannot tell yet\u201d, measured six ways."),
         ("Where should the next fix go?", "Every kilometre gets its own speed. For the fastest one beside houses, one click makes a page for the District Highway Safety Task Force."),
         ("Which kind of fix works?", "Put in a list of places and dates, and FLYOVER gives one answer for all that got the same fix.")],
        f"It runs today: open {SITE}, type a highway, and about 15 seconds later the speeds are there. No AI model was trained. It is physics and statistics, and every step can be checked."]),
    ("Novelty", [
        "Speed guns and cameras measure from the day they stand there. FLYOVER can go back to 2018, to the time before the fix. We found nobody else who judges past road-safety fixes in this way.",
        "It also knows what it misses. A slow, faint truck looks almost parked. So FLYOVER works out for every truck from which speed on it can be seen, and puts the missed ones back in, as astronomers do with faint stars. Only then do averages and changes come out right.",
        "That moving trucks leave coloured dots was known (Fisser and others 2022, HeiGIT 2026). New are the use on Indian highways, the correction for missed trucks, verdicts on past fixes, and one answer for many places."]),
    ("Road safety impact", [
        f"Target of a pilot: verdicts on three kinds of fixes within one dry season, and trucks at least 5 km/h slower where a weak fix is replaced by one that works. By the rule the World Health Organization uses, 1% less speed means about 4% less risk of a fatal crash. From {deck.NOW} km/h, today\u2019s average between the houses, to {deck.TARGET} that is about {deck.LESS}% less.",
        "If all trucks and buses drove just 1% slower, about 1,800 fewer people would die each year (4% of the 45,990 deaths in which they strike). We measure with FLYOVER before and after in the same months, check with a speed gun at five spots, and later with police crash records.",
        "Fixes can work: IIT Kharagpur measured heavy vehicles 29 to 33% slower on NH-16 after physical measures."]),
    ("Evidence", [
        "TABLE",
        "Limits: it sees trucks and buses, hardly any cars, on clear mornings only. One single kilometre needs 60 to 100 photos. Our own check with a speed gun in India is still missing, so that is step one of the pilot."]),
    ("Feasibility", [
        "A road agency such as NHAI or a state PWD can run it, or IIT Madras for them. Task Forces act on the pages. Nothing is bought or built on the road, nobody has to wear or install anything, and no number plate or face can be seen.",
        "The photos are free and an ordinary laptop is enough. All 43,500 km of National Highways with four or more lanes are about six days of work for one laptop.",
        "A 90-day pilot on one corridor costs about \u20b91 lakh by our estimate: one student \u20b960,000, travel to five spots \u20b925,000, internet, printing and reserve \u20b915,000. If satellite and speed gun do not agree within 5 km/h at four of the five spots, the pilot stops after three weeks."]),
]
SOURCES = ("Road Accidents in India 2025, MoRTH. Year End Review 2025, MoRTH. Road traffic injuries, WHO. NH-16: IIT Kharagpur and Road Safety Network, June 2026. Speed gun near Debra: Kumar and Maitra, 2024, doi.org/10.11175/easts.15.271. Photos: modified Copernicus Sentinel data 2018 to 2026. "
           "Sensors: Fintraffic / digitraffic.fi, CC BY 4.0. Roads: OpenStreetMap contributors. AI coding tools helped to write the code and the texts.")


# ---------------------------------------------------------------- figures


def picture(path: Path) -> str:
    return "data:image/jpeg;base64," + base64.b64encode(path.read_bytes()).decode()


def truck() -> str:
    """The real truck of the deck, pixel by pixel, with the time of each photo."""
    data = json.loads((ROOT / "docs" / "deck" / "truck.json").read_text())
    grid, top, left, n = data["pixels"], 4, 3, 11  # only the middle rows
    cells = "".join(f'<rect x="{c - left}" y="{r - top}" width="1.02" height="1.02" fill="rgb({",".join(map(str, grid[r][c]))})"/>' for r in range(top, top + n) for c in range(left, 19))
    labels = "".join(f'<path d="M{column - left + 1.2} {row - top + 0.5}L{16.6} {y}H17.4" stroke="{tone}" stroke-width=".12" fill="none"/><text x="17.8" y="{y + 0.05}" class="b">{name}</text><text x="17.8" y="{y + 1.15}" class="g">{when}</text>'
                     for (row, column), y, tone, name, when in zip(data["dots"], (2.6, 5.5, 8.4), (BLUE, "#2fa84f", "#e03a2f"), ("Blue photo", "Green photo", "Red photo"), ("0 s", "0.53 s later", "1.01 s later")))
    return f'<svg viewBox="0 0 24.6 {n}" class="truck"><g shape-rendering="crispEdges">{cells}</g>{labels}</svg>'


def timeline() -> str:
    at = lambda year: 27 + (year - 2018) / 9 * 151  # noqa: E731
    fix = at(2024.55)
    ticks = "".join(f'<path d="M{at(int(s["time"][:4]) + (int(s["time"][5:7]) - 1 + int(s["time"][8:10]) / 31) / 12):.2f} 22.2v2.2" stroke="{BLUE if s["time"][:10] < deck.CAMERA["change"]["date"] else ORANGE}" stroke-width=".28"/>' for s in deck.CAMERA["scenes"])
    years = "".join(f'<text x="{at(y):.1f}" y="28.4" class="g">{y}</text>' for y in range(2018, 2027))
    return f'''<svg viewBox="0 0 178 29" class="wide"><text x="0" y="9.6" class="t">Speed gun, camera</text><rect x="27" y="5.4" width="{fix - 27.4:.1f}" height="6.4" fill="none" stroke="{LINE}" stroke-width=".3" stroke-dasharray="1.2 .9"/><text x="{(27 + fix) / 2:.1f}" y="9.7" class="t m" fill="{GREY}">no speeds from before</text>
<rect x="{fix + 0.4:.1f}" y="5.4" width="{178 - fix - 0.4:.1f}" height="6.4" fill="{ORANGE}"/><text x="{(fix + 178) / 2:.1f}" y="9.7" class="t m w">after</text>
<text x="0" y="18.6" class="t s">FLYOVER</text><rect x="27" y="13.6" width="{fix - 27.4:.1f}" height="7.6" fill="{BLUE}"/><text x="29" y="18.6" class="t w">before, back to 2018</text><rect x="{fix + 0.4:.1f}" y="13.6" width="{178 - fix - 0.4:.1f}" height="7.6" fill="{ORANGE}"/><text x="{(fix + 178) / 2:.1f}" y="18.6" class="t m w">after</text>
{ticks}<path d="M{fix:.1f} 3.6V24.4" stroke="{INK}" stroke-width=".5"/><text x="{fix:.1f}" y="2.6" class="t m">speed cameras on the Mumbai\u2013Pune Expressway, July 2024</text><text x="0" y="24.2" class="g">one line, one photo</text>{years}</svg>'''


def seasons() -> str:
    """Every truck on the expressway, before and after the cameras."""
    W, H, L, B = 85.0, 60.0, 7.0, 5.0
    x = lambda v: L + (W - L) * v / 4  # noqa: E731
    y = lambda v: 3 + (H - B - 3) * (100 - v) / 66  # noqa: E731
    out = [f'<path d="M{L} {y(v):.2f}H{W}" stroke="#e6e9ed" stroke-width=".2"/><text x="{L - 1}" y="{y(v) + 0.9:.2f}" class="g e">{v}</text>' for v in (40, 60, 80, 100)]
    for k, p in enumerate(deck.CAMERA["periods"]):
        rows = [(v, w) for road in deck.PARTS for q in road["periods"] if q["label"] == p["label"]
                for v, d, w in zip(road["vehicles"]["speed"], road["vehicles"]["day"], road["vehicles"]["stands"]) if q["start"] <= road["scenes"][d]["time"][:10] <= q["end"]]
        real, missed = deck.swarm(*np.array(rows).T, 0.96, 0.0225)
        tone = BLUE if k < 2 else ORANGE
        for dots, alpha in ((missed, 0.28), (real, 1)):
            out.append(f'<path d="{"".join(f"M{x(k + 0.5 + dx):.2f} {y(v):.2f}h0" for dx, v in dots)}" stroke="{tone}" stroke-opacity="{alpha}" stroke-width=".42" stroke-linecap="round"/>')
        out.append(f'<text x="{x(k + 0.5):.1f}" y="{H - 1.2}" class="g m">{p["label"]}</text>')
    for a, b, v in ((0.04, 1.96, case["before"]), (2.04, 3.96, case["after"])):
        out.append(f'<path d="M{x(a):.1f} {y(v):.2f}H{x(b):.1f}" stroke="{INK}" stroke-width=".6"/><rect x="{x((a + b) / 2) - 6:.1f}" y="{y(v) - 2.1:.2f}" width="12" height="4.2" rx=".8" fill="{INK}"/><text x="{x((a + b) / 2):.1f}" y="{y(v) + 1:.2f}" class="t m w">{v:.0f} km/h</text>')
    out.append(f'<path d="M{x(2):.1f} 2V{H - B}" stroke="{INK}" stroke-width=".3" stroke-dasharray="1 .8"/>')
    return f'<svg viewBox="0 0 {W} {H}" class="wide">{"".join(out)}</svg>'


def risk() -> str:
    W, H = 85.0, 36.0
    x = lambda v: 2 + (v - 40) / 30 * (W - 4)  # noqa: E731
    y = lambda r: H - 5 - r / 2.2 * (H - 7)  # noqa: E731
    r = lambda v: (v / deck.NOW) ** 4  # noqa: E731
    curve = "L".join(f"{x(v):.2f} {y(r(v)):.2f}" for v in np.arange(40, 70.1, 0.5))
    a, b = deck.NOW, deck.TARGET
    return (f'<svg viewBox="0 0 {W} {H}" class="wide"><path d="M2 {H - 5}H{W - 2}" stroke="{LINE}" stroke-width=".3"/>' + "".join(f'<text x="{x(v):.1f}" y="{H - 1.4}" class="g m">{v}</text>' for v in (45, 50, 55, 60, 65))
            + f'<text x="{W - 2}" y="{H - 1.4}" class="g e">km/h</text><text x="2" y="3" class="g">risk of a fatal crash</text><path d="M{curve}" fill="none" stroke="{INK}" stroke-width=".7"/>'
            f'<circle cx="{x(a):.1f}" cy="{y(1):.1f}" r="1.2" fill="{ORANGE}"/><circle cx="{x(b):.1f}" cy="{y(r(b)):.1f}" r="1.2" fill="{BLUE}"/>'
            f'<text x="{x(a) + 2.2:.1f}" y="{y(1) + 2.6:.1f}" class="t">{a} km/h today</text><text x="{x(b) - 1.6:.1f}" y="{y(r(b)) - 2.2:.1f}" class="t e">{b} km/h, {deck.LESS}% less risk</text></svg>')


def square() -> str:
    """The address of the website as a square code for phones."""
    import segno

    rows = [list(r) for r in segno.make(f"https://{SITE}", error="m").matrix]
    return f'<svg viewBox="0 0 {len(rows)} {len(rows)}" shape-rendering="crispEdges">' + "".join(f'<rect x="{c}" y="{r}" width="1" height="1" fill="{INK}"/>' for r, row in enumerate(rows) for c, dark in enumerate(row) if dark) + "</svg>"


def cover() -> str:
    marks = json.loads((ROOT / "docs" / "deck" / "cover.json").read_text())["trucks"]
    out = []
    for i, m in enumerate(marks):
        x, y, up = m["x"] / 1920 * 210, m["y"] / 1920 * 210, m["up"]
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.1" fill="none" stroke="#fff" stroke-width=".3"/><path d="M{x:.1f} {y + (-1.1 if up else 1.1):.1f}v{-3.4 if up else 3.4}" stroke="#fff" stroke-width=".25"/><text x="{x:.1f}" y="{y + (-5.2 if up else 7):.1f}" class="t m w">{m["speed"]}{" km/h" if i == 0 else ""}</text>')
    return "".join(out)


# ---------------------------------------------------------------- pages


CSS = """
@page { size: A4; margin: 0 }
* { box-sizing: border-box; margin: 0 }
html { -webkit-print-color-adjust: exact }
body { font: 400 9.25pt/1.36 Bahnschrift, 'DIN Alternate', sans-serif; color: #14171c; font-variant-numeric: lining-nums }
.page { position: relative; width: 210mm; height: 297mm; padding: 0 16mm; overflow: hidden; break-after: page }
.page:last-child { break-after: auto }
h1, h2, .t.s { font-family: Bahnschrift, 'DIN Alternate', sans-serif; font-weight: 600; font-stretch: 75% }
header { position: relative; margin: 0 -16mm; height: 77mm; background-size: 210mm auto; background-position: 0 -22mm; color: #fff; overflow: hidden }
header svg { position: absolute; left: 0; top: -22mm; width: 210mm; height: 118.1mm }
header .shade { position: absolute; inset: 0; background: linear-gradient(#0000 34%, #0d1014e8 82%) }
header .words { position: absolute; left: 16mm; right: 16mm; bottom: 7mm }
header h1 { font-size: 31pt; line-height: 1.02; letter-spacing: -.1pt }
header p { font-size: 10.6pt; margin-top: 2mm; max-width: 132mm }
header .by { position: absolute; right: 0; bottom: 0; text-align: right; font-size: 8.6pt; line-height: 1.35; margin: 0 }
.cols { display: grid; grid-template-columns: 1fr 1fr; gap: 0 8mm }
section { padding-left: 10.5mm; position: relative; margin-top: 5.2mm }
h2 { font-size: 15.5pt; line-height: 1.05; margin-bottom: 1.5mm }
section p + p, section ul + p, section p + ul, section figure + p { margin-top: 1.7mm }
section figure + ul, section figure + p { margin-top: 2.8mm }
.try { position: absolute; right: 16mm; bottom: 14mm; width: 74.5mm; background: #ffc20e; padding: 4.5mm; display: flex; gap: 4.5mm; align-items: center }
.try svg { width: 24mm; flex: none } .try h2 { margin: 0 0 1mm } .try p { font-size: 8.8pt; line-height: 1.3 }
.stone { position: absolute; left: 0; top: -.3mm; width: 7mm; height: 9.2mm }
ul { list-style: none; padding: 0 }
li + li { margin-top: 1.2mm }
b { font-weight: 700 }
figure { margin-top: 2.4mm }
figcaption { font-size: 7.6pt; line-height: 1.3; color: #4b525c; margin-top: 1.2mm }
svg { display: block; overflow: visible }
.wide { width: 100% }
.truck { width: 100% }
svg text { font-family: Bahnschrift, sans-serif; fill: #14171c }
.truck text { font-size: 1.05px } .truck .b { font-weight: 700 } .truck .g { fill: #4b525c; font-size: .9px }
.wide text { font-size: 2.75px } .wide .g { fill: #4b525c; font-size: 2.45px } .m { text-anchor: middle } .e { text-anchor: end } svg text.w { fill: #fff } .wide .s { font-size: 4.6px }
header .t { font-size: 3px; font-weight: 700 }
table { width: 100%; border-collapse: collapse; font-size: 8.9pt; line-height: 1.25 }
td { padding: 1.15mm 0; border-top: .2mm solid #c9ced5; vertical-align: top }
tr:first-child td { border-top: 0 }
td:last-child { text-align: right; font-weight: 700; padding-left: 3mm; width: 41% }
.sources { position: absolute; left: 16mm; right: 16mm; bottom: 9mm; font-size: 7.1pt; line-height: 1.35; color: #4b525c; border-top: .2mm solid #c9ced5; padding-top: 1.6mm }
a { color: #1f6feb; text-decoration: none }
"""


def stone(n: int) -> str:
    return (f'<svg class="stone" viewBox="0 0 7 9.2"><path d="M.15 3.3V1.7A1.55 1.55 0 0 1 1.7.15h3.6A1.55 1.55 0 0 1 6.85 1.7v1.6z" fill="#ffc20e" stroke="{INK}" stroke-width=".25"/><rect x=".15" y="3.3" width="6.7" height="5.75" fill="#fff" stroke="{INK}" stroke-width=".25"/>'
            f'<text x="3.5" y="7.9" text-anchor="middle" style="font-size:4.9px;font-weight:600;font-stretch:75%">{n}</text></svg>')


def text(words: str) -> str:
    return escape(words, quote=False).replace(SITE, f'<a href="https://{SITE}">{SITE}</a>')


def section(n: int, extra: dict[int, str] | None = None) -> str:
    head, parts = POINTS[n - 1]
    out = [f"<section>{stone(n)}<h2>{head}</h2>"]
    for i, part in enumerate(parts):
        if part == "TABLE":
            out.append("<table>" + "".join(f"<tr><td>{text(a)}</td><td>{text(b)}</td></tr>" for a, b in EVIDENCE) + "</table>")
        elif isinstance(part, list):
            out.append("<ul>" + "".join(f"<li><b>{text(a)}</b> {text(b)}</li>" for a, b in part) + "</ul>")
        else:
            out.append(f"<p>{text(part)}</p>")
        out.append((extra or {}).get(i, ""))
    return "".join(out) + "</section>"


def figure(drawing: str, words: str) -> str:
    return f"<figure>{drawing}<figcaption>{words}</figcaption></figure>"


def html() -> str:
    team = deck.TEAM
    photo = picture(ROOT / "docs" / "deck" / "cover-plain.jpg")
    first = f'''<div class="page"><header style="background-image:url({photo})"><svg viewBox="0 0 210 118.1">{cover()}</svg><div class="shade"></div><div class="words"><h1>India has thousands of flyovers.<br>This one is 786 km up</h1>
<p>FLYOVER reads truck speeds from free satellite photos, old and new, and shows whether a road-safety fix worked.</p><p class="by"><b>{escape(team["name"])}</b><br>{escape(team["about"]).replace(", ", "<br>")}<br>Road Safety Hackathon 2027</p></div></header>
<div class="cols"><div>{section(1)}{section(2)}{section(3)}{section(5)}</div><div>{section(4, {0: figure(truck(), "A real truck on NH-52 near Solapur, 30 May 2024. One square is 10 m of ground. Blue to red: 20 m in one second, 72 km/h.")})}</div></div>
<div class="try">{square()}<div><h2>Try it now</h2><p><b>{SITE}</b></p><p style="margin-top:1mm">Any divided highway in India, in about 15 seconds.</p></div></div></div>'''
    second = f'''<div class="page" style="padding-top:12mm">{figure(timeline(), "Point 5 in one picture. Speed guns and cameras measure from the day they stand there. The satellite photographed the road long before.")}
<div class="cols" style="margin-top:1mm"><div>{section(6, {0: figure(risk(), "The risk of a fatal crash rises with the fourth power of the average speed.")})}{section(8)}</div>
<div>{section(7, {0: figure(seasons(), f"The Mumbai\u2013Pune Expressway in four seasons, October to May. Every dot is one of {deck.indian(deck.SEEN)} trucks and buses. Pale dots: slow trucks too faint to see, worked out. Deaths there did fall, from 82 to 61 (January to November, 2024 to 2025), so the cameras may help in other ways.")})}</div></div>
<div class="sources">{escape(SOURCES)}</div></div>'''
    return f'<!doctype html><html lang="en-IN"><meta charset="utf-8"><title>FLYOVER: the idea in eight points</title><style>{CSS}</style>{first}{second}</html>'


def plain() -> str:
    out = ["FLYOVER", "India has thousands of flyovers. This one is 786 km up.", ""]
    for n, (head, parts) in enumerate(POINTS, start=1):
        out.append(f"{n}. {head.upper()}")
        for part in parts:
            if part == "TABLE":
                out += [f"- {a}: {b}" for a, b in EVIDENCE]
            elif isinstance(part, list):
                out += [f"- {a} {b}" for a, b in part]
            else:
                out.append(part)
        out.append("")
    return "\n".join(out) + f"Sources: {SOURCES}\n"


async def main() -> None:
    from playwright.async_api import async_playwright

    page_file = HERE / "idea.html"
    page_file.write_text(html(), encoding="utf-8")
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 794, "height": 1123})
        await page.goto(page_file.as_uri())
        await page.evaluate("document.fonts.ready")
        # How much room is left above the bottom of each page, in millimetres
        room = await page.evaluate("""[...document.querySelectorAll('.page')].map((p) => { const b = p.getBoundingClientRect(), s = p.querySelector('.sources');
          const low = Math.max(...[...p.querySelectorAll('section, figure')].map((e) => e.getBoundingClientRect().bottom)); return Math.round(((s ? s.getBoundingClientRect().top : b.bottom) - low) / 3.7795); })""")
        print("room left on each page, mm:", room)
        await page.pdf(path=ROOT.parent / "FLYOVER-idea.pdf", prefer_css_page_size=True, print_background=True)
        await browser.close()
    page_file.unlink()
    (ROOT.parent / "FLYOVER-idea.txt").write_text(plain(), encoding="utf-8")
    print("words:", len(re.findall(r"\w+", plain())))


if __name__ == "__main__":
    asyncio.run(main())
