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
