# -*- coding: utf-8 -*-
"""Schreibt den Prozess Anbau_vor_Ernte mit Diesel-, Energie- und Kostensaetzen je Kultur in data/db.
Quelle der Werte: anbau_phasen_ktbl.csv (Phase anbau). Aendert: materialien, prozesse, quellen, datensaetze (+Spalte kultur),
fluesse; legt kosten.csv neu an."""
import csv, os
from pathlib import Path
WURZEL = Path(__file__).resolve().parents[3]          # Repo-Wurzel (src/aufbereitung/ktbl/..)
DATEN = WURZEL / "data" / "oekonomie"
DB = WURZEL / "data" / "db"
def rd(n): return list(csv.reader(open(f"{DB}/{n}", encoding="ascii", newline=""), delimiter=";"))
def wr(n, rows):
    with open(f"{DB}/{n}", "w", encoding="ascii", newline="") as fh: csv.writer(fh, delimiter=";", lineterminator="\r\n").writerows(rows)
D_MJ_L = "36,166"
ph = [r for r in csv.DictReader(open(DATEN / "anbau_phasen_ktbl.csv", encoding="ascii"), delimiter=";") if r["phase"] == "anbau"]

mat = rd("materialien.csv")
if not any(r[0] == "Diesel_Energie" for r in mat):
    mat.append(["Diesel_Energie", "Energieinhalt des verbrauchten Diesels (unterer Heizwert), direkter Energieaufwand", "MJ", "Energie"])
wr("materialien.csv", mat)
pro = rd("prozesse.csv")
if not any(r[0] == "Anbau_vor_Ernte" for r in pro):
    pro.append(["Anbau_vor_Ernte", "alle Feldarbeiten vor der Ernte: Bodenbearbeitung, Saat, Duengung, Pflanzenschutz, Pflege, Proben; "
                "dazu Stoppelbearbeitung und Kalkung des Anbaujahres | ohne Ernte, Abtransport und Lagerung", "Flaeche", "ha"])
wr("prozesse.csv", pro)
que = rd("quellen.csv")
neu_q = [["KTBL_LKR26", "KTBL, Leistungs-Kostenrechnung Pflanzenbau (Online-Anwendung), integriert, Schlag 20 ha, 120 kW, Hof-Feld 2 km, "
          "Abruf 08.12.2026 (Leistungen, Kosten) und 09.12.2026 (Arbeitsvorgaenge) | Preise laut Methodik Orientierungspreise, Mittel der letzten 3 "
          "Kalenderjahre (Jahre nicht genannt), ohne MwSt | Diesel 1,05 EUR/l (ohne Steuerreduzierung 1,26 EUR/l), Lohn 26,00 EUR/AKh fix, "
          "16,50 EUR/AKh variabel, Zins 3 %", "", "https://daten.ktbl.de/dslkrpflanze/postHv.html"],
         ["EBEV30", "Brennstoffemissionenhandelsverordnung (EBeV 2030), Anlage 2, Nr. 3a Gasoel als Kraftstoff (Diesel): Dichte 0,845 t/1000 l, Heizwert 42,8 GJ/t",
          "", "https://www.gesetze-im-internet.de/ebev_2030/anlage_2.html"]]
for q in neu_q:
    if not any(r[0] == q[0] for r in que): que.append(q)
wr("quellen.csv", que)

ds = rd("datensaetze.csv"); H = ds[0]
if "kultur" not in H:
    i = H.index("proxy_kultur"); H.insert(i, "kultur")
    for r in ds[1:]: r.insert(i, "Hanf")
