"""Kommandozeile.

    python -m bengx_bot selftest                  Mechanik auf erfundenen Daten prüfen
    python -m bengx_bot backtest --csv daten.csv  Regelwerk nachrechnen
    python -m bengx_bot backtest --save           Bericht ablegen (Freigabe für live)
    python -m bengx_bot paper --once              einen Durchlauf auf dem Papierkonto
    python -m bengx_bot paper --loop              durchgängig laufen lassen
    python -m bengx_bot report                    Zahlen aus dem Protokoll
    python -m bengx_bot export                    signals.json neu schreiben
    python -m bengx_bot telegram                  den Assistenten in Telegram betreiben
    python -m bengx_bot premarket --sitzung london  Pre-Market-Bericht anzeigen
    python -m bengx_bot pruefen                   prüft Token, Schlüssel und Modelle
    python -m bengx_bot rules                     das Regelwerk im Klartext
    python -m bengx_bot --bot swing rules         das Regelwerk des Swing-Bots
    python -m bengx_bot --bot kopierer rules      das Regelwerk des Kopierers
    python -m bengx_bot --bot konfluenz rules     das Regelwerk des Konfluenz-Bots
    python -m bengx_bot --bot value rules         das Regelwerk des Value-Bots

Welcher Bot läuft, steht in der Konfiguration unter [bot] name und lässt sich
mit --bot überschreiben. Der Dauerläufer arbeitet auf Stundenkerzen, der
Swing-Bot auf Minutenkerzen, aus denen er 5m und 1h selbst rechnet, der
Konfluenz-Bot auf 15-Minuten-Kerzen mit Volumen, und der Kopierer spiegelt
fremde Signale aus einer signals.json.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from dataclasses import asdict
from pathlib import Path

from .backtest import run_backtest
from .config import BOT_NAMEN, Config
from .data import load_csv, synthetic
from .journal import Journal, signals_payload, stats, write_signals
from .runner import LiveGateError, Runner, backtest_path
from .sitzungen import zeitzone


def _load(args) -> Config:
    cfg = Config.load(args.config)
    if getattr(args, "csv", None):
        cfg.data.csv = args.csv
    if getattr(args, "bot", None):
        cfg.bot.name = args.bot
    cfg.validate()
    return cfg


def _candles(cfg: Config, args):
    if getattr(args, "synthetic", None):
        print(f"Erfundene Kerzen ({args.synthetic}) — nur zur Prüfung der Mechanik.\n",
              file=sys.stderr)
        minuten = {"konfluenz": cfg.konfluenz.timeframe_minutes,
                   "value": cfg.value.timeframe_minutes}.get(cfg.bot.name, 60)
        return synthetic(args.synthetic, seed=getattr(args, "seed", 7),
                         minutes=minuten)
    return load_csv(cfg.data.csv, zeitzone(cfg.data.timezone))


def cmd_backtest(args) -> int:
    cfg = _load(args)
    result = run_backtest(cfg, _candles(cfg, args))
    print(result.report())
    if args.signale:
        print("\nSignale:")
        for s in result.signals:
            print(f"  {s['ts'][:16]}  {s['side']:<5}  {s['entry']:.2f}  "
                  f"Stop {s['stop']:.2f}  Ziel {s['target']:.2f}  "
                  f"[{s['result']}]  {s['reason']}")
    if args.save:
        if getattr(args, "synthetic", None):
            print("\nNicht gespeichert: ein Backtest auf erfundenen Daten ist keine "
                  "Freigabe.", file=sys.stderr)
            return 2
        p = backtest_path(cfg)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(result.to_dict(), ensure_ascii=False, indent=2),
                     encoding="utf-8")
        print(f"\nBericht gespeichert: {p}")
    if args.json:
        Path(args.json).write_text(
            json.dumps(result.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Daten geschrieben: {args.json}")
    return 0


def cmd_paper(args) -> int:
    cfg = _load(args)
    runner = Runner(cfg, live=False)
    if args.loop:
        runner.loop(args.interval)
        return 0
    print(json.dumps(runner.tick(), ensure_ascii=False, indent=2))
    return 0


def cmd_live(args) -> int:
    cfg = _load(args)
    try:
        Runner(cfg, live=True)
    except LiveGateError as exc:
        print(f"Live-Betrieb gesperrt.\n\n{exc}", file=sys.stderr)
        return 3
    return 0


def cmd_report(args) -> int:
    cfg = _load(args)
    trades = Journal(cfg.live.journal).load()
    if not trades:
        print("Noch keine Trades im Protokoll.")
        return 0
    s = stats(trades)
    pct = lambda v: "—" if v is None else f"{v * 100:.1f} %"
    print(f"Trades          {s['trades']}  ({s['wins']} Plus, {s['losses']} Minus)")
    print(f"Trefferquote    {pct(s['winrate'])}")
    print(f"Pips gesamt     {s['total_pips']:+.1f}")
    print(f"Ergebnis        {s['net_pnl']:+.2f}")
    print(f"Profitfaktor    {s['profit_factor']}")
    print(f"Erwartungswert  {s['expectancy_r']} R je Trade")
    return 0


def cmd_export(args) -> int:
    cfg = _load(args)
    trades = Journal(cfg.live.journal).load()
    out = args.out or str(Path(cfg.live.journal).parent / cfg.live.signals_out)
    p = write_signals(out, signals_payload(trades, pip=cfg.market.pip))
    print(f"{len(trades)} Signale geschrieben: {p}")
    return 0


def _rules_swing(cfg: Config) -> str:
    w, r = cfg.swing, cfg.risk
    return (f"""Swing — Regelwerk {cfg.fingerprint()}

