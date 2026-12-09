"""Request and response shapes, validated with Pydantic.

Updates use PUT semantics: the client sends the complete object, so the same
input model serves create and update.
"""

from datetime import date, time
from typing import Annotated, Any, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from .models import DrinkKind, Role, Sex, VoidOutcome
from .vocabulary import INTAKE_QUESTIONS

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Note = Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=255)]
LongText = Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=20_000)]
Password = Annotated[str, StringConstraints(min_length=8, max_length=200)]


class In(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- auth & users -----------------------------------------------------------


class LoginIn(In):
    email: EmailStr
    password: str
    remember: bool = False


class PasswordChangeIn(In):
    current_password: str
    new_password: Password


class UserCreateIn(In):
    email: EmailStr
    name: Name
    is_admin: bool = False
    camp_id: int | None = None
    role: Role = Role.MONITOR


class UserUpdateIn(In):
    email: EmailStr
    name: Name
    is_admin: bool
    active: bool


class MembershipOut(Out):
    camp_id: int
    role: Role


class UserOut(Out):
    id: int
    email: str
    name: str
    is_admin: bool
    active: bool
    must_change_password: bool
    memberships: list[MembershipOut]


class UserBriefOut(Out):
    id: int
    email: str
    name: str


# --- camps ------------------------------------------------------------------


class CampIn(In):
    name: Name
    start_date: date
    end_date: date
    location: Note = None
    beaker_weight_g: int = Field(default=0, ge=0, le=2000)

    @model_validator(mode="after")
    def check_dates(self) -> Self:
        if self.end_date < self.start_date:
            raise ValueError("De einddatum ligt voor de startdatum.")
        if (self.end_date - self.start_date).days > 60:
            raise ValueError("Een kamp duurt maximaal 60 dagen.")
        return self


class CampOut(Out):
    id: int
    name: str
    start_date: date
    end_date: date
    location: str | None
    beaker_weight_g: int
    days: list[date]


class MemberIn(In):
    user_id: int
    role: Role = Role.MONITOR


class MemberRoleIn(In):
    role: Role


# --- participants -----------------------------------------------------------


class ParticipantIn(In):
    first_name: Name
    last_name: Name
    birth_date: date | None = None
    sex: Sex | None = None

    @field_validator("birth_date")
    @classmethod
    def not_in_future(cls, value: date | None) -> date | None:
        if value and value > date.today():
            raise ValueError("De geboortedatum ligt in de toekomst.")
        return value


class ParticipantOut(Out):
    id: int
    first_name: str
    last_name: str
    birth_date: date | None
    sex: Sex | None


class EnrollmentDetailsIn(In):
    weight_kg: float | None = Field(default=None, gt=0, lt=200)
    height_cm: float | None = Field(default=None, gt=0, lt=250)
    notes: LongText = None


class EnrollmentCreateIn(EnrollmentDetailsIn):
    """Enrol an existing participant (participant_id) or a new one (participant)."""

    participant_id: int | None = None
    participant: ParticipantIn | None = None

    @model_validator(mode="after")
    def exactly_one(self) -> Self:
        if (self.participant_id is None) == (self.participant is None):
            raise ValueError("Kies een bestaande deelnemer of maak een nieuwe aan.")
        return self


class EnrollmentOut(Out):
    id: int
    camp_id: int
    participant: ParticipantOut
    weight_kg: float | None
    height_cm: float | None
    notes: str | None
    age_at_camp: int | None


class IntakeIn(In):
    answers: dict[str, bool | int | float | str | None]

    @field_validator("answers")
    @classmethod
    def known_questions(cls, answers: dict[str, Any]) -> dict[str, Any]:
        cleaned: dict[str, Any] = {}
        for key, value in answers.items():
            question = INTAKE_QUESTIONS.get(key)
            if question is None:
                raise ValueError(f"Onbekende vraag: {key}")
            if value is None or value == "":
                continue
            expected = {"yesno": bool, "number": (int, float), "text": str, "choice": str}
            if not isinstance(value, expected[question.type]) or (
                question.type == "number" and isinstance(value, bool)
            ):
                raise ValueError(f"Ongeldig antwoord voor: {question.label}")
            if question.type == "choice" and value not in question.options:
                raise ValueError(f"Ongeldige keuze voor: {question.label}")
            cleaned[key] = value
        return cleaned


class DoctorVisitIn(In):
    date: date
    summary: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20_000)
    ]


class DoctorVisitOut(Out):
    id: int
    date: date
    summary: str


# --- daily measurements -----------------------------------------------------


class NightIn(In):
    alarm_used: bool | None = None
    alarm_count: int | None = Field(default=None, ge=0, le=20)
    night_wet_count: int | None = Field(default=None, ge=0, le=20)
    wet_diaper: bool | None = None
    dry_diaper_g: int | None = Field(default=None, ge=0, le=2000)
    wet_diaper_g: int | None = Field(default=None, ge=0, le=5000)
    remarks: LongText = None


class VoidIn(In):
    time: time
    measured_g: int | None = Field(default=None, ge=0, le=5000)
    outcome: VoidOutcome = VoidOutcome.TOILET
    faeces: bool = False
    is_morning: bool = False
    note: Note = None


class VoidOut(Out):
    id: int
    time: time
    measured_g: int | None
    tare_g: int
    volume_ml: int | None
    outcome: VoidOutcome
    faeces: bool
    is_morning: bool
    note: str | None


class DrinkIn(In):
    time: time
    volume_ml: int = Field(gt=0, le=3000)
    kind: DrinkKind = DrinkKind.WATER
    note: Note = None


class DrinkOut(Out):
    id: int
    time: time
    volume_ml: int
    kind: DrinkKind
    note: str | None
