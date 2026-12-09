"""Excel export of one child's camp, for the treating doctors.

Values are written as plain numbers (no formulas) so the file stays correct
however often it is copied, mailed or re-saved.
"""

import io
import re
from datetime import date

from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.worksheet import Worksheet

from .calculations import DayStats, day_stats
from .models import DayLog, Enrollment
from .vocabulary import DRINK_KIND_LABELS, INTAKE_SECTIONS, SEX_LABELS, VOID_OUTCOME_LABELS

TITLE = Font(bold=True, size=14)
HEADING = Font(bold=True, size=12)
BOLD = Font(bold=True)
HEADER_FILL = PatternFill("solid", fgColor="DDE7EC")
WRAP = Alignment(wrap_text=True, vertical="top")


def yes_no(value: bool | None) -> str | None:
    return None if value is None else ("Ja" if value else "Nee")


def fmt_date(value: date | None) -> str | None:
    return value.strftime("%d/%m/%Y") if value else None


def export_filename(enrollment: Enrollment) -> str:
    p = enrollment.participant
    name = re.sub(r"[^\w\- ]", "", f"{p.last_name} {p.first_name}").strip()
    return f"{name} - {enrollment.camp.name} {enrollment.camp.start_date.year}.xlsx"


class SheetWriter:
    """Writes rows top to bottom, keeping track of the current row."""

    def __init__(self, ws: Worksheet, widths: dict[str, int]) -> None:
        self.ws = ws
        self.row = 1
        for column, width in widths.items():
            ws.column_dimensions[column].width = width

    def title(self, text: str) -> None:
        self.ws.cell(self.row, 1, text).font = TITLE
        self.row += 2

    def heading(self, text: str) -> None:
        self.ws.cell(self.row, 1, text).font = HEADING
        self.row += 1

    def pair(self, label: str, value: object, unit: str | None = None) -> None:
        self.ws.cell(self.row, 1, label)
        self.ws.cell(self.row, 2, value)
        if unit and value is not None:
            self.ws.cell(self.row, 3, unit)
        self.row += 1

    def header(self, labels: list[str]) -> None:
        for column, label in enumerate(labels, start=1):
            cell = self.ws.cell(self.row, column, label)
            cell.font = BOLD
            cell.fill = HEADER_FILL
        self.row += 1

    def values(self, values: list[object]) -> None:
        for column, value in enumerate(values, start=1):
            self.ws.cell(self.row, column, value)
        self.row += 1

    def text(self, text: str | None) -> None:
        cell = self.ws.cell(self.row, 1, text or "")
        cell.alignment = WRAP
        self.ws.merge_cells(start_row=self.row, start_column=1, end_row=self.row, end_column=6)
        if text:
            self.ws.row_dimensions[self.row].height = max(15, 15 * (text.count("\n") + 1))
        self.row += 1

    def gap(self) -> None:
        self.row += 1


def write_general(ws: Worksheet, enrollment: Enrollment) -> None:
    p, camp = enrollment.participant, enrollment.camp
    w = SheetWriter(ws, {"A": 34, "B": 28, "C": 8})
    w.title("Algemene informatie")
    w.pair("Voornaam", p.first_name)
    w.pair("Naam", p.last_name)
    w.pair("Geboortedatum", fmt_date(p.birth_date))
    w.pair("Geslacht", SEX_LABELS.get(p.sex) if p.sex else None)
    w.pair("Leeftijd bij start kamp", enrollment.age_at_camp, "jaar")
    w.pair("Gewicht", enrollment.weight_kg, "kg")
    w.pair("Lengte", enrollment.height_cm, "cm")
    w.pair("Verwachte blaascapaciteit (EBC)", day_stats(None, enrollment.age_at_camp).ebc_ml, "ml")
    w.gap()
    w.pair("Kamp", camp.name)
    w.pair("Periode", f"{fmt_date(camp.start_date)} - {fmt_date(camp.end_date)}")
    if camp.location:
        w.pair("Locatie", camp.location)
    if enrollment.notes:
        w.gap()
        w.heading("Opmerkingen")
        w.text(enrollment.notes)


def write_intake(ws: Worksheet, enrollment: Enrollment) -> None:
    answers = enrollment.intake or {}
    w = SheetWriter(ws, {"A": 70, "B": 40})
    w.title("Intake")
    for section in INTAKE_SECTIONS:
        w.heading(section.title)
        for q in section.questions:
            value = answers.get(q.key)
            w.pair(q.label, yes_no(value) if q.type == "yesno" else value)
        w.gap()


