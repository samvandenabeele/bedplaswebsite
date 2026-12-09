"""Excel export of one child's camp, for the treating doctors.

Layout: an overview sheet (summary, a table per day and charts), the intake,
the doctor visits, then one sheet per camp day. Values are written as real
numbers, dates and times (no formulas) so the file stays correct however often
it is copied or re-saved; units live in the number format.
"""

import io
import math
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date

from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.drawing.line import LineProperties
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from .calculations import DayStats, camp_summary, day_stats
from .models import DayLog, Enrollment, VoidOutcome
from .vocabulary import DRINK_KIND_LABELS, INTAKE_SECTIONS, SEX_LABELS, VOID_OUTCOME_LABELS

# Same palette as the website: ink text, straw for pees, lagoon for drinks, raspberry for accidents.
INK, MUTED, LINE, BAND = "17324D", "5E7180", "D3DEDC", "F1F5F4"
STRAW, LAGOON, WET = "A87400", "127C82", "B83262"
FONT = "Calibri"
NO_VALUE = "\u2013"  # en dash, as on the website

ML = '#,##0" ml"'
GRAM = '#,##0" g"'
KG = '0.0" kg"'
CM = '0" cm"'
PCT = "0%"
TIME = "hh:mm"
DATE = "dd/mm/yyyy"
TEXT = "@"
COUNT = "0"

THIN = Side(style="thin", color=LINE)
UNDERLINE = Border(bottom=THIN)
HEADER_FILL = PatternFill("solid", fgColor=INK)
BAND_FILL = PatternFill("solid", fgColor=BAND)

MONTHS = ["januari", "februari", "maart", "april", "mei", "juni", "juli",
          "augustus", "september", "oktober", "november", "december"]  # fmt: skip
WEEKDAYS = ["maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag"]


def font(size: float = 11, bold: bool = False, color: str = INK, italic: bool = False) -> Font:
    return Font(name=FONT, size=size, bold=bold, color=color, italic=italic)


def long_date(value: date, weekday: bool = False) -> str:
    text = f"{value.day} {MONTHS[value.month - 1]} {value.year}"
    return f"{WEEKDAYS[value.weekday()]} {text}" if weekday else text


def yes_no(value: bool | None) -> str | None:
    return None if value is None else ("Ja" if value else "Nee")


def pct(value: int | None) -> float | None:
    return None if value is None else value / 100


def export_filename(enrollment: Enrollment) -> str:
    p = enrollment.participant
    name = re.sub(r"[^\w\- ]", "", f"{p.last_name} {p.first_name}").strip()
    return f"{name} - {enrollment.camp.name} {enrollment.camp.start_date.year}.xlsx"


# --- building blocks ---------------------------------------------------------------


def setup_sheet(
    ws: Worksheet, widths: Sequence[float], title: str, subtitle: str, footer: str
) -> int:
    """Column widths, print settings and the title block. Returns the first free row."""
    for index, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(index)].width = width
    ws.sheet_view.showGridLines = False
    ws.page_setup.orientation = "portrait"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_options.horizontalCentered = True
    ws.page_margins.left = ws.page_margins.right = 0.5
    ws.oddFooter.left.text = footer
    ws.oddFooter.right.text = "Pagina &P van &N"

    ws.cell(1, 1, title).font = font(18, bold=True)
    ws.row_dimensions[1].height = 28
    ws.cell(2, 1, subtitle).font = font(11, color=MUTED)
    return 4


def section(ws: Worksheet, row: int, col: int, span: int, text: str) -> int:
    """A heading with a rule under it, spanning `span` columns."""
    for c in range(col, col + span):
        ws.cell(row, c).border = Border(bottom=Side(style="medium", color=INK))
    ws.cell(row, col, text).font = font(12, bold=True)
    ws.row_dimensions[row].height = 22
    return row + 1


@dataclass(frozen=True)
class Item:
    label: str
    value: object
    fmt: str = TEXT
    highlight: bool = False


