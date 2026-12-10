# -*- coding: utf-8 -*-
r"""
LauTra - Projekt A (agenten_flaechen.qgz): Liste der Feldblock-Agenten.
Je Feldblock: Kulturanteile (Thuenen), Ackerzahl, Vergleichsgebiet, Gemeinde und Standorteignung
aller Faserkulturen aus der Hemmnisanalyse.

Ausfuehren in der QGIS-Python-Konsole (Editor > Datei oeffnen > Ausfuehren). Braucht nur GDAL, numpy und
QGIS. SCHREIBT KEINE DATEIEN: Ergebnis sind zwei temporaere Layer im offenen Projekt
("Feldbloecke_Agenten" und "Feldbloecke_Agenten_Punkte"). Speichern selbst, z. B. in
Geodaten\agenten\agenten_flaechen.gpkg (Rechtsklick > Exportieren > Objekte speichern als).

Rechnung je Feldblock aus den 10-m-Pixeln (Ackermaske = 1 und im Feldblock):
  fb_nr, fb_flik  laufende Nummer, Feldblock-Kennung (FB_FLIK)
  ha_acker        Ackerflaeche im Feldblock (Pixel x 0,01 ha); 0 = kein Acker, dann keine Werte
  kreis, vg       haeufigster Wert in Region_VG_LK_10m.tif (Code = Kreis x 1000 + VG_NR)
  gem_ars, gemeinde  Gemeinde, in der der Innenpunkt des Feldblocks liegt (gem_bb_sn.shp)
  az_mittel       mittlere Ackerzahl (0 = keine Angabe, zaehlt nicht); az_anteil = Anteil Pixel mit AZ
  <kultur>_h      mittleres Hemmnis H bewirtschaftet (Band 2 von <kultur>_H.tif;
                  0 = kein Hemmnis, 1 = voll gehemmt) fuer jede Kultur in EIGNUNG
  <kultur>_s1s2   Flaechenanteil mit H <= 0,40 (Hemmnisklasse S1/S2)
  <kultur>_n2     Flaechenanteil mit H > 0,75 (N2)
  h_abd           Anteil der Pixel mit H-Wert (Abdeckung, aus der ersten Kultur)
  p_<kuerzel>     Anteil der Kultur ueber alle Pixel und Jahre JAHRE (Summe der p_ = 1);
                  p_keine = keine Angabe, p_sonst = Code nicht in KULTUREN
  kultur_haupt    Kultur mit dem groessten Anteil (ohne "keine")
  Punkte: pointOnSurface je Feldblock, gleiche Spalten.

Zum Testen AUSSCHNITT setzen (10 x 10 km); None = ganzes Gebiet.
"""
import os
import time
import numpy as np
from osgeo import gdal, ogr, osr
from qgis.core import (QgsProject, QgsVectorLayer, QgsFeature, QgsField, QgsGeometry,
                       QgsCoordinateReferenceSystem)
from qgis.PyQt.QtCore import QVariant

gdal.UseExceptions()

# ---------------- EINSTELLUNGEN ----------------
GEO = r"C:\Users\rn38vuqu\Desktop\LauTra\Geodaten"
RASTER_MASKE  = GEO + r"\feldbloecke_SN\ackermaske_10m.tif"          # Referenzgitter, 1 = Acker
FELDBLOECKE   = GEO + r"\feldbloecke_SN\Feldbloecke_Lausitz_AL.shp"
FELD_FB_ID    = "FB_FLIK"
RASTER_KULTUR = GEO + r"\landwirtschaft\tatsaechl_nutzung_{jahr}_10m.tif"
RASTER_AZ     = GEO + r"\boden\bs_ackerzahl_10m.tif"
RASTER_VG     = GEO + r"\Kulissen\vergleichsgebiete_sn\Daten\Region_VG_LK_10m.tif"
GEMEINDEN     = GEO + r"\gem_bb_sn\gem_bb_sn.shp"             # Felder ARS, GEN
EIGNUNG_ORDNER = GEO + r"\AAA_GISProjekte\Hemnissanalyse_LW\faktoren_faser\{}_H.tif"
EIGNUNG       = ["hanf", "lein", "nessel", "miscanthus", "sida", "silphie", "pappel", "weizengras"]
BAND_H_BEW    = 2                            # H bewirtschaftet
JAHRE         = list(range(2019, 2026))      # 7 Jahre
GRENZE_S1S2   = 0.40                         # H <= 0,40 -> S1/S2
GRENZE_N2     = 0.75                         # H >  0,75 -> N2
# Test-Ausschnitt in EPSG:25833 (xmin, ymin, xmax, ymax); None = ganzes Gebiet
AUSSCHNITT    = None
# ------------------------------------------------