def write_day(ws: Worksheet, number: int, day: date, log: DayLog | None, stats: DayStats) -> None:
    w = SheetWriter(ws, {"A": 34, "B": 14, "C": 12, "D": 12, "E": 10, "F": 28, "G": 14, "H": 30})
    w.title(f"Dag {number} op kamp ({fmt_date(day)})")

    w.heading("Afgelopen nacht")
    w.pair("Plaswekker gebruikt", yes_no(log.alarm_used) if log else None)
    w.pair("Hoe vaak is de plaswekker afgegaan", log.alarm_count if log else None)
    w.pair("Frequentie urineverlies 's nachts", log.night_wet_count if log else None)
    w.pair("Natte luier", yes_no(log.wet_diaper) if log else None)
    w.pair("Droog luiergewicht", log.dry_diaper_g if log else None, "g")
    w.pair("Nat luiergewicht", log.wet_diaper_g if log else None, "g")
    w.pair("Netto luiergewicht", stats.net_diaper_g, "g")
    w.pair("Ochtendplas", stats.morning_void_ml, "ml")
    w.pair("Nachtelijke diurese (netto luier + ochtendplas)", stats.nocturnal_urine_ml, "ml")
    w.pair("Nachtelijke diurese t.o.v. EBC", stats.nocturnal_urine_pct_ebc, "%")
    w.gap()

    w.heading("Overdag")
    w.pair("Natte broek gehad", yes_no(stats.wet_pants))
    w.pair("Frequentie urineverlies overdag", stats.day_wet_count)
    w.pair("Aantal keer naar het toilet", stats.void_count)
    w.pair("Voldoende gedronken (> 1,5 l)", yes_no(stats.enough_fluid))
    w.gap()

    w.heading("Plasdagboek")
    w.header(
        [
            "Tijdstip",
            "Gewogen (g)",
            "Beker (g)",
            "VV (ml)",
            "Faeces",
            "Toilet/urineverlies",
            "Nacht/ochtend",
            "Opmerking",
        ]
    )
    for v in log.voids if log else []:
        w.values([
            v.time.strftime("%H:%M"), v.measured_g, v.tare_g if v.measured_g is not None else None,
            v.volume_ml, yes_no(v.faeces), VOID_OUTCOME_LABELS[v.outcome],
            yes_no(v.is_morning), v.note,
        ])  # fmt: skip
    w.gap()
    w.pair("MVV (max. plasvolume)", stats.max_voided_ml, "ml")
    w.pair("GVV (gem. plasvolume)", stats.avg_voided_ml, "ml")
    w.pair("Totale VV", stats.total_voided_ml, "ml")
    w.pair("EBC (verwachte blaascapaciteit)", stats.ebc_ml, "ml")
    w.pair("MVV t.o.v. EBC", stats.max_voided_pct_ebc, "%")
    w.gap()

    w.heading("Vochtinname")
    w.header(["Tijdstip", "Volume (ml)", "Type", "Opmerking"])
    for d in log.drinks if log else []:
        w.values([d.time.strftime("%H:%M"), d.volume_ml, DRINK_KIND_LABELS[d.kind], d.note])
    w.gap()
    w.pair("Totale vochtinname", stats.total_intake_ml, "ml")
    w.gap()

    w.heading("Opmerkingen")
    w.text(log.remarks if log else None)


EVOLUTION_ROWS: list[tuple[str, str]] = [
    ("Nachtelijke diurese (ml)", "nocturnal_urine_ml"),
    ("Natte nachten (frequentie)", "night_wet_count"),
    ("MVV (ml)", "max_voided_ml"),
    ("GVV (ml)", "avg_voided_ml"),
    ("Totale VV (ml)", "total_voided_ml"),
    ("Aantal plassen op toilet", "void_count"),
    ("Urineverlies overdag (frequentie)", "day_wet_count"),
    ("Vochtinname (ml)", "total_intake_ml"),
]


def write_evolution(ws: Worksheet, days: list[tuple[date, DayLog | None, DayStats]]) -> None:
    w = SheetWriter(ws, {"A": 34} | {chr(ord("B") + i): 12 for i in range(len(days))})
    w.title("Evolutie")
    w.header(["Waarde"] + [f"Dag {i}" for i in range(1, len(days) + 1)])
    first_data_row = w.row
    for label, key in EVOLUTION_ROWS:
        row: list[object] = [label]
        for _, log, stats in days:
            if log is None:  # nothing recorded: leave blank rather than a misleading 0
                row.append(None)
            elif key == "night_wet_count":
                row.append(log.night_wet_count if log else None)
            else:
                row.append(getattr(stats, key))
        w.values(row)

    chart = LineChart()
    chart.title = "Nachtelijke diurese, MVV en vochtinname"
    chart.y_axis.title = "ml"
    chart.height, chart.width = 9, 20
    for offset in (0, 2, 7):  # nocturnal urine, MVV, intake
        r = first_data_row + offset
        chart.add_data(
            Reference(ws, min_col=1, max_col=len(days) + 1, min_row=r),
            from_rows=True,
            titles_from_data=True,
        )
    chart.set_categories(
        Reference(ws, min_col=2, max_col=len(days) + 1, min_row=first_data_row - 1)
    )
    ws.add_chart(chart, f"A{w.row + 2}")


def write_doctor_visits(ws: Worksheet, enrollment: Enrollment) -> None:
    w = SheetWriter(ws, {"A": 14, "B": 90})
    w.title("Samenvatting doktersbezoeken")
    w.header(["Datum", "Samenvatting"])
    for visit in enrollment.doctor_visits:
        ws.cell(w.row, 1, fmt_date(visit.date)).alignment = WRAP
        ws.cell(w.row, 2, visit.summary).alignment = WRAP
        w.row += 1


def export_workbook(enrollment: Enrollment) -> bytes:
    wb = Workbook()
    write_general(wb.active, enrollment)
    wb.active.title = "Algemene info"
    write_intake(wb.create_sheet("Intake"), enrollment)

    logs = {d.date: d for d in enrollment.day_logs}
    age = enrollment.age_at_camp
    days = [(day, logs.get(day), day_stats(logs.get(day), age)) for day in enrollment.camp.days]
    for number, (day, log, stats) in enumerate(days, start=1):
        write_day(wb.create_sheet(f"Dag {number}"), number, day, log, stats)

    write_evolution(wb.create_sheet("Evolutie"), days)
    write_doctor_visits(wb.create_sheet("Doktersbezoeken"), enrollment)

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
