# -*- coding: utf-8 -*-
"""
Ackerzahl und Bodenzahl je Feldblock, je Gemeinde und je Landkreis (Bautzen, Goerlitz).

Ausfuehren in der QGIS-Python-Konsole:
  Erweiterungen > Python-Konsole > Editor anzeigen > Datei oeffnen > Ausfuehren (gruener Pfeil).
Die Layer muessen NICHT im Projekt geladen sein, das Skript liest die Dateien direkt.
Nur die Werte im Block EINSTELLUNGEN anpassen.

TEIL A  Rastern der Bodenschaetzung (bs_fd_lausitz.shp) auf das 10-m-Referenzraster (EPSG:25833)
  bs_ackerzahl_10m.tif   Feld AG_ZAHL   (Acker- bzw. Gruenlandzahl, 0 = keine Angabe = NoData)
  bs_bodenzahl_10m.tif   Feld GRUNDZAHL (Boden- bzw. Gruenlandgrundzahl, 0 = NoData)
  bs_schaetzart_10m.tif  1 = Ackerschaetzung, 2 = Gruenlandschaetzung (Feld BODENSTUFE gefuellt)
  Gibt es eine Datei schon, wird sie wiederverwendet und NICHT ueberschrieben (ausser NEU_RASTERN = True).

TEIL B  Statistik
  feldbloecke_ackerzahl.csv  je Feldblock: fb_id; kreis_ars; kreis; gem_ars; gemeinde; flaeche_ha;
                             az_mittel; bz_mittel; anteil_gl_schaetzung; az_pixel
                             vg_code; vg_nr; vergleichsgebiet; wirtschaftsgebiet
  kreise_ackerzahl.csv       je Kreis    } ars; name; anzahl_feldbloecke; flaeche_ha; flaeche_mit_az_ha;
  gemeinden_ackerzahl.csv    je Gemeinde } az_mittel; az_p10; az_p50; az_p90; bz_mittel; anteil_gl_schaetzung
  kreis_vg_ackerzahl.csv     je Kreis x Vergleichsgebiet (LfULG), gleiche Spalten
  Vergleichsgebiet je Feldblock: haeufigster Wert (Mehrheit) im Raster Region_VG_LK_10m.tif.
  Kodierung dort: 1. Stelle Kreis (1 = Bautzen, 2 = Goerlitz), Stelle 2-4 = VG_NR des LfULG.
  CSV: Trenner ;  Dezimalkomma  ASCII  CRLF.
  Mittelwerte sind pixelgewichtet (= flaechengewichtet ueber die Flaeche mit AZ-Angabe).
  Perzentile: ueber die Feldblock-Mittel, gewichtet mit der Pixelzahl.
  Kreis und Gemeinde: jeweils die Flaeche mit der groessten Ueberlappung.

Das Skript veraendert keine vorhandenen Dateien. Es schreibt nur die drei Raster (falls noch nicht da)
und die vier CSV-Dateien.
"""
import os, csv, math, tempfile
import processing
from qgis.core import QgsVectorLayer, QgsRasterLayer

# ---------------- EINSTELLUNGEN ----------------
GEO = r"C:\Users\rn38vuqu\Desktop\LauTra\Geodaten"
DATEI_BODENSCHAETZUNG = GEO + r"\kennwerte_der_bodenfuntkion\bs_fd_lausitz.shp"
DATEI_REFERENZRASTER  = GEO + r"\feldbloecke_SN\ackermaske_10m.tif"     # gibt Raster, Ausdehnung, 10 m vor
DATEI_FELDBLOECKE     = GEO + r"\feldbloecke_SN\Feldbloecke_Lausitz_AL.shp"
FELD_FB_ID            = "FB_FLIK"
FELD_FB_FLAECHE       = "FB_A_FLAE"                                     # amtliche Flaeche in ha
DATEI_KREISE          = GEO + r"\Lausitz_BB_SN\SN_KRS_Lausitz.shp"     # nur Bautzen und Goerlitz
DATEI_GEMEINDEN       = GEO + r"\gem_bb_sn\gem_bb_sn.shp"              # liegt in EPSG:25832, wird umprojiziert
DATEI_VG_RASTER       = GEO + r"\Kulissen\vergleichsgebiete_sn\Daten\Region_VG_LK_10m.tif"
KREIS_ARS             = ("14625", "14626")                             # Bautzen, Goerlitz
ORDNER_RASTER         = GEO + r"\boden"
AUSGABE_ORDNER        = r"C:\Users\rn38vuqu\Desktop\LauTra\lautra-stoffstrom\data\oekonomie"
NEU_RASTERN           = False
# ------------------------------------------------

