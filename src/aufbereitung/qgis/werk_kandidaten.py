# -*- coding: utf-8 -*-
r"""
LauTra - Kandidaten fuer Werksstandorte (Faseraufschluss), Landkreise Bautzen und Goerlitz.

Ausfuehren in der QGIS-Python-Konsole (Editor > Datei oeffnen > Ausfuehren). Braucht nur QGIS.
SCHREIBT KEINE DATEIEN: Ergebnis sind zwei temporaere Layer im offenen Projekt
("Werk_Kandidaten_Flaechen" und "Werk_Kandidaten"). Temporaere Layer gehen beim Schliessen von QGIS verloren,
wenn man sie nicht selbst speichert (Rechtsklick > Exportieren).

Alle Daten liegen schon in Geodaten (Pfade unten):
  Kandidaten   Basis-DLM sie02_f, AX_IndustrieUndGewerbeflaeche (OBJART 41002) mit Funktion
               1700 Industrie und Gewerbe und 1740 Lagerplatz (optional 1400 Handel und Dienstleistung,
               MIT_HANDEL). Aneinandergrenzende Flaechen werden zu einem Gebiet zusammengefasst
               (ein Kandidat = ein zusammenhaengendes Industrie-/Gewerbegebiet).
               Dazu die OSM-Brownfields aus Industrie\brownfield_vekoren.shp (typ = brownfield).
  Gebaeude     OSM buildings_a (Geofabrik 24.08.2026)
  Verkehr      OSM traffic (motorway_junction); Basis-DLM ver01_l Strassenachsen nach Widmung
               (WDM 1303 Bundesstrasse, 1305 Staatsstrasse)
  Stilllegung  Basis-DLM sie02_f mit ZUS 2100 "Ausser Betrieb, stillgelegt, verlassen"
  Hallen       OSM buildings_a mit type in HALLEN_TYPEN
  Umspannwerk  Basis-DLM sie02_f, Funktion 2540 Umspannstation
  Wohnen       Basis-DLM sie02_f, AX_Wohnbauflaeche (41001) und AX_FlaecheGemischterNutzung (41006)
  Schutz       schutzgebiete_SN\stand_01_01_2026: NSG, Nationalpark, FND; natura2000_bzgr (FFH/SPA);
               LSG getrennt (kein Ausschluss)
  Hochwasser   hochwasser_grundwasser\ueberschwemmungsgebiete: UEG_SN (festgesetzt), UEGEF_SN (gefaehrdet)
  Regionalplan regionalplanung\...\Regionalplandaten_2023_RPV_OL-NS\Freiraum\Vorranggebiete (alle vr_*.shp)
  Rohstoff     feldbloecke_SN\Feldbloecke_Lausitz_AL.shp (Ackerflaeche, ohne Bezug zu einer Kultur)

Spalten (A = berechnet, M = leer, von Hand oder aus Recherche):
  id, typ (dlm / brownfield), name (Namen im Gebiet), gemeinde, gem_ars, kreis                 A
  flaeche_ha, dlm_funktion (Flaechenanteile der Funktionen, Text)                              A
  bebaut_anteil, unbebaut_ha   Anteil unter OSM-Gebaeuden; unbebaut_ha = flaeche x (1 - Anteil) A
  hallen_ha    Grundflaeche der Gebaeude vom Typ Halle/Industrie/Lager (OSM type)               A
  stillgelegt  1 = typ brownfield oder Flaeche schneidet DLM-Flaeche mit ZUS 2100               A
  d_aanschl_km, d_bstr_km, d_sstr_km, d_uw_km, d_wohnen_m   Luftlinie ab Flaechenrand
               (vorlaeufig; Strassennetz-Entfernungen kommen aus netz_entfernungen.py)          A
  Ziele (Anschlussstellen, Strassen, Umspannwerke) werden im Gebiet + ZIEL_PUFFER_KM gesucht.
  ACHTUNG: DLM und OSM liegen nur fuer Sachsen vor; Ziele in Brandenburg/Polen/Tschechien fehlen.
  schutz (NSG/NLP/FND/Natura 2000), lsg, ueg, uegef   1 = Flaeche schneidet das Gebiet      A
  rp_vorrang   Namen der Vorranggebiete des Regionalplans, die die Flaeche schneiden           A
  acker_r_ha   Ackerflaeche der Feldbloecke im Umkreis RADIUS_KM (Luftlinie)                    A
  geeignet     1 = unbebaut_ha >= MIN_FREI_HA, d_wohnen_m >= MIN_ABSTAND_WOHNEN_M,
               nicht schutz, nicht ueg, kein rp_vorrang; ODER stillgelegt mit hallen_ha > 0
               und nicht schutz / ueg / rp_vorrang                                              A
  frei_ha, planrecht, verfuegbar_jahre, hallen, altlast, quelle_m                               M
"""
import os
import glob
import time
import numpy as np
from qgis.core import (QgsProject, QgsVectorLayer, QgsFeature, QgsField, QgsGeometry,
                       QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsFeatureRequest,
                       QgsSpatialIndex)
