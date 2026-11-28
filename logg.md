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

- 