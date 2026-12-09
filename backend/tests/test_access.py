from flask.testing import FlaskClient

from app.extensions import db
from app.models import Camp, User

CAMP = {"name": "Herfstkamp", "start_date": "2026-10-26", "end_date": "2026-10-30"}


def camp_id(name: str = "Zomerkamp Droog") -> int:
    return db.session.query(Camp).filter_by(name=name).one().id


def user_id(email: str) -> int:
    return db.session.query(User).filter_by(email=email).one().id


def test_requires_login(client: FlaskClient) -> None:
    assert client.get("/api/camps").status_code == 401


def test_wrong_password(client: FlaskClient) -> None:
    r = client.post("/api/auth/login", json={"email": "admin@demo.be", "password": "nope-nope"})
    assert r.status_code == 401


def test_only_admin_creates_camps(admin: FlaskClient) -> None:
    assert admin.post("/api/camps", json=CAMP).status_code == 201


def test_leader_cannot_create_camps(leader: FlaskClient) -> None:
    assert leader.post("/api/camps", json=CAMP).status_code == 403


def test_monitor_sees_only_own_camps(monitor: FlaskClient) -> None:
    names = [c["name"] for c in monitor.get("/api/camps").json]
    assert names == ["Zomerkamp Droog"]
    assert monitor.get(f"/api/camps/{camp_id('Paaskamp')}").status_code == 403


def test_roles_are_per_camp(leader: FlaskClient) -> None:
    camps = {c["name"]: c["my_role"] for c in leader.get("/api/camps").json}
    assert camps == {"Zomerkamp Droog": "leader", "Paaskamp": "monitor"}
    # Monitor in Paaskamp, so no member management there.
    r = leader.post(
        f"/api/camps/{camp_id('Paaskamp')}/members", json={"user_id": user_id("monitor@demo.be")}
    )
    assert r.status_code == 403


def test_leader_adds_monitor_but_not_leader(leader: FlaskClient) -> None:
    r = leader.post(
        "/api/users", json={"email": "extra@demo.be", "name": "Extra", "camp_id": camp_id()}
    )
    assert r.status_code == 201
    assert len(r.json["temporary_password"]) >= 8
    r = leader.post(
        "/api/users",
        json={"email": "baas@demo.be", "name": "Baas", "camp_id": camp_id(), "role": "leader"},
    )
    assert r.status_code == 403


def test_admin_promotes_monitor(admin: FlaskClient) -> None:
    url = f"/api/camps/{camp_id()}/members/{user_id('monitor@demo.be')}"
    assert admin.put(url, json={"role": "leader"}).json["role"] == "leader"


def test_leader_cannot_reset_admin_password(leader: FlaskClient) -> None:
    assert leader.post(f"/api/users/{user_id('admin@demo.be')}/reset-password").status_code == 403
    assert leader.post(f"/api/users/{user_id('monitor@demo.be')}/reset-password").status_code == 200


def test_monitor_cannot_export(monitor: FlaskClient) -> None:
    assert monitor.get(f"/api/camps/{camp_id()}/export.zip").status_code == 403


def test_temporary_password_must_be_changed(admin: FlaskClient, client: FlaskClient) -> None:
    r = admin.post("/api/users", json={"email": "tijdelijk@demo.be", "name": "Tijdelijk"})
    password = r.json["temporary_password"]
    client.post("/api/auth/logout")
    client.post("/api/auth/login", json={"email": "tijdelijk@demo.be", "password": password})
    assert client.get("/api/camps").status_code == 403
    r = client.post(
        "/api/auth/password",
        json={"current_password": password, "new_password": "een-nieuw-wachtwoord"},
    )
    assert r.status_code == 200
    assert client.get("/api/camps").status_code == 200