ik = H.index("kultur")
ds = [r for r in ds if not r[0].startswith("AVE_")]
fl = [r for r in rd("fluesse.csv") if not r[0].startswith("AVE_")]
kost = [["satz_id", "kostenart", "wert", "einheit", "berechnung", "hinweis"]]
def row(sid, typ, kul, proxy, hinweis):
    d = dict(zip(H, [""]*len(H))); d.update(satz_id=sid, prozess_id="Anbau_vor_Ernte", quelle_id="KTBL_LKR26", satz_typ=typ, bezug="1 ha",
        reifegrad="I", kultur=kul, proxy_kultur=proxy, land="DE", datenlage="Kalkulationswert KTBL", hinweis=hinweis)
    return [d[h] for h in H]
for r in ph:
    v = r["verfahren_id"]; hanf = v == "HANF01"
    kul = "Hanf" if hanf else r["ktbl_kultur"]
    proxy = "Sommergerste" if hanf else ""
    hin = (f"KTBL {v}; Thuenen {r['thuenen_code']}; {r['anbausystem']}; Ertragsniveau {r['ertragsniveau']}"
           + (" | Arbeitsgaenge von Sommergerste uebernommen, Direktkosten hanfspezifisch (hanf_ktbl.py)" if hanf else "")
           + (" | " + r["hinweis"] if r["hinweis"] else ""))
    for suf, typ in (("D","diesel"), ("E","energie"), ("K","kosten")):
        sid = f"AVE_{v}_{suf}"; ds.append(row(sid, typ, kul, proxy, hin))
        fl.append([sid, "input", "Flaeche", "1", "", "", "ha/ha", "Bezug"])
    fl.append([f"AVE_{v}_D", "input", "Diesel", r["diesel_l_ha"], "", "", "l/ha", "Summe Arbeitsgaenge Phase anbau"])
    mj = float(r["diesel_l_ha"].replace(",", ".")) * 36.166
    fl.append([f"AVE_{v}_E", "input", "Diesel_Energie", ("%.1f" % mj).replace(".", ","), "", "", "MJ/ha", f"{r['diesel_l_ha']} x {D_MJ_L}"])
    for ka, col, ein in (("AKh","akh_ha","AKh/ha"), ("Direktkosten_Saatgut","dk_saatgut","EUR/ha"), ("Direktkosten_Duenger","dk_duenger","EUR/ha"),
                         ("Direktkosten_Pflanzenschutz","dk_pflanzenschutz","EUR/ha"), ("Direktkosten_Sonstige","dk_sonstige","EUR/ha"),
                         ("Direktkosten_Zins","dk_zins","EUR/ha"), ("Direktkosten","direktkosten","EUR/ha"),
                         ("Maschinen_variabel","maschinen_variabel","EUR/ha"), ("Dienstleistung","dienstleistung","EUR/ha"),
                         ("Zins_Arbeitserledigung","zins_arbeitserledigung","EUR/ha"), ("Maschinen_fix","maschinen_fix","EUR/ha"),
                         ("Lohn","lohn","EUR/ha"), ("Arbeitserledigungskosten","arbeitserledigungskosten","EUR/ha"), ("Gesamtkosten","gesamtkosten","EUR/ha")):
        ber = {"Direktkosten": "Summe Direktkosten_*", "Lohn": "AKh x 26,00", "Zins_Arbeitserledigung": "0,0075 x (Maschinen_variabel + Dienstleistung)",
               "Arbeitserledigungskosten": "Maschinen_variabel + Dienstleistung + Zins_Arbeitserledigung + Maschinen_fix + Lohn",
               "Gesamtkosten": "Direktkosten + Arbeitserledigungskosten", "Maschinen_variabel": "Reparaturen + Betriebsstoffe",
               "Maschinen_fix": "Abschreibung + Zins + Sonstiges"}.get(ka, "")
        kost.append([f"AVE_{v}_K", ka, r[col], ein, ber, ""])
ds[0] = H
wr("datensaetze.csv", ds); wr("fluesse.csv", fl); wr("kosten.csv", kost)
print(len(ph), "Kulturen/Verfahren,", len(ph)*3, "Saetze,", len(kost)-1, "Kostenzeilen")
