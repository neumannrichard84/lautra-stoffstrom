"""Stoffstromrechner fuer data/db.

Rechnet einen Weg aus wege.csv fuer eine Flaeche und einen Ertrag durch.
Je Prozess wird ein Massen-Satz gewaehlt: zuerst --satz, dann satz_id aus
wege.csv, sonst nach Auswahlregel. Dazu kommen Energie-, Diesel- und
Hilfsstoff-Saetze nach derselben Regel.

Aufruf (aus dem Repo-Ordner):
    python src/stoffstrom/rechner.py --weg A2_BLUETE_SCHWINGLINIE --flaeche 100 --ertrag 10
    python src/stoffstrom/rechner.py --liste
"""
import argparse
import csv
import os
import sys

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "db")

# Auswahlregeln: Reihenfolge der Reifegrade. Innerhalb eines Reifegrads kommt Hanf vor Proxy.
REGELN = {
    "industrie": "IPVULA",
    "labor": "LPVIUA",
}


def zahl(s):
    return None if s == "" else float(s.replace(",", "."))


def lese(name, db=DB):
    with open(os.path.join(db, name), encoding="ascii", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


class Datenbank:
    def __init__(self, db=DB):
        self.prozesse = {r["prozess_id"]: r for r in lese("prozesse.csv", db)}
        self.saetze = {r["satz_id"]: r for r in lese("datensaetze.csv", db)}
        self.fluesse = {}
        for r in lese("fluesse.csv", db):
            self.fluesse.setdefault(r["satz_id"], []).append(r)
        self.wege = {}
        for r in lese("wege.csv", db):
            self.wege.setdefault(r["weg_id"], []).append(r)
        for st in self.wege.values():
            st.sort(key=lambda r: int(r["schritt"]))

    def waehle(self, prozess, typ, regel="industrie", fest=None, warnungen=None):
        """Bester Satz eines Typs fuer einen Prozess, oder None.

        Reihenfolge: fest vorgegebener Satz, dann Reifegrad nach Regel, dann Hanf vor Proxy.
        Bleibt danach ein Gleichstand, entscheidet die satz_id, und es gibt eine Warnung.
        """
        if fest and prozess in fest and typ == "masse":
            return self.saetze[fest[prozess]]
        kand = [s for s in self.saetze.values() if s["prozess_id"] == prozess and s["satz_typ"] == typ]
        if not kand:
            return None
        ordnung = REGELN[regel]
        rang = lambda s: (ordnung.index(s["reifegrad"]), s["proxy_kultur"] != "")
        kand.sort(key=lambda s: rang(s) + (s["satz_id"],))
        gleich = [s["satz_id"] for s in kand if rang(s) == rang(kand[0])]
        if len(gleich) > 1 and warnungen is not None:
            warnungen.append(f"{prozess} ({typ}): Gleichstand {', '.join(gleich)}, gewaehlt {gleich[0]}")
        return kand[0]

    def rechne_weg(self, weg_id, flaeche_ha, ertrag_t_ha, regel="industrie", fest=None):
        """Gibt (bilanz, verbrauch, protokoll) zurueck.

        bilanz:    {material: t TM}, alles, was den Weg verlaesst, plus das Endprodukt
        verbrauch: {(material, einheit_gesamt): menge}, Energie, Diesel, Hilfsstoffe
        protokoll: Liste je Schritt mit gewaehlten Saetzen und Mengen
        """
        if weg_id not in self.wege:
            raise KeyError(f"Weg {weg_id} nicht in wege.csv")
        menge = flaeche_ha * ertrag_t_ha
        bilanz, verbrauch, protokoll = {}, {}, []
        self.warnungen = []
        for st in self.wege[weg_id]:
            p, haupt = st["prozess_id"], st["hauptoutput"]
            vorgabe = dict(fest or {})
            if st.get("satz_id") and p not in vorgabe:
                vorgabe[p] = st["satz_id"]
            ms = self.waehle(p, "masse", regel, vorgabe, self.warnungen)
            if ms is None:
                raise ValueError(f"{p}: kein Massen-Satz, Weg {weg_id} nicht rechenbar")
            rein = menge
            naechste = 0.0
            for f in self.fluesse[ms["satz_id"]]:
                if f["richtung"] != "output":
                    continue
                m = rein * zahl(f["wert"])
                if f["material_id"] == haupt:
                    naechste += m
                else:
                    bilanz[f["material_id"]] = bilanz.get(f["material_id"], 0.0) + m
            gewaehlt = {"masse": ms["satz_id"]}
            for typ in ("energie", "diesel", "hilfsstoff"):
                s = self.waehle(p, typ, regel, None, self.warnungen)
                if s is None:
                    continue
                gewaehlt[typ] = s["satz_id"]
                basis = flaeche_ha if typ == "diesel" else rein
                for f in self.fluesse[s["satz_id"]]:
                    if f["berechnung"] == "Bezug":
                        continue
                    einheit = f["einheit"].split("/")[0]
                    k = (f["material_id"], einheit)
                    verbrauch[k] = verbrauch.get(k, 0.0) + basis * zahl(f["wert"])
            protokoll.append({"schritt": int(st["schritt"]), "prozess": p, "input_t": rein,
                              "hauptoutput": haupt, "output_t": naechste, "saetze": gewaehlt,
                              "reifegrad": ms["reifegrad"], "proxy": ms["proxy_kultur"]})
            menge = naechste
        bilanz[haupt] = bilanz.get(haupt, 0.0) + menge
        return bilanz, verbrauch, protokoll


def de(x, n=3):
    return f"{x:.{n}f}".replace(".", ",")


def schreibe_ergebnis(pfad, weg, flaeche, ertrag, regel, bilanz, verbrauch, protokoll):
    with open(pfad, "w", encoding="ascii", newline="") as f:
        w = csv.writer(f, delimiter=";", lineterminator="\r\n")
        w.writerow(["weg_id", "flaeche_ha", "ertrag_t_ha", "regel", "art", "name", "menge", "einheit", "satz_id"])
        kopf = [weg, de(flaeche, 1), de(ertrag, 2), regel]
        for p in protokoll:
            w.writerow(kopf + ["schritt", f"{p['schritt']} {p['prozess']}", de(p["output_t"]), "t TM", p["saetze"]["masse"]])
        for m, v in sorted(bilanz.items(), key=lambda x: -x[1]):
            w.writerow(kopf + ["produkt", m, de(v), "t TM", ""])
        for (m, e), v in sorted(verbrauch.items()):
            w.writerow(kopf + ["verbrauch", m, de(v, 1), e, ""])


def main(argv=None):
    a = argparse.ArgumentParser(description="Stoffstromrechner fuer einen Weg")
    a.add_argument("--weg", help="weg_id aus wege.csv")
    a.add_argument("--flaeche", type=float, default=1.0, help="Flaeche in ha (Standard 1)")
    a.add_argument("--ertrag", type=float, default=10.0, help="Ertrag oberirdisch in t TM/ha (Standard 10)")
    a.add_argument("--regel", choices=sorted(REGELN), default="industrie")
    a.add_argument("--satz", action="append", default=[], metavar="PROZESS=SATZ_ID",
                   help="Massen-Satz fuer einen Prozess fest vorgeben, mehrfach moeglich")
    a.add_argument("--aus", help="Ergebnis als CSV speichern, z. B. results/weg_a2.csv")
    a.add_argument("--liste", action="store_true", help="alle Wege anzeigen")
    o = a.parse_args(argv)
    db = Datenbank()
    if o.liste or not o.weg:
        for w, st in db.wege.items():
            print(f"{w}: " + " > ".join(s["prozess_id"] for s in st))
        return 0
    fest = dict(x.split("=", 1) for x in o.satz)
    bilanz, verbrauch, prot = db.rechne_weg(o.weg, o.flaeche, o.ertrag, o.regel, fest)
    gesamt = o.flaeche * o.ertrag
    print(f"Weg {o.weg} | {o.flaeche:g} ha x {o.ertrag:g} t TM/ha = {gesamt:g} t TM | Regel: {o.regel}\n")
    print("Schritte:")
    for p in prot:
        px = f", Proxy {p['proxy']}" if p["proxy"] else ""
        print(f"  {p['schritt']}. {p['prozess']:<32} {p['input_t']:9.2f} t -> {p['output_t']:9.2f} t {p['hauptoutput']}"
              f"   [{p['saetze']['masse']}, {p['reifegrad']}{px}]")
    print("\nProdukte und Verluste (t TM):")
    for m, v in sorted(bilanz.items(), key=lambda x: -x[1]):
        print(f"  {m:<28} {v:10.2f}  ({v / gesamt * 100:5.1f} %)")
    print(f"  {'Summe':<28} {sum(bilanz.values()):10.2f}")
    if verbrauch:
        print("\nVerbrauch:")
        for (m, e), v in sorted(verbrauch.items()):
            print(f"  {m:<28} {v:10.1f} {e}")
    if db.warnungen:
        print("\nWarnungen (mit --satz PROZESS=SATZ_ID oder in wege.csv festlegen):")
        for w in db.warnungen:
            print("  " + w)
    if o.aus:
        os.makedirs(os.path.dirname(o.aus) or ".", exist_ok=True)
        schreibe_ergebnis(o.aus, o.weg, o.flaeche, o.ertrag, o.regel, bilanz, verbrauch, prot)
        print(f"\nGespeichert: {o.aus}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
