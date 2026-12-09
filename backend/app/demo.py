"""Demo data that exercises every feature: run ``flask seed-demo``.

Covers all roles (including someone who leads one camp and monitors another),
a current, a past and a future camp, children who return to a second camp,
nights with and without a diaper, accidents, stool, every drink type, a full
intake, doctor visits, a new account that must change its password and a
disabled account. Everything is generated from a fixed seed, so it is the same
every time apart from the dates, which follow today.
"""

import random
from datetime import date, time, timedelta

from .extensions import db
from .models import (
    Camp,
    CampMembership,
    DayLog,
    DoctorVisit,
    Drink,
    DrinkKind,
    Enrollment,
    Participant,
    Role,
    Sex,
    User,
    Void,
    VoidOutcome,
)
from .vocabulary import INTAKE_QUESTIONS

PASSWORD = "demo1234"

# email: (name, is_admin, must_change_password, active, description)
DEMO_USERS = {
    "admin@demo.be": ("Ann Admin", True, False, True, "beheerder, ziet alle kampen"),
    "leider@demo.be": (
        "Lars Leider",
        False,
        False,
        True,
        "verantwoordelijke Zomerkamp, monitor Paaskamp",
    ),
    "monitor@demo.be": ("Mona Monitor", False, False, True, "monitor Zomerkamp"),
    "paas@demo.be": ("Pieter Paas", False, False, True, "verantwoordelijke Paaskamp en Herfstkamp"),
    "monitor2@demo.be": ("Mo Mertens", False, False, True, "monitor Paaskamp"),
    "nieuw@demo.be": (
        "Nina Nieuw",
        False,
        True,
        True,
        "moet bij aanmelden een nieuw wachtwoord kiezen",
    ),
    "oud@demo.be": ("Oscar Oud", False, False, False, "uitgeschakeld, kan niet aanmelden"),
}

# first name, last name, sex, age, wears a diaper at night
CHILDREN = {
    "noor": ("Noor", "Peeters", Sex.GIRL, 9, False),
    "lucas": ("Lucas", "Janssens", Sex.BOY, 8, False),
    "fien": ("Fien", "Maes", Sex.GIRL, 11, False),
    "mats": ("Mats", "Willems", Sex.BOY, 10, False),
    "lotte": ("Lotte", "Claes", Sex.GIRL, 7, True),
    "emma": ("Emma", "Wouters", Sex.GIRL, 10, False),
}

TEXT_ANSWERS = {
    "night_wetting_time": ["Vroeg in de nacht", "Rond 3 uur", "Wisselend"],
    "day_wetting_time": ["Na school", "Tijdens het spelen", "Vooral 's middags"],
    "previous_treatments": ["Plaswekker gedurende 3 maanden", "Desmopressine", "Geen"],
    "since_last_consult": ["Iets minder natte nachten", "Geen verandering"],
    "current_therapy": ["Plaswekker", "Geen"],
    "medication": ["Geen", "Desmopressine 120 µg"],
    "neurodevelopmental_signs": ["Geen", "ADHD vastgesteld"],
    "developmental_history": ["Geen bijzonderheden"],
    "drink_types": ["Water en melk", "Veel frisdrank", "Vooral water"],
    "medical_history": ["Geen", "Twee keer urineweginfectie"],
    "family_history": ["Vader plaste bed tot 10 jaar", "Geen"],
    "day_training_start": ["2 jaar", "2,5 jaar"],
    "night_training_start": ["3 jaar", "4 jaar"],
}

DAY_REMARKS = [
    "Moe na de dagtocht, vroeg gaan slapen.",
    "Vergat 's middags te drinken, herinnerd om 15 uur.",
    "Wou 's avonds niet meer drinken.",
    "Plaswekker ging af maar werd niet wakker.",
]


def reset() -> None:
    """Delete every row, keeping the schema (and Alembic's version table)."""
    for table in reversed(db.metadata.sorted_tables):
        db.session.execute(table.delete())
    db.session.commit()


