# Admin-Spickzettel

Alles passiert im privaten Chat mit deinem Bot. Tippe auf **/** im Eingabefeld, dann siehst du alle Befehle.

## 🖥 Control Center (alles auf einen Blick)

Tippe im Bot **/dashboard**. Du bekommst zwei Knöpfe:

- **🖥 Control Center öffnen** – öffnet direkt in Telegram (empfohlen, keine Anmeldung nötig).
- **🌐 Im Browser öffnen** – derselbe Überblick in Safari, z. B. auf dem iPad. Der Link gilt 14 Tage und ist dein persönlicher Schlüssel: **nicht weitergeben**. Neuer Link = einfach wieder /dashboard.

Was drin ist:

| Bereich | Was du siehst | Was du steuern kannst |
|---|---|---|
| Übersicht | Goldpreis + 24-h-Kurve, Volatilität, Mitglieder je Chat (mit +/− 7 Tage), Wachstumskurve, Trefferquote, R, Bot-Status | Tippen auf Anfragen / Laufend springt direkt hin |
| Signale | Live-Vorschau, laufende Trades, Kapitalkurve, Verlauf | BUY/SELL + Preis posten, TP1–4, 🏃 Running, Partials, SL → BE, BE, SL, Schließen, Text-Update, Re-Entry, Storno |
| Mitglieder | Offene Anfragen mit Warnhinweisen, Einladungslinks | Annehmen / Ablehnen / Sperren, alle Unauffälligen auf einmal, 👮 Manuell ↔ ⚡ Auto |
| Posten | Vorschau | Text an News / Signals / Community, Vorlagen, anheften |
| Automatik | Zeitplan aller Auto-Posts, Einstellungen | Briefing, Recap, Wochenrückblick, Challenge, Quiz sofort senden, Vola-Check |

Nur Admins kommen rein. Die Mitgliederkurve füllt sich ab jetzt täglich von selbst.

## Signal posten

### ⚡ Kurzform (Standard)

```
/signal buy 4150
/signale sell 4150
```

Nur Richtung und Preis – der Bot rechnet den Rest:

| | Buy 4150 | Sell 4150 |
|---|---|---|
| Entry-Zone | 4147 – 4153 (±3 $) | 4147 – 4153 |
| Stop-Loss | 4140 (100 Pips) | 4160 |
| TP1 · 1:1 | 4160 | 4140 |
| TP2 · 1:2 | 4170 | 4130 |
| TP3 · 1:3 | 4180 | 4120 |
| TP4 · 1:4 | 4190 | 4110 |

Notiz anhängen: `/signal buy 4150 | Breakout am Hoch`. Eigene Zone: `/signal buy 4148-4152`.
Stop-Abstand und Ziele lassen sich ändern (`QUICK_SL_PIPS`, Standard 100 · `QUICK_RR`, Standard `1,2,3,4`).

### Volle Form (eigene Stops und Ziele)

```
/signal XAUUSD buy 4150 4140 4165 4180 4200
```

| Teil | Bedeutung | Varianten |
|---|---|---|
| `XAUUSD` | Paar | Gold. Andere Paare wie `EURUSD` gehen auch |
| `buy` | Richtung | `buy` `sell` (oder `long` `short`) |
| `4150` | Entry | Wird bei Gold automatisch zur Zone `4147 – 4153` (±3 $). Eigene Zone: `4145-4150` |
| `4140` | Stop-Loss | |
| `4165 4180 4200` | Ziele TP1–TP3 | 1 bis 5 Ziele |
| `10x` | Hebel (optional) | irgendwo einfügen |
| `\| Text` | Notiz (optional) | ganz am Ende |

Kommas gehen auch: `4150,5` wird zu `4150.5`.

Bei Gold zeigt der Bot die Abstände in **Pips** (1 Pip = 0,10 $, also 1 $ = 10 Pips) und schreibt **BUY/SELL**.

**Ablauf:** Befehl senden ➜ Vorschau prüfen ➜ **✅ Jetzt posten**. Der Bot rechnet die Pip-Abstände und R-Werte aus und prüft, ob Stop und Ziele auf der richtigen Seite liegen.

So sieht es im Kanal aus:

