"""Orderblocks und Angebots-/Nachfragezonen. Ein Zusatz, keine Pflicht.

**Orderblock** (`OB`): die letzte Gegenkerze vor einem Schub, der die Struktur
bricht. Bullisch heißt: die letzte fallende Kerze, nach der der Kurs innerhalb
von `impuls_kerzen` um mindestens `impuls_atr` × ATR steigt und über dem
letzten bestätigten Swing-Hoch schließt.

**Zone** (`Nachfrage` / `Angebot`): eine Basis aus ein bis `basis_kerzen`
ruhigen Kerzen (Körper höchstens halb so groß wie die Spanne, Spanne unter der
ATR), direkt gefolgt von einer Kerze mit einem Körper ab `impuls_atr` × ATR.

Beide reichen vom Tief zum Hoch der beteiligten Kerzen, sind erst nach dem
Schub bekannt und sterben, sobald eine Kerze jenseits von ihnen schließt.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .model import Candle, Side
from .timeframes import swing_points


@dataclass(frozen=True, slots=True)
class Zone:
    art: str                # "OB", "Nachfrage" oder "Angebot"
    side: Side
    low: float
    high: float
    index: int              # letzte Kerze der Zone
    bekannt: int            # ab dem Schluss dieser Kerze benutzbar
    tot: int | None         # Kerze, deren Schluss sie entwertet hat

    def gilt(self, i: int, max_alter: int) -> bool:
        """War die Zone nach dem Schluss von Kerze `i` bekannt und intakt?"""
        return (self.bekannt <= i and i - self.index <= max_alter
                and (self.tot is None or self.tot > i))

    def beruehrt(self, kurs: float, toleranz: float) -> bool:
        return self.low - toleranz <= kurs <= self.high + toleranz


def _tot(candles: Sequence[Candle], side: Side, low: float, high: float,
         ab: int, max_alter: int) -> int | None:
    for k in range(ab, min(len(candles), ab + max_alter + 1)):
        if (candles[k].close < low) if side is Side.LONG else (candles[k].close > high):
            return k
    return None


def zonen_finden(candles: Sequence[Candle], atr: Sequence[float | None],
                 lookback: int, impuls_kerzen: int, impuls_atr: float,
                 basis_kerzen: int, max_alter: int) -> list[Zone]:
    n = len(candles)
    # swing_points kennt nur Zeiten; hier zählt der Index der Bestätigung.
    punkte = sorted(swing_points(candles, lookback, 1), key=lambda p: p.index)
    letztes: dict[str, list[float | None]] = {"high": [None] * n, "low": [None] * n}
    for kind, reihe in letztes.items():
        for p in punkte:
            if p.kind == kind:
                reihe[p.index + lookback] = p.price
        for i in range(1, n):
            if reihe[i] is None:
                reihe[i] = reihe[i - 1]

    out: list[Zone] = []

    def neu(art: str, side: Side, von: int, bis: int, bekannt: int) -> None:
        low = min(c.low for c in candles[von:bis + 1])
        high = max(c.high for c in candles[von:bis + 1])
        out.append(Zone(art, side, low, high, bis, bekannt,
                        _tot(candles, side, low, high, bekannt + 1, max_alter)))

    for i in range(1, n):
        a = atr[i - 1]
        if not a:
            continue
        c = candles[i]

        # Orderblock: i ist die Gegenkerze, danach muss der Schub kommen.
        if c.close != c.open and i + 1 < n:
            side = Side.LONG if c.close < c.open else Side.SHORT
            grenze = letztes["high" if side is Side.LONG else "low"][i]
            for k in range(i + 1, min(n, i + 1 + impuls_kerzen)):
                d = candles[k]
                if (d.close - d.open) * side.sign < 0:
                    break               # dann ist sie nicht die letzte Gegenkerze
                if (d.close - c.close) * side.sign >= impuls_atr * a and \
                        grenze is not None and (d.close - grenze) * side.sign > 0:
                    neu("OB", side, i, i, k)
                    break

        # Zone: i ist die Schubkerze, davor muss die Basis liegen.
        koerper = c.close - c.open
        if abs(koerper) >= impuls_atr * a:
            j = i
            while j > 0 and i - j < basis_kerzen:
                b = candles[j - 1]
                spanne = b.high - b.low
                if spanne >= a or abs(b.close - b.open) > 0.5 * spanne:
                    break
                j -= 1
            if j < i:
                side = Side.LONG if koerper > 0 else Side.SHORT
                neu("Nachfrage" if side is Side.LONG else "Angebot",
                    side, j, i - 1, i)
    out.sort(key=lambda z: z.bekannt)
    return out
