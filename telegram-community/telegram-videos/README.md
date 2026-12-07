# Telegram-Erklärvideos (Apple-Look)

Fünf kurze Videos, die **nur die Telegram-Gruppe erklären**, ohne Story und ohne Werbung. Für Social Media gibt es eigene Videos (siehe `../tiktok/`).

| Teil | Datei | Länge | Inhalt |
|---|---|---|---|
| 1 | `1-willkommen` | 50 s | Kanal, Community, Bot, Versprechen, erste drei Schritte |
| 2 | `2-signale` | 57 s | Signal Zeile für Zeile, Pips & R, Updates, „keine Garantie“ |
| 3 | `3-risiko` | 44 s | Vier goldene Regeln, 40-%-Rechenbeispiel, Lot-Rechner |
| 4 | `4-ablauf` | 45 s | Tagesablauf (Briefing, Signale 9–18 Uhr, Alarm 8–21 Uhr, Recap) und Woche |
| 5 | `5-community` | 50 s | Beitritt, vier Themen, Umfrage & Challenge, Regeln, Sicherheit |

**Wo sie liegen:** Teil 1 ist im Kanal angepinnt. Alle fünf Teile stehen in der Community unter 📌 *Start hier*, und der Start-hier-Beitrag hat einen Button dorthin.

## Ändern und neu rendern

```bash
python3 videos.py                 # Texte/Szenen → json/
python3 render.py [ziel] [id …]   # Bilder (Playwright, 4 Prozesse) + Musik + ffmpeg → ziel/<id>.mp4
```

- `apple.html` ist die Vorlage: schwarz, Inter-Schrift, iOS-Icon-Kacheln, iPhone mit Telegram-Ansichten (`SCREENS`). Szenentypen: `hero`, `bento`, `list`, `steps`, `timeline`, `stat`, `phone` (mit `focus` zum Hervorheben einzelner Zeilen) und `end`.
- Die Musik ist komplett synthetisch (ruhiges Pad, Arpeggio, weicher Puls), also ohne fremde Samples und ohne Lizenzfragen.
- Wenn sich im Bot etwas ändert (Zeiten, Themen, Regeln), müssen die Texte in `videos.py` und die Ansichten in `apple.html` angepasst und die Videos neu gerendert werden.