```
🟢 BUY · XAU/USD
━━━━━━━━━━━━━━━
📍 Entry   4148 – 4152
🛑 Stop    4140  (−100 Pips · −1R)
🎯 TP1     4165  (+150 Pips · 1,5R)
🎯 TP2     4180  (+300 Pips · 3,0R)
🎯 TP3     4200  (+500 Pips · 5,0R)
━━━━━━━━━━━━━━━
📝 Retest Support

⚖️ Risiko max. 1–2 % pro Trade
🛡 Bei TP1 Stop auf Entry ziehen

#GOLD #XAUUSD #BUY
⚠️ Keine Finanzberatung · GoldTraderBen
```

## Signal-Updates

**Per Button (empfohlen):** Unter deiner Signal-Karte im Bot-Chat:

```
[ 🎯 TP1 ] [ 🎯 TP2 ] [ 🎯 TP3 ]
[ 💰 Partials nehmen ] [ 🛡 SL auf BE ziehen ]
[ 🏃 Running (Pips eintragen)               ]
[ ⚖️ BE erreicht     ] [ 🛑 SL erreicht      ]
[ ❌ Storno          ] [ 🔁 Re-Entry         ]
```

Nach SL oder BE bleibt der Button **🔁 Re-Entry** stehen. Ein Re-Entry bekommt eine neue Signal-Karte mit eigenen Buttons.

**🏃 Running:** `/running` eintippen (oder im Menü) ➜ Signal aus der Liste wählen – oder den Button unter der Karte antippen ➜ der Bot fragt „Wie viele Pips?“ ➜ du tippst die Zahl ein (z. B. `85`, `-20` oder `85 Läuft Richtung TP2`) ➜ im Signals-Kanal erscheint als Antwort aufs Signal:

```
🏃 Running · XAU/USD BUY
+85 Pips · +0,9R
Trade läuft im Plus – weiter geht’s. 🔥
```

Der Button bleibt auch stehen, wenn **alle TPs getroffen** sind – für den Runner, der weiterläuft. Das kannst du so oft machen, wie du willst. Die Statistik ändert sich dadurch nicht, aber `/offen` zeigt den letzten Stand.

Die anderen Buttons fragen einmal nach („Ja, posten“), damit nichts aus Versehen rausgeht. Erledigte Ziele bekommen ein ✔️.

**Per Befehl:**

| Befehl | Was im Kanal erscheint |
|---|---|
| `/update 512 tp1` | 🎯 TP1 erreicht! +150 Pips · +1,5R, plus Hinweis „Stop auf Entry“ |
| `/update 512 tp2 Rest laufen lassen` | 🎯 TP2 erreicht! mit deinem Kommentar |
| `/update 512 sl` | 🛑 Stop-Loss erreicht · −100 Pips · −1R |
| `/running` · `/running 512` · `/running 512 85` | Liste der Signale zum Antippen · Pips-Frage · sofort posten |
| `/update 512 running 85` | 🏃 Running · +85 Pips · +0,9R (auch negativ: `running -20`) |
| `/update 512 partial 50` | 💰 Partials nehmen! Sichert jetzt 50 % eurer Position (ohne Zahl: „z. B. 50 %“) |
| `/update 512 slbe` | 🛡 SL auf Break-Even ziehen! (Hinweis an alle, Trade läuft weiter) |
| `/update 512 be` | ⚖️ Break-Even erreicht (Trade ohne Verlust geschlossen) |
| `/update 512 reentry` | 🔁 RE-ENTRY: dasselbe Setup wird erneut gepostet (als Antwort aufs Original) und zählt als eigener Trade mit neuer ID |
| `/update 512 cancel` | ❌ Signal storniert |
| `/update 512 close 1.8` | ✅ Trade geschlossen · +1,8R |
| `/update 512 Teilgewinne sichern!` | 📌 Update mit deinem Text |

Die ID (`512`) steht auf der Signal-Karte. `/offen` zeigt alle laufenden Signale mit ID.

### 🚨 Alle Positionen schließen

Für den Notfall, zum Beispiel vor News oder kurz vor Wochenschluss: **ein Knopf, und alle bekommen sofort Bescheid.**

