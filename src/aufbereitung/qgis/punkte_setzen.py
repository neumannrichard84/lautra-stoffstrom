# -*- coding: utf-8 -*-
r"""
LauTra - Projekt B: fehlende Lage der Umschlagpunkte setzen.

Arbeitet im GESPEICHERTEN Layer "umschlagpunkte" (GeoPackage) und speichert die Aenderung dort.
Sonst wird nichts veraendert.

1. KOORD unten ist schon gefuellt (recherchiert). Fehlende Eintraege (None) bei Bedarf ergaenzen: (x, y) in EPSG:25833.
   So kommt man an die Koordinate: in der Karte Rechtsklick auf die Stelle > "Koordinate kopieren" >
   "EPSG:25833" waehlen, dann hier einfuegen (QGIS kopiert "x,y").
2. Skript ausfuehren.
IDs, die in KOORD leer bleiben (None), werden uebersprungen.
WIE_ANDERE: Punkte ohne eigene bekannte Lage bekommen die Lage eines anderen Punkts (Platzhalter);
das steht dann so in der Spalte lage.
"""
from qgis.core import QgsProject, QgsGeometry, QgsPointXY

LAYER = "umschlagpunkte"

# Lage recherchiert (10.12.2026), umgerechnet von WGS84 nach EPSG:25833; Genauigkeit einige 100 m.
# (x, y, Herkunft der Lage)
KOORD = {
    "U06": (432256.7, 5700875.4, "Bahnhof Hosena, Wikipedia 51 27 18 N 14 01 30 O, andere Quelle (Sygic) ca. 600 m westlich"),
    "U10": (421469.2, 5701092.2, "Bahnhof Ruhland, de.wikipedia 51 27 20 N 13 52 11 O"),
    "U11": (430879.1, 5708865.4, "Bahnhof Senftenberg (Gueterbahnhofstr. 4), de.wikipedia 51 31 36 N 14 00 13 O"),
    "U14": (474939.6, 5732064.8, "Bahnhof Forst (Lausitz), Sorauer Str. 1, Sygic 51 44 20 N 14 38 13 O"),
    "U15": (494646.2, 5674749.6, "OSM-Flaeche 'Lion Group Containerterminal Kodersdorf' (osm_id 928943509), Schwerpunkt"),
    "U16": (473550.1, 5729274.1, "Frachtterminal Lausitz, Holunderweg 1, Forst: von Hand (R. Neumann) 51.71378 N 14.61715 O"),
}

# Platzhalter: geplante Terminals ohne bekannte Lage an die Ladestelle im selben Ort
WIE_ANDERE = {"U12": "U11",   # Senftenberg Ladestrasse 2 wie Ladestrasse 1
              "U17": "U01",   # KV-Terminal Bautzen (geplant) wie Ladestelle Bautzen
              "U18": "U05",   # KV-Terminal Horka (geplant) wie Ladestelle Horka Gbf
              "U19": "U07"}   # KV-Terminal Loebau (geplant) wie Ladestelle Loebau

alle = list(QgsProject.instance().mapLayers().values())
ls = [x for x in alle if x.name() == LAYER] or [x for x in alle if x.name().lower().endswith(LAYER)]
if len(ls) != 1:
    raise Exception("Layer '%s' nicht eindeutig gefunden. Vorhanden: %s" % (LAYER, ", ".join(x.name() for x in alle)))
l = ls[0]
if "memory" == l.providerType():
    raise Exception("Das ist noch der temporaere Layer. Bitte erst als GeoPackage speichern und den gespeicherten nehmen.")
i_lage = l.fields().indexOf("lage")
nach_id = {f["id"]: f for f in l.getFeatures()}

l.startEditing()
geaendert = []
for uid, xy in KOORD.items():
    if xy is None or uid not in nach_id:
        continue
    x, y = xy[0], xy[1]
    herkunft = xy[2] if len(xy) > 2 else "von Hand, Karte/Luftbild"
    l.changeGeometry(nach_id[uid].id(), QgsGeometry.fromPointXY(QgsPointXY(float(x), float(y))))
    l.changeAttributeValue(nach_id[uid].id(), i_lage, herkunft)
    geaendert.append(uid)
l.commitChanges()
l.startEditing()
nach_id = {f["id"]: f for f in l.getFeatures()}
for uid, von in WIE_ANDERE.items():
    if uid not in nach_id or von not in nach_id:
        continue
    g = nach_id[von].geometry()
    if g is None or g.isNull() or g.isEmpty():
        print("  uebersprungen (Vorlage ohne Lage):", uid, "wie", von)
        continue
    l.changeGeometry(nach_id[uid].id(), QgsGeometry(g))
    l.changeAttributeValue(nach_id[uid].id(), i_lage, "Platzhalter: Lage wie " + von)
    geaendert.append(uid)
if not l.commitChanges():
    raise Exception("Speichern fehlgeschlagen: " + "; ".join(l.commitErrors()))
ohne = [f["id"] for f in l.getFeatures() if f.geometry() is None or f.geometry().isNull() or f.geometry().isEmpty()]
print("gesetzt:", ", ".join(geaendert) or "nichts")
print("noch ohne Lage:", ", ".join(ohne) or "keine")
