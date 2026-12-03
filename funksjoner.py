"""Funksjoner for prosjektoppgaven i GMGI221: urbane indikatorer i Oslo.

Funksjonene importeres i notatbøkene med `import funksjoner`.
"""

import datetime
import time

import geopandas
import matplotlib.pyplot
import networkx
import osmnx
import pandas


# ---------------------------------------------------------------------------
# Innlesing og harmonisering
# ---------------------------------------------------------------------------

def beskriv_kolonner(filer):
    """Viser kolonnenavn og datatyper i hver fil, slik de er i rådataene.

    Tar inn en ordbok på formen {navn: filsti}, for eksempel {2016: sti_2016}.
    Returnerer en tabell (pandas.DataFrame) med én rad per kolonnenavn og én
    kolonne per fil. En tom celle betyr at kolonnen ikke finnes i den filen.
    """
    assert isinstance(filer, dict), "filer må være en ordbok {navn: filsti}"

    beskrivelser = {}
    for navn, sti in filer.items():
        assert sti.exists(), f"Finner ikke filen {sti}"
        data = geopandas.read_file(sti)
        beskrivelser[navn] = data.dtypes.astype(str)

    return pandas.DataFrame(beskrivelser)


def les_rutenett(sti, crs="EPSG:25833"):
    """Leser et SSB-rutenett med befolkning og gjør det klart for analyse.

    Fungerer for alle filformater geopandas kan lese (f.eks. FileGDB og
    GeoPackage). Funksjonen
    - beholder bare kolonnene ssbid250m, poptot, statistikkar og geometry,
    - gjør rute-ID-en og tallkolonnene om til heltall (int64), slik at årene
      kan kobles på ID,
    - fjerner eventuelle Z-verdier (høyde) fra geometrien,
    - reprojiserer til `crs` hvis dataene har et annet koordinatsystem.

    Returnerer en GeoDataFrame.
    """
    assert sti.exists(), f"Finner ikke filen {sti}"

    data = geopandas.read_file(sti)

    kolonner = ["ssbid250m", "poptot", "statistikkar"]
    for kolonne in kolonner:
        assert kolonne in data.columns, f"Kolonnen {kolonne} mangler i {sti.name}"
    assert data.crs is not None, f"{sti.name} har ikke noe koordinatsystem"

    data = data[kolonner + ["geometry"]].copy()

    for kolonne in kolonner:
        data[kolonne] = data[kolonne].astype("int64")

    data.geometry = data.geometry.force_2d()

    if data.crs != crs:
        data = data.to_crs(crs)

    return data


def les_bydeler(sti, crs="EPSG:25833", navnekolonne="bydel"):
    """Leser bydelsgrenser og gjør dem klare for analyse.

    Funksjonen
    - fjerner skjulte mellomrom før og etter kolonnenavn og bydelsnavn,
    - reprojiserer til `crs` hvis dataene har et annet koordinatsystem.

    Returnerer en GeoDataFrame.
    """
    assert sti.exists(), f"Finner ikke filen {sti}"

    bydeler = geopandas.read_file(sti)
    assert bydeler.crs is not None, f"{sti.name} har ikke noe koordinatsystem"

    bydeler.columns = bydeler.columns.str.strip()
    assert navnekolonne in bydeler.columns, f"Kolonnen {navnekolonne} mangler i {sti.name}"
    bydeler[navnekolonne] = bydeler[navnekolonne].str.strip()

    if bydeler.crs != crs:
        bydeler = bydeler.to_crs(crs)

    return bydeler


def velg_bydeler(bydeler, navn, navnekolonne="bydel"):
    """Velger ut bydelene i listen `navn`.

    Navnene må stemme nøyaktig (store/små bokstaver og ü, ø osv.). Det
    brukes eksakt sammenligning med isin(), slik at f.eks. "Nordstrand"
    ikke også gir "Søndre Nordstrand". Stopper med en feilmelding som viser
    gyldige navn hvis et navn ikke finnes.

    Returnerer en GeoDataFrame med de valgte bydelene.
    """
    assert isinstance(navn, list), "navn må være en liste med bydelsnavn"

    gyldige = list(bydeler[navnekolonne])
    for bydel in navn:
        assert bydel in gyldige, f"Fant ikke bydelen {bydel!r}. Gyldige navn: {gyldige}"

    return bydeler[bydeler[navnekolonne].isin(navn)].copy()


def fjern_vann(omraader, arealdekke, vannklasser, klassekolonne="objtype"):
    """Trekker vannflater (sjø, innsjøer, elver) fra polygonene i `omraader`.

    Vannflatene hentes fra et arealdekkelag (f.eks. N50 Arealdekke), der
    `klassekolonne` sier hva slags areal hver flate er, og `vannklasser` er
    listen over klassene som regnes som vann. Vannflatene slås sammen med
    dissolve() og trekkes fra med overlay(how="difference").

    Der grensene i de to datasettene ikke er helt like, blir det igjen smale
    striper "land" ute i sjøen. De fjernes med fjern_smale_biter().

    Returnerer en GeoDataFrame med samme rader og kolonner som `omraader`,
    men der geometrien bare er land.
    """
    assert omraader.crs == arealdekke.crs, "Områdene og arealdekket må ha samme koordinatsystem"
    assert klassekolonne in arealdekke.columns, f"Kolonnen {klassekolonne} mangler i arealdekket"

    finnes = list(arealdekke[klassekolonne].unique())
    for klasse in vannklasser:
        assert klasse in finnes, f"Vannklassen {klasse!r} finnes ikke. Gyldige klasser: {finnes}"

    vann = arealdekke[arealdekke[klassekolonne].isin(vannklasser)][["geometry"]].dissolve()
    land = omraader.overlay(vann, how="difference")
    land = fjern_smale_biter(land)

    assert len(land) == len(omraader), "Noen områder forsvant (var de bare vann?)"
    return land


