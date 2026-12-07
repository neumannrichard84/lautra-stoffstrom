# hanf_db – Hanf-Prozessdaten im Long-Format

Stand: 07.12.2026. Ursprung: Sheet „Hanf Prozesstabelle Feld bis Halbzeug“, Revision 17. Das Sheet ist verworfen, gepflegt werden nur noch diese CSV-Dateien.
Änderungen seitdem: neuer Prozess `Schwinglinie` (Brechen + Schwingen, ohne Hecheln), Memento aus `Flachslinie_gesamt` dorthin verschoben, Weg A2 ergänzt.
Alle CSV-Dateien: Trenner `;`, Dezimalkomma, nur ASCII, Zeilenende CRLF. Sie lassen sich in Excel mit deutschen Einstellungen direkt öffnen.

## Dateien und Verknüpfung

```
quellen.csv  <-- datensaetze.csv --> prozesse.csv
                      |
                      v
                 fluesse.csv --> materialien.csv
```

| Datei | Ein Eintrag ist … | Schlüssel |
|---|---|---|
| `materialien.csv` | ein Stoff oder Energieträger, ohne Richtung | `material_id` |
| `prozesse.csv` | ein Verarbeitungsschritt mit seinem Bezugsmaterial | `prozess_id` |
| `quellen.csv` | eine Literaturquelle | `quelle_id` |
| `datensaetze.csv` | ein in sich stimmiger Wertesatz für einen Prozess aus einer Quelle | `satz_id` → `prozess_id`, `quelle_id` |
| `fluesse.csv` | ein Input oder Output eines Datensatzes | `satz_id` + `material_id` |
| `wege.csv` | ein Schritt einer Prozesskette | `weg_id` + `schritt` |

Prozesse hängen über gleiche `material_id` zusammen: Was bei einem Prozess Output ist, kann bei einem anderen Input sein.

## Regeln

1. Jeder Datensatz hat genau eine Input-Zeile mit `berechnung = Bezug` und `wert = 1`. Bei `masse`, `energie` und `hilfsstoff` ist das das Bezugsmaterial des Prozesses (1 t TM). Bei `diesel` ist es `Flaeche` (1 ha).
2. Alle anderen Werte gelten je 1 Bezugseinheit. Die Einheit steht in der Spalte `einheit`: `t/t`, `kWh/t`, `m3/t` oder `l/ha`.
3. Bei Massen-Sätzen ergeben die Outputs zusammen 1, mit einer Toleranz von 0,01. Was eine Quelle keinem Produkt zuordnet, steht als `nicht_zugeordnet`. Normiert wurde nichts.
4. Spannen stehen in `wert_min` und `wert_max`. `wert` ist dann die Mitte. Leer heißt: Die Quelle nennt einen Einzelwert.
5. `berechnung` ist leer, wenn der Wert so in der Quelle steht. Sonst steht dort der Rechenweg.
6. `satz_typ`: `masse`, `energie`, `diesel` oder `hilfsstoff`. Ein Modell kombiniert je Prozess einen Massen-Satz mit passenden Energie-, Diesel- und Hilfsstoff-Sätzen.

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

`Maehen_Haeckseln`, `Standroeste_Ueberwintern`, `Fruehjahrsernte`, `Osmotisches_Degumming`, `Brecherlinie`, `Faserreinigung` und `Feldhaecksler_Trennung` haben keinen Massen-Satz. Die Werte im Sheet reichen dafür nicht, oder sie lassen sich nicht eindeutig einem Output zuordnen. Bei `Standroeste_Ueberwintern` und `Fruehjahrsernte` sind die Stängelverluste nach Ivanovs 2014/2015 Ernteverluste und kein Röstverlust. Sie stehen deshalb nur in `prozesse.hinweis_aus_sheet`.

## Prüfung

Beim Erstellen wurde geprüft:
- ASCII und einheitliche Spaltenzahl
- alle Verknüpfungen
- eindeutige IDs
- genau einen Bezug je Satz
- Massenbilanzen
- min ≤ wert ≤ max
- beim ersten Aufbau: jeden unveränderten Wert gegen den Text des Sheets (123 Werte)
- jeden einfachen Rechenweg durch Nachrechnen (jetzt 68 Rechnungen)
- alle Wege: Prozesse vorhanden, Schritte lückenlos, Output passt zum nächsten Input

Ergebnis beim Erstellen: 0 Fehler.
