# Telegram-Erklärvideos

Fünf kurze Videos, die **nur die Telegram-Gruppe erklären**, ohne Story und ohne Werbung. Für Social Media gibt es eigene Videos (siehe `../tiktok/`).

| Teil | Datei | Länge | Inhalt |
|---|---|---|---|
| 1 | `1-willkommen` | 54 s | Kanal, Community, Bot, Versprechen, erste drei Schritte |
| 2 | `2-signale` | 60 s | Signal Zeile für Zeile, Pips & R, Updates, „keine Garantie“ |
| 3 | `3-risiko` | 47 s | Vier goldene Regeln, 40-%-Rechenbeispiel, Lot-Rechner |
| 4 | `4-ablauf` | 48 s | Tagesablauf (Briefing, Signale 9–18 Uhr, Alarm 8–21 Uhr, Recap) und Woche |
| 5 | `5-community` | 52 s | Beitritt, vier Themen, Umfrage & Challenge, Regeln, Sicherheit |

**Wo sie liegen:** Teil 1 ist im Kanal angepinnt. Alle fünf Teile stehen in der Community unter 📌 *Start hier*, und der Start-hier-Beitrag hat einen Button dorthin.

## Look

Gleiche Welt wie der Spot „Vom Entry zum Ziel“ (`../spot-linie/`):
- Fast schwarze Bühne mit wanderndem Bernstein-Schein, **eine Akzentfarbe** (Gold), Icon-Kacheln aus dunklem Glas mit goldenen Linien.
- **Eine goldene Lichtlinie führt durch jedes Video:**
  1. Sie schlägt am Anfang in die Kerzen-Kurve des Logos ein.
  2. Sie wird zur Unterstreichung mit Haken unter dem goldenen Wort.
  3. Sie läuft die Zeitleiste hinunter.
  4. Zwischen den Szenen zieht sie als Lichtstreifen quer durchs Bild.
  5. Vor der Endkarte rastet sie auf den Schlag wieder ins Logo ein.
- Die Kamera driftet immer leicht. Das Handy kippt aus der Tiefe nach oben und landet auf dem Schlag.
- 60 fps, Bewegungsunschärfe (2 Teilbilder je Frame), Glow auf hellen Stellen, feine Körnung und Vignette.
- Die Musik ist eine eigene Komposition in Code (100 BPM, F-Dur, wie im Spot). Jede Szene beginnt auf einem Schlag, und jede sichtbare Bewegung hat einen Klang. Master −14 LUFS.

## Ändern und neu rendern

```bash
python3 videos.py               # Texte/Szenen → json/
python3 make.py [ziel] [id …]   # Bilder (Playwright, 4 Prozesse) → Nachbearbeitung → Ton → ziel/<id>.mp4 (+ .cover.jpg, .thumb.jpg)
```

- `film.html` ist die Vorlage. Szenentypen: `hero`, `bento`, `list`, `steps`, `timeline`, `stat`, `phone` (mit `focus` zum Hervorheben einzelner Zeilen) und `end`. Die Telegram-Ansichten stehen in `SCREENS`.
- `make.py` nutzt die Klangbausteine und das Mastering aus `../spot-linie/make.py`. Alles ist synthetisch, also ohne fremde Samples und ohne Lizenzfragen.
- Wenn sich im Bot etwas ändert (Zeiten, Themen, Regeln), müssen die Texte in `videos.py` und die Ansichten in `film.html` angepasst und die Videos neu gerendert werden.