KULTUREN = {200: "DGL", 1101: "WW", 1102: "WG", 1103: "WR", 1201: "SG", 1202: "HA", 1300: "MAIS",
            1401: "KART", 1402: "ZR", 1501: "RAPS", 1502: "SOBL", 1602: "AFUT", 1603: "GART",
            1611: "ERBS", 1612: "ABOH", 1613: "LUP", 1614: "SOJA", 3001: "GEH", 3002: "SLF",
            3003: "BRA", 3004: "SF", 3011: "GEHS", 4002: "HOPF", 4003: "PLAN"}
KLASSEN = ["KEINE"] + [KULTUREN[k] for k in sorted(KULTUREN)] + ["SONST"]   # Index 0 = keine Angabe
NK = len(KLASSEN)
LUT = np.full(65536, NK - 1, dtype=np.uint8)            # unbekannte Codes -> SONST
for i, k in enumerate(sorted(KULTUREN), start=1):
    LUT[k] = i
LUT[0] = 0
KREISE = {1: "Bautzen", 2: "Goerlitz"}

t0 = time.time()
def info(*a):
    print("[%5.0f s]" % (time.time() - t0), *a)

def oeffne(pfad):
    if not os.path.exists(pfad):
        raise Exception("Datei nicht gefunden: " + pfad)
    return gdal.Open(pfad)

# ---- Referenzgitter und Fenster ----
ref = oeffne(RASTER_MASKE)
GT = ref.GetGeoTransform()
PROJ = ref.GetProjection()
PIX_HA = abs(GT[1] * GT[5]) / 10000.0
if AUSSCHNITT:
    xmin, ymin, xmax, ymax = AUSSCHNITT
    XOFF = max(0, int((xmin - GT[0]) / GT[1]))
    YOFF = max(0, int((GT[3] - ymax) / -GT[5]))
    NX = min(ref.RasterXSize, int((xmax - GT[0]) / GT[1])) - XOFF
    NY = min(ref.RasterYSize, int((GT[3] - ymin) / -GT[5])) - YOFF
else:
    XOFF, YOFF, NX, NY = 0, 0, ref.RasterXSize, ref.RasterYSize
if NX <= 0 or NY <= 0:
    raise Exception("Ausschnitt liegt ausserhalb des Gitters.")
WGT = (GT[0] + XOFF * GT[1], GT[1], 0.0, GT[3] + YOFF * GT[5], 0.0, GT[5])
BOUNDS = (WGT[0], WGT[3] + NY * WGT[5], WGT[0] + NX * WGT[1], WGT[3])
info("Fenster", NX, "x", NY, "Pixel, Ursprung", WGT[0], WGT[3])

def gleiches_gitter(ds):
    g = ds.GetGeoTransform()
    return (ds.RasterXSize == ref.RasterXSize and ds.RasterYSize == ref.RasterYSize
            and all(abs(a - b) < 1e-3 for a, b in zip(g, GT)))

def lese(pfad, band=1):
    """Fenster des Rasters auf dem Referenzgitter; bei anderem Gitter wird (naechster Nachbar) umgerechnet."""
    ds = oeffne(pfad)
    if gleiches_gitter(ds):
        b = ds.GetRasterBand(band)
        return b.ReadAsArray(XOFF, YOFF, NX, NY), b.GetNoDataValue()
    info("  anderes Gitter, rechne um:", os.path.basename(pfad))
    w = gdal.Warp("", ds, format="MEM", outputBounds=BOUNDS, xRes=abs(GT[1]), yRes=abs(GT[5]),
                  dstSRS=PROJ, resampleAlg="near", bandList=[band])
    b = w.GetRasterBand(1)
    return b.ReadAsArray(), b.GetNoDataValue()

