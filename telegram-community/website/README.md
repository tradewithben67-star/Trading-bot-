# GoldTraderBen – Website & Lot-Rechner

Live: **https://www.goldtraderben.workers.dev**

| Seite | Inhalt |
|---|---|
| `/` | Startseite: Logo, Live-Statistik aus dem Bot, Countdown bis 8. April 2027, Funktionen, Lot-Rechner |
| `/rechner` | Lot-Rechner für Gold – öffnet sich auch als Mini-App im Telegram-Bot (`/rechner` oder Button im Startmenü) |
| `/api/data` | Statistik, Gold-Preis und EUR/USD als JSON (1 Minute zwischengespeichert) |

Läuft als eigener Cloudflare Worker `www` mit demselben KV-Speicher wie der Bot (liest den Schlüssel `signals`).

**Hochladen:** `python3 build.py out.js` setzt Logo und Icon ein, danach `out.js` als Worker `www` hochladen (KV-Binding `KV`, Variable `BOT_USERNAME`).

**Lot-Rechnung:** Risiko € × EUR/USD ÷ (Stop-Abstand in $ × 100) = Lot, abgerundet auf 0,01. 1 Lot = 100 Unzen.
