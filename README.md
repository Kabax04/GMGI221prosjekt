# Urbane indikatorer: grønt, gatenett og befolkning i Grünerløkka og Nordstrand

*Prosjektoppgave i GMGI221 Automatisering av GIS-prosesser, høsten 2026*
*Jonas Okkenhaug Bratland*

---

**Kort fortalt:** Prosjektet er et verktøy i Python som regner ut urbane indikatorer for bydeler i Oslo: befolkningstetthet og vekst, grøntareal, tilgang til park (i luftlinje og langs gatenettet) og hvordan gatenettet er bygd opp. Verktøyet brukes til å sammenligne en tett indre bydel (Grünerløkka) med en villapreget ytre bydel (Nordstrand), og deretter på alle Oslos 15 bydeler.

Hovedfunnet er at bydelene har nesten like stor andel grønt og nesten lik tilgang til park når man måler langs gatene, selv om Nordstrand har fem ganger så mye grønt per innbygger. For hele Oslo gjelder det samme: tette bydeler har mindre grønt per innbygger, men ikke dårligere tilgang til park. Flere av resultatene snur avhengig av metodevalg, for eksempel om sjø regnes med i bydelsarealet og hvor store grøntområder som regnes som «park».

## Innhold

| Fil | Innhold |
|---|---|
| [`01_datainnsamling.ipynb`](01_datainnsamling.ipynb) | Innlesing, kvalitetskontroll og rensing av alle data. Lagrer rensede lag i `data/mellomresultater/`. |
| [`02_analyse.ipynb`](02_analyse.ipynb) | Befolkning, tetthet og vekst, grøntareal, tilgang til park i luftlinje, forskningsspørsmål 3. |
| [`03_gatenett.ipynb`](03_gatenett.ipynb) | Nettverksmål, gangavstand til park, gangavstand mot luftlinje, interaktivt kart. |
| [`04_alle_bydeler.ipynb`](04_alle_bydeler.ipynb) | Alle indikatorene for alle 15 bydeler med de samme funksjonene. |
| [`funksjoner.py`](funksjoner.py) | Alle funksjonene (41 stk.), med docstrings. Importeres i notatbøkene. |
| [`environment.yml`](environment.yml) | Kursets conda-miljø. |
| [`data/`](data/) | Rådata, OSM-data (`data/osm/`) og mellomresultater (`data/mellomresultater/`). |
| [`figurer/`](figurer/) | Alle figurer og det interaktive kartet. |
| [`plan.md`](plan.md), [`logg.md`](logg.md) | Arbeidsplan og arbeidslogg. |

## Kjøre koden

1. Lag kursets miljø og aktiver det (ingen andre pakker trengs):
   ```bash
   conda env create -f environment.yml
   conda activate gmgi221
   ```
2. Start Jupyter (eller VS Code) fra det aktiverte miljøet. På Windows kan kjernen krasje hvis miljøet ikke er aktivert, fordi DLL-filene til matplotlib og GDAL ikke blir funnet.
3. Kjør notatbøkene i rekkefølge, hver fra start til slutt: `01` → `02` → `03` → `04`.
   - 01–03 bruker data som følger med, og tar noen minutter til sammen.
   - 04 laster ned grøntareal og gatenett for hele Oslo fra OpenStreetMap første gang (20–40 minutter). Dataene lagres i `data/osm/alle_bydeler/`, som ikke er med i innleveringen fordi den er flere hundre MB.
4. Alle valg (bydeler, år, buffer, parkdefinisjon, veityper osv.) står i oppsettcellen øverst i hver notatbok. Analysen kan kjøres for andre bydeler ved å endre `BYDELER` (likt i 01–03), uten å endre koden ellers. OSM-data lastes da ned automatisk.

OSM-dataene som følger med, er lastet ned 28.11.2026. Sett `OPPDATER_DATA = True` i 01 for å laste ned på nytt. Da kan tallene endre seg litt, fordi OSM oppdateres hele tiden.

---

## 1. Introduksjon og forskningsspørsmål

Grøntområder nær boligen har betydning for helse og trivsel, og WHO anbefaler at alle bør bo innen 300 m (luftlinje) fra et grøntområde på minst 0,5–1 ha (WHO, 2016). Oslo vokser, og fortetting kan gi flere innbyggere per grøntområde. Samtidig avgjør gatenettet hvor lett det faktisk er å komme seg til et grøntområde.

Prosjektet sammenligner **Grünerløkka**, en tett indre bydel med kvartalsbebyggelse, og **Nordstrand**, en ytre bydel med mye villabebyggelse og skog. Forskningsspørsmålene er:

