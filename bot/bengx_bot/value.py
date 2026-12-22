"""Der Value-Bot: das Volumenprofil des Tages, gehandelt in New York.

Zwei Einstiege auf 5-Minuten-Kerzen, beide in Richtung des Tages:

1. **Ausbruch** — Asien und London bauen bis 08:30 New York einen Wertbereich.
   Schließt danach eine Kerze außerhalb und läuft der Tag schon dorthin, wird
   der alte Wert abgelehnt: Einstieg in Ausbruchsrichtung.
2. **Rücksetzer** — liegt der laufende POC über dem von gestern, wandert der
   Wert nach oben. Fällt der Kurs auf ein Volumenlevel zurück und schließt
   wieder darüber, wird gekauft; darunter gespiegelt verkauft.

Der Handelstag beginnt um 18:00 New York, vor der Pause um 17:00 ist der Bot
immer flach. Entschieden wird am Schluss einer Kerze, nie mit späteren Daten.
"""

from __future__ import annotations

import logging
import statistics
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Sequence

from .config import Config, uhrzeit
from .model import Candle, ExitReason, Position, Side, Signal
from .sitzungen import zeitzone
from .strategy import ExitRules

log = logging.getLogger(__name__)

AUSBRUCH, RUECKSETZER = "ausbruch", "ruecksetzer"
TAGESBEGINN = 18                   # New York
MIN_KERZEN_PROFIL = 48             # so viele Kerzen braucht das Morgenprofil
MIN_KERZEN_GESTERN = 100           # kürzere Tage (Feiertage) liefern kein Profil
MIN_KERZEN_HEUTE = 12              # vorher sagt der laufende POC nichts