from qgis.PyQt.QtCore import QVariant

# ---------------- EINSTELLUNGEN ----------------
GEO = r"C:\Users\rn38vuqu\Desktop\LauTra\Geodaten"
DLM_SIE02   = GEO + r"\basisdlm_sn_shape\basisdlm_sn_shape\sie02_f.shp"
DLM_STRASSE = GEO + r"\basisdlm_sn_shape\basisdlm_sn_shape\ver01_l.shp"
OSM         = GEO + r"\osm\sachsen-260824-free.shp\gis_osm_{}_free_1.shp"
BROWNFIELD  = GEO + r"\Industrie\brownfield_vekoren.shp"
GEMEINDEN   = GEO + r"\gem_bb_sn\gem_bb_sn.shp"                      # Felder ARS, GEN
KREIS_ARS   = {"14625": "Bautzen", "14626": "Goerlitz"}
FELDBLOECKE = GEO + r"\feldbloecke_SN\Feldbloecke_Lausitz_AL.shp"
SG          = GEO + r"\schutzgebiete_SN\stand_01_01_2026\{0}\{0}\{0}.shp"
SCHUTZ      = [SG.format("nsg"), SG.format("nlp"), SG.format("fnd"), GEO + r"\schutzgebiete_SN\natura2000_bzgr.shp"]
LSG         = [SG.format("lsg")]
UEG         = [GEO + r"\hochwasser_grundwasser\ueberschwemmungsgebiete\Daten\UEG_SN.shp"]
UEGEF       = [GEO + r"\hochwasser_grundwasser\ueberschwemmungsgebiete\Daten\UEGEF_SN.shp"]
RP_VORRANG  = GEO + r"\regionalplanung\02_regionalplandaten_2023_rpv_ol-ns\Regionalplandaten_2023_RPV_OL-NS\Freiraum\Vorranggebiete\vr_*.shp"
MIT_HANDEL  = False      # auch DLM-Funktion 1400 Handel und Dienstleistung
MIT_GEBAEUDEN = True     # Gebaeudeanteil rechnen (dauert am laengsten)
RADIUS_KM   = 25.0       # Umkreis Rohstoffbasis (Annahme)
ZIEL_PUFFER_KM = 10.0    # Ziele bis 10 km ausserhalb der Kreise
HALLEN_TYPEN = ("industrial", "warehouse", "manufacture", "hangar", "factory", "storage", "depot")
MIN_FREI_HA = 3.0        # Annahme
MIN_ABSTAND_WOHNEN_M = 300.0   # Annahme
# ------------------------------------------------

FKT_NAME = {"1700": "Industrie_Gewerbe", "1740": "Lagerplatz", "1400": "Handel_Dienstleistung"}
ZIEL = QgsCoordinateReferenceSystem("EPSG:25833")
PRJ = QgsProject.instance()

