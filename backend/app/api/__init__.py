"""JSON API under /api. Every route requires a logged-in user unless stated."""

from flask import Blueprint, request
from flask_login import current_user, login_required
from pydantic import BaseModel

from ..extensions import db

api = Blueprint("api", __name__, url_prefix="/api")

PUBLIC_ENDPOINTS = {"api.login", "api.health"}
# Users with a temporary password may only do this until they change it.
PASSWORD_CHANGE_ENDPOINTS = {"api.me", "api.logout", "api.change_password", "api.meta"}


@api.before_request
def guard() -> tuple[dict[str, str], int] | None:
    if request.endpoint in PUBLIC_ENDPOINTS:
        return None
    response = login_required(lambda: None)()
    if response is not None:
        return response
    if current_user.must_change_password and request.endpoint not in PASSWORD_CHANGE_ENDPOINTS:
        return {"error": "Kies eerst een nieuw wachtwoord."}, 403
    return None


def parse[T: BaseModel](model: type[T]) -> T:
    """Validate the JSON body; a ValidationError becomes a 422 response."""
    return model.model_validate(request.get_json(silent=True) or {})


def dump(model: type[BaseModel], obj: object) -> dict:
    return model.model_validate(obj).model_dump(mode="json")


def dump_all(model: type[BaseModel], objs: list) -> list[dict]:
    return [dump(model, o) for o in objs]


def commit() -> None:
    db.session.commit()


from . import auth, camps, days, enrollments, users  # noqa: E402, F401
