import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def api(tmp_path):
    with TestClient(create_app(f"sqlite:///{tmp_path}/api.db")) as client:
        yield client


def approve_all(api):
    for pod in api.get("/api/pods").json():
        assert api.post(f"/api/rosters/2027/1/approvals/{pod['id']}").status_code == 200


def first_working(roster):
    return next(x for x in roster["entries"] if x["status"] == "WORK" and x["process_ids"])


def test_preview_does_not_save(api):
    x = first_working(api.get("/api/rosters/2027/1").json())
    edit = {"employee_id": x["employee_id"], "date": x["date"], "status": "WEEKLY_OFF", "preview": True}
    assert api.put("/api/rosters/2027/1/entries", json=edit).status_code == 200
    again = api.get("/api/rosters/2027/1").json()["entries"]
    assert x in again


def test_manual_edit_survives_regeneration(api):
    x = first_working(api.get("/api/rosters/2027/1").json())
    edit = {"employee_id": x["employee_id"], "date": x["date"], "status": "WEEKLY_OFF"}
    api.put("/api/rosters/2027/1/entries", json=edit)
    roster = api.post("/api/rosters/generate", json={"year": 2027, "month": 1}).json()
    kept = next(e for e in roster["entries"]
                if (e["employee_id"], e["date"]) == (x["employee_id"], x["date"]))
    assert kept["status"] == "WEEKLY_OFF" and kept["manual"]


def test_new_assignment_then_regenerate_with_frozen_past(api):
    process = api.post("/api/processes", json={"brand_id": 1, "name": "ACC", "effort": 0.1}).json()
    api.post("/api/assignments", json={"employee_id": 2, "process_id": process["id"]})
    r = api.post("/api/rosters/generate", json={"year": 2027, "month": 1, "from_date": "2027-01-15"})
    assert r.status_code == 200, r.text


def test_publish_is_blocked_by_critical_conflicts(api):
    api.post("/api/processes", json={"brand_id": 1, "name": "RETENTION"})  # nobody assigned
    approve_all(api)
    assert api.post("/api/rosters/2027/1/publish").status_code == 409
    assert api.post("/api/rosters/2027/1/publish?acknowledge=true").status_code == 200


def test_bad_input_is_rejected(api):
    assert api.post("/api/leaves", json={"employee_id": 1, "start_date": "2027-01-05",
                                         "end_date": "2027-01-01"}).status_code == 422
    assert api.post("/api/assignments", json={"employee_id": 999, "process_id": 1}).status_code == 409
    assert api.get("/api/rosters/2030/1").status_code == 404


def test_duplicate_or_mismatched_rules_are_rejected(api):
    assert api.post("/api/rules", json={"brand_id": 1}).status_code == 409  # brand default exists
    other = api.get("/api/processes").json()[-1]
    assert api.post("/api/rules", json={"brand_id": 1, "process_id": other["id"]}).status_code == 409


def test_reset_can_be_disabled(api, monkeypatch):
    monkeypatch.setenv("ALLOW_RESET", "0")
    assert api.post("/api/reset").status_code == 403
    assert len(api.get("/api/employees").json()) == 32


def test_publish_needs_every_pod_lead(api):
    r = api.post("/api/rosters/2027/1/publish")
    assert r.status_code == 409 and "Pod Alpha" in r.json()["detail"]
    approve_all(api)
    assert api.post("/api/rosters/2027/1/publish").status_code == 200


def test_changes_withdraw_approvals(api):
    approve_all(api)
    x = first_working(api.get("/api/rosters/2027/1").json())
    pod = next(e["pod_id"] for e in api.get("/api/employees").json() if e["id"] == x["employee_id"])
    api.put("/api/rosters/2027/1/entries", json={"employee_id": x["employee_id"], "date": x["date"],
                                                  "status": "WEEKLY_OFF"})
    left = {a["pod_id"] for a in api.get("/api/rosters/2027/1").json()["approvals"]}
    assert pod not in left and len(left) == 3
    api.post("/api/rosters/generate", json={"year": 2027, "month": 1})
    assert api.get("/api/rosters/2027/1").json()["approvals"] == []


def test_pod_without_lead_cannot_approve(api):
    pod = api.post("/api/pods", json={"name": "Empty"}).json()
    assert api.post(f"/api/rosters/2027/1/approvals/{pod['id']}").status_code == 409


def test_one_shift_owner_rule(api):
    procs = {(p["brand_id"], p["name"]): p for p in api.get("/api/processes").json()}
    brands = {b["name"]: b["id"] for b in api.get("/api/brands").json()}
    ndr = procs[brands["Zenkart"], "NDR"]  # evening
    cs = procs[brands["Aurora Skincare"], "CS"]  # general, owned by someone else
    owner = next(a["employee_id"] for a in api.get("/api/assignments").json()
                 if a["process_id"] == cs["id"] and a["role"] == "PRIMARY")
    bad = {"employee_id": owner, "process_id": ndr["id"], "role": "PRIMARY"}
    assert api.post("/api/assignments", json=bad).status_code == 409
    assert api.post("/api/assignments", json={**bad, "role": "BACKUP"}).status_code == 201
    shifted = {k: cs[k] for k in ("brand_id", "name", "effort")} | {"shift": "MORNING"}
    assert api.put(f"/api/processes/{cs['id']}", json=shifted).status_code == 409