1. **Hvor mye grøntareal har bydelene, og hvor stor andel av innbyggerne bor innen 300 m fra en park, målt både i luftlinje og langs gatenettet?**
2. **Hvordan skiller gatenettet seg mellom en tett indre bydel og en villapreget ytre bydel?**
3. **Har tett befolkede områder dårligere tilgang til grønt enn spredt befolkede?** (Besvares per 250 m-rute, og per bydel for alle 15 bydeler.)

Indikatorene er:

| Indikator | Mål | Spørsmål |
|---|---|---|
| 1. Grøntareal og tilgang til grønt | Grøntandel av landarealet, grønt per innbygger, andel som bor innen 300 m fra park (luftlinje og gangavstand) | 1, 3 |
| 2. Gatenett | Kryss per km², gatelengde per km², gater per kryss, andel blindveier, gatelengde per kryss | 2 |
| 3. Befolkning | Innbyggere, tetthet per km² land, vekst 2016–2026 | 3 |

## 2. Data og forhåndsbehandling

| Datasett | Kilde | Format og CRS | Lisens | Hentet |
|---|---|---|---|---|
| Befolkning på 250 m-rutenett, 2016 og 2026 | SSB via Geonorge | FileGDB og GeoPackage, EPSG:25833 | NLOD | 26.11.2026 |
| Bydelsgrenser med befolkning 2024 | Kursets forelesningsdata (Oslo kommune) | GeoJSON, EPSG:4326 | – | 26.11.2026 |
| N50 Kartdata, arealdekke (vann og land) | Kartverket via Geonorge | FileGDB, EPSG:25833 | CC BY 4.0 | 28.11.2026 |
| Grøntareal (`leisure=park/garden/playground`, `landuse=grass/forest/recreation_ground`, `natural=wood`) | OpenStreetMap via osmnx | GeoPackage, EPSG:4326 | ODbL | 28.11.2026 |
| Gatenett (`network_type="walk"`), én graf per bydel med 500 m buffer | OpenStreetMap via osmnx 1.9 | GraphML, EPSG:4326 | ODbL | 28.11.2026 |

All analyse gjøres i **EPSG:25833** (ETRS89 / UTM sone 33N). Kvalitetskontrollen er gjort for hvert lag i `01_datainnsamling.ipynb`, og til slutt leses alle lagrede lag inn igjen og kontrolleres samlet. De viktigste funnene og hvordan de er håndtert:

- **Rutenettene er ulike fra år til år.** Rute-ID-en er tekst i 2016 og heltall i 2026, og kolonnene er forskjellige. ID-en gjøres om til heltall, og det kontrolleres at den stemmer med plasseringen av ruta. SSB tar bare med ruter der det bor noen, så årene slås sammen slik at ruter som bare finnes det ene året, får 0 innbyggere det andre året.
- **Sentrum og Marka har 0 innbyggere i bydelsfilen**, men flere tusen ifølge rutenettet. Rutenettet brukes derfor som eneste befolkningskilde.
- **Bydelspolygonene går ut i sjøen.** Nordstrand er 38 % vann, og Gamle Oslo og Frogner 40–50 %. Vann (havflate, innsjø og elv) trekkes fra med N50 arealdekke, og **landarealet** brukes i alt som regnes per km². Smale striper som blir igjen der grensene ikke stemmer helt (117 biter, 526 m²), fjernes.
- **osmnx returnerer hele OSM-objekter** som berører området. Skogen Svartskog på andre siden av fjorden alene er 16 km². Grøntarealet klippes til analyseområdet (fra 27,7 til 8,8 km²), punkter fjernes, og overlappende flater slås sammen (1,7 % overlapp).
- **Gatenettet må hentes per bydel.** `graph_from_polygon()` beholder bare den største sammenhengende delen av nettet, så med to adskilte områder forsvant Grünerløkka uten feilmelding.
- **`project_graph()` velger UTM sone 32 for Oslo** hvis ikke koordinatsystemet angis. Det angis derfor alltid eksplisitt.
- **Gangnettet har hver gate i begge retninger**, så grafen gjøres urettet før lengder summeres.
- **Fortau er ofte tegnet som egne linjer i Grünerløkka**, og Nordstrand har mange innkjørsler (`service`). Nettverksmålene regnes derfor både for hele gangnettet og for «bare gater».
- **Ruter som krysser en bydelsgrense** (21 % av rutene) deles med grensene, og befolkningen fordeles etter andel av rutas *landareal*.