ZIEL_KBS = "EPSG:25833"
# LfULG-Vergleichsgebiete im Gebiet (aus Vergleichsgebiete.dbf), Wirtschaftsgebiet 1 = Heide, 2 = Loess
VG_NAMEN = {112: ("Lausitzer Heide- und Teichgebiet", "Saechsische Heide- und Teichlandschaft"),
            223: ("Mittelsaechsische Platte", "Saechsisches Loessgebiet"),
            231: ("Lausitzer Platte, Zittauer Becken und Oberlausitzer Bergland", "Saechsisches Loessgebiet"),
            232: ("Elbsandsteingebirge und Zittauer Gebirge", "Saechsisches Loessgebiet")}

def lade(pfad, name):
    if not os.path.exists(pfad):
        raise Exception("Datei nicht gefunden: " + pfad)
    l = QgsVectorLayer(pfad, name, "ogr")
    if not l.isValid():
        raise Exception("Layer laesst sich nicht oeffnen: " + pfad)
    return l

def pruefe_felder(l, felder):
    da = [x.name() for x in l.fields()]
    for f in felder:
        if f not in da:
            raise Exception("Spalte '" + f + "' fehlt in " + l.name() + ". Vorhanden: " + ", ".join(da))

bs  = lade(DATEI_BODENSCHAETZUNG, "bodenschaetzung")
fb  = lade(DATEI_FELDBLOECKE, "feldbloecke")
kr  = lade(DATEI_KREISE, "kreise")
gem = lade(DATEI_GEMEINDEN, "gemeinden")
pruefe_felder(bs, ["AG_ZAHL", "GRUNDZAHL", "BODENSTUFE"])
pruefe_felder(fb, [FELD_FB_ID, FELD_FB_FLAECHE])
pruefe_felder(kr, ["ARS", "GEN"])
pruefe_felder(gem, ["ARS", "GEN"])

ref = QgsRasterLayer(DATEI_REFERENZRASTER, "referenz")
if not ref.isValid():
    raise Exception("Referenzraster laesst sich nicht oeffnen: " + DATEI_REFERENZRASTER)
if ref.crs().authid() != ZIEL_KBS:
    raise Exception("Referenzraster ist nicht " + ZIEL_KBS + ", sondern " + ref.crs().authid())
for l in (bs, fb, kr):
    if l.crs().authid() != ZIEL_KBS:
        raise Exception(l.name() + " ist nicht " + ZIEL_KBS + ", sondern " + l.crs().authid() + ". Bitte vorher umprojizieren.")
e = ref.extent()
AUSDEHNUNG = "%f,%f,%f,%f [%s]" % (e.xMinimum(), e.xMaximum(), e.yMinimum(), e.yMaximum(), ZIEL_KBS)
PIX = ref.rasterUnitsPerPixelX()
print("Referenzraster:", ref.width(), "x", ref.height(), "Pixel,", PIX, "m,", AUSDEHNUNG)
os.makedirs(ORDNER_RASTER, exist_ok=True)
os.makedirs(AUSGABE_ORDNER, exist_ok=True)

# =============== TEIL A: Rastern ===============
R_AZ = os.path.join(ORDNER_RASTER, "bs_ackerzahl_10m.tif")
R_BZ = os.path.join(ORDNER_RASTER, "bs_bodenzahl_10m.tif")
R_SA = os.path.join(ORDNER_RASTER, "bs_schaetzart_10m.tif")

def rastern(quelle, feld, ziel):
    if os.path.exists(ziel) and not NEU_RASTERN:
        print("   vorhanden, wird wiederverwendet:", ziel)
        return
    processing.run("gdal:rasterize", {
        "INPUT": quelle, "FIELD": feld, "BURN": 0, "USE_Z": False,
        "UNITS": 1, "WIDTH": PIX, "HEIGHT": PIX,          # 1 = Georeferenzierte Einheiten (m)
        "EXTENT": AUSDEHNUNG, "NODATA": 0, "INIT": 0,     # 0 = keine Angabe
        "INVERT": False, "DATA_TYPE": 0,                  # 0 = Byte (0..255)
        "OPTIONS": "COMPRESS=DEFLATE", "EXTRA": "", "OUTPUT": ziel})
    print("   geschrieben:", ziel)

print("A1/3 Schaetzart-Feld berechnen ...")
tmp = os.path.join(tempfile.gettempdir(), "bs_fd_lausitz_schaetzart.gpkg")
if not (os.path.exists(R_SA) and not NEU_RASTERN):
    processing.run("native:fieldcalculator", {
        "INPUT": bs, "FIELD_NAME": "schaetzart", "FIELD_TYPE": 1, "FIELD_LENGTH": 1, "FIELD_PRECISION": 0,
        "FORMULA": "CASE WHEN \"BODENSTUFE\" IS NULL OR trim(\"BODENSTUFE\") = '' THEN 1 ELSE 2 END",
        "OUTPUT": tmp})