t0 = time.time()
def info(*a):
    print("[%5.0f s]" % (time.time() - t0), *a)

def oeffne(pfad, sql=None):
    if not os.path.exists(pfad):
        raise Exception("Datei nicht gefunden: " + pfad)
    l = QgsVectorLayer(pfad, os.path.basename(pfad), "ogr")
    if not l.isValid():
        raise Exception("Layer laesst sich nicht oeffnen: " + pfad)
    if sql:
        if not l.setSubsetString(sql):
            raise Exception("Filter nicht moeglich (" + sql + ") in " + pfad)
    return l

# ---- Gemeinden und Untersuchungsgebiet ----
info("Gemeinden laden ...")
gl = oeffne(GEMEINDEN)
tg = QgsCoordinateTransform(gl.crs(), ZIEL, PRJ)
GEM = []
for f in gl.getFeatures():
    ars = str(f["ARS"])
    if ars[:5] in KREIS_ARS:
        g = QgsGeometry(f.geometry())
        g.transform(tg)
        GEM.append((ars, str(f["GEN"]), g))
if not GEM:
    raise Exception("Keine Gemeinde mit ARS 14625/14626 gefunden.")
gem_index = QgsSpatialIndex()
for i, (_, _, g) in enumerate(GEM):
    ft = QgsFeature(i)
    ft.setGeometry(g)
    gem_index.addFeature(ft)
REGION = QgsGeometry.unaryUnion([g for _, _, g in GEM])
BB_REG = REGION.boundingBox()
BB_WEIT = REGION.boundingBox()
BB_WEIT.grow(RADIUS_KM * 1000)
BB_ZIEL = REGION.boundingBox()
BB_ZIEL.grow(ZIEL_PUFFER_KM * 1000)
ZIEL_GEBIET = REGION.buffer(ZIEL_PUFFER_KM * 1000, 8)
info("  Gemeinden:", len(GEM))

def gemeinde_von(pt):
    for i in gem_index.intersects(pt.boundingBox()):
        if GEM[i][2].contains(pt):
            return GEM[i]
    return None

def lies_layer(l, bb=None):
    """Objekte eines Layers im Gebiet als Liste (Geometrie EPSG:25833, Feature)."""
    bb = bb or BB_WEIT
    out = []
    tr = QgsCoordinateTransform(l.crs(), ZIEL, PRJ)
    rect = QgsCoordinateTransform(ZIEL, l.crs(), PRJ).transformBoundingBox(bb)
    for f in l.getFeatures(QgsFeatureRequest().setFilterRect(rect)):
        g = QgsGeometry(f.geometry())
        if g.isNull() or g.isEmpty():
            continue
        if not g.isGeosValid():
            g = g.makeValid()
        g.transform(tr)
        out.append((g, f))
    return out

def lies(pfad, sql=None, bb=None):
    return lies_layer(oeffne(pfad, sql), bb)

def index_aus(objekte):
    idx = QgsSpatialIndex(QgsSpatialIndex.FlagStoreFeatureGeometries)
    for i, (g, _) in enumerate(objekte):
        ft = QgsFeature(i)
        ft.setGeometry(g)
        idx.addFeature(ft)
    return idx

def naechste(idx, objekte, geom):
    if not objekte:
        return None
    ids = idx.nearestNeighbor(geom, 3)
    return min(geom.distance(objekte[i][0]) for i in ids) if ids else None

# ---- 1 Kandidaten ----
info("1/6 Kandidaten: Basis-DLM Industrie- und Gewerbeflaechen ...")
fkt = ["1700", "1740"] + (["1400"] if MIT_HANDEL else [])
dlm = lies(DLM_SIE02, "\"OBJART\" = '41002' AND \"FKT\" IN (%s)" % ",".join("'%s'" % x for x in fkt), BB_REG)
info("  DLM-Flaechen:", len(dlm))
# aneinandergrenzende Flaechen zusammenfassen
gebiete = QgsGeometry.unaryUnion([g for g, _ in dlm])
teile = [QgsGeometry.fromPolygonXY(p) for p in gebiete.asMultiPolygon()] if gebiete.isMultipart() \
    else [gebiete]
