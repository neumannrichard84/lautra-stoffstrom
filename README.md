# lautra-stoffstrom

Stoffstrommodell fuer Naturfasern in der Lausitz (Projekt LauTra, HSZG, FKZ 031B1708B).
Vom Bestand auf dem Feld ueber Halbzeuge bis zu Endprodukten, spaeter dynamisch in AnyLogic.

## Aufbau

| Ordner | Inhalt |
|---|---|
| `data/db/` | Prozessdatenbank im Long-Format (siehe `data/db/LIESMICH.md`) |
| `docs/` | Erklaerungen, Start: [Begriffe](docs/begriffe.md) |

Weitere Ordner folgen schrittweise: `src/` (Python-Rechner), `tests/`, `data/struktur/`,
`data/szenarien/`, `anylogic/`, `gis/`, `docs/`.

## Datenformat

CSV mit `;` als Trenner, Dezimalkomma, nur ASCII (keine Umlaute, kein ss-Zeichen).
Oeffnet direkt in Excel mit deutschen Einstellungen.

## Stand

- v0.1: Hanf, Feld bis Halbzeug (31 Prozesse, 93 Datensaetze)