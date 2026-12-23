"""Key Areas: Supply- und Demand-Zonen aus dem 30-min- und 1-h-Chart.

**Zone:** wie in `zonen.py` — die ruhige Basis oder die letzte Gegenkerze vor
einem starken Schub. Gebrochen und damit weg ist sie, sobald eine Kerze ihres
Zeitrahmens dahinter schließt. Weiter als `zone_max_distance_atr` vom Kurs
entfernte sind heute kein Thema.

**Höhe:** höchstens `zone_max_height_atr` mal die ATR der 15-min-Kerzen. Eine
höhere Zone wird verfeinert: auf ihre letzte 15-min-Gegenkerze, die klein genug
ist, ersatzweise auf die letzte andere. Passt keine Kerze oder ist die enge
Zone schon gebrochen, wird die hohe von ihrer Außenkante her gekürzt: Supply
behält ihr Hoch, Demand ihr Tief.

**Überdeckung:** Decken sich zwei Zonen derselben Art zu `zone_min_overlap` der
kleineren, werden sie eine, die beide umfasst. Würde sie zu hoch, bleiben bei
verschiedenen Zeitrahmen die Grenzen der größeren und beide Zeitrahmen zählen.
Von allen übrigen, die sich noch überlappen, bleibt nur die mit mehr Punkten.

Toleranz und Abstand messen sich an der ATR des größten Zeitrahmens.

**Test:** ein Besuch auf 15 min, nachdem der Kurs die Zone verlassen hatte.
Ein neuer Besuch zählt erst, wenn der Kurs vorher um die Toleranz weg war.

**Punkte** (Summe, höher = stärker):

- Zeitrahmen: 1 h zählt 2, 30 min zählt 1, beide zusammen 3
- Volumenlevel in der Zone oder höchstens die Toleranz daneben: POC 2, VAH und
  VAL je 1, zusammen höchstens `zone_max_level_points`
- Tests: unberührt +2, einmal +1, zweimal 0, ab dreimal -1

Bei Gleichstand gewinnt die Zone, die näher am Kurs liegt. Die Punkte sind eine
Rangfolge nach Handwerksregeln, keine gemessene Trefferquote.
"""

from __future__ import annotations

from bisect import bisect_left
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from typing import Mapping, Sequence

from .config import PremarketConfig
from .indicators import atr
from .model import Candle, Side
from .premarket import KeyArea
from .sitzungen import zeitzone
from .timeframes import close_time, resample
from .zonen import zonen_finden


@dataclass(frozen=True, slots=True)
class _Zone:
    side: Side
    unten: float
    oben: float
    seit: datetime
    bekannt: datetime       # Schluss des Schubs
    minuten: frozenset[int]


def _name(minuten: int) -> str:
    return f"{minuten // 60}h" if minuten % 60 == 0 else f"{minuten}m"


def _atr(reihe: Sequence[Candle], periode: int) -> list[float | None]:
    return atr([c.high for c in reihe], [c.low for c in reihe],
               [c.close for c in reihe], periode)


def _handelstag(ts: datetime) -> date:
    """Der Handelstag beginnt um 18:00 New York."""
    return (ts.astimezone(zeitzone("America/New_York")) + timedelta(hours=6)).date()


def _fruehester_tag(candles: Sequence[Candle], tage: int) -> date:
    """Erster der letzten `tage` Handelstage, der laufende zählt mit."""
    gesehen: set[date] = set()
    for c in reversed(candles):
        tag = _handelstag(c.ts)
        if tag.weekday() < 5:
            if len(gesehen) == tage and tag not in gesehen:
                break
            gesehen.add(tag)
    return min(gesehen, default=date.max)


def _deckung(a: _Zone, b: _Zone) -> float:
    """Gemeinsamer Teil, gemessen an der kleineren Zone."""
    gemeinsam = min(a.oben, b.oben) - max(a.unten, b.unten)
    if a.side is not b.side or gemeinsam <= 0:
        return 0.0
    return gemeinsam / min(a.oben - a.unten, b.oben - b.unten)


def _vereinen(zonen: list[_Zone], max_hoehe: float, min_deckung: float) -> list[_Zone]:
    # Große Zeitrahmen und neue Zonen zuerst, damit das Ergebnis eindeutig ist.
    offen = sorted(zonen, key=lambda z: (max(z.minuten), z.seit), reverse=True)
    out: list[_Zone] = []
    while offen:
        z = offen.pop(0)
        i = 0
        while i < len(offen):
            b = offen[i]
            unten, oben = min(z.unten, b.unten), max(z.oben, b.oben)
            if _deckung(z, b) < min_deckung:
                i += 1
            elif oben - unten <= max_hoehe:
                z = _Zone(z.side, unten, oben, min(z.seit, b.seit),
                          min(z.bekannt, b.bekannt), z.minuten | b.minuten)
                del offen[i]
                i = 0               # die größere Zone kann nun weitere decken
            elif not b.minuten <= z.minuten:
                z = replace(z, minuten=z.minuten | b.minuten)
                del offen[i]
            else:
                i += 1
        out.append(z)
    return out


