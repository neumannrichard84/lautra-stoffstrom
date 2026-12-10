# hanf_db – Hanf-Prozessdaten im Long-Format

Stand: 08.12.2026. Ursprung: Sheet „Hanf Prozesstabelle Feld bis Halbzeug“, Revision 17. Das Sheet ist verworfen, gepflegt werden nur noch diese CSV-Dateien.
Änderungen seitdem:
- neuer Prozess `Schwinglinie` (Brechen + Schwingen, ohne Hecheln), Memento aus `Flachslinie_gesamt` dorthin verschoben, Weg A2 ergänzt
- 09.12.2026: neuer Prozess `Anbau_vor_Ernte` (Bezug 1 ha) mit Diesel-, Energie- und Kostensätzen je Kultur aus KTBL; neue Spalte `kultur` in `datensaetze.csv`; neuer Satztyp `kosten` mit Werten in `kosten.csv`; neues Material `Diesel_Energie`
- 09.12.2026: neue Tabelle `anbau.csv` (Ertrags- und Bestandeswerte je Fläche, erste Quelle: LfULG-Versuch Pommritz 2023–2024)
- 08.12.2026: Winterstand in zwei Prozesse geteilt (`Winterstand`, `Fruehjahrsernte_Winterstand`); neue Tabellen `ballen.csv`, `fahrzeuge.csv`, `preise.csv`, `ausschluesse.csv`; `quellen.csv` hat eine Spalte `url`
Alle CSV-Dateien: Trenner `;`, Dezimalkomma, nur ASCII, Zeilenende CRLF. Sie lassen sich in Excel mit deutschen Einstellungen direkt öffnen.

## Dateien und Verknüpfung

```
quellen.csv  <-- datensaetze.csv --> prozesse.csv <-- wege.csv
     ^                |                     ^
     |                v                     |
     |           fluesse.csv --> materialien.csv     ausschluesse.csv
     |                                ^
     +-- ballen.csv, fahrzeuge.csv, preise.csv, anbau.csv (material_id optional)
```

| Datei | Ein Eintrag ist … | Schlüssel |
|---|---|---|
| `materialien.csv` | ein Stoff oder Energieträger, ohne Richtung | `material_id` |
| `prozesse.csv` | ein Verarbeitungsschritt mit seinem Bezugsmaterial | `prozess_id` |
| `quellen.csv` | eine Literaturquelle | `quelle_id` |
| `datensaetze.csv` | ein in sich stimmiger Wertesatz für einen Prozess aus einer Quelle | `satz_id` → `prozess_id`, `quelle_id` |
| `fluesse.csv` | ein Input oder Output eines Datensatzes | `satz_id` + `material_id` |
| `wege.csv` | ein Schritt einer Prozesskette | `weg_id` + `schritt` |
| `ausschluesse.csv` | ein Prozesspaar, das nicht in derselben Kette vorkommen darf | `regel_id` |
| `ballen.csv` | ein Wert zu einem Ballentyp (Masse, Dichte, Feuchte) aus einer Quelle | `eintrag_id` |
| `fahrzeuge.csv` | ein Wert zu einem Fahrzeug oder einer Logistikvariante (Zuladung, Diesel, Kosten) | `eintrag_id` |
| `preise.csv` | ein Preis für ein Produkt aus einer Quelle | `eintrag_id` |
| `kosten.csv` | eine Kostenart eines Kostensatzes (€/ha bzw. AKh/ha) | `satz_id` + `kostenart` |
| `anbau.csv` | ein Anbauwert (Ertrag je ha, Faser- oder Schäbenanteil) aus einer Quelle | `eintrag_id` |

Prozesse hängen über gleiche `material_id` zusammen: Was bei einem Prozess Output ist, kann bei einem anderen Input sein.

## Regeln

1. Jeder Datensatz hat genau eine Input-Zeile mit `berechnung = Bezug` und `wert = 1`. Bei `masse`, `energie` und `hilfsstoff` ist das das Bezugsmaterial des Prozesses (1 t TM). Bei `diesel` ist es `Flaeche` (1 ha).
2. Alle anderen Werte gelten je 1 Bezugseinheit. Die Einheit steht in der Spalte `einheit`: `t/t`, `kWh/t`, `m3/t` oder `l/ha`.
3. Bei Massen-Sätzen ergeben die Outputs zusammen 1, mit einer Toleranz von 0,01. Was eine Quelle keinem Produkt zuordnet, steht als `nicht_zugeordnet`. Normiert wurde nichts.
4. Spannen stehen in `wert_min` und `wert_max`. `wert` ist dann die Mitte. Leer heißt: Die Quelle nennt einen Einzelwert.
5. `berechnung` ist leer, wenn der Wert so in der Quelle steht. Sonst steht dort der Rechenweg.
6. `satz_typ`: `masse`, `energie`, `diesel`, `hilfsstoff` oder `kosten`. Ein Modell kombiniert je Prozess einen Massen-Satz mit passenden Energie-, Diesel- und Hilfsstoff-Sätzen.