print("A2/3 Rastern (je Raster einige Minuten) ...")
rastern(DATEI_BODENSCHAETZUNG, "AG_ZAHL", R_AZ)
rastern(DATEI_BODENSCHAETZUNG, "GRUNDZAHL", R_BZ)
rastern(tmp, "schaetzart", R_SA)
print("A3/3 Raster fertig.")

# =============== TEIL B: Statistik ===============
print("B1/4 Zonale Statistik je Feldblock ...")
zs = processing.run("native:zonalstatisticsfb", {"INPUT": fb, "INPUT_RASTER": R_AZ, "RASTER_BAND": 1,
        "COLUMN_PREFIX": "az_", "STATISTICS": [0, 2], "OUTPUT": "TEMPORARY_OUTPUT"})["OUTPUT"]   # 0 Anzahl, 2 Mittel
zs = processing.run("native:zonalstatisticsfb", {"INPUT": zs, "INPUT_RASTER": R_BZ, "RASTER_BAND": 1,
        "COLUMN_PREFIX": "bz_", "STATISTICS": [2], "OUTPUT": "TEMPORARY_OUTPUT"})["OUTPUT"]
zs = processing.run("native:zonalstatisticsfb", {"INPUT": zs, "INPUT_RASTER": R_SA, "RASTER_BAND": 1,
        "COLUMN_PREFIX": "sa_", "STATISTICS": [2], "OUTPUT": "TEMPORARY_OUTPUT"})["OUTPUT"]
if not os.path.exists(DATEI_VG_RASTER):
    raise Exception("Datei nicht gefunden: " + DATEI_VG_RASTER)
zs = processing.run("native:zonalstatisticsfb", {"INPUT": zs, "INPUT_RASTER": DATEI_VG_RASTER, "RASTER_BAND": 1,
        "COLUMN_PREFIX": "vg_", "STATISTICS": [9], "OUTPUT": "TEMPORARY_OUTPUT"})["OUTPUT"]   # 9 = Mehrheit

print("B2/4 Gemeinden umprojizieren und auf Bautzen/Goerlitz begrenzen ...")
ausdruck = " OR ".join("left(\"ARS\", 5) = '%s'" % a for a in KREIS_ARS)
g = processing.run("native:extractbyexpression", {"INPUT": gem, "EXPRESSION": ausdruck,
        "OUTPUT": "TEMPORARY_OUTPUT"})["OUTPUT"]
g = processing.run("native:reprojectlayer", {"INPUT": g, "TARGET_CRS": ZIEL_KBS,
        "OUTPUT": "TEMPORARY_OUTPUT"})["OUTPUT"]
print("   Gemeinden:", g.featureCount())

print("B3/4 Kreis und Gemeinde zuordnen (groesste Ueberlappung) ...")
jn = processing.run("native:joinattributesbylocation", {"INPUT": zs, "PREDICATE": [0], "JOIN": kr,
        "JOIN_FIELDS": ["ARS", "GEN"], "METHOD": 2, "DISCARD_NONMATCHING": False,
        "PREFIX": "kr_", "OUTPUT": "TEMPORARY_OUTPUT"})["OUTPUT"]
jn = processing.run("native:joinattributesbylocation", {"INPUT": jn, "PREDICATE": [0], "JOIN": g,
        "JOIN_FIELDS": ["ARS", "GEN"], "METHOD": 2, "DISCARD_NONMATCHING": False,
        "PREFIX": "gem_", "OUTPUT": "TEMPORARY_OUTPUT"})["OUTPUT"]

print("B4/4 CSV schreiben ...")
def ascii(s):
    s = "" if s is None or str(s) == "NULL" else str(s)
    for a, b in (("ae", "ä"), ("oe", "ö"), ("ue", "ü"), ("Ae", "Ä"), ("Oe", "Ö"), ("Ue", "Ü"), ("ss", "ß")):
        s = s.replace(b, a)
    return s.encode("ascii", "replace").decode("ascii").replace(";", ",")
