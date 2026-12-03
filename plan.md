# Plan og arbeidsnotater (GMGI221 prosjekt)

*Jonas Okkenhaug Bratland*

---

## Plan

Tema: Urbane indikatorer: grønt, gatenett og befolkningstetthet i Grünerløkka og Nordstrand.

### Forskningsspørsmål
1. Hvor mye grøntareal har bydelene, og hvor stor andel av innbyggerne bor innen 300 m fra en park, målt både i luftlinje og langs gatenettet?
2. Hvordan skiller gatenettverket seg mellom en tett indre bydel og en villapreget ytre bydel?
3. Har tett befolkede områder dårligere tilgang til grønt enn spredt befolkede? (Besvares per 250 m-rute, ikke per bydel. To bydeler gir ingen sammenheng.)

### Datasett / kilder

| Datasett | Kilde | Fil i `data/` | Format, CRS | Lisens | Hentet |
|---|---|---|---|---|---|
| Befolkning på 250 m-rutenett 2016 | SSB via Geonorge | `befolkning_250m_oslo_2016/` | FileGDB, EPSG:25833 | NLOD | 26.11.2026 |
| Befolkning på 250 m-rutenett 2026 | SSB via Geonorge | `befolkning_250m_oslo_2026/` | GeoPackage, EPSG:25833 | NLOD | 26.11.2026 |
| Bydelsgrenser med befolkning 2024 | Kursets forelesningsdata (Oslo kommune) | `oslo_bydeler/` | GeoJSON, EPSG:4326 | – | 26.11.2026 |
| N50 Kartdata, arealdekke (for vann/land) | Kartverket via Geonorge | `n50_kartdata_oslo/` | FileGDB, EPSG:25833 | CC BY 4.0 | 28.11.2026 |
| Grøntareal (`leisure=park/garden/playground`, `landuse=grass/forest/recreation_ground`, `natural=wood`) | OpenStreetMap via osmnx | `osm/gronnareal_raa.gpkg` | GeoPackage, EPSG:4326 | ODbL | 28.11.2026 |
| Gatenett (`network_type="walk"`), én graf per bydel med buffer | OpenStreetMap via osmnx 1.9 | `osm/gatenett_walk_<bydel>.graphml` | GraphML, EPSG:4326 | ODbL | 28.11.2026 |

- Taggene for grøntareal er en parameter (`GRONT_TAGS`).
- OSM-data lastes bare ned når `OPPDATER_DATA = True`. Ellers leses de lagrede rådataene, slik at resultatene kan gjentas.
- Reserve for befolkning over tid (ikke brukt): Oslo kommunes statistikkbank.

### Datakvalitet og behandling (kriterium A)
- Alt projiseres til EPSG:25833 før areal og avstand. Sjekk CRS på alle lag med en egen funksjon.
- Kontroll per lag: tomme og ugyldige geometrier (`make_valid`), duplikater, manglende verdier, bydelsnavn med `ü` og skjulte mellomrom (`strip()`).
- Grøntpolygoner som overlapper (f.eks. gress inni park) slås sammen (`union_all`/dissolve) før areal regnes, ellers telles de dobbelt. Rapporter hvor mye overlappet utgjorde.
- Punkt- og linjeobjekter fra OSM filtreres bort fra grøntlaget.
- Rutenettruter som krysser bydelsgrensen: fordel befolkning etter arealandel (eller bruk sentroiden, og forklar valget).
- Mellomresultater lagres som GeoPackage i `data/mellomresultater/`. Koden leser fra fil hvis den finnes, og laster bare ned på nytt hvis den ikke gjør det (`OPPDATER_DATA = False`).
- Kort tabell i notatboken: antall objekter før og etter rensing per lag.
- Bydelspolygonene inkluderer sjø (Nordstrand 38 % vann). Vann trekkes fra med N50 Arealdekke, og **landarealet** brukes i alt som regnes per km².
- OSM-objekter klippes til analyseområdet, fordi osmnx returnerer hele objekter som berører området.
- Gatenettet hentes per bydel: `graph_from_polygon()` beholder bare den største sammenhengende delen, så med to adskilte områder forsvant Grünerløkka.
- Gatenettet projiseres eksplisitt til EPSG:25833 (`project_graph()` velger ellers UTM 32) og gjøres urettet før lengder summeres (ellers dobbel lengde).
- Fortau som egne `footway` (Grünerløkka) og mange `service`-veier (Nordstrand) påvirker kryss og gatelengde. Må velge veityper i analysen.

### Status datainnsamling (`01_datainnsamling.ipynb`)
- [x] 1.1 Befolkning på rutenett 2016 og 2026
- [x] 1.2 Bydelsgrenser
- [x] 1.3 Vann og landareal (N50)
- [x] 1.4 Analyseområde med 500 m buffer
- [x] 1.5 Grøntareal fra OSM
- [x] 1.6 Gatenett fra OSM
- [x] 1.7 Samlet kontroll og oversikt (alle lag leses inn igjen fra fil og kontrolleres)

Notatboken er testet fra tom `data/mellomresultater/` og lager alle lagene på nytt uten feil.