def mem_raster(dtype):
    ds = gdal.GetDriverByName("MEM").Create("", NX, NY, 1, dtype)
    ds.SetGeoTransform(WGT)
    ds.SetProjection(PROJ)
    return ds

# ---- 1 Feldbloecke rastern ----
info("1/3 Feldbloecke rastern ...")
shp = ogr.Open(FELDBLOECKE)
slyr = shp.GetLayer()
if slyr.GetLayerDefn().GetFieldIndex(FELD_FB_ID) < 0:
    raise Exception("Feld %s fehlt in %s" % (FELD_FB_ID, FELDBLOECKE))
srs_ref = osr.SpatialReference(wkt=PROJ)
srs_ref.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
srs_shp = slyr.GetSpatialRef()
trafo = None
if srs_shp is not None and not srs_shp.IsSame(srs_ref):
    srs_shp.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    trafo = osr.CoordinateTransformation(srs_shp, srs_ref)
    info("  Feldbloecke werden ins Rastersystem umprojiziert")
mds_fb = ogr.GetDriverByName("Memory").CreateDataSource("fb")
mlyr_fb = mds_fb.CreateLayer("fb", srs_ref, ogr.wkbMultiPolygon)
mlyr_fb.CreateField(ogr.FieldDefn("rid", ogr.OFTInteger))
if trafo is None:
    slyr.SetSpatialFilterRect(*[BOUNDS[0], BOUNDS[1], BOUNDS[2], BOUNDS[3]])
FLIK = [""]                                   # rid 0 = kein Feldblock
GEOM = [None]
for f in slyr:
    g = f.GetGeometryRef()
    if g is None:
        continue
    g = g.Clone()
    if trafo is not None:
        g.Transform(trafo)
    nf = ogr.Feature(mlyr_fb.GetLayerDefn())
    nf.SetField("rid", len(FLIK))
    nf.SetGeometry(g)
    mlyr_fb.CreateFeature(nf)
    FLIK.append(f.GetField(FELD_FB_ID) or "")
    GEOM.append(g.ExportToWkb())
FLIK = np.array(FLIK, dtype=object)
ds_fb = mem_raster(gdal.GDT_Int32)
gdal.RasterizeLayer(ds_fb, [1], mlyr_fb, options=["ATTRIBUTE=rid"])
FB = ds_fb.GetRasterBand(1).ReadAsArray().ravel()
del ds_fb, mds_fb
info("  Feldbloecke im Fenster:", len(FLIK) - 1)

maske, _ = lese(RASTER_MASKE)
idx = np.flatnonzero((maske.ravel() == 1) & (FB > 0))
del maske
if idx.size == 0:
    raise Exception("Keine Ackerpixel im Fenster.")
fbv = FB[idx].astype(np.int64)
info("  Ackerpixel in Feldbloecken:", idx.size, "=", round(idx.size * PIX_HA, 1), "ha")

# ---- 2 Kulturen je Jahr ----
info("2/3 Kulturen", JAHRE[0], "-", JAHRE[-1], "...")
jahre = []
CIDX = []
for j in JAHRE:
    p = RASTER_KULTUR.format(jahr=j)
    if not os.path.exists(p):
        info("  fehlt, uebersprungen:", p)
        continue
    a, nd = lese(p)
    c = a.ravel()[idx].astype(np.int64)
    del a
    keine = (c < 0) | (c > 65535)
    if nd is not None:
        keine |= (c == int(nd))
    c[keine] = 0
    CIDX.append(LUT[c])
    jahre.append(j)
if not jahre:
    raise Exception("Kein Kulturraster gefunden: " + RASTER_KULTUR)
info("  Jahre:", jahre)
pv = fbv
NP = len(FLIK) - 1

# ---- 3 Werte je Feldblock ----
info("3/3 Werte je Feldblock ...")
ok = pv > 0
pv_ok = pv[ok]
M = NP + 1
def summe(gewicht=None, auswahl=None):
    s = ok if auswahl is None else (ok & auswahl)
    w = None if gewicht is None else gewicht[s]
    return np.bincount(pv[s], weights=w, minlength=M).astype(np.float64)