def fjern_smale_biter(polygoner, min_bredde_m=1):
    """Fjerner smale biter (striper) fra polygonene.

    Hvert polygon deles opp i enkeltdeler med explode(). For hver del regnes
    areal / omkrets ut. For en smal stripe med bredde b er dette omtrent b/2,
    så deler der areal / omkrets < min_bredde_m / 2 fjernes. Små, men runde
    deler (f.eks. holmer) beholdes. Delene slås så sammen igjen til én rad
    per opprinnelig polygon med dissolve().

    Skriver ut hvor mange biter og hvor mye areal som ble fjernet, og
    returnerer en GeoDataFrame med samme rader som før.
    """
    deler = polygoner.explode(index_parts=False)
    smal = deler.area / deler.length < min_bredde_m / 2

    print(f"Fjernet {smal.sum()} smale biter (smalere enn ca. {min_bredde_m} m), "
          f"til sammen {deler[smal].area.sum():.0f} m²")

    rensede = deler[~smal].dissolve(level=0)
    return rensede[polygoner.columns].reset_index(drop=True)


def lag_buffer_per_bydel(bydeler, buffer_m, navnekolonne="bydel"):
    """Lager en buffer på `buffer_m` meter rundt hver bydel.

    Bufferen trengs fordi folk som bor nær bydelsgrensen også bruker parker
    og gater like utenfor bydelen. Uten den ville tilgangen til grønt blitt
    undervurdert langs kanten.

    Returnerer en GeoDataFrame med én rad per bydel (navnekolonne og
    bufret geometri).
    """
    assert bydeler.crs.is_projected, "Bydelene må være i et projisert CRS (meter) før buffer"
    assert buffer_m >= 0, "Bufferavstanden kan ikke være negativ"

    buffere = bydeler[[navnekolonne, "geometry"]].copy()
    buffere["geometry"] = buffere.buffer(buffer_m)
    buffere["buffer_m"] = buffer_m

    return buffere


def lag_analyseomraade(buffere):
    """Slår sammen bufferne til ett samlet analyseområde.

    Analyseområdet brukes til å hente data fra OpenStreetMap én gang for
    alle bydelene. Returnerer en GeoDataFrame med én rad.
    """
    analyseomraade = buffere[["geometry"]].dissolve()
    analyseomraade["areal_km2"] = analyseomraade.area / 1_000_000

    return analyseomraade


def til_wgs84_polygon(gdf):
    """Gjør et lag om til ett polygon i WGS84 (EPSG:4326), som osmnx krever.

    Returnerer et shapely-polygon (eller multipolygon).
    """
    return gdf.to_crs("EPSG:4326").union_all()


# ---------------------------------------------------------------------------
# OpenStreetMap
# ---------------------------------------------------------------------------

def prov_flere_ganger(funksjon, *args, forsok=3, vent_s=60, **kwargs):
    """Kaller `funksjon(*args, **kwargs)` og prøver på nytt hvis den feiler.

    Overpass-serveren som osmnx laster ned fra, er av og til overbelastet og
    svarer med en feil (f.eks. "502 Bad Gateway"). Da ventes det `vent_s`
    sekunder før neste forsøk. Feiler alle `forsok` forsøkene, vises den
    siste feilen.
    """
    for nummer in range(1, forsok + 1):
        try:
            return funksjon(*args, **kwargs)
        except Exception as feil:
            if nummer == forsok:
                raise
            print(f"  Forsøk {nummer} feilet ({type(feil).__name__}), prøver igjen om {vent_s} s")
            time.sleep(vent_s)


def hent_osm_objekter(omraade, tags, fil, oppdater=False):
    """Henter objekter fra OpenStreetMap innenfor et område, med mellomlagring.

    Finnes `fil` fra før og `oppdater` er False, leses dataene fra fila i
    stedet for å lastes ned på nytt. Det gjør notatboken rask, og sikrer at
    resultatene kan gjentas selv om OSM endrer seg.

    Ved nedlasting brukes osmnx.features_from_polygon() med `tags` (en ordbok
    som i OSM-forelesningen, f.eks. {"leisure": ["park", "garden"]}). Bare
    kolonnene element_type, osmid, name, access, tag-nøklene og geometry
    beholdes, og datoen for nedlastingen lagres i kolonnen "nedlastet".

    Returnerer en GeoDataFrame i EPSG:4326, slik dataene kommer fra OSM
    (ikke klippet eller renset).
    """
    if fil.exists() and not oppdater:
        print(f"Leser OSM-data fra {fil.name} (sett oppdater=True for å laste ned på nytt)")
        return geopandas.read_file(fil)

    print("Laster ned fra OpenStreetMap ...")
    objekter = prov_flere_ganger(osmnx.features_from_polygon, til_wgs84_polygon(omraade),
                                 tags=tags)
    objekter = objekter.reset_index()

    kolonner = ["element_type", "osmid", "name", "access"] + list(tags)
    kolonner = [kolonne for kolonne in kolonner if kolonne in objekter.columns]
    objekter = objekter[kolonner + ["geometry"]].copy()
    objekter["nedlastet"] = datetime.date.today().isoformat()

    fil.parent.mkdir(parents=True, exist_ok=True)
    objekter.to_file(fil, driver="GPKG")
    return objekter


