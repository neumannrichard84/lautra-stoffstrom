"""Prueft die Prozessdatenbank data/db. Aufruf: python tests/check_db.py"""
import csv, re, sys, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'db')
err, warn = [], []
def load(n):
    raw = open(f"{D}/{n}", "rb").read()
    if any(b > 127 for b in raw): err.append(f"{n}: nicht-ASCII")
    rows = list(csv.reader(open(f"{D}/{n}", encoding="ascii", newline=""), delimiter=";"))
    if len({len(r) for r in rows}) != 1: err.append(f"{n}: Spaltenzahl uneinheitlich")
    h = rows[0]; return [dict(zip(h, r)) for r in rows[1:]]
f = lambda s: None if s == "" else float(s.replace(",", "."))
mat, pro, que, ds, fl = (load(x) for x in ("materialien.csv", "prozesse.csv", "quellen.csv", "datensaetze.csv", "fluesse.csv"))
M = {r["material_id"] for r in mat}; PR = {r["prozess_id"]: r for r in pro}; Q = {r["quelle_id"] for r in que}; DS = {r["satz_id"]: r for r in ds}
for name, lst, key in (("materialien", mat, "material_id"), ("prozesse", pro, "prozess_id"), ("quellen", que, "quelle_id"), ("datensaetze", ds, "satz_id")):
    ids = [r[key] for r in lst]
    if len(ids) != len(set(ids)): err.append(f"{name}: doppelte IDs")
for r in ds:
    if r["prozess_id"] not in PR: err.append(f"{r['satz_id']}: Prozess fehlt")
    if r["quelle_id"] not in Q: err.append(f"{r['satz_id']}: Quelle fehlt")
    if r["reifegrad"] not in "IPVLAU" or len(r["reifegrad"]) != 1: err.append(f"{r['satz_id']}: Reifegrad")
    if r["satz_typ"] not in ("masse", "energie", "diesel", "hilfsstoff", "kosten"): err.append(f"{r['satz_id']}: Typ")
    if not r.get("kultur"): err.append(f"{r['satz_id']}: kultur leer")
for r in pro:
    if r["bezug_material"] not in M: err.append(f"{r['prozess_id']}: Bezugsmaterial fehlt")
by = {}
for r in fl:
    if r["satz_id"] not in DS: err.append(f"Fluss ohne Satz {r['satz_id']}")
    if r["material_id"] not in M: err.append(f"{r['satz_id']}: Material {r['material_id']} fehlt")
    w, mn, mx = f(r["wert"]), f(r["wert_min"]), f(r["wert_max"])
    if w is None: err.append(f"{r['satz_id']}: leerer Wert")
    if mn is not None and mn > w + 1e-9: err.append(f"{r['satz_id']} {r['material_id']}: min > wert")
    if mx is not None and mx < w - 1e-9: err.append(f"{r['satz_id']} {r['material_id']}: max < wert")
    by.setdefault(r["satz_id"], []).append(r)
for sid, d in DS.items():
    F = by.get(sid, [])
    bz = [r for r in F if r["berechnung"] == "Bezug"]
    if len(bz) != 1: err.append(f"{sid}: {len(bz)} Bezugszeilen"); continue
    b = bz[0]
    soll = "Flaeche" if d["satz_typ"] == "diesel" else PR[d["prozess_id"]]["bezug_material"]
    if b["material_id"] != soll or f(b["wert"]) != 1 or b["richtung"] != "input": err.append(f"{sid}: Bezug falsch ({b['material_id']})")
    if d["bezug"] != ("1 ha" if soll == "Flaeche" else "1 t " + soll): err.append(f"{sid}: Bezugstext")
    if d["satz_typ"] == "masse":
        outs = [r for r in F if r["richtung"] == "output"]
        if any(r["einheit"] != "t/t" for r in outs): err.append(f"{sid}: Einheit Masse")
        if [r for r in F if r["richtung"] == "input" and r is not b]: err.append(f"{sid}: weiterer Input im Massensatz")
        s = sum(f(r["wert"]) for r in outs)
        if not 0.99 <= s <= 1.01: err.append(f"{sid}: Summe Outputs {s:.4f}")
    else:
        if [r for r in F if r["richtung"] == "output"]: err.append(f"{sid}: Output in Nicht-Massensatz")
        if len(F) < 2 and d["satz_typ"] != "kosten": err.append(f"{sid}: kein Verbrauchswert")
