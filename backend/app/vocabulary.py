"""Dutch labels for enum values and the intake questionnaire.

This is the single place where these labels live: the frontend fetches them
from ``/api/meta`` and the Excel export uses them directly. To add an intake
question, add it here; it is stored in ``Enrollment.intake`` under its key.
"""

from dataclasses import asdict, dataclass, field
from typing import Literal

from .models import DrinkKind, Role, Sex, VoidOutcome

ROLE_LABELS = {Role.MONITOR: "Monitor", Role.LEADER: "Vakantieverantwoordelijke"}

SEX_LABELS = {Sex.BOY: "Jongen", Sex.GIRL: "Meisje"}

VOID_OUTCOME_LABELS = {
    VoidOutcome.TOILET: "Op toilet",
    VoidOutcome.DROPS: "Druppels",
    VoidOutcome.SPOT: "Vlekje in onderbroek",
    VoidOutcome.UNDERWEAR_WET: "Onderbroek nat",
    VoidOutcome.OUTERWEAR_WET: "Bovenkleding nat",
    VoidOutcome.SOCKS_WET: "Kousen nat",
    VoidOutcome.OUTERWEAR_SOCKS_WET: "Bovenkleding en kousen nat",
}

DRINK_KIND_LABELS = {
    DrinkKind.WATER: "Water",
    DrinkKind.GOOD: "Andere goede drank",
    DrinkKind.SPARKLING: "Bruisend",
    DrinkKind.MILK: "Melk",
    DrinkKind.COFFEE_TEA: "Koffie/thee",
    DrinkKind.OTHER: "Andere",
}

QuestionType = Literal["yesno", "number", "text", "choice"]


@dataclass(frozen=True)
class Question:
    key: str
    label: str
    type: QuestionType
    options: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Section:
    title: str
    questions: list[Question]


def _yn(key: str, label: str) -> Question:
    return Question(key, label, "yesno")


NIGHT_AMOUNTS = ["Pamper nat", "Bed nat", "Pamper nat, soms bed nat", "Bed en pamper nat"]
DAY_AMOUNTS = [
    "Druppels",
    "Vlekje in onderbroek",
    "Onderbroek nat",
    "Bovenkleding nat",
    "Kousen nat",
    "Bovenkleding en kousen nat",
    "Variërend (druppels tot natte broek)",
    "Variërend (natte broek tot bovenkleding nat)",
]

