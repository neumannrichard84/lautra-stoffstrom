# -*- coding: utf-8 -*-
r"""
LauTra - Projekt B (agenten_standorte.qgz): Ebenen anlegen und Eingangsdaten laden.

Ausfuehren in einem LEEREN QGIS-Projekt (Python-Konsole > Editor > Datei oeffnen > Ausfuehren).
Das Skript legt Gruppen an und laedt vorhandene Dateien. Es rechnet nichts, aendert keine Datei und
speichert nichts. Danach das Projekt selbst speichern als
  C:\Users\rn38vuqu\Desktop\LauTra\Geodaten\AAA_GISProjekte\agenten_standorte.qgz

Gruppen:
  1 Eingang    DLM Industrie-/Gewerbeflaechen, stillgelegte DLM-Flaechen, Umspannwerke,
               Bundes- und Staatsstrassen, Autobahn-Anschlussstellen (OSM), Brownfields (OSM)
  2 Bezug      Gemeinden Bautzen und Goerlitz
  3 Umschlag   leer; hierher kommt der Layer aus umschlagpunkte.py
  4 Netz       leer; hierher kommen Strassennetz und Entfernungen (netz_entfernungen.py)
  5 Rahmen     Kreise, Schutzgebiete, LSG, Ueberschwemmungsgebiete, Regionalplan-Vorranggebiete
  6 Ergebnis   leer; hierher kommen die Layer aus werk_kandidaten.py
Reihenfolge danach: werk_kandidaten.py, umschlagpunkte.py, (spaeter) netz_entfernungen.py.
"""
import os
import glob
from qgis.core import QgsProject, QgsVectorLayer, QgsCoordinateReferenceSystem

GEO = r"C:\Users\rn38vuqu\Desktop\LauTra\Geodaten"
DLM = GEO + r"\basisdlm_sn_shape\basisdlm_sn_shape"
OSM = GEO + r"\osm\sachsen-260824-free.shp\gis_osm_{}_free_1.shp"
SG = GEO + r"\schutzgebiete_SN\stand_01_01_2026\{0}\{0}\{0}.shp"
RP = GEO + r"\regionalplanung\02_regionalplandaten_2023_rpv_ol-ns\Regionalplandaten_2023_RPV_OL-NS\Freiraum\Vorranggebiete"

EBENEN = {
    "1 Eingang": [
        (DLM + r"\sie02_f.shp", "DLM_Industrie_Gewerbe", "\"OBJART\" = '41002' AND \"FKT\" IN ('1700','1740','1400')"),
        (DLM + r"\sie02_f.shp", "DLM_stillgelegt", "\"ZUS\" = '2100'"),
        (DLM + r"\sie02_f.shp", "DLM_Umspannwerke", "\"OBJART\" = '41002' AND \"FKT\" = '2540'"),
        (DLM + r"\ver01_l.shp", "DLM_Bundes_Staatsstrassen", "\"OBJART\" = '42003' AND \"WDM\" IN ('1301','1303','1305')"),
        (OSM.format("traffic"), "OSM_Anschlussstellen", "\"fclass\" = 'motorway_junction'"),
        (GEO + r"\Industrie\brownfield_vekoren.shp", "OSM_Brownfields", None),
    ],
    "2 Bezug": [
        (GEO + r"\gem_bb_sn\gem_bb_sn.shp", "Gemeinden_BZ_GR", "\"ARS\" LIKE '14625%' OR \"ARS\" LIKE '14626%'"),
    ],
    "3 Umschlag": [],
    "4 Netz": [],
    "5 Rahmen": [
        (GEO + r"\Lausitz_BB_SN\SN_KRS_Lausitz.shp", "Kreise", None),
        (SG.format("nsg"), "Naturschutzgebiete", None),
        (SG.format("nlp"), "Nationalpark", None),
        (SG.format("fnd"), "Flaechennaturdenkmale", None),
        (GEO + r"\schutzgebiete_SN\natura2000_bzgr.shp", "Natura2000", None),
        (SG.format("lsg"), "Landschaftsschutzgebiete", None),
        (GEO + r"\hochwasser_grundwasser\ueberschwemmungsgebiete\Daten\UEG_SN.shp", "Ueberschwemmungsgebiete", None),
    ],
    "5 Rahmen/Regionalplan Vorranggebiete": [
        (p, os.path.splitext(os.path.basename(p))[0].replace("_2gf", ""), None)
        for p in sorted(glob.glob(RP + r"\vr_*.shp"))
    ],
    "6 Ergebnis": [],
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
    for pfad, name, filt in layer:
        if not os.path.exists(pfad):
            fehlt.append(pfad)
            continue
        l = QgsVectorLayer(pfad, name, "ogr")
        if not l.isValid():
            fehlt.append(pfad + " (nicht lesbar)")
            continue
        if filt and not l.setSubsetString(filt):
            fehlt.append(pfad + " (Filter nicht moeglich: " + filt + ")")
            continue
        prj.addMapLayer(l, False)
        g.addLayer(l)
gruppe("5 Rahmen/Regionalplan Vorranggebiete").setExpanded(False)
for gname in ("5 Rahmen", "5 Rahmen/Regionalplan Vorranggebiete"):
    for k in gruppe(gname).findLayers():
        k.setItemVisibilityChecked(False)       # Rahmen erst einmal ausgeblendet

print("Projekt B geladen.")
if fehlt:
    print("Nicht gefunden oder nicht lesbar:")
    for p in fehlt:
        print("  ", p)
print("Jetzt speichern als ...\\AAA_GISProjekte\\agenten_standorte.qgz, dann werk_kandidaten.py und umschlagpunkte.py ausfuehren.")
