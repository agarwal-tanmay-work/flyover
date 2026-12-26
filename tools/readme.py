"""Write the measured numbers into README.md and docs/METHOD.md, so that text and results never drift apart.

    python tools/readme.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "web" / "public" / "data"


def load(name: str):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def sign(v: float) -> str:
    return "0.0" if abs(v) < 0.05 else f"{'+' if v > 0 else '\u2212'}{abs(v):.1f}"


def between(text: str, name: str, new: str) -> str:
    start, end = f"<!-- {name}:start -->", f"<!-- {name}:end -->"
    a, b = text.index(start) + len(start), text.index(end)
    return f"{text[:a]}\n{new}\n{text[b:]}"


def results() -> str:
    rows, proof, homes = load("roads.json"), load("proof.json"), load("villages.json")
    camera, second = load("roads/mumbai-pune.json"), load("cases.json")["bengaluru-mysuru"]
    cases, parts = camera["settled"], camera["settled"]["places"]
    s, t, old, way = proof["sensors"], proof["toll"], proof["old_photos"]["corrected"], proof["direction"]
    gate = [r for edge, r in zip(t["edges"], t["rate"]) if -300 <= edge < 300]
    west = next(r for r in way["expressway"] if r["predicted"] < 0)
    east = next(r for r in way["expressway"] if r["predicted"] > 0)
    changes = [w["change"] for w in camera["settled"]["ways"]]
    second_changes = [w["change"] for w in second["ways"]]
    planted, gun = proof["planted"], proof["speed_gun"]
    word = {"no change": "No clear change.", "slower": "Slower.", "faster": "Faster.", "cannot tell yet": "Cannot tell yet."}
    inside, outside = homes["between_houses"], homes["open_road"]
    right, wrong = len(camera["vehicles"]["km"]), len(camera["mistakes"]["km"])
    return f"""### How well it measures

| Test | Result | Do it again |
|---|---|---|
| {s['trucks']['passed']} trucks that passed {s['trucks']['stations']} Finnish motorway sensors during a flyover | {s['trucks']['found']} found one by one. Luck alone would give {s['trucks']['luck']} | `python -m flyover validate` |
| Average speed of trucks and buses on the same mornings | satellite {s['who']['satellite']:.1f} km/h, road sensors {s['who']['sensor']:.1f} | same |
| What the finds really are, by the sensors | {s['who']['trucks']['trucks'] * 100:.0f}% trucks and buses, {s['who']['trucks']['vans'] * 100:.0f}% vans, {s['who']['trucks']['cars'] * 100:.0f}% cars, {s['who']['trucks']['unknown'] * 100:.0f}% not matched | same |
| Published speed gun survey of IIT Kharagpur on 5 km of NH-16 near Debra: the speed that 85 of 100 trucks stay below | speed gun {gun['debra']['gun']:.0f} km/h, satellite {gun['debra']['fast']:.0f} (likely {gun['debra']['low']:.0f} to {gun['debra']['high']:.0f}). Other year, and buses are counted too | `python tools/speed_gun.py` |
| Published laser speed gun survey of CRRI between Delhi and Karnal, {gun['karnal']['year']}, average speeds | loaded trucks {gun['karnal']['loaded']:.0f}, empty trucks {gun['karnal']['empty']:.0f}, buses {gun['karnal']['buses']:.0f} km/h. Satellite today, all together: {gun['karnal']['average']:.0f} | same |
| All real traffic in photos of 6 Indian roads made slower by 3, 5 and 8 km/h | measured {', '.join(f"{slowed(by):.1f}" for by in (3, 5, 8))} km/h | `python -m flyover brakes mumbai-pune` |
| Pretend fixes on random days, when nothing had changed | {said(0, 'slower') + said(0, 'faster')} false alarm in {said(0, 'tries')} tries | same |
| A real slow-down of 5 km/h | wrongly called "no change" in {said(5, 'same')} of {said(5, 'tries')} tries, never "faster" | same |
| Speed of one single truck, against the sensor | off by {s['trucks']['miss']:.1f} km/h on average, {sign(s['trucks']['bias'])} km/h overall | same |
| Average speed of all traffic on {s['busy']['count']} busy roads, satellite against sensor | off by {s['busy']['miss']:.1f} km/h | same |
| {sum(planted['planted']):,} vehicles of known speed planted in real Indian photos | averages from {planted['true'][0]:.0f} to {planted['true'][-1]:.0f} km/h come back within {max(abs(a - b) for a, b in zip(planted['true'], planted['corrected'])):.1f} km/h | `python -m flyover plant` |
| Which way traffic seems to move, predicted from the satellite's design before looking at the traffic | right at {way['right']} of {way['checks']} places, and the last had too few vehicles. On the Mumbai\u2013Pune Expressway {west['backwards']} of {west['backwards'] + west['forwards']} finds seem to drive backwards on one side of the sensor border, and {east['forwards']} of {east['backwards'] + east['forwards']} forwards on the other, just as predicted | `python tools/direction.py --again` |
| Do old photos work? One busy highway, {old['old']['photos'] + old['new']['photos']} photos from 2018 to 2026 | {old['old']['per_photo']:.1f} trucks and buses per photo from 2018 to 2020, {old['new']['per_photo']:.1f} in newer ones. Average {old['old']['average']:.0f} and {old['new']['average']:.0f} km/h | `python tools/old_photos.py` |
| {t['gates']} Indian toll gates | {round((1 - sum(gate) / len(gate) / t['open']) * 100)}% fewer fast vehicles within 300 m of the gate, as it should be | `python tools/build_proof.py` |
| Wrong way on the Mumbai\u2013Pune Expressway | {wrong} of {right + wrong:,} finds | `python -m flyover road mumbai-pune` |
| Three satellites on the same roads | agree within {max(abs(r['difference']) for r in proof['satellites']):.1f} km/h | `python tools/exams.py satellites` |