OSM-dataene lagres første gang de lastes ned, og leses deretter fra fil. Det gjør notatbøkene raske og resultatene gjentakbare.

## 3. Metode

Alle steg er funksjoner i `funksjoner.py`, og notatbøkene kaller dem i løkker over bydelene. Metodene bygger på kursets forelesninger (overlay, romlig kobling, buffer, aggregering, nærmeste nabo, OSM og nettverksanalyse, statiske og interaktive kart).

**Befolkning (indikator 3).** Rutenettet legges over bydelene på land (`overlay`). Hver rutedel får befolkning i forhold til sin andel av rutas landareal (`fordel_befolkning()`), og tallene summeres per bydel. Tetthet = innbyggere per km² land. Vekst = endring 2016–2026 i prosent.

**Grøntareal (indikator 1a).** Grøntarealet fra OSM (sammenslått, uten overlapp) legges over bydelene på land (`gront_per_bydel()`), og andelen av landarealet og m² per innbygger regnes ut.

**Tilgang til park (indikator 1b).** En «park» er her et sammenhengende område på minst 0,5 ha med parker, hager, friområder eller skog (`velg_parker()`). Gressflater, lekeplasser og områder merket `access=private` er ikke med. Parker i bufferen rundt bydelen teller også.

- *Luftlinje:* avstanden fra midten av hver rutedel til nærmeste park (`sjoin_nearest`, `avstand_til_naermeste()`).
- *Gangavstand:* noder i gangnettet innenfor 20 m fra en park regnes som innganger (`parkinnganger()`). Korteste vei fra alle innganger til alle noder regnes ut på én gang med `networkx.multi_source_dijkstra_path_length()`. Midten av hver rutedel kobles til nærmeste node (`osmnx.nearest_nodes`), men ikke til noder som bare ligger på motortrafikkveier (`gangavstand_til_park()`).
- Andelen innbyggere innen 300 m vektes med befolkningen i hver rutedel (`andel_innen()`).

**Gatenett (indikator 2).** Grafen klippes til bydelen på land (`klipp_graf()`). Nettverksmålene regnes ut for hele gangnettet og for «bare gater», der fortau, stier, trapper, sykkelveier og service-veier er fjernet (`fjern_veityper()`). Et kryss er en node der minst tre gater møtes (`nettverksmaal()`).

**Sammenheng (spørsmål 3).** Spearmans rangkorrelasjon mellom tetthet og avstand til park, per rute (n = 326 ruter) og per bydel (n = 15).

## 4. Resultater

### Indikatorer for de to bydelene (2026)

| | Grünerløkka | Nordstrand |
|---|---|---|
| Innbyggere | 67 300 | 56 000 |
| Vekst 2016–2026 | 18,7 % | 10,2 % |
| Landareal | 4,7 km² | 16,9 km² (+ 10,2 km² sjø) |
| Tetthet (innbyggere per km² land) | 14 200 | 3 300 |
| Grøntareal (% av land) | 21 % | 23 % |
| Grønt per innbygger | 15 m² | 70 m² |
| Bor innen 300 m fra park ≥ 0,5 ha, luftlinje | 90 % | 84 % |
| Bor innen 300 m fra park ≥ 0,5 ha, gangavstand | 65 % | 64 % |
| Gjennomsnittlig gangavstand til park | 230 m | 253 m |
| Median omveisfaktor (gang / luftlinje) | 1,48 | 1,64 |
| Kryss per km², alle gangveier / bare gater | 1024 / 80 | 468 / 31 |
| Gatelengde per kryss, bare gater | 169 m | 275 m |
| Andel blindveier, alle gangveier / bare gater | 14 % / 14 % | 34 % / 18 % |

![Indikatorer per bydel](figurer/indikatorer_stolper.png)

### Grøntareal og tilgang til park (spørsmål 1)

Andelen grønt er nesten lik, men fordi Grünerløkka er over fire ganger så tett befolket, har hver innbygger der bare en femdel så mye grønt. Grønt i Grünerløkka er mest opparbeidede parker (Tøyenparken, Botanisk hage, Sofienbergparken), mens tre firedeler av grøntet i Nordstrand er skog (Ekebergskogen, Lambertseterskogen, Brannfjellskogen).

![Avstand til park i luftlinje](figurer/kart_avstand_park.png)

Målt i luftlinje bor 90 % i Grünerløkka og 84 % i Nordstrand innen 300 m fra en park. **Langs gatene faller andelen til 65 % og 64 %**, og forskjellen mellom bydelene forsvinner nesten. Omveisfaktoren er høyere i Nordstrand.

