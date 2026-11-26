# GMGI221 prosjekt - Urbane indikatorer

*Jonas Okkenhaug Bratland*

---

## Plan

Tema: Urbane indikatorer: grønt, gatenett og befolkningstetthet i Grünerløkka og Nordstrand.

Mål: A–E nær fullt (17–20 / 26–30), F 3–6. Totalt ca. 105–115 av 120.

### Forskningsspørsmål
1. Hvor mye grøntareal har bydelene, og hvor stor andel av innbyggerne bor innen 300 m fra en park, målt både i luftlinje og langs gatenettet?
2. Hvordan skiller gatenettverket seg mellom en tett indre bydel og en villapreget ytre bydel?
3. Har tett befolkede områder dårligere tilgang til grønt enn spredt befolkede? (Besvares per 250 m-rute, ikke per bydel. To bydeler gir ingen sammenheng.)

### Datasett / kilder
- Bydelsgrenser og befolkning 2024 (fra kurset).
- SSB befolkning på 250 m-rutenett 2023 (fra kurset) + ett eldre år (f.eks. 2015) fra SSB/Geonorge. **Sjekk tidlig at det finnes.**
  - Reserve: befolkning per bydel over tid fra Oslo kommunes statistikkbank.
- OSM grøntareal (`leisure=park/garden/playground`, `landuse=grass/forest/recreation_ground`, `natural=wood`). Taggene er en parameter.
- OSM gatenett via osmnx 1.9 (`network_type="walk"`).
- Dokumenter for hver kilde: hvor den kommer fra, lisens, nedlastingsdato og CRS.

### Datakvalitet og behandling (kriterium A)
- Alt projiseres til EPSG:25833 før areal og avstand. Sjekk CRS på alle lag med en egen funksjon.
- Kontroll per lag: tomme og ugyldige geometrier (`make_valid`), duplikater, manglende verdier, bydelsnavn med `ü` og skjulte mellomrom (`strip()`).
- Grøntpolygoner som overlapper (f.eks. gress inni park) slås sammen (`union_all`/dissolve) før areal regnes, ellers telles de dobbelt. Rapporter hvor mye overlappet utgjorde.
- Punkt- og linjeobjekter fra OSM filtreres bort fra grøntlaget.
- Rutenettruter som krysser bydelsgrensen: fordel befolkning etter arealandel (eller bruk sentroiden, og forklar valget).
- Mellomresultater lagres som GeoPackage i `data/mellomresultater/`. Koden leser fra fil hvis den finnes, og laster bare ned på nytt hvis den ikke gjør det (`OPPDATER_DATA = False`).
- Kort tabell i notatboken: antall objekter før og etter rensing per lag.

### Indikatorer og metoder (kriterium B)
1. **Grøntareal og tilgang til grønt**
   - Andel grønt per bydel og m² grønt per innbygger (overlay/clip + aggregering).
   - Andel innbyggere innen 300 m fra park: buffer rundt parker + romlig kobling mot rutenettet.
   - Samme mål langs gatenettet: korteste vei fra rutesentroide til nærmeste parkinngang (osmnx). Sammenlign med luftlinje.
2. **Gatenett** (osmnx 1.9)
   - Kryss per km², gatelengde per km², gjennomsnittlig lengde på gatestykke, andel blindveier (`basic_stats`).
   - Kvartalsstørrelse via `polygonize` på gatelinjene hvis tiden strekker til. Ellers gater per kryss.
3. **Befolkningstetthet og vekst**
   - Innbyggere per km² per bydel og per rute, og endring mellom to år (tabellkobling på rute-ID).
   - Per rute: tetthet mot avstand til nærmeste park (nærmeste nabo) → spredningsplott og korrelasjon. Svarer på spørsmål 3.

### Visualisering (kriterium C)
- Kart side om side (underplott) for de to bydelene med **felles fargeskala** og samme målestokk.
- Alle figurer har tittel, tegnforklaring, enheter og kilde. Bakgrunnskart med contextily.
- Søylediagram som sammenligner indikatorene, spredningsplott for spørsmål 3, histogram over avstand til park.
- Ett interaktivt kart (`explore()`/folium) med grønt, buffere og rutenett som lag man kan slå av og på.
- Hver figur er knyttet til et forskningsspørsmål og lagres i `figurer/`.

### Kodekvalitet og gjentakbarhet (kriterium D)
- `funksjoner.py`: alle funksjoner med docstrings (parametere, returverdi, eksempel). Ingen logikk kopieres mellom celler.
- Øverst i `analyse.ipynb`: én parametercelle (`BYDELER`, `BUFFER_M`, `AAR`, `GRONT_TAGS`, `CRS`). Ingen hardkodede navn lenger ned.
- Alle beregninger går i løkke over `BYDELER` og samles i én tabell med en rad per bydel.
- Test: bytt `BYDELER` til to andre bydeler og kjør på nytt uten andre endringer.
- PEP8: konsekvent navngivning, linjelengde, imports øverst. Gå gjennom til slutt.
- Relative filstier (`pathlib`), så koden kjører på andres maskin.

### Rapport (kriterium E)
README får disse delene:
1. Introduksjon og forskningsspørsmål
2. Data og forhåndsbehandling (inkl. funn fra kvalitetskontrollen)
3. Metode (per indikator, med henvisning til funksjonene)
4. Resultater (figurer med forklaring)
5. Diskusjon: svar på hvert forskningsspørsmål
6. Refleksjon: OSM-dekning og tagging, hva som regnes som grønt, luftlinje mot gangavstand, ruter som krysser bydelsgrensen, MAUP (resultat avhenger av inndeling), at to år ikke er en trend
7. Hvordan kjøre koden (miljø: kursets `environment.yml`) og filoversikt med lenker

Notatboken har Markdown-celler før hvert steg (hva jeg gjør) og etter hvert resultat (hva jeg ser).

### Ekstrapoeng (kriterium F)
Prioritert rekkefølge:
1. Sammenligning av tilgang i luftlinje og langs gatenett: hvor mye overvurderer buffer tilgangen? (Hvis ikke det allerede gir uttelling under B.)
2. Oslo Bysykkel sitt åpne API (GBFS) som ny datakilde: stasjoner per 1000 innbyggere og avstand til nærmeste stasjon.
3. Kjøre alt for alle 15 bydeler og vise rangering (styrker uansett D).

## Arbeidsplan (frist 15/12)
1. **26/11–30/11: Data.** Hent og les alle data, kvalitetskontroll, rensing, CRS, mellomlagring. Parametercelle og `.gitignore`/`.gitkeep` på plass. Sjekk at eldre rutenettår finnes.
2. **1/12–5/12: Indikator 1 og 3.** Få dem til å virke for én bydel, gjør dem om til funksjoner, kjør i løkke for begge. Spredningsplott for spørsmål 3.
3. **6/12–10/12: Indikator 2 og gangavstand.** osmnx-statistikk og korteste vei til park. Alle figurer og det interaktive kartet. Eventuelt F-punkt 2.
4. **11/12–14/12: Ferdigstilling.** Kjør for alle bydeler, skriv rapportdelene, PEP8-gjennomgang. Kjør alt fra start til slutt i rent miljø, lag zip og test at den fungerer.
5. **15/12: Buffer og levering.**

Sjekke mot kriteriene før levering: gå gjennom tabellene i karakterbeskrivelsen og kryss av for 17–20/26–30-kravene punkt for punkt.
