# GoldTraderBen · Gold-Trading-Community auf Telegram

Eine komplette, sauber strukturierte Trading-Community auf Telegram, mit eigenem Bot, der **kostenlos in der Cloud läuft**. Du brauchst **keinen PC**: Alles wird mit iPad oder Handy eingerichtet und bedient.

```
telegram-community/
├── README.md          ← diese Anleitung (Aufbau + Einrichtung)
├── bot/worker.js      ← der komplette Bot (eine Datei)
├── docs/TEXTE.md      ← alle Namen, Beschreibungen & Topic-Texte zum Kopieren
├── docs/ADMIN.md      ← Spickzettel für den Alltag
└── assets/            ← Profilbilder für Kanäle, Gruppe & Bot
```

---

## 1 · So ist die Community aufgebaut

```mermaid
flowchart TD
    F["📂 Ordner-Link<br/>alle Chats mit 1 Klick"] --> N["📣 GoldTraderBen | News<br/>Kanal"]
    F --> S["📈 GoldTraderBen | Signals<br/>Kanal"]
    F --> C["💬 GoldTraderBen | Community<br/>Gruppe mit Topics"]
    B["🤖 GoldTraderBen Bot<br/>läuft auf Cloudflare"] -- postet Signale & Updates --> S
    B -- Willkommen, Briefing, Link-Schutz --> C
    B -- deine Posts --> N
    B -- Startmenü, Regeln, FAQ --> U["👤 Mitglied"]
```

| Chat | Typ | Wer schreibt? | Wofür |
|---|---|---|---|
| 📣 **News** | Kanal | nur du | Ankündigungen, Markt-Updates, Wochenausblick |
| 📈 **Signals** | Kanal | nur du (über den Bot) | Signale mit Entry, Stop, Zielen + Updates |
| 💬 **Community** | Gruppe mit Topics | alle | Austausch, sortiert in Themen |
| 🤖 **Bot** | Bot | – | Startmenü, Regeln, FAQ, Performance, Admin-Werkzeug |
| 📂 **Ordner** | Ordner-Link | – | Ein Link, der alle drei Chats auf einmal hinzufügt |

**Topics in der Community:** 💬 Talk · 📌 Start hier · 👋 Vorstellung · 📈 Signal-Talk · 📊 Chart-Analysen · 📰 Markt & News · 🎓 Education · 🏆 Wins & Losses · ❓ Q&A · ☕ Off-Topic · 🔔 Alerts (optional)

### Was der Bot kann

**Für Mitglieder**
- Startmenü mit allen Links, Regeln, Risikohinweis, FAQ und Performance-Statistik
- Beitrittsanfrage ➜ Bot schickt die Regeln ➜ Mitglied bestätigt ➜ **du** bekommst eine Karte mit ✅ Annehmen / ❌ Ablehnen (auffällige Profile wie Fake-Gurus sind markiert). Mit `/annahme` auf „automatisch“ umschaltbar.
- Begrüßung neuer Mitglieder im Topic „Vorstellung“
- `/regeln`, `/stats`, `/faq`, `/disclaimer`

**Für dich als Admin, alles per Handy**
- `/signal XAUUSD buy 4150 4140 4165 4180` ➜ fertig gestaltetes Gold-Signal mit Pip-Abständen und R-Werten, erst als Vorschau, dann mit einem Tipp gepostet
- Updates per Button unter dem Signal: 🎯 TP1/2/3 · 🛑 SL · ⚖️ BE · ❌ Storno (mit Sicherheitsabfrage). Erscheinen als Antwort direkt unter dem Signal.
- Beliebige Nachricht (Text, Foto, Video, Sprachnachricht) an den Bot schicken ➜ Bot fragt: News, Signals oder Community?
- Automatische Statistik: Trefferquote und Ergebnis in R, pro Monat und gesamt
- Link-Schutz: Fremde Links von Mitgliedern werden gelöscht (TradingView bleibt erlaubt)