![Gangavstand til park](figurer/kart_gangavstand_park.png)

![Gangavstand mot luftlinje](figurer/gang_mot_luftlinje.png)

Resultatet er følsomt for hva som regnes som park. Med parker på minst 5 ha snur rangeringen: da bor 51 % i Grünerløkka og 63 % i Nordstrand innen 300 m i luftlinje.

### Gatenettet (spørsmål 2)

![Nettverksmål](figurer/nettverksmaal_stolper.png)

Grünerløkka har et mye tettere og mer finmasket gatenett: over dobbelt så mange kryss per km² (bare gater) og kortere gatestykker mellom kryssene. Nordstrand har flere blindveier, særlig når innkjørsler og stier er med. Hele gangnettet overdriver forskjellen mye, fordi fortauene i Grünerløkka er tegnet som egne linjer.

### Tetthet og tilgang til grønt (spørsmål 3)

![Tetthet mot avstand til park per rute](figurer/sp3_tetthet_mot_avstand_park.png)

Per rute er det en **svak positiv sammenheng** mellom tetthet og avstand til park (Spearmans ρ ≈ 0,3 i begge bydelene): tettere ruter ligger i snitt litt lenger fra en park. Men de tetteste rutene i Grünerløkka ligger nesten alle innen 300 m, mens spredt bebygde ruter i Nordstrand kan ligge 300–600 m unna.

![Befolkningsendring](figurer/kart_befolkningsendring.png)

Veksten i Grünerløkka er konsentrert i noen få ruter rundt Løren og Hasle, mens Nordstrand har jevn og liten vekst.

### Alle bydeler

`04_alle_bydeler.ipynb` kjører de samme funksjonene for alle 15 bydeler. Tallene for Grünerløkka og Nordstrand blir de samme som i 02 og 03.

![Indikatorer for alle bydeler](figurer/alle_bydeler_kart.png)

De indre bydelene er tette, har lite grønt per innbygger og et finmasket gatenett. Den største veksten ligger i en ring øst for sentrum (Gamle Oslo 25 %, Bjerke 24 %, Grünerløkka 19 %). Grønt per innbygger varierer fra 8 m² (St. Hanshaugen) til 230 m² (Søndre Nordstrand).

![Tilgang til park for alle bydeler](figurer/alle_bydeler_tilgang_park.png)

Langs gatene har drabantbyene Grorud, Søndre Nordstrand og Alna best tilgang til park (87–91 %), mens vestkanten har dårligst: Frogner (46 %), Ullern (49 %) og Vestre Aker (54 %). Grünerløkka og Nordstrand er nummer 11 og 12 av 15.

![Tetthet og tilgang til grønt per bydel](figurer/alle_bydeler_sp3.png)

På bydelsnivå synker grønt per innbygger sterkt med tettheten (Spearmans ρ = −0,88, n = 15), men andelen som bor innen 300 m gangavstand fra en park har ingen sammenheng med tettheten (ρ = 0,00).

Det interaktive kartet [`figurer/interaktivt_kart_gangavstand.html`](figurer/interaktivt_kart_gangavstand.html) viser gangavstand og luftlinje for hver rutedel, sammen med parkene. Det åpnes i en nettleser.

## 5. Diskusjon

**Spørsmål 1.** De to bydelene har like stor andel grønt, men svært ulikt grønt per innbygger, og grøntet er av ulik type: byparker i Grünerløkka, skog i Nordstrand. Tilgangen til park er god i begge målt i luftlinje, men langs gatene bor bare to av tre innen 300 m fra en park på minst 0,5 ha. WHO-anbefalingen er formulert i luftlinje, og overvurderer derfor hvor lett tilgangen faktisk er. At Grünerløkka scorer like godt som Nordstrand på tilgang, skyldes at mange mellomstore parker ligger spredt mellom boligene. Men med så mange flere innbyggere per park vil parkene i Grünerløkka være mye mer brukt.

**Spørsmål 2.** Grünerløkka har et finmasket nett med korte kvartaler og få blindveier, typisk for indre by. Nordstrand har et grovere nett med lengre avstand mellom kryssene og flere blindveier, typisk for villaområder. Det gir seg utslag i omveisfaktoren: i Nordstrand må man gå lenger i forhold til luftlinjen for å nå en park.

