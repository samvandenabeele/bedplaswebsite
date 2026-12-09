from flask import abort
from flask_login import current_user, login_user, logout_user
from sqlalchemy import func, select

from ..extensions import db, limiter
from ..models import User
from ..schemas import LoginIn, PasswordChangeIn, UserOut
from ..vocabulary import meta as vocabulary_meta
from . import api, commit, dump, parse


@api.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@api.post("/auth/login")
@limiter.limit("10 per minute")
def login() -> dict:
    data = parse(LoginIn)
    user = db.session.scalar(select(User).where(func.lower(User.email) == data.email.lower()))
    if user is None or not user.check_password(data.password):
        abort(401, "Dit e-mailadres en wachtwoord horen niet bij elkaar.")
    if not user.active:
        abort(403, "Dit account is uitgeschakeld.")
    login_user(user, remember=data.remember)
    return dump(UserOut, user)


@api.post("/auth/logout")
def logout() -> dict:
    logout_user()
    return {}


@api.get("/auth/me")
def me() -> dict:
    return dump(UserOut, current_user)


@api.post("/auth/password")
def change_password() -> dict:
    data = parse(PasswordChangeIn)
    if not current_user.check_password(data.current_password):
        abort(400, "Je huidige wachtwoord klopt niet.")
    if data.new_password == data.current_password:
        abort(400, "Kies een ander wachtwoord dan je huidige.")
    current_user.set_password(data.new_password)
    current_user.must_change_password = False
    commit()
    return dump(UserOut, current_user)


@api.get("/meta")
def meta() -> dict:
    return vocabulary_meta()
