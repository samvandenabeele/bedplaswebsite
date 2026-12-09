# bedplassite v2

## doel van de website

Deze website wordt gebouwd ter ondersteuning van een zomerkamp. Op dat zomerkamp gaan er allemaal kindjes met een bed- en broekplasproblematiek. Om ze hiermee te helpen, laten we ze op gestructureerde momenten x aantal bekers water drinken, en meten we (in gewicht, in een maatbeker die op een weegschaal geplaatst word) hoeveel ze plassen.

Tot nu toe gebeurde het bijhouden van data altijd op papier, en werd die data dan 's nachts in een excel geschoven. Dit duurde echter lang, en zorgde voor veel menselijke fouten. Dat is niet leuk voor ons, maar ook niet voor de artsen die de kinderen opvolgen en rekenen op onze vergaarde data.

Om een beetje te weten wat er allemaal wordt bijgehouden, heb ik je het originele xlsx bestand gegeven. Hier kan je eerst uit leren wat er allemaal wordt bijgehouden en berekend. Als je meer data wil bijhouden mag dat altijd, we willen zo veel mogelijk data.

Op het einde van het kamp wil ik terug bestanden kunnen exporteren voor elk kind individueel, zodat we die kunnen bezorgen aan de doctoren.

Houdt er voor beide deze dingen rekening mee dat de excel waarschijnlijk een beetje, of veel, kapot is door het herhaaldelijk delen en verplaatsen ervan. Zo ontbreken er waarschijnlijk formules.

## technisch aspect

maak de backend met flask. Maak de frontend met react (vite) en gebruik tailwind voor de styling. Maak alles productie-klaar, inclusief docker containers die gepushed worden naar de registry (zoals in de workflow). Gebruik een passende database.

Voorzie een goed gebruikerssysteem. Ik wil ook dezelfde site kunnen gebruiken voor meerdere kampen. Voorzie daarvoor drie rollen.

1. monitoren: kan enkel aan zijn eigen kamp(en), en kan enkel data toevoegen, aanpassen en verwijderen voor die kampen
2. Vakantieverantwoordelijke: Beheert 1 of meerdere kampen waar die aan toegevoegd is door de admin. Die kan hieraan bestaande of nieuwe monitoren toevoegen. Kan ook nieuwe of bestaande deelnemers toevoegen aan dat kamp. BELANGRIJK: iemand kan vakantieverantwoordelijke zijn voor het ene kamp en gewone monitor voor het andere
3. admin: kan alles wat de vakantieverantwoordelijke kan, voor alle kampen. Kan ook nieuwe kampen maken, en vakantieverantwoordelijken toevoegen of monitoren tot vakantieverantwoordelijke promoveren voor bepaalde kampen.

Geef me ook een gemakkelijke manier om de site te testen en zelf aan de site bij te dragen eens je klaar bent.

Vermijdt ook dingen zelf te doen waar dat niet nodig is. Gebruik bijvoorbeeld geen ruwe sql prompts maar een tussenlaag zoals sqlalchemy. Pas dit principe ook toe op andere aspecten.

Schrijf de code volledig engelstalig, maar maak de ui nederlands.
