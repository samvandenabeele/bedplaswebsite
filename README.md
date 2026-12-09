# Plasdagboek

Webapp om op een bedplaskamp per kind bij te houden hoeveel het drinkt en plast, en dat aan het einde van het kamp per kind als Excel aan de artsen te bezorgen.

- **Backend**: Flask + SQLAlchemy (PostgreSQL in productie, SQLite lokaal), in [backend/](backend/)
- **Frontend**: React + Vite + Tailwind, in [frontend/](frontend/)
- **Productie**: twee Docker-images die de workflow bij elke `v*`-tag naar GHCR pusht

## Snel uitproberen (Docker)

Je hebt enkel Docker nodig.

```bash
docker compose up --build
docker compose exec backend flask seed-demo         # testdata, zie hieronder
# of: docker compose exec backend flask create-admin  # enkel een eigen beheerder
```

Open daarna <http://localhost:8080>.

## Lokaal ontwikkelen

Nodig: [uv](https://docs.astral.sh/uv/) (Python) en Node 24.

```bash
# terminal 1: API op http://localhost:8000
cd backend
uv sync
uv run flask db upgrade
uv run flask seed-demo        # demo-kamp met kinderen en metingen
uv run flask run --debug

# terminal 2: website op http://localhost:5173
cd frontend
npm install
npm run dev
```

### Testdata

`flask seed-demo` vult de site zo dat je elke functie kan nagaan. Alle accounts hebben wachtwoord `demo1234`:

| Account | Wat je ermee test |
|---|---|
| `admin@demo.be` | beheerder: alle kampen, gebruikers beheren, kampen aanmaken en verwijderen |
| `leider@demo.be` | verantwoordelijke van *Zomerkamp Droog*, maar gewone monitor in *Paaskamp* |
| `monitor@demo.be` | monitor van *Zomerkamp Droog*: enkel metingen, geen beheer of export |
| `paas@demo.be` | verantwoordelijke van *Paaskamp* en van het lege *Herfstkamp* |
| `monitor2@demo.be` | monitor van *Paaskamp* |
| `nieuw@demo.be` | moet bij aanmelden eerst een eigen wachtwoord kiezen |
| `oud@demo.be` | uitgeschakeld: aanmelden lukt niet |

Kampen en kinderen:

- **Zomerkamp Droog** loopt van eergisteren tot over vier dagen, zodat "vandaag" altijd een kampdag is. Er zijn metingen tot vandaag 14 uur, met ongelukjes, stoelgang, alle soorten drank, opmerkingen en doktersbezoeken. Lotte draagt 's nachts een luier (luiergewichten, nachtelijke diurese). Jules heeft geen geboortedatum en nog geen metingen (lege schermen, EBC onbekend).
- **Paaskamp** (vorig jaar) is volledig ingevuld. Noor, Lucas en Fien komen terug in het zomerkamp, zo zie je dezelfde deelnemer in twee kampen.
- **Herfstkamp** ligt in de toekomst en is leeg, om kinderen en monitoren toe te voegen.

Opnieuw beginnen met verse testdata, ook als er al gegevens zijn:

```bash
uv run flask seed-demo --reset                                    # lokaal
docker compose exec backend flask seed-demo --reset               # in Docker
```

`--reset` wist **alle** gegevens (na bevestiging). Gebruik het dus nooit op de productieserver.

### Controles

Dezelfde controles draaien op GitHub bij elke push en pull request ([ci.yml](.github/workflows/ci.yml)):

```bash
cd backend  && uv run pytest && uv run ruff check . && uv run ruff format .
cd frontend && npm run lint && npx prettier --write src && npm run build
```

VS Code stelt bij het openen de nuttige extensies voor ([.vscode/extensions.json](.vscode/extensions.json)) en formatteert bij opslaan.

## Hoe het in elkaar zit

### Rollen

Rollen gelden **per kamp**: iemand kan vakantieverantwoordelijke zijn in het ene kamp en monitor in het andere.

| | Monitor | Vakantieverantwoordelijke | Beheerder |
|---|---|---|---|
| Metingen, intake, doktersbezoeken invullen | eigen kampen | eigen kampen | alle kampen |
| Kinderen inschrijven, monitoren toevoegen | | eigen kampen | alle kampen |
| Exporteren naar Excel | | eigen kampen | alle kampen |
| Kampen aanmaken, verantwoordelijken aanstellen | | | ✓ |

Er is geen mailserver nodig. Wie een account aanmaakt of een wachtwoord reset, krijgt één keer een tijdelijk wachtwoord te zien. Bij de eerste aanmelding moet de gebruiker een eigen wachtwoord kiezen. Een verantwoordelijke kan enkel wachtwoorden resetten van monitoren die alleen in zijn of haar kampen werken. De regels staan in [backend/app/access.py](backend/app/access.py).

### Gegevens

- Een **deelnemer** (kind) bestaat los van een kamp. Op een kamp komen is een **inschrijving**, met gewicht, lengte, intake en doktersbezoeken. Zo kan een kind meerdere kampen meedoen zonder dubbele invoer.
- Per kampdag zijn er **plassen** (gewogen in de maatbeker), **dranken** en de gegevens van **de nacht ervoor** (plaswekker, luier).
- Monitoren geven het **brutogewicht** van de beker in. De site trekt het gewicht van de lege beker af (in te stellen per kamp, bewaard per plas).
- De berekeningen (MVV, GVV, nachtelijke diurese, EBC, …) staan op één plek: [backend/app/calculations.py](backend/app/calculations.py), met tests.
- De intakevragen en alle Nederlandse labels staan in [backend/app/vocabulary.py](backend/app/vocabulary.py). Een vraag toevoegen is daar één regel; formulier en export passen zich aan.

Verschillen met de oude Excel:

- **Nachtelijke diurese in Evolutie** verwees naar een lege cel (`C23` in plaats van `E24`). Die wordt nu correct berekend.
- Het **uroflowmetrie-blok** kopieerde enkel de plasdagboekwaarden. Het is weggelaten.
- **Leeftijd** wordt berekend op de eerste kampdag, niet op de dag dat je het bestand opent.
- *Natte broek*, *frequentie urineverlies overdag* en *aantal keer naar toilet* worden afgeleid uit de ingevulde plassen in plaats van apart ingevuld.
- **Extra**: MVV en nachtelijke diurese als percentage van de EBC.
- De export bevat **waarden in plaats van formules**, zodat het bestand niet meer kan breken door kopiëren of doorsturen.

### Een nieuwe versie uitrollen

1. Wijzig je databankmodellen? Maak een migratie: `cd backend && uv run flask db migrate -m "wat er verandert"` en kijk het bestand in `migrations/versions/` na.
2. Tag en push: `git tag v2.1.0 && git push --tags`. De workflow bouwt en pusht beide images.
3. Op de server, met [compose.prod.yml](compose.prod.yml) en een `.env` met `GHCR_OWNER`, `SECRET_KEY` en `POSTGRES_PASSWORD`:

   ```bash
   docker compose -f compose.prod.yml pull
   docker compose -f compose.prod.yml up -d      # migraties lopen automatisch bij het starten
   ```

Zet de site achter HTTPS (bv. Caddy of Traefik). In productie worden sessiecookies enkel over HTTPS verstuurd.
