# Die Bots

Die drei Bots aus dem Bereich **X** der Website, der Konfluenz- und der Value-Bot, alle auf XAU/USD:

| `[bot] name` | Bot | Zeitrahmen | Idee |
| --- | --- | --- | --- |
| `dauerlaeufer` | **Dauerläufer** | 1h | Trendfolge: Ausbruch im gerichteten Markt |
| `swing` | **Swing** | 1m (+5m, 1h) | Liquiditäts-Sweep, Fortsetzung, Einstieg in die Lücke |
| `kopierer` | **Signal-Kopierer** | beliebig | spiegelt Bens Signale aus einer `signals.json` |
| `konfluenz` | **Konfluenz** | 15m | Fibonacci-Level trifft Volumenprofil |
| `value` | **Value** | 5m | Volumenprofil des Tages, gehandelt in New York |

Alle erfüllen dieselbe Schnittstelle und teilen sich Maschine, Risikosteuerung,
Backtest, Protokoll und Not-Aus. Reines Standard-Python ab 3.11. Für den Handel selbst gibt es keine
Abhängigkeiten; nur das freie Schreiben in Telegram braucht `anthropic`.

## Schnellstart

```bash
cd bot

python3 -m bengx_bot rules              # Regelwerk des Dauerläufers
python3 -m bengx_bot --bot swing rules  # Regelwerk des Swing-Bots
python3 -m bengx_bot --bot kopierer rules
python3 -m bengx_bot --bot konfluenz rules
python3 -m bengx_bot --bot value rules
python3 -m bengx_bot selftest           # Mechanik auf erfundenen Daten prüfen
python3 -m unittest discover -s tests -t .   # 574 Tests

cp config.example.toml config.toml      # anpassen
python3 -m bengx_bot --config config.toml backtest --csv data/xauusd_h1.csv
python3 -m bengx_bot --config config.toml paper --once
```

## Dauerläufer

Ein Signal entsteht **nur**, wenn alle fünf Bedingungen gleichzeitig zutreffen:

| | Bedingung | Warum |
| --- | --- | --- |
| 1 | **Trend** — Kurs über EMA(200), und der EMA steigt über 20 Kerzen | hält von Gegenbewegungen fern |
| 2 | **Stärke** — ADX(14) ≥ 18 | in der Seitwärtsphase scheitert jeder Ausbruch |
| 3 | **Volatilität** — ATR(14) zwischen 25 und 400 Pips | zu ruhig lohnt nicht, zu wild sprengt jeden Stop |
| 4 | **Handelszeit** — 07:00–20:00 UTC, freitags bis 19:00, nie am Wochenende | die dünne asiatische Nacht erzeugt Fehlausbrüche |
| 5 | **Ausbruch** — Schluss über dem Hoch der letzten 20 Kerzen | das eigentliche Signal |

Für Short gilt jede Bedingung spiegelbildlich.

Nach dem Einstieg:

* **Stop** 2 × ATR vom Einstieg — der Abstand misst sich an der Bewegung des
  Marktes, nicht an einer festen Zahl.
* **Teilziel** bei 1,5 R: die Hälfte geht raus, der Stop wandert auf Einstand.
  Ab da kann der Trade nicht mehr ins Minus drehen.
* **Trailing** danach 2,5 × ATR vom höchsten Punkt — nur enger, nie wieder weiter.
* **Zeitstop** nach 48 Kerzen ohne Entscheidung.
* **Wochenende** freitags ab 19:00 UTC alles glatt: über Nacht von Freitag auf
  Montag reißen Kurslücken jeden Stop.

Das Regelwerk ist Trendfolge, wie sie für Rohstoffe seit Jahrzehnten beschrieben
wird: in Richtung des übergeordneten Trends, Einstieg auf den Ausbruch,
Positionsgröße und Stop an der Volatilität. Die konkreten Zahlen stehen in
`config.toml` und sind bewusst nicht in den Code eingebrannt.

## Swing