def lag_kategori(objekter, tags):
    """Lager en kolonne "kategori" på formen "nøkkel=verdi", f.eks. "leisure=park".

    Har et objekt flere av taggene, brukes den første nøkkelen i `tags`.
    Returnerer en pandas.Series.
    """
    kategori = pandas.Series(None, index=objekter.index, dtype="object")
    for nokkel in tags:
        if nokkel in objekter.columns:
            kategori = kategori.fillna(nokkel + "=" + objekter[nokkel])
    return kategori


def rens_osm_flater(objekter, omraade, tags, crs="EPSG:25833"):
    """Renser OSM-objekter til flater (polygoner) innenfor et område.

    Stegene er:
    1. beholder bare Polygon og MultiPolygon (punkter og linjer har ikke areal),
    2. reprojiserer til `crs`,
    3. reparerer ugyldige geometrier med make_valid(),
    4. klipper til `omraade` med overlay, fordi osmnx returnerer hele objekter
       som berører området, også de delene som ligger langt utenfor,
    5. legger til kolonnene "kategori" og "areal_m2".

    Returnerer en tuple (flater, logg), der logg er en tabell med antall
    objekter og areal etter hvert steg.
    """
    logg = []

    def logg_steg(steg, gdf):
        """Legger til antall objekter og samlet areal (gdf må være i meter)."""
        logg.append({"steg": steg, "antall": len(gdf), "areal_km2": gdf.area.sum() / 1_000_000})

    logg_steg("rådata fra OSM", objekter.to_crs(crs))

    flater = objekter[objekter.geom_type.isin(["Polygon", "MultiPolygon"])].copy()
    logg_steg("bare flater (uten punkter/linjer)", flater.to_crs(crs))

    flater = flater.to_crs(crs)
    antall_ugyldige = (~flater.is_valid).sum()
    flater["geometry"] = flater.make_valid()
    logg_steg(f"reparert ({antall_ugyldige} ugyldige)", flater)

    assert flater.crs == omraade.crs, "OSM-data og område må ha samme koordinatsystem"
    flater = flater.overlay(omraade[["geometry"]], how="intersection")
    logg_steg("klippet til analyseområdet", flater)

    flater["kategori"] = lag_kategori(flater, tags)
    flater["areal_m2"] = flater.area

    return flater, pandas.DataFrame(logg)


def overlapp_areal(flater):
    """Regner ut hvor mye areal som telles mer enn én gang fordi flater overlapper.

    Sammenligner summen av arealene med arealet etter at alle flatene er slått
    sammen (union_all). Returnerer overlappet i m².
    """
    return flater.area.sum() - flater.union_all().area


def lag_filnavn(tekst):
    """Gjør en tekst (f.eks. et bydelsnavn) om til et trygt filnavn.

    Eksempel: "Grünerløkka" blir "grunerlokka", "Søndre Nordstrand" blir
    "sondre_nordstrand".
    """
    erstatninger = {" ": "_", ".": "", "æ": "ae", "ø": "o", "å": "aa", "ü": "u"}
    filnavn = tekst.lower()
    for gammel, ny in erstatninger.items():
        filnavn = filnavn.replace(gammel, ny)
    return filnavn


def hent_gatenett(omraade, fil, network_type="walk", oppdater=False):
    """Henter gatenettet fra OpenStreetMap som en graf, med mellomlagring.

    Finnes `fil` (GraphML) fra før og `oppdater` er False, leses grafen fra
    fila med osmnx.load_graphml(). Ellers lastes den ned med
    osmnx.graph_from_polygon(), som i nettverksforelesningen, og lagres med
    osmnx.save_graphml(). Nedlastingsdatoen lagres i grafen ("nedlastet").

    NB: graph_from_polygon() beholder bare den største sammenhengende delen
    av nettverket. `omraade` bør derfor være ett sammenhengende område (f.eks.
    én bydel med buffer), ikke flere områder som ligger langt fra hverandre.

    Returnerer en ikke-projisert graf (EPSG:4326), slik den kommer fra OSM.
    """
    if fil.exists() and not oppdater:
        print(f"Leser gatenett fra {fil.name} (sett oppdater=True for å laste ned på nytt)")
        return osmnx.load_graphml(fil)

    print("Laster ned gatenett fra OpenStreetMap (kan ta noen minutter) ...")
    graf = prov_flere_ganger(osmnx.graph_from_polygon, til_wgs84_polygon(omraade),
                             network_type=network_type)
    graf.graph["nedlastet"] = datetime.date.today().isoformat()

    fil.parent.mkdir(parents=True, exist_ok=True)
    osmnx.save_graphml(graf, filepath=fil)
    return graf


