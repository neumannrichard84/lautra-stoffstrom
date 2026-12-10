# -*- coding: utf-8 -*-
"""Anbau vor Ernte (und Ernte, Lager) je KTBL-Verfahren: Diesel, direkte Energie, AKh, Kosten nach KTBL-Methode.
Eingaben: ktbl_arbeitsgaenge_phasen.csv (Abruf 09.12.2026), ktbl_positionen.csv + ktbl_verfahren.csv (Abruf 08.12.2026),
Soja-Direktkosten (Abruf 09.12.2026, unten), Hanf: Arbeitsgaenge Sommergerste (Proxy), Werte unten in HANF_OPS/HANF_DK.
Ausgabe: anbau_phasen_ktbl.csv (eine Zeile je Verfahren und Phase)."""
import csv, collections, unicodedata
from pathlib import Path
WURZEL = Path(__file__).resolve().parents[3]          # Repo-Wurzel (src/aufbereitung/ktbl/..)
DATEN = WURZEL / "data" / "oekonomie"
DB = WURZEL / "data" / "db"

D_MJ_L = 0.845 * 42.8          # MJ/l Diesel = Dichte 0,845 kg/l x Heizwert 42,8 MJ/kg (EBeV 2030, Anlage 2, Nr. 3a)
LOHN = 26.00                   # EUR/AKh, KTBL fixe Lohnkosten
LOHN_VAR = 16.50               # EUR/AKh, KTBL variable Lohnkosten (Saisonarbeit, nur Kartoffeln)
ZINS = 0.03 * 3 / 12           # KTBL: 3 % fuer 3 Monate
f = lambda s: float(s.replace(".", "").replace(",", ".")) if s else 0.0
K = ["akh_ha","diesel_l_ha","abschreibung_eur_ha","zins_eur_ha","sonstiges_eur_ha","reparaturen_eur_ha","betriebsstoffe_eur_ha","dienstleistung_eur_ha"]
def norm(s): return s.replace("\u00e4","ae").replace("\u00f6","oe").replace("\u00fc","ue").strip()

# 1) Maschinenwerte je Verfahren und Phase
ag = list(csv.DictReader(open(DATEN / "ktbl_arbeitsgaenge_phasen.csv", encoding="ascii"), delimiter=";"))
meta, mas = {}, collections.defaultdict(lambda: [0.0]*8)
for r in ag:
    meta[r["verfahren_id"]] = (r["ktbl_kultur"], r["anbausystem"], r["ertragsniveau"])
    if r["zeilentyp"] == "maschine":
        for i,k in enumerate(K): mas[(r["verfahren_id"], r["phase"])][i] += f(r[k])

# 2) Direktkosten je Verfahren (alle Phase anbau), aus dem Abruf vom 08.12.
alt = {(norm(r["ktbl_kultur"]), r["ertragsniveau"]): r["verfahren_id"] for r in csv.DictReader(open(DATEN / "ktbl_verfahren.csv", encoding="utf-8-sig"), delimiter=";")}
thu = {r["verfahren_id"]: r["thuenen_code"] for r in csv.DictReader(open(DATEN / "ktbl_verfahren.csv", encoding="utf-8-sig"), delimiter=";")}
pos = collections.defaultdict(list); varakh = {}
for r in csv.DictReader(open(DATEN / "ktbl_positionen.csv", encoding="utf-8-sig"), delimiter=";"):
    if r["bereich"] == "Direktkosten": pos[r["verfahren_id"]].append((r["position"], f(r["betrag_eur_ha"])))
    if r["position"] == "Variable Lohnkosten": varakh[r["verfahren_id"]] = f(r["menge"])
def gruppe(p):
    p = p.lower()
    if "zinskosten" in p: return "zins"
    if "saatgut" in p or "pflanzgut" in p or "nachbaugebuehr" in p: return "saatgut"
    if any(x in p for x in ("duenger","kalk","guelle","diammonphosphat","kali-magnesia","salpeter")): return "duenger"
    if any(x in p for x in ("fungizid","funigzid","herbizid","insektizid","wachstum","krautabtoetung")): return "psm"
    return "sonstige"