Ein Modell über drei Zeitrahmen. Jede Stufe hat eine Frist; läuft sie ab oder
kommt ein neuer Sweep, beginnt alles von vorn.

| Stufe | Zeitrahmen | Was passieren muss | Frist |
| --- | --- | --- | --- |
| 1 | **1h** | Eine Stundenkerze sticht unter das jüngste offene Swing-Tief und schließt wieder darüber — die Liquidität ist abgeräumt | — |
| 2 | **5m** | Eine Fortsetzungskerze bestätigt die Richtung: fester Körper, Schluss über dem Hoch der Vorkerze | 120 min |
| 3 | **1m** | Bruch der Struktur (Schluss über dem letzten bestätigten Swing-Hoch) **oder** eine Fair-Value-Gap | 60 min |
| 4 | **1m** | Einstieg: Pullback in die Lücke (Limit in der Mitte) **oder** Entstehung einer invertierten Lücke | 60 min |

Short läuft spiegelbildlich: Sweep über ein Swing-Hoch, Schluss darunter.

**Fair-Value-Gap**: drei Kerzen, bei denen das Tief der dritten über dem Hoch
der ersten liegt. In dieser Zone wurde nicht gehandelt — der Kurs kommt
erfahrungsgemäß zurück, um sie zu füllen. Der Einstieg ist ein Limit darin.

**Invertierte Lücke (IFVG)**: eine gegenläufige Gap, durch die der Kurs
schließt. Damit dreht ihre Bedeutung — was vorher Widerstand war, trägt jetzt
von unten. Der Einstieg erfolgt zu diesem Schluss.

Stop: unter dem Tief, das sich seit dem Sweep gebildet hat, plus Puffer
(`stop_source = "structure"`). Alternativ unter dem Sweep-Tief selbst
(`"sweep"`) — das liegt oft so weit weg, dass `max_stop_pips` den Trade
ablehnt, und genau das soll die Grenze leisten. Ziel: 3 R, Teilverkauf bei
1,5 R, danach Trailing.

Der Swing-Bot braucht **Minutenkerzen** in `data.csv`. Die Fünf-Minuten- und
Stundenkerzen rechnet er selbst daraus, auf vollen Vielfachen ausgerichtet; eine
noch laufende Kerze benutzt er nie.

## Signal-Kopierer

Er denkt sich nichts aus: er liest Bens Signale und spiegelt sie. Die Quelle ist
dieselbe `signals.json`, die die Website im Bereich **G** liest — als Datei auf
der Platte oder über eine Adresse im Netz (`copy.source = "http"`).

**Übernommen** werden Richtung, Stop und Ziel. **Nicht übernommen** werden zwei
Dinge, und das ist der Kern:

* **Die Positionsgröße.** Sie kommt aus dem eigenen Kontostand und dem eigenen
  Risiko je Trade. Bens Größe passt auf Bens Konto, nicht auf deins.
* **Der Einstiegskurs um jeden Preis.** Ist der Kurs seit Bens Einstieg
  weggelaufen, steigt der Bot nicht hinterher, sondern lässt das Signal aus
  (`entry_mode = "limit"`, Toleranz über `max_slippage_pips`). Wer chasen will,
  stellt auf `"market"`.

Ein Signal wird ausgelassen, wenn es älter als `max_age_minutes` ist, der Kurs
zu weit weg ist, es beim Eintreffen schon geschlossen war, der Stop-Abstand
außerhalb der Grenzen liegt oder Bens Stop auf der falschen Seite des eigenen
Einstiegs läge. Jeder Grund steht im Protokoll — der Bot verschweigt nicht, was
er ausgelassen hat.

Schließt Ben, schließt der Kopierer mit (`close_with_source`). Der eigene Stop
hat trotzdem Vorrang: wird er in derselben Kerze getroffen, gilt er.

## Konfluenz

Ein Fibonacci-Level allein ist nur eine Linie. Gehandelt wird erst, wenn am
selben Kurs auch ein Volumenlevel liegt.