def sjekk_gatenett(graf):
    """Lager en kort kvalitetsrapport for en gatenett-graf.

    Rapporterer antall noder og kanter, antall sammenhengende deler
    (komponenter), selvløkker (kanter som starter og slutter i samme node),
    kanter uten lengde, og samlet lengde både med og uten retning. I et
    gangnett finnes hver gate i begge retninger, så lengden med retning er
    omtrent dobbelt så stor som den faktiske gatelengden.

    Returnerer en ordbok.
    """
    lengder = [data.get("length") for _, _, data in graf.edges(data=True)]
    urettet = osmnx.convert.to_undirected(graf)

    return {
        "noder": graf.number_of_nodes(),
        "kanter": graf.number_of_edges(),
        "sammenhengende deler": networkx.number_weakly_connected_components(graf),
        "selvløkker": networkx.number_of_selfloops(graf),
        "kanter uten lengde": sum(lengde is None for lengde in lengder),
        "lengde med retning (km)": sum(lengder) / 1000,
        "lengde uten retning (km)": urettet.size(weight="length") / 1000,
    }


def gatenett_til_gdfs(graf, crs="EPSG:25833"):
    """Projiserer gatenettet og gjør det om til GeoDataFrames for noder og kanter.

    osmnx.project_graph() velger ellers en UTM-sone selv (sone 32 for Oslo),
    så koordinatsystemet angis eksplisitt. Grafen gjøres urettet først, slik
    at hver gate bare finnes én gang blant kantene. Kolonner med lister
    (f.eks. highway = ["steps", "footway"]) gjøres om til tekst, som i
    nettverksforelesningen, slik at de kan lagres til fil.

    Returnerer en tuple (noder, kanter).
    """
    projisert = osmnx.project_graph(graf, to_crs=crs)
    urettet = osmnx.convert.to_undirected(projisert)
    noder, kanter = osmnx.graph_to_gdfs(urettet)

    for gdf in [noder, kanter]:
        for kolonne in gdf.columns:
            if gdf[kolonne].apply(lambda verdi: isinstance(verdi, list)).any():
                gdf[kolonne] = gdf[kolonne].astype(str)

    return noder.reset_index(), kanter.reset_index()


def befolkning_per_bydel(rutenett, bydeler, befolkningskolonne="poptot",
                         navnekolonne="bydel"):
    """Summerer befolkningen i rutenettet per bydel.

    Hver rute legges i den bydelen der midtpunktet (sentroiden) ligger,
    med en romlig kobling (sjoin). Ruter som krysser en bydelsgrense
    havner dermed i bare én bydel.

    Returnerer en pandas.Series med bydelsnavn som indeks.
    """
    assert rutenett.crs == bydeler.crs, "Rutenett og bydeler må ha samme koordinatsystem"

    midtpunkter = rutenett[[befolkningskolonne, "geometry"]].copy()
    midtpunkter.geometry = midtpunkter.centroid

    koblet = midtpunkter.sjoin(bydeler[[navnekolonne, "geometry"]], how="left",
                               predicate="within")

    return koblet.groupby(navnekolonne)[befolkningskolonne].sum()


def slaa_sammen_rutenett(rutenett, id_kolonne="ssbid250m"):
    """Slår sammen rutenett fra flere år til én tabell med én rad per rute.

    Tar inn en ordbok {år: GeoDataFrame} fra `les_rutenett()`. SSB tar bare
    med ruter der det bor noen, så en rute kan mangle det ene året. Derfor
    samles først alle rutene som finnes i minst ett av årene, og så kobles
    befolkningen for hvert år på (venstre-kobling). Ruter uten befolkning et
    år får 0.

    Returnerer en GeoDataFrame med kolonnene id_kolonne, bef_<år> for hvert
    år, og geometry.
    """
    assert isinstance(rutenett, dict), "rutenett må være en ordbok {år: GeoDataFrame}"
    assert len(rutenett) >= 2, "Trenger minst to år for å slå sammen"

    alle_crs = [gdf.crs for gdf in rutenett.values()]
    for crs in alle_crs:
        assert crs == alle_crs[0], "Alle rutenettene må ha samme koordinatsystem"

    # Alle ruter som finnes i minst ett av årene, med geometri
    geometrier = pandas.concat([gdf[[id_kolonne, "geometry"]] for gdf in rutenett.values()])
    geometrier = geometrier.drop_duplicates(subset=id_kolonne)
    samlet = geopandas.GeoDataFrame(geometrier, geometry="geometry", crs=alle_crs[0])

    # Koble på befolkningen for hvert år
    for aar, gdf in rutenett.items():
        kolonne = f"bef_{aar}"
        befolkning = gdf[[id_kolonne, "poptot"]].rename(columns={"poptot": kolonne})
        samlet = samlet.merge(befolkning, on=id_kolonne, how="left")
        samlet[kolonne] = samlet[kolonne].fillna(0).astype("int64")

    return samlet.reset_index(drop=True)


# ---------------------------------------------------------------------------
# Kvalitetskontroll
# ---------------------------------------------------------------------------

