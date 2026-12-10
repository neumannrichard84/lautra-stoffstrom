# -*- coding: utf-8 -*-
r"""
LauTra - Attributtabelle eines Projekt-Layers als CSV fuer AnyLogic exportieren.

Ausfuehren in der QGIS-Python-Konsole. Schreibt je Eintrag in EXPORTE eine CSV-Datei in ZIEL, sonst nichts.
Format nach Projektregel: Trenner ;  Dezimalkomma  ASCII (Umlaute ersetzt)  Zeilenende CRLF.
Geometrie wird nicht exportiert; fuer Punkte-Layer werden x und y (EPSG:25833) als Spalten angehaengt.
"""
import os
import csv
from qgis.core import QgsProject, QgsWkbTypes

# ---------------- EINSTELLUNGEN ----------------
ZIEL = r"C:\Users\rn38vuqu\Desktop\LauTra\lautra-stoffstrom\data\agenten"
# (Layername im Projekt, Dateiname) - jede Zeile wird als eigene CSV geschrieben
EXPORTE = [
    ("werk_kandidaten", "werk_kandidaten.csv"),
    ("umschlagpunkte", "umschlagpunkte.csv"),
    # ("feldbloecke_agenten_punkte", "feldbloecke_agenten.csv"),   # Projekt A
]
# ------------------------------------------------

ERSATZ = {"\u00e4": "ae", "\u00f6": "oe", "\u00fc": "ue", "\u00c4": "Ae", "\u00d6": "Oe", "\u00dc": "Ue", "\u00df": "ss"}

def ascii_text(s):
    for a, b in ERSATZ.items():
        s = s.replace(a, b)
    return s.encode("ascii", "replace").decode("ascii")

def zelle(v):
    if v is None or str(v) == "NULL":
        return ""
    if isinstance(v, float):
        return repr(round(v, 6)).replace(".", ",")
    if isinstance(v, int):
        return str(v)
    return ascii_text(str(v))

def exportiere(LAYER, AUSGABE):
    alle = list(QgsProject.instance().mapLayers().values())
    ls = [x for x in alle if x.name() == LAYER] or \
         [x for x in alle if x.name().lower().endswith(LAYER.lower())]
    if len(ls) > 1:                                   # gespeicherte Layer vor temporaeren
        ls = [x for x in ls if x.providerType() != "memory"] or ls
    if len(ls) != 1:
        raise Exception("Layer '%s' nicht eindeutig gefunden (%d Treffer). Vorhandene Layer: %s"
                        % (LAYER, len(ls), ", ".join(sorted(x.name() for x in alle))))
    l = ls[0]
    print("Layer:", l.name())
    punkte = QgsWkbTypes.geometryType(l.wkbType()) == QgsWkbTypes.PointGeometry
    namen = [f.name() for f in l.fields()] + (["x", "y"] if punkte else [])
    os.makedirs(os.path.dirname(AUSGABE), exist_ok=True)
    n = 0
    with open(AUSGABE, "w", newline="", encoding="ascii") as fh:
        w = csv.writer(fh, delimiter=";", lineterminator="\r\n")
        w.writerow(namen)
        for f in l.getFeatures():
            zeile = [zelle(v) for v in f.attributes()]
            if punkte:
                g = f.geometry()
                if g is None or g.isNull() or g.isEmpty():
                    zeile += ["", ""]
                else:
                    p = g.asPoint()
                    zeile += [zelle(round(p.x(), 1)), zelle(round(p.y(), 1))]
            w.writerow(zeile)
            n += 1
    print("geschrieben:", AUSGABE, "|", n, "Zeilen,", len(namen), "Spalten")


for name, datei in EXPORTE:
    exportiere(name, os.path.join(ZIEL, datei))