teil_index = index_aus([(t, None) for t in teile])
info_teil = [{"namen": set(), "fkt": {}} for _ in teile]
for g, f in dlm:
    p = g.pointOnSurface()
    for i in teil_index.intersects(p.boundingBox()):
        if teile[i].intersects(p):
            if f["NAM"]:
                info_teil[i]["namen"].add(str(f["NAM"]))
            k = str(f["FKT"])
            info_teil[i]["fkt"][k] = info_teil[i]["fkt"].get(k, 0.0) + g.area()
            break
KAND = []
def kandidat(g, typ, name, fkt_text):
    pt = g.pointOnSurface()
    gm = gemeinde_von(pt)
    if gm is None:
        return
    KAND.append({"geom": g, "pt": pt, "typ": typ, "name": name, "gem_ars": gm[0], "gemeinde": gm[1],
                 "kreis": KREIS_ARS[gm[0][:5]], "flaeche_ha": g.area() / 1e4, "dlm_funktion": fkt_text})
for t, it in zip(teile, info_teil):
    summe = sum(it["fkt"].values()) or 1.0
    fkt_text = "; ".join("%s %.0f%%" % (FKT_NAME.get(k, k), 100 * v / summe)
                         for k, v in sorted(it["fkt"].items(), key=lambda x: -x[1]))
    kandidat(t, "dlm", "; ".join(sorted(it["namen"]))[:250], fkt_text)
n_dlm = len(KAND)
for g, f in lies(BROWNFIELD, None, BB_REG):
    nm = f["name"] if f.fields().indexOf("name") >= 0 and f["name"] else ""
    kandidat(g, "brownfield", str(nm), "")
info("  Kandidaten: DLM-Gebiete", n_dlm, "| Brownfields", len(KAND) - n_dlm)
kand_index = index_aus([(k["geom"], None) for k in KAND])

# ---- 2 Gebaeudeanteil ----
if MIT_GEBAEUDEN:
    info("2/6 OSM-Gebaeude verschneiden (dauert) ...")
    bebaut = np.zeros(len(KAND))
    hallen = np.zeros(len(KAND))
    typ_feld = None
    lb = oeffne(OSM.format("buildings_a"))
    tb = QgsCoordinateTransform(lb.crs(), ZIEL, PRJ)
    rect = QgsCoordinateTransform(ZIEL, lb.crs(), PRJ).transformBoundingBox(BB_REG)
    n_geb = 0
    for f in lb.getFeatures(QgsFeatureRequest().setFilterRect(rect)):
        g = QgsGeometry(f.geometry())
        if g.isNull():
            continue
        g.transform(tb)
        n_geb += 1
        if typ_feld is None:
            typ_feld = f.fields().indexOf("type")
        ist_halle = typ_feld >= 0 and str(f[typ_feld]) in HALLEN_TYPEN
        for i in kand_index.intersects(g.boundingBox()):
            kg = KAND[i]["geom"]
            if kg.intersects(g):
                a = kg.intersection(g).area()
                bebaut[i] += a
                if ist_halle:
                    hallen[i] += a
    for i, k in enumerate(KAND):
        k["bebaut_anteil"] = min(1.0, bebaut[i] / (k["flaeche_ha"] * 1e4)) if k["flaeche_ha"] > 0 else None
        k["hallen_ha"] = hallen[i] / 1e4
    info("  Gebaeude gelesen:", n_geb)
else:
    info("2/6 Gebaeude uebersprungen (MIT_GEBAEUDEN = False)")
    for k in KAND:
        k["bebaut_anteil"] = None
        k["hallen_ha"] = None

# ---- 3 Entfernungen ----
info("3/6 Entfernungen ...")
def im_zielgebiet(obj):
    return [(g, f) for g, f in obj if g.intersects(ZIEL_GEBIET)]