def zahl(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(x) else x
def dez(x, n=2):
    return "" if x is None else (("%." + str(n) + "f") % x).replace(".", ",")

daten = []
for f in jn.getFeatures():
    sa = zahl(f["sa_mean"])
    vg = zahl(f["vg_majority"]); vg = int(vg) if vg else None
    vg_nr = vg % 1000 if vg else None
    fl = zahl(f[FELD_FB_FLAECHE])
    daten.append({
        "fb_id": ascii(f[FELD_FB_ID]),
        "kreis_ars": ascii(f["kr_ARS"]), "kreis": ascii(f["kr_GEN"]),
        "gem_ars": ascii(f["gem_ARS"]), "gemeinde": ascii(f["gem_GEN"]),
        "flaeche_ha": fl if fl is not None else f.geometry().area() / 10000.0,
        "az": zahl(f["az_mean"]), "bz": zahl(f["bz_mean"]),
        "gl": None if sa is None else sa - 1.0,              # Mittel aus 1/2 minus 1 = Anteil Gruenlandschaetzung
        "pix": int(zahl(f["az_count"]) or 0),
        "vg_code": str(vg) if vg else "", "vg_nr": str(vg_nr) if vg_nr else "",
        "vg_name": VG_NAMEN.get(vg_nr, ("", ""))[0], "wg_name": VG_NAMEN.get(vg_nr, ("", ""))[1]})

with open(os.path.join(AUSGABE_ORDNER, "feldbloecke_ackerzahl.csv"), "w", newline="", encoding="ascii") as fh:
    w = csv.writer(fh, delimiter=";", lineterminator="\r\n")
    w.writerow(["fb_id", "kreis_ars", "kreis", "gem_ars", "gemeinde", "flaeche_ha",
                "az_mittel", "bz_mittel", "anteil_gl_schaetzung", "az_pixel",
                "vg_code", "vg_nr", "vergleichsgebiet", "wirtschaftsgebiet"])
    for d in daten:
        w.writerow([d["fb_id"], d["kreis_ars"], d["kreis"], d["gem_ars"], d["gemeinde"], dez(d["flaeche_ha"], 4),
                    dez(d["az"]), dez(d["bz"]), dez(d["gl"], 3), d["pix"],
                    d["vg_code"], d["vg_nr"], d["vg_name"], d["wg_name"]])

def gew_quantil(werte, q):
    werte = sorted(werte); ges = sum(g for _, g in werte); s = 0.0
    for v, g in werte:
        s += g
        if s >= q * ges:
            return v
    return werte[-1][0]
def gew_mittel(dk, schluessel):
    w = [(d[schluessel], d["pix"]) for d in dk if d[schluessel] is not None and d["pix"] > 0]
    s = sum(g for _, g in w)
    return (sum(v * g for v, g in w) / s) if s else None

def aggregat(dateiname, ars_feld, name_feld, ausgabe_konsole):
    with open(os.path.join(AUSGABE_ORDNER, dateiname), "w", newline="", encoding="ascii") as fh:
        w = csv.writer(fh, delimiter=";", lineterminator="\r\n")
        w.writerow(["ars", "name", "anzahl_feldbloecke", "flaeche_ha", "flaeche_mit_az_ha", "az_mittel",
                    "az_p10", "az_p50", "az_p90", "bz_mittel", "anteil_gl_schaetzung"])
        for ars in sorted({d[ars_feld] for d in daten}):
            dk = [d for d in daten if d[ars_feld] == ars]
            mit = [(d["az"], d["pix"]) for d in dk if d["az"] is not None and d["pix"] > 0]
            az = gew_mittel(dk, "az")
            zeile = [ars or "ohne", dk[0][name_feld] or "ohne Zuordnung", len(dk),
                     dez(sum(d["flaeche_ha"] for d in dk), 1), dez(sum(d["pix"] for d in dk) * PIX * PIX / 10000.0, 1),
                     dez(az, 1),
                     dez(gew_quantil(mit, .1), 1) if mit else "", dez(gew_quantil(mit, .5), 1) if mit else "",
                     dez(gew_quantil(mit, .9), 1) if mit else "",
                     dez(gew_mittel(dk, "bz"), 1), dez(gew_mittel(dk, "gl"), 3)]
            w.writerow(zeile)
            if ausgabe_konsole:
                print("  ", zeile[1], "| Feldbloecke:", zeile[2], "| Flaeche ha:", zeile[3],
                      "| mit AZ ha:", zeile[4], "| AZ-Mittel:", zeile[5], "| P10/P50/P90:", zeile[6], zeile[7], zeile[8])

aggregat("kreise_ackerzahl.csv", "kreis_ars", "kreis", True)
aggregat("gemeinden_ackerzahl.csv", "gem_ars", "gemeinde", False)
for d in daten:                                   # Schluessel Kreis x Vergleichsgebiet
    d["kvg"] = d["vg_code"]
    d["kvg_name"] = (("Bautzen" if d["vg_code"][:1] == "1" else "Goerlitz") + " / " + d["vg_name"]) if d["vg_code"] else ""
print("   Kreis x Vergleichsgebiet:")
aggregat("kreis_vg_ackerzahl.csv", "kvg", "kvg_name", True)
print("   Gemeinden:", len({d["gem_ars"] for d in daten}))
print("Fertig. CSV in:", AUSGABE_ORDNER)
print("Raster in:", ORDNER_RASTER)
