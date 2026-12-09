import secrets

from flask import abort, request
from flask_login import current_user
from sqlalchemy import func, or_, select

from ..access import can_manage_camp, can_reset_password, require_admin, require_any_leader
from ..extensions import db
from ..models import CampMembership, Role, User
from ..schemas import UserBriefOut, UserCreateIn, UserOut, UserUpdateIn
from . import api, commit, dump, dump_all, parse


def temporary_password() -> str:
    return secrets.token_urlsafe(9)


def email_taken(email: str, exclude_id: int | None = None) -> bool:
    query = select(User.id).where(func.lower(User.email) == email.lower())
    if exclude_id is not None:
        query = query.where(User.id != exclude_id)
    return db.session.scalar(query) is not None


@api.get("/users")
def list_users() -> list[dict]:
    require_any_leader()
    query = select(User).order_by(User.name)
    if q := request.args.get("q", "").strip():
        pattern = f"%{q}%"
        query = query.where(or_(User.name.ilike(pattern), User.email.ilike(pattern)))
    users = list(db.session.scalars(query))
    if current_user.is_admin:
        return dump_all(UserOut, users)
    return dump_all(UserBriefOut, [u for u in users if u.active])


@api.post("/users")
def create_user() -> tuple[dict, int]:
    data = parse(UserCreateIn)
    if not current_user.is_admin:
        # Leaders may create monitors, and only directly into a camp they lead.
        if data.is_admin or data.role != Role.MONITOR or data.camp_id is None:
            abort(403, "Je kan enkel monitoren toevoegen aan een kamp dat je beheert.")
        if not can_manage_camp(current_user, data.camp_id):
            abort(403, "Je kan enkel monitoren toevoegen aan een kamp dat je beheert.")
    if email_taken(data.email):
        abort(409, "Er bestaat al een account met dit e-mailadres.")

    password = temporary_password()
    user = User(email=data.email, name=data.name, is_admin=data.is_admin, must_change_password=True)
    user.set_password(password)
    if data.camp_id is not None:
        user.memberships.append(CampMembership(camp_id=data.camp_id, role=data.role))
    db.session.add(user)
    commit()
    return {"user": dump(UserOut, user), "temporary_password": password}, 201


@api.put("/users/<int:user_id>")
def update_user(user_id: int) -> dict:
    require_admin()
    user = db.get_or_404(User, user_id)
    data = parse(UserUpdateIn)
    if user.id == current_user.id and (not data.is_admin or not data.active):
        abort(400, "Je kan je eigen beheerdersrechten of account niet uitschakelen.")
    if email_taken(data.email, exclude_id=user.id):
        abort(409, "Er bestaat al een account met dit e-mailadres.")
    for field, value in data.model_dump().items():
        setattr(user, field, value)
    commit()
    return dump(UserOut, user)


@api.post("/users/<int:user_id>/reset-password")
def reset_password(user_id: int) -> dict:
    user = db.get_or_404(User, user_id)
    if not can_reset_password(current_user, user):
        abort(403, "Je kan het wachtwoord van deze gebruiker niet resetten.")
    password = temporary_password()
    user.set_password(password)
    user.must_change_password = True
    commit()
    return {"temporary_password": password}
