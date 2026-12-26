"""The server: right answers, clear errors, and nothing that should not be reachable."""

import datetime as dt
import time

import numpy as np
import pytest
from fastapi.testclient import TestClient

from flyover import check, server, verdict


@pytest.fixture
def web():
    return TestClient(server.app)


def test_it_is_alive(web):
    assert web.get("/api/health").json()["ok"] is True


@pytest.mark.parametrize("words, expected", [("karnal", "NH-44"), ("nh 52 shirpur", "NH-52"), ("NH52 khalghat", "NH-52")])
def test_highways_are_found_by_name_and_number(web, words, expected):
    hits = web.get("/api/highways", params={"q": words}).json()
    assert hits and hits[0]["ref"] == expected


def test_nothing_typed_nothing_found(web):
    assert web.get("/api/highways", params={"q": " "}).json() == []


@pytest.mark.parametrize("body", [{"lat": 51.5, "lon": 0.1}, {"lat": "x", "lon": 75}, {"lat": 21.7}, {"lat": 21.7, "lon": 75.1, "date": "yesterday"}])
def test_bad_questions_are_refused(web, body):
    assert web.post("/api/checks", json=body).status_code == 422


def wait(web, job_id):
    for _ in range(100):
        state = web.get(f"/api/checks/{job_id}").json()
        if state["state"] in ("done", "failed"):
            return state
        time.sleep(0.02)
    raise AssertionError("the check never finished")


def test_a_check_runs_and_reports(web, monkeypatch):
    seen = {}

    def fake(lat, lon, date, name, key, folder, tell, today=None):
        tell("Reading photos", 3, 26)
        seen.update(lat=lat, name=name, date=date)
        return {}

    monkeypatch.setattr(server.check, "run", fake)
    job = web.post("/api/checks", json={"lat": 21.75, "lon": 75.15, "name": "<b>Khalghat</b>", "date": "2024-05-01"}).json()
    assert wait(web, job["id"])["state"] == "done"
    assert seen == {"lat": 21.75, "name": "bKhalghat/b", "date": dt.date(2024, 5, 1)}


def test_a_failed_check_gives_a_reason_and_no_details(web, monkeypatch):
    def no_road(*_args, **_kw):
        raise check.NotPossible("No divided highway within about 600 m of this point.")

    monkeypatch.setattr(server.check, "run", no_road)
    job = web.post("/api/checks", json={"lat": 21.75, "lon": 75.15}).json()
    assert "No divided highway" in wait(web, job["id"])["message"]

    def crash(*_args, **_kw):
        raise KeyError("secret path C:/somewhere")

    monkeypatch.setattr(server.check, "run", crash)
    job = web.post("/api/checks", json={"lat": 21.75, "lon": 75.15}).json()
    assert "secret" not in wait(web, job["id"])["message"]


@pytest.mark.parametrize("path", ["/data/roads/..%2F..%2Fserver.py", "/data/roads/nope.json", "/data/secrets/x.json", "/api/unknown", "/api/checks/live-none"])
def test_nothing_else_is_reachable(web, path):
    assert web.get(path).status_code == 404


def test_before_and_after_use_the_same_months():
    today = dt.date(2026, 12, 25)
    periods, months = check.periods_for(dt.date(2026, 6, 25), today)
    assert [p[0] for p in periods] == ["Before", "After"]
    assert months == {6, 7, 8, 9, 10, 11, 12}
    assert check.periods_for(dt.date(2024, 7, 19), today)[1] is None


@pytest.mark.parametrize("date", [dt.date(2026, 12, 20), dt.date(2017, 1, 1)])
def test_dates_without_photos_are_refused(date):
    with pytest.raises(check.NotPossible):
        check.periods_for(date, dt.date(2026, 12, 25))


def test_a_point_outside_india_is_refused(tmp_path):
    with pytest.raises(check.NotPossible):
        check.run(51.5, 0.1, None, "", "x", tmp_path, lambda *_: None)


