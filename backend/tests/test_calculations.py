from datetime import date, time

from app.calculations import camp_summary, day_stats, expected_bladder_capacity
from app.models import DayLog, Drink, Void, VoidOutcome


def make_day() -> DayLog:
    day = DayLog(date=date(2026, 7, 10), dry_diaper_g=40, wet_diaper_g=190)
    toilet = VoidOutcome.TOILET
    day.voids = [
        Void(
            time=time(7, 0), measured_g=312, tare_g=112, outcome=toilet, is_morning=True
        ),  # 200 ml
        Void(time=time(10, 0), measured_g=262, tare_g=112, outcome=toilet),  # 150 ml
        Void(time=time(13, 0), measured_g=None, tare_g=112, outcome=VoidOutcome.DROPS),
        Void(time=time(16, 0), measured_g=362, tare_g=112, outcome=toilet),  # 250 ml
    ]
    day.drinks = [Drink(time=time(8, 0), volume_ml=800), Drink(time=time(12, 0), volume_ml=750)]
    return day


def test_ebc_follows_iccs_formula() -> None:
    assert expected_bladder_capacity(8) == 270
    assert expected_bladder_capacity(None) is None


def test_day_stats() -> None:
    stats = day_stats(make_day(), age=9)
    assert stats.total_voided_ml == 600
    assert stats.max_voided_ml == 250
    assert stats.avg_voided_ml == 200
    assert stats.void_count == 3
    assert stats.day_wet_count == 1
    assert stats.wet_pants is True
    assert stats.morning_void_ml == 200
    assert stats.net_diaper_g == 150
    assert stats.nocturnal_urine_ml == 350  # net diaper + morning void
    assert stats.total_intake_ml == 1550
    assert stats.enough_fluid is True
    assert stats.ebc_ml == 300
    assert stats.max_voided_pct_ebc == 83


def test_empty_day() -> None:
    stats = day_stats(None, age=None)
    assert stats.max_voided_ml is None
    assert stats.nocturnal_urine_ml is None
    assert stats.enough_fluid is False
    assert stats.ebc_ml is None


def test_camp_summary_ignores_days_without_entries() -> None:
    day = make_day()
    day.night_wet_count = 0
    days = [(day, day_stats(day, age=9)), (None, day_stats(None, age=9))]
    summary = camp_summary(days)
    assert summary.days_recorded == 1
    assert summary.dry_nights == 1
    assert summary.nights_recorded == 1
    assert summary.avg_nocturnal_urine_ml == 350
    assert summary.max_voided_pct_ebc == 83
    assert summary.avg_intake_ml == 1550
    assert summary.days_with_daytime_wetting == 1