class Tagesprofil:
    """Volumen je fester Preisstufe; wächst Kerze für Kerze."""

    def __init__(self, stufe: float) -> None:
        self.stufe = stufe
        self.vol: dict[int, float] = {}
        self._poc: int | None = None

    def dazu(self, c: Candle) -> None:
        a, b = int(c.low // self.stufe), int(c.high // self.stufe)
        teil = c.volume / (b - a + 1)
        for k in range(a, b + 1):
            self.vol[k] = self.vol.get(k, 0.0) + teil
            if self._poc is None or self.vol[k] > self.vol[self._poc]:
                self._poc = k

    @property
    def poc(self) -> float | None:
        return None if self._poc is None else (self._poc + 0.5) * self.stufe

    def bereich(self, anteil: float) -> tuple[float, float, float] | None:
        """POC, VAH und VAL; None ohne Volumen."""
        gesamt = sum(self.vol.values())
        if gesamt <= 0:
            return None
        poc = max(self.vol, key=self.vol.get)
        lo = hi = poc
        unten, oben, summe = min(self.vol), max(self.vol), self.vol[poc]
        while summe < anteil * gesamt and (lo > unten or hi < oben):
            drueber = self.vol.get(hi + 1, 0.0) if hi < oben else -1.0
            drunter = self.vol.get(lo - 1, 0.0) if lo > unten else -1.0
            if drueber >= drunter:
                hi += 1
                summe += drueber
            else:
                lo -= 1
                summe += drunter
        return (poc + 0.5) * self.stufe, (hi + 1) * self.stufe, lo * self.stufe


@dataclass(frozen=True, slots=True)
class ValueContext:
    atr: list[float]
    signals: dict[int, Signal]
    ny: list[datetime]


class ValueTrader:
    name = "Value"

    stop_mit_luecke = True

    def __init__(self, config: Config) -> None:
        self.cfg = config
        self.p = config.value
        self.pip = config.market.pip
        self.ny = zeitzone("America/New_York")
        p = self.p
        self.profil_bis = uhrzeit(p.profile_until)
        self.ausbruch_von, self.ausbruch_bis = map(uhrzeit, p.breakout_window)
        self.rueck_von, self.rueck_bis = map(uhrzeit, p.pullback_window)
        self.flach_ab = uhrzeit(p.flat_at)

    # ---- Schnittstelle zur Maschine ---------------------------------------
    def warmup_bars(self) -> int:
        return 600                      # gut zwei Handelstage

    def exit_rules(self) -> ExitRules:
        """Stop oder Ziel. Zeit und Tagesende regelt `exit_now`."""
        return ExitRules(partial_r=1.0, partial_fraction=0.0, trail_atr=0.0,
                         time_stop_bars=10 ** 9, friday_cutoff_hour=24)

    def sperre(self, signal: Signal, positionen: Sequence[Position],
               gehandelt: set[str]) -> str | None:
        """Eine Position zur Zeit und höchstens so viele Trades je Handelstag."""
        if positionen:
            return "Position noch offen"
        tag = signal.source_id.rsplit("-", 2)[0]
        if sum(k.startswith(tag + "-") for k in gehandelt) >= self.p.max_trades_per_day:
            return "Tageszahl erreicht"
        return None

    def exit_now(self, pos: Position, candles: Sequence[Candle],
                 ctx: ValueContext, i: int) -> ExitReason | None:
        t = ctx.ny[i]
        if self.flach_ab <= t.hour * 60 + t.minute < TAGESBEGINN * 60:
            return ExitReason.SESSION
        # Früher Feierabend an Feiertagen: raus, sobald es weitergeht.
        if candles[i].ts - candles[i - 1].ts > timedelta(minutes=30):
            return ExitReason.SESSION
        kurz = (pos.source_id or "").endswith(AUSBRUCH)
        grenze = self.p.breakout_max_hold_bars if kurz else self.p.pullback_max_hold_bars
        return ExitReason.TIME if i - pos.opened_bar > grenze else None

    def evaluate(self, candles: Sequence[Candle], ctx: ValueContext,
                 i: int) -> Signal | None:
        s = ctx.signals.get(i)
        if s is not None:
            log.info("Signal %s %s %.2f, Stop %.2f, Ziel %.2f: %s", s.source_id,
                     s.side.value, s.entry, s.stop, s.target, s.reason)
        return s

    # ---- Rechnen -----------------------------------------------------------
    def _pruefen(self, candles: Sequence[Candle]) -> None:
        if len(candles) > 2:
            abstand = statistics.median((b.ts - a.ts).total_seconds() / 60
                                        for a, b in zip(candles, candles[1:]))
            if abstand != self.p.timeframe_minutes:
                raise ValueError(f"Der Value-Bot erwartet {self.p.timeframe_minutes}-"
                                 f"Minuten-Kerzen, die Datei hat {abstand:g}.")
        if candles and not any(c.volume > 0 for c in candles):
            log.warning("Keine Kerze hat Volumen, ohne Volumenprofil gibt es kein Signal")

    def _signal(self, c: Candle, tag: date, side: Side, stop_abstand: float,
                rr: float, atr: float, art: str, grund: str) -> Signal:
        ziel = c.close + side.sign * rr * stop_abstand
        return Signal(ts=c.ts, side=side, entry=c.close,
                      stop=c.close - side.sign * stop_abstand, target=ziel,
                      atr=atr, adx=0.0, reason=grund, final_target=ziel,
                      source_id=f"val-{tag:%Y%m%d}-{c.ts:%H%M}-{art}")

    def prepare(self, candles: Sequence[Candle]) -> ValueContext:
        self._pruefen(candles)
        p = self.p
        ny = [c.ts.astimezone(self.ny) for c in candles]
        atr: list[float] = []
        signals: dict[int, Signal] = {}
        tag: date | None = None
        start = 0
        heute = Tagesprofil(p.price_step)
        gestern = morgen = None
        morgen_fertig = False
        benutzt: set[str] = set()

        for i, c in enumerate(candles):
            vor = candles[i - 1] if i else c
            spanne = max(c.high, vor.close) - min(c.low, vor.close) if i else c.high - c.low
            atr.append(atr[-1] + (spanne - atr[-1]) / p.atr_period if i else spanne)
            a = atr[i]

            t = (ny[i] + timedelta(hours=24 - TAGESBEGINN)).date()
            if t != tag:
                if tag is not None and i - start >= MIN_KERZEN_GESTERN:
                    gestern = heute.bereich(p.value_area)
                tag, start, heute = t, i, Tagesprofil(p.price_step)
                morgen, morgen_fertig, benutzt = None, False, set()
            minute = ny[i].hour * 60 + ny[i].minute

            # Das Morgenprofil steht mit der ersten Kerze ab `profile_until` fest.
            if not morgen_fertig and self.profil_bis <= minute < TAGESBEGINN * 60:
                morgen_fertig = True
                luecke = c.ts - vor.ts != timedelta(minutes=p.timeframe_minutes)
                if i - start >= MIN_KERZEN_PROFIL and not luecke:
                    morgen = heute.bereich(p.value_area)
            poc_vorher = heute.poc
            heute.dazu(c)

            s = None
            if morgen and self.ausbruch_von <= minute < self.ausbruch_bis:
                s = self._ausbruch(c, vor, candles[start].open, morgen, a, tag)
            if gestern and i - start >= MIN_KERZEN_HEUTE and poc_vorher is not None \
                    and self.rueck_von <= minute < self.rueck_bis:
                r = self._ruecksetzer(c, vor, poc_vorher, gestern, a, tag, benutzt)
                s = s or r
            if s is not None:
                signals[i] = s
        return ValueContext(atr, signals, ny)

    def _ausbruch(self, c: Candle, vor: Candle, eroeffnung: float, profil,
                  atr: float, tag: date) -> Signal | None:
        p = self.p
        _, vah, val = profil
        if c.close > vah >= vor.close:
            side, rand = Side.LONG, f"VAH {vah:.2f}"
        elif c.close < val <= vor.close:
            side, rand = Side.SHORT, f"VAL {val:.2f}"
        else:
            return None
        if (c.close - eroeffnung) * side.sign < p.breakout_trend_atr * atr:
            return None
        abstand = max(p.breakout_min_stop_pips * self.pip, p.breakout_stop_atr * atr)
        return self._signal(c, tag, side, abstand, p.breakout_rr, atr, AUSBRUCH,
                            f"Ausbruch · {rand} · Tag seit {eroeffnung:.2f}")

    def _ruecksetzer(self, c: Candle, vor: Candle, poc_heute: float, gestern,
                     atr: float, tag: date, benutzt: set[str]) -> Signal | None:
        p = self.p
        poc, vah, val = gestern
        if poc_heute == poc:
            return None
        side = Side.LONG if poc_heute > poc else Side.SHORT
        g = side.sign
        rand = ("VAH gestern", vah) if g > 0 else ("VAL gestern", val)
        for name, level in (("POC gestern", poc), rand, ("POC heute", poc_heute)):
            if name in benutzt:
                continue
            if ((c.low if g > 0 else c.high) - level) * g > 0:
                continue                                    # nicht erreicht
            if (vor.close - level) * g <= 0 and not vor.low <= level <= vor.high:
                continue                                    # kam von der falschen Seite
            if (c.close - level) * g <= 0 or (c.close - c.open) * g <= 0:
                continue                                    # keine Umkehrkerze
            benutzt.add(name)
            abstand = max(p.pullback_min_stop_pips * self.pip, p.pullback_stop_atr * atr)
            return self._signal(c, tag, side, abstand, p.pullback_rr, atr, RUECKSETZER,
                                f"Rücksetzer · {name} {level:.2f}")
        return None
