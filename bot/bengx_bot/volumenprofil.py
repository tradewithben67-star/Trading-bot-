"""Seitwärtsphasen und ihr Volumenprofil.

**Seitwärtsphase:** mindestens `min_kerzen` Kerzen, deren Schlusskurse in einem
Band von `max_atr` × ATR bleiben. Dochte dürfen hinausstechen. Die Phase endet
mit der ersten Kerze, deren Schluss das Band sprengt; erst mit diesem Ausbruch
ist sie bekannt.

**Volumenprofil:** Das Volumen jeder Kerze wird gleichmäßig auf ihre Spanne
verteilt und in Preisstufen gesammelt. POC ist die Mitte der stärksten Stufe.
VAH und VAL begrenzen den Bereich um den POC, in dem `anteil` des Volumens
liegt; er wächst jeweils zur stärkeren Nachbarstufe hin.

Bei Gold-CFDs ist das Volumen ein Tick-Volumen: es zählt Kursänderungen beim
Broker, keine gehandelten Unzen.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .model import Candle


@dataclass(frozen=True, slots=True)
class Phase:
    von: int        # erste Kerze
    bis: int        # letzte Kerze, einschließlich
    bekannt: int    # Index der Ausbruchskerze; ab ihrem Schluss benutzbar


def seitwaertsphasen(candles: Sequence[Candle], atr: Sequence[float | None],
                     min_kerzen: int, max_atr: float) -> list[Phase]:
    out: list[Phase] = []
    start: int | None = None
    hoch = tief = 0.0
    for i in range(1, len(candles)):
        # Die ATR der Vorkerze: sonst weitet der Ausbruch sein eigenes Band.
        a = atr[i - 1]
        if a is None:
            continue
        band = max_atr * a
        close = candles[i].close
        if start is None:
            start, hoch, tief = i, close, close
            continue
        neu_hoch, neu_tief = max(hoch, close), min(tief, close)
        # Ist die Phase lang genug, beendet sie nur ein echter Ausbruch — nicht
        # ein Band, das bloß mit der ATR schrumpft.
        drin = i - start >= min_kerzen and tief <= close <= hoch
        if drin or neu_hoch - neu_tief <= band:
            hoch, tief = neu_hoch, neu_tief
            continue
        if i - start >= min_kerzen:
            out.append(Phase(start, i - 1, i))
            start, hoch, tief = i, close, close
            continue
        # Zu kurz: vorn kürzen, bis der Rest wieder ins Band passt.
        hoch = tief = close
        s = i
        while s - 1 >= start:
            c = candles[s - 1].close
            if max(hoch, c) - min(tief, c) > band:
                break
            hoch, tief = max(hoch, c), min(tief, c)
            s -= 1
        start = s
    return out


@dataclass(frozen=True, slots=True)
class Profil:
    poc: float
    vah: float
    val: float
    stufen: tuple[float, ...]
    unten: float
    hoehe: float        # Höhe einer Stufe

    def level(self) -> dict[str, float]:
        return {"POC": self.poc, "VAH": self.vah, "VAL": self.val}


def volumenprofil(candles: Sequence[Candle], stufen: int = 24,
                  anteil: float = 0.70,
                  min_abdeckung: float = 0.8) -> Profil | None:
    """None, wenn sich kein ehrliches Profil rechnen lässt: keine Kerzen, keine
    Spanne, oder zu vielen Kerzen fehlt das Volumen."""
    if not candles:
        return None
    unten = min(c.low for c in candles)
    oben = max(c.high for c in candles)
    mit_volumen = sum(1 for c in candles if c.volume > 0)
    if oben <= unten or mit_volumen == 0 or \
            mit_volumen / len(candles) < min_abdeckung:
        return None

    h = (oben - unten) / stufen
    vol = [0.0] * stufen
    letzte = stufen - 1
    for c in candles:
        if c.volume <= 0:
            continue
        a = min(int((c.low - unten) / h), letzte)
        b = min(int((c.high - unten) / h), letzte)
        spanne = c.high - c.low
        if a == b or spanne <= 0:
            vol[a] += c.volume
            continue
        for k in range(a, b + 1):
            teil = min(c.high, unten + (k + 1) * h) - max(c.low, unten + k * h)
            vol[k] += c.volume * max(teil, 0.0) / spanne

    # Bei Gleichstand gewinnt die Stufe, die der Mitte am nächsten liegt.
    poc = max(range(stufen), key=lambda k: (vol[k], -abs(k - letzte / 2)))
    ziel = anteil * sum(vol)
    lo = hi = poc
    summe = vol[poc]
    while summe < ziel and (lo > 0 or hi < letzte):
        drunter = vol[lo - 1] if lo > 0 else -1.0
        drueber = vol[hi + 1] if hi < letzte else -1.0
        if drueber >= drunter:
            hi += 1
            summe += vol[hi]
        else:
            lo -= 1
            summe += vol[lo]
    return Profil(poc=unten + (poc + 0.5) * h, vah=unten + (hi + 1) * h,
                  val=unten + lo * h, stufen=tuple(vol), unten=unten, hoehe=h)