def sjekk_lag(gdf, navn, id_kolonne=None, forventet_crs=None):
    """Lager en kort kvalitetsrapport for et geografisk lag.

    Sjekker koordinatsystem, antall objekter, geometritype, tomme, manglende
    og ugyldige geometrier, Z-verdier, manglende verdier i attributtene og
    (hvis `id_kolonne` er gitt) dupliserte ID-er.

    Returnerer en ordbok, slik at flere lag kan samles i én tabell med
    pandas.DataFrame([sjekk_lag(...), sjekk_lag(...)]).
    """
    attributter = gdf.drop(columns=gdf.geometry.name)

    rapport = {
        "lag": navn,
        "crs": gdf.crs.to_string() if gdf.crs is not None else None,
        "antall": len(gdf),
        "geometritype": ", ".join(gdf.geom_type.unique()),
        "manglende geometri": gdf.geometry.isna().sum(),
        "tomme geometrier": gdf.is_empty.sum(),
        "ugyldige geometrier": (~gdf.is_valid).sum(),
        "har Z-verdier": gdf.has_z.any(),
        "manglende verdier": attributter.isna().sum().sum(),
    }

    if forventet_crs is not None:
        rapport["riktig crs"] = gdf.crs == forventet_crs

    if id_kolonne is not None:
        rapport["dupliserte ID-er"] = gdf[id_kolonne].duplicated().sum()

    return rapport


def kontroller_geopackager(mappe, forventet_crs="EPSG:25833"):
    """Leser alle lag i alle GeoPackage-filer i `mappe` og lager én kvalitetsrapport.

    Brukes til slutt i datainnsamlingen for å sjekke at det som faktisk ble
    lagret, kan leses inn igjen og er i orden. Returnerer en pandas.DataFrame
    med én rad per lag (se sjekk_lag()).
    """
    assert mappe.exists(), f"Finner ikke mappen {mappe}"

    rapporter = []
    for fil in sorted(mappe.glob("*.gpkg")):
        for lag in geopandas.list_layers(fil)["name"]:
            gdf = geopandas.read_file(fil, layer=lag)
            rapport = sjekk_lag(gdf, lag, forventet_crs=forventet_crs)
            rapport["fil"] = fil.name
            rapporter.append(rapport)

    return pandas.DataFrame(rapporter)


def sjekk_ruteid_mot_geometri(rutenett, id_kolonne="ssbid250m"):
    """Sjekker at rute-ID-en stemmer med hvor ruta faktisk ligger.

    SSB sin rute-ID er bygd opp av koordinatene til hjørnet nederst til
    venstre i ruta: de første sju sifrene er x + 2 000 000, og de siste sju
    er y. ID 22632506653000 betyr altså hjørnet (263 250, 6 653 000) i
    EPSG:25833. Koordinatene rundes til nærmeste meter før sammenligning.

    Returnerer antall ruter der ID og geometri ikke stemmer (0 er bra).
    """
    assert rutenett.crs == "EPSG:25833", "Rute-ID-en gjelder bare i EPSG:25833"

    x_fra_id = rutenett[id_kolonne] // 10_000_000 - 2_000_000
    y_fra_id = rutenett[id_kolonne] % 10_000_000

    hjorner = rutenett.bounds
    stemmer = (x_fra_id == hjorner["minx"].round()) & (y_fra_id == hjorner["miny"].round())

    return (~stemmer).sum()


def sammenlign_ruter(rutenett_a, rutenett_b, id_kolonne="ssbid250m"):
    """Teller hvilke ruter som finnes i det ene, det andre eller begge rutenettene.

    Returnerer en pandas.Series med antall ruter "bare_i_a", "bare_i_b" og
    "i_begge".
    """
    i_b = rutenett_a[id_kolonne].isin(rutenett_b[id_kolonne])
    i_a = rutenett_b[id_kolonne].isin(rutenett_a[id_kolonne])

    return pandas.Series({
        "bare_i_a": (~i_b).sum(),
        "bare_i_b": (~i_a).sum(),
        "i_begge": i_b.sum(),
    })


# ---------------------------------------------------------------------------
# Lagring
# ---------------------------------------------------------------------------

def lagre_lag(gdf, fil, lag):
    """Lagrer en GeoDataFrame som et eget lag i en GeoPackage.

    Finnes laget fra før, blir det overskrevet. Andre lag i samme fil
    blir stående.
    """
    assert fil.suffix == ".gpkg", "Filen må være en GeoPackage (.gpkg)"
    assert len(gdf) > 0, f"Laget {lag} er tomt og blir ikke lagret"

    fil.parent.mkdir(parents=True, exist_ok=True)
    gdf.to_file(fil, layer=lag, driver="GPKG")


# ---------------------------------------------------------------------------
# Analyse: befolkning
# ---------------------------------------------------------------------------

def fordel_befolkning(rutenett, bydeler_land, befolkningskolonner,
                      id_kolonne="ssbid250m", navnekolonne="bydel"):
    """Fordeler befolkningen i rutene på bydelene etter areal.

    Rutenettet deles med bydelsgrensene (overlay, intersection), slik at en
    rute som krysser en grense blir til flere deler. Hver del får en andel av
    befolkningen lik delens areal delt på rutas *landareal* (summen av alle
    delene av ruta). Ved å bruke landarealet, og ikke hele ruta på 62 500 m²,
    mister ikke ruter ved kysten innbyggere til den delen som ligger i sjøen.

    Antakelse: innbyggerne er jevnt fordelt på landarealet i ruta.

    `bydeler_land` bør inneholde *alle* bydelene, slik at hele ruta er med
    når landarealet regnes ut. Returnerer en GeoDataFrame med én rad per
    rutedel, med kolonnene id, bydel, andel, de fordelte
    befolkningskolonnene, og de opprinnelige verdiene for hele ruta
    (<kolonne>_rute).
    """
    assert rutenett.crs == bydeler_land.crs, "Rutenett og bydeler må ha samme koordinatsystem"
    for kolonne in befolkningskolonner:
        assert kolonne in rutenett.columns, f"Kolonnen {kolonne} mangler i rutenettet"

    deler = rutenett[[id_kolonne] + befolkningskolonner + ["geometry"]].overlay(
        bydeler_land[[navnekolonne, "geometry"]], how="intersection"
    )

    deler["areal_m2"] = deler.area
    landareal_rute = deler.groupby(id_kolonne)["areal_m2"].transform("sum")
    deler["andel"] = deler["areal_m2"] / landareal_rute

    for kolonne in befolkningskolonner:
        deler[f"{kolonne}_rute"] = deler[kolonne]
        deler[kolonne] = deler[kolonne] * deler["andel"]

    return deler


