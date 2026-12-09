from collections.abc import Iterator
from datetime import date

import pytest
from flask import Flask
from flask.testing import FlaskClient

from app import create_app
from app.config import TestConfig
from app.demo import seed
from app.extensions import db

TODAY = date(2026, 7, 10)


@pytest.fixture
def app() -> Iterator[Flask]:
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        seed(TODAY)  # demo camp runs 2026-07-08 .. 2026-07-14
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app: Flask) -> FlaskClient:
    return app.test_client()


def login(client: FlaskClient, who: str) -> FlaskClient:
    response = client.post(
        "/api/auth/login", json={"email": f"{who}@demo.be", "password": "demo1234"}
    )
    assert response.status_code == 200, response.json
    return client


@pytest.fixture
def admin(client: FlaskClient) -> FlaskClient:
    return login(client, "admin")


@pytest.fixture
def leader(client: FlaskClient) -> FlaskClient:
    return login(client, "leider")


@pytest.fixture
def monitor(client: FlaskClient) -> FlaskClient:
    return login(client, "monitor")
