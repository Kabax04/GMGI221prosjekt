# Arbeidslogg

## 19 Nov

- Valgte oppgave, lagde en enkel plan og oversikt, filstruktur, GH repo.

## 26 Nov

- Forbedret planen mer detaljert, lagde gitignore og satte opp miljøet.
- Kopierte over data jeg trengte fra forelesningsdataene.

    ### Lastet ned rutenett for Oslo fra 2026 og 2016 fra Geonorge.
  - De er begge i 25833.
  - 2026 er i gpkg, 2026 er i gdb, men geopandas kan lese begge.
  - Datasett fra SSB
  - Tilgangsrestriksjoner: Åpne data
  - Brukerrestriksjoner: Lisens
  - Lisens: Norsk lisens for offentlige data (NLOD)

- Satte op egen ipynb til datainnsamling og sjekk, med markdown-celler for å dokumentere hva jeg gjør og hva jeg ser.
- Analyse er i egen ipynb.

    ### Datainnsamling notebook og funksjoner
    - Startet på notebook for datainnsamling og datasjekk. 
    - Lagde funksjoner for å beskrive data, lese rutenett, slå sammen rutenett, sjekke lagene, sjekke geometri og sammenligne.
    - Funksjon for å lagre rensede data i mellomresultater.
    - Skrevet notebooken til å lese inn data, sjekke og rense dem, slå dem sammen og lagre mellomresultater med funksjonene.
    - Notebooken er lett å endre om man vil bruke andre rutenett, som andre årstall.

- Rutenettene for 2016 og 2026 er nå renset og lagret i mellomresultater. De er klare til å brukes i analysen.

## 28 Nov

- Lagde plan for å fullføre punkt 1 (datainnsamling).

    ### Bydelsgrenser (1.2)
    - Funksjoner for å lese bydeler (strip av navn, reprojisering fra 4326 til 25833), velge bydeler med eksakt navn og summere befolkning per bydel fra rutenettet.
    - Rutenettet 2026 avviker under 4 % fra bydelsfilen 2024 for de 15 bydelene.
    - Sentrum og Marka har 0 i bydelsfilen, men folk bor der ifølge rutenettet. Bruker rutenettet som befolkningskilde.
    - 21 % av rutene krysser en bydelsgrense. Må håndteres i analysen.

    ### Analyseområde (1.4)
    - 500 m buffer rundt hver bydel, slått sammen til ett analyseområde for OSM-nedlasting.
    - Bufferne overlapper ikke. Grünerløkka blir mer enn dobbelt så stor med buffer.

    ### Grøntareal fra OSM (1.5)
    - Henter med osmnx.features_from_polygon og tagger. Rådata lagres i data/osm/ med nedlastingsdato, og leses derfra med mindre OPPDATER_DATA = True.
    - osmnx gir hele objekter som berører området (f.eks. Svartskog, 16 km²). Klipper til analyseområdet: fra 27,7 til 8,8 km².
    - Fjernet 161 punkter. Overlapp mellom flater 1,7 %, lagrer også sammenslått versjon.
    - Private hager er stort sett ikke i OSM. Viktig for refleksjonen (villaområder i Nordstrand).

    ### Vann og landareal (1.3)
    - Grøntkartet viste at Nordstrand-polygonet går ut i fjorden.
    - Lastet ned N50 Kartdata for Oslo fra Geonorge (FileGDB, CC BY 4.0). Bruker laget N50_Arealdekke_omrade.
    - Trekker fra Havflate, Innsjø, InnsjøRegulert og Elv. Nordstrand er 38 % vann, Grünerløkka under 1 %.
    - Landarealet lagres og skal brukes i alt som regnes per km².

    ### Gatenett fra OSM (1.6)
    - Henter gangnett (network_type="walk") med osmnx.graph_from_polygon og lagrer som GraphML i data/osm/.
    - Første forsøk for hele analyseområdet ga bare Nordstrand: graph_from_polygon beholder bare den største sammenhengende delen. Henter nå én graf per bydel med buffer.
    - project_graph velger UTM 32 for Oslo hvis ikke CRS angis. Angir EPSG:25833 eksplisitt.
    - Gangnettet har hver gate i begge retninger (dobbel lengde). Gjør grafen urettet før lengder summeres: 546 km i Grünerløkka, 733 km i Nordstrand (med buffer).
    - Grünerløkka har mange fortau tegnet som egne footway, Nordstrand mange service-veier (innkjørsler). Må velge veityper når kryss og gatelengde regnes ut.
    - Overpass-serveren var overbelastet (502) en stund. Løste seg ved å prøve igjen.

    ### Samlet kontroll (1.7)
    - Funksjon som leser alle lag i alle GeoPackage-filene i mellomresultater og lager én kontrolltabell. Alle 13 lag er i EPSG:25833, har innhold og ingen ugyldige eller tomme geometrier.
    - Oversiktskart med befolkning, grønt og gangnett per bydel.
    - Kartet viste smale striper «land» ute i fjorden ved Nordstrand: N50-arealdekket slutter litt innenfor bydelsgrensen. Ny funksjon fjerner biter smalere enn ca. 1 m (areal/omkrets). 117 biter, 526 m² totalt.
    - Testet at notatboken lager alle mellomresultater på nytt fra tom mappe.
    - Oppsummeringstabell over lagene og tre valg som må tas i analysen (grenseruter, hva er «park», hvilke veityper).
    - Punkt 1 i arbeidsplanen er ferdig.