def test_several_places_with_the_same_fix_are_judged_together(web, monkeypatch, tmp_path):
    asked = []

    def one(row, today, tell):
        asked.append(row["name"])
        if row["name"] == "No road":
            raise check.NotPossible("No divided highway here.")
        rng = np.random.default_rng(len(asked))

        def period(mean):
            return verdict.Period(rng.normal(mean, 12, 60), np.repeat(np.arange(20), 3) + 1000 * rng.integers(1e6), 20)

        return [(f"way {i}", period(76), period(64)) for i in range(6)]

    monkeypatch.setattr(server, "LIVE", tmp_path)
    monkeypatch.setattr(server.pool, "one_place", one)
    spots = [{"lat": 21.7, "lon": 75.1, "date": "2024-05-01", "name": n} for n in ("A", "B", "No road")]
    job = web.post("/api/checks", json={**spots[0], "also": spots[1:]}).json()
    assert wait(web, job["id"])["state"] == "done"
    out = web.get(f"/data/roads/{job['id']}.json").json()
    assert asked == ["A", "B", "No road"]
    assert out["pooled"]["answer"] == "slower" and len(out["pooled"]["places"]) == 2
    assert out["skipped"][0]["name"] == "No road"
    spots[1].pop("date")
    assert web.post("/api/checks", json={**spots[0], "also": spots[1:]}).status_code == 422


def test_a_list_of_fixes_is_read_and_mistakes_are_named(tmp_path):
    from flyover import pool

    good = tmp_path / "fixes.csv"
    good.write_text("name,lat,lon,date,kind\nA,21.3,72.9,2025-05-01,camera\nB,22.3,73.9,2025-06-01,\n", encoding="utf-8")
    assert [r["kind"] for r in pool.read_list(good)] == ["camera", "all fixes"]
    bad = tmp_path / "bad.csv"
    bad.write_text("name,lat,lon,date\nA,21.3,72.9,1 May 2025\n", encoding="utf-8")
    with pytest.raises(check.NotPossible, match="Line 2"):
        pool.read_list(bad)


def said(reply):
    """The lines of a streamed answer."""
    import json

    return [json.loads(row[6:]) for row in reply.text.split("\n\n") if row.startswith("data: ")]


def test_a_check_in_one_go_sends_progress_and_the_result(web, monkeypatch):
    def fake(lat, lon, date, name, key, folder, tell, today=None):
        tell("Reading photos", 3, 26)
        (folder / "chips").mkdir()
        (folder / "chips" / f"{key}.webp").write_bytes(b"picture")
        return {"average": 61.0}

    monkeypatch.setattr(server.stream.check, "run", fake)
    rows = said(web.post("/api/stream", json={"lat": 21.75, "lon": 75.15}))
    assert [r["state"] for r in rows] == ["waiting", "running", "done"]
    assert rows[1]["done"] == 3
    assert rows[2]["road"] == {"average": 61.0} and rows[2]["pictures"] == {"chips": "cGljdHVyZQ==", "strips": None}


def test_a_failed_check_in_one_go_gives_a_reason_and_no_details(web, monkeypatch):
    def crash(*_args, **_kw):
        raise KeyError("secret path C:/somewhere")

    monkeypatch.setattr(server.stream.check, "run", crash)
    last = said(web.post("/api/stream", json={"lat": 21.75, "lon": 75.15}))[-1]
    assert last["state"] == "failed" and "secret" not in last["message"]
    assert web.post("/api/stream", json={"lat": 51.5, "lon": 0.1}).status_code == 422
    assert web.post("/api/stream", json={"lat": 21.75, "lon": 75.15, "part": True}).status_code == 422


def test_places_measured_one_by_one_get_one_verdict(web, monkeypatch):
    def one(row, today, tell):
        rng = np.random.default_rng(len(row["name"]))

        def period(mean):
            return verdict.Period(rng.normal(mean, 12, 60), np.repeat(np.arange(20), 3) + 1000 * rng.integers(1e6), 20)

        return [(f"way {i}", period(76), period(64)) for i in range(6)]

    monkeypatch.setattr(server.stream.pool, "one_place", one)
    places = []
    for name in ("A", "BB"):
        last = said(web.post("/api/stream", json={"lat": 21.7, "lon": 75.1, "date": "2024-05-01", "name": name, "part": True}))[-1]
        places.append({"name": name, "ways": last["ways"]})
    out = web.post("/api/settle", json={"places": places}).json()
    assert out["answer"] == "slower" and [p["name"] for p in out["places"]] == ["A", "BB"]
    assert web.post("/api/settle", json={"places": [{"name": "A", "ways": []}]}).status_code == 422


def test_one_visitor_cannot_start_checks_without_end(web, monkeypatch):
    monkeypatch.setattr(server.stream, "lines", lambda *_: iter(["data: {}\n\n"]))
    server.asked.clear()
    replies = [web.post("/api/stream", json={"lat": 21.75, "lon": 75.15}).status_code for _ in range(26)]
    assert replies[:24] == [200] * 24 and replies[24:] == [429, 429]
    server.asked.clear()