**Automatisch**
- ☀️ Gold-Briefing jeden Werktag: XAU/USD-Preis, 24h-Veränderung, wichtige Zeiten (London, US-Daten, NY)
- 📊 Wochenrückblick jeden Freitag im Signals-Kanal
- 🔔 Optional: TradingView-Alerts landen im Topic „Alerts“

---

## 2 · Warum du keinen PC brauchst

Der Bot läuft als **Cloudflare Worker**. Das ist ein kleines Programm, das Cloudflare rund um die Uhr für dich ausführt. Du kopierst den Code einmal im Browser auf dem iPad hinein, fertig.

- **Kosten:** 0 €. Der Gratis-Tarif erlaubt 100.000 Anfragen pro Tag. Eine Community mit mehreren tausend Mitgliedern kommt damit locker aus.
- **Kein Server, kein Update-Stress:** Läuft auch, wenn dein Handy aus ist.
- **Alles im Browser:** Cloudflare funktioniert in Safari auf dem iPad.

---

## 3 · Einrichtung Schritt für Schritt

> Plane etwa 60 Minuten ein. Teil A machst du am besten auf dem Handy, Teil C am iPad. Alle Texte stehen fertig in [`docs/TEXTE.md`](docs/TEXTE.md).

### A · Telegram aufbauen (Handy, ca. 20 Min.)

**A1. News-Kanal**
1. Stift-Symbol ➜ **Neuer Kanal**
2. Name und Beschreibung aus `TEXTE.md` einfügen, Profilbild `assets/news.png` setzen
3. Typ: **Öffentlich** (z. B. `t.me/goldtraderben_news`), damit du ihn überall teilen kannst
4. Kanal-Info ➜ Bearbeiten:
   - **Reaktionen:** nur ausgewählte, z. B. 🔥 👍 🚀 ❤️
   - **Beiträge signieren:** aus

**A2. Signals-Kanal**
1. Wie A1, mit Name, Beschreibung und Bild `assets/signals.png`
2. **Inhalte schützen:** an (verhindert Weiterleiten und Screenshots, damit deine Signale nicht kopiert werden)
3. **Kommentare:** aus. Diskutiert wird im Topic „Signal-Talk“; der Bot hängt dafür einen Button an jedes Signal.

**A3. Community-Gruppe mit Topics**
1. Stift-Symbol ➜ **Neue Gruppe**, Name aus `TEXTE.md`, Bild `assets/community.png`
2. Gruppen-Info ➜ Bearbeiten ➜ **Themen** einschalten
3. Das Topic **„General“** umbenennen in **💬 Talk**
4. Weitere Topics anlegen (Reihenfolge und Symbole stehen in `TEXTE.md`). Pro Topic kannst du eine Farbe oder ein Symbol wählen.
5. In jedes Topic den passenden **ersten Beitrag** aus `TEXTE.md` posten und anpinnen
6. **📌 Start hier** und **🎓 Education** schließen (lange tippen ➜ Thema schließen). Dann können dort nur Admins schreiben.
7. Gruppen-Info ➜ Bearbeiten ➜ **Berechtigungen** für Mitglieder:
   - ✅ Nachrichten, Medien, Sticker, Umfragen senden
   - ❌ Nutzer hinzufügen, Nachrichten anheften, Gruppeninfo ändern, Themen erstellen
8. **Verlauf für neue Mitglieder:** sichtbar

**A4. Ordner-Link (alle Chats mit einem Klick)**
1. Einstellungen ➜ **Chat-Ordner** ➜ Neuer Ordner, Name „GoldTraderBen“
2. News, Signals und Community hinzufügen
3. **Ordner teilen** ➜ Link erstellen (sieht aus wie `t.me/addlist/…`)
4. Diesen Link überall teilen: Bio, Instagram, TikTok, YouTube.

### B · Bot erstellen (Handy, ca. 5 Min.)

1. In Telegram **@BotFather** öffnen ➜ `/newbot`
2. Name: `GoldTraderBen Bot` · Benutzername: z. B. `GoldTraderBenBot` (muss auf `bot` enden)
3. BotFather schickt dir den **Token** (z. B. `7123456789:AAF…`). **Niemandem zeigen!**
4. `/setuserpic` ➜ deinen Bot wählen ➜ `assets/bot.png` senden
5. `/setabouttext` ➜ Text aus `TEXTE.md`

