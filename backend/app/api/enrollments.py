import io
import zipfile
from datetime import date

from flask import abort, request, send_file
from flask_login import current_user
from sqlalchemy import or_, select

from ..access import can_manage_camp, get_camp, get_enrollment, require_any_leader
from ..calculations import day_stats
from ..export import export_filename, export_workbook
from ..extensions import db
from ..models import DoctorVisit, Enrollment, Participant
from ..schemas import (
    DoctorVisitIn,
    DoctorVisitOut,
    EnrollmentCreateIn,
    EnrollmentDetailsIn,
    EnrollmentOut,
    IntakeIn,
    ParticipantIn,
    ParticipantOut,
)
from . import api, commit, dump, dump_all, parse

# --- participants -----------------------------------------------------------


@api.get("/participants")
def search_participants() -> list[dict]:
    require_any_leader()
    query = select(Participant).order_by(Participant.last_name, Participant.first_name).limit(20)
    if q := request.args.get("q", "").strip():
        pattern = f"%{q}%"
        full_name = Participant.first_name + " " + Participant.last_name
        query = query.where(or_(full_name.ilike(pattern), Participant.last_name.ilike(pattern)))
    return dump_all(ParticipantOut, list(db.session.scalars(query)))


@api.put("/participants/<int:participant_id>")
def update_participant(participant_id: int) -> dict:
    participant = db.get_or_404(Participant, participant_id)
    if not any(can_manage_camp(current_user, e.camp_id) for e in participant.enrollments):
        abort(403, "Je kan deze deelnemer niet aanpassen.")
    for field, value in parse(ParticipantIn).model_dump().items():
        setattr(participant, field, value)
    commit()
    return dump(ParticipantOut, participant)


# --- enrollments ------------------------------------------------------------


def today_summary(enrollment: Enrollment) -> dict | None:
    today = date.today()
    if today not in enrollment.camp.days:
        return None
    day = next((d for d in enrollment.day_logs if d.date == today), None)
    stats = day_stats(day, enrollment.age_at_camp)
    last_void = max((v.time for v in day.voids), default=None) if day else None
    return {
        "void_count": stats.void_count,
        "day_wet_count": stats.day_wet_count,
        "total_intake_ml": stats.total_intake_ml,
        "last_void_time": last_void.isoformat(timespec="minutes") if last_void else None,
    }


@api.get("/camps/<int:camp_id>/enrollments")
def list_enrollments(camp_id: int) -> list[dict]:
    camp = get_camp(camp_id)
    enrollments = sorted(
        camp.enrollments, key=lambda e: (e.participant.first_name, e.participant.last_name)
    )
    return [dump(EnrollmentOut, e) | {"today": today_summary(e)} for e in enrollments]


@api.post("/camps/<int:camp_id>/enrollments")
def create_enrollment(camp_id: int) -> tuple[dict, int]:
    camp = get_camp(camp_id, manage=True)
    data = parse(EnrollmentCreateIn)
    if data.participant is not None:
        participant = Participant(**data.participant.model_dump())
    else:
        participant = db.get_or_404(Participant, data.participant_id)
        if any(e.camp_id == camp.id for e in participant.enrollments):
            abort(409, f"{participant.full_name} is al ingeschreven voor dit kamp.")
    enrollment = Enrollment(
        camp=camp,
        participant=participant,
        **data.model_dump(include={"weight_kg", "height_cm", "notes"}),
    )
    db.session.add(enrollment)
    commit()
    return dump(EnrollmentOut, enrollment), 201


@api.get("/enrollments/<int:enrollment_id>")
def get_enrollment_detail(enrollment_id: int) -> dict:
    return dump(EnrollmentOut, get_enrollment(enrollment_id))


@api.put("/enrollments/<int:enrollment_id>")
def update_enrollment(enrollment_id: int) -> dict:
    enrollment = get_enrollment(enrollment_id)
    for field, value in parse(EnrollmentDetailsIn).model_dump().items():
        setattr(enrollment, field, value)
    commit()
    return dump(EnrollmentOut, enrollment)


@api.delete("/enrollments/<int:enrollment_id>")
def delete_enrollment(enrollment_id: int) -> tuple[str, int]:
    db.session.delete(get_enrollment(enrollment_id, manage=True))
    commit()
    return "", 204


# --- intake & doctor visits -------------------------------------------------


@api.get("/enrollments/<int:enrollment_id>/intake")
def get_intake(enrollment_id: int) -> dict:
    return {"answers": get_enrollment(enrollment_id).intake or {}}


@api.put("/enrollments/<int:enrollment_id>/intake")
def save_intake(enrollment_id: int) -> dict:
    enrollment = get_enrollment(enrollment_id)
    enrollment.intake = parse(IntakeIn).answers
    commit()
    return {"answers": enrollment.intake}


@api.get("/enrollments/<int:enrollment_id>/doctor-visits")
def list_doctor_visits(enrollment_id: int) -> list[dict]:
    return dump_all(DoctorVisitOut, get_enrollment(enrollment_id).doctor_visits)


@api.post("/enrollments/<int:enrollment_id>/doctor-visits")
def create_doctor_visit(enrollment_id: int) -> tuple[dict, int]:
    enrollment = get_enrollment(enrollment_id)
    visit = DoctorVisit(**parse(DoctorVisitIn).model_dump(), created_by_id=current_user.id)
    enrollment.doctor_visits.append(visit)
    commit()
    return dump(DoctorVisitOut, visit), 201


def get_visit(visit_id: int) -> DoctorVisit:
    visit = db.get_or_404(DoctorVisit, visit_id)
    get_enrollment(visit.enrollment_id)
    return visit


@api.put("/doctor-visits/<int:visit_id>")
def update_doctor_visit(visit_id: int) -> dict:
    visit = get_visit(visit_id)
    for field, value in parse(DoctorVisitIn).model_dump().items():
        setattr(visit, field, value)
    commit()
    return dump(DoctorVisitOut, visit)


@api.delete("/doctor-visits/<int:visit_id>")
def delete_doctor_visit(visit_id: int) -> tuple[str, int]:
    db.session.delete(get_visit(visit_id))
    commit()
    return "", 204


# --- evolution & export -----------------------------------------------------


@api.get("/enrollments/<int:enrollment_id>/evolution")
def evolution(enrollment_id: int) -> list[dict]:
    enrollment = get_enrollment(enrollment_id)
    logs = {d.date: d for d in enrollment.day_logs}
    return [
        {"date": day.isoformat(), "day_number": i, "has_data": day in logs}
        | day_stats(logs.get(day), enrollment.age_at_camp).to_dict()
        for i, day in enumerate(enrollment.camp.days, start=1)
    ]


XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@api.get("/enrollments/<int:enrollment_id>/export.xlsx")
def export_enrollment(enrollment_id: int):  # type: ignore[no-untyped-def]
    enrollment = get_enrollment(enrollment_id, manage=True)
    return send_file(
        io.BytesIO(export_workbook(enrollment)),
        mimetype=XLSX,
        as_attachment=True,
        download_name=export_filename(enrollment),
    )


@api.get("/camps/<int:camp_id>/export.zip")
def export_camp(camp_id: int):  # type: ignore[no-untyped-def]
    camp = get_camp(camp_id, manage=True)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for enrollment in camp.enrollments:
            archive.writestr(export_filename(enrollment), export_workbook(enrollment))
    buffer.seek(0)
    return send_file(
        buffer,
        mimetype="application/zip",
        as_attachment=True,
        download_name=f"{camp.name} {camp.start_date.year}.zip",
    )