Vier Stufen, jede auf ihrem Zeitrahmen, jede mit einer Frist:

  1h  Liquidität abgeräumt
      Eine Stundenkerze sticht unter das jüngste offene Swing-Tief
      (Fraktal {w.swing_lookback_h1}) und schließt wieder darüber.
      Short spiegelbildlich. Danach {w.continuation_window_minutes} Minuten Zeit für:

  5m  Fortsetzungskerze
      Körper mindestens {w.min_continuation_body:.0%} der Spanne, Schluss über dem
      Hoch der Vorkerze (Short: unter dem Tief).
      Danach {w.trigger_window_minutes} Minuten Zeit für:

  1m  Struktur oder Lücke
      Bruch der Struktur (Schluss über dem letzten bestätigten Swing-Hoch,
      Fraktal {w.swing_lookback_m1}) oder eine Fair-Value-Gap ab {w.min_gap_pips:g} Pips.
      Danach {w.entry_window_minutes} Minuten Zeit für:

  1m  Einstieg
      {"Pullback in die Lücke, Limit bei " + format(w.entry_fill, ".0%") + " der Gap" if w.allow_pullback else "Pullback: aus"}
      {"IFVG: Schluss durch eine gegenläufige Lücke, Einstieg zum Schluss" if w.allow_ifvg else "IFVG: aus"}

Läuft eine Frist ab oder kommt ein neuer Sweep, beginnt alles von vorn.

Nach dem Einstieg:
  Stop         {w.stop_source} + {w.stop_buffer_pips:g} Pips Puffer,
               erlaubt zwischen {w.min_stop_pips:g} und {w.max_stop_pips:g} Pips
  Teilziel     {w.partial_r:g} R, dort {w.partial_fraction:.0%} raus, Rest auf Einstand
  Endziel      {"das abgeräumte Niveau" if w.target_mode == "liquidity" else format(w.target_r, "g") + " R"}
  Trailing     {w.trail_atr:g} × ATR, nur enger
  Haltedauer   höchstens {w.max_hold_minutes} Minuten
  Handelszeit  {w.session_start_hour:02d}:00 bis {w.session_end_hour:02d}:00 UTC,
               freitags bis {w.friday_cutoff_hour:02d}:00

Risiko (steht über der Strategie):
  je Trade     {r.risk_per_trade:.2%} des Kontos
  Positionen   höchstens {r.max_positions} gleichzeitig
  Tagesverlust Schluss ab {r.daily_loss_limit:.1%}
  Drawdown     ab {r.drawdown_halve:.1%} halbe Größe, ab {r.drawdown_stop:.1%} kein Einstieg
  Not-Aus      Datei {cfg.live.killswitch_file} anlegen

Der Swing-Bot braucht Minutenkerzen: 5m und 1h rechnet er selbst daraus.""")


def _rules_copy(cfg: Config) -> str:
    c, r = cfg.copy, cfg.risk
    quelle = c.url if c.source == "http" else c.path
    return (f"""Signal-Kopierer — Regelwerk {cfg.fingerprint()}

Er denkt sich nichts aus. Er liest Bens Signale und spiegelt sie.

  Quelle       {c.source}: {quelle}
  Format       dieselbe signals.json, die die Website im Bereich G liest