INTAKE_SECTIONS: list[Section] = [
    Section(
        "Bedplassen",
        [
            _yn("nocturnal_enuresis", "Bedplassen (enuresis nocturna)"),
            Question("nights_per_week", "Aantal natte nachten per week", "number"),
            Question("times_per_night", "Aantal keer per nacht", "number"),
            _yn("wakes_to_void", "Wordt 's nachts wakker om te plassen"),
            Question("night_wetting_time", "Tijdstip in de nacht", "text"),
            _yn("wears_diaper_at_night", "Draagt 's nachts een pamper"),
            Question(
                "night_wetting_amount", "Hoe groot is het urineverlies?", "choice", NIGHT_AMOUNTS
            ),
        ],
    ),
    Section(
        "Broekplassen",
        [
            _yn("daytime_incontinence", "Broekplassen (incontinentie diurna)"),
            Question("days_per_week", "Aantal natte dagen per week", "number"),
            Question("times_per_day", "Aantal keer per dag", "number"),
            Question("day_wetting_time", "Tijdstip", "text"),
            Question("day_wetting_amount", "Hoe groot is het urineverlies?", "choice", DAY_AMOUNTS),
            Question(
                "subjective_progress",
                "Subjectief gevoel van verbetering of verslechtering",
                "choice",
                ["Vooruitgang", "Stabiel", "Achteruitgang"],
            ),
        ],
    ),
    Section(
        "Therapie",
        [
            Question("previous_treatments", "Welke behandelingen al gevolgd?", "text"),
            Question("since_last_consult", "Sinds vorig consult", "text"),
            _yn("day_diary_done", "Dagkalender ingevuld"),
            _yn("night_diary_done", "Nachtkalender ingevuld"),
            _yn("drinking_schedule_followed", "Drinkschema gevolgd"),
            _yn("supervoiding_done", "Superplassen uitgevoerd"),
            Question("current_therapy", "Therapie op dit moment", "text"),
            Question("medication", "Medicatie", "text"),
        ],
    ),
    Section(
        "Symptomen van blaasdysfunctie",
        [
            _yn("dribbling_before_void", "Druppeltjes urineverlies in ondergoed voor het plassen"),
            _yn("dribbling_after_void", "Druppeltjes urineverlies in ondergoed na het plassen"),
            _yn("large_leakage", "Grote hoeveelheid urineverlies in ondergoed"),
            Question("voids_per_day", "Aantal plasjes per dag", "number"),
            Question(
                "leakage_pattern",
                "Intermittent verlies of continue lekkage",
                "choice",
                ["Intermittent", "Continu"],
            ),
            _yn("daytime_incontinence_over_3_5", "Broekplassen ouder dan 3,5 jaar"),
            _yn("urgency", "Plots zeer dringend moeten plassen (urge)"),
            _yn("holding_maneuvers", "Ophoudmaneuvers"),
            _yn("straining", "Persmictie"),
            _yn("frequent_small_voids", "Vaak korte plasjes"),
            _yn("interrupted_stream", "Onderbroken plasstraal"),
            _yn("uti_history", "Urineweginfectie in de voorgeschiedenis"),
            _yn("kidney_disease", "Ziekte of aangeboren afwijking aan de nieren"),
            _yn("urinary_tract_disease", "Ziekte of aangeboren afwijking aan de urinewegen"),
            _yn("spinal_cord_disease", "Ziekte of aangeboren afwijking aan het ruggenmerg"),
        ],
    ),
    Section(
        "Toilethouding en plassen",
        [
            _yn("toilet_at_school", "Gaat op school naar het toilet"),
            _yn("sits_to_void", "Gaat zittend plassen"),
            _yn("takes_time", "Neemt de tijd om te plassen"),
            _yn("stays_until_done", "Blijft zitten tot volledig klaar"),
            _yn("voids_over_seat", "Plast over de toiletbril (meisjes)"),
            _yn("voids_in_stages", "Plast in meerdere tijden"),
        ],
    ),
    Section(
        "Situationele last",
        [
            _yn("giggle_incontinence", "Giggle-incontinentie"),
            _yn("exertion_related", "Inspanningsgebonden"),
            _yn("cough_related", "Urineverlies bij hoesten"),
            _yn("cold_related", "Koudegebonden"),
            _yn("season_related", "Seizoensgebonden"),
        ],
    ),
    Section(
        "Comorbiditeit",
        [
            _yn("constipation", "Constipatie (minder dan 3 keer stoelgang per week)"),
            _yn("encopresis", "Encopresis"),
            _yn("psychological_problems", "Psychologische, gedrags- of psychiatrische problemen"),
            Question("neurodevelopmental_signs", "Aanwijzingen voor ADHD, ADD, autisme, …", "text"),
            Question(
                "developmental_history",
                "Voorgeschiedenis van bewegings- of leerstoornissen, vertraagde ontwikkeling",
                "text",
            ),
        ],
    ),
    Section(
        "Drinkgewoontes",
        [
            _yn("drinks_over_1500", "Drinkt meer dan 1500 ml per dag"),
            Question("drink_types", "Soort drank", "text"),
            _yn("drinks_in_evening", "Drinkt meer dan 1 glas 's avonds"),
            _yn("drinks_at_night", "Drinkt 's nachts"),
        ],
    ),
    Section(
        "Voorgeschiedenis",
        [
            _yn("previously_dry_6_months", "Eerder al 6 maanden droog geweest"),
            Question(
                "age_first_consult", "Leeftijd bij eerste consult voor incontinentie", "number"
            ),
            Question("medical_history", "Medische voorgeschiedenis", "text"),
            Question("family_history", "Familiale anamnese", "text"),
            Question(
                "day_urine_continence_age", "Overdag droog voor urine op leeftijd (jaar)", "number"
            ),
            Question(
                "day_faeces_continence_age",
                "Overdag zindelijk voor stoelgang op leeftijd (jaar)",
                "number",
            ),
            Question("day_training_start", "Zindelijkheidstraining overdag gestart op", "text"),
            Question("night_training_start", "Zindelijkheidstraining 's nachts gestart op", "text"),
        ],
    ),
]

INTAKE_QUESTIONS: dict[str, Question] = {
    q.key: q for section in INTAKE_SECTIONS for q in section.questions
}


def meta() -> dict[str, object]:
    """Everything the frontend needs to render labels and the intake form."""

    def options(labels: dict) -> list[dict[str, str]]:
        return [{"value": k.value, "label": v} for k, v in labels.items()]

    return {
        "roles": options(ROLE_LABELS),
        "sexes": options(SEX_LABELS),
        "void_outcomes": options(VOID_OUTCOME_LABELS),
        "drink_kinds": options(DRINK_KIND_LABELS),
        "intake": [asdict(s) for s in INTAKE_SECTIONS],
    }