def seed(today: date) -> None:
    rng = random.Random(42)

    users: dict[str, User] = {}
    for email, (name, is_admin, must_change, active, _) in DEMO_USERS.items():
        user = User(
            email=email,
            name=name,
            is_admin=is_admin,
            must_change_password=must_change,
            active=active,
        )
        user.set_password(PASSWORD)
        users[email] = user
        db.session.add(user)

    summer = Camp(
        name="Zomerkamp Droog",
        start_date=today - timedelta(days=2),
        end_date=today + timedelta(days=4),
        location="De Kluis, Bertem",
        beaker_weight_g=112,
    )
    easter = Camp(
        name="Paaskamp",
        start_date=date(today.year - 1, 4, 7),
        end_date=date(today.year - 1, 4, 11),
        location="Hoeve Ter Linden",
        beaker_weight_g=95,
    )
    autumn = Camp(
        name="Herfstkamp",
        start_date=today + timedelta(days=60),
        end_date=today + timedelta(days=64),
        beaker_weight_g=112,
    )
    db.session.add_all([summer, easter, autumn])

    for email, camp, role in [
        ("leider@demo.be", summer, Role.LEADER),
        ("monitor@demo.be", summer, Role.MONITOR),
        ("oud@demo.be", summer, Role.MONITOR),
        ("leider@demo.be", easter, Role.MONITOR),
        ("paas@demo.be", easter, Role.LEADER),
        ("monitor2@demo.be", easter, Role.MONITOR),
        ("paas@demo.be", autumn, Role.LEADER),
        ("nieuw@demo.be", autumn, Role.MONITOR),
    ]:
        db.session.add(CampMembership(user=users[email], camp=camp, role=role))

    children = {
        key: Participant(
            first_name=first,
            last_name=last,
            sex=sex,
            birth_date=date(summer.start_date.year - age, rng.randint(1, 12), rng.randint(1, 28)),
        )
        for key, (first, last, sex, age, _) in CHILDREN.items()
    }
    diaper = {key for key, child in CHILDREN.items() if child[4]}
    leader = users["leider@demo.be"]

    # Current camp: data up to now, today only until the afternoon.
    for key in ["noor", "lucas", "fien", "mats", "lotte"]:
        enrollment = enroll(rng, children[key], summer)
        for day in summer.days:
            if day > today:
                break
            seed_day(rng, enrollment, day, key in diaper, partial=day == today)
        enrollment.doctor_visits.append(
            DoctorVisit(
                date=summer.start_date,
                summary="Intakegesprek met ouders. Start met plaswekker en drinkschema.",
            )
        )
        if today > summer.start_date:
            enrollment.doctor_visits.append(
                DoctorVisit(
                    date=today - timedelta(days=1),
                    summary=(
                        "Tussentijdse opvolging. Nachtelijke diurese stabiel.\n"
                        "Drinkmomenten in de voormiddag verder aanmoedigen."
                    ),
                )
            )

    # A child enrolled without birth date or any measurements: empty states and unknown EBC.
    db.session.add(
        Enrollment(participant=Participant(first_name="Jules", last_name="Dubois"), camp=summer)
    )

    # Past camp, complete: three children came back for the summer camp.
    for key in ["noor", "lucas", "fien", "emma"]:
        enrollment = enroll(rng, children[key], easter)
        for day in easter.days:
            seed_day(rng, enrollment, day, key in diaper, partial=False)
        enrollment.doctor_visits.append(
            DoctorVisit(date=easter.end_date, summary="Eindgesprek. Verder met plaswekker thuis.")
        )

    db.session.flush()
    for log in db.session.query(DayLog):
        for entry in [*log.voids, *log.drinks]:
            entry.created_by_id = leader.id
    db.session.commit()


def enroll(rng: random.Random, child: Participant, camp: Camp) -> Enrollment:
    age = camp.start_date.year - child.birth_date.year if child.birth_date else 9
    enrollment = Enrollment(
        participant=child,
        camp=camp,
        weight_kg=round(20 + age * 3 + rng.random() * 5, 1),
        height_cm=round(110 + age * 5 + rng.random() * 8),
        notes=rng.choice([None, "Slaapt in de bovenste stapelbed.", "Allergisch voor noten."]),
        intake=intake_answers(rng),
    )
    db.session.add(enrollment)
    return enrollment


def intake_answers(rng: random.Random) -> dict[str, object]:
    answers: dict[str, object] = {}
    for key, q in INTAKE_QUESTIONS.items():
        if rng.random() < 0.1:
            continue  # leave some questions open, as in real life
        if q.type == "yesno":
            answers[key] = rng.random() < 0.35
        elif q.type == "number":
            answers[key] = rng.randint(1, 7)
        elif q.type == "choice":
            answers[key] = rng.choice(q.options)
        else:
            answers[key] = rng.choice(TEXT_ANSWERS.get(key, ["Niet gekend"]))
    answers["nocturnal_enuresis"] = True
    return answers


def seed_day(
    rng: random.Random, enrollment: Enrollment, day: date, diaper: bool, partial: bool
) -> None:
    tare = enrollment.camp.beaker_weight_g
    alarm = rng.random() < 0.8
    log = DayLog(
        enrollment=enrollment,
        date=day,
        alarm_used=alarm,
        alarm_count=rng.randint(0, 3) if alarm else None,
        night_wet_count=rng.choice([0, 0, 0, 1, 1, 2]),
        wet_diaper=diaper and rng.random() < 0.7,
        dry_diaper_g=45 if diaper else None,
        wet_diaper_g=45 + rng.randint(30, 260) if diaper else None,
        remarks=rng.choice(DAY_REMARKS) if rng.random() < 0.3 else None,
    )

    last_hour = 14 if partial else 21
    for i, hour in enumerate(range(7, last_hour + 1, 2)):
        roll = rng.random()
        if i > 0 and roll < 0.1:
            # Accident: usually nothing to weigh, sometimes caught in the beaker anyway.
            outcome = rng.choice(list(VoidOutcome)[1:])
            measured = tare + rng.randint(20, 80) if roll < 0.03 else None
            note = "Te laat naar het toilet." if roll < 0.05 else None
        else:
            outcome = VoidOutcome.TOILET
            measured = tare + rng.randint(80, 280)
            note = "Moest aangemaand worden." if roll > 0.95 else None
        log.voids.append(
            Void(
                time=time(hour, rng.randint(0, 59)),
                measured_g=measured,
                tare_g=tare,
                outcome=outcome,
                faeces=rng.random() < 0.12,
                is_morning=i == 0,
                note=note,
            )
        )

    for hour in range(8, last_hour + 1, 2):
        kind = (
            DrinkKind.MILK
            if hour == 8
            else rng.choice(
                [DrinkKind.WATER] * 5
                + [DrinkKind.GOOD, DrinkKind.SPARKLING, DrinkKind.COFFEE_TEA, DrinkKind.OTHER]
            )
        )
        log.drinks.append(
            Drink(
                time=time(hour, rng.choice([0, 0, 15, 30])),
                volume_ml=rng.choice([100, 150, 200, 250, 330]),
                kind=kind,
                note="Halve beker gemorst." if rng.random() < 0.04 else None,
            )
        )
    db.session.add(log)