## 2 Des

- Lagde plan for steg 2 (indikator 1 og 3, spørsmål 3) og startet på 02_analyse.ipynb.

    ### Valg
    - Grenseruter fordeles etter andel av rutas landareal (ikke hele ruta, ellers mister kystruter folk til sjøen).
    - Park = park, hage, friområde, skog. Sammenhengende ≥ 0,5 ha, ikke private (WHO-anbefaling, 300 m).
    - Avstand i luftlinje fra midten av rutedelen med sjoin_nearest.

    ### Befolkning (2.1)
    - Fordelingen beholder alle 726 281 innbyggere. Gir 1–4 % flere i bydelene enn midtpunktmetoden.
    - Grünerløkka 67 300 (vekst 18,7 %), Nordstrand 56 000 (10,2 %). Veksten i Grünerløkka er konsentrert rundt Løren/Hasle.
    - Tetthet 14 200 mot 3 300 per km² land.

    ### Grøntareal (2.2)
    - Grøntandel 21 % mot 23 %. Uten vannkorrigering ville Nordstrand fått 14,5 %, så korrigeringen snur konklusjonen.
    - 15 mot 70 m² grønt per innbygger. Grünerløkka mest parker (Tøyenparken, Botanisk hage, Sofienbergparken), Nordstrand mest skog.
    - Rettet feil i 01: Tøyenparken og Botanisk hage ligger i Grünerløkka, ikke utenfor.

    ### Tilgang til park (2.3)
    - 90 % (Grünerløkka) og 84 % (Nordstrand) bor innen 300 m fra park ≥ 0,5 ha.
    - Følsomhetstest: med parker ≥ 5 ha snur det (51 % mot 63 %). Viktig i diskusjonen.

    ### Spørsmål 3 og figurer (2.5–2.6)
    - Spearman ρ ≈ 0,3 mellom tetthet og avstand per rute: svak positiv sammenheng.
    - Ny funksjon for kart side om side med felles fargeskala og grå bakgrunn for områder uten data. Fire figurer lagret i figurer/.
    - Ikke testet med andre bydeler ennå (krever ny OSM-nedlasting i 01). Tas i steg 4.