THEMEN = {
    "d_aanschl_km": lambda: lies(OSM.format("traffic"), "\"fclass\" = 'motorway_junction'", BB_ZIEL),
    "d_bstr_km":    lambda: lies(DLM_STRASSE, "\"OBJART\" = '42003' AND \"WDM\" = '1303'", BB_ZIEL),
    "d_sstr_km":    lambda: lies(DLM_STRASSE, "\"OBJART\" = '42003' AND \"WDM\" = '1305'", BB_ZIEL),
    "d_uw_km":      lambda: lies(DLM_SIE02, "\"OBJART\" = '41002' AND \"FKT\" = '2540'", BB_ZIEL),
    "d_wohnen_m":   lambda: lies(DLM_SIE02, "\"OBJART\" IN ('41001','41006')", BB_ZIEL),
}
for spalte, holen in THEMEN.items():
    obj = im_zielgebiet(holen())
    idx = index_aus(obj)
    for k in KAND:
        d = naechste(idx, obj, k["geom"])
        k[spalte] = None if d is None else (round(d, 0) if spalte.endswith("_m") else round(d / 1000.0, 2))
    info("  %-13s Objekte: %d" % (spalte, len(obj)))

# ---- 4 Schutz, Hochwasser, Regionalplan ----
info("4/6 Schutzgebiete, Hochwasser, Regionalplan ...")
def schneidet(pfade, spalte, namen=False):
    objekte = []
    for p in pfade:
        if not os.path.exists(p):
            info("  fehlt, uebersprungen:", p)
            continue
        kurz = os.path.splitext(os.path.basename(p))[0].replace("_2gf", "")
        objekte += [(g, kurz) for g, _ in lies(p, None, BB_REG)]
    if not objekte:
        for k in KAND:
            k[spalte] = None
        return
    idx = index_aus(objekte)
    for k in KAND:
        treffer = sorted({objekte[i][1] for i in idx.intersects(k["geom"].boundingBox())
                          if k["geom"].intersects(objekte[i][0])})
        k[spalte] = "; ".join(treffer) if namen else int(bool(treffer))
    info("  %-10s Objekte: %d" % (spalte, len(objekte)))
schneidet(SCHUTZ, "schutz")
schneidet(LSG, "lsg")
schneidet(UEG, "ueg")
schneidet(UEGEF, "uegef")
schneidet(sorted(glob.glob(RP_VORRANG)), "rp_vorrang", namen=True)
still = [(g, "zus2100") for g, _ in lies(DLM_SIE02, "\"ZUS\" = '2100'", BB_REG)]
still_idx = index_aus(still)
for k in KAND:
    k["stillgelegt"] = int(k["typ"] == "brownfield" or any(
        k["geom"].intersects(still[i][0]) for i in still_idx.intersects(k["geom"].boundingBox())))
info("  stillgelegt: DLM-Flaechen mit ZUS 2100:", len(still), "| Kandidaten stillgelegt:",
     sum(k["stillgelegt"] for k in KAND))

# ---- 5 Rohstoffbasis ----
info("5/6 Ackerflaeche im Umkreis", RADIUS_KM, "km ...")
xy, ha = [], []
for g, _ in lies(FELDBLOECKE):
    p = g.centroid().asPoint()
    xy.append((p.x(), p.y()))
    ha.append(g.area() / 1e4)
xy, ha = np.array(xy), np.array(ha)
r2 = (RADIUS_KM * 1000.0) ** 2
for k in KAND:
    p = k["pt"].asPoint()
    k["acker_r_ha"] = round(float(ha[((xy[:, 0] - p.x()) ** 2 + (xy[:, 1] - p.y()) ** 2) <= r2].sum()), 0)

