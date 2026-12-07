# Begriffe: Material, Prozess, Datensatz, Netz, Weg, Szenario

Diese Seite erklärt, wie das Stoffstrommodell aufgebaut ist. Die Begriffe stehen von klein nach groß.

## Material

Ein Stoff, der irgendwo entsteht oder verbraucht wird, zum Beispiel Röststroh, Schäben, Langfaser, Wasser oder Strom.
Ein Material hat für sich keine Richtung. Ob es Input oder Output ist, entscheidet erst der Prozess.

Datei: `data/db/materialien.csv`

## Prozess

Ein einzelner Arbeitsschritt, der Materialien umwandelt.
Ein Prozess hat ein Bezugsmaterial (Haupt-Input) und beschreibt, was aus 1 t davon wird.
Beispiel Tauröste: 1 t Stängel im Schwad ergibt Röststroh und Röstverlust.
Ein Prozess ist wie eine Maschine oder ein Rezept. Er weiß nicht, was vor oder nach ihm kommt.

Datei: `data/db/prozesse.csv`

## Datensatz

Eine konkrete Zahlenvariante eines Prozesses aus einer Quelle, mit Angabe des Reifegrads (Industrie, Pilot, Versuch, Labor, unbekannt, Annahme).
Beispiel Tauröste: WUR-Satz 0,90 / 0,10 (Industrie), Bleuze-Satz 0,82 / 0,18 (Labor).
Der Prozess ist derselbe, nur die Zahlen und ihre Herkunft unterscheiden sich.

Ein Datensatz hat einen Typ:

- `masse`: Outputs je 1 t Input, zusammen 1
- `energie`: Strom oder Wärme je 1 t Input
- `diesel`: Kraftstoff je 1 ha
- `hilfsstoff`: Wasser, Lauge oder Enzym je 1 t Input

Dateien: `data/db/datensaetze.csv` (Kopf des Satzes), `data/db/fluesse.csv` (die Zahlen, eine Zeile je Input oder Output), `data/db/quellen.csv`

## Netz

Alle Prozesse zusammen, verbunden über gleiche Materialien.
Hat ein Prozess Röststroh als Output und braucht ein anderer Röststroh als Input, hängen beide zusammen.
So entsteht ein Netz mit vielen Verzweigungen. Es ergibt sich automatisch aus den Daten, niemand muss es zeichnen.
Deshalb gilt: **Gleiches heißt gleich, aber nur, wenn es in dieselben Folgeprozesse gehen kann.**

## Weg

Eine ausgewählte Route durch dieses Netz, vom Feld bis zu einem Halbzeug.
Wie bei einer Landkarte: Prozesse sind Straßenabschnitte, Materialien sind Orte.
Das Netz ist die ganze Karte, ein Weg ist eine bestimmte Route darauf. Er folgt dem Hauptprodukt Schritt für Schritt.

```
Netz (Ausschnitt):

                                                       ┌─ Flachslinie ──────────────────────▶ Langfaser     (Weg A)
Bestand ─ Mahd parallel ─ Wenden ─ Tauröste ─ Pressen ─ Abrollen ┤
                                                       └─ Brechen ─ Schwingen ─ Hecheln ─────▶ Langfaser

Bestand ─ Mahd wirr ─ Tauröste ─ Pressen ─ Auflösen ─┬─ Gesamtfaserlinie ──────────────────▶ Gesamtfaser   (Weg B)
                                                      └─ Faseröffner ─ Cottonisierung ──────▶ Cottonfaser
```

Wichtig:

- **Verschiedene Wege teilen sich Prozesse.** Die Tauröste kommt in mehreren Wegen vor und rechnet überall mit denselben Daten.
- **Nebenprodukte verlassen den Weg.** Schäben, Werg und Staub fallen unterwegs an. Sie können in einen anderen Weg einsteigen, zum Beispiel Schäben in die Schäbenreinigung, oder bleiben Endprodukt.

Datei: `data/db/wege.csv` (eine Zeile je Schritt: Weg, Nummer, Prozess, Hauptoutput)

## Szenario (folgt)

Legt fest, wie viele Hektar mit welchem Ertrag in welchen Weg gehen, welche Datensätze gelten (zum Beispiel „Industrie zuerst“) und wie sich das über die Jahre verändert, etwa bei Flächen, Erträgen und Werkskapazitäten.
Szenarien sind die Ebene, die später in AnyLogic verglichen wird.

Geplante Dateien: `data/struktur/` (Werke, Flächen), `data/szenarien/` (Zeitreihen, Regeln)
