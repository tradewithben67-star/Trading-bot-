# „Vom Entry zum Ziel“ – Spot für den Telegram-Kanal

Ein 21-Sekunden-Spot, **komplett in Code gebaut** (keine KI-Videogenerierung). 60 fps, eine durchgehende Einstellung ohne harte Schnitte. Es gibt zwei Fassungen: 9:16 (1080×1920) für Telegram und Handy, und 16:9 (1920×1080) als echte Neuaufteilung, nicht als Ausschnitt. In 16:9 ist das Handy kleiner, die Schrift steht links und der Chart ist breiter.

## Idee

Das Logo bringt seine Idee schon mit: Die goldene Kerzen-Linie steigt durch „GTB“. **Eine einzige goldene Lichtlinie übernimmt jede Aufgabe:**
1. Sie schlägt in die Logo-Kurve ein.
2. Sie wird zum Live-Chart im Kanal.
3. Sie zieht die Entry-Linie.
4. Sie läuft live bis zum Ziel.
5. Sie umrundet den Recap und unterstreicht den Verlust.
6. Sie läuft unter „Vom Entry zum Ziel“.
7. Auf den letzten Schlag rastet sie wieder in die Logo-Kurve ein.

## Look

- Fast schwarze Bühne (#070707) mit einem warmen Bernstein-Schein, der wandert und atmet. In der Ecke liegt ein schwacher Tinten-Blauton, dazu feine Körnung.
- Es gibt **eine Akzentfarbe**: Gold (die Linie und höchstens ein Wort pro Zeile).
- Telegram (iOS, dunkel) ist nach Augenmaß nachgebaut.
- Die Schrift ist Inter Bold/ExtraBold mit enger Laufweite.
- Bewegungsunschärfe (180°-Verschluss, 4 Teilbilder pro Frame), Glow auf hellen Stellen.
- Die Kamera driftet immer und bewegt sich mit langen Eases.

## Ablauf (Sekunden, 60 fps)

| | Sekunden | Was passiert |
|---|---|---|
| S1 | 0,00–1,60 | **Der Einschlag.** Schon Frame 0 bewegt sich: Die Linie rast als Lichtstreifen aus der Tiefe heran und schlägt bei **0,17** in die Kerzen-Kurve des Logos ein. Dazu gibt es Wackler, Splitter und einen Sub-Schlag. Das Licht läuft a→z und deckt das Logo auf (0,23–0,67). Danach ruht das Logo. |
| S2 | 1,60–4,80 | **Der Chart.** Das Logo steigt weg, und eine Licht-Kopie löst sich. Ein iPhone steigt auf und landet auf dem Beat (**2,40**). Die Linie wird zum Live-Chart im Kanal, mit Kurs-Etikett. Die Kamera schiebt sich langsam heran. Text: *Gold **bewegt** sich.* |
| S3 | 4,80–7,20 | **Der Plan.** Das Licht zieht die Entry-Linie (4,80–5,30), dann erscheinen Stop und Ziel. Das Signal tippt sich selbst (5,00–6,00, ein Tick pro Zeichen). Bei **6,03** geht es raus: Pop und Erfolgston. Danach fliegt die Kamera durch den Bildschirm. Text: *Ein **Plan**. Vor jedem Trade.* |
| S4 | 7,20–10,00 | **Live.** Auf den Drop (**7,20**) schwenkt die Kamera in die 3/4-Ansicht. Die Linie läuft im Raum vom Entry zu TP1 (**8,60**, Karte, der Stop rückt auf Entry) und zu TP2 (**9,60**). Das Chart ist als „Beispiel“ markiert. Am Ende taucht das Bild ins Unscharfe. Text: ***Live** begleitet.* |
| S5 | 10,00–13,30 | **Ehrlich.** Das Licht umrundet den Tages-Recap einmal, landet unter der Verlust-Zeile und kühlt zu ruhiger Tinte ab (10,83). Um **12,00** kommt eine iOS-Benachrichtigung „Tages-Recap“. Text: ***Ehrlich**. Auch die Verluste.* |
| S6 | 13,30–16,50 | **Vom Entry zum Ziel.** *„Alles, was du brauchst.“*: Die Buchstaben sind zuerst mit Kerzen gefüllt und werden dann weiß, „brauchst“ in Gold. Der Text formt sich neu zu *„Vom Entry zum Ziel.“*. Die Linie läuft von unter „Entry“ bis unter „Ziel“ und endet mit einem Haken nach oben wie im Logo (15,20–16,00). |
| S7 | 16,50–19,20 | **Der Held.** Ein kurzer Atemzug, die Musik setzt aus. Auf den Schlag (**16,80**) rastet die Linie in die Logo-Kurve ein, und das Logo deckt sich a→z auf. Licht wandert darunter durch, Wortmarke „GoldTraderBen“. Danach wird das Logo unscharf, und das Licht schrumpft zu einem Punkt. |
| S8 | 19,20–21,20 | **Endkarte.** Der Punkt, „GoldTraderBen“, „Signale & News · kostenlos auf Telegram“, @GoldTraderBenBot. Klein darunter: „Meinung, keine Anlageberatung. Trading birgt hohe Verlustrisiken.“ |

## Sprecher (vorbereitet)

Eine warme, freundliche Sprecherin in natürlichem Tempo. Jede Zeile beginnt an ihrem eigenen Startpunkt. Die Dateien gehören nach `vo/01.wav` bis `vo/08.wav`, `make.py` setzt sie ein und senkt die Musik darunter um mindestens 12 dB ab.

| Start | Text |
|---|---|
| 0,50 | Gold bewegt sich. Jeden Tag. |
| 2,67 | Die Frage ist nur: Hast du einen Plan? |
| 5,40 | Entry, Stop, Ziel – vor jedem Trade. |
| 7,40 | Und dann: live begleitet. |
| 10,20 | Ehrlich. Auch wenn es mal nicht klappt. |
| 13,50 | Alles, was du brauchst – |
| 15,10 | vom Entry zum Ziel. |
| 17,50 | GoldTraderBen. |

## Musik und Sound

- **Musik:** Eigene Komposition in Code. Warm, optimistisch und modern, 100 BPM (ein Takt = 2,4 s), F-Dur.
  - Ab Frame 0 laufen Filz-Piano, Plucks, ein weicher Sub und ein Pad.
  - Ab dem Drop (7,20) kommen Kick, Claps und Hi-Hats dazu.
  - Bei 12,00 hebt sich die Musik (Lift).
  - Vor dem Helden gibt es eine Atempause, in der nur ein rückwärts laufender Schwell zu hören ist.
  - Bei 16,80 kommen ein voller warmer Akkord und ein tiefer Schlag, die unter der Endkarte ausklingen.
- **Sound:** Rund 150 synthetische Cues, jede sichtbare Bewegung hat einen Klang.
  - Einschlag, Splitter, ein Tick pro getipptem Zeichen, Kurs-Ticks, Wischer, Klick beim Senden mit Erfolgston.
  - Flug, Drop, Töne bei TP1/TP2, Benachrichtigung, Pfeil-Lauf.
  - Innerhalb von 60 ms um 16,80 gibt es nichts außer dem Helden-Schlag. Die Cue-Liste mit Zeiten steht in `out/cues.json`.
- **Mix:** Master −14 LUFS / −1,25 dBTP (zwei Durchgänge mit loudnorm). Mit Sprecher liegt diese bei etwa −16 LUFS, die Musik darunter mindestens 12 dB leiser.

## Marke

- Das offizielle Logo (`assets/goldtraderben/GoldTraderBen-Profilbild.png`) wird **nur bewegt, skaliert, ausgeblendet oder maskiert**. Es wird nie nachgezeichnet oder umgefärbt, und im Ruhezustand liegt nichts darüber.
- Die Lichtlinie ist eine eigene Zeichnung entlang der Kerzen-Kurve.
- Alle Kurse, Zeiten und Ergebnisse im Spot sind Beispiele. Der Live-Chart ist so beschriftet, und der Recap zeigt bewusst auch einen Verlust.

## Ablauf der Produktion

1. Marke, Kanal-Oberfläche und Logo-Kurve vermessen.
2. Brief mit Zeiten auf den Frame genau (diese Datei).
3. Bauen in parallelen Teilen: Licht, Logo, Schrift, Handy, Chart, Recap, Sound. Alle Teile zeichnen die Linie über **eine** gemeinsame Funktion (`light()`), alle Bewegungen laufen über **eine** Projektion (`proj()`).
4. Vorschau-Einzelbilder, Kontaktabzug und Prüfung Bild für Bild, dann eine Korrekturrunde.
5. Finale Fassungen in 9:16 und 16:9.

```bash
python3 make.py [ziel] [v|h]   # Bilder → Nachbearbeitung → Ton → MP4
```
