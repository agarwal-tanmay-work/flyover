"""Live checks on a server that keeps nothing between two requests, such as Vercel.

One request, one check. The progress is sent line by line while the work goes on, and the last line
holds the whole result with its pictures. Several places are asked for one by one, each in its own
request, and /api/settle then gives one verdict for all of them.
"""

from __future__ import annotations

import base64
import datetime as dt
import json
import logging
import queue
import tempfile
import threading
import time
from collections.abc import Iterator
from pathlib import Path

import numpy as np

from . import check, pool, report, verdict

PATIENCE = 100.0  # seconds a check waits for the one before it
turn = threading.Lock()  # one check at a time keeps the memory low
log = logging.getLogger("flyover")


class Gone(Exception):
    """The visitor closed the page."""


def _line(**what) -> str:
    return f"data: {json.dumps(what, ensure_ascii=False)}\n\n"


def _picture(path: Path) -> str | None:
    return base64.b64encode(path.read_bytes()).decode() if path.is_file() else None


def pack(period: verdict.Period) -> dict:
    return {"speeds": period.speeds.round(1).tolist(), "days": [str(d) for d in period.days], "looked": period.looked, "count": period.count.astype(int).tolist(), "least": period.least.round(1).tolist()}


def unpack(raw: dict) -> verdict.Period:
    return verdict.Period(raw["speeds"], np.array(raw["days"], str), raw["looked"], raw["count"], raw["least"])


def _work(spot, part: bool, tell: check.Tell) -> dict:
    """The check itself. `part`: only the numbers that a verdict over several places needs."""
    if part:
        row = {"name": spot.name, "lat": spot.lat, "lon": spot.lon, "date": spot.date}
        return {"ways": [[way, pack(before), pack(after)] for way, before, after in pool.one_place(row, dt.date.today(), tell)]}
    with tempfile.TemporaryDirectory(prefix="flyover-") as folder:
        out = check.run(spot.lat, spot.lon, spot.date, spot.name, "live", Path(folder), tell)
        return {"road": out, "pictures": {kind: _picture(Path(folder) / kind / "live.webp") for kind in ("chips", "strips")}}


def lines(spot, part: bool = False) -> Iterator[str]:
    """What the visitor receives: progress, a sign of life every few seconds, and the result."""
    news: queue.Queue = queue.Queue()
    gone = threading.Event()

    def tell(step: str, done: int, of: int) -> None:
        if gone.is_set():
            raise Gone
        news.put(("running", {"step": step, "done": done, "of": max(of, 1)}))

    def run() -> None:
        if not turn.acquire(timeout=PATIENCE):
            news.put(("failed", {"message": "Many people are checking roads right now. Please try again in a few minutes."}))
            return
        try:
            news.put(("done", _work(spot, part, tell)))
        except Gone:
            pass
        except check.NotPossible as problem:
            news.put(("failed", {"message": str(problem)}))
        except Exception as error:  # the visitor gets a plain sentence, the log gets the details
            log.exception("check failed")
            news.put(("failed", {"message": str(error) if isinstance(error, RuntimeError) else "The satellite archive or the map did not answer. Please try again."}))
        finally:
            turn.release()

    threading.Thread(target=run, daemon=True).start()
    yield _line(state="waiting")
    begun = time.time()
    try:
        while time.time() - begun < 290:
            try:
                state, what = news.get(timeout=4)
            except queue.Empty:
                yield ": still working\n\n"
                continue
            yield _line(state=state, **what)
            if state in ("done", "failed"):
                return
        yield _line(state="failed", message="This road took too long. Please try again, or check a shorter list of places.")
    finally:
        gone.set()


def settle(places: list[dict]) -> dict:
    """One verdict from the numbers of several places."""
    known = {f"{i}. {p['name']}": [(way, unpack(before), unpack(after)) for way, before, after in p["ways"]] for i, p in enumerate(places, start=1)}
    return report.clean(pool.settle(known))