| Schritt | Regel | Datei |
| --- | --- | --- |
| **Bewegung** | Die letzte Bewegung ab 5 × ATR und die davor. 0 ist ihr Ende, 1 ihr Anfang; das Ende wandert mit, bis es zwei Kerzen steht | `fibonacci.py` |
| **Volumen** | POC, VAH und VAL (70 %) der Seitwärtsphasen in der Bewegung, ohne eigene die der Bewegung davor: mindestens 16 Kerzen, Schlusskurse in einem Band von 4 × ATR | `volumenprofil.py` |
| **Konfluenz** | Fibonacci- und Volumenlevel höchstens 3,5 % der Bewegung auseinander | `konfluenz.py` |
| **Zusatz** | Orderblock oder Angebots-/Nachfragezone am Level erhöht die Punktzahl; mit `zone_required = true` ist sie Pflicht | `zonen.py` |
| **Sitzung** | Einstieg nur in London und New York | `sitzungen.py` |

**Einstieg** ist ein Limit auf dem Fibonacci-Level in Richtung der Bewegung:
nach einem Anstieg long im Rücklauf, nach einem Abverkauf short in der
Erholung. **Stop** knapp hinter dem 0,882, **Ziel** am Ende der Bewegung, unter
1:1,2 kein Trade. Jede Bewegung wird höchstens einmal gehandelt (ein neues Extrem
verschiebt alle Level und zählt als neue Bewegung), und nie ist der Bot zugleich
long und short.

**Positionsführung:** ab 50 Pips im Plus rückt der Stop auf den Einstieg, bei
100 Pips geht die Hälfte raus, der Rest läuft bis zum Ende der Bewegung. Ein
Ausstieg am Einstand kostet noch Spread und Slippage; der Bericht zeigt deshalb
Trefferquote und „Ohne Verlust" getrennt.

Mit dem Stop hinter dem 0,882 ergeben sich feste Verhältnisse: 0,5 bringt etwa
1:1,3, 0,618 etwa 1:2,2 und 0,786 etwa 1:7,1 bei engem Stop. Mit `min_rr = 2.0`
fällt das 0,5 weg. Das CRV gilt vor Spread und Slippage.

```bash
python3 -m bengx_bot --bot konfluenz backtest --csv data/xauusd_m15.csv --signale
python3 -m bengx_bot --bot konfluenz --log info paper --loop
```

`--signale` listet jedes Signal mit seinen Gründen auf. Die CSV braucht
**15-Minuten-Kerzen mit Volumen**; ohne Volumen gibt es kein Profil und damit
kein Signal. Bei Gold-CFDs ist das ein Tick-Volumen: es zählt Kursänderungen
beim eigenen Broker, keine gehandelten Unzen. Die Level weichen deshalb von
Broker zu Broker etwas ab.

Der Kerzenexport aus MetaTrader 5 lässt sich direkt einlesen. Er enthält aber
**Serverzeit**, nicht UTC. Die Zone steht in `data.timezone`: `"New_York+7"` für
Broker, die nach US-Sommerzeit umstellen, `"Europe/Athens"` für die mit
EU-Sommerzeit. Eine beim Export noch laufende letzte Kerze wird weggelassen.
Mit der falschen Zone liegen
die Sitzungen falsch.

## Value

Zwei Einstiege aus dem Volumenprofil des Tages, zusammen gut ein Trade am Tag.
Alle Uhrzeiten gelten in New York, die Sommerzeit läuft mit.

| Einstieg | Regel | Stop, Ziel |
| --- | --- | --- |
| **Ausbruch** 08:45–14:00 | Wertbereich von 18:00 bis 08:30. Eine Kerze schließt über dem VAH (long) oder unter dem VAL (short), und der Tag läuft schon 1 × ATR dorthin | 3 × ATR, 2 R |
| **Rücksetzer** 08:00–15:00 | Laufender POC über dem von gestern: nur long, darunter nur short. Der Kurs kommt an POC oder VAH/VAL von gestern oder an den laufenden POC zurück und dreht dort | 5 × ATR, 2 R |