### What it found in India

| Question | Answer |
|---|---|
| Did the speed cameras on the Mumbai\u2013Pune Expressway (July 2024) slow trucks and buses? | **{"No, they did not get slower." if cases["low"] > 0 else word[cases["answer"]]}** {sum(p['vehicles_before'] + p['vehicles_after'] for p in parts):,} vehicles on {cases['km']:.0f} km in {len(parts)} parts. Six ways of measuring gave {sign(min(changes))} to {sign(max(changes))} km/h, likely range {sign(cases['low'])} to {sign(cases['high'])} |
| Did the speed cameras on the Bengaluru\u2013Mysuru Expressway (July 2024) slow trucks and buses? | **{word[second['answer']]}** {sum(p['vehicles_before'] + p['vehicles_after'] for p in second['places']):,} vehicles on {second['km']:.0f} km in {len(second['places'])} parts. Six ways gave {sign(min(second_changes))} to {sign(max(second_changes))} km/h, likely range {sign(second['low'])} to {sign(second['high'])} |
| Did the ban of two-wheelers on the same expressway (August 2023) change truck speeds? | **Cannot tell yet.** The road had just opened, so there are only 15 clear days from before. FLYOVER gives no verdict |
| Do trucks slow down between the houses? | {homes['villages']} villages on {homes['roads']} National Highways: {inside['average']:.0f} km/h ({inside['low']:.0f} to {inside['high']:.0f}) between the houses, {outside['average']:.0f} ({outside['low']:.0f} to {outside['high']:.0f}) on open road. About {round((1 - homes['ratio']) * 100)}% fewer vehicles were found there, so some do slow down |
| How fast do trucks and buses drive? | {min(r['average'] for r in rows):.0f} to {max(r['average'] for r in rows):.0f} km/h on {len(rows)} stretches in {len({r['state'] for r in rows})} states, {sum(r['count'] for r in rows):,} vehicles |"""


def ways() -> str:
    """Both camera verdicts, each of the six answers."""
    cases = [("Mumbai\u2013Pune", load("roads/mumbai-pune.json")["settled"]), ("Bengaluru\u2013Mysuru", load("cases.json")["bengaluru-mysuru"])]
    out = []
    for name, case in cases:
        out += [f"**{name} Expressway**, cameras since July 2024. Average before {case['before']:.0f} km/h, after {case['after']:.0f} km/h.\n",
                "| Way of measuring | Change | Likely range | Answer |", "|---|---|---|---|"]
        out += [f"| {w['way'].capitalize()} | {sign(w['change'])} km/h | {sign(w['low'])} to {sign(w['high'])} | {w['answer']} |" for w in case["ways"]]
        out += [f"| **Together** | **{sign(case['change'])} km/h** | **{sign(case['low'])} to {sign(case['high'])}** | **{'not slower' if case['low'] > 0 else case['answer']}** |", ""]
    return "\n".join(out).rstrip()


def stretches() -> str:
    rows = ["| Name in the commands | Stretch | Road | State | Average, km/h | Likely range | Vehicles | Clear days | Photos |", "|---|---|---|---|---|---|---|---|---|"]
    rows += [f"| `{r['id']}` | {r['name']} | {r['ref']} | {r['state']} | {r['average']:.0f} | {r['low']:.0f} to {r['high']:.0f} | {r['count']:,} | {r['days']} | {r['first'][:4]} to {r['last'][:4]} |" for r in load("roads.json")]
    return "\n".join(rows)


def fails() -> str:
    s = load("proof.json")["sensors"]
    return (f"- **Slow town roads.** On {s['slow_roads']['stations']} slower Finnish roads it found only {s['slow_roads']['found']} of {s['slow_roads']['passed']} trucks.\n"
            f"- **Quiet roads.** With little traffic the average was off by {s['quiet']['miss']:.1f} km/h, once by {s['all_checks']['worst']:.0f}. The tool marks these as \"too little traffic\".")


def team() -> str:
    t = json.loads((ROOT / "docs" / "deck" / "team.json").read_text(encoding="utf-8"))
    return f"**{t['name']}**, {t['about']}\n\n- Who built what: {t['work']}\n- Skills: {t['skills']}"


def said(by: float, what: str) -> int:
    return sum(r[what] for r in load("proof.json")["brakes"] if r["slowed"] == by)


def slowed(by: float) -> float:
    rows = [r for r in load("proof.json")["brakes"] if r["slowed"] == by]
    return -sum(r["measured"] for r in rows) / len(rows)


def brake_table() -> str:
    rows = ["| All traffic slower by | Measured, average of 6 roads | Said \"slower\" | Said \"no change\" | Said \"faster\" | Said \"cannot tell yet\" |", "|---|---|---|---|---|---|"]
    for by in (0, 3, 5, 8):
        n = said(by, "tries")
        rows.append(f"| {by} km/h | {abs(slowed(by)):.1f} km/h | {said(by, 'slower')} of {n} | {said(by, 'same')} | {said(by, 'faster')} | {n - said(by, 'slower') - said(by, 'same') - said(by, 'faster')} |")
    return "\n".join(rows)


def sensor_table() -> str:
    w = load("proof.json")["sensors"]["who"]
    return f"| Satellite | Road sensors |\n|---|---|\n| {w['satellite']:.1f} km/h | {w['sensor']:.1f} km/h |"


def satellite_table() -> str:
    rows = ["| Compared | Roads | Vehicles | Difference | Likely range |", "|---|---|---|---|---|"]
    rows += [f"| {r['one']} against {r['other']} | {r['roads']} | {r['vehicles']:,} | {sign(r['difference'])} km/h | {sign(r['low'])} to {sign(r['high'])} |" for r in load("proof.json")["satellites"]]
    return "\n".join(rows)


def slow_table() -> str:
    p = load("proof.json")["planted"]
    line = lambda name, values: f"| {name} | " + " | ".join(values) + " |"  # noqa: E731
    return "\n".join([line("True average", [f"{v:.1f}" for v in p["true"]]), "|" + "---|" * (len(p["true"]) + 1), line("Plain average of the finds", [f"{v:.1f}" for v in p["plain"]]),
                      line("FLYOVER", [f"{v:.1f}" for v in p["corrected"]]), line("Share found", [f"{f / n * 100:.0f}%" for f, n in zip(p["found"], p["planted"])])])


def main() -> None:
    readme, method = ROOT / "README.md", ROOT / "docs" / "METHOD.md"
    text = readme.read_text(encoding="utf-8")
    for name, new in (("results", results()), ("ways", ways()), ("roads", stretches()), ("fails", fails()), ("team", team())):
        text = between(text, name, new)
    readme.write_text(text, encoding="utf-8")
    text = method.read_text(encoding="utf-8")
    for name, new in (("slow", slow_table()), ("brakes", brake_table()), ("sensors", sensor_table()), ("satellites", satellite_table())):
        text = between(text, name, new)
    method.write_text(text, encoding="utf-8")
    left = re.findall(r"\{[a-z_\[\]'\"]+\}", readme.read_text(encoding="utf-8"))
    print("numbers written", left or "")


if __name__ == "__main__":
    main()
