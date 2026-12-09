import io

from flask.testing import FlaskClient
from openpyxl import load_workbook

from app.extensions import db
from app.models import Enrollment


def enrollment_id() -> int:
    return db.session.query(Enrollment).first().id


def test_void_subtracts_beaker_weight(monitor: FlaskClient) -> None:
    url = f"/api/enrollments/{enrollment_id()}/days/2026-07-12/voids"
    r = monitor.post(url, json={"time": "09:30", "measured_g": 312})
    assert r.status_code == 201
    void = r.json["voids"][0]
    assert void["tare_g"] == 112
    assert void["volume_ml"] == 200
    assert r.json["stats"]["max_voided_ml"] == 200


def test_day_outside_camp(monitor: FlaskClient) -> None:
    url = f"/api/enrollments/{enrollment_id()}/days/2026-08-01/voids"
    assert monitor.post(url, json={"time": "09:30", "measured_g": 312}).status_code == 404


def test_edit_and_delete_drink(monitor: FlaskClient) -> None:
    url = f"/api/enrollments/{enrollment_id()}/days/2026-07-12/drinks"
    drink = monitor.post(url, json={"time": "10:00", "volume_ml": 250}).json["drinks"][0]
    r = monitor.put(
        f"/api/drinks/{drink['id']}", json={"time": "10:00", "volume_ml": 300, "kind": "milk"}
    )
    assert r.json["stats"]["total_intake_ml"] == 300
    r = monitor.delete(f"/api/drinks/{drink['id']}")
    assert r.json["drinks"] == []


def test_night_and_validation(monitor: FlaskClient) -> None:
    url = f"/api/enrollments/{enrollment_id()}/days/2026-07-12/night"
    r = monitor.put(url, json={"dry_diaper_g": 40, "wet_diaper_g": 100})
    assert r.json["stats"]["net_diaper_g"] == 60
    assert monitor.put(url, json={"alarm_count": -1}).status_code == 422


def test_intake_rejects_unknown_and_bad_answers(monitor: FlaskClient) -> None:
    url = f"/api/enrollments/{enrollment_id()}/intake"
    assert monitor.put(url, json={"answers": {"urgency": True}}).status_code == 200
    assert monitor.put(url, json={"answers": {"nope": True}}).status_code == 422
    assert monitor.put(url, json={"answers": {"urgency": "misschien"}}).status_code == 422


def test_export_contains_every_day(leader: FlaskClient) -> None:
    r = leader.get(f"/api/enrollments/{enrollment_id()}/export.xlsx")
    assert r.status_code == 200
    wb = load_workbook(io.BytesIO(r.data))
    assert wb.sheetnames[:3] == ["Overzicht", "Intake", "Doktersbezoeken"]
    assert wb.sheetnames[3:10] == [f"Dag {i}" for i in range(1, 8)]
    assert len(wb["Overzicht"]._charts) == 3