def oppsummer_befolkning(deler, bydeler_land, aar_fra, aar_til, navnekolonne="bydel"):
    """Lager en tabell med befolkning, tetthet og vekst per bydel.

    `deler` er resultatet fra fordel_befolkning(), med kolonnene
    bef_<aar_fra> og bef_<aar_til>. Tettheten regnes per km² *landareal*
    (kolonnen landareal_km2 i `bydeler_land`).

    Returnerer en pandas.DataFrame med én rad per bydel.
    """
    fra, til = f"bef_{aar_fra}", f"bef_{aar_til}"

    tabell = deler.groupby(navnekolonne)[[fra, til]].sum()
    tabell = tabell.join(bydeler_land.set_index(navnekolonne)["landareal_km2"], how="inner")

    tabell[f"tetthet_{aar_til}"] = tabell[til] / tabell["landareal_km2"]
    tabell["vekst_prosent"] = (tabell[til] / tabell[fra] - 1) * 100

    return tabell


# ---------------------------------------------------------------------------
# Analyse: grøntareal og tilgang til park
# ---------------------------------------------------------------------------

def gront_per_bydel(gronnareal, bydeler_land, navnekolonne="bydel", kategorikolonne=None):
    """Regner ut grøntareal (km²) innenfor hver bydel på land.

    Uten `kategorikolonne` brukes det sammenslåtte grøntarealet (uten
    overlapp), og resultatet er en pandas.Series med km² per bydel. Med
    `kategorikolonne` (f.eks. "kategori") blir resultatet en tabell med én
    kolonne per kategori. Merk at kategoriene kan overlappe hverandre, så
    summen av kategoriene kan bli litt større enn det sammenslåtte arealet.
    """
    assert gronnareal.crs == bydeler_land.crs, "Grøntareal og bydeler må ha samme koordinatsystem"

    kolonner = ["geometry"] if kategorikolonne is None else [kategorikolonne, "geometry"]
    deler = bydeler_land[[navnekolonne, "geometry"]].overlay(gronnareal[kolonner],
                                                             how="intersection")
    deler["areal_km2"] = deler.area / 1_000_000

    if kategorikolonne is None:
        return deler.groupby(navnekolonne)["areal_km2"].sum()

    return deler.pivot_table(index=navnekolonne, columns=kategorikolonne,
                             values="areal_km2", aggfunc="sum", fill_value=0)


def velg_parker(gronnareal, kategorier, min_areal_m2, utelat_private=True):
    """Velger grøntområder som regnes som "park" når tilgang skal måles.

    1. beholder flatene med en kategori i `kategorier`,
    2. fjerner flater med access=private hvis `utelat_private` er True,
    3. slår sammen flater som henger sammen (dissolve), slik at f.eks. en park
       og skogen ved siden av blir ett område, og deler dem opp i separate
       områder igjen (explode),
    4. beholder bare områder som er minst `min_areal_m2` store.

    Returnerer en GeoDataFrame med ett sammenhengende område per rad og
    kolonnen areal_m2.
    """
    parker = gronnareal[gronnareal["kategori"].isin(kategorier)]
    if utelat_private and "access" in parker.columns:
        parker = parker[parker["access"] != "private"]

    omraader = parker[["geometry"]].dissolve().explode(index_parts=False)
    omraader = omraader.reset_index(drop=True)
    omraader["areal_m2"] = omraader.area

    return omraader[omraader["areal_m2"] >= min_areal_m2].reset_index(drop=True)


def avstand_til_naermeste(fra, til, avstandkolonne="avstand_m"):
    """Finner avstanden i luftlinje fra hver rad i `fra` til nærmeste objekt i `til`.

    Bruker sjoin_nearest() som i forelesningen om nærmeste nabo. Er `fra`
    polygoner, måles avstanden fra midtpunktet (sentroiden). Ligger to
    objekter i `til` like langt unna, beholdes bare det første, slik at
    resultatet har like mange rader som `fra`.

    Returnerer en kopi av `fra` med kolonnen `avstandkolonne` (meter).
    """
    assert fra.crs == til.crs, "Lagene må ha samme koordinatsystem"
    assert fra.crs.is_projected, "Lagene må være i et projisert CRS (meter)"

    punkter = fra.copy()
    punkter["geometry"] = punkter.centroid

    naermeste = punkter.sjoin_nearest(til[["geometry"]], distance_col=avstandkolonne)
    naermeste = naermeste[~naermeste.index.duplicated(keep="first")]

    resultat = fra.copy()
    resultat[avstandkolonne] = naermeste[avstandkolonne]
    return resultat