# Kosten (kosten.csv): Satz vorhanden und vom Typ kosten, Zahlen lesbar, Summen nachrechnen
if os.path.exists(f"{D}/kosten.csv"):
    ko = load("kosten.csv"); KS = {}
    for r in ko:
        if r["satz_id"] not in DS or DS[r["satz_id"]]["satz_typ"] != "kosten": err.append(f"kosten.csv: {r['satz_id']} kein Kostensatz")
        try: KS.setdefault(r["satz_id"], {})[r["kostenart"]] = f(r["wert"])
        except Exception: err.append(f"kosten.csv: {r['satz_id']} {r['kostenart']} Zahl")
    for sid, d in DS.items():
        if d["satz_typ"] == "kosten" and sid not in KS: err.append(f"{sid}: keine Zeilen in kosten.csv")
    for sid, k in KS.items():
        dk = sum(v for a, v in k.items() if a.startswith("Direktkosten_"))
        ae = k["Maschinen_variabel"] + k["Dienstleistung"] + k["Zins_Arbeitserledigung"] + k["Maschinen_fix"] + k["Lohn"]
        for name, soll_, ist in (("Direktkosten", dk, k["Direktkosten"]), ("Arbeitserledigungskosten", ae, k["Arbeitserledigungskosten"]),
                                  ("Gesamtkosten", k["Direktkosten"] + k["Arbeitserledigungskosten"], k["Gesamtkosten"])):
            if abs(soll_ - ist) > 0.03: err.append(f"{sid}: {name} {ist} statt {soll_:.2f}")
    print(f"  kosten.csv: {len(KS)} Kostensaetze geprueft")
# Rechenwege nachrechnen
ncal = 0
def nachrechnen(r, name):
    global ncal
    b = r["berechnung"]
    if b in ("", "Bezug") or "Spanne" in b or "Annahme" in b or "Obergrenze" in b: return
    e = b.replace(",", ".")
    e = re.sub(r"\b(kWh|t|kg|g|mol/L|g/mol|L/kg|MJ/t|m3|je|Faser|Garn|Staengel|ha|kW|h|Enzym|laut|Sheet|berechnet)\b", " ", e)
    e = e.replace(" x ", "*").replace("/t", "").replace("/h", "")
    if not re.fullmatch(r"[0-9.+\-*/() ]+", e): return
    try: v = eval(e)
    except Exception: return
    ncal += 1; w = f(r["wert"])
    if abs(v - w) > max(0.0015, 0.01 * abs(w)): err.append(f"{name}: Rechnung '{b}' = {v:.4f}, eingetragen {w}")
for r in fl: nachrechnen(r, f"{r['satz_id']} {r['material_id']}")
# Zusatztabellen: ballen, fahrzeuge, preise (gleiche Spalten)
DATENART = ("Messwert", "Praxisangabe", "Kalkulationswert", "berechnet")
genutzt = {r["quelle_id"] for r in ds}
zusatz = {}
for n in ("ballen.csv", "fahrzeuge.csv", "preise.csv", "anbau.csv"):
    if not os.path.exists(f"{D}/{n}"): continue
    rows = load(n); zusatz[n] = rows
    ids = [r["eintrag_id"] for r in rows]
    if len(ids) != len(set(ids)): err.append(f"{n}: doppelte IDs")
    for r in rows:
        i = f"{n} {r['eintrag_id']}"
        genutzt.add(r["quelle_id"])
        if r["quelle_id"] not in Q: err.append(f"{i}: Quelle {r['quelle_id']} fehlt")
        if r["material_id"] and r["material_id"] not in M: err.append(f"{i}: Material {r['material_id']} fehlt")
        if r["datenart"] not in DATENART: err.append(f"{i}: datenart '{r['datenart']}'")
        if r["jahr"] and not re.fullmatch(r"(19|20)[0-9]{2}", r["jahr"]): err.append(f"{i}: Jahr '{r['jahr']}'")
        if not r["objekt"] or not r["groesse"] or not r["einheit"]: err.append(f"{i}: objekt, groesse oder einheit leer")
        try:
            w, mn, mx = f(r["wert"]), f(r["wert_min"]), f(r["wert_max"])
        except ValueError:
            err.append(f"{i}: Zahl nicht lesbar"); continue
        if w is None: err.append(f"{i}: leerer Wert"); continue
        if mn is not None and mn > w + 1e-9: err.append(f"{i}: min > wert")
        if mx is not None and mx < w - 1e-9: err.append(f"{i}: max < wert")
        if (mn is None) != (mx is None): err.append(f"{i}: nur min oder nur max")
        if r["datenart"] == "berechnet" and not r["berechnung"]: err.append(f"{i}: berechnet ohne Rechenweg")
        nachrechnen(r, i)
