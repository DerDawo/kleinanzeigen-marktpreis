# kleinanzeigen-marktpreis

Kleines Kommandozeilen-Tool: Es sucht auf kleinanzeigen.de nach einem Artikel, sortiert Anzeigen aus, die den Preisvergleich verfälschen, und zeigt dir

- den **Marktpreis (Median)** und die üblichen Preisspannen (Quantile 10/25/75/90 %),
- für einen bestimmten Preis das **Perzentil** („62 % der Angebote sind günstiger“),
- eine **Einschätzung**: deutlich unter Markt / unter Markt / marktüblich / über Markt / deutlich über Markt.

Die Daten kommen über das inoffizielle Paket [`kleinanzeigen-api`](https://github.com/monkrel/kleinanzeigen-api). Es nutzt die JSON-API der Android-App und braucht weder Browser noch API-Key.

## Installation

```bash
git clone <repo> && cd kleinanzeigen-marktpreis
pip install -e .            # installiert auch kleinanzeigen-api
```

## Benutzung

```bash
# Wo liegen 450 € für ein iPhone 13 mit 128 GB?
marktpreis "iPhone 13 128GB" --preis 450 -x pro,mini

# Eine konkrete Anzeige einordnen (Preis wird übernommen)
marktpreis "iPhone 13 128GB" --anzeige https://www.kleinanzeigen.de/s-anzeige/.../3012345678-173-3331

# Nur im Umkreis, mit Vergleichsanzeigen
marktpreis "Canyon Endurace" --preis 900 --ort Berlin --radius 50 --treffer 10

# Ohne Internet ausprobieren (synthetische Beispieldaten)
marktpreis "iPhone 13 128GB" -p 450 --aus-datei beispiele/iphone13_synthetisch.json
```

Beispielausgabe (synthetische Daten):

```
Suche "iPhone 13 128GB": 57 Anzeigen gefunden, 40 ausgewertet (aussortiert: 7 Stichwort im Titel, 5 Duplikat, 2 Preis-Ausreißer, ...)

Marktpreis (Median): 440 €
  Übliche Spanne (25–75 %): 392 € – 476 €
  Weite Spanne   (10–90 %): 370 € – 496 €
  55 % der Angebote sind VB – tatsächliche Verkaufspreise liegen meist etwas darunter.

Dein Preis 450 €: Perzentil 56 → 56 % der Angebote sind günstiger (+2 % zum Median)
Einschätzung: MARKTÜBLICH – in der mittleren Hälfte der Angebote, leicht über Median
```

Wichtige Optionen (`marktpreis --help` zeigt alle):

| Option | Wirkung |
|---|---|
| `-x/--ohne pro,max` | weitere Begriffe im Titel ausschließen (z. B. andere Modellvarianten) |
| `--min-preis 100` | serverseitiger Mindestpreis, hilft gegen Zubehör |
| `--kategorie "Handy & Telefon"` | Suche auf eine Kategorie einschränken |
| `--seiten 4` | Anzahl Ergebnisseiten à 50 Anzeigen (= Anzahl Requests) |
| `--nur-privat` | gewerbliche Anbieter ignorieren |
| `--speichern datei.json` / `--aus-datei datei.json` | Suche zwischenspeichern und offline neu auswerten |
| `--json` | maschinenlesbare Ausgabe |

## Weboberfläche (fürs Handy)

```bash
marktpreis-web            # zeigt die Adresse an, z. B. http://192.168.178.23:8000
```

Die Adresse am Handy im selben WLAN öffnen: Suchfeld, optional dein Preis, darunter die Preisübersicht (Median, Spannen, wo dein Preis liegt) und die Top-Anzeigen (günstigste, nah an deinem Preis, teuerste). Suchen werden 10 Minuten zwischengespeichert. Zum Ausprobieren ohne Internet: `marktpreis-web --aus-datei beispiele/iphone13_synthetisch.json`.

### Auf Vercel

Das Repo ist direkt deploybar (`api/index.py` liefert die Seite, `api/pruefen.py` die Auswertung, `requirements.txt` installiert `kleinanzeigen-api`). Zwei Haken: Die Seite ist dann öffentlich erreichbar (am besten Vercel Deployment Protection einschalten), und Kleinanzeigen kann Anfragen aus Rechenzentren blockieren. Ob es von Vercel aus funktioniert, zeigt erst ein Test.

## Wie gefiltert wird

1. **Ohne Preis / zu verschenken** fliegt raus.
2. **Stichwörter im Titel**: defekt, Bastler, Ersatzteil, Suche, Tausch, „Hülle für“, Panzerglas, Leerkarton … (nur im Titel, weil Beschreibungen oft „nicht defekt“ enthalten). Abschalten mit `--keine-standardfilter`.
3. **Relevanz**: Alle Wörter des Suchbegriffs müssen im Titel stehen (Leerzeichen egal, „128GB“ = „128 GB“). Varianten wie „Pro“ passen trotzdem und werden mit `-x pro` ausgeschlossen.
4. **Duplikate** (gleicher Titel und Preis) zählen einmal.
5. **Preis-Ausreißer**: Tukey-Zäune (1,5 × IQR) auf logarithmierten Preisen. So fliegen Zubehör für 15 € und Fantasiepreise raus, normale Streuung bleibt.

## Grenzen

- Es sind **Angebotspreise**, keine Verkaufspreise. Gerade bei VB wird meist darunter verkauft.
- Zustand, Speicher, Zubehör usw. werden nur über den Suchbegriff berücksichtigt. Je genauer die Suche, desto besser die Einschätzung.
- Unter ~10 Vergleichsangeboten sind die Quantile wackelig (das Tool warnt dann).

## Rechtliches

Kleinanzeigen verbietet in den Nutzungsbedingungen automatisierten Zugriff. Die genutzte API ist inoffiziell und kann sich jederzeit ändern. Nutze das Tool nur privat und sparsam: Das Paket begrenzt auf ca. 1 Request pro 1,5 s, eine Abfrage mit `--seiten 4` macht 4 Requests. Mit `--speichern`/`--aus-datei` kannst du Ergebnisse wiederverwenden statt neu abzufragen.
