# Hanf-Verfahren nach KTBL-Methode (Leistungs-Kostenrechnung), Stand 08.12.2026
# Spalten Arbeitsgaenge: AKh, Diesel l, Abschreibung, Zins, Sonstiges, Reparaturen, Betriebsstoffe, Dienstleistung (EUR bzw. Einheit je ha)
import csv
from pathlib import Path
DATEN = Path(__file__).resolve().parents[3] / "data" / "oekonomie"
ZINS = 0.03*3/12   # KTBL: 3 %, 3 Monate
LOHN = 26.00       # KTBL fixe Lohnkosten EUR/AKh
P_KAS, P_PK, P_KALI = 221.44/640, 117.20/400, 93.84/240   # KTBL-Produktpreise EUR/kg (aus ktbl_positionen)
ertrag, preis = 7.0, 150.0   # t/ha Roeststroh (Uckermark 35 BP: 6-8), EUR/t Marktpreis frei Werk (Uckermark)
N = 80.0                     # kg N/ha, Mitte von 60-100 (TLL 2005, Kap. 4.4)
P2O5 = 3.0*ertrag; K2O = 14.0*ertrag   # Entzug je t Stroh (TLL 2005, Tab. 3)
kg_pk = P2O5/0.18; k_rest = max(0, K2O - kg_pk*0.10); kg_kali = k_rest/0.60; kg_kas = N/0.27
leist = [("Hanf-Roeststroh, Quaderballen", ertrag, "t/ha", preis, "EUR/t", "UCK26; Ertrag Uckermark 35 BP 6-8 t, Mitte")]
direkt = [
 ("Hanf, Saatgut", None, "", None, "", 350.00, "UCK25 Praxisangabe; Alternative TLL05 40 kg x 3,30 = 132 EUR (historisch)"),
 ("Kalkammonsalpeter (27 % N), lose", kg_kas, "kg/ha", P_KAS, "EUR/kg", None, "N 80 kg = Mitte TLL05 60-100 kg N; Preis KTBL"),
 ("PK-Duenger (18 % P2O5, 10 % K2O), lose", kg_pk, "kg/ha", P_PK, "EUR/kg", None, "P2O5 nach Entzug TLL05 Tab. 3; Preis KTBL"),
 ("Kali-Duenger (60 % K2O), lose", kg_kali, "kg/ha", P_KALI, "EUR/kg", None, "K2O-Rest nach Entzug TLL05 Tab. 3; Preis KTBL"),
 ("Kohlensaurer Kalk, lose", 1.0, "t/ha", 45.40, "EUR/t", None, "wie KTBL-Getreide (Erhaltungskalkung)"),
 ("Pflanzenschutz", None, "", None, "", 0.0, "TLL05 Kap. 4.7: keiner noetig, keine Mittel zugelassen"),
]
SG, HEU = "KTBL Sommergerste-Braugerste, mittel leichter Boden", "KTBL Ackergras-Bodenheu Ballen, 1. Schnitt 7,01 t"
ops = [  # name, AKh, Diesel, Abschr, Zins, Sonst, Rep, Betr, DL, Vorlage, Faktor
 ("Bodenprobe Grundnaehrstoffe (0,2x)", .01,.01,.08,.01,0,.05,.01,1.20, SG,1),
 ("Duenger streuen (PK)", .09,1.20,1.72,.43,.32,1.78,1.26,0, SG,1),
 ("Duenger streuen (Kali)", .09,1.20,1.72,.43,.32,1.78,1.26,0, SG,1),
 ("Tiefgrubbern", .37,9.25,8.31,2.42,1.79,11.33,9.71,0, SG,1),
 ("Nmin-Probe", .10,.09,.57,.07,.06,.39,.34,2.00, SG,1),
 ("Transport Saatgut", .03,.21,.47,.13,.10,.50,.22,0, SG,1),
 ("Aussaat Kreiselegge und Saemaschine", .37,6.04,14.64,4.25,1.95,13.27,6.34,0, SG,1),
 ("Duenger streuen (KAS)", .09,1.20,1.72,.43,.32,1.78,1.26,0, SG,1),
 ("Bestandesbonitur", .04,.03,.04,.01,.02,.04,.04,0, SG,1),
 ("Maehen mit Maehaufbereiter (Proxy Gras)", .40,7.32,8.11,1.94,1.47,9.02,7.69,0, HEU,1),
 ("Wenden Kreiselzettwender (1 Durchgang)", .37,4.88,5.03,1.22,1.18,6.06,10.25,0, HEU,0.5),
 ("Schwaden", .15,2.68,4.58,1.07,.82,4.16,2.81,0, HEU,1),
 ("Pressen Quaderballen 1,2x0,7x2,2 m", .21,1.59,45.45,12.27,2.33,47.52,21.19,0, HEU,1),
 ("Transport Ballen Feld-Hof 2 km", 1.29,7.43,14.69,4.11,4.09,14.72,7.80,0, HEU,1),
 ("Kalk streuen (0,33x)", .05,.71,2.46,.57,.38,2.48,.24,0, SG,1),
 ("Stoppelgrubbern flach", .33,4.29,5.62,1.70,1.40,8.02,4.50,0, SG,1),
]
rows=[]; pos=0
def add(bereich, name, menge, me, p, pe, betrag, hinweis):
    global pos; pos+=1; rows.append([ "HANF01", pos, name, bereich, "" if menge is None else f"{menge:.2f}".replace(".",","), me, "" if p is None else f"{p:.3f}".replace(".",","), pe, f"{betrag:.2f}".replace(".",","), hinweis])
