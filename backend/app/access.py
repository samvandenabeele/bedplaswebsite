"""Who may do what.

- Admin: everything, for all camps.
- Leader ("vakantieverantwoordelijke") of a camp: manages that camp's members
  and participants, and can export its data.
- Monitor of a camp: reads and edits the measurements of that camp.

Roles are per camp, so one person can lead one camp and be a monitor in another.
"""

from flask import abort
from flask_login import current_user

from .extensions import db
from .models import Camp, Enrollment, Role, User


def can_view_camp(user: User, camp_id: int) -> bool:
    return user.is_admin or user.role_in(camp_id) is not None


def can_manage_camp(user: User, camp_id: int) -> bool:
    return user.is_admin or user.role_in(camp_id) == Role.LEADER


def is_any_leader(user: User) -> bool:
    return user.is_admin or any(m.role == Role.LEADER for m in user.memberships)


def require_admin() -> None:
    if not current_user.is_admin:
        abort(403, "Alleen beheerders kunnen dit doen.")


def require_any_leader() -> None:
    if not is_any_leader(current_user):
        abort(403, "Alleen vakantieverantwoordelijken kunnen dit doen.")


def get_camp(camp_id: int, *, manage: bool = False) -> Camp:
    camp = db.get_or_404(Camp, camp_id)
    allowed = can_manage_camp if manage else can_view_camp
    if not allowed(current_user, camp_id):
        abort(403, "Je hebt geen toegang tot dit kamp.")
    return camp


def get_enrollment(enrollment_id: int, *, manage: bool = False) -> Enrollment:
    enrollment = db.get_or_404(Enrollment, enrollment_id)
    get_camp(enrollment.camp_id, manage=manage)
    return enrollment


def can_reset_password(actor: User, target: User) -> bool:
    """Leaders may only reset monitors who work exclusively in camps they lead.

    This stops a leader from taking over an admin's or another leader's account.
    """
    if actor.is_admin:
        return True
    if target.is_admin or target.id == actor.id:
        return False
    return bool(target.memberships) and all(
        m.role == Role.MONITOR and actor.role_in(m.camp_id) == Role.LEADER
        for m in target.memberships
    )
