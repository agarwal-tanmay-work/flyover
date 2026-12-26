"""The web server: serves the website and runs live checks, one at a time.

    python -m flyover serve
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import os
import queue
import re
import tempfile
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field, field_validator, model_validator

from . import __version__, check, pool, report, stream
from .places import DATA

STATIC = Path(__file__).resolve().parent / "static"
LIVE = Path(os.environ.get("FLYOVER_CACHE", Path(tempfile.gettempdir()) / "flyover-live"))
WAITING_ROOM = 4  # checks that may wait
log = logging.getLogger("flyover")


class Spot(BaseModel):
    lat: float = Field(ge=6, le=37.5, description="Latitude of a point on or beside the highway")
    lon: float = Field(ge=68, le=97.6, description="Longitude")
    date: dt.date | None = Field(None, description="The day the fix was finished. Leave out to only measure speeds.")
    name: str = Field("", max_length=80)

    @field_validator("name")
    @classmethod
    def plain(cls, value: str) -> str:
        return re.sub(r"[<>\x00-\x1f]", "", value).strip()


class Alone(Spot):
    part: bool = Field(False, description="Only the numbers that a verdict over several places needs")

    @model_validator(mode="after")
    def dated(self):
        if self.part and not self.date:
            raise ValueError("Every place needs the day its fix was finished.")
        return self


class Vehicles(BaseModel):
    """The vehicles of one place before or after its fix, as sent out by /api/stream."""

    speeds: list[float] = Field(max_length=6000)
    days: list[str] = Field(max_length=6000)
    count: list[int] = Field(max_length=6000)
    least: list[float] = Field(max_length=6000)
    looked: int = Field(ge=0, le=5000)

    @model_validator(mode="after")
    def fits(self):
        if len({len(self.speeds), len(self.days), len(self.count), len(self.least)}) > 1:
            raise ValueError("The lists must be equally long.")
        return self


class Measured(BaseModel):
    name: str = Field(max_length=80)
    ways: list[tuple[str, Vehicles, Vehicles]] = Field(min_length=6, max_length=6)


class Group(BaseModel):
    places: list[Measured] = Field(min_length=1, max_length=10)


class Question(Spot):
    also: list[Spot] = Field([], max_length=9, description="More places that got the same fix. They are judged together.")

    @model_validator(mode="after")
    def dates(self):
        if self.also and not all(s.date for s in [self, *self.also]):
            raise ValueError("Every place needs the day its fix was finished.")
        return self


@dataclass
class Job:
    id: str
    question: Question
    state: str = "waiting"  # waiting, running, done, failed
    step: str = "Waiting for its turn"
    done: int = 0
    of: int = 1
    message: str = ""
    stop: threading.Event = field(default_factory=threading.Event)

    def show(self) -> dict:
        return {"id": self.id, "state": self.state, "step": self.step, "done": self.done, "of": self.of, "message": self.message}


class Stopped(Exception):
    pass


jobs: dict[str, Job] = {}
line: queue.Queue[Job] = queue.Queue()


def together(job: Job, tell: check.Tell) -> None:
    """Several places with the same fix: one answer for all of them."""
    rows = [{"name": s.name or f"{s.lat:.4f}, {s.lon:.4f}", "lat": s.lat, "lon": s.lon, "date": s.date, "kind": "fix"} for s in [job.question, *job.question.also]]

    def note(text: str) -> None:
        job.message = text

    out = pool.run(rows, tell, note=note)
    if "fix" not in out["kinds"]:
        raise check.NotPossible("None of the places could be measured. " + " ".join(f"{s['name']}: {s['why']}" for s in out["skipped"]))
    (LIVE / "roads").mkdir(parents=True, exist_ok=True)
    pooled = report.clean({"pooled": out["kinds"]["fix"], "skipped": out["skipped"]})
    (LIVE / "roads" / f"{job.id}.json").write_text(json.dumps(pooled, ensure_ascii=False), encoding="utf-8")


def work() -> None:
    """One check at a time keeps memory low and is polite to the free data services."""
    while True:
        job = line.get()
        if job.stop.is_set():
            continue
        job.state = "running"

        def tell(step: str, done: int, of: int, job: Job = job) -> None:
            if job.stop.is_set():
                raise Stopped
            job.step, job.done, job.of = step, done, max(of, 1)

        q = job.question
        try:
            if q.also:
                together(job, tell)
            else:
                check.run(q.lat, q.lon, q.date, q.name, job.id, LIVE, tell)
            job.state, job.step, job.done, job.of, job.message = "done", "Done", 1, 1, ""
        except Stopped:
            job.state, job.message = "failed", "Stopped."
        except check.NotPossible as problem:
            job.state, job.message = "failed", str(problem)
        except Exception as error:  # the visitor gets a plain sentence, the log gets the details
            log.exception("check %s failed", job.id)
            job.state = "failed"
            job.message = str(error) if isinstance(error, RuntimeError) else "The satellite archive or the map did not answer. Please try again."


app = FastAPI(title="FLYOVER", version=__version__, description="Truck speeds on Indian highways, read from free satellite photos.")
app.add_middleware(GZipMiddleware, minimum_size=2000)
threading.Thread(target=work, daemon=True, name="flyover-checks").start()


@app.get("/api/health")
def health() -> dict:
    """`stream`: this server keeps nothing between requests, so checks must be asked for with /api/stream."""
    return {"ok": True, "version": __version__, "waiting": line.qsize(), "stream": bool(os.environ.get("VERCEL"))}


_known: list[dict] | None = None


def known() -> list[dict]:
    global _known
    if _known is None:
        _known = json.loads((DATA / "highways.json").read_text(encoding="utf-8"))
    return _known


@app.get("/api/highways")
def highways(q: str = Query("", max_length=60), limit: int = Query(8, ge=1, le=20)) -> list[dict]:
    """Places on divided highways whose name or number matches."""
    words = re.sub(r"\bnh[\s-]*(\d+)", r"nh-\1", q.lower()).split()
    if not words:
        return []
    hits = []
    for place in known():
        text = f"{place['name']} {place['ref']} {place.get('state', '')}".lower()
        if all(w in text for w in words):
            hits.append((not text.startswith(words[0]), len(text), place))
    hits.sort(key=lambda h: h[:2])
    return [h[2] for h in hits[:limit]]


@app.post("/api/checks", status_code=202)
def start(question: Question) -> dict:
    if line.qsize() >= WAITING_ROOM:
        raise HTTPException(429, "Several checks are already waiting. Please try again in a few minutes.")
    job = Job(f"live-{uuid.uuid4().hex[:10]}", question)
    jobs[job.id] = job
    line.put(job)
    return job.show()


def find(job_id: str) -> Job:
    if job_id not in jobs:
        raise HTTPException(404, "This check is not known. It may be from before the server was restarted.")
    return jobs[job_id]


@app.get("/api/checks/{job_id}")
def look(job_id: str) -> dict:
    return find(job_id).show()


@app.delete("/api/checks/{job_id}")
def stop(job_id: str) -> dict:
    job = find(job_id)
    job.stop.set()
    if job.state == "waiting":
        job.state, job.message = "failed", "Stopped."
    return job.show()


asked: dict[str, list[float]] = {}  # visitor -> times of the last checks


def polite(request: Request, most: int = 24, within: float = 900.0) -> None:
    """A visitor may start 24 checks in 15 minutes. Enough to judge two lists of ten places."""
    who = request.headers.get("x-forwarded-for", request.client.host if request.client else "").split(",")[0]
    now = time.time()
    recent = [t for t in asked.get(who, []) if now - t < within]
    if len(recent) >= most:
        raise HTTPException(429, "That was a lot of checks. Please wait a few minutes.")
    if len(asked) > 5000:
        asked.clear()
    asked[who] = [*recent, now]


@app.post("/api/stream")
def one_go(spot: Alone, request: Request) -> StreamingResponse:
    """One check in one request: progress line by line, then the result."""
    polite(request)
    return StreamingResponse(stream.lines(spot, spot.part), media_type="text/event-stream", headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})


@app.post("/api/settle")
def settle(group: Group) -> dict:
    """One verdict for places that were measured one by one."""
    return stream.settle([p.model_dump() for p in group.places])


@app.get("/data/{part}/{name}")
def picture(part: str, name: str) -> FileResponse:
    """Files of the ready-made roads, and of live checks."""
    if part not in ("roads", "chips", "strips") or not re.fullmatch(r"[a-z0-9-]+\.(json|webp)", name):
        raise HTTPException(404, "Not found")
    path = (LIVE if name.startswith("live-") else STATIC / "data") / part / name
    if not path.is_file():
        raise HTTPException(404, "Not found")
    return FileResponse(path)


@app.get("/{path:path}", include_in_schema=False)
def website(path: str) -> FileResponse:
    if path.startswith("api/") or (path.startswith("data/") and not re.fullmatch(r"data/[a-z0-9-]+\.(json|webp)", path)):
        raise HTTPException(404, "Not found")
    target = (STATIC / path).resolve()
    if path and target.is_file() and STATIC.resolve() in target.parents:
        return FileResponse(target)
    index = STATIC / "index.html"
    if not index.is_file():
        raise HTTPException(503, "The website is not built. Run: cd web && npm install && npm run build")
    return FileResponse(index)
