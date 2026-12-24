"""Bewegungen finden und Fibonacci-Rücksetzer darüberlegen.

Eine Bewegung läuft von einem Umkehrpunkt zum nächsten Extrem. 0 ist das Ende
der Bewegung, 1 ihr Anfang — wie im Werkzeug von TradingView. Eine
Aufwärtsbewegung wird auf dem Rückweg nach unten gekauft, eine
Abwärtsbewegung auf dem Rückweg nach oben verkauft.

Umkehrpunkte findet ein Zickzack: Ein Extrem gilt als Umkehrpunkt, sobald der
Kurs um `min_atr` × ATR dagegen gelaufen ist. Bis dahin ist es nur das
vorläufige Ende und wandert mit jedem neuen Extrem weiter.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Iterable, Sequence

from .model import Candle, Side


def fib_kurs(start: float, ende: float, ratio: float) -> float:
    """Der Kurs, an dem `ratio` der Bewegung wieder abgegeben ist."""
    return ende - ratio * (ende - start)


def fib_level(start: float, ende: float,
              ratios: Iterable[float]) -> dict[float, float]:
    """Alle Level einer Bewegung; leer, wenn sie keine Höhe hat."""
    if start == ende:
        return {}
    return {r: fib_kurs(start, ende, r) for r in ratios}


@dataclass(frozen=True, slots=True)
class Bewegung:
    start_index: int
    start_ts: datetime
    start: float
    ende_index: int
    ende_ts: datetime
    ende: float

    @property
    def side(self) -> Side:
        """Richtung der Bewegung — in diese Richtung wird gehandelt."""
        return Side.LONG if self.ende > self.start else Side.SHORT

    @property
    def groesse(self) -> float:
        return abs(self.ende - self.start)

    def kurs(self, ratio: float) -> float:
        return fib_kurs(self.start, self.ende, ratio)


class Zickzack:
    """Verfolgt Bewegungen Kerze für Kerze, ohne Blick nach vorn.

    `aktuell` ist die laufende Bewegung, `vorige` die davor. Zusammen sind das
    die große Bewegung und die Gegenbewegung.
    """

    def __init__(self, candles: Sequence[Candle], atr: Sequence[float | None],
                 min_atr: float) -> None:
        self.candles = candles
        self.atr = atr
        self.min_atr = min_atr
        self.aktuell: Bewegung | None = None
        self.vorige: Bewegung | None = None
        self._hoch = self._tief = 0       # Extreme vor der ersten Bewegung

    def _bewegung(self, a: int, b: int, side: Side) -> Bewegung:
        ca, cb = self.candles[a], self.candles[b]
        if side is Side.LONG:
            return Bewegung(a, ca.ts, ca.low, b, cb.ts, cb.high)
        return Bewegung(a, ca.ts, ca.high, b, cb.ts, cb.low)

    def weiter(self, i: int) -> None:
        """Kerze `i` ist geschlossen und wird eingearbeitet."""
        c = self.candles[i]
        atr = self.atr[i]
        schwelle = self.min_atr * atr if atr else None      # ATR 0: keine Aussage

        if self.aktuell is None:
            if c.high > self.candles[self._hoch].high:
                self._hoch = i
            if c.low < self.candles[self._tief].low:
                self._tief = i
            hoch, tief = self._hoch, self._tief
            if schwelle is None or hoch == tief:
                return
            if self.candles[hoch].high - self.candles[tief].low >= schwelle:
                self.aktuell = (self._bewegung(tief, hoch, Side.LONG) if tief < hoch
                                else self._bewegung(hoch, tief, Side.SHORT))
            return

        b = self.aktuell
        long = b.side is Side.LONG
        if (c.high > b.ende) if long else (c.low < b.ende):
            self.aktuell = self._bewegung(b.start_index, i, b.side)
            return
        gegen = (b.ende - c.low) if long else (c.high - b.ende)
        if schwelle is not None and gegen >= schwelle:
            # Umkehr. Das Gegenextrem kann vor dieser Kerze liegen, weil die
            # Schwelle mit der ATR schwankt.
            seit = range(b.ende_index + 1, i + 1)
            j = (min(seit, key=lambda k: self.candles[k].low) if long
                 else max(seit, key=lambda k: self.candles[k].high))
            self.vorige = b
            self.aktuell = self._bewegung(b.ende_index, j, b.side.opposite)
