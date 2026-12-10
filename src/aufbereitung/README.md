# Aufbereitung: Skripte, die Dateien in `data/` erzeugen

Hier liegen nur Skripte, die eine Datei in `data/` erzeugen oder veraendern.
Rohdaten (Geodaten, KTBL-Online-Abfragen) liegen nicht im Repo, ausser den kleinen KTBL-Tabellen in `data/oekonomie/`.
Herkunft und Stand der Daten stehen in `data/db/quellen.csv` bzw. in `data/agenten/umschlagpunkte_quellen.csv`.

## 1. KTBL: Anbau vor Ernte (Kosten, Diesel, direkte Energie)

Laeuft mit normalem Python 3 (keine Zusatzpakete). Pfade relativ zur Repo-Wurzel.

| Reihenfolge | Skript | Eingabe | Ausgabe |
|---|---|---|---|
| 1 | `ktbl/hanf_ktbl.py` | Werte im Skript (Proxy Sommergerste, Preise aus ktbl_positionen) | `data/oekonomie/hanf_verfahren_ktbl.csv` |
| 2 | `ktbl/ktbl_phasen.py` | `data/oekonomie/ktbl_arbeitsgaenge.csv` | `data/oekonomie/ktbl_arbeitsgaenge_phasen.csv` |
| 3 | `ktbl/ave_ktbl.py` | `ktbl_arbeitsgaenge_phasen.csv`, `ktbl_positionen.csv`, `ktbl_verfahren.csv`, `ktbl_kennzahlen.csv` | `data/oekonomie/anbau_phasen_ktbl.csv` |
| 4 | `ktbl/ave_in_db.py` | `anbau_phasen_ktbl.csv` (Phase anbau) | aendert `data/db/`: materialien, prozesse, quellen, datensaetze, fluesse; schreibt kosten.csv neu |

`ave_in_db.py` kann wiederholt laufen (alte `AVE_`-Saetze werden vorher entfernt).
Gegenprobe 10.12.2026: alle Ausgaben werden mit den Eingaben im Repo byte-gleich wieder erzeugt.

KTBL-Tabellen (`ktbl_*.csv`): Abruf aus der KTBL-Online-Anwendung Leistungs-Kostenrechnung Pflanzenbau
am 08./09.12.2026 (Quelle `KTBL_LKR26`). Nutzungsbedingungen des KTBL vor einer Veroeffentlichung des Repos pruefen.

## 2. QGIS: Agentenlisten

Laufen in der QGIS-Python-Konsole (QGIS 3.x, GDAL, numpy). Die Eingangsdaten liegen ausserhalb des Repos unter
`C:\Users\rn38vuqu\Desktop\LauTra\Geodaten` (Pfade stehen jeweils oben im Skript unter EINSTELLUNGEN).
Die QGIS-Skripte schreiben keine Dateien (ausser `ackerzahl_kreise.py`, `csv_export.py`, `punkte_setzen.py`),
Ergebnisse sind temporaere Layer, die von Hand als GeoPackage gespeichert werden
(`Geodaten\agenten\agenten_flaechen.gpkg`, `agenten_standorte.gpkg`).

| Projekt | Skript | erzeugt |
|---|---|---|
| (Boden) | `qgis/ackerzahl_kreise.py` | Raster `Geodaten\boden\bs_*_10m.tif`, `data/oekonomie/feldbloecke_ackerzahl.csv`, `gemeinden_ackerzahl.csv`, `kreise_ackerzahl.csv`, `kreis_vg_ackerzahl.csv` |
| A `agenten_flaechen.qgz` | `qgis/projekt_a_laden.py` | Gruppen und Eingangslayer im leeren Projekt |
| A | `qgis/feldbloecke_agenten.py` | Layer `Feldbloecke_Agenten` (+ Punkte) |
| B `agenten_standorte.qgz` | `qgis/projekt_b_laden.py` | Gruppen und Eingangslayer im leeren Projekt |
| B | `qgis/werk_kandidaten.py` | Layer `Werk_Kandidaten_Flaechen`, `Werk_Kandidaten` |
| B | `qgis/umschlagpunkte.py` | Layer `Umschlagpunkte` aus `data/agenten/umschlagpunkte_quelle.csv` |
| B | `qgis/punkte_setzen.py` | Lage der Umschlagpunkte ohne OSM-Bahnhof (recherchiert bzw. von Hand), schreibt in das GeoPackage |
| A, B | `qgis/csv_export.py` | `data/agenten/feldbloecke_agenten.csv`, `werk_kandidaten.csv`, `umschlagpunkte.csv` (Trenner ;, Dezimalkomma, ASCII, CRLF, x/y in EPSG:25833) |

Ablauf Projekt A: `projekt_a_laden.py` -> Projekt speichern -> `feldbloecke_agenten.py` -> als GeoPackage speichern -> `csv_export.py`.
Ablauf Projekt B: `projekt_b_laden.py` -> Projekt speichern -> `werk_kandidaten.py`, `umschlagpunkte.py` -> als GeoPackage speichern
-> `punkte_setzen.py` -> `csv_export.py`.

Eingangsdaten (Auswahl, Details in den Skriptkoepfen): Feldbloecke Sachsen (`Feldbloecke_Lausitz_AL.shp`),
Thuenen-Kulturtypen 2019-2025 (10 m), Bodenschaetzung, Vergleichsgebiete LfULG, Hemmnisanalyse (`faktoren_faser\*_H.tif`),
Basis-DLM Sachsen, OSM Geofabrik Sachsen (Stand 24.08.2026), Schutzgebiete Sachsen (Stand 01.01.2026), Natura 2000,
Ueberschwemmungsgebiete LfULG, Regionalplan Oberlausitz-Niederschlesien 2023, DB InfraGO Prospekt Ladestellen 2026.