def _verfeinern(z: _Zone, feine: Sequence[Candle], danach: Sequence[Candle],
                max_hoehe: float) -> _Zone:
    """Engt eine zu hohe Zone auf eine Kerze aus `feine` (ihre eigene Zeit) ein."""
    if z.oben - z.unten <= max_hoehe:
        return z
    klein = [c for c in reversed(feine) if 0 < c.high - c.low <= max_hoehe]
    gegen = [c for c in klein if (c.close - c.open) * z.side.sign < 0]
    for k in (gegen or klein)[:1]:
        if not any(c.close < k.low if z.side is Side.LONG else c.close > k.high
                   for c in danach):
            return replace(z, unten=k.low, oben=k.high, seit=k.ts)
    if z.side is Side.LONG:
        return replace(z, oben=z.unten + max_hoehe)
    return replace(z, unten=z.oben - max_hoehe)


def _tests(candles: Sequence[Candle], z: _Zone, toleranz: float) -> int:
    n, draussen = 0, False
    for c in candles:
        if c.ts < z.bekannt:
            continue
        if draussen and c.low <= z.oben and c.high >= z.unten:
            n += 1
            draussen = False
        elif c.low > z.oben + toleranz or c.high < z.unten - toleranz:
            draussen = True
    return n


def _punkte(z: _Zone, tests: int, treffer: Sequence[str], max_level: float) -> float:
    zeit = sum(2.0 if m >= 60 else 1.0 for m in z.minuten)
    level = sum(2.0 if name.startswith("POC") else 1.0 for name in treffer)
    return zeit + min(level, max_level) + max(2.0 - tests, -1.0)


def key_areas(candles: Sequence[Candle], level: Mapping[str, float], kurs: float,
              cfg: PremarketConfig) -> tuple[KeyArea, ...]:
    """Stärkste zuerst, je Seite höchstens `max_key_areas`.

    `candles` sind abgeschlossene Kerzen bis jetzt; später Bekanntes gibt es
    hier nicht. Zu wenig Daten für eine ATR ergeben eine leere Antwort."""
    if not candles or not cfg.zone_timeframes:
        return ()
    ab = _fruehester_tag(candles, cfg.zone_lookback_days)
    zeiten = [c.ts for c in candles]
    fein = _atr(candles, cfg.atr_period)
    if not fein or not fein[-1]:
        return ()
    max_hoehe = cfg.zone_max_height_atr * fein[-1]
    zonen: list[_Zone] = []
    mass = 0.0
    for minuten in sorted(set(cfg.zone_timeframes)):
        reihe = resample(candles, minuten, cfg.timeframe_minutes)
        werte = _atr(reihe, cfg.atr_period)
        if not werte or not werte[-1]:
            continue
        mass = werte[-1]            # am Ende steht die ATR des größten Rahmens
        for z in zonen_finden(reihe, werte, cfg.zone_structure_bars, cfg.zone_impulse_bars,
                              cfg.zone_impulse_atr, cfg.zone_base_max_bars, len(reihe)):
            if z.tot is not None or _handelstag(reihe[z.index].ts) < ab:
                continue
            # Eine Basis beginnt früher als ihre letzte Kerze.
            von = z.index
            while von > 0 and z.art != "OB" and z.index - von + 1 < cfg.zone_base_max_bars \
                    and z.low <= reihe[von - 1].low and reihe[von - 1].high <= z.high:
                von -= 1
            zone = _Zone(z.side, z.low, z.high, reihe[von].ts,
                         close_time(reihe[z.bekannt], minuten), frozenset((minuten,)))
            ende = close_time(reihe[z.index], minuten)
            zonen.append(_verfeinern(zone, candles[bisect_left(zeiten, zone.seit):
                                                   bisect_left(zeiten, ende)],
                                     reihe[z.bekannt + 1:], max_hoehe))

    toleranz = cfg.zone_tolerance_atr * mass

    def passt(z: _Zone) -> bool:
        """Demand unter, Supply über dem Kurs, oder der Kurs steht drin."""
        abstand = kurs - z.oben if z.side is Side.LONG else z.unten - kurs
        dahinter = kurs < z.unten if z.side is Side.LONG else kurs > z.oben
        return (not dahinter and abstand <= cfg.zone_max_distance_atr * mass
                and z.oben > z.unten)

    bewertet: list[tuple[float, float, _Zone, KeyArea]] = []
    for z in _vereinen([z for z in zonen if passt(z)], max_hoehe,
                       cfg.zone_min_overlap):
        treffer = tuple(sorted(
            (n for n, p in level.items() if z.unten - toleranz <= p <= z.oben + toleranz),
            key=lambda n: (not n.startswith("POC"), n)))
        tests = _tests(candles, z, toleranz)
        punkte = _punkte(z, tests, treffer, cfg.zone_max_level_points)
        bewertet.append((-punkte, max(z.unten - kurs, kurs - z.oben, 0.0), z, KeyArea(
            "demand" if z.side is Side.LONG else "supply", z.unten, z.oben, z.seit,
            tuple(_name(m) for m in sorted(z.minuten)), tests, treffer, punkte)))
    bewertet.sort(key=lambda b: (b[0], b[1], b[3].unten, b[3].art))

    gewaehlt: list[tuple[_Zone, KeyArea]] = []
    for _, _, z, area in bewertet:
        gleiche = [a for a, _ in gewaehlt if a.side is z.side]
        if len(gleiche) < cfg.max_key_areas and not any(_deckung(a, z) for a in gleiche):
            gewaehlt.append((z, area))
    return tuple(area for _, area in gewaehlt)