## Anbau vor der Ernte (09.12.2026)

`Anbau_vor_Ernte` fasst alle Feldarbeiten vor der Ernte zusammen: Bodenbearbeitung, Saat, Düngung, Pflanzenschutz, Pflege, Bodenproben, dazu Stoppelbearbeitung und Kalkung des Anbaujahres. Ernte, Abtransport und Lagerung gehören nicht dazu. Bezug ist **1 ha** (`Flaeche`).

Je KTBL-Verfahren gibt es drei Sätze, die Spalte `kultur` sagt, für welche Kultur sie gelten:

| Satz | Typ | Inhalt |
|---|---|---|
| `AVE_<id>_D` | `diesel` | Diesel l/ha, Summe der Arbeitsgänge |
| `AVE_<id>_E` | `energie` | direkter Energieaufwand MJ/ha = Diesel × 36,166 MJ/l (0,845 kg/l × 42,8 MJ/kg, EBeV 2030 Anl. 2) |
| `AVE_<id>_K` | `kosten` | Zeilen in `kosten.csv`: AKh, Direktkosten (Saatgut, Dünger, Pflanzenschutz, Sonstige, Zins), Maschinen variabel/fix, Dienstleistung, Zins, Lohn, Summen |

Kosten nach KTBL-Methode: Maschinen variabel = Reparaturen + Betriebsstoffe; fix = Abschreibung + Zins + Sonstiges; Lohn = AKh × 26 €; Zins = 0,75 % (3 %, 3 Monate). Gesamtkosten = Direktkosten + Arbeitserledigungskosten. Die Prüfung rechnet die Summen nach.

Quelle: KTBL-Leistungs-Kostenrechnung, integriert, 20 ha, 120 kW, 2 km, je Kultur „mittel, leichter Boden“ und „mittel, mittlerer Boden“ (`KTBL_LKR26`). Die Rohdaten je Arbeitsgang mit Phase (anbau, ernte, lager) liegen in `ktbl_arbeitsgaenge_phasen.csv`, die Summen je Phase in `anbau_phasen_ktbl.csv` (Ordner Ökonomie). Hanf (`HANF01`): Arbeitsgänge der Sommergerste als Proxy, Direktkosten hanfspezifisch.

## Winterstand (08.12.2026)

Der Weg über den Winter hat jetzt zwei Verluste, die nacheinander wirken:

| Prozess | Bezug | Sätze |
|---|---|---|
| `Winterstand` | 1 t Herbstbestand (`Bestand_Winter`) | `WST_PRA11B`: 31,25 % `Winterverlust` (Prade et al. 2011: 14,4 → 9,9 t TM/ha) |
| `Fruehjahrsernte_Winterstand` | 1 t Frühjahrsbestand (`Bestand_Fruehjahr`) | `FWS_SWE_FRU`: 34 % `Ernteverlust_Fruehjahr` (Feldversuch, V); `FWS_PRA11`: 25 % (Annahme, A) |

Gesamtverlust: 1 − (1 − 0,3125) × (1 − 0,34) = 54,6 %, mit der Annahme 25 % sind es 48,4 %.
`Fruehjahrsernte_nach_Herbstdrusch` (Ivanovs 2015) trennt beide Verluste nicht. Dort heißt der Output `Verlust_Winter_Ernte`.

Winterhanf und Frühjahrsstroh gehen nicht in die Langfaserkette. Das steht als Regel in `ausschluesse.csv`, die Prüfung meldet einen Fehler, wenn ein Weg dagegen verstößt. Hanffaser Uckermark nimmt Frühjahrsstroh nicht an. Welche Abnehmer es gibt, legen die Prozessketten fest.

## Ballen, Fahrzeuge, Preise, Anbau