unused = Q - genutzt
if unused: warn.append(f"Quellen ohne Verwendung: {sorted(unused)}")
print("Rechenwege nachgerechnet:", ncal)
# Wege pruefen (falls vorhanden)
if os.path.exists(f"{D}/wege.csv"):
    wg = load("wege.csv"); W = {}
    for r in wg: W.setdefault(r["weg_id"], []).append(r)
    for wid, st in W.items():
        st.sort(key=lambda r: int(r["schritt"]))
        if [int(r["schritt"]) for r in st] != list(range(1, len(st) + 1)): err.append(f"{wid}: Schritte nicht lueckenlos")
        for i, r in enumerate(st):
            p = r["prozess_id"]
            if p not in PR: err.append(f"{wid} Schritt {r['schritt']}: Prozess {p} fehlt"); continue
            if r["hauptoutput"] not in M: err.append(f"{wid} Schritt {r['schritt']}: Material {r['hauptoutput']} fehlt")
            outs = {f["material_id"] for s_ in DS.values() if s_["prozess_id"] == p and s_["satz_typ"] == "masse" for f in by.get(s_["satz_id"], []) if f["richtung"] == "output"}
            if outs and r["hauptoutput"] not in outs: err.append(f"{wid} Schritt {r['schritt']}: {r['hauptoutput']} ist kein Output von {p}")
            if not outs: warn.append(f"{wid} Schritt {r['schritt']}: {p} hat keinen Massen-Satz")
            sz = r.get("satz_id", "")
            if sz and (sz not in DS or DS[sz]["prozess_id"] != p or DS[sz]["satz_typ"] != "masse"):
                err.append(f"{wid} Schritt {r['schritt']}: satz_id {sz} ist kein Massen-Satz von {p}")
            if i > 0 and PR[p]["bezug_material"] != st[i-1]["hauptoutput"]: err.append(f"{wid} Schritt {r['schritt']}: Input {PR[p]['bezug_material']} passt nicht zu {st[i-1]['hauptoutput']}")
    print("Wege geprueft:", len(W))
# Ausschluesse: Prozesse, die nicht in derselben Kette vorkommen duerfen
if os.path.exists(f"{D}/ausschluesse.csv"):
    au = load("ausschluesse.csv")
    for r in au:
        for k in ("prozess_vorher", "prozess_nachher"):
            if r[k] not in PR: err.append(f"{r['regel_id']}: Prozess {r[k]} fehlt")
        if r["quelle_id"] not in Q: err.append(f"{r['regel_id']}: Quelle fehlt")
    if os.path.exists(f"{D}/wege.csv"):
        for wid, st in W.items():
            ps = [r["prozess_id"] for r in st]
            for r in au:
                a, b = r["prozess_vorher"], r["prozess_nachher"]
                if a in ps and b in ps and ps.index(a) < ps.index(b):
                    err.append(f"{wid}: {a} vor {b} ist ausgeschlossen ({r['regel_id']})")
    print("Ausschlussregeln geprueft:", len(au))

print(f"Pruefung: {len(mat)} Materialien, {len(pro)} Prozesse, {len(ds)} Saetze, {len(fl)} Fluesse")
for n, rows in zusatz.items(): print(f"  {n}: {len(rows)} Eintraege")
print("FEHLER:", len(err)); [print("  ", e) for e in err]
print("HINWEISE:", len(warn)); [print("  ", w) for w in warn]
print("Prozesse ohne Massenbilanz:", [r["prozess_id"] for r in pro if r["massenbilanz_vorhanden"] == "nein"])

sys.exit(1 if err else 0)