1. Drück **🚨 Alle Positionen schließen**. Der Knopf liegt fest unten im Bot-Chat. Es gibt ihn auch unter jeder Signal-Karte, im Control Center (Tab *Signale*) und als `/schliessen`.
2. Der Bot zeigt dir zuerst die Vorschau. Mit **✅ Ja, jetzt posten** geht sie raus, mit **✖️ Abbrechen** passiert nichts.
3. Im Signals-Kanal erscheint sofort:

```
🚨 ALLE POSITIONEN SCHLIESSEN
Bitte schließt jetzt alle offenen Positionen – auch Teilpositionen und Runner.
Offene Orders, die noch nicht ausgelöst wurden, bitte löschen.
Betrifft:
• 🟢 XAU/USD BUY            (Link zum Signal)
• 🔴 XAU/USD SELL · TP1 ✔️
```

Alle laufenden Signale werden dabei als geschlossen markiert. Signale mit getroffenem Ziel bleiben Gewinner, Signale ohne Ziel zählen als Break-Even. Willst du ein genaues Ergebnis eintragen, nutze danach `/update ID close 1.2`. Das postet allerdings ein eigenes Update unter das Signal.

## Beitritte annehmen

Community und Signals laufen über **Beitrittsanfragen**. Ablauf:

1. Jemand tippt auf den Einladungslink ➜ „Beitritt anfragen“.
2. Der Bot schickt ihm die Regeln ➜ er tippt **✅ Regeln gelesen & akzeptiert**.
3. Du bekommst im Bot-Chat eine Karte:

```
🚪 Beitrittsanfrage · GoldTraderBen | Community
👤 Lena @lena_t · 🌐 de
🖼 Profilbild: ja · 📝 Bio: Lerne Trading
✅ Regeln akzeptiert
🟢 Nichts Auffälliges
[ ✅ Annehmen ] [ ❌ Ablehnen ]
[ 🚫 Ablehnen & sperren ]
```

4. Ein Tipp ➜ das Mitglied ist drin und bekommt eine Willkommensnachricht (bei ❌ eine freundliche Absage, bei 🚫 nichts).

**⚠️ Markiert** werden typische Fake-Gurus und Betrüger: Namen mit „VIP“, „Forex“, „Mentor“, „Admin“, „Support“, „GoldTrader“ …, Links oder @-Kontakte in der Bio, Profile ohne Username und ohne Bild.

| Befehl | Was passiert |
|---|---|
| `/anfragen` | Alle offenen Anfragen, Button **„Alle unauffälligen annehmen“** (praktisch am Launch-Tag) und „Karten nochmal schicken“ |
| `/annahme` | Umschalten: 👮 **Manuell** (du bestätigst, Standard) oder ⚡ **Automatisch** (Regeln bestätigt = sofort drin) |

### Eigener Einlass-Bot

Damit dein Signal-Bot sauber bleibt, laufen die Beitritte über einen **zweiten Bot** (Cloudflare-Worker `einlass`, gleicher Code mit `ROLE=door`, gleicher Speicher). Er schickt die Regeln, legt dir die Karten vor und nimmt an bzw. lehnt ab. Neue Mitglieder bekommen danach einen Button zum Haupt-Bot.

Einrichtung (einmalig):
1. @BotFather ➜ `/newbot` ➜ Name z. B. „GoldTraderBen Einlass“, Username z. B. `GoldTraderBenEinlassBot`.
2. Den neuen Bot öffnen ➜ **Start** tippen (sonst darf er dir keine Karten schicken).
3. Den Bot in **Community-Gruppe** und **Signals-Kanal** als Admin hinzufügen – nur das Recht **„Nutzer hinzufügen / Einladungslinks“**.
4. Die Verbinden-Seite des Einlass-Workers öffnen (`/connect?key=…`) und den Token einfügen.
5. Die Seite zeigt alles in Grün ➜ **„Übernahme vom Haupt-Bot ✅“**. Erst dann gibt der Haupt-Bot die Anfragen ab – vorher läuft alles wie bisher.

## Alles andere posten

Schick dem Bot **irgendeine Nachricht**: Text, Foto mit Text, Video, Sprachnachricht, Umfrage.
Der Bot fragt: **📣 News · 📈 Signals · 💬 Community**. Tippen, fertig.

Tipp: Formatierung (fett, kursiv, Links) bleibt erhalten.

## Weitere Befehle

