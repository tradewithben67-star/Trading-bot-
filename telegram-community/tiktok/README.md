# GoldTraderBen – TikTok-Videos

Erzeugt animierte Hochkant-Videos (1080×1920, MP4) im Dialog-Format:
**Max** (Einsteiger) und **Goldi** (Goldbarren-Mentor auf Münzstapel), Untertitel Wort für Wort, Info-Karten, Call-to-Action am Ende.

```
scripts/          Skripte (ein JSON pro Video)
render.html       Animation (Figuren, Karten, Untertitel, Hintergrund)
frames.js         rendert jedes Bild mit Playwright
make.py           Stimmen (piper), Timing, Bilder → MP4 (ffmpeg)
```

**Video bauen:**
```
PIPER=/pfad/zu/piper VOICES=/pfad/zu/stimmen python3 make.py scripts/01-600-euro.json out/01-600-euro.mp4
```

Stimmen (piper, deutsch): `de_DE-thorsten_emotional-medium` (Max) und `de_DE-karlsson-low` (Goldi), natürlich erzeugt, dann per atempo beschleunigt (Tonhöhe bleibt) und klanglich gesäubert.

**Skript-Format:** `beats` = Liste von Sätzen mit `who` (max/goldi), `emo` (cry, worried, skeptic, excited, calm, smile, serious), `text`, `hl` (hervorgehobene Wörter) und optional `card` (`big`, `step`, `calc`, `cta`).

## Mit ElevenLabs-Stimmen (empfohlen)

1. In ElevenLabs den Dialog mit zwei Sprechern erzeugen (Max und Goldi, Text aus dem Skript) und als MP3 laden.
2. Video bauen – die Spracherkennung ordnet jedes Wort automatisch zu:
```
ASR_PY=/pfad/zu/python-mit-faster-whisper python3 make.py scripts/01-600-euro.json out/01.mp4 --audio elevenlabs.mp3
```
Der Mund der Figuren bewegt sich nur, während ein Wort gesprochen wird.

## Werbevideo (Keynote-Stil)

`promo.html` – 30 Sekunden, ohne Ton: „Gold. Neu gedacht.“ → Handy zeigt Signale, Briefing, Alarm, Rechner → „Transparent.“ → Logo + „Kostenlos beitreten“.
```
echo '{"duration": 30}' > tl.json
node frames.js promo.html tl.json frames 30
ffmpeg -framerate 30 -i frames/%05d.jpg -c:v libx264 -crf 17 -pix_fmt yuv420p promo.mp4
```

**Soundeffekte:** `sfx.py` erzeugt alle Geräusche synthetisch (Whooshes, Pops, Glocken, Ticks, Riser, Impact, Klangteppich) passend zu den Zeitpunkten in promo.html:
```
python3 sfx.py sfx.wav   # braucht numpy
ffmpeg -i promo.mp4 -i sfx.wav -map 0:v -map 1:a -c:v copy -af loudnorm=I=-14:TP=-1 -c:a aac promo-sound.mp4
```

## Launch-Kampagne (März → 8. April 2027)

`spot.html` ist die Vorlage für die Spots im **Comic-Look**, also in derselben Welt wie der Cartoon „Bens Geschichte“.

**Aussehen:**
- Comic-Schrift mit Kontur
- Ben und andere Figuren aus `cartoon/toon.js` (die Bibliothek teilen sich Spots und Cartoon)
- Gold-Wischer beim Folienwechsel
- Kamera-Schläge mit Speedlines
- Comic-Raster, Lichtlecks und Filmkorn

**Folientypen:** Text, Countdown, Handy-Szene, Chart, Statistik, Kapitel, Liste und Logo-Ende.
Neu ist `trade`: ein animierter Chart, der zeigt, wie ein Signal abläuft (Entry-Zone → Einstieg → Stop schützt → TP1 + Stop auf Entry → TP2).

**Illustrationen:** Jede Textfolie kann mit `"art": "<name>"` eine Zeichnung bekommen. Die Zeichnung reagiert auf die Stimme, zum Beispiel stürzt der Chart genau bei „gescheitert“ ab. Verfügbare Namen:
`tried` · `crash` · `mistakes` · `crowd` · `glow` · `calendar` · `rules` · `promise` · `stats` · `together` · `birthday` · `speed` · `think` · `weight` · `coins` · `never` · `talk` · `vote` · `back` · `stay` · `live` · `oldnew` · `tally`

Statistik-, Countdown-, Kapitel- und Logo-Folien bekommen ihre Zeichnung automatisch. Listen mit höchstens 5 Punkten auch: dort zeigt Ben auf die Liste.

Nicht gesprochene Textfolien können mit `"step": 1.0` langsamer Zeile für Zeile erscheinen.

Jeder Spot ist eine JSON-Datei in `spots/` (erzeugt von `spots/generate.py`). Bauen inkl. Soundeffekten:
```
python3 make_spot.py spots/01-teaser.json out/01-teaser.mp4
```

| Datei | Inhalt | Posten |
|---|---|---|
| 01-teaser | „Etwas Neues kommt. … 8. April.“ | Anfang März |
| 02-road-to-8-april | Geburtstag, Start mit 600 €, jeder Trade öffentlich | Anfang März |
| 03–06 feature-* | Signale, Live-Alarm, Lot-Rechner, Challenges | März |
| 07–11 countdown-* | Noch 30 / 14 / 7 / 3 / 1 Tag(e) | 9.3. · 25.3. · 1.4. · 5.4. · 7.4. |
| 13-launch-heute | „Heute. Es geht los.“ | 8. April |

## Erklärvideo „Alles erklärt“ (ca. 3½ Min.)

`spots/explainer.py` erzeugt `spots/20-erklaervideo.json`: 12 Kapitel (Aufbau, Beitreten, Signale lesen, Updates, Risiko-Regeln,
Lot-Rechner, Gold-Briefing, Live-Alarm, Recaps & Statistik, Challenges, Community-Regeln, Road to …) plus Risikohinweis und Abschluss.
Neue Folientypen in spot.html: `chapter`, `bullets`; neue Handy-Bildschirme: `topics`, `join`, `updates`, `recap`.
```
python3 spots/explainer.py && python3 make_spot.py spots/20-erklaervideo.json out/erklaervideo.mp4
```