L = 0
for n,m,me,p,pe,h in leist: b=m*p; L+=b; add("Leistung",n,m,me,p,pe,b,h)
add("Summe","Summe Leistung",None,"",None,"",L,"")
D=0
for n,m,me,p,pe,b,h in direkt:
    b = b if b is not None else m*p; D+=b; add("Direktkosten",n,m,me,p,pe,b,h)
zd = D*ZINS; D+=zd; add("Direktkosten","Zinskosten (3 Monate)",None,"",None,"",zd,"KTBL-Methode 3 %, 3 Monate")
add("Summe","Summe Direktkosten",None,"",None,"",D,"")
S=[0]*8
for o in ops:
    f=o[10]
    for i in range(8): S[i]+=o[1+i]*f
    add("Arbeitsgang",o[0],o[1]*f,"AKh/ha",None,"",(o[6]+o[7])*f, f"Vorlage {o[9]}; var. Maschinenkosten = Reparaturen + Betriebsstoffe; Diesel {o[2]*f:.2f} l/ha".replace(".",",") + ("; halbe KTBL-Werte (dort 2 Durchgaenge), TLL05: 1x wenden" if f!=1 else ""))
akh,diesel,abs_,zins,sonst,rep,betr,dl = S
varM = rep+betr; zv=(varM+dl)*ZINS
add("Summe","Variable Maschinenkosten",None,"",None,"",varM,"")
add("Summe","Dienstleistungen",None,"",None,"",dl,"")
add("Summe","Zinskosten (3 Monate)",None,"",None,"",zv,"")
V = D+varM+dl+zv; DB=L-V
add("Summe","Summe variable Kosten",None,"",None,"",V,"")
add("Summe","Deckungsbeitrag",None,"",None,"",DB,"")
fixM=abs_+zins+sonst; fixL=akh*LOHN
add("Summe","Fixe Maschinenkosten",None,"",None,"",fixM,"Abschreibung + Zins + Sonstiges")
add("Summe","Fixe Lohnkosten",akh,"AKh/ha",LOHN,"EUR/AKh",fixL,"")
AEK=varM+dl+zv+fixM+fixL
add("Summe","Arbeitserledigungskosten",None,"",None,"",AEK,"")
add("Summe","Direkt- und arbeitserledigungskostenfreie Leistung",None,"",None,"",L-D-AEK,"")
with open(DATEN / "hanf_verfahren_ktbl.csv","w",newline="",encoding="ascii") as fh:
    w=csv.writer(fh,delimiter=";",lineterminator="\r\n")
    w.writerow(["verfahren_id","pos","position","bereich","menge","menge_einheit","preis","preis_einheit","betrag_eur_ha","quelle_hinweis"])
    w.writerows(rows)
print(f"Leistung {L:.0f} | Direktkosten {D:.0f} | var.Masch {varM:.0f} | DL {dl:.1f} | var.Kosten {V:.0f} | DB {DB:.0f} | fixM {fixM:.0f} | AKh {akh:.2f} | fixL {fixL:.0f} | AEK {AEK:.0f} | DAKfL {L-D-AEK:.0f} | Diesel {diesel:.1f} l")
print(f"Duenger kg: KAS {kg_kas:.0f}, PK {kg_pk:.0f}, Kali {kg_kali:.0f}")
for pr,pm in [(150,0),(190,0),(150,150),(190,150)]:
    Lx=ertrag*pr; print(pr, pm, "DB", round(Lx-V+pm), "DAKfL", round(Lx-D-AEK+pm))
for e in (6,8):
    print("Ertrag",e,"DB bei 150:", round(e*150-V))
