# -*- coding: utf-8 -*-
r"""
LauTra - Projekt B (agenten_standorte.qgz): Umschlagpunkte Strasse/Schiene als Punktlayer.

Ausfuehren in der QGIS-Python-Konsole. SCHREIBT KEINE DATEIEN: Ergebnis ist der temporaere Layer
"Umschlagpunkte" in der Gruppe "3 Umschlag" (falls vorhanden).

Eingabe: umschlagpunkte_quelle.csv (Trenner ;) mit Ladestellen der DB InfraGO (Prospekt Ladestellen 2026)
und KV-Terminals. Die Tabelle hat KEINE Koordinaten. Das Skript setzt die Lage so:
  - Ladestellen in Sachsen: Punkt des gleichnamigen Bahnhofs aus OSM (transport, fclass railway_station
    oder railway_halt). Naeherung: die Ladestrasse liegt am Bahnhof, nicht genau auf dem Bahnhofspunkt.
  - alles andere (Brandenburg, KV-Terminals): KEINE Lage. Diese Punkte bitte von Hand setzen
    (Layer bearbeiten > Punkt verschieben bzw. Geometrie hinzufuegen) und in der Spalte lage vermerken.
Spalte lage: "OSM-Bahnhof <Name>" oder "fehlt".
"""
import os
import csv
import unicodedata
from qgis.core import (QgsProject, QgsVectorLayer, QgsFeature, QgsField, QgsGeometry,
                       QgsCoordinateReferenceSystem, QgsCoordinateTransform)
from qgis.PyQt.QtCore import QVariant

# ---------------- EINSTELLUNGEN ----------------
QUELLE = r"C:\Users\rn38vuqu\Desktop\LauTra\lautra-stoffstrom\data\agenten\umschlagpunkte_quelle.csv"
OSM_TRANSPORT = r"C:\Users\rn38vuqu\Desktop\LauTra\Geodaten\osm\sachsen-260824-free.shp\gis_osm_transport_free_1.shp"
# Bahnhofsname in OSM je Punkt (nur Sachsen); wird ohne Umlaute und Gross/Klein verglichen
BAHNHOF = {"U01": "Bautzen", "U02": "Bautzen", "U03": "Bautzen", "U04": "Bischofswerda",
           "U05": "Horka", "U07": "Loebau", "U08": "Niesky", "U09": "Radeberg",
           "U13": "Strassgraebchen-Bernsdorf"}
# ------------------------------------------------

def norm(s):
    s = str(s or "").replace("\u00df", "ss")
    for a, b in (("\u00e4", "ae"), ("\u00f6", "oe"), ("\u00fc", "ue"), ("\u00c4", "Ae"), ("\u00d6", "Oe"), ("\u00dc", "Ue")):
        s = s.replace(a, b)
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
    return s.lower().strip()

if not os.path.exists(QUELLE):
    raise Exception("Datei nicht gefunden: " + QUELLE)
with open(QUELLE, encoding="ascii", newline="") as fh:
    zeilen = list(csv.DictReader(fh, delimiter=";"))
spalten = list(zeilen[0].keys())

# OSM-Bahnhoefe
bhf = {}
lo = QgsVectorLayer(OSM_TRANSPORT, "osm_transport", "ogr")
if not lo.isValid():
    raise Exception("OSM transport nicht lesbar: " + OSM_TRANSPORT)
lo.setSubsetString("\"fclass\" IN ('railway_station','railway_halt')")
ziel = QgsCoordinateReferenceSystem("EPSG:25833")
tr = QgsCoordinateTransform(lo.crs(), ziel, QgsProject.instance())
for f in lo.getFeatures():
    g = QgsGeometry(f.geometry())
    g.transform(tr)
    bhf.setdefault(norm(f["name"]), []).append((str(f["name"]), g))

def finde(name):
    n = norm(name)
    if n in bhf:
        return bhf[n][0]
    kand = [(k, v) for k, v in bhf.items() if k.startswith(n + " ") or k.startswith(n + "(")]
    if len(kand) == 1:
        return kand[0][1][0]
    return None

l = QgsVectorLayer("Point?crs=EPSG:25833", "Umschlagpunkte", "memory")
l.dataProvider().addAttributes([QgsField(s, QVariant.String) for s in spalten] + [QgsField("lage", QVariant.String)])
l.updateFields()
feats, fehlt = [], []
for z in zeilen:
    f = QgsFeature(l.fields())
    treffer = finde(BAHNHOF[z["id"]]) if z["id"] in BAHNHOF else None
    if treffer:
        f.setGeometry(treffer[1])
        lage = "OSM-Bahnhof " + norm(treffer[0])
    else:
        lage = "fehlt"
        fehlt.append(z["id"] + " " + z["name"])
    f.setAttributes([z[s] for s in spalten] + [lage])
    feats.append(f)
ok, _ = l.dataProvider().addFeatures(feats)
if not ok:
    raise Exception("Objekte konnten nicht angelegt werden: " + str(l.dataProvider().lastError()))
l.updateExtents()
prj = QgsProject.instance()
gruppe = prj.layerTreeRoot().findGroup("3 Umschlag")
if gruppe is not None:
    prj.addMapLayer(l, False)
    gruppe.addLayer(l)
else:
    prj.addMapLayer(l)
print("Umschlagpunkte:", len(feats), "| mit Lage:", len(feats) - len(fehlt))
if fehlt:
    print("Ohne Lage, bitte von Hand setzen:")
    for x in fehlt:
        print("  ", x)