**Spørsmål 3.** Tette områder har *mindre grønt per innbygger*, men ikke *dårligere tilgang* til en park. Per rute er det en svak tendens til at tettere områder ligger lenger fra park, og mellom bydelene er det ingen sammenheng mellom tetthet og tilgang. Det er *hvor* parkene ligger som betyr mest: drabantbyene i øst og sør er planlagt med grøntdrag og skog tett på boligene, mens villaområdene på vestkanten har mye privat grønt, men få offentlige parker innen gangavstand. Den lille, tette indre byen har altså parker nær folk, men parkene må deles av svært mange.

**Metodevalgene betyr mye.** Tre valg endret konklusjonen underveis: (1) uten å trekke fra sjøen ville Nordstrand hatt 14,5 % grønt, og Grünerløkka ville sett grønnest ut, (2) med parker på minst 5 ha i stedet for 0,5 ha snur rangeringen på tilgang, og (3) med hele gangnettet i stedet for bare gater blir forskjellen i nettverksmål mye større. Resultatene må derfor alltid leses sammen med definisjonene.

## 6. Refleksjon: antakelser, skjevheter og usikkerhet

- **OSM er ikke komplett.** Private hager er stort sett ikke tegnet inn, så villabydeler som Nordstrand har mer grønt enn OSM viser, men det er ikke grønt som er åpent for alle. Hvor nøye grøntområder, fortau og stier er tegnet inn, varierer mellom områder, avhengig av hvem som har kartlagt.
- **Hva som er «grønt» og «park»** er et valg. Gress og skog teller med i grøntandelen, men ikke alt er like brukbart. Parkdefinisjonen følger WHO, men følsomhetstesten viser at resultatet avhenger av minstestørrelsen.
- **Befolkningen antas jevnt fordelt** innenfor hver 250 m-rute, og avstander måles fra midten av rutedelen. For de som faktisk bor i ruta, kan avstanden avvike med opptil ca. 177 m.
- **Gangavstanden** bygger på at nærmeste node representerer hele ruta. Noen rutedeler som ligger inntil en park, får lang gangavstand fordi nærmeste node ligger på andre siden av en barriere. Parkinnganger er alle noder innenfor 20 m fra parken, uten hensyn til gjerder og porter.
- **Bydelsgrenser og ruter (MAUP).** Resultatene avhenger av inndelingen. Ruter som krysser grensen, fordeles etter areal, og midtpunktmetoden ga 1–4 % færre innbyggere. Grenseeffekter er dempet med 500 m buffer for grønt og gatenett, men grønt og gater rett utenfor bufferen er ikke med.
- **To tidspunkter** (2016 og 2026) viser endring, ikke en trend, og befolkningen 2024 i bydelsfilen og rutenettet 2026 er fra ulike år.
- **N50 er generalisert** (målestokk 1 : 50 000), så kystlinjen og dermed landarealet er omtrentlig.
- **OSM-dataene er hentet 28.11.2026**, mens befolkningen gjelder 1.1.2026. Nye parker eller gater bygd i mellomtiden kan gi små avvik.
- **Korrelasjon er ikke årsak.** Sammenhengen i spørsmål 3 er svak og sier ikke noe om hvorfor.

## 7. Utover kravene

- Gangavstand langs nettet for alle rutedeler på én gang med `networkx.multi_source_dijkstra_path_length()`, og sammenligning med luftlinje (omveisfaktor).
- Korrigering for sjø med N50 arealdekke, og fordeling av befolkning etter landareal i ruter som krysser bydelsgrensen.
- Følsomhetstest for parkdefinisjonen, og nettverksmål for to varianter av gatenettet.
- Hele analysen kjørt for alle 15 bydeler med de samme funksjonene (`04_alle_bydeler.ipynb`).
- Robust nedlasting fra OSM med lagring og nye forsøk når Overpass-serveren er overbelastet.

## Kodekvalitet

`funksjoner.py` og notatbøkene er sjekket med `pycodestyle` (PEP8, maks linjelengde 99 tegn, som PEP8 åpner for) og `pyflakes` uten avvik. Alle funksjoner har docstrings.

## Referanser

- WHO Regional Office for Europe (2016). *Urban green spaces and health: a review of evidence.* Copenhagen: WHO.
- Boeing, G. (2017). OSMnx: New methods for acquiring, constructing, analyzing, and visualizing complex street networks. *Computers, Environment and Urban Systems*, 65, 126–139.
- SSB: Befolkning på rutenett 250 m (via Geonorge). Kartverket: N50 Kartdata (via Geonorge). OpenStreetMap-bidragsytere (ODbL).

## Bruk av KI

*(Fylles ut av Jonas.)*