Eine Position zur Zeit, höchstens zwei Trades am Tag, vor der Pause um 17:00
ist alles zu.

**Geprüft** auf echten 5-Minuten-Kerzen (OANDA, mit 0,20 USD Kosten je Seite).
Die Regeln entstanden nur auf dem ersten Zeitraum, der letzte wurde einmal gerechnet:

| Zeitraum | Trades | je Tag | Ø R | Zufallseinstiege |
| --- | --- | --- | --- | --- |
| Entwicklung, Jan 2024 bis Jun 2025 | 454 | 1,21 | +0,065 | −0,043 |
| Auswahl, Jun 2025 bis Jan 2026 | 202 | 1,26 | +0,093 | +0,003 |
| Schlusstest, Jan bis Dez 2026 | 279 | 1,22 | +0,078 | −0,022 |

**Das ist ein Hinweis, kein Beweis.** Auf den letzten beiden Zeiträumen zusammen
sind es +0,084 R mit einer 95-%-Spanne von −0,01 bis +0,18, null ist also nicht
ausgeschlossen. Erst auf Papier laufen lassen. Wer Werte ändert, braucht einen
neuen Test auf Kursen, die noch niemand gesehen hat.

```bash
python3 -m bengx_bot --bot value backtest --csv data/xauusd_m5.csv --signale
python3 -m bengx_bot --config config.toml --bot value paper --loop
```

Das Volumen ist das Tick-Volumen des Brokers. Ein anderer Broker liefert andere
Level und damit andere Trades.

## Assistent in Telegram

Ein Bot, dem man normal schreibt. Er läuft auf derselben Maschine wie der
Handelsbot und liest dessen Protokoll, Zustand und Aufgaben.

**Unter Windows:** `einrichten.bat` doppelklicken, danach `starten.bat`.
Hakt etwas: `pruefen.bat` — es sagt, welcher Token gilt, welche Modelle dein
Schlüssel benutzen darf und was der Anbieter wirklich antwortet.
**Unter macOS oder Linux:**

```bash
python3 einrichten.py    # legt .env an und holt die Chat-Kennung selbst
python3 -m bengx_bot telegram
```

`einrichten.py` fragt nach dem Token, prüft ihn gegen Telegram, wartet auf
deine erste Nachricht an den Bot, trägt die Chat-Kennung automatisch ein und
sagt dir, welche Pakete noch fehlen. Der Token wird dabei nicht angezeigt und
landet nur in `.env`.

Von Hand geht es auch: `cp .env.example .env` und ausfüllen.

**Wer antwortet — Gemini oder Claude:**

| | Gemini (Google) | Claude (Anthropic) |
| --- | --- | --- |
| Kosten | kostenloses Kontingent | kostet, getrennt vom Claude-Abo |
| Schlüssel | aistudio.google.com | platform.claude.com |
| Paket | `pip install google-genai` | `pip install anthropic` |
| Antworten, Werkzeuge, Bilder | ja | ja |
| Websuche | ja (Google-Suche) | ja (Claudes Suche) |
| Am Code weiterbauen | nein | ja |
| Daten | beim kostenlosen Kontingent wertet Google die Inhalte zur Verbesserung seiner Dienste aus | nicht zum Training |

Einer von beiden reicht. Es wird der genommen, für den ein Schlüssel da ist;
sind beide da, gewinnt Claude. `BENGX_ANBIETER=gemini` erzwingt die Wahl.
Beide bekommen dieselben Werkzeuge und dieselbe Anweisung — was der Bot
**kann**, hängt also nicht daran, wer antwortet, nur wie gut.

**Was du brauchst — drei Dinge:**