def vektet_snitt(deler, kolonne, vektkolonne, navnekolonne="bydel"):
    """Gjennomsnitt av `kolonne` per bydel, vektet med `vektkolonne`.

    Brukes f.eks. til gjennomsnittlig avstand til park per innbygger: en
    rutedel med 500 innbyggere teller fem ganger så mye som en med 100.
    Returnerer en pandas.Series med bydelsnavn som indeks.
    """
    sum_vektet = (deler[kolonne] * deler[vektkolonne]).groupby(deler[navnekolonne]).sum()
    return sum_vektet / deler.groupby(navnekolonne)[vektkolonne].sum()


def andel_innen(deler, avstandkolonne, befolkningskolonne, grense_m, navnekolonne="bydel"):
    """Andel av befolkningen som bor innenfor `grense_m` meter, per bydel.

    Hver rutedel teller med sin (fordelte) befolkning. Returnerer en
    pandas.Series med andeler mellom 0 og 1.
    """
    innenfor = deler[avstandkolonne] <= grense_m
    befolkning_innenfor = (deler[befolkningskolonne] * innenfor).groupby(deler[navnekolonne]).sum()
    befolkning_totalt = deler.groupby(navnekolonne)[befolkningskolonne].sum()

    return befolkning_innenfor / befolkning_totalt


# ---------------------------------------------------------------------------
# Analyse: gatenett og gangavstand
# ---------------------------------------------------------------------------

def les_og_projiser_gatenett(fil, crs="EPSG:25833"):
    """Leser et gatenett lagret som GraphML og projiserer det til `crs`.

    Koordinatsystemet angis eksplisitt, fordi osmnx.project_graph() ellers
    velger UTM sone 32 for Oslo (se 1.6 i datainnsamlingen).
    """
    assert fil.exists(), f"Finner ikke {fil}. Kjør 01_datainnsamling.ipynb først."
    return osmnx.project_graph(osmnx.load_graphml(fil), to_crs=crs)


def veityper(verdi):
    """Gjør highway-verdien til en kant om til en liste med veityper.

    Etter lagring som GraphML er lister blitt tekst, f.eks.
    "['steps', 'footway']". Både lister, slik tekst og enkeltverdier
    håndteres. Eksempel: veityper("['steps', 'footway']") -> ["steps", "footway"].
    """
    if isinstance(verdi, list):
        return [str(v) for v in verdi]
    tekst = str(verdi)
    if tekst.startswith("["):
        return [v.strip(" '\"") for v in tekst.strip("[]").split(",")]
    return [tekst]


def klipp_graf(graf, polygon):
    """Beholder bare den delen av gatenettet som ligger innenfor `polygon`.

    Bruker osmnx.truncate.truncate_graph_polygon() med retain_all=True, slik
    at deler av nettet som ikke henger sammen med resten (f.eks. på øyer)
    blir med. Grafen og polygonet må være i samme koordinatsystem.
    """
    return osmnx.truncate.truncate_graph_polygon(graf, polygon, retain_all=True)


def oppdater_gater_per_node(graf):
    """Regner ut antall gater per node (street_count) på nytt.

    osmnx regner ut street_count når nettet lastes ned. Fjernes kanter
    etterpå, blir tallet feil, og da blir også kryss og blindveier i
    basic_stats() feil.
    """
    antall = osmnx.stats.count_streets_per_node(graf)
    networkx.set_node_attributes(graf, values=antall, name="street_count")
    return graf


def fjern_veityper(graf, typer):
    """Fjerner kanter der *alle* veitypene er i `typer` (f.eks. fortau og stier).

    En kant med flere typer, f.eks. ["service", "residential"], beholdes hvis
    minst én av typene ikke skal fjernes. Noder uten kanter fjernes, og
    antall gater per node regnes ut på nytt. Returnerer en ny graf.
    """
    ny = graf.copy()
    fjernes = []
    for u, v, nokkel, data in ny.edges(keys=True, data=True):
        if all(veitype in typer for veitype in veityper(data.get("highway"))):
            fjernes.append((u, v, nokkel))

    ny.remove_edges_from(fjernes)
    ny.remove_nodes_from(list(networkx.isolates(ny)))
    return oppdater_gater_per_node(ny)


def nettverksmaal(graf, areal_m2):
    """Regner ut nettverksmål for et gatenett.

    Målene bygger på antall gater per node (street_count) og samlet
    gatelengde fra osmnx.basic_stats():

    - kryss = noder der minst 3 gater møtes,
    - blindveier = noder med bare 1 gate.

    osmnx regner alle noder med mer enn 1 gate som kryss. Når veityper er
    fjernet (fjern_veityper()), blir mange tidligere kryss til noder med 2
    gater, som bare er et punkt midt på en gate. Derfor telles kryss her
    som noder med minst 3 gater, slik at begge variantene måles likt.

    `areal_m2` er arealet nettet dekker (her bydelens landareal). Returnerer
    en ordbok med kryss per km², gatelengde (km per km²), gjennomsnittlig
    antall gater per kryss, andel blindveier (% av kryss og blindveier) og
    gatelengde per kryss (m), som sier noe om hvor store kvartalene er.
    """
    gater_per_node = pandas.Series(dict(graf.nodes(data="street_count")))
    kryss = gater_per_node[gater_per_node >= 3]
    blindveier = gater_per_node[gater_per_node == 1]

    gatelengde_m = osmnx.basic_stats(graf, area=areal_m2)["street_length_total"]
    areal_km2 = areal_m2 / 1_000_000

    return {
        "kryss per km²": len(kryss) / areal_km2,
        "gatelengde (km per km²)": gatelengde_m / 1000 / areal_km2,
        "gater per kryss": kryss.mean(),
        "andel blindveier (%)": len(blindveier) / (len(kryss) + len(blindveier)) * 100,
        "gatelengde per kryss (m)": gatelengde_m / len(kryss),
    }