def teile(a, b):
    out = np.full(a.shape, np.nan)
    np.divide(a, b, out=out, where=b > 0)
    return out

n = summe()
ha = n * PIX_HA

# Kulturanteile ueber alle Jahre
cnt = np.zeros(M * NK)
for ci in CIDX:
    cnt += np.bincount(pv_ok * NK + ci[ok], minlength=M * NK)
cnt = cnt.reshape(M, NK)
P_K = teile(cnt, (n * len(CIDX))[:, None] * np.ones((1, NK)))
haupt = np.argmax(np.where(np.arange(NK)[None, :] == 0, -1, cnt), axis=1)
KL_DA = [k for k in range(NK) if cnt[1:, k].sum() > 0]

# Kreis und Vergleichsgebiet (haeufigster Code)
a, _ = lese(RASTER_VG)
v = a.ravel()[idx].astype(np.int64)
del a
vu, vi = np.unique(v, return_inverse=True)
vcnt = np.bincount(pv_ok * len(vu) + vi.ravel()[ok], minlength=M * len(vu)).reshape(M, len(vu))
vcode = vu[np.argmax(vcnt, axis=1)]

# Ackerzahl
a, _ = lese(RASTER_AZ)
az = a.ravel()[idx].astype(np.float64)
del a
mit_az = az > 0
az_mittel = teile(summe(az, mit_az), summe(auswahl=mit_az))
az_anteil = teile(summe(auswahl=mit_az), n)

# Standorteignung je Faserkultur (H: 0 = kein Hemmnis, 1 = voll gehemmt; NoData -9999)
EIG = {}
h_abd = None
for kultur in EIGNUNG:
    pfad = EIGNUNG_ORDNER.format(kultur)
    if not os.path.exists(pfad):
        info("  Eignung fehlt, uebersprungen:", pfad)
        continue
    a, _ = lese(pfad, BAND_H_BEW)
    h = a.ravel()[idx].astype(np.float64)
    del a
    gut = (h >= 0) & (h <= 1)
    n_h = summe(auswahl=gut)
    EIG[kultur] = (teile(summe(h, gut), n_h),
                   teile(summe(auswahl=gut & (h <= GRENZE_S1S2)), n_h),
                   teile(summe(auswahl=gut & (h > GRENZE_N2)), n_h))
    if h_abd is None:
        h_abd = teile(n_h, n)
    del h, gut
    info("  Eignung", kultur, "gelesen")
if h_abd is None:
    h_abd = np.full(M, np.nan)

# Gemeinde je Feldblock (Innenpunkt in Gemeindeflaeche)
from qgis.core import QgsSpatialIndex, QgsCoordinateTransform
gl = QgsVectorLayer(GEMEINDEN, "gem", "ogr")
if not gl.isValid():
    raise Exception("Gemeinden nicht lesbar: " + GEMEINDEN)
ziel_crs = QgsCoordinateReferenceSystem.fromWkt(PROJ)
tg = QgsCoordinateTransform(gl.crs(), ziel_crs, QgsProject.instance())
GEM = []
gidx = QgsSpatialIndex()
for f in gl.getFeatures():
    if str(f["ARS"])[:5] not in ("14625", "14626"):
        continue
    g = QgsGeometry(f.geometry())
    g.transform(tg)
    ft = QgsFeature(len(GEM))
    ft.setGeometry(g)
    gidx.addFeature(ft)
    GEM.append((str(f["ARS"]), str(f["GEN"]), g))
def gemeinde_von(pt):
    for i in gidx.intersects(pt.boundingBox()):
        if GEM[i][2].contains(pt):
            return GEM[i][0], GEM[i][1]
    return None, None

# ---- Layer im Projekt (temporaer, nichts wird geschrieben) ----
felder = [QgsField("fb_nr", QVariant.Int), QgsField("fb_flik", QVariant.String),
          QgsField("ha_acker", QVariant.Double),
          QgsField("kreis", QVariant.String), QgsField("vg", QVariant.Int),
          QgsField("az_mittel", QVariant.Double), QgsField("az_anteil", QVariant.Double),
          QgsField("kultur_haupt", QVariant.String),
          QgsField("gem_ars", QVariant.String), QgsField("gemeinde", QVariant.String),
          QgsField("h_abd", QVariant.Double)]
