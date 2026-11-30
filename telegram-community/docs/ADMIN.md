# Admin-Spickzettel

Alles passiert im privaten Chat mit deinem Bot. Tippe auf **/** im Eingabefeld, dann siehst du alle Befehle.

## Signal posten

```
/signal BTCUSDT long 65000 63500 67000 69000 71000
```

| Teil | Bedeutung | Varianten |
|---|---|---|
| `BTCUSDT` | Paar | `EURUSD`, `XAUUSD`, `ETH/USDT`, `US30` |
| `long` | Richtung | `long` `short` `buy` `sell` |
| `65000` | Entry | Zone: `64800-65200` |
| `63500` | Stop-Loss | |
| `67000 69000 71000` | Ziele TP1–TP3 | 1 bis 5 Ziele |
| `10x` | Hebel (optional) | irgendwo einfügen |
| `\| Text` | Notiz (optional) | ganz am Ende |

Kommas gehen auch: `1,0850` wird zu `1.0850`.

**Ablauf:** Befehl senden ➜ Vorschau prüfen ➜ **✅ Jetzt posten**. Der Bot rechnet die Prozent-Abstände und R-Werte aus und prüft, ob Stop und Ziele auf der richtigen Seite liegen.

So sieht es im Kanal aus:

```
🟢 LONG · BTC/USDT  ·  ⚡ 10x
━━━━━━━━━━━━━━━
📍 Entry   64800 – 65200
🛑 Stop    63500  (−2,3 %)
🎯 TP1     67000  (+3,1 % · 1,3R)
🎯 TP2     69000  (+6,2 % · 2,7R)
🎯 TP3     71000  (+9,2 % · 4,0R)
━━━━━━━━━━━━━━━
📝 Breakout über Range

⚖️ Risiko max. 1–2 % pro Trade
🛡 Bei TP1 Stop auf Entry ziehen

#BTC #LONG
⚠️ Keine Finanzberatung · Trading Hub
```

## Signal-Updates

**Per Button (empfohlen):** Unter deiner Signal-Karte im Bot-Chat:

```
[ 🎯 TP1 ] [ 🎯 TP2 ] [ 🎯 TP3 ]
[ 🛑 SL  ] [ ⚖️ BE  ] [ ❌ Storno ]
```

Jeder Button fragt einmal nach („Ja, posten“), damit nichts aus Versehen rausgeht. Erledigte Ziele bekommen ein ✔️.

**Per Befehl:**

| Befehl | Was im Kanal erscheint |
|---|---|
| `/update 512 tp1` | 🎯 TP1 erreicht! +3,1 % · +1,3R, plus Hinweis „Stop auf Entry“ |
| `/update 512 tp2 Rest laufen lassen` | 🎯 TP2 erreicht! mit deinem Kommentar |
| `/update 512 sl` | 🛑 Stop-Loss erreicht · −1R |
| `/update 512 be` | ⚖️ Break-Even |
| `/update 512 cancel` | ❌ Signal storniert |
| `/update 512 close 1.8` | ✅ Trade geschlossen · +1,8R |
| `/update 512 Teilgewinne sichern!` | 📌 Update mit deinem Text |

Die ID (`512`) steht auf der Signal-Karte. `/offen` zeigt alle laufenden Signale mit ID.

## Alles andere posten

Schick dem Bot **irgendeine Nachricht**: Text, Foto mit Text, Video, Sprachnachricht, Umfrage.
Der Bot fragt: **📣 News · 📈 Signals · 💬 Community**. Tippen, fertig.

Tipp: Formatierung (fett, kursiv, Links) bleibt erhalten.

## Weitere Befehle

| Befehl | Wo | Was |
|---|---|---|
| `/offen` | Bot | Laufende Signale |
| `/stats` | Bot & Gruppe | Trefferquote und Ergebnis in R |
| `/briefing` | Bot | Morgen-Briefing sofort senden (gut zum Testen) |
| `/rueckblick` | Bot | Wochenrückblick sofort senden |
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