def key_values(ws: Worksheet, row: int, col: int, label_span: int, items: list[Item]) -> int:
    """Label/value rows: the label spans `label_span` columns, the value sits right of it."""
    value_col = col + label_span
    for item in items:
        if label_span > 1:
            ws.merge_cells(start_row=row, start_column=col, end_row=row, end_column=value_col - 1)
        for c in range(col, value_col + 1):
            ws.cell(row, c).border = UNDERLINE
        ws.cell(row, col, item.label).font = font(color=MUTED)
        cell = ws.cell(row, value_col, NO_VALUE if item.value is None else item.value)
        cell.font = font(bold=True, color=WET if item.highlight else INK)
        cell.alignment = Alignment(horizontal="right", indent=1)
        if item.value is not None:
            cell.number_format = item.fmt
        ws.row_dimensions[row].height = 18
        row += 1
    return row


@dataclass(frozen=True)
class Column:
    header: str
    fmt: str = TEXT
    span: int = 1
    align: str = "right"


def table(
    ws: Worksheet,
    row: int,
    columns: list[Column],
    rows: list[list[object]],
    empty: str = "Niets genoteerd.",
    accent: Callable[[int, int], str | None] = lambda r, c: None,
) -> int:
    """A banded table starting in column A. `accent(row, col)` may return a font colour."""
    starts, c = [], 1
    for column in columns:
        starts.append(c)
        c += column.span
    last_col = c - 1

    def place(r: int, i: int, value: object) -> None:
        start, column = starts[i], columns[i]
        if column.span > 1:
            ws.merge_cells(
                start_row=r, start_column=start, end_row=r, end_column=start + column.span - 1
            )
        ws.cell(r, start, value)

    for i, column in enumerate(columns):
        place(row, i, column.header)
        ws.cell(row, starts[i]).alignment = Alignment(
            horizontal=column.align, vertical="center", wrap_text=True, indent=pad(column.align)
        )
    for c in range(1, last_col + 1):
        cell = ws.cell(row, c)
        cell.font = font(bold=True, color="FFFFFF")
        cell.fill = HEADER_FILL
    ws.row_dimensions[row].height = 32 if any(len(c.header) > 12 for c in columns) else 20
    row += 1

    if not rows:
        ws.cell(row, 1, empty).font = font(italic=True, color=MUTED)
        return row + 1

    for r, values in enumerate(rows):
        for i, value in enumerate(values):
            place(row, i, value)
        for i, column in enumerate(columns):
            for c in range(starts[i], starts[i] + column.span):
                cell = ws.cell(row, c)
                cell.border = UNDERLINE
                if r % 2:
                    cell.fill = BAND_FILL
            cell = ws.cell(row, starts[i])
            cell.font = font(color=accent(r, i) or INK, bold=accent(r, i) is not None)
            cell.alignment = Alignment(
                horizontal=column.align, vertical="top", wrap_text=True, indent=pad(column.align)
            )
            if values[i] is None:
                cell.value = NO_VALUE
                cell.font = font(color=MUTED)
            else:
                cell.number_format = column.fmt
        ws.row_dimensions[row].height = 18
        row += 1
    return row


def pad(align: str) -> int:
    """A small inset so right-aligned numbers never touch left-aligned text next to them."""
    return 0 if align == "center" else 1


def text_height(text: str, chars_per_line: int) -> float:
    lines = sum(max(1, math.ceil(len(line) / chars_per_line)) for line in text.split("\n"))
    return max(18, 15 * lines + 4)


# --- sheets --------------------------------------------------------------------------


DayRow = tuple[date, DayLog | None, DayStats]

OVERVIEW_COLUMNS = [
    Column("Dag", COUNT, align="center"),
    Column("Datum", DATE, align="center"),
    Column("Keer nat 's nachts", COUNT, align="center"),
    Column("Nachtelijke diurese", ML),
    Column("t.o.v. EBC", PCT),
    Column("MVV", ML),
    Column("t.o.v. EBC", PCT),
    Column("GVV", ML),
    Column("Totaal geplast", ML),
    Column("Naar het toilet", COUNT, align="center"),
    Column("Urineverlies overdag", COUNT, align="center"),
    Column("Vochtinname", ML),
]