Übernommen wird:
  Richtung     eins zu eins
  Stop         {"Bens Stop" if c.follow_stop else f"eigener, {c.fallback_stop_atr:g} × ATR"}
  Ziel         {"Bens Ziel" if c.follow_target else "keins, es gilt nur der Stop"}
  Ausstieg     {"mitschließen, sobald Ben schließt" if c.close_with_source else "nur eigener Stop und eigenes Ziel"}

Nicht übernommen wird:
  Größe        aus dem eigenen Konto: {r.risk_per_trade:.2%} Risiko je Trade.
               Bens Größe passt auf Bens Konto, nicht auf deins.
  Nachlaufen   {"nur innerhalb von " + format(c.max_slippage_pips, "g") + " Pips um Bens Kurs" if c.entry_mode == "limit" else "Einstieg zum aktuellen Kurs (market)"}

Ausgelassen wird ein Signal, wenn:
  * es älter als {c.max_age_minutes:g} Minuten ist
  * der Kurs zu weit weggelaufen ist
  * es beim Eintreffen schon geschlossen war
  * der Stop-Abstand außerhalb von {c.min_stop_pips:g} bis {c.max_stop_pips:g} Pips liegt
  * Bens Stop auf der falschen Seite des eigenen Einstiegs läge

Dazu gelten alle Risikogrenzen: höchstens {r.max_positions} Positionen,
{r.daily_loss_limit:.1%} Tagesverlust, Drawdown-Bremse ab {r.drawdown_halve:.1%},
kein Einstieg ab {r.drawdown_stop:.1%}, Not-Aus über {cfg.live.killswitch_file}.""")


def _rules_value(cfg: Config) -> str:
    v, r = cfg.value, cfg.risk
    return (f"""Value — Regelwerk {cfg.fingerprint()}

{v.timeframe_minutes}-Minuten-Kerzen mit Volumen, alle Uhrzeiten in New York.
Der Handelstag beginnt um 18:00.

1. Ausbruch ({v.breakout_window[0]} bis {v.breakout_window[1]})
  Profil       Volumen von 18:00 bis {v.profile_until}, Wertbereich {v.value_area:.0%}
  Einstieg     eine Kerze schließt über dem VAH (long) oder unter dem VAL (short)
  Filter       der Tag ist schon {v.breakout_trend_atr:g} × ATR in diese Richtung gelaufen
  Stop         {v.breakout_stop_atr:g} × ATR, mindestens {v.breakout_min_stop_pips:g} Pips
  Ziel         {v.breakout_rr:g} R, höchstens {v.breakout_max_hold_bars} Kerzen

2. Rücksetzer ({v.pullback_window[0]} bis {v.pullback_window[1]})
  Richtung     laufender POC über dem von gestern: nur long, darunter: nur short
  Einstieg     Rücklauf an POC oder VAH/VAL von gestern oder den laufenden POC,
               die Kerze dreht dort und schließt wieder auf der Trendseite
  Stop         {v.pullback_stop_atr:g} × ATR, mindestens {v.pullback_min_stop_pips:g} Pips
  Ziel         {v.pullback_rr:g} R, höchstens {v.pullback_max_hold_bars} Kerzen
  Je Level     höchstens einmal am Tag

Für beide: eine Position zur Zeit, höchstens {v.max_trades_per_day} Trades am Tag,
{v.flat_at} ist alles zu.

Risiko (steht über der Strategie):
  je Trade     {r.risk_per_trade:.2%} des Kontos
  Tagesverlust Schluss ab {r.daily_loss_limit:.1%}
  Drawdown     ab {r.drawdown_halve:.1%} halbe Größe, ab {r.drawdown_stop:.1%} kein Einstieg
  Not-Aus      Datei {cfg.live.killswitch_file} anlegen""")


def _rules_konfluenz(cfg: Config) -> str:
    k, r = cfg.konfluenz, cfg.risk
    stop = k.stop_level + k.stop_buffer
    davor = [x for x in sorted(k.fib_ratios) if x < k.stop_level]
    geht = [x for x in davor if x / (stop - x) >= k.min_rr]
    einstieg = ", ".join(f"{x:g}" for x in geht) or "keinem Level"
    if zu_nah := [x for x in davor if x not in geht]:
        einstieg += (f"\n               ({', '.join(f'{x:g}' for x in zu_nah)} "
                     f"erreicht mit diesem Stop nie 1:{k.min_rr:g})")
    tol = (f"{k.tolerance:g} × ATR" if k.tolerance_mode == "atr"
           else f"{k.tolerance:.1%} der Bewegung")
    phasen = ("Seitwärtsphasen in der Bewegung" if k.profile_source == "leg"
              else f"letzten {k.max_profiles} Seitwärtsphasen")
    sitzungen = "\n".join(
        f"               {n}: {t}{'' if n in k.trade_sessions else '  (kein Einstieg)'}"
        for n, t in k.sessions.items())
    return (f"""Konfluenz — Regelwerk {cfg.fingerprint()}

