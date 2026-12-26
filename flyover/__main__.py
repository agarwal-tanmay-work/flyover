"""Command line: python -m flyover <command>"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import threading
import webbrowser


def serve(args) -> None:
    import uvicorn

    address = f"http://localhost:{args.port}"
    print(f"FLYOVER is running: open {address} in a browser. Stop with Ctrl+C.", flush=True)
    if args.open:  # a moment later, when the server answers
        threading.Timer(2.0, webbrowser.open, [address]).start()
    uvicorn.run("flyover.server:app", host=args.host, port=args.port, log_level="warning")


def road(args) -> None:
    """Measure one stored road again, offline."""
    from . import store
    from .verdict import period_of

    stretch = store.load(args.id)
    everyone = stretch.average()
    period = period_of(stretch)
    print(f"{args.id}: {len(stretch.scenes)} clear days, {stretch.looked_km:.0f} km of road looked at")
    print(f"  found {len(stretch.vehicles)} going the right way, {len(stretch.mistakes)} going the wrong way (mistakes)")
    print(f"  trucks and buses: {period.average():.1f} km/h on average ({period.vehicles} after taking out mistakes)")
    print(f"  all moving traffic: {everyone.speed:.1f} km/h" + ("" if everyone.reliable else " (too little traffic to trust)"))


def verdict(args) -> None:
    """Did the fix work? Answer six ways, offline."""
    import subprocess
    from pathlib import Path

    script = Path(__file__).resolve().parent.parent / "tools" / "verdicts.py"
    raise SystemExit(subprocess.call([sys.executable, str(script), args.id]))


def validate(_args) -> None:
    """Compare the satellite with Finnish road sensors, offline."""
    from .validate import composition, report

    r = report()
    print(f"Trucks that passed {r['sensors']} motorway sensors during a flyover: {r['trucks']}")
    print(f"  found by the satellite: {r['matched']} (by luck it would be about {r['luck']:.0f})")
    print(f"  speed of a single truck: off by {r['typical']:.1f} km/h on average, {r['bias']:+.1f} km/h too fast or slow overall")
    print("Average speed of all traffic, km/h (satellite / road sensor):")
    for row in r["roads"]:
        trust = "" if row["reliable"] else "   too little traffic, the tool does not use this"
        print(f"  {row['name']:14s} orbit {row['orbit']:3d}, {row['photos']:2d} photos: {row['satellite']:5.0f} / {row['sensor']:3.0f}{trust}")
    print(f"The {r['busy']} busy checks are off by {r['busy_miss']:.1f} km/h on average.")
    w = composition()
    print(f"Average speed of trucks and buses: satellite {w['satellite']:.1f}, road sensors {w['sensor']:.1f} km/h")
    for key, text in (("trucks", "35 to 100 km/h, used"), ("faster", "above 100 km/h, left out")):
        print(f"  {w[key]['finds']} finds at {text}: {w[key]['trucks']:.0%} trucks or buses, {w[key]['vans']:.0%} vans, {w[key]['cars']:.0%} cars")


def plant(_args) -> None:
    """Paint vehicles of known speed into real photos and see whether their average comes back (half a minute)."""
    from .plant import exam

    t = exam()
    print("Average speed of planted vehicles, km/h")
    print("  true   plain average of the finds   corrected as in every FLYOVER number   found")
    for row in zip(t["true"], t["plain"], t["corrected"], t["found"], t["planted"]):
        print("  {:4.1f}   {:4.1f}                         {:4.1f}                                   {} of {}".format(*row))


def brakes(args) -> None:
    """Slow down all real traffic in half of the real photos, and see what the software says (2 minutes)."""
    from .brakes import exam

    print(f"{args.id}: pretend fixes on random days")
    for r in exam(args.id):
        print(f"  traffic slowed by {r['slowed']:.0f} km/h: measured {-r['measured']:.1f}. Of {r['tries']} tries: {r['slower']} slower, {r['same']} no change, {r['faster']} faster")


def live(args) -> None:
    """Check any highway from the command line (needs internet)."""
    from pathlib import Path

    from . import check

    date = dt.date.fromisoformat(args.date) if args.date else None
    out = check.run(args.lat, args.lon, date, args.name, "live-cli", Path(args.out), lambda step, a, b: print(f"  {step} {a}/{b}", flush=True))
    short = {k: out[k] for k in ("name", "ref", "count", "average", "low", "high", "everyone")}
    print(json.dumps(short, ensure_ascii=False, indent=1))
    if out.get("settled"):
        s = out["settled"]
        if s["change"] is None:
            print(f"Verdict: {s['answer']}. Too few vehicles were found before or after the fix.")
        else:
            print(f"Verdict: {s['answer']}. Change {s['change']:+.1f} km/h, likely {s['low']:+.1f} to {s['high']:+.1f}.")


def pool(args) -> None:
    """Which kind of fix works? One answer for every kind in a list of fixes (needs internet)."""
    from pathlib import Path

    from . import pool
    from .check import NotPossible
    from .report import clean

    try:
        out = pool.run(pool.read_list(Path(args.list)), lambda *_: None, note=lambda text: print(text, flush=True))
    except NotPossible as error:
        raise SystemExit(str(error)) from error
    for kind, r in out["kinds"].items():
        print(f"\n{kind}: {r['answer']}, {len(r['places'])} places")
        if r["change"] == r["change"]:
            print(f"  change {r['change']:+.1f} km/h, likely {r['low']:+.1f} to {r['high']:+.1f}")
        for p in r["places"]:
            print(f"  {p['name']}: {p['vehicles_before']} vehicles on {p['days_before']} days before, {p['vehicles_after']} on {p['days_after']} after")
    for s in out["skipped"]:
        print(f"Left out: {s['name']}. {s['why']}")
    Path(args.out).write_text(json.dumps(clean(out), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nWritten to {args.out}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="flyover", description="Truck speeds on Indian highways, from satellite photos.")
    commands = parser.add_subparsers(required=True)
    p = commands.add_parser("serve", help="start the website and the live checker")
    p.add_argument("--port", type=int, default=8786)
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--open", action="store_true", help="open the website in the browser")
    p.set_defaults(run=serve)
    p = commands.add_parser("road", help="measure a stored road again, offline")
    p.add_argument("id", help="for example mumbai-pune")
    p.set_defaults(run=road)
    p = commands.add_parser("verdict", help="did the fix work? six ways, offline")
    p.add_argument("id", help="for example mumbai-pune")
    p.set_defaults(run=verdict)
    p = commands.add_parser("validate", help="compare with Finnish road sensors, offline")
    p.set_defaults(run=validate)
    p = commands.add_parser("plant", help="exam: planted vehicles of known speed, offline")
    p.set_defaults(run=plant)
    p = commands.add_parser("brakes", help="exam: all real traffic slowed by a known amount, offline")
    p.add_argument("id", help="for example mumbai-pune")
    p.set_defaults(run=brakes)
    p = commands.add_parser("live", help="check any highway (needs internet)")
    p.add_argument("lat", type=float)
    p.add_argument("lon", type=float)
    p.add_argument("--date", help="the day the fix was finished, YYYY-MM-DD")
    p.add_argument("--name", default="")
    p.add_argument("--out", default="live")
    p.set_defaults(run=live)
    p = commands.add_parser("pool", help="which kind of fix works? one answer from a list of places (needs internet)")
    p.add_argument("list", help="a table with the columns name,lat,lon,date,kind")
    p.add_argument("--out", default="pool.json")
    p.set_defaults(run=pool)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