1. **Einen Bot-Token.** In Telegram [@BotFather](https://t.me/BotFather) anschreiben,
   `/newbot`, Namen vergeben, Token kopieren → `TELEGRAM_TOKEN` in `.env`.
2. **Deine Chat-Kennung.** `TELEGRAM_CHAT_ID` leer lassen, den Bot starten, ihm
   schreiben — er nennt dir die Kennung. Eintragen, neu starten. **Nur dieser
   Chat wird bedient**, alle anderen bekommen eine Absage. Ohne diesen Schritt
   könnte jeder, der den Bot findet, deinen Not-Aus betätigen.
3. **Einen Schlüssel für Gemini oder Claude**, wenn er frei antworten soll.
   Ohne laufen die Befehle trotzdem. Das Einrichtungsprogramm fragt, welchen
   du willst.

`.env` steht in `.gitignore` und gehört dort auch hin. Token und Schlüssel
niemals in den Code.

Er sucht auch im Netz, wenn es um Kurse, Termine oder Nachrichten geht — über
die Suche des jeweiligen Anbieters, ohne weiteren Dienst und ohne zweiten
Schlüssel. Abschalten mit `BENGX_WEBSUCHE=0`.

### Am Code weiterbauen

**Nur mit Claude.** Schreibst du „baue an der Website weiter“ oder „repariere
das“, startet auf derselben Maschine ein richtiger Coding-Agent ([Claude Agent
SDK](https://code.claude.com/docs/en/agent-sdk)): er liest die Dateien, ändert
sie, führt die Tests aus und committet.

```bash
pip install claude-agent-sdk
# in .env:  BENGX_CODER=1
```

**Standardmäßig aus.** Vier Grenzen sind eingebaut, weil beim Bauen niemand
danebensitzt:

| Grenze | Standard |
| --- | --- |
| Muss eingeschaltet werden | `BENGX_CODER=1` |
| Arbeitet nur in einem Ordner | `BENGX_REPO`, sonst nirgends |
| Höchstens so viele Schritte | 40 |
| Höchstens so viel Geld je Auftrag | 2 US-Dollar |
| Abbruch nach | 15 Minuten |

Dazu steht in seiner Anweisung: **kein `git push`**, keine Zugangsdaten
anfassen, nichts unter `state/` ändern, und nach jeder Änderung am Bot die
Tests laufen lassen. Committen darf er; nach außen schiebst du selbst.

Weil das Minuten dauert, meldet er sich sofort („ich fange an“) und schickt am
Ende, was er geändert hat.

**Befehle:**

| Befehl | Was er tut |
| --- | --- |
| `/premarket [london\|newyork]` | den Pre-Market-Bericht jetzt |
| `/stand` | Kapital, offene Positionen, Zahlen von heute und gesamt, Not-Aus |
| `/signale [heute\|woche\|monat\|alles]` | die letzten Signale mit Pips und Grund |
| `/regeln [bot]` | das Regelwerk im Klartext |
| `/aufgabe <text>` | Problem notieren; Claude Code arbeitet die Liste ab |
| `/aufgaben` | offene Aufgaben zeigen |
| `/aus` / `/an` | Not-Aus setzen und wieder lösen |
| `/neu` | Gesprächsfaden vergessen |

Alles andere geht an Claude, zusammen mit einem Abschnitt **LAGE** aus den
echten Zahlen des Bots. Die Anweisung verbietet ihm, Zahlen zu schätzen: steht
etwas nicht in der Lage, sagt er das. **Bilder** sieht er sich an — ein
Screenshot vom Chart oder von einer Fehlermeldung reicht.

Der Bot fragt bei Telegram nach draußen (langer Abruf) und braucht deshalb
**keine öffentliche Adresse**, keinen Server und keine Portfreigabe. Er muss
nur laufen: auf deinem Rechner, einem Raspberry Pi oder einem kleinen Server.

Das Modell ist `claude-opus-5-5` mit niedrigem Aufwand — schnell und günstig für
kurze Antworten. Über `BENGX_MODEL` und `BENGX_EFFORT` änderbar.

### Pre-Market-Bericht

Montag bis Freitag schickt der Bot dir (nur dir, nicht den Gruppen) um 07:30
Londoner und um 09:00 New Yorker Zeit einen Chart und eine Übersicht. Das sind
meist 8:30 und 15:00 Uhr deutscher Zeit. `/premarket` holt ihn jederzeit.

| Teil | Was drinsteht |
| --- | --- |
| Trend | Wandern POC und Value Area von vorgestern über gestern bis Asia in eine Richtung? |
| Level | VAH, POC, VAL für Asia, gestern, vorgestern, diese Woche, Vorwoche, die letzten 100 Kerzen; dazu der POC der längsten Konsolidierung |
| Key Areas | ungebrochene Supply- und Demand-Zonen aus 30 min und 1 h; weiter oben, wenn Volumenlevel darin liegen |
| Wofür wir gucken | Zone, nächstes Level, ab wann sie ungültig ist |

**Kurse:** mit `MT5=1` aus dem offenen MetaTrader (nur Windows, braucht
`MetaTrader5 tzdata pillow`; `einrichten.py` bietet sie an), sonst aus `data.csv` mit 1, 3, 5 oder
15 Minuten. MetaTrader liefert Serverzeit; der Bot rechnet sie um. Ist sie nicht
eindeutig, sagt er es und braucht `MT5_ZEITZONE`. Sind Kurse veraltet, kommt ein
Hinweis statt falscher Zahlen.

```bash
python3 -m bengx_bot premarket --sitzung london --csv data/xauusd_m5.csv \
    --jetzt 2026-12-10T07:30 --bild bericht.png      # nur ansehen, sendet nichts
```

**Aussagekraft:** Auf 721 Handelstagen sagten die drei Profile die Richtung des
restlichen Tages nicht messbar besser voraus als die Grundrate. Der Trend
beschreibt die Struktur, er ist kein Einstiegssignal.

An 1607 berührten Key Areas drehte der Kurs in 55,5 % der Fälle, an zufälligen
Zonen gleicher Höhe und Entfernung in 56,9 %. Ein Vorteil durch Volumenlevel darin
war nicht nachweisbar. Wer blind an der Kante einsteigt, verlor nach Kosten im
Schnitt 0,09 R. Nicht geprüft ist das Warten auf eine Bestätigung.

## Risiko steht über der Strategie

Die Strategie darf einen Trade *anfragen*. Ob er zustande kommt, entscheidet
`risk.py` — und das kann die Strategie nicht umgehen:

| Grenze | Standard |
| --- | --- |
| Risiko je Position | 0,5 % des Kontos |
| gleichzeitige Positionen | 2 |
| Tagesverlust | ab 2 % kein neuer Einstieg bis zum nächsten Tag |
| Drawdown-Bremse | ab 8 % halbe Positionsgröße |
| Drawdown-Stopp | ab 15 % gar kein Einstieg mehr |
| Pause | 12 Kerzen nach 2 Verlusten in Folge |

Die Positionsgröße ergibt sich aus Kontostand und Stop-Abstand, nie aus einer
festen Stückzahl: `Größe = Kapital × Risiko ÷ Stop-Abstand`.

**Not-Aus:** Datei `state/KILLSWITCH` anlegen. Beim nächsten Durchlauf schließt
der Bot alles zum Marktkurs und eröffnet nichts mehr, bis die Datei weg ist.

## Backtest

```bash
python3 -m bengx_bot --config config.toml backtest --csv data/xauusd_h1.csv --save
```

Gerechnet wird mit Spread, Slippage und Kommission aus `[costs]` und ohne Blick
in die Zukunft: ein Signal entsteht erst auf der *geschlossenen* Kerze, eine
Position wird frühestens ab der nächsten Kerze verwaltet, und liegen Stop und
Ziel in derselben Kerze, zählt der Stop.

`--save` legt den Bericht unter `state/backtests/<fingerabdruck>.json` ab. Der
Fingerabdruck ist ein Hash über alles, was das Ergebnis beeinflusst — Markt,
Kosten, Strategie, Risiko. **Wer eine Regel ändert, muss neu nachrechnen**, denn
der Live-Betrieb verlangt einen Bericht zu genau diesem Fingerabdruck. Das ist
die Zusage von der Website, hier im Code durchgesetzt.

### Kursdaten

Eine CSV mit den Spalten Zeit, Open, High, Low, Close und optional Volumen:

```csv
time,open,high,low,close,volume
2024-01-02T08:00:00Z,2063.21,2068.40,2061.80,2067.10,14820
```

Spaltennamen dürfen abweichen (`date`, `timestamp`, `o/h/l/c` …), Zeiten dürfen
ISO-Text oder Unix-Zeitstempel sein, Zeiten ohne Zone gelten als UTC. Im
Repository liegen **keine** Kursdaten — die kommen vom Broker oder Datenanbieter.

## Betrieb

```bash
python3 -m bengx_bot --config config.toml paper --once    # ein Durchlauf, z. B. per Cron
python3 -m bengx_bot --config config.toml paper --loop    # durchgängig
```

Der Runner verarbeitet nur Kerzen, die seit dem letzten Lauf dazugekommen sind,
und sichert Kapitalstand, offene Positionen und die zuletzt gesehene Kerze in
`state/state.json`. Ein Neustart eröffnet deshalb nichts doppelt. Gehört der
gespeicherte Zustand zu einem anderen Regelwerk, bricht der Bot ab, statt mit
fremden Positionen weiterzurechnen.

Nach jedem Durchlauf schreibt er `signals.json` — genau das Format, das die
Website im Bereich **G** liest. Die Kette ist damit geschlossen: Kerze → Signal
→ Position → Protokoll → Website.

## Echtes Geld

Noch nicht möglich, und das ist Absicht. `live` prüft der Reihe nach:

1. `live.enabled = true` muss bewusst gesetzt sein.
2. Ein Backtest-Bericht zum aktuellen Fingerabdruck muss vorliegen.
3. Ein Broker-Anschluss muss eingetragen sein.

An Punkt 3 bricht es ab: ein echter Anschluss braucht Zugangsdaten und gehört in
eine eigene Klasse nach dem Vorbild von `Broker` in `broker.py` — mit den
Schlüsseln aus der Umgebung, niemals im Repository. Bis dahin läuft alles auf
dem Papierkonto, mit demselben Code.

**Das Konto liegt bei Tradequo**, und Tradequo läuft über **MetaTrader 5**. Der
Weg dorthin führt also über MT5: entweder das offizielle Paket `MetaTrader5`
(nur Windows) oder eine Brücke zu einem Expert Advisor. Zu bauen sind genau vier
Methoden — `open`, `reduce`, `close` und ein Kontostand. `PaperBroker` zeigt, was
sie zurückgeben müssen, und die 171 Tests laufen gegen dieselbe Schnittstelle.

Ein Hinweis zum Wochenende: Tradequo bietet mit **GOLD247** seit September 2026
auch samstags und sonntags Gold an. Beide Bots stellen freitags trotzdem glatt
(`friday_cutoff_hour`), weil am Wochenende die Spreads weiter und die Umsätze
dünner sind. Wer das ändern will, setzt die Stunde hoch — und sollte vorher
nachrechnen, was die breiteren Spreads kosten.

## Aufbau

| Datei | Aufgabe |
| --- | --- |
| `indicators.py` | EMA, ATR, RSI, ADX, Donchian — ohne numpy |
| `model.py` | Kerze, Signal, Position, Trade |
| `config.py` | TOML laden, prüfen, Fingerabdruck bilden |
| `strategy.py` | Regelwerk des Dauerläufers |
| `swing.py` | Regelwerk des Swing-Bots |
| `copier.py` | Signal-Kopierer samt Datei- und HTTP-Quelle |
| `konfluenz.py` | Regelwerk des Konfluenz-Bots |
| `value.py` | Regelwerk des Value-Bots |
| `premarket.py` | Pre-Market-Bericht: Profile, Trend, Text |
| `keyareas.py` | Supply- und Demand-Zonen aus 30 min und 1 h |
| `premarket_bild.py` | der Chart zum Bericht |
| `premarket_versand.py` | Zeitplan und Versand des Berichts |
| `kerzenquelle.py` | 15-min-Kerzen aus MetaTrader oder CSV, in UTC |
| `fibonacci.py` | Bewegungen finden, Fibonacci-Level rechnen |
| `volumenprofil.py` | Seitwärtsphasen, POC, VAH und VAL |
| `zonen.py` | Orderblocks, Angebots- und Nachfragezonen |
| `sitzungen.py` | Sitzungen mit Zeitzone und Sommerzeit |
| `timeframes.py` | 5m und 1h aus Minutenkerzen, Swing-Punkte, Sweeps, FVGs |
| `bots.py` | welcher Bot läuft |
| `risk.py` | Positionsgröße und alle Grenzen |
| `broker.py` | Papierkonto mit Kosten, Schnittstelle für echte Broker |
| `engine.py` | Positionsführung — Backtest und Live teilen sich diesen Code |
| `backtest.py` | Durchlauf über historische Kerzen plus Kennzahlen |
| `journal.py` | Protokoll als JSONL, Ausgabe für die Website |
| `state.py` | Zustand über Neustarts hinweg |
| `runner.py` | Betrieb, Not-Aus, Live-Sperre |
| `report.py` | Lagebericht aus Protokoll, Zustand und Aufgaben |
| `assistant.py` | der Chat-Teil: Werkzeuge, Anweisung, Gesprächsfaden |
| `llm.py` | die beiden Anbieter Gemini und Claude hinter einer Schnittstelle |
| `telegram.py` | Telegram-Anbindung, langer Abruf, Befehle |
| `cli.py` | Kommandozeile |
| `einrichten.py` | Einrichtung: .env anlegen, Token prüfen, Chat-Kennung holen |
| `einrichten.bat`, `starten.bat`, `pruefen.bat` | zum Doppelklicken unter Windows |

Backtest und Live benutzen **dieselbe** `engine.py`. Was der Test prüft, läuft
später auch wirklich so.

## Tests

```bash
python3 -m unittest discover -s tests -t .
```

574 Tests. Sie decken die Indikatoren, jede einzelne Regel aller Bots, die
Zeitrahmen-Aggregation, Swing-Punkte, Sweeps und Lücken, die Risikogrenzen, die
Kostenrechnung des Brokers, die Ausstiegslogik (kein Blick in die Zukunft, Stop
vor Ziel, Trailing nur enger), den Backtest, das Protokollformat und die
Live-Sperre ab.

Beim Kopierer läuft ein Test die ganze Kette: der Dauerläufer handelt, seine
Signale gehen als `signals.json` hinaus, der Kopierer liest sie und spiegelt
jedes einzelne — mit anderem Konto und anderer Größe.

Beim Swing-Bot prüft ein Test ausdrücklich, dass derselbe Einstieg entsteht,
wenn man die Daten vorher abschneidet: der Ablauf wird aus den Kerzen
gerechnet und nicht über Aufrufe angesammelt. Nach einem Neustart handelt der
Bot deshalb genauso wie im Backtest.

## Was dieser Bot nicht ist

Sie sind **kein Versprechen auf Gewinn**. Die Regelwerke sind sauber umgesetzt
und getestet — ob sie auf echten Golddaten Geld verdienen, zeigt erst ein
Backtest auf echten Kursen und danach ein langer Lauf auf dem Papierkonto. Die Zahlen aus
`selftest` und `--synthetic` stammen aus einem Zufallspfad und sagen über den
Markt nichts aus.

Keine Anlageberatung. Der Handel mit Gold und Hebelprodukten kann zum
Totalverlust führen.