# ---- 6 Filter und Layer ----
info("6/6 Layer anlegen ...")
for k in KAND:
    ba = k["bebaut_anteil"]
    k["unbebaut_ha"] = None if ba is None else k["flaeche_ha"] * (1.0 - ba)
    frei = k["unbebaut_ha"] if k["unbebaut_ha"] is not None else k["flaeche_ha"]
    frei_ok = frei >= MIN_FREI_HA and (k["d_wohnen_m"] is None or k["d_wohnen_m"] >= MIN_ABSTAND_WOHNEN_M)
    bestand_ok = k["stillgelegt"] == 1 and (k["hallen_ha"] or 0) > 0
    k["geeignet"] = int((frei_ok or bestand_ok)
                        and not k.get("schutz") and not k.get("ueg") and not k.get("rp_vorrang"))

FELDER = [("id", QVariant.Int), ("typ", QVariant.String), ("name", QVariant.String),
          ("gemeinde", QVariant.String), ("gem_ars", QVariant.String), ("kreis", QVariant.String),
          ("flaeche_ha", QVariant.Double), ("dlm_funktion", QVariant.String),
          ("bebaut_anteil", QVariant.Double), ("unbebaut_ha", QVariant.Double), ("hallen_ha", QVariant.Double),
          ("stillgelegt", QVariant.Int),
          ("d_aanschl_km", QVariant.Double), ("d_bstr_km", QVariant.Double), ("d_sstr_km", QVariant.Double),
          ("d_uw_km", QVariant.Double), ("d_wohnen_m", QVariant.Double),
          ("schutz", QVariant.Int), ("lsg", QVariant.Int), ("ueg", QVariant.Int), ("uegef", QVariant.Int),
          ("rp_vorrang", QVariant.String),
          ("acker_r_ha", QVariant.Double), ("geeignet", QVariant.Int),
          ("frei_ha", QVariant.Double), ("planrecht", QVariant.String), ("verfuegbar_jahre", QVariant.String),
          ("hallen", QVariant.String), ("altlast", QVariant.String), ("quelle_m", QVariant.String)]

def wert(k, name, i):
    if name == "id":
        return i
    v = k.get(name)
    return round(v, 3) if isinstance(v, float) else v

lp = QgsVectorLayer("MultiPolygon?crs=EPSG:25833", "Werk_Kandidaten_Flaechen", "memory")
lt = QgsVectorLayer("Point?crs=EPSG:25833", "Werk_Kandidaten", "memory")
for l in (lp, lt):
    l.dataProvider().addAttributes([QgsField(n, t) for n, t in FELDER])
    l.updateFields()
fp, ft = [], []
for i, k in enumerate(KAND, start=1):
    attr = [wert(k, n, i) for n, _ in FELDER]
    g = QgsGeometry(k["geom"])
    g.convertToMultiType()
    f = QgsFeature()
    f.setGeometry(g)
    f.setAttributes(attr)
    fp.append(f)
    f2 = QgsFeature()
    f2.setGeometry(k["pt"])
    f2.setAttributes(attr)
    ft.append(f2)
for l, feats in ((lp, fp), (lt, ft)):
    ok, _ = l.dataProvider().addFeatures(feats)
    if not ok:
        raise Exception("Objekte konnten nicht angelegt werden in %s: %s" % (l.name(), l.dataProvider().lastError()))
ziel_gruppe = PRJ.layerTreeRoot().findGroup("6 Ergebnis")
for l, feats in ((lp, fp), (lt, ft)):
    l.updateExtents()
    if ziel_gruppe is not None:
        PRJ.addMapLayer(l, False)
        ziel_gruppe.addLayer(l)
    else:
        PRJ.addMapLayer(l)
    info("  %s: %d Objekte" % (l.name(), l.featureCount()))

info("fertig. Kandidaten:", len(KAND), "| geeignet nach Filter:", sum(k["geeignet"] for k in KAND))
for kr in KREIS_ARS.values():
    ks = [k for k in KAND if k["kreis"] == kr]
    info("  %-9s Kandidaten %4d | geeignet %4d | Flaeche %7.0f ha" %
         (kr, len(ks), sum(k["geeignet"] for k in ks), sum(k["flaeche_ha"] for k in ks)))
info("  Layer sind TEMPORAER (nicht gespeichert).")
