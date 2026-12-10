# -*- coding: utf-8 -*-
"""Ordnet die KTBL-Arbeitsvorgaenge einer Phase zu und prueft die Summen.
Eingabe: ktbl_arbeitsgaenge.csv (Abruf 2026-12-09). Ausgabe: ktbl_arbeitsgaenge_phasen.csv (+ Spalte phase)."""
import csv, collections
from pathlib import Path
WURZEL = Path(__file__).resolve().parents[3]          # Repo-Wurzel (src/aufbereitung/ktbl/..)
DATEN = WURZEL / "data" / "oekonomie"
DB = WURZEL / "data" / "db"

ERNTE = {"Maehdrusch","Korntransport","Roden","Roden, Miete am Schlagrand","Ernten","Haeckseln, Transportieren und Festfahren",
         "Maehen mit Maehaufbereiter","Wenden mit Kreiselzettwender","Schwaden","Bergen mit Ladewagen und Einlagern","Transport",
         "Laden von Miete und Transport zum Kunden"}
LAGER = {"Annehmen, Reinigen und Einlagern","Auslagern","Lagern","Einlagern","Trocknen","Reinigen und Vorbereiten des Lagers",
         "Reinigen und Desinfizieren des Lagers","Reinigen des Silos","Verschliessen des Silos mit Folie und Lagern der Silage",
         "Transport von Folie","Transport von Folie zur Entsorgung","Abdecken der Miete mit Stroh","Aufdecken der Miete",
         "Zudecken der Miete mit Folie und Vlies","Transport von Ballen"}
def phase(av):
    if av in ERNTE: return "ernte"
    if av in LAGER: return "lager"
    return "anbau"
f = lambda s: float(s.replace(".", "").replace(",", ".")) if s else 0.0
K = ["akh_ha","diesel_l_ha","abschreibung_eur_ha","zins_eur_ha","sonstiges_eur_ha","reparaturen_eur_ha","betriebsstoffe_eur_ha","dienstleistung_eur_ha"]
rows = list(csv.DictReader(open(DATEN / "ktbl_arbeitsgaenge.csv", encoding="ascii"), delimiter=";"))
summe = collections.defaultdict(lambda: [0.0]*8); soll = {}
for r in rows:
    r["phase"] = phase(r["arbeitsvorgang"]) if r["zeilentyp"] != "summe" else ""
    if r["zeilentyp"] == "maschine":
        for i,k in enumerate(K): summe[r["verfahren_id"]][i] += f(r[k])
    if r["zeilentyp"] == "summe" and r["arbeitsvorgang"] == "Summe ohne Zinsen":
        soll[r["verfahren_id"]] = [f(r[k]) for k in K]
fehler = 0
for v, s in summe.items():
    d = max(abs(a-b) for a,b in zip(s, soll[v]))
    if d > 0.06: fehler += 1; print("Abweichung", v, round(d,3))
print("Verfahren:", len(summe), "| Summenpruefung, max. Abweichung > 0,06:", fehler)
H = list(rows[0].keys())
with open(DATEN / "ktbl_arbeitsgaenge_phasen.csv","w",newline="",encoding="ascii") as fh:
    w = csv.DictWriter(fh, fieldnames=H, delimiter=";", lineterminator="\r\n"); w.writeheader(); w.writerows(rows)
