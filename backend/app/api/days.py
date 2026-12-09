"""Measurements for one child on one camp day.

Every write returns the full, recalculated day so the client can show the new
totals without a second request.
"""

from datetime import date

from flask import abort
from flask_login import current_user
from sqlalchemy import select

from ..access import get_enrollment
from ..calculations import day_stats
from ..extensions import db
from ..models import DayLog, Drink, Enrollment, Void
from ..schemas import DrinkIn, DrinkOut, NightIn, VoidIn, VoidOut
from . import api, commit, dump_all, parse


def find_day(enrollment: Enrollment, day: date) -> DayLog | None:
    return db.session.scalar(select(DayLog).filter_by(enrollment_id=enrollment.id, date=day))


def get_or_create_day(enrollment: Enrollment, day: date) -> DayLog:
    if day not in enrollment.camp.days:
        abort(404, "Deze dag valt niet binnen het kamp.")
    log = find_day(enrollment, day)
    if log is None:
        log = DayLog(enrollment=enrollment, date=day)
        db.session.add(log)
    return log


def day_json(enrollment: Enrollment, day: date) -> dict:
    log = find_day(enrollment, day)
    night = NightIn.model_validate(log, from_attributes=True) if log else NightIn()
    return {
        "date": day.isoformat(),
        "day_number": enrollment.camp.days.index(day) + 1,
        "night": night.model_dump(mode="json"),
        "voids": dump_all(VoidOut, log.voids if log else []),
        "drinks": dump_all(DrinkOut, log.drinks if log else []),
        "stats": day_stats(log, enrollment.age_at_camp).to_dict(),
    }


@api.get("/enrollments/<int:enrollment_id>/days/<date:day>")
def get_day(enrollment_id: int, day: date) -> dict:
    enrollment = get_enrollment(enrollment_id)
    if day not in enrollment.camp.days:
        abort(404, "Deze dag valt niet binnen het kamp.")
    return day_json(enrollment, day)


@api.put("/enrollments/<int:enrollment_id>/days/<date:day>/night")
def save_night(enrollment_id: int, day: date) -> dict:
    enrollment = get_enrollment(enrollment_id)
    log = get_or_create_day(enrollment, day)
    for field, value in parse(NightIn).model_dump().items():
        setattr(log, field, value)
    commit()
    return day_json(enrollment, day)


@api.post("/enrollments/<int:enrollment_id>/days/<date:day>/voids")
def add_void(enrollment_id: int, day: date) -> tuple[dict, int]:
    enrollment = get_enrollment(enrollment_id)
    log = get_or_create_day(enrollment, day)
    log.voids.append(
        Void(
            **parse(VoidIn).model_dump(),
            tare_g=enrollment.camp.beaker_weight_g,
            created_by_id=current_user.id,
        )
    )
    commit()
    return day_json(enrollment, day), 201


@api.post("/enrollments/<int:enrollment_id>/days/<date:day>/drinks")
def add_drink(enrollment_id: int, day: date) -> tuple[dict, int]:
    enrollment = get_enrollment(enrollment_id)
    log = get_or_create_day(enrollment, day)
    log.drinks.append(Drink(**parse(DrinkIn).model_dump(), created_by_id=current_user.id))
    commit()
    return day_json(enrollment, day), 201


def get_entry[T: (Void, Drink)](model: type[T], entry_id: int) -> tuple[T, Enrollment]:
    entry = db.get_or_404(model, entry_id)
    return entry, get_enrollment(entry.day_log.enrollment_id)


@api.put("/voids/<int:void_id>")
def update_void(void_id: int) -> dict:
    void, enrollment = get_entry(Void, void_id)
    for field, value in parse(VoidIn).model_dump().items():
        setattr(void, field, value)
    commit()
    return day_json(enrollment, void.day_log.date)


@api.delete("/voids/<int:void_id>")
def delete_void(void_id: int) -> dict:
    void, enrollment = get_entry(Void, void_id)
    day = void.day_log.date
    db.session.delete(void)
    commit()
    return day_json(enrollment, day)


@api.put("/drinks/<int:drink_id>")
def update_drink(drink_id: int) -> dict:
    drink, enrollment = get_entry(Drink, drink_id)
    for field, value in parse(DrinkIn).model_dump().items():
        setattr(drink, field, value)
    commit()
    return day_json(enrollment, drink.day_log.date)


@api.delete("/drinks/<int:drink_id>")
def delete_drink(drink_id: int) -> dict:
    drink, enrollment = get_entry(Drink, drink_id)
    day = drink.day_log.date
    db.session.delete(drink)
    commit()
    return day_json(enrollment, day)