def parkinnganger(noder, parker, avstand_m=20):
    """Finner nodene i gatenettet som kan regnes som innganger til en park.

    En node er en inngang hvis den ligger innenfor `avstand_m` meter fra en
    park (eller inne i den). Det fanger opp stier inn i parken og gater som
    går langs parkkanten. Returnerer en liste med node-ID-er.
    """
    assert noder.crs == parker.crs, "Noder og parker må ha samme koordinatsystem"

    soner = geopandas.GeoDataFrame(geometry=parker.buffer(avstand_m), crs=parker.crs)
    innenfor = noder.sjoin(soner, predicate="within")
    return list(innenfor.index.unique())


def gangavstand_til_park(graf, innganger, fra,
                         ikke_start_paa=("trunk", "trunk_link", "motorway", "motorway_link")):
    """Gangavstand fra hver rad i `fra` til nærmeste parkinngang langs gatenettet.

    1. Avstanden fra alle parkinngangene til alle noder i nettet regnes ut på
       én gang med networkx.multi_source_dijkstra_path_length(), med
       kantlengden som vekt. Det er det samme som korteste vei fra hver node
       til *nærmeste* inngang, men mye raskere enn å regne én og én rute.
    2. For hver rad i `fra` finnes nærmeste node fra midtpunktet med
       osmnx.nearest_nodes(), som i nettverksforelesningen. Noder som bare
       ligger på store bilveier (`ikke_start_paa`) hoppes over, fordi ingen
       starter gåturen sin midt på en motortrafikkvei.
    3. Gangavstanden er avstanden fram til noden (luftlinje) pluss avstanden
       langs nettet.

    `graf` bør være urettet og projisert. Returnerer en pandas.DataFrame med
    kolonnene gangavstand_m og avstand_til_nett_m, med samme indeks som `fra`.
    """
    assert len(innganger) > 0, "Det finnes ingen parkinnganger i nettet"

    avstand_langs_nett = networkx.multi_source_dijkstra_path_length(graf, set(innganger),
                                                                    weight="length")

    # Noder med minst én kant som ikke er en stor bilvei
    startnoder = set()
    for u, v, data in graf.edges(data=True):
        if not all(veitype in ikke_start_paa for veitype in veityper(data.get("highway"))):
            startnoder.update([u, v])

    midtpunkter = fra.centroid
    naermeste_node, avstand_til_nett = osmnx.nearest_nodes(
        graf.subgraph(startnoder), midtpunkter.x, midtpunkter.y, return_dist=True
    )

    resultat = pandas.DataFrame(index=fra.index)
    resultat["avstand_til_nett_m"] = avstand_til_nett
    resultat["gangavstand_m"] = [avstand_langs_nett.get(node) for node in naermeste_node]
    resultat["gangavstand_m"] = resultat["gangavstand_m"] + resultat["avstand_til_nett_m"]
    return resultat


# ---------------------------------------------------------------------------
# Visualisering
# ---------------------------------------------------------------------------

def kart_side_om_side(gdf, kolonne, bydeler, tittel, enhet, cmap="viridis",
                      navnekolonne="bydel", omriss=None, symmetrisk=False):
    """Lager ett kart per bydel ved siden av hverandre, med felles fargeskala.

    `gdf` må ha en kolonne `navnekolonne` som sier hvilken bydel hver rad
    hører til. Fargeskalaen (vmin, vmax) er lik i alle kartene, slik at
    fargene kan sammenlignes direkte. Med `symmetrisk=True` blir skalaen
    symmetrisk rundt 0 (for endringer, med en todelt fargeskala som "RdBu").
    `omriss` (f.eks. bydelene på land) fylles med lys grå under dataene og
    tegnes med svart kant, slik at områder uten data (f.eks. uten
    innbyggere) skiller seg fra verdien 0.

    Returnerer figure, slik at den kan lagres med figure.savefig().
    """
    vmin, vmax = gdf[kolonne].min(), gdf[kolonne].max()
    if symmetrisk:
        vmax = max(abs(vmin), abs(vmax))
        vmin = -vmax
    figure, axes = matplotlib.pyplot.subplots(nrows=1, ncols=len(bydeler),
                                              figsize=(6.5 * len(bydeler), 6.5))
    if len(bydeler) == 1:
        axes = [axes]

    for axis, navn in zip(axes, bydeler):
        if omriss is not None:
            omriss[omriss[navnekolonne] == navn].plot(ax=axis, color="lightgrey")
        gdf[gdf[navnekolonne] == navn].plot(
            ax=axis, column=kolonne, cmap=cmap, vmin=vmin, vmax=vmax, legend=True,
            legend_kwds={"label": enhet, "shrink": 0.6},
        )
        if omriss is not None:
            omriss[omriss[navnekolonne] == navn].boundary.plot(
                ax=axis, color="black", linewidth=1
            )
        axis.set_title(navn)
        axis.set_axis_off()

    figure.suptitle(tittel, fontsize=14)
    figure.tight_layout()
    return figure
