"""Der Konfluenz-Bot.

Die Idee: Ein Fibonacci-Level allein ist nur eine Linie. Liegt am selben Kurs
ein Volumenlevel aus einer Seitwärtsphase, haben dort zwei unabhängige Gründe
Gewicht. Nur dann wird gehandelt.

1. **Bewegung** — die letzte große Bewegung und ihre Gegenbewegung, jede mit
   ihren Fibonacci-Leveln (`fibonacci.py`).
2. **Volumen** — POC, VAH und VAL der Seitwärtsphasen innerhalb der Bewegung,
   ersatzweise der davor (`volumenprofil.py`).
3. **Konfluenz** — ein Fibonacci-Level und ein Volumenlevel liegen höchstens
   die Toleranz auseinander. Zonen und Orderblocks (`zonen.py`) erhöhen die
   Punktzahl oder sind auf Wunsch Pflicht.
4. **Einstieg** — Limit auf dem Fibonacci-Level, in Richtung der Bewegung.
   Stop hinter dem Stop-Level, Ziel am Ende der Bewegung. Unter dem
   Mindest-CRV gibt es keinen Trade.

Jede Bewegung wird höchstens einmal gehandelt. Ein neues Extrem verschiebt alle
Level und zählt deshalb als neue Bewegung. Sie ist erledigt, sobald der
Kurs den Stop oder ihr Ende überläuft.

Was auf Kerze `i` gilt, steht mit dem Schluss von `i - 1` fest; Kerze `i`
entscheidet nur, ob das Limit erreicht wird.
"""

from __future__ import annotations

import logging
import statistics
from dataclasses import dataclass
from datetime import timedelta
from typing import Sequence

from . import indicators as ind
from .config import Config
from .fibonacci import Bewegung, Zickzack, fib_level
from .model import Candle, Side, Signal
from .sitzungen import sitzungen_lesen, sitzungsspanne
from .strategy import ExitRules
from .volumenprofil import Phase, Profil, seitwaertsphasen, volumenprofil
from .zonen import Zone, zonen_finden

log = logging.getLogger(__name__)

# Länger ohne Kerze heißt: Daten fehlen. Die tägliche Pause dauert eine Stunde.
LUECKE = timedelta(hours=3)


@dataclass(frozen=True, slots=True)
class Treffer:
    """Ein Fibonacci-Level mit allem, was am selben Kurs liegt."""

    ratio: float
    kurs: float
    volumen: tuple[str, ...]     # z. B. ("VAL 3587.50",)
    zonen: tuple[str, ...]
    anderes_fib: bool
    punkte: float


@dataclass(frozen=True, slots=True)
class KonfluenzContext:
    atr: list[float | None]
    signals: dict[int, Signal]
    phasen: list[Phase]
    profile: dict[Phase, Profil | None]
    zonen: list[Zone]


def kennung(b: Bewegung) -> str:
    """Hängt nur an den Kerzen, nicht am Lauf: nach einem Neustart dieselbe."""
    return f"kfl-{b.side.value}-{b.start_ts:%Y%m%d%H%M}-{b.ende_ts:%Y%m%d%H%M}"


def datenluecken(candles: Sequence[Candle]) -> list[tuple[Candle, Candle]]:
    """Kerzenpaare mit fehlenden Daten dazwischen; Wochenenden zählen nicht."""
    return [(a, b) for a, b in zip(candles, candles[1:])
            if b.ts - a.ts > LUECKE
            and not (a.ts.weekday() in (4, 5) and b.ts.weekday() in (6, 0))]


