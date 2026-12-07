"""Prueft den Stoffstromrechner. Aufruf: python tests/test_rechner.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "stoffstrom"))
from rechner import Datenbank  # noqa: E402

db = Datenbank()
fehler = []
for weg in db.wege:
    for regel in ("industrie", "labor"):
        bilanz, verbrauch, prot = db.rechne_weg(weg, 100, 10, regel)
        summe = sum(bilanz.values())
        # Masse bleibt erhalten: Summe aller Produkte und Verluste = Input (Toleranz 1 % je Schritt)
        if abs(summe - 1000) > 1000 * 0.01 * len(prot):
            fehler.append(f"{weg} {regel}: Summe {summe:.2f} statt 1000")
        # Schritte sind lueckenlos verkettet
        for a, b in zip(prot, prot[1:]):
            if abs(a["output_t"] - b["input_t"]) > 1e-9:
                fehler.append(f"{weg}: Schritt {a['schritt']} -> {b['schritt']} nicht verkettet")
        if any(v < 0 for v in bilanz.values()):
            fehler.append(f"{weg} {regel}: negative Menge")
# Festlegen eines Satzes wirkt
b1, _, _ = db.rechne_weg("A2_BLUETE_SCHWINGLINIE", 1, 10, fest={"Schwinglinie": "SWL_WUR23"})
b2, _, _ = db.rechne_weg("A2_BLUETE_SCHWINGLINIE", 1, 10, fest={"Schwinglinie": "SWL_MEM25"})
if abs(b1["Langfaser"] - b2["Langfaser"]) < 1e-9:
    fehler.append("Festlegen eines Satzes hat keine Wirkung")
print(f"Rechner geprueft: {len(db.wege)} Wege x 2 Regeln")
print("FEHLER:", len(fehler))
for f in fehler:
    print("  ", f)
sys.exit(1 if fehler else 0)
