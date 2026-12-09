"""Derived values for a camp day, as on the original "Dag N" spreadsheet tabs.

Abbreviations follow the paper sheet: VV = voided volume, MVV = maximum
voided volume, GVV = average ("gemiddeld") voided volume, EBC = expected
bladder capacity for age.
"""

from dataclasses import asdict, dataclass

from .models import DayLog, VoidOutcome

ENOUGH_FLUID_ML = 1500


def expected_bladder_capacity(age: int | None) -> int | None:
    """EBC in ml: 30 + 30 x age in years (ICCS)."""
    return None if age is None else 30 + 30 * age


def _pct(value: float | None, of: int | None) -> int | None:
    if value is None or not of:
        return None
    return round(value / of * 100)


@dataclass(frozen=True)
class DayStats:
    void_count: int
    total_voided_ml: int
    max_voided_ml: int | None
    avg_voided_ml: float | None
    day_wet_count: int
    wet_pants: bool
    morning_void_ml: int | None
    net_diaper_g: int | None
    nocturnal_urine_ml: int | None
    total_intake_ml: int
    enough_fluid: bool
    ebc_ml: int | None
    max_voided_pct_ebc: int | None
    nocturnal_urine_pct_ebc: int | None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def day_stats(day: DayLog | None, age: int | None) -> DayStats:
    voids = day.voids if day else []
    drinks = day.drinks if day else []

    volumes = [v.volume_ml for v in voids if v.volume_ml is not None]
    morning = [v.volume_ml for v in voids if v.is_morning and v.volume_ml is not None]
    accidents = [v for v in voids if v.outcome != VoidOutcome.TOILET and not v.is_morning]

    net_diaper = None
    if day and day.wet_diaper_g is not None and day.dry_diaper_g is not None:
        net_diaper = day.wet_diaper_g - day.dry_diaper_g

    morning_void = sum(morning) if morning else None
    nocturnal = None
    if net_diaper is not None or morning_void is not None:
        nocturnal = (net_diaper or 0) + (morning_void or 0)

    max_voided = max(volumes) if volumes else None
    total_intake = sum(d.volume_ml for d in drinks)
    ebc = expected_bladder_capacity(age)

    return DayStats(
        void_count=sum(1 for v in voids if v.outcome == VoidOutcome.TOILET),
        total_voided_ml=sum(volumes),
        max_voided_ml=max_voided,
        avg_voided_ml=round(sum(volumes) / len(volumes), 1) if volumes else None,
        day_wet_count=len(accidents),
        wet_pants=bool(accidents),
        morning_void_ml=morning_void,
        net_diaper_g=net_diaper,
        nocturnal_urine_ml=nocturnal,
        total_intake_ml=total_intake,
        enough_fluid=total_intake > ENOUGH_FLUID_ML,
        ebc_ml=ebc,
        max_voided_pct_ebc=_pct(max_voided, ebc),
        nocturnal_urine_pct_ebc=_pct(nocturnal, ebc),
    )
