# -*- coding: utf-8 -*-
r"""
LauTra - Projekt A (agenten_flaechen.qgz): Ebenen anlegen und Eingangsdaten laden.

Ausfuehren in einem LEEREN QGIS-Projekt (Python-Konsole > Editor > Datei oeffnen > Ausfuehren).
Das Skript legt Gruppen an und laedt vorhandene Dateien. Es rechnet nichts, aendert keine Datei und
speichert nichts. Danach das Projekt selbst speichern als
  C:\Users\rn38vuqu\Desktop\LauTra\Geodaten\AAA_GISProjekte\agenten_flaechen.qgz

Gruppen:
  1 Eingang    Feldbloecke, Ackermaske, Thuenen-Nutzung 2019-2025, Ackerzahl, Vergleichsgebiete,
               Eignung (H) der Faserkulturen
  2 Bezug      Gemeinden Bautzen und Goerlitz
  3 Rahmen     Kreise, Naturschutzgebiete, Natura 2000
  4 Ergebnis   leer; hierher kommen die Layer aus feldbloecke_agenten.py
Danach: feldbloecke_agenten.py ausfuehren.
"""
import os
from qgis.core import (QgsProject, QgsVectorLayer, QgsRasterLayer, QgsCoordinateReferenceSystem)

GEO = r"C:\Users\rn38vuqu\Desktop\LauTra\Geodaten"
JAHRE = range(2019, 2026)
EIGNUNG = ["hanf", "lein", "nessel", "miscanthus", "sida", "silphie", "pappel", "weizengras"]

EBENEN = {
    "1 Eingang": [
        ("v", GEO + r"\feldbloecke_SN\Feldbloecke_Lausitz_AL.shp", "Feldbloecke", None),
        ("r", GEO + r"\feldbloecke_SN\ackermaske_10m.tif", "Ackermaske", None),
        ("r", GEO + r"\boden\bs_ackerzahl_10m.tif", "Ackerzahl", None),
        ("r", GEO + r"\Kulissen\vergleichsgebiete_sn\Daten\Region_VG_LK_10m.tif", "Vergleichsgebiete_Kreis", None),
    ],
    "1 Eingang/Thuenen-Nutzung": [
        ("r", GEO + r"\landwirtschaft\tatsaechl_nutzung_%d_10m.tif" % j, "Nutzung_%d" % j, None) for j in JAHRE
    ],
    "1 Eingang/Eignung Faserkulturen (H)": [
        ("r", GEO + r"\AAA_GISProjekte\Hemnissanalyse_LW\faktoren_faser\%s_H.tif" % k, "H_" + k, None)
        for k in EIGNUNG
    ],
    "2 Bezug": [
        ("v", GEO + r"\gem_bb_sn\gem_bb_sn.shp", "Gemeinden_BZ_GR",
         "\"ARS\" LIKE '14625%' OR \"ARS\" LIKE '14626%'"),
    ],
    "3 Rahmen": [
        ("v", GEO + r"\Lausitz_BB_SN\SN_KRS_Lausitz.shp", "Kreise", None),
        ("v", GEO + r"\schutzgebiete_SN\stand_01_01_2026\nsg\nsg\nsg.shp", "Naturschutzgebiete", None),
        ("v", GEO + r"\schutzgebiete_SN\natura2000_bzgr.shp", "Natura2000", None),
    ],
    "4 Ergebnis": [],
}

prj = QgsProject.instance()
prj.setCrs(QgsCoordinateReferenceSystem("EPSG:25833"))
wurzel = prj.layerTreeRoot()

def gruppe(pfad):
    knoten = wurzel
    for teil in pfad.split("/"):
        g = knoten.findGroup(teil)
        knoten = g if g is not None else knoten.addGroup(teil)
    return knoten

fehlt = []
for gname, layer in EBENEN.items():
    g = gruppe(gname)
    for art, pfad, name, filt in layer:
        if not os.path.exists(pfad):
            fehlt.append(pfad)
            continue
        l = QgsVectorLayer(pfad, name, "ogr") if art == "v" else QgsRasterLayer(pfad, name)
        if not l.isValid():
            fehlt.append(pfad + " (nicht lesbar)")
            continue
        if filt:
            l.setSubsetString(filt)
        prj.addMapLayer(l, False)
        knoten = g.addLayer(l)
        if art == "r":
            knoten.setItemVisibilityChecked(False)    # Raster erst einmal ausgeblendet

# Thuenen- und Eignungsgruppen zuklappen
for gname in ("1 Eingang/Thuenen-Nutzung", "1 Eingang/Eignung Faserkulturen (H)"):
    gruppe(gname).setExpanded(False)

print("Projekt A geladen.")
if fehlt:
    print("Nicht gefunden oder nicht lesbar:")
    for p in fehlt:
        print("  ", p)
print("Jetzt speichern als ...\\AAA_GISProjekte\\agenten_flaechen.qgz und dann feldbloecke_agenten.py ausfuehren.")