Alle vier Tabellen haben dieselben Spalten. Eine Zeile ist ein Wert aus einer Quelle:
`objekt` (Ballentyp, Fahrzeug oder Produkt), `groesse` (zum Beispiel `Masse`, `Diesel_beladen`, `Preis`), `wert`, `wert_min`, `wert_max`, `einheit`, `bezug`, `bedingung`, `proxy_kultur`, `land`, `jahr`, `datenart`, `quelle_id`, `fundstelle`, `berechnung`, `hinweis`.
In `preise.csv` verweist `material_id` auf `materialien.csv`, wenn das Produkt eindeutig zugeordnet werden kann. Sonst bleibt die Spalte leer.

| `datenart` | Bedeutung |
|---|---|
| `Messwert` | gemessen |
| `Praxisangabe` | Angabe eines Betriebs oder Verbands, nicht gemessen |
| `Kalkulationswert` | Annahme oder Planwert in einer Kalkulation oder einem Modell |
| `berechnet` | von uns aus Quellenwerten berechnet, Rechenweg in `berechnung` |

Übernommen aus der ChatGPT-Recherche vom 08.12.2026 (Nutzhanf_Stoffstrommodell_Lausitz_Recherche.pdf). Werte mit „laut Recherche, nicht selbst geprüft“ im Hinweis sind nicht im Original nachgesehen. Werte, die die Recherche nicht gefunden hat, stehen nicht in den Tabellen.

**Anbau (`anbau.csv`):** Erträge stehen in der Einheit der Quelle (z. B. dt/ha TM). `wert` ist dort das Mittel der Quelle, `wert_min`/`wert_max` die Spanne der Sorten, nicht eine Messunsicherheit. Standort, Aussaat, Ernte und Düngung stehen in `bedingung`, die Sorten im `hinweis`. Laborwerte (Faseranteil aus dem Laborflachsbrecher) sind im `hinweis` als Reifegrad L markiert.

**Diesel beim Transport:** MultiHemp D7.3 (S. 30) rechnet 0,4 l/t so: Lkw EURO5 mit 9 t, 6 l/100 km, 60 km **Hin- und Rückfahrt**. Die 6 l/100 km sind eine Annahme ohne Quelle und für einen Lkw sehr niedrig. Hartfuß (DLR 2017) rechnet mit 22,7 l/100 km leer und 29,2 l/100 km beladen. Beide stehen in `fahrzeuge.csv`, keiner ist Standard.

## Reifegrad (`reifegrad`)

| Code | Bedeutung |
|---|---|
| I | Industrie oder Praxis (Branchendaten, Industrielinie, Praxisbetrieb) |
| P | Pilotanlage |
| V | Feldversuch oder Versuchsanlage |
| L | Labor |
| U | unbekannt (Sekundärquelle ohne Angabe zum Maßstab) |
| A | Annahme ohne Quelle |

`proxy_kultur` ist gefüllt, wenn der Wert von einer anderen Kultur übernommen wurde, zum Beispiel `Flachs`.
Vorgeschlagene Auswahlregel: Industrie zuerst (I, P, V, U, L, A), mit Laborwerten als Ausweichwert.

## Energieträger

`Strom` steht nur dort, wo die Quelle Strom nennt. `Energie_unspez` heißt: Die Quelle nennt keinen Energieträger. `Waerme`: Die Art steht im Hinweis des Datensatzes, zum Beispiel Primärenergie aus Erdgas.

## Prozesse ohne Massenbilanz

`Maehen_Haeckseln`, `Herbstdrusch_stehend`, `Osmotisches_Degumming`, `Brecherlinie`, `Faserreinigung` und `Feldhaecksler_Trennung` haben keinen Massen-Satz. Die Werte reichen dafür nicht, oder sie lassen sich nicht eindeutig einem Output zuordnen.

## Prüfung

Beim Erstellen wurde geprüft:
- ASCII und einheitliche Spaltenzahl
- alle Verknüpfungen
- eindeutige IDs
- genau einen Bezug je Satz
- Massenbilanzen
- min ≤ wert ≤ max
- beim ersten Aufbau: jeden unveränderten Wert gegen den Text des Sheets (123 Werte)
- jeden einfachen Rechenweg durch Nachrechnen (jetzt 86 Rechnungen)
- alle Wege: Prozesse vorhanden, Schritte lückenlos, Output passt zum nächsten Input
- kein Weg verstößt gegen `ausschluesse.csv`
- `ballen`, `fahrzeuge`, `preise`, `anbau`: Quelle vorhanden, `datenart` erlaubt, Zahlen lesbar, min ≤ wert ≤ max, Rechenweg bei `berechnet` vorhanden und nachgerechnet

Ergebnis beim Erstellen: 0 Fehler.