### Kjøre koden (utkast)
1. Lag miljøet fra kursets miljøfil og aktiver det:
   `conda env create -f environment.yml` og `conda activate gmgi221`
2. Start Jupyter/VS Code fra det aktiverte miljøet (ellers kan kjernen krasje på Windows).
3. Kjør `01_datainnsamling.ipynb` fra start til slutt. Den leser rådata fra `data/` og lagrer rensede lag i `data/mellomresultater/`. OSM-data leses fra `data/osm/`. Sett `OPPDATER_DATA = True` for å laste dem ned på nytt.
4. Kjør `02_analyse.ipynb`. Den leser bare fra `data/mellomresultater/`, lagrer indikatortabellen (`indikatorer.csv`), rutedelene med avstand og parkene (`analyse.gpkg`) der, og figurene i `figurer/`.
5. Kjør `03_gatenett.ipynb`. Den leser gatenettene fra `data/osm/` og resultatene fra 02, og lagrer `indikatorer_alle.csv`, figurer og det interaktive kartet (`figurer/interaktivt_kart_gangavstand.html`, åpnes i nettleser).

Bydeler, buffer, tagger og filstier endres i oppsettcellen øverst i notatbøkene. `BYDELER` må være lik i alle tre.

### Status analyse (`02_analyse.ipynb`)
- [x] 2.1 Befolkning, tetthet og vekst (indikator 3)
- [x] 2.2 Grøntareal (indikator 1a)
- [x] 2.3 Tilgang til park i luftlinje (indikator 1b), med følsomhetstest for parkstørrelse
- [x] 2.4 Samletabell
- [x] 2.5 Tetthet mot avstand til park per rute (spørsmål 3)
- [x] 2.6 Figurer (kart side om side med felles skala, stolper, spredningsplott)

### Status gatenett (`03_gatenett.ipynb`)
- [x] 3.1 Nettverksmål (indikator 2) for «alle gangveier» og «bare gater»
- [x] 3.2 Gangavstand til park langs gatenettet
- [x] 3.3 Gangavstand mot luftlinje (omveisfaktor), oppdatert samletabell
- [x] 3.4 Figurer (kart, spredningsplott, stolper)
- [x] 3.5 Interaktivt kart (folium, lagvelger, tooltips)
- [ ] 3.6 Bysykkel (valgfritt, F)

**Valg i analysen:**
- Ruter som krysser bydelsgrensen fordeles etter andel av rutas *landareal* (antar jevnt fordelt befolkning).
- «Park» = park, hage, friområde og skog, sammenhengende områder ≥ 0,5 ha, ikke `access=private` (WHO: ≥ 0,5–1 ha innen 300 m).
- Avstand i luftlinje fra midten av hver rutedel (usikkerhet opptil ca. 177 m).
- Nettverksmål regnes for bydelen på land, både for hele gangnettet og «bare gater» (uten fortau, stier, trapper, sykkelveier og service-veier). Kryss = noder der minst 3 gater møtes.
- Gangavstand: parkinngang = node innenfor 20 m fra park. Korteste vei fra alle innganger med `networkx.multi_source_dijkstra_path_length()`. Ruter kobles ikke til noder som bare ligger på motortrafikkveier.

**Foreløpige hovedfunn (2026):**

| | Grünerløkka | Nordstrand |
|---|---|---|
| Innbyggere | 67 300 | 56 000 |
| Vekst 2016–2026 | 18,7 % | 10,2 % |
| Tetthet (per km² land) | 14 200 | 3 300 |
| Grønt (% av land) | 21 % | 23 % |
| Grønt per innbygger | 15 m² | 70 m² |
| Bor innen 300 m fra park ≥ 0,5 ha (luftlinje) | 90 % | 84 % |
| Bor innen 300 m fra park ≥ 0,5 ha (gangavstand) | 65 % | 64 % |
| Median omveisfaktor | 1,48 | 1,64 |
| Kryss per km² (bare gater) | 80 | 31 |
| Gatelengde per kryss (bare gater) | 169 m | 275 m |
| Andel blindveier (alle gangveier / bare gater) | 14 % / 14 % | 34 % / 18 % |

- Vannkorrigeringen snur grøntandelen: uten den ville Nordstrand hatt 14,5 % og Grünerløkka sett grønnest ut.
- Luftlinje overvurderer tilgangen kraftig. Langs gatene er bydelene nesten like.
- Fortau tegnet som egne linjer gir Grünerløkka over 1000 «kryss» per km² i hele gangnettet. Med bare gater er det 80.
- Tilgangen er følsom for parkstørrelse: med parker ≥ 5 ha snur rangeringen (51 % mot 63 %).
- Spørsmål 3: svak positiv sammenheng mellom tetthet og avstand til park per rute (Spearman ρ ≈ 0,3 i begge bydelene).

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
- Øverst i hver notatbok (`01_datainnsamling.ipynb`, `02_analyse.ipynb`): én parametercelle (`BYDELER`, `BUFFER_M`, `GRONT_TAGS`, `VANNKLASSER`, `CRS` osv.). Ingen hardkodede navn lenger ned.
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