Gehandelt wird nur, wo ein Fibonacci-Level auf ein Volumenlevel trifft:

  Bewegung     die letzte ab {k.min_leg_atr:g} × ATR und die davor,
               höchstens {k.max_leg_age_bars} Kerzen alt
  Fibonacci    Einstieg an {einstieg}
  Volumen      POC, VAH, VAL ({k.value_area:.0%}) der {phasen}
               (ab {k.phase_min_bars} Kerzen, Schlusskurse in {k.phase_max_atr:g} × ATR)
  Konfluenz    höchstens {tol} auseinander
  Zone/OB      {"Pflicht" if k.zone_required else "erhöht nur die Punktzahl"}, mindestens {k.min_score:g} Punkte
  Richtung     in Richtung der Bewegung, nie long und short zugleich

Der Trade:
  Einstieg     Limit auf dem Fibonacci-Level
  Stop         hinter {k.stop_level:g}, Puffer {k.stop_buffer:.1%} der Bewegung,
               erlaubt zwischen {k.min_stop_pips:g} und {k.max_stop_pips:g} Pips
  Einstand     Stop auf Einstieg {f"ab {k.breakeven_pips:g} Pips" if k.breakeven_pips else "aus"}
  Teilgewinn   {f"{k.partial_fraction:.0%} raus bei {k.partial_pips:g} Pips" if k.partial_fraction else "aus"}
  Ziel         das Ende der Bewegung, dort der Rest raus
  CRV          mindestens 1:{k.min_rr:g}, sonst kein Trade
  Haltedauer   höchstens {k.max_hold_bars} Kerzen, freitags bis {k.friday_cutoff_hour:02d}:00 UTC
  Je Bewegung  höchstens ein Trade
  Sitzungen
{sitzungen}

Risiko (steht über der Strategie):
  je Trade     {r.risk_per_trade:.2%} des Kontos
  Positionen   höchstens {r.max_positions} gleichzeitig
  Tagesverlust Schluss ab {r.daily_loss_limit:.1%}
  Drawdown     ab {r.drawdown_halve:.1%} halbe Größe, ab {r.drawdown_stop:.1%} kein Einstieg
  Not-Aus      Datei {cfg.live.killswitch_file} anlegen

Der Bot braucht {k.timeframe_minutes}-Minuten-Kerzen mit Volumen.""")


def _rules_main(cfg: Config) -> str:
    s, r = cfg.strategy, cfg.risk
    return (f"""Dauerläufer — Regelwerk {cfg.fingerprint()}

Ein Signal entsteht nur, wenn alles zugleich zutrifft:
  Trend        Kurs über EMA({s.trend_ema}) und EMA steigt über {s.trend_slope_bars} Kerzen
               (für Short jeweils umgekehrt)
  Stärke       ADX({s.adx_period}) mindestens {s.adx_min:g}
  Volatilität  ATR({s.atr_period}) zwischen {s.min_atr_pips:g} und {s.max_atr_pips:g} Pips
  Handelszeit  {s.session_start_hour:02d}:00 bis {s.session_end_hour:02d}:00 UTC,
               freitags nur bis {s.friday_cutoff_hour:02d}:00, nie am Wochenende
  Ausbruch     Schluss über dem Hoch der letzten {s.breakout} Kerzen (Short: unter dem Tief)

Nach dem Einstieg:
  Stop         {s.stop_atr:g} × ATR vom Einstieg
  Teilziel     {s.partial_r:g} R, dort {s.partial_fraction:.0%} raus, Rest auf Einstand
  Trailing     danach {s.trail_atr:g} × ATR vom Extrem, nur enger, nie weiter
  Zeitstop     nach {s.time_stop_bars} Kerzen ohne Entscheidung
  Wochenende   freitags ab {s.friday_cutoff_hour:02d}:00 UTC alles glatt