def write_overview(
    ws: Worksheet, enrollment: Enrollment, days: list[DayRow], chart_ws: Worksheet
) -> None:
    p, camp = enrollment.participant, enrollment.camp
    where = f" in {camp.location}" if camp.location else ""
    row = setup_sheet(
        ws,
        [6, 12, 10, 12, 14, 11, 9, 11, 11, 10, 12, 14],
        p.full_name,
        f"{camp.name}{where}, {long_date(camp.start_date)} tot {long_date(camp.end_date)}",
        p.full_name,
    )
    ebc = days[0][2].ebc_ml if days else None
    summary = camp_summary([(log, stats) for _, log, stats in days])

    section(ws, row, 1, 5, "Kind")
    section(ws, row, 7, 6, "Samenvatting van het kamp")
    left = key_values(ws, row + 1, 1, 4, [
        Item("Geboortedatum", p.birth_date, DATE),
        Item("Geslacht", SEX_LABELS.get(p.sex) if p.sex else None),
        Item("Leeftijd bij start kamp", enrollment.age_at_camp, '0" jaar"'),
        Item("Gewicht", enrollment.weight_kg, KG),
        Item("Lengte", enrollment.height_cm, CM),
        Item("Verwachte blaascapaciteit (EBC)", ebc, ML),
    ])  # fmt: skip
    nights = (
        f"{summary.dry_nights} van {summary.nights_recorded}" if summary.nights_recorded else None
    )
    right = key_values(ws, row + 1, 7, 5, [
        Item("Dagen met metingen", f"{summary.days_recorded} van {len(days)}"),
        Item("Droge nachten", nights),
        Item("Gemiddelde nachtelijke diurese", summary.avg_nocturnal_urine_ml, ML),
        Item("Grootste plas (MVV)", summary.max_voided_ml, ML),
        Item("MVV t.o.v. EBC", pct(summary.max_voided_pct_ebc), PCT),
        Item("Gemiddelde vochtinname per dag", summary.avg_intake_ml, ML),
        Item("Dagen met urineverlies overdag", summary.days_with_daytime_wetting, COUNT,
             highlight=summary.days_with_daytime_wetting > 0),
    ])  # fmt: skip
    row = max(left, right) + 1

    if enrollment.notes:
        row = section(ws, row, 1, 12, "Opmerkingen")
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=12)
        cell = ws.cell(row, 1, enrollment.notes)
        cell.font = font()
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[row].height = text_height(enrollment.notes, 110)
        row += 2

    row = section(ws, row, 1, 12, "Per dag")
    rows = []
    for number, (day, log, stats) in enumerate(days, start=1):
        if log is None:  # nothing recorded: blanks, never a misleading 0
            rows.append([number, day] + [None] * 10)
            continue
        rows.append([
            number, day, log.night_wet_count, stats.nocturnal_urine_ml,
            pct(stats.nocturnal_urine_pct_ebc), stats.max_voided_ml, pct(stats.max_voided_pct_ebc),
            stats.avg_voided_ml, stats.total_voided_ml, stats.void_count, stats.day_wet_count,
            stats.total_intake_ml,
        ])  # fmt: skip
    row = table(
        ws,
        row,
        OVERVIEW_COLUMNS,
        rows,
        accent=lambda r, c: WET if c == 10 and rows[r][c] else None,
    )
    ws.cell(row, 1, (
        "VV = plasvolume, MVV = grootste plas, GVV = gemiddelde plas, "
        "EBC = verwachte blaascapaciteit (30 + 30 x leeftijd). "
        "Nachtelijke diurese = netto luiergewicht + ochtendplas."
    )).font = font(9, color=MUTED)  # fmt: skip
    row += 2

    row = section(ws, row, 1, 12, "Grafieken")
    write_chart_data(chart_ws, days, ebc)
    n = len(days)
    ebc_col = 5 if ebc else None
    # Two charts per row, each under half of the table (columns A-F and G-L).
    for anchor, (title, col, color, ref_col) in zip(
        [f"A{row + 1}", f"G{row + 1}", f"A{row + 17}"],
        [
            ("Nachtelijke diurese", 2, INK, ebc_col),
            ("Grootste plas (MVV)", 3, STRAW, ebc_col),
            ("Vochtinname", 4, LAGOON, 6),
        ],
        strict=True,
    ):
        ws.add_chart(line_chart(chart_ws, n, title, col, color, ref_col), anchor)


def write_chart_data(ws: Worksheet, days: list[DayRow], ebc: int | None) -> None:
    """Chart series live on a hidden sheet so the overview table stays readable."""
    ws.append(["Dag", "Nachtelijke diurese", "MVV", "Vochtinname", "EBC", "Streefwaarde 1,5 l"])
    for number, (_, log, stats) in enumerate(days, start=1):
        has = log is not None
        ws.append([
            f"Dag {number}",
            stats.nocturnal_urine_ml if has else None,
            stats.max_voided_ml if has else None,
            stats.total_intake_ml if has else None,
            ebc,
            1500,
        ])  # fmt: skip
    ws.sheet_state = "hidden"


