"""Die Maschine: aus Kerze wird Signal, aus Signal wird Position, aus Position
wird irgendwann ein Trade. Backtest und Live-Betrieb benutzen genau diesen Code —
damit der Test prüft, was später wirklich läuft.
"""

from __future__ import annotations

from typing import Callable, Sequence

from .broker import PaperBroker
from .config import Config
from .model import Candle, ExitReason, Position, Side, Signal, Trade
from .risk import RiskManager
from .strategy import Context, Dauerlaeufer


class TradeEngine:
    def __init__(self, config: Config, strategy: Dauerlaeufer,
                 risk: RiskManager, broker: PaperBroker,
                 on_event: Callable[[str, dict], None] | None = None) -> None:
        self.cfg = config
        self.strategy = strategy
        self.risk = risk
        self.broker = broker
        self.on_event = on_event or (lambda kind, data: None)
        self.rejections: dict[str, int] = {}
        # Kennungen schon eröffneter Signale — eine zweite Position auf
        # dasselbe Signal gibt es nie, auch nicht nach einem Neustart.
        self.gehandelt: set[str] = set()

    # ---- Ausstiege -----------------------------------------------------
    def _trail_for(self, pos: Position, atr: float) -> float:
        """Nachgezogener Stop im Abstand von `trail_atr` ATR vom Extrem."""
        d = self.cfg.strategy.trail_atr * atr
        if pos.side is Side.LONG:
            return pos.high_water - d
        return pos.low_water + d

    def _manage(self, candles: Sequence[Candle], ctx: Context, i: int) -> list[Trade]:
        candle = candles[i]
        atr = ctx.atr[i]
        closed: list[Trade] = []
        p = self.strategy.exit_rules()

        for pos in list(self.broker.positions):
            if pos.opened_bar >= i:          # in dieser Kerze erst eröffnet
                continue
            pos.mark(candle.high, candle.low)
            long = pos.side is Side.LONG
            held = i - pos.opened_bar

            # 1. Stop zuerst. Liegen Stop und Ziel in derselben Kerze, gilt der
            #    Stop — wir wissen nicht, was zuerst kam, und rechnen uns nicht reich.
            hit_stop = candle.low <= pos.stop if long else candle.high >= pos.stop
            if hit_stop:
                am_einstand = p.breakeven_pips > 0 and pos.stop == pos.entry
                reason = (ExitReason.TRAIL if pos.partial_done or am_einstand
                          else ExitReason.STOP)
                kurs = pos.stop
                if getattr(self.strategy, "stop_mit_luecke", False):
                    # Eröffnet die Kerze schon hinter dem Stop, gibt es den
                    # Stopkurs nicht mehr, nur noch den schlechteren.
                    kurs = (min if long else max)(kurs, candle.open)
                trade = self.broker.close(pos, kurs, candle.ts, reason)
                closed.append(trade)
                continue

            # 2. Teilziel: die Hälfte raus, Rest auf Einstand absichern.
            if not pos.partial_done and p.partial_fraction > 0:
                hit_target = candle.high >= pos.target if long else candle.low <= pos.target
                if hit_target:
                    self.broker.reduce(pos, p.partial_fraction, pos.target)
                    pos.stop = max(pos.stop, pos.entry) if long else min(pos.stop, pos.entry)
                    self.on_event("partial", {"id": pos.id, "price": pos.target})

            # 2b. Weit genug im Plus: Stop auf Einstand. Er gilt ab der nächsten
            #     Kerze, denn die Reihenfolge innerhalb dieser kennt niemand.
            if p.breakeven_pips > 0:
                weg = (candle.high - pos.entry if long else pos.entry - candle.low)
                if weg >= p.breakeven_pips * self.broker.pip:
                    pos.stop = (max if long else min)(pos.stop, pos.entry)

            # 3. Endziel: wenn eines gesetzt ist und erreicht wird, ist der
            #    Trade fertig — der Rest geht zum Zielkurs raus.
            if pos.final_target is not None:
                hit_final = (candle.high >= pos.final_target if long
                             else candle.low <= pos.final_target)
                if hit_final:
                    trade = self.broker.close(pos, pos.final_target, candle.ts,
                                              ExitReason.TARGET)
                    closed.append(trade)
                    continue

            # 4. Ausstieg, den die Strategie selbst anordnet — der Kopierer
            #    schließt damit, sobald das Original geschlossen wird.
            forced = self._forced_exit(pos, candles, ctx, i)
            if forced is not None:
                trade = self.broker.close(pos, candle.close, candle.ts, forced)
                closed.append(trade)
                continue

            # 5. Stop nachziehen, sobald das Teilziel gelaufen ist.
            if pos.partial_done and atr and p.breakeven_pips <= 0:
                trail = self._trail_for(pos, float(atr))
                pos.stop = max(pos.stop, trail) if long else min(pos.stop, trail)

            # 6. Zeitstop: was sich nach N Kerzen nicht bewegt hat, blockiert nur Kapital.
            if held >= p.time_stop_bars:
                trade = self.broker.close(pos, candle.close, candle.ts, ExitReason.TIME)
                closed.append(trade)
                continue

            # 7. Vor dem Wochenende glattstellen — über Nacht von Freitag auf
            #    Montag reißen Kurslücken jeden Stop.
            if candle.ts.weekday() == 4 and candle.ts.hour >= p.friday_cutoff_hour:
                trade = self.broker.close(pos, candle.close, candle.ts, ExitReason.SESSION)
                closed.append(trade)

        for t in closed:
            self.risk.on_trade_closed(t, i)
            self.on_event("close", {"trade": t})
        return closed

    def _forced_exit(self, pos, candles, ctx, i):
        hook = getattr(self.strategy, "exit_now", None)
        return None if hook is None else hook(pos, candles, ctx, i)

    # ---- Einstiege -----------------------------------------------------
    def _enter(self, candles: Sequence[Candle], ctx: Context, i: int) -> Position | None:
        signal = self.strategy.evaluate(candles, ctx, i)
        if signal is None:
            return None
        if signal.source_id is not None and signal.source_id in self.gehandelt:
            return self._ablehnen(signal, "Signal schon gehandelt")
        if getattr(self.strategy, "nur_eine_richtung", False) and any(
                p.side is not signal.side for p in self.broker.positions):
            return self._ablehnen(signal, "Gegenposition offen")
        sperre = getattr(self.strategy, "sperre", None)
        if sperre is not None:
            grund = sperre(signal, self.broker.positions, self.gehandelt)
            if grund:
                return self._ablehnen(signal, grund)
        decision = self.risk.evaluate(signal, len(self.broker.positions), i)
        if not decision.allowed:
            return self._ablehnen(signal, decision.reason)
        pos = self.broker.open(
            side=signal.side,
            size=decision.size,
            price=signal.entry,
            when=signal.ts,
            bar=i,
            stop=signal.stop,
            target=signal.target,
            note=signal.reason,
            final_target=signal.final_target,
            source_id=signal.source_id,
        )
        if signal.source_id is not None:
            self.gehandelt.add(signal.source_id)
        self.on_event("open", {"position": pos, "signal": signal})
        return pos

    def _ablehnen(self, signal: Signal, grund: str) -> None:
        self.rejections[grund] = self.rejections.get(grund, 0) + 1
        self.on_event("rejected", {"signal": signal, "reason": grund})

    def _stop_in_einstiegskerze(self, pos: Position, candle: Candle,
                                i: int) -> list[Trade]:
        """Wer mit einem Limit einsteigt, kann in derselben Kerze ausgestoppt
        werden: der Stop liegt hinter dem Limit, also kam er danach."""
        long = pos.side is Side.LONG
        if (candle.low > pos.stop) if long else (candle.high < pos.stop):
            return []
        trade = self.broker.close(pos, pos.stop, candle.ts, ExitReason.STOP)
        self.risk.on_trade_closed(trade, i)
        self.on_event("close", {"trade": trade})
        return [trade]

    # ---- Ein Schritt ----------------------------------------------------
    def step(self, candles: Sequence[Candle], ctx: Context, i: int) -> list[Trade]:
        """Verarbeitet genau eine abgeschlossene Kerze."""
        # Vor den Ausstiegen: sonst fehlen im Tagesverlust alle Verluste vor
        # dem ersten Signal des Tages.
        self.risk.roll_day(candles[i].ts)
        trades = self._manage(candles, ctx, i)
        self.risk.equity = self.broker.equity
        self.risk.peak = max(self.risk.peak, self.risk.equity)
        if not self.risk.halted_reason:
            pos = self._enter(candles, ctx, i)
            if pos is not None and getattr(self.strategy,
                                           "stop_in_einstiegskerze", False):
                trades += self._stop_in_einstiegskerze(pos, candles[i], i)
        return trades

    def flatten(self, candle: Candle, reason: ExitReason = ExitReason.KILL) -> list[Trade]:
        """Not-Aus: alles zum Marktkurs schließen."""
        out = []
        for pos in list(self.broker.positions):
            out.append(self.broker.close(pos, candle.close, candle.ts, reason))
        return out