- Steg 3: ny notatbok 03_gatenett.ipynb. 02 lagrer nå også parkene i analyse.gpkg.

    ### Nettverksmål (3.1)
    - Klipper grafen til bydelen på land (truncate_graph_polygon med retain_all=True, ellers forsvinner øyene).
    - To varianter: alle gangveier og bare gater (uten footway, path, steps, cycleway, service m.fl.). Fjerner veityper før klipping.
    - highway er tekst etter GraphML ("['steps', 'footway']"), lagde funksjon som tolker det.
    - osmnx teller noder med 2 gater som kryss. Etter at fortau er fjernet blir mange slike, så jeg teller kryss som noder med minst 3 gater, og regner street_count på nytt.
    - Grünerløkka 1024 kryss/km² med alle gangveier, men 80 med bare gater. Nordstrand 468 og 31. Gatelengde per kryss 169 m mot 275 m.

    ### Gangavstand (3.2–3.3)
    - Parkinngang = node innenfor 20 m fra park. multi_source_dijkstra fra alle innganger, nearest_nodes fra midten av rutedelen.
    - Én rutedel ved E6/Ring 3 fikk 2,3 km fordi den ble koblet til en node på motortrafikkvei. Kobler nå bare til noder med minst én gangbar vei.
    - Innen 300 m: 90 → 65 % (Grünerløkka) og 84 → 64 % (Nordstrand) når det måles langs gatene. Omveisfaktor 1,48 mot 1,64.

    ### Figurer og interaktivt kart (3.4–3.5)
    - Kart gangavstand, spredningsplott gang mot luftlinje, stolper for nettverksmål.
    - Interaktivt kart med explore/folium og LayerControl. CartoDB krever nå API-nøkkel, bruker OpenStreetMap-bakgrunn.
    - Kjørte 01, 02 og 03 fra start til slutt uten feil.

## 3 Des

- Steg 4 (ferdigstilling). Valg: alle indikatorer for alle 15 bydeler i egen notatbok, Claude lager rapportutkast, test fra ren kopi.

    ### Alle bydeler (4.1)
    - Ny notatbok 04_alle_bydeler.ipynb som bruker de samme funksjonene på alle 15 bydeler (uten Sentrum og Marka).
    - OSM-data for alle bydeler lagres i data/osm/alle_bydeler/, som er i .gitignore (for stort for innleveringen).
    - Ny funksjon som prøver nedlastingen fra OSM på nytt hvis Overpass er overbelastet.

    ### Kodekvalitet (4.2)
    - Sjekket funksjoner.py og notatbøkene med pycodestyle og pyflakes (i et eget midlertidig miljø, ikke kursmiljøet).
    - Rettet type() == dict til isinstance(), lange linjer og innrykk. Ny funksjon vektet_snitt() erstatter kopiert kode i 02 og 03.
    - Bruker maks linjelengde 99 (PEP8 tillater det). Alle 41 funksjoner er i bruk.

    ### Rapport (4.3)
    - README er nå rapporten: innhold, kjøreanvisning, introduksjon, data, metode, resultater med figurer, diskusjon, refleksjon, utover kravene, referanser og plass til KI-erklæring.
    - Planen er flyttet til plan.md.

    ### Resultater for alle bydeler (4.1)
    - 04 kjørte uten feil. Overpass var overbelastet flere ganger, men nye forsøk løste det. OSM-data for alle bydeler er 173 MB (ikke i git).
    - Tallene for Grünerløkka og Nordstrand er identiske med 02 og 03.
    - Grønt per innbygger synker sterkt med tetthet (ρ = −0,88), men tilgang til park langs gatene har ingen sammenheng med tetthet (ρ = 0,00). Best tilgang i drabantbyene (Grorud, Søndre Nordstrand, Alna), dårligst på vestkanten (Frogner, Ullern, Vestre Aker).
    - Lagt inn i README og diskusjonen.

    ### Test og zip (4.4–4.5)
    - Kopierte filene git tar med (uten scrap/) til en tom mappe, slettet alle mellomresultater og figurer og kjørte 01–03. Ingen feil, ingen nedlasting, identiske indikatorer.
    - figurer/.gitkeep finnes ikke i git, så notatbøkene lager nå figurer-mappen selv.
    - Test-zip: 225 filer, 25 MB. Pakket ut og kjørte 02 og 03 uten feil.
    - Gjenstår: KI-erklæring, fjerne scrap/ fra git, endelig commit og zip.