def line_chart(
    data: Worksheet, n: int, title: str, col: int, color: str, ref_col: int | None
) -> LineChart:
    chart = LineChart()
    chart.title = title
    chart.title.overlay = False
    chart.height, chart.width = 7.5, 11.6
    chart.legend.position = "b"
    chart.legend.overlay = False
    chart.display_blanks = "gap"
    # openpyxl hides axes unless told otherwise; recent Excel versions honour that.
    chart.x_axis.delete = False
    chart.y_axis.delete = False
    chart.x_axis.title = "Kampdag"
    chart.y_axis.title = "Volume (ml)"
    chart.x_axis.title.overlay = False
    chart.y_axis.title.overlay = False
    chart.y_axis.numFmt = "#,##0"
    chart.y_axis.scaling.min = 0
    chart.y_axis.majorGridlines.spPr = GraphicalProperties(ln=LineProperties(solidFill=LINE))

    chart.add_data(Reference(data, min_col=col, min_row=1, max_row=n + 1), titles_from_data=True)
    if ref_col:
        chart.add_data(
            Reference(data, min_col=ref_col, min_row=1, max_row=n + 1), titles_from_data=True
        )
    chart.set_categories(Reference(data, min_col=1, min_row=2, max_row=n + 1))

    main = chart.series[0]
    main.smooth = False
    main.graphicalProperties.line.solidFill = color
    main.graphicalProperties.line.width = 28575  # 2.25 pt
    main.marker.symbol = "circle"
    main.marker.size = 7
    main.marker.graphicalProperties = GraphicalProperties(solidFill=color)
    # A white ring keeps markers crisp where they sit on the line.
    main.marker.graphicalProperties.line.solidFill = "FFFFFF"
    main.marker.graphicalProperties.line.width = 9525
    if ref_col:
        ref = chart.series[1]
        ref.smooth = False
        ref.marker.symbol = "none"
        ref.graphicalProperties.line.solidFill = MUTED
        ref.graphicalProperties.line.dashStyle = "dash"
        ref.graphicalProperties.line.width = 15875  # 1.25 pt
    return chart


def write_intake(ws: Worksheet, enrollment: Enrollment) -> None:
    name = enrollment.participant.full_name
    row = setup_sheet(ws, [64, 34], "Intake", name, name)
    answers = enrollment.intake or {}
    for s in INTAKE_SECTIONS:
        row = section(ws, row, 1, 2, s.title)
        items = []
        for q in s.questions:
            value = answers.get(q.key)
            items.append(Item(q.label, yes_no(value) if q.type == "yesno" else value, "General"))
        row = key_values(ws, row, 1, 1, items) + 1
    for r in range(4, row):
        label = ws.cell(r, 1)
        if isinstance(label.value, str) and len(label.value) > 60:
            label.alignment = Alignment(wrap_text=True, vertical="top")
            ws.row_dimensions[r].height = text_height(label.value, 62)


def write_doctor_visits(ws: Worksheet, enrollment: Enrollment) -> None:
    name = enrollment.participant.full_name
    row = setup_sheet(ws, [13, 92], "Doktersbezoeken", name, name)
    visits = [[v.date, v.summary] for v in enrollment.doctor_visits]
    start = row
    table(ws, row, [Column("Datum", DATE, align="center"), Column("Samenvatting", align="left")],
          visits, empty="Geen doktersbezoeken genoteerd.")  # fmt: skip
    for offset, (_, summary) in enumerate(visits, start=1):
        ws.row_dimensions[start + offset].height = text_height(summary, 100)


VOID_COLUMNS = [
    Column("Tijdstip", TIME, align="center"),
    Column("Gewogen", GRAM),
    Column("Beker", GRAM),
    Column("Plasvolume", ML),
    Column("Toilet of urineverlies", align="left"),
    Column("Ochtendplas", align="center"),
    Column("Stoelgang", align="center"),
    Column("Opmerking", align="left"),
]
DRINK_COLUMNS = [
    Column("Tijdstip", TIME, align="center"),
    Column("Volume", ML),
    Column("Soort", span=3, align="left"),
    Column("Opmerking", span=3, align="left"),
]