SOJA = [("Sojabohnen, Z-Saatgut",361.50),("Kohlensaurer Kalk, lose",44.95),("PK-Duenger (16 % P2O5, 16 % K2O), lose",107.44),
        ("Herbizid, Intensitaetsstufe 2",106.00),("Impfmittel",46.00),("Hagelversicherung",25.67),
        ("Wasser, oeffentliches Trinkwassernetz ohne Abwassergebuehr",0.62),("Zinskosten (3 Monate)",5.19)]

# 3) Hanf: Arbeitsgaenge und Direktkosten aus hanf_ktbl.py (Proxy Sommergerste 120 kW / Bodenheu)
HANF_OPS = [  # name, AKh, Diesel, Abschr, Zins, Sonst, Rep, Betr, DL, Faktor, Phase
 ("Bodenprobe",.01,.01,.08,.01,0,.05,.01,1.20,1,"anbau"),("Duenger streuen (PK)",.09,1.20,1.72,.43,.32,1.78,1.26,0,1,"anbau"),
 ("Duenger streuen (Kali)",.09,1.20,1.72,.43,.32,1.78,1.26,0,1,"anbau"),("Tiefgrubbern",.37,9.25,8.31,2.42,1.79,11.33,9.71,0,1,"anbau"),
 ("Nmin-Probe",.10,.09,.57,.07,.06,.39,.34,2.00,1,"anbau"),("Transport Saatgut",.03,.21,.47,.13,.10,.50,.22,0,1,"anbau"),
 ("Aussaat",.37,6.04,14.64,4.25,1.95,13.27,6.34,0,1,"anbau"),("Duenger streuen (KAS)",.09,1.20,1.72,.43,.32,1.78,1.26,0,1,"anbau"),
 ("Bestandesbonitur",.04,.03,.04,.01,.02,.04,.04,0,1,"anbau"),("Kalk streuen (0,33x)",.05,.71,2.46,.57,.38,2.48,.24,0,1,"anbau"),
 ("Stoppelgrubbern flach",.33,4.29,5.62,1.70,1.40,8.02,4.50,0,1,"anbau"),
 ("Maehen mit Maehaufbereiter",.40,7.32,8.11,1.94,1.47,9.02,7.69,0,1,"ernte"),("Wenden (1 Durchgang)",.37,4.88,5.03,1.22,1.18,6.06,10.25,0,.5,"ernte"),
 ("Schwaden",.15,2.68,4.58,1.07,.82,4.16,2.81,0,1,"ernte"),("Pressen Quaderballen",.21,1.59,45.45,12.27,2.33,47.52,21.19,0,1,"ernte"),
 ("Transport Ballen Feld-Hof 2 km",1.29,7.43,14.69,4.11,4.09,14.72,7.80,0,1,"ernte")]
for o in HANF_OPS:
    for i in range(8): mas[("HANF01", o[10])][i] += o[1+i]*o[9]
meta["HANF01"] = ("Hanf (Proxy: Arbeitsgaenge Sommergerste/Bodenheu, Direktkosten hanfspezifisch)", "nichtwendend, Kreiseleggensaat", "Annahme 7 t/ha Stroh")
HANF_DK = [("Hanf, Saatgut",350.00),("Kalkammonsalpeter (27 % N), lose",102.52),("PK-Duenger (18 % P2O5, 10 % K2O), lose",34.18),
           ("Kali-Duenger (60 % K2O), lose",56.26),("Kohlensaurer Kalk, lose",45.40),("Pflanzenschutz",0.0),("Zinskosten (3 Monate)",4.41)]