Risiko (steht über der Strategie):
  je Trade     {r.risk_per_trade:.2%} des Kontos
  Positionen   höchstens {r.max_positions} gleichzeitig
  Tagesverlust Schluss ab {r.daily_loss_limit:.1%}
  Drawdown     ab {r.drawdown_halve:.1%} halbe Größe, ab {r.drawdown_stop:.1%} kein Einstieg
  Pause        {s.cooldown_bars} Kerzen nach {s.cooldown_after_losses} Verlusten in Folge
  Not-Aus      Datei {cfg.live.killswitch_file} anlegen — alles zu, nichts Neues""")


def rules_for(config: Config, name: str | None = None) -> str:
    """Das Regelwerk eines Bots als Text — benutzt von der Kommandozeile und
    von der Telegram-Anbindung."""
    gewaehlt = (name or config.bot.name).lower()
    if gewaehlt == "kopierer":
        return _rules_copy(config)
    if gewaehlt == "swing":
        return _rules_swing(config)
    if gewaehlt == "konfluenz":
        return _rules_konfluenz(config)
    if gewaehlt == "value":
        return _rules_value(config)
    if gewaehlt == "dauerlaeufer":
        return _rules_main(config)
    raise ValueError(f"Unbekannter Bot: {name!r} "
                     f"(erlaubt: {', '.join(BOT_NAMEN)})")


def cmd_rules(args) -> int:
    cfg = _load(args)
    print(rules_for(cfg))
    return 0


def cmd_premarket(args) -> int:
    """Druckt den Bericht. Verschickt nichts."""
    import os
    from datetime import datetime, timedelta, timezone

    from . import premarket
    from .kerzenquelle import SPANNE, CsvQuelle, quelle_aus
    from .telegram import load_env_file

    cfg = _load(args)
    jetzt = datetime.now(timezone.utc)
    if args.jetzt:
        jetzt = datetime.fromisoformat(args.jetzt)
        if jetzt.tzinfo is None:
            jetzt = jetzt.replace(tzinfo=timezone.utc)
        jetzt = jetzt.astimezone(timezone.utc)
    minuten = cfg.premarket.timeframe_minutes
    if args.csv:
        # Wie die CSV-Quelle, aber für jeden Zeitpunkt in der Datei.
        quelle = CsvQuelle(cfg.data.csv, cfg.data.timezone)
        candles = quelle._zusammenfassen([
            c for c in load_csv(cfg.data.csv, zeitzone(cfg.data.timezone))
            if jetzt - SPANNE <= c.ts < jetzt])
    else:
        umgebung = {**load_env_file(args.env or ".env"),
                    **{k: v for k, v in os.environ.items() if v}}
        try:
            candles = quelle_aus(cfg, umgebung).laden()
        except ConnectionError as exc:
            print(f"Keine Kursdaten: {exc}", file=sys.stderr)
            return 1
    candles = [c for c in candles if c.ts + timedelta(minutes=minuten) <= jetzt]
    pm = premarket.berechnen(candles, args.sitzung, jetzt, cfg.premarket)
    print(premarket.text(pm))
    if args.bild:
        from . import premarket_bild
        png = premarket_bild.zeichnen(pm, candles, cfg.premarket)
        if not png:
            print("Kein Bild entstanden. Fehlt Pillow? pip install pillow",
                  file=sys.stderr)
            return 1
        ziel = Path(args.bild)
        ziel.parent.mkdir(parents=True, exist_ok=True)
        ziel.write_bytes(png)
        print(f"Bild: {ziel}", file=sys.stderr)
    return 0


def _premarket_versand(cfg: Config, umgebung: dict[str, str], netz, chat_id: str):
    """Der Versand oder None. Ohne ihn läuft der Bot trotzdem."""
    try:
        from .kerzenquelle import quelle_aus
        from .premarket_versand import NAMEN, Versand

        quelle = quelle_aus(cfg, umgebung)
        pfad = getattr(quelle, "pfad", None)
        if pfad is not None and not Path(pfad).exists():
            raise ValueError(f"MT5=1 ist nicht gesetzt und {pfad} gibt es nicht")
        versand = Versand(cfg, quelle, netz, chat_id)
        if not versand.erlaubt():
            raise ValueError("TELEGRAM_CHAT_ID muss dein eigener Chat sein, "
                             "keine Gruppe")
        zeiten = [f"{NAMEN[s]} {t:%d.%m. %H:%M} ({t.tzinfo})"
                  for s, t in versand.naechste_zeiten()]
        print("Pre-Market: " + (", ".join(zeiten) or "nur auf /premarket")
              + f", Kurse aus {quelle.name}", file=sys.stderr)
        return versand
    except Exception as exc:
        print(f"Pre-Market: aus, {exc}", file=sys.stderr)
        return None


def cmd_telegram(args) -> int:
    import os

    from .gruppen import GruppenSettings, Verteiler
    from .mt5bruecke import Bruecke, BrueckeSettings, EchtesMT5
    from .telegram import (HttpTransport, TelegramBot, TelegramSettings,
                           load_env_file)

    cfg = _load(args)
    datei = load_env_file(args.env or ".env")
    umgebung = {**datei, **{k: v for k, v in os.environ.items() if v}}
    tg = TelegramSettings.from_env(umgebung)

    if not tg.token:
        print(
            "Es fehlt TELEGRAM_TOKEN.\n\n"
            "1. In Telegram @BotFather schreiben, /newbot, Namen vergeben.\n"
            "2. Den Token in bot/.env eintragen:  TELEGRAM_TOKEN=123456:ABC...\n"
            "3. Diesen Befehl noch einmal starten und dem Bot schreiben;\n"
            "   er nennt dir deine Chat-Kennung für TELEGRAM_CHAT_ID.\n\n"
            "Vorlage: .env.example. Die Datei gehört nicht ins Repository.",
            file=sys.stderr)
        return 1

    netz = HttpTransport(tg.token)
    verteiler = Verteiler(GruppenSettings.from_env(umgebung), netz,
                          pip=cfg.market.pip)

    if not tg.chat_id:
        print("TELEGRAM_CHAT_ID ist leer — der Bot nennt dir beim ersten "
              "Schreiben deine Kennung und antwortet sonst nichts.", file=sys.stderr)

    gruppen = verteiler.gruppen()
    print("Gruppen: " + (", ".join(
        f"{g.name} ({'sofort' if not g.verzug else str(g.verzug // 60) + ' min'})"
        for g in gruppen) if gruppen else
        "keine — TELEGRAM_INNER_CHAT_ID / TELEGRAM_VIP_CHAT_ID fehlen"),
        file=sys.stderr)
    if gruppen and verteiler.settings.rueckblick_um:
        print(f"Rückblick täglich um {verteiler.settings.rueckblick_um}",
              file=sys.stderr)

    # MetaTrader: nur wenn eingeschaltet. Beim Start gilt alles, was
    # ohnehin offen ist, als bekannt — sonst rauschen beim ersten Mal
    # saemtliche laufenden Positionen als frische Signale raus.
    bruecke = None
    bs = BrueckeSettings.from_env(umgebung)
    if bs.an:
        try:
            bruecke = Bruecke(EchtesMT5(), bs)
            offen = bruecke.gleichstand()
            konto = bruecke.konto()
            print(f"MetaTrader: verbunden, {offen} offene Position(en) "
                  "gelten als bekannt"
                  + ("" if not bs.ohne_rueckfrage else ", Versand OHNE Rückfrage"),
                  file=sys.stderr)
            # Welches Konto gelesen wird, soll man sehen, ohne danach zu
            # suchen — es ist einfach das im Terminal angemeldete.
            print(f"   Konto: {konto if konto else 'konnte ich nicht lesen'}",
                  file=sys.stderr)
        except RuntimeError as exc:
            print(f"MetaTrader: {exc}", file=sys.stderr)
            bruecke = None
    else:
        print("MetaTrader: aus (MT5=1 in bot/.env schaltet es ein)",
              file=sys.stderr)

    versand = _premarket_versand(cfg, umgebung, netz, tg.chat_id)
    bot = TelegramBot(cfg, tg, netz, verteiler, bruecke, versand)
    if args.once:
        print(f"{bot.poll_once()} Nachricht(en) verarbeitet.")
        return 0
    try:
        bot.run()
    except KeyboardInterrupt:
        print("\nBeendet.")
    return 0


def cmd_pruefen(args) -> int:
    """Sagt, was wirklich geht — mit den echten Meldungen der Anbieter."""
    import os

    from .gruppen import GruppenSettings, Verteiler
    from .telegram import HttpTransport, TelegramSettings, load_env_file

    cfg = _load(args)
    datei = load_env_file(args.env or ".env")
    umgebung = {**datei, **{k: v for k, v in os.environ.items() if v}}

    print("BENGX — Prüfung")
    print("=" * 40)
    # Gesammelt, damit am Ende ein Rückgabewert steht, auf den sich eine
    # Startdatei verlassen kann.
    fehlt: list[str] = []
    print(f"\nEinstellungen aus: {args.env or '.env'}"
          f"{' (nicht gefunden)' if not datei else ''}")

    # 1. Telegram
    tg = TelegramSettings.from_env(umgebung)
    print("\n1. Telegram")
    if not tg.token:
        print("   Kein TELEGRAM_TOKEN. Erst einrichten.py laufen lassen.")
        fehlt.append("der Telegram-Token")
    else:
        try:
            antwort = HttpTransport(tg.token, timeout=15).call("getMe", {})
            name = (antwort.get("result") or {}).get("username", "?")
            print(f"   Token gilt. Der Bot heißt @{name}.")
        except ConnectionError as exc:
            print(f"   Token wird nicht angenommen: {exc}")
            fehlt.append("ein gültiger Telegram-Token")
    print(f"   Chat-Kennung: {tg.chat_id or 'fehlt — der Bot nennt sie dir'}")
    if not tg.chat_id:
        fehlt.append("deine Chat-Kennung")

    # 2. Gruppen
    print("\n2. Gruppen")
    verteiler = Verteiler(GruppenSettings.from_env(umgebung),
                          HttpTransport(tg.token or "x", timeout=15),
                          pip=cfg.market.pip)
    gruppen = verteiler.gruppen()
    if not gruppen:
        print("   Keine eingerichtet. Ohne Gruppen kann nichts gepostet werden.")
        fehlt.append("mindestens eine Gruppe")
    else:
        for g in gruppen:
            wann = "sofort" if not g.verzug else f"nach {g.verzug // 60} min"
            print(f"   {g.name}: {g.chat_id}, {wann}")
        fenster = ", ".join(f"{n} {vo // 60:02d}:{vo % 60:02d}–{b // 60:02d}:{b % 60:02d}"
                            for _, n, vo, b in verteiler.fenster())
        print(f"   Gratis-Signale je Sitzung: {fenster or 'keine Fenster gesetzt'}")
        print(f"   Rückblick täglich um: "
              f"{verteiler.settings.rueckblick_um or 'aus'}")

    # 3. MetaTrader
    from .mt5bruecke import BrueckeSettings
    bs = BrueckeSettings.from_env(umgebung)
    print("\n3. MetaTrader")
    if not bs.an:
        print("   aus — MT5=1 in bot/.env schaltet es ein")
    else:
        try:
            from .mt5bruecke import EchtesMT5
            quelle = EchtesMT5()
            offen = len(quelle.positionen())
            print(f"   verbunden, {offen} offene Position(en)")
            konto = quelle.konto()
            print(f"   Konto: {konto if konto else 'konnte ich nicht lesen'}")
        except RuntimeError as exc:
            print(f"   {exc}")
            fehlt.append("eine Verbindung zu MetaTrader")
        print("   Versand: " + ("OHNE Rückfrage" if bs.ohne_rueckfrage
                                else "mit Rückfrage"))

    # 4. Handelsbot
    print("\n4. Handelsbot")
    print(f"   Regelwerk: {cfg.bot.name}")
    p = Path(cfg.live.killswitch_file)
    print(f"   Not-Aus: {'GESETZT — es wird nicht gehandelt' if p.exists() else 'nicht gesetzt'}")

    print("\n" + "=" * 40)
    if fehlt:
        print("Noch nicht startklar. Es fehlt:")
        for was in dict.fromkeys(fehlt):
            print(f"  - {was}")
        print("\nMach ein Foto von diesem Fenster und schick es Claude.")
        print()
        return 1
    print("Alles da. Der Bot ist startklar.")
    print()
    return 0


def cmd_selftest(args) -> int:
    import tempfile

    from .copier import FileSource, Kopierer

    print("Selbsttest auf erfundenen Daten — kein Aussagewert über den Markt.\n")
    ok = True
    first = None
    for name, bars, seed in (("dauerlaeufer", 3000, 3), ("swing", 30000, 9),
                             ("konfluenz", 6000, 3), ("value", 12000, 3)):
        cfg = Config()
        cfg.bot.name = name
        cfg.validate()
        minuten = {"konfluenz": cfg.konfluenz.timeframe_minutes,
                   "value": cfg.value.timeframe_minutes}.get(name, 1)
        result = run_backtest(cfg, synthetic(bars, seed=seed, minutes=minuten))
        print(result.report())
        print()
        ok = ok and result.bars == bars
        if first is None:
            first = result

    # Der Kopierer bekommt die Signale des ersten Laufs zu sehen.
    candles = synthetic(3000, seed=3, minutes=1)
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "signals.json"
        write_signals(path, signals_payload(first.trades, pip=0.1))
        cfg = Config()
        cfg.bot.name = "kopierer"
        cfg.copy.path = str(path)
        cfg.risk.start_equity = 2000.0
        cfg.validate()
        copy = run_backtest(cfg, candles, strategy=Kopierer(cfg, FileSource(path)))
        print(copy.report())
        print()
        same = len(copy.trades) == len(first.trades)
        print(f"Kopiert: {len(copy.trades)} von {len(first.trades)} Signalen",
              "— vollständig" if same else "— unvollständig")
        ok = ok and same

    print("\nMechanik:", "läuft" if ok else "FEHLER")
    return 0 if ok else 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="bengx_bot",
        description="BENGX Dauerläufer — regelbasierter Bot für XAU/USD",
    )
    p.add_argument("--config", help="Pfad zur TOML-Konfiguration")
    p.add_argument("--bot", choices=BOT_NAMEN,
                   help="welcher Bot (überschreibt bot.name)")
    p.add_argument("--log", choices=("debug", "info", "warning", "error"),
                   default="warning",
                   help="wie viel ins Protokoll auf stderr geht (Standard: warning)")
    sub = p.add_subparsers(dest="command", required=True)

    b = sub.add_parser("backtest", help="Regelwerk über historische Kerzen rechnen")
    b.add_argument("--csv", help="Kursdatei (überschreibt data.csv)")
    b.add_argument("--synthetic", type=int, metavar="N",
                   help="statt echter Daten N erfundene Kerzen (nur zur Prüfung)")
    b.add_argument("--seed", type=int, default=7)
    b.add_argument("--save", action="store_true",
                   help="Bericht ablegen; nur damit ist der Live-Betrieb freigegeben")
    b.add_argument("--signale", action="store_true",
                   help="jedes Signal mit Grund auflisten")
    b.add_argument("--json", help="Ergebnis zusätzlich als JSON schreiben")
    b.set_defaults(func=cmd_backtest)

    pa = sub.add_parser("paper", help="auf dem Papierkonto handeln")
    pa.add_argument("--csv")
    pa.add_argument("--once", action="store_true", help="einmal durchlaufen (Standard)")
    pa.add_argument("--loop", action="store_true", help="durchgängig laufen")
    pa.add_argument("--interval", type=int, help="Sekunden zwischen den Durchläufen")
    pa.set_defaults(func=cmd_paper)

    li = sub.add_parser("live", help="echtes Geld (gesperrt, solange etwas fehlt)")
    li.add_argument("--csv")
    li.set_defaults(func=cmd_live)

    sub.add_parser("report", help="Zahlen aus dem Protokoll").set_defaults(func=cmd_report)

    ex = sub.add_parser("export", help="signals.json für die Website schreiben")
    ex.add_argument("--out")
    ex.set_defaults(func=cmd_export)

    tg = sub.add_parser("telegram", help="den Assistenten in Telegram betreiben")
    tg.add_argument("--env", help="Datei mit den Zugangsdaten (Standard: .env)")
    tg.add_argument("--once", action="store_true",
                    help="einmal abrufen statt dauerhaft zu laufen")
    tg.set_defaults(func=cmd_telegram)

    pm = sub.add_parser("premarket",
                        help="Pre-Market-Bericht anzeigen, verschickt nichts")
    pm.add_argument("--sitzung", choices=("london", "newyork"), required=True)
    pm.add_argument("--csv", help="Kursdatei statt der eingestellten Quelle")
    pm.add_argument("--jetzt", metavar="ISO",
                    help="Zeitpunkt des Berichts, ohne Zone in UTC")
    pm.add_argument("--bild", metavar="DATEI", help="Bild als PNG speichern")
    pm.add_argument("--env", help="Datei mit den Zugangsdaten (Standard: .env)")
    pm.set_defaults(func=cmd_premarket)

    pr = sub.add_parser("pruefen", help="prüft Token, Schlüssel und Modelle")
    pr.add_argument("--env", help="Datei mit den Zugangsdaten (Standard: .env)")
    pr.add_argument("--schnell", action="store_true",
                    help="die Modelle nicht einzeln anfragen")
    pr.set_defaults(func=cmd_pruefen)

    sub.add_parser("rules", help="Regelwerk im Klartext").set_defaults(func=cmd_rules)
    sub.add_parser("selftest", help="Mechanik auf erfundenen Daten prüfen").set_defaults(
        func=cmd_selftest)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=args.log.upper(), stream=sys.stderr,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    try:
        return args.func(args)
    except (LiveGateError, FileNotFoundError, ValueError) as exc:
        print(f"Abbruch: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
