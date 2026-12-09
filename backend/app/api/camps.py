from flask import abort
from flask_login import current_user
from sqlalchemy import select

from ..access import get_camp, require_admin
from ..extensions import db
from ..models import Camp, CampMembership, DayLog, Enrollment, Role, User
from ..schemas import CampIn, CampOut, MemberIn, MemberRoleIn
from . import api, commit, dump, parse


def camp_json(camp: Camp) -> dict:
    role = current_user.role_in(camp.id)
    return dump(CampOut, camp) | {"my_role": role.value if role else None}


@api.get("/camps")
def list_camps() -> list[dict]:
    query = select(Camp).order_by(Camp.start_date.desc())
    if not current_user.is_admin:
        query = query.join(CampMembership).where(CampMembership.user_id == current_user.id)
    return [camp_json(c) for c in db.session.scalars(query)]


@api.post("/camps")
def create_camp() -> tuple[dict, int]:
    require_admin()
    camp = Camp(**parse(CampIn).model_dump())
    db.session.add(camp)
    commit()
    return camp_json(camp), 201


@api.get("/camps/<int:camp_id>")
def get_camp_detail(camp_id: int) -> dict:
    return camp_json(get_camp(camp_id))


@api.put("/camps/<int:camp_id>")
def update_camp(camp_id: int) -> dict:
    camp = get_camp(camp_id, manage=True)
    data = parse(CampIn)
    outside = db.session.scalar(
        select(DayLog.id)
        .join(Enrollment)
        .where(Enrollment.camp_id == camp.id)
        .where((DayLog.date < data.start_date) | (DayLog.date > data.end_date))
        .limit(1)
    )
    if outside is not None:
        abort(400, "Er zijn al gegevens ingevuld op dagen buiten de nieuwe periode.")
    for field, value in data.model_dump().items():
        setattr(camp, field, value)
    commit()
    return camp_json(camp)


@api.delete("/camps/<int:camp_id>")
def delete_camp(camp_id: int) -> tuple[str, int]:
    require_admin()
    db.session.delete(db.get_or_404(Camp, camp_id))
    commit()
    return "", 204


# --- members ----------------------------------------------------------------


def member_json(m: CampMembership) -> dict:
    return {"user_id": m.user_id, "name": m.user.name, "email": m.user.email, "role": m.role.value}


@api.get("/camps/<int:camp_id>/members")
def list_members(camp_id: int) -> list[dict]:
    camp = get_camp(camp_id)
    return [member_json(m) for m in sorted(camp.memberships, key=lambda m: m.user.name.lower())]


@api.post("/camps/<int:camp_id>/members")
def add_member(camp_id: int) -> tuple[dict, int]:
    camp = get_camp(camp_id, manage=True)
    data = parse(MemberIn)
    if data.role == Role.LEADER and not current_user.is_admin:
        abort(403, "Enkel een beheerder kan vakantieverantwoordelijken aanstellen.")
    user = db.get_or_404(User, data.user_id)
    if user.role_in(camp.id) is not None:
        abort(409, f"{user.name} is al lid van dit kamp.")
    membership = CampMembership(user=user, camp=camp, role=data.role)
    db.session.add(membership)
    commit()
    return member_json(membership), 201


def get_membership(camp_id: int, user_id: int) -> CampMembership:
    membership = db.session.scalar(
        select(CampMembership).filter_by(camp_id=camp_id, user_id=user_id)
    )
    if membership is None:
        abort(404, "Deze gebruiker is geen lid van dit kamp.")
    return membership


@api.put("/camps/<int:camp_id>/members/<int:user_id>")
def change_member_role(camp_id: int, user_id: int) -> dict:
    require_admin()
    membership = get_membership(camp_id, user_id)
    membership.role = parse(MemberRoleIn).role
    commit()
    return member_json(membership)


@api.delete("/camps/<int:camp_id>/members/<int:user_id>")
def remove_member(camp_id: int, user_id: int) -> tuple[str, int]:
    get_camp(camp_id, manage=True)
    membership = get_membership(camp_id, user_id)
    if membership.role == Role.LEADER and not current_user.is_admin:
        abort(403, "Enkel een beheerder kan een vakantieverantwoordelijke verwijderen.")
    db.session.delete(membership)
    commit()
    return "", 204
