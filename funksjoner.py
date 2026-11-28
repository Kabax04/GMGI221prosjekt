"""Funksjoner for prosjektoppgaven i GMGI221: urbane indikatorer i Oslo.

Funksjonene importeres i notatbøkene med `import funksjoner`.
"""

import geopandas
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
    assert type(filer) == dict, "filer må være en ordbok {navn: filsti}"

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
    assert type(navn) == list, "navn må være en liste med bydelsnavn"

    gyldige = list(bydeler[navnekolonne])
    for bydel in navn:
        assert bydel in gyldige, f"Fant ikke bydelen {bydel!r}. Gyldige navn: {gyldige}"

    return bydeler[bydeler[navnekolonne].isin(navn)].copy()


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
    assert type(rutenett) == dict, "rutenett må være en ordbok {år: GeoDataFrame}"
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