| Befehl | Wo | Was |
|---|---|---|
| `/offen` | Bot | Laufende Signale |
| `/schliessen` | Bot | 🚨 „Alle Positionen schließen“ in den Kanal (mit Sicherheitsabfrage) |
| `/stats` | Bot & Gruppe | Trefferquote und Ergebnis in R |
| `/briefing` | Bot | Gold-Briefing sofort senden (gut zum Testen) |
| `/rueckblick` | Bot | Wochenrückblick sofort senden |
| `/challenge` | Bot | Wochen-Challenge + Prognose-Umfrage sofort senden |
| `/quiz` | Bot | Prognose-Auflösung + Gold-Quiz sofort senden |
| `/id` | Bot, Gruppe, Topic | Zeigt User-, Gruppen- und Topic-ID |
| `/admin` | Bot | Diese Hilfe im Bot |

## Wie die Statistik zählt

- **Gewinn:** mindestens ein TP erreicht, oder `close` mit positivem R
- **Verlust:** Stop ohne vorheriges TP (−1R), oder `close` mit negativem R
- **Break-Even:** `be` ohne vorheriges TP
- **Storniert:** zählt nicht mit
- **Ergebnis in R:** höchstes erreichtes Ziel. Teilverkäufe werden nicht einzeln gerechnet, die Zahl ist also eine gute Näherung.

## Tages-Routine (5 Minuten)

1. ☀️ Briefing kommt automatisch, kurz im Topic „Markt & News“ reinschauen
2. 📈 Signale posten, Updates per Button
3. ❓ Topic „Q&A“ checken
4. Sonntag: Wochenausblick im News-Kanal (Vorlage in `TEXTE.md`)

## Challenges (automatisch)

- **Montag:** 🏆 Wochen-Challenge (12 Aufgaben im Wechsel) + 🔮 Umfrage „Wo steht Gold am Freitag?“
- **Freitag:** 🔮 Auflösung mit echtem Gold-Preis (Umfrage wird geschlossen) + 🧠 Gold-Quiz (16 Fragen im Wechsel) + Erinnerung an die Challenge
- Mitglieder posten ihre Challenge-Ergebnisse in der Community mit `#ChallengeKW` (z. B. `#Challenge49`).
- Aufgaben und Quizfragen stehen in `bot/worker.js` in `CHALLENGES` und `QUIZ` und können dort erweitert werden.

## Volatilitäts-Alarm (automatisch, alle 15 Minuten)

- Der Bot holt die 15-Minuten-Kerzen von Gold (Gold-Future GC über Yahoo Finance).
- Er vergleicht die letzte abgeschlossene Kerze mit dem Durchschnitt der letzten 24 Stunden (96 Kerzen).
- Ab **2×** der normalen Kerzengröße postet er eine Warnung ins Thema **Markt-News**: Bewegung in $ und Pips, wie viel größer als normal, und mögliche Gründe:
  - US-Wirtschaftstermine zur gleichen Zeit (ForexFactory-Kalender)
  - aktuelle Gold-Schlagzeilen der letzten Stunde (Google News)
  - Session-Eröffnungen (London, New York, FED-Zeit)
- Kein doppelter Alarm für dieselbe Kerze, danach 45 Min. Pause (außer die Bewegung wird noch deutlich größer).
- `/vola` im Bot zeigt dir jederzeit den aktuellen Stand, ohne etwas zu posten.
- Einstellbar: `VOL_FACTOR` (Standard 2), `VOL_COOLDOWN_MIN` (45), `VOL_ALERTS=false` schaltet ihn aus.

## Tages-Recap (automatisch, Mo–Fr um ca. 21:57 Uhr)

- Postet in den **Signals-Kanal** alle Signale des Tages mit Ergebnis (✅ TP, 🛑 SL, ⚖️ BE, ⏳ läuft) und die noch offenen Signale von früheren Tagen.
- Unten: Anzahl, Ergebnis des Tages in R (nur abgeschlossene Trades) und das Ergebnis der Woche.
- Ohne Signal kommt ein kurzer Hinweis: „Heute kein Signal – Geduld ist auch eine Position.“
- `/recap` postet den Tages-Recap sofort.
- Einstellbar: `DAILY_RECAP_HOUR` (Standard 21, deutsche Zeit), `DAILY_RECAP=false` schaltet ihn aus.