Beschreibung und Befehlsmenü setzt der Bot später selbst.

### C · Bot in die Cloud bringen (iPad, ca. 15 Min.)

**C1. Cloudflare-Konto**
Öffne [dash.cloudflare.com/sign-up](https://dash.cloudflare.com/sign-up) in Safari und registriere dich kostenlos. Eine Domain brauchst du nicht.

**C2. Worker anlegen**
1. Links im Menü: **Workers & Pages** ➜ **Erstellen** (Create)
2. **„Start with Hello World“** wählen, Name z. B. `goldtraderben-bot` ➜ **Deploy**
3. Du bekommst eine Adresse wie `https://goldtraderben-bot.deinname.workers.dev`. **Merken!**

**C3. Code einfügen**
1. **Edit code** (Code bearbeiten)
2. Im Editor alles markieren und löschen
3. Den kompletten Inhalt von [`bot/worker.js`](bot/worker.js) einfügen
   (auf GitHub: Datei öffnen ➜ Kopier-Symbol „Copy raw file“)
4. Oben rechts **Deploy**

**C4. Pflicht-Einstellungen**
Worker ➜ **Settings** ➜ **Variables and Secrets** ➜ **Add**:

| Name | Typ | Wert |
|---|---|---|
| `BOT_TOKEN` | **Secret** | Token von BotFather |
| `WEBHOOK_SECRET` | **Secret** | Ein eigenes Passwort, nur Buchstaben und Zahlen, z. B. `hub8Kq2xLm93` |
| `BRAND_NAME` | Text | `GoldTraderBen` |

Speichern / **Deploy**.

**C5. Bot einschalten**
Öffne in Safari:
```
https://goldtraderben-bot.deinname.workers.dev/setup?key=DEIN_WEBHOOK_SECRET
```
Du siehst eine Checkliste. „Bot-Token“ und „Webhook verbunden“ müssen ✅ sein.

**C6. Dich als Admin eintragen**
1. Deinem Bot in Telegram `/start` und dann `/id` schreiben ➜ du bekommst deine **User-ID**
2. In Cloudflare die Variable `ADMIN_IDS` mit dieser Zahl anlegen (mehrere Admins mit Komma trennen)
3. Die `/setup`-Seite neu laden ➜ „Admin-Menü“ wird ✅

### D · Alles verbinden (ca. 15 Min.)

**D1. Bot zum Admin machen** – in allen drei Chats: Info ➜ Administratoren ➜ Admin hinzufügen ➜ deinen Bot suchen.

| Chat | Rechte für den Bot |
|---|---|
| News & Signals | Nachrichten posten, bearbeiten, löschen · Nutzer einladen |
| Community | Nachrichten löschen · Nutzer einladen · Nachrichten anheften · Themen verwalten |

**D2. IDs herausfinden**
- **Gruppe und Topics:** In der Community `/id` schreiben. Im Topic „Vorstellung“ zeigt `/id` zusätzlich die **Topic-ID**. Wiederhole das in „Markt & News“ (und „Alerts“, falls du TradingView nutzt).
- **Kanäle:** Einen beliebigen Beitrag aus dem Kanal an deinen Bot **weiterleiten** ➜ der Bot zeigt die Kanal-ID.

**D3. Einladungs-Links mit Beitrittsanfrage**
In jedem Chat: Info ➜ Bearbeiten ➜ **Einladungslinks** ➜ **Neuen Link erstellen** ➜ **„Anfrage an Admins“** einschalten.
Jetzt muss jeder neue Nutzer erst beim Bot die Regeln bestätigen und wird dann automatisch reingelassen.
Für das Topic „Signal-Talk“: Topic lange drücken ➜ **Link kopieren**.

**D4. Alles in Cloudflare eintragen**

| Name | Beispiel | Wofür |
|---|---|---|
| `COMMUNITY_GROUP_ID` | `-1002233445566` | Community-Gruppe |
| `SIGNALS_CHANNEL_ID` | `-1001122334455` | Signals-Kanal |
| `NEWS_CHANNEL_ID` | `-1009988776655` | News-Kanal |
| `TOPIC_WELCOME` | `12` | Begrüßungen ➜ Topic „Vorstellung“ |
| `TOPIC_NEWS` | `14` | Morgen-Briefing ➜ „Markt & News“ |
| `TOPIC_ANNOUNCE` | – | Deine Posts in die Gruppe (leer = Topic „Talk“) |
| `TOPIC_ALERTS` | `22` | TradingView-Alerts (optional) |
| `LINK_FOLDER` | `https://t.me/addlist/…` | „📂 Alles beitreten“-Button |
| `LINK_COMMUNITY` | `https://t.me/+…` | Community-Button |
| `LINK_SIGNALS` | `https://t.me/+…` | Signals-Button |
| `LINK_NEWS` | `https://t.me/goldtraderben_news` | News-Button |
| `LINK_SIGNAL_TALK` | `https://t.me/c/…/16` | „💬 Diskutieren“ unter jedem Signal |

Danach `/setup?key=…` neu laden. **Alles sollte ✅ sein.**

### E · Extras einschalten (ca. 5 Min.)

**E1. Statistik & Wochenrückblick (KV-Speicher)**
1. Cloudflare ➜ **Storage & Databases** ➜ **KV** ➜ **Create** ➜ Name `goldtraderben`
2. Dein Worker ➜ **Bindings** ➜ **Add binding** ➜ **KV namespace**
3. Variablenname: `KV` (genau so) ➜ Namespace `goldtraderben` wählen ➜ Speichern

**E2. Automatische Posts (Cron)**
Worker ➜ **Settings** ➜ **Trigger Events** ➜ **Add** ➜ **Cron Triggers**:

| Cron | Was passiert | Uhrzeit (deutsche Zeit) |
|---|---|---|
| `30 6 * * MON-FRI` | ☀️ Morgen-Briefing | 7:30 Uhr im Winter, 8:30 Uhr im Sommer |
| `0 17 * * FRI` | 📊 Wochenrückblick | 18:00 Uhr im Winter, 19:00 Uhr im Sommer |
| `0 7 * * MON` | 🏆 Wochen-Challenge + 🔮 Prognose-Umfrage | 8:00 Uhr im Winter, 9:00 Uhr im Sommer |
| `0 16 * * FRI` | 🔮 Prognose-Auflösung + 🧠 Gold-Quiz | 17:00 Uhr im Winter, 18:00 Uhr im Sommer |

Cloudflare rechnet in UTC, deshalb verschieben sich die deutschen Uhrzeiten mit der Sommerzeit.

**E3. TradingView-Alerts (optional, braucht ein bezahltes TradingView-Abo)**
Beim Alert unter „Benachrichtigungen“ ➜ **Webhook-URL**:
```
https://goldtraderben-bot.deinname.workers.dev/tv?key=DEIN_WEBHOOK_SECRET
```
Die Alert-Nachricht erscheint im Topic „Alerts“.

**E4. Banner im Startmenü (optional)**
Schick `assets/banner.png` als Foto an deinen Bot. Er antwortet mit einer **Bild-ID**. Trag sie als `WELCOME_IMAGE_URL` ein, dann erscheint das Banner über dem Startmenü. (Eine normale Bild-Adresse `https://…` funktioniert auch.)

---

## 4 · Alle Einstellungen

| Variable | Pflicht | Standard | Beschreibung |
|---|---|---|---|
| `BOT_TOKEN` | ✅ Secret | – | Token von @BotFather |
| `WEBHOOK_SECRET` | ✅ Secret | – | Dein Passwort für `/setup` und `/tv` |
| `ADMIN_IDS` | ✅ | – | User-IDs der Admins, mit Komma getrennt |
| `BRAND_NAME` | | `GoldTraderBen` | Dein Community-Name in allen Texten |
| `COMMUNITY_GROUP_ID` / `SIGNALS_CHANNEL_ID` / `NEWS_CHANNEL_ID` | | – | Chat-IDs |
| `TOPIC_WELCOME` / `TOPIC_NEWS` / `TOPIC_ANNOUNCE` / `TOPIC_ALERTS` | | – | Topic-IDs |
| `LINK_FOLDER` / `LINK_COMMUNITY` / `LINK_SIGNALS` / `LINK_NEWS` / `LINK_SIGNAL_TALK` | | – | Links für Buttons |
| `ANTI_LINK` | | `true` | `false` schaltet den Link-Schutz aus |
| `ALLOWED_DOMAINS` | | `tradingview.com` | Erlaubte Link-Domains, mit Komma getrennt |
| `DELETE_JOIN_MESSAGES` | | `true` | Blendet „X ist beigetreten“ aus |
| `BRIEFING` | | `true` | `false` schaltet das Morgen-Briefing aus |
| `WELCOME_IMAGE_URL` | | – | Banner für das Startmenü |
| `CHALLENGE_CHAT_ID` | | – | Kanal oder Gruppe für Challenges, Prognose und Quiz |
| `TOPIC_CHALLENGE` | | – | Optional: Topic-ID, falls die Challenges in ein Thema der Community sollen |
| `ENTRY_ZONE_PIPS` | | `60` | Breite der automatischen Entry-Zone bei Gold in Pips (60 = ±3 $). `0` schaltet sie aus |
| Binding `KV` | | – | Speicher für Statistik und Wochenrückblick |

Die Texte (Regeln, FAQ, Risikohinweis, Begrüßung) stehen ganz oben in `bot/worker.js` im Block `TEXT` und können dort direkt im Cloudflare-Editor angepasst werden.

---

## 5 · Wenn etwas nicht klappt

| Problem | Lösung |
|---|---|
| Bot antwortet gar nicht | `/setup?key=…` öffnen. „Webhook verbunden“ muss ✅ sein. Ist `BOT_TOKEN` richtig? |
| Admin-Befehle fehlen | `ADMIN_IDS` prüfen, dem Bot `/start` schreiben, `/setup` neu laden |
| „Bot ist dort noch kein Admin“ | Schritt D1 wiederholen |
| Signal: „Chat not found“ | `SIGNALS_CHANNEL_ID` prüfen (beginnt mit `-100`) |
| Keine Begrüßung | `COMMUNITY_GROUP_ID` prüfen, Bot braucht das Recht „Nachrichten löschen“ |
| Beitrittsanfrage passiert nichts | Link mit „Anfrage an Admins“ benutzen, Bot braucht „Nutzer einladen“ |
| `/stats` sagt „nicht aktiviert“ | Schritt E1, die Variable muss genau `KV` heißen |
| Token versehentlich geteilt | Bei @BotFather `/revoke`, neuen Token in Cloudflare eintragen, `/setup` neu laden |

---

## 6 · Ausbaustufen für später

- **VIP-Kanal:** Telegram kann Kanal-Abos mit Telegram Stars abrechnen (Einladungslink ➜ „Abo“). So kannst du Premium-Signale verkaufen, ganz ohne eigene Zahlungsabwicklung.
- **Moderations-Bot:** Für Verwarnungen, Flood-Schutz und Sperrlisten kannst du zusätzlich einen fertigen Moderations-Bot wie @MissRose_bot hinzufügen. Schalte dann `ANTI_LINK=false`, damit sich die beiden nicht in die Quere kommen.
- **Geplante Posts:** In Kanälen kannst du jede Nachricht über langes Drücken auf „Senden“ ➜ „Nachricht planen“ zeitversetzt veröffentlichen.

> ⚠️ Rechtlicher Hinweis: Wer Signale gegen Geld anbietet, sollte sich zur Rechtslage (z. B. Anlageberatung, Impressum) beraten lassen. Der Bot fügt jedem Signal automatisch einen Risikohinweis hinzu.