class Konfluenz:
    name = "Konfluenz"

    # Limit-Einstieg: der Stop kann noch in der Einstiegskerze fallen.
    stop_in_einstiegskerze = True
    # Kurslücken über den Stop hinweg kosten mehr als der Stop.
    stop_mit_luecke = True
    # Nie zugleich long und short.
    nur_eine_richtung = True

    def __init__(self, config: Config) -> None:
        self.cfg = config
        self.p = config.konfluenz
        self.pip = config.market.pip
        self.sitzungen = sitzungen_lesen(self.p.sessions)

    # ---- Vorlauf --------------------------------------------------------
    def warmup_bars(self) -> int:
        return self.p.atr_period + 2 * self.p.phase_min_bars

    def exit_rules(self) -> ExitRules:
        """Erst Einstand, dann Teilgewinn, der Rest läuft bis zum Ziel."""
        return ExitRules(partial_r=1.0, partial_fraction=self.p.partial_fraction,
                         trail_atr=0.0, breakeven_pips=self.p.breakeven_pips,
                         time_stop_bars=self.p.max_hold_bars,
                         friday_cutoff_hour=self.p.friday_cutoff_hour)

    def in_session(self, candle: Candle) -> bool:
        ts = candle.ts
        if ts.weekday() >= 5:
            return False
        if ts.weekday() == 4 and ts.hour >= self.p.friday_cutoff_hour:
            return False
        return any(self.sitzungen[n].enthaelt(ts) for n in self.p.trade_sessions)

    # ---- Daten prüfen ----------------------------------------------------
    def _pruefen(self, candles: Sequence[Candle]) -> None:
        if len(candles) > 2:
            abstand = statistics.median(
                (b.ts - a.ts).total_seconds() / 60
                for a, b in zip(candles, candles[1:]))
            if abstand != self.p.timeframe_minutes:
                raise ValueError(
                    f"Der Konfluenz-Bot erwartet {self.p.timeframe_minutes}-"
                    f"Minuten-Kerzen, die Daten haben {abstand:g} Minuten Abstand. "
                    "Andere Datei wählen oder konfluenz.timeframe_minutes ändern.")
        luecken = datenluecken(candles)
        if luecken:
            a, b = luecken[-1]
            log.warning("%d Datenlücken, die letzte von %s bis %s",
                        len(luecken), a.ts.isoformat(), b.ts.isoformat())

    # ---- Konfluenz --------------------------------------------------------
    def stop_kurs(self, b: Bewegung) -> float:
        return b.kurs(self.p.stop_level + self.p.stop_buffer)

    def toleranz(self, b: Bewegung, atr: float) -> float:
        if self.p.tolerance_mode == "range":
            return self.p.tolerance * b.groesse
        return self.p.tolerance * atr

    def phasen_fuer(self, b: Bewegung, andere: Bewegung | None,
                    bekannte: Sequence[Phase], i: int) -> list[Phase]:
        """Die Seitwärtsphasen, deren Volumen für diese Bewegung zählt.

        Bei "leg" sind es die Pausen in der Bewegung selbst. Hatte sie keine,
        zählen die der Bewegung davor: eine schnelle Gegenbewegung läuft in die
        Pausen zurück, aus denen sie kam.
        """
        p = self.p
        if p.profile_source == "recent":
            return [ph for ph in bekannte[-p.max_profiles:]
                    if i - ph.bis <= p.profile_max_age_bars]

        def darin(x: Bewegung) -> list[Phase]:
            return [ph for ph in bekannte
                    if x.start_index <= (ph.von + ph.bis) / 2 <= x.ende_index]

        eigene = darin(b)
        if eigene or andere is None or andere.ende_index > b.start_index:
            return eigene
        return darin(andere)

    def treffer(self, b: Bewegung, andere: Bewegung | None,
                profile: Sequence[Profil], zonen: Sequence[Zone],
                atr: float) -> list[Treffer]:
        """Alle handelbaren Level der Bewegung, das zuerst erreichte vorn."""
        p = self.p
        tol = self.toleranz(b, atr)
        fremd = (fib_level(andere.start, andere.ende, p.fib_ratios).values()
                 if andere else ())
        out = []
        for ratio, kurs in sorted(
                fib_level(b.start, b.ende, p.fib_ratios).items()):
            if ratio >= p.stop_level:
                continue                      # dort liegt schon der Stop
            volumen = tuple(f"{name} {wert:.2f}" for profil in profile
                            for name, wert in profil.level().items()
                            if abs(wert - kurs) <= tol)
            if not volumen:
                continue
            arten = tuple(sorted({z.art for z in zonen
                                  if z.side is b.side and z.beruehrt(kurs, tol)}))
            if p.zone_required and not arten:
                continue
            fib = any(abs(f - kurs) <= tol for f in fremd)
            punkte = (1.0 + p.score_extra_level * (len(volumen) - 1)
                      + p.score_zone * len(arten) + p.score_fib * fib)
            if punkte >= p.min_score:
                out.append(Treffer(ratio, kurs, volumen, arten, fib, punkte))
        return out

    # ---- Ablauf ----------------------------------------------------------
    def prepare(self, candles: Sequence[Candle]) -> KonfluenzContext:
        p = self.p
        self._pruefen(candles)
        atr = ind.atr([c.high for c in candles], [c.low for c in candles],
                      [c.close for c in candles], p.atr_period)
        phasen = seitwaertsphasen(candles, atr, p.phase_min_bars, p.phase_max_atr)
        profile = {ph: volumenprofil(candles[ph.von:ph.bis + 1], p.profile_bins,
                                     p.value_area, p.min_volume_coverage)
                   for ph in phasen}
        ohne = sum(1 for v in profile.values() if v is None)
        if ohne:
            log.warning("%d von %d Seitwärtsphasen ohne brauchbares Volumen, "
                        "sie werden nicht benutzt", ohne, len(phasen))
        zonen = zonen_finden(candles, atr, p.structure_lookback, p.impulse_bars,
                             p.impulse_atr, p.base_max_bars, p.zone_max_age_bars)

        signals: dict[int, Signal] = {}
        zickzack = Zickzack(candles, atr, p.min_leg_atr)
        erledigt: set[str] = set()        # gehandelt oder ungültig
        geprueft: set[str] = set()
        bekannte: list[Phase] = []
        lebende: list[Zone] = []
        fi = zi = 0

        for i, bar in enumerate(candles):
            # 1. Einstieg prüfen, mit dem Stand vom Schluss der Vorkerze.
            a = atr[i - 1] if i else None
            if a and self.in_session(bar):
                paare = ((zickzack.aktuell, zickzack.vorige),
                         (zickzack.vorige, zickzack.aktuell))
                kandidaten = []
                for b, andere in paare:
                    if b is None or kennung(b) in erledigt:
                        continue
                    alter = i - 1 - b.ende_index
                    if not p.confirm_bars <= alter <= p.max_leg_age_bars:
                        continue
                    nutzbar = [profile[ph] for ph in
                               self.phasen_fuer(b, andere, bekannte, i)]
                    for t in self.treffer(b, andere, nutzbar, lebende, a):
                        s = self._einstieg(candles, i, b, t, a)
                        if s is not None:
                            kandidaten.append((t.punkte, s, b))
                            break          # tiefere Level kämen erst danach
                if kandidaten:
                    _, s, b = max(kandidaten, key=lambda k: k[0])
                    signals[i] = s
                    erledigt.add(kennung(b))

            # 2. Kerze i einarbeiten.
            zickzack.weiter(i)
            for b in (zickzack.aktuell, zickzack.vorige):
                if b is None:
                    continue
                k = kennung(b)
                ab = i if k in geprueft else b.ende_index + 1
                geprueft.add(k)
                if k not in erledigt and self._ueberlaufen(candles, b, ab, i):
                    erledigt.add(k)
            while fi < len(phasen) and phasen[fi].bekannt <= i:
                if profile[phasen[fi]] is not None:
                    bekannte.append(phasen[fi])
                fi += 1
            while zi < len(zonen) and zonen[zi].bekannt <= i:
                lebende.append(zonen[zi])
                zi += 1
            lebende = [z for z in lebende if z.gilt(i, p.zone_max_age_bars)]

        log.debug("%d Kerzen: %d Seitwärtsphasen, %d Zonen, %d Signale",
                  len(candles), len(phasen), len(zonen), len(signals))
        return KonfluenzContext(atr, signals, phasen, profile, zonen)

    def _ueberlaufen(self, candles: Sequence[Candle], b: Bewegung,
                     ab: int, bis: int) -> bool:
        stop = self.stop_kurs(b)
        for c in candles[ab:bis + 1]:
            if b.side is Side.LONG:
                if c.low <= stop or c.high > b.ende:
                    return True
            elif c.high >= stop or c.low < b.ende:
                return True
        return False

    def _einstieg(self, candles: Sequence[Candle], i: int, b: Bewegung,
                  t: Treffer, atr: float) -> Signal | None:
        p, bar, side = self.p, candles[i], b.side
        # Das Limit liegt nur im Markt, wenn der Kurs noch davor steht.
        if (candles[i - 1].close - t.kurs) * side.sign <= 0:
            return None
        if (bar.low > t.kurs) if side is Side.LONG else (bar.high < t.kurs):
            return None
        # Eröffnet die Kerze schon jenseits des Limits, gilt die Eröffnung.
        entry = min(t.kurs, bar.open) if side is Side.LONG else max(t.kurs, bar.open)
        stop = self.stop_kurs(b)
        risiko = (entry - stop) * side.sign
        if risiko <= 0:
            return None
        # Ob die Order gültig ist, steht vor der Kerze fest: das CRV zählt am
        # Limit, nicht am besseren Kurs nach einer Lücke.
        crv = abs(b.ende - t.kurs) / abs(t.kurs - stop)
        pips = risiko / self.pip
        if crv < p.min_rr or not p.min_stop_pips <= pips <= p.max_stop_pips:
            log.debug("%s %s: Level %g ausgelassen, CRV %.2f, Stop %.0f Pips",
                      bar.ts.isoformat(), kennung(b), t.ratio, crv, pips)
            return None
        teile = [f"Fib {t.ratio:g} ({t.kurs:.2f})", *t.volumen, *t.zonen]
        if t.anderes_fib:
            teile.append("zweites Fib")
        teile += [f"Punkte {t.punkte:g}", f"CRV {crv:.1f}"]
        ziel = b.ende
        if p.partial_fraction > 0:
            teil = entry + side.sign * p.partial_pips * self.pip
            ziel = (min if side is Side.LONG else max)(teil, b.ende)
        return Signal(ts=bar.ts, side=side, entry=entry, stop=stop,
                      target=ziel, atr=float(atr), adx=0.0,
                      reason=" · ".join(teile), final_target=b.ende,
                      source_id=kennung(b))

    # ---- Schnittstelle zur Maschine ---------------------------------------
    def evaluate(self, candles: Sequence[Candle], ctx: KonfluenzContext,
                 i: int) -> Signal | None:
        s = ctx.signals.get(i)
        if s is not None:
            log.info("Signal %s %s %.2f, Stop %.2f, Ziel %.2f: %s",
                     s.source_id, s.side.value, s.entry, s.stop, s.target, s.reason)
            if log.isEnabledFor(logging.DEBUG):
                for name, sitzung in self.sitzungen.items():
                    tag = s.ts.astimezone(sitzung.tz).date()
                    sp = sitzungsspanne(candles[max(0, i - 200):i + 1], sitzung, tag)
                    log.debug("  %s: %s", name, "keine Kerzen" if sp is None
                              else f"Hoch {sp.high:.2f}, Tief {sp.low:.2f}")
        return s