out = []
for vid,(kul,sys,niv) in sorted(meta.items()):
    if vid == "HANF01": dk, quelle_dk, thc = HANF_DK, "hanf_ktbl.py (HANF01)", "Hanf"
    elif kul.startswith("Sojabohnen"): dk, quelle_dk, thc = SOJA, "KTBL-Abruf 09.12.2026", "1614"
    else:
        a = alt.get((norm(kul), niv)); dk, quelle_dk, thc = pos[a], "ktbl_positionen.csv " + str(a), thu.get(a, "")
    g = collections.defaultdict(float)
    for p,b in dk: g[gruppe(p)] += b
    # variable (Saison-)Arbeitsstunden: KTBL nennt nur die Summe je Verfahren; Annahme: sie fallen bei Ernte und Lager an,
    # verteilt nach den AKh dieser Phasen. Bewertet mit 16,50 statt 26,00 EUR/AKh.
    va = varakh.get(alt.get((norm(kul), niv)), 0.0)
    akh_el = sum(mas.get((vid,p), [0]*8)[0] for p in ("ernte","lager"))
    for ph in ("anbau","ernte","lager"):
        m = mas.get((vid, ph)); 
        if not m: continue
        akh,die,ab,zi,so,rep,betr,dl = m
        va_ph = va * akh / akh_el if (va and ph != "anbau" and akh_el) else 0.0
        varm, fixm, lohn = rep+betr, ab+zi+so, (akh-va_ph)*LOHN + va_ph*LOHN_VAR
        hinweis = []
        if va_ph: hinweis.append("davon %.2f AKh variable Lohnarbeit (16,50 EUR/AKh), Aufteilung auf Ernte/Lager nach AKh-Anteil (Annahme)" % va_ph)
        if vid in ("KTBLA17","KTBLA21"): hinweis.append("KTBL-Summe je Spalte 1,00 kleiner als Summe der Arbeitsgaenge (Eggen mit Kreiselegge ohne Maschinenzeile); hier Summe der Arbeitsgaenge")
        zins_ae = ZINS*(varm+dl+va_ph*LOHN_VAR)
        ae = varm + dl + zins_ae + fixm + lohn
        dks = sum(g.values()) if ph == "anbau" else 0.0
        out.append(dict(verfahren_id=vid, ktbl_kultur=kul, thuenen_code=thc, anbausystem=sys, ertragsniveau=niv, phase=ph,
            diesel_l_ha=die, energie_direkt_mj_ha=die*D_MJ_L, akh_ha=akh,
            dk_saatgut=g["saatgut"] if ph=="anbau" else 0, dk_duenger=g["duenger"] if ph=="anbau" else 0,
            dk_pflanzenschutz=g["psm"] if ph=="anbau" else 0, dk_sonstige=g["sonstige"] if ph=="anbau" else 0,
            dk_zins=g["zins"] if ph=="anbau" else 0, direktkosten=dks,
            maschinen_variabel=varm, dienstleistung=dl, zins_arbeitserledigung=zins_ae, maschinen_fix=fixm, lohn=lohn,
            arbeitserledigungskosten=ae, gesamtkosten=dks+ae, quelle_direktkosten=quelle_dk if ph=="anbau" else "", hinweis="; ".join(hinweis)))
H = list(out[0].keys())
with open(DATEN / "anbau_phasen_ktbl.csv","w",newline="",encoding="ascii") as fh:
    w = csv.writer(fh, delimiter=";", lineterminator="\r\n"); w.writerow(H)
    for o in out: w.writerow([("%.2f" % v).replace(".",",") if isinstance(v,float) else v for v in o.values()])
print(len(out), "Zeilen")
# Pruefung gegen KTBL-Kennzahlen (Abruf 08.12.): Summe Direkt- und Arbeitserledigungskosten
kz = {r["verfahren_id"]: r for r in csv.DictReader(open(DATEN / "ktbl_kennzahlen.csv", encoding="utf-8-sig"), delimiter=";")}
tot = collections.defaultdict(float)
for o in out: tot[o["verfahren_id"]] += o["gesamtkosten"]
for vid,(kul,sys,niv) in sorted(meta.items()):
    a = alt.get((norm(kul), niv))
    if a and a in kz:
        soll = f(kz[a]["summe_direktkosten"]) + f(kz[a]["arbeitserledigungskosten"])
        if abs(tot[vid]-soll) > 1.0: print("  Abweichung", vid, a, kul[:25], niv, round(tot[vid],2), "KTBL", round(soll,2))