def write_day(
    ws: Worksheet,
    enrollment: Enrollment,
    number: int,
    day: date,
    log: DayLog | None,
    stats: DayStats,
) -> None:
    name = enrollment.participant.full_name
    row = setup_sheet(
        ws,
        [9, 11, 9, 12, 26, 12, 11, 34],
        f"Dag {number}",
        f"{name}, {long_date(day, weekday=True)}",
        name,
    )

    section(ws, row, 1, 4, "Afgelopen nacht")
    section(ws, row, 6, 3, "Overdag")
    left = key_values(ws, row + 1, 1, 3, [
        Item("Plaswekker gebruikt", yes_no(log.alarm_used) if log else None),
        Item("Plaswekker afgegaan", log.alarm_count if log else None, '0" keer"'),
        Item("Keer nat 's nachts", log.night_wet_count if log else None, '0" keer"'),
        Item("Luier nat", yes_no(log.wet_diaper) if log else None),
        Item("Gewicht droge luier", log.dry_diaper_g if log else None, GRAM),
        Item("Gewicht natte luier", log.wet_diaper_g if log else None, GRAM),
        Item("Netto luiergewicht", stats.net_diaper_g, GRAM),
        Item("Ochtendplas", stats.morning_void_ml, ML),
        Item("Nachtelijke diurese", stats.nocturnal_urine_ml, ML),
        Item("Nachtelijke diurese t.o.v. EBC", pct(stats.nocturnal_urine_pct_ebc), PCT),
    ])  # fmt: skip
    right = key_values(ws, row + 1, 6, 2, [
        Item("Grootste plas (MVV)", stats.max_voided_ml, ML),
        Item("MVV t.o.v. EBC", pct(stats.max_voided_pct_ebc), PCT),
        Item("Gemiddelde plas (GVV)", stats.avg_voided_ml, ML),
        Item("Totaal geplast", stats.total_voided_ml, ML),
        Item("Naar het toilet", stats.void_count, '0" keer"'),
        Item("Urineverlies overdag", stats.day_wet_count, '0" keer"', highlight=stats.day_wet_count > 0),
        Item("Vochtinname", stats.total_intake_ml, ML),
        Item("Meer dan 1,5 l gedronken", yes_no(stats.enough_fluid)),
        Item("Verwachte blaascapaciteit", stats.ebc_ml, ML),
    ])  # fmt: skip
    row = max(left, right) + 1

    row = section(ws, row, 1, 8, "Plasdagboek")
    voids = log.voids if log else []
    row = table(
        ws,
        row,
        VOID_COLUMNS,
        [
            [v.time, v.measured_g, v.tare_g if v.measured_g is not None else None, v.volume_ml,
             VOID_OUTCOME_LABELS[v.outcome], "Ja" if v.is_morning else "", "Ja" if v.faeces else "", v.note or ""]
            for v in voids
        ],
        accent=lambda r, c: WET if c == 4 and voids[r].outcome != VoidOutcome.TOILET else None,
    ) + 1  # fmt: skip

    row = section(ws, row, 1, 8, "Vochtinname")
    row = table(
        ws,
        row,
        DRINK_COLUMNS,
        [[d.time, d.volume_ml, DRINK_KIND_LABELS[d.kind], d.note or ""] for d in (log.drinks if log else [])],
    ) + 1  # fmt: skip

    row = section(ws, row, 1, 8, "Opmerkingen")
    remarks = log.remarks if log and log.remarks else None
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=8)
    cell = ws.cell(row, 1, remarks or "Geen opmerkingen.")
    cell.font = font() if remarks else font(italic=True, color=MUTED)
    cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[row].height = text_height(remarks or "", 115)


def export_workbook(enrollment: Enrollment) -> bytes:
    logs = {d.date: d for d in enrollment.day_logs}
    age = enrollment.age_at_camp
    days = [(day, logs.get(day), day_stats(logs.get(day), age)) for day in enrollment.camp.days]

    wb = Workbook()
    overview = wb.active
    overview.title = "Overzicht"
    write_intake(wb.create_sheet("Intake"), enrollment)
    write_doctor_visits(wb.create_sheet("Doktersbezoeken"), enrollment)
    for number, (day, log, stats) in enumerate(days, start=1):
        write_day(wb.create_sheet(f"Dag {number}"), enrollment, number, day, log, stats)
    write_overview(overview, enrollment, days, wb.create_sheet("Grafiekdata"))

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
