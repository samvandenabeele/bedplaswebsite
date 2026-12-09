"""Database models.

A ``Participant`` is a child, independent of any camp. Attending a camp is an
``Enrollment``; everything measured at camp (day logs, voids, drinks, intake,
doctor visits) hangs off the enrollment, so a child can attend several camps.
"""

from __future__ import annotations

import enum
from datetime import UTC, date, datetime, time
from typing import Any

from flask_login import UserMixin
from sqlalchemy import JSON, Enum, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db


def utcnow() -> datetime:
    return datetime.now(UTC)


def str_enum(enum_cls: type[enum.Enum]) -> Enum:
    """Store enums by value as plain strings, portable across databases."""
    return Enum(
        enum_cls,
        native_enum=False,
        length=40,
        values_callable=lambda e: [m.value for m in e],
        validate_strings=True,
    )


class Role(enum.StrEnum):
    MONITOR = "monitor"
    LEADER = "leader"


class Sex(enum.StrEnum):
    BOY = "boy"
    GIRL = "girl"


class VoidOutcome(enum.StrEnum):
    TOILET = "toilet"
    DROPS = "drops"
    SPOT = "spot"
    UNDERWEAR_WET = "underwear_wet"
    OUTERWEAR_WET = "outerwear_wet"
    SOCKS_WET = "socks_wet"
    OUTERWEAR_SOCKS_WET = "outerwear_socks_wet"


class DrinkKind(enum.StrEnum):
    WATER = "water"
    GOOD = "good"
    SPARKLING = "sparkling"
    MILK = "milk"
    COFFEE_TEA = "coffee_tea"
    OTHER = "other"


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(default=utcnow, onupdate=utcnow)


class User(UserMixin, TimestampMixin, db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(255))
    is_admin: Mapped[bool] = mapped_column(default=False)
    active: Mapped[bool] = mapped_column(default=True)
    must_change_password: Mapped[bool] = mapped_column(default=True)

    memberships: Mapped[list[CampMembership]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )

    @property
    def is_active(self) -> bool:  # used by Flask-Login
        return self.active

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def role_in(self, camp_id: int) -> Role | None:
        return next((m.role for m in self.memberships if m.camp_id == camp_id), None)