for kultur in EIG:
    felder += [QgsField(kultur + "_h", QVariant.Double), QgsField(kultur + "_s1s2", QVariant.Double),
               QgsField(kultur + "_n2", QVariant.Double)]
felder += [QgsField("p_" + KLASSEN[k].lower(), QVariant.Double) for k in KL_DA]

def r(x, d=3):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), d)

crs = QgsCoordinateReferenceSystem.fromWkt(PROJ)
lp = QgsVectorLayer("MultiPolygon?crs=" + crs.authid(), "Feldbloecke_Agenten", "memory")
lt = QgsVectorLayer("Point?crs=" + crs.authid(), "Feldbloecke_Agenten_Punkte", "memory")
for l in (lp, lt):
    l.dataProvider().addAttributes(felder)
    l.updateFields()
fp, ft = [], []
for pid in range(1, M):
    code = int(vcode[pid]) if n[pid] > 0 else 0
    attr = [pid, FLIK[pid], r(ha[pid], 2),
            KREISE.get(code // 1000, "") if code > 0 else "", code % 1000 if code > 0 else None,
            r(az_mittel[pid], 1), r(az_anteil[pid]),
            KLASSEN[haupt[pid]] if n[pid] > 0 else None]
    if GEOM[pid] is None:
        continue
    g = QgsGeometry()
    g.fromWkb(bytes(GEOM[pid]))
    punkt = g.pointOnSurface()
    ars, gname = gemeinde_von(punkt)
    attr += [ars, gname, r(h_abd[pid])]
    for kultur, (hm, s12, n2) in EIG.items():
        attr += [r(hm[pid]), r(s12[pid]), r(n2[pid])]
    attr += [r(P_K[pid, k]) for k in KL_DA]
    g.convertToMultiType()
    f = QgsFeature()
    f.setGeometry(g)
    f.setAttributes(attr)
    fp.append(f)
    f2 = QgsFeature()
    f2.setGeometry(punkt)
    f2.setAttributes(attr)
    ft.append(f2)
for l, feats in ((lp, fp), (lt, ft)):
    if feats and len(feats[0].attributes()) != len(felder):
        raise Exception("Spaltenzahl passt nicht: %d Werte, %d Felder" % (len(feats[0].attributes()), len(felder)))
    ok, _ = l.dataProvider().addFeatures(feats)
    if not ok:
        raise Exception("Objekte konnten nicht angelegt werden in %s: %s" % (l.name(), l.dataProvider().lastError()))
    info("  %s: %d Objekte" % (l.name(), l.featureCount()))
ziel_gruppe = QgsProject.instance().layerTreeRoot().findGroup("4 Ergebnis")
for l in (lp, lt):
    l.updateExtents()
    if ziel_gruppe is not None:
        QgsProject.instance().addMapLayer(l, False)
        ziel_gruppe.addLayer(l)
    else:
        QgsProject.instance().addMapLayer(l)

h = ha[1:]
info("fertig. Feldbloecke:", NP, "| davon mit Acker:", int((h > 0).sum()), "| Ackerflaeche", round(h.sum(), 1), "ha")
mit = h > 0
for kultur, (hm, s12, n2) in EIG.items():
    info("  %-11s H Median %.3f | Anteil Bloecke mit s1s2 >= 0,5: %.3f" %
         (kultur, float(np.nanmedian(hm[1:][mit])), float(np.nanmean(s12[1:][mit] >= 0.5))))
haupt_ha = {}
for pid in range(1, M):
    if n[pid] > 0:
        haupt_ha[KLASSEN[haupt[pid]]] = haupt_ha.get(KLASSEN[haupt[pid]], 0) + ha[pid]
info("  Hauptkultur nach Flaeche (ha):", sorted(((k, round(v)) for k, v in haupt_ha.items()), key=lambda x: -x[1])[:8])
info("  Layer sind TEMPORAER (nicht gespeichert).")