class Camp(TimestampMixin, db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    start_date: Mapped[date]
    end_date: Mapped[date]
    location: Mapped[str | None] = mapped_column(String(120))
    beaker_weight_g: Mapped[int] = mapped_column(default=0)

    memberships: Mapped[list[CampMembership]] = relationship(
        back_populates="camp", cascade="all, delete-orphan"
    )
    enrollments: Mapped[list[Enrollment]] = relationship(
        back_populates="camp", cascade="all, delete-orphan"
    )

    @property
    def days(self) -> list[date]:
        count = (self.end_date - self.start_date).days + 1
        return [date.fromordinal(self.start_date.toordinal() + i) for i in range(max(count, 0))]


class CampMembership(db.Model):
    __table_args__ = (UniqueConstraint("user_id", "camp_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"))
    camp_id: Mapped[int] = mapped_column(ForeignKey("camp.id", ondelete="CASCADE"))
    role: Mapped[Role] = mapped_column(str_enum(Role), default=Role.MONITOR)

    user: Mapped[User] = relationship(back_populates="memberships")
    camp: Mapped[Camp] = relationship(back_populates="memberships")


class Participant(TimestampMixin, db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    first_name: Mapped[str] = mapped_column(String(80))
    last_name: Mapped[str] = mapped_column(String(80))
    birth_date: Mapped[date | None]
    sex: Mapped[Sex | None] = mapped_column(str_enum(Sex))

    enrollments: Mapped[list[Enrollment]] = relationship(back_populates="participant")

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"


class Enrollment(TimestampMixin, db.Model):
    __table_args__ = (UniqueConstraint("participant_id", "camp_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    participant_id: Mapped[int] = mapped_column(ForeignKey("participant.id"))
    camp_id: Mapped[int] = mapped_column(ForeignKey("camp.id", ondelete="CASCADE"))
    weight_kg: Mapped[float | None]
    height_cm: Mapped[float | None]
    notes: Mapped[str | None] = mapped_column(Text)
    intake: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)

    participant: Mapped[Participant] = relationship(back_populates="enrollments")
    camp: Mapped[Camp] = relationship(back_populates="enrollments")
    day_logs: Mapped[list[DayLog]] = relationship(
        back_populates="enrollment", cascade="all, delete-orphan", order_by="DayLog.date"
    )
    doctor_visits: Mapped[list[DoctorVisit]] = relationship(
        back_populates="enrollment", cascade="all, delete-orphan", order_by="DoctorVisit.date"
    )

    @property
    def age_at_camp(self) -> int | None:
        """Age in whole years on the first day of camp."""
        born = self.participant.birth_date
        if born is None:
            return None
        start = self.camp.start_date
        return start.year - born.year - ((start.month, start.day) < (born.month, born.day))


class DayLog(TimestampMixin, db.Model):
    """One camp day for one child.

    The night fields describe the night *before* this day, measured in the
    morning, matching the "Ochtend" block of the original paper sheet.
    """

    __table_args__ = (UniqueConstraint("enrollment_id", "date"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    enrollment_id: Mapped[int] = mapped_column(ForeignKey("enrollment.id", ondelete="CASCADE"))
    date: Mapped[date]

    alarm_used: Mapped[bool | None]
    alarm_count: Mapped[int | None]
    night_wet_count: Mapped[int | None]
    wet_diaper: Mapped[bool | None]
    dry_diaper_g: Mapped[int | None]
    wet_diaper_g: Mapped[int | None]
    remarks: Mapped[str | None] = mapped_column(Text)

    enrollment: Mapped[Enrollment] = relationship(back_populates="day_logs")
    voids: Mapped[list[Void]] = relationship(
        back_populates="day_log", cascade="all, delete-orphan", order_by="Void.time"
    )
    drinks: Mapped[list[Drink]] = relationship(
        back_populates="day_log", cascade="all, delete-orphan", order_by="Drink.time"
    )


class Void(TimestampMixin, db.Model):
    """A single pee: either on the toilet (weighed) or an accident."""

    id: Mapped[int] = mapped_column(primary_key=True)
    day_log_id: Mapped[int] = mapped_column(ForeignKey("day_log.id", ondelete="CASCADE"))
    time: Mapped[time]
    measured_g: Mapped[int | None]
    tare_g: Mapped[int] = mapped_column(default=0)
    outcome: Mapped[VoidOutcome] = mapped_column(str_enum(VoidOutcome), default=VoidOutcome.TOILET)
    faeces: Mapped[bool] = mapped_column(default=False)
    is_morning: Mapped[bool] = mapped_column(default=False)
    note: Mapped[str | None] = mapped_column(String(255))
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("user.id", ondelete="SET NULL"))

    day_log: Mapped[DayLog] = relationship(back_populates="voids")

    @property
    def volume_ml(self) -> int | None:
        """Urine volume, taking 1 g as 1 ml after subtracting the beaker."""
        if self.measured_g is None:
            return None
        return max(self.measured_g - self.tare_g, 0)


class Drink(TimestampMixin, db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    day_log_id: Mapped[int] = mapped_column(ForeignKey("day_log.id", ondelete="CASCADE"))
    time: Mapped[time]
    volume_ml: Mapped[int]
    kind: Mapped[DrinkKind] = mapped_column(str_enum(DrinkKind), default=DrinkKind.WATER)
    note: Mapped[str | None] = mapped_column(String(255))
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("user.id", ondelete="SET NULL"))

    day_log: Mapped[DayLog] = relationship(back_populates="drinks")


class DoctorVisit(TimestampMixin, db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    enrollment_id: Mapped[int] = mapped_column(ForeignKey("enrollment.id", ondelete="CASCADE"))
    date: Mapped[date]
    summary: Mapped[str] = mapped_column(Text)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("user.id", ondelete="SET NULL"))

    enrollment: Mapped[Enrollment] = relationship(back_populates="doctor_visits")
