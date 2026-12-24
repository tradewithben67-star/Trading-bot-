"""Pre-Market-Struktur aus Volumenprofilen.

Vor London und vor New York: Wo lag der Wert vorgestern, gestern und in Asien,
wohin wandert er, und an welchen Zonen lohnt sich heute der Blick?

Der Handelstag beginnt um 18:00 New York. "Gestern" ist der letzte volle
Handelstag; Wochenenden und Tage mit großen Lücken werden übersprungen. Benutzt
werden nur Kerzen, die bis `jetzt` abgeschlossen sind.

Das ist eine Beschreibung der Lage, keine geprüfte Handelsstrategie.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Sequence

from . import indicators as ind
from .config import PremarketConfig
from .model import Candle
from .sitzungen import Sitzung, zeitzone
from .value import TAGESBEGINN, Tagesprofil
from .volumenprofil import Profil, seitwaertsphasen

SITZUNGEN = {"london": "London", "newyork": "New York"}
TAG_MINUTEN = 23 * 60           # Handelstag ohne die Pause ab 17:00 New York
MIN_TAG = 0.6                   # verkürzte Feiertage zählen, halbe Tage und Lücken nicht
MIN_VOLUMEN = 0.8               # so viele Kerzen brauchen Volumen
MIN_ASIA_MINUTEN = 60           # vorher ist das Asia-Profil nur Zufall
MIN_TAGE_VORWOCHE = 3           # volle Handelstage
MAX_ALTER_TAGE = 10             # älter darf "vorgestern" nicht sein
MAX_SZENARIEN = 2               # je Seite
MAX_ZONEN_TEXT = 8              # hält die Nachricht kurz
MAX_TREFFER_TEXT = 4


class PremarketFehler(ValueError):
    """Kein ehrlicher Bericht möglich; der Text erklärt dem Nutzer, warum."""


@dataclass(frozen=True, slots=True)
class Bereich:
    """Ein Volumenprofil über ein Zeitfenster (UTC, `bis` ausschließlich)."""

    name: str               # "Vorgestern", "Gestern", "Asia", "Konsolidierung", "Letzte 100"
    von: datetime
    bis: datetime
    kerzen: int
    hoch: float
    tief: float
    profil: Profil          # .poc .vah .val .stufen .unten .hoehe


@dataclass(frozen=True, slots=True)
class Trend:
    richtung: str           # "long" | "short" | "neutral"
    gruende: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Szenario:
    seite: str              # "long" | "short"
    zone: tuple[float, float]   # unten, oben: hier wird auf eine Reaktion gewartet
    ziel: float
    ungueltig: float
    text: str               # ein deutscher Satz


@dataclass(frozen=True, slots=True)
class KeyArea:
    """Supply- oder Demand-Zone aus 30 min oder 1 h, noch nicht gebrochen."""

    art: str                # "supply" | "demand"
    unten: float
    oben: float
    seit: datetime          # Beginn der Zone, UTC
    zeitrahmen: tuple[str, ...]     # ("30m",), ("1h",) oder beide, wenn sie sich decken
    tests: int              # wie oft der Kurs seither schon dort war
    treffer: tuple[str, ...]        # Volumenlevel in der Zone, z. B. "POC gestern"
    punkte: float           # höher = stärker


@dataclass(frozen=True, slots=True)
class PreMarket:
    sitzung: str            # "london" | "newyork"
    stand: datetime         # Schluss der letzten benutzten Kerze, UTC
    kurs: float
    vorgestern: Bereich
    gestern: Bereich
    asia: Bereich
    konsolidierung: Bereich | None
    live: Bereich
    vorwoche: Bereich | None        # Profil der letzten vollen Woche
    woche: Bereich | None           # laufende Woche bis jetzt
    key_areas: tuple[KeyArea, ...]  # stärkste zuerst
    trend: Trend
    szenarien: tuple[Szenario, ...]


# ---- Zeit ----------------------------------------------------------------
def _handelstag(ts: datetime) -> date:
    """Der Tag, zu dem ein Zeitpunkt gehört; Sonntagabend zählt zu Montag."""
    ny = ts.astimezone(zeitzone("America/New_York"))
    return (ny + timedelta(hours=24 - TAGESBEGINN)).date()


def _tagesbeginn(tag: date) -> datetime:
    vortag = tag - timedelta(days=1)
    return datetime(vortag.year, vortag.month, vortag.day, TAGESBEGINN,
                    tzinfo=zeitzone("America/New_York")).astimezone(timezone.utc)


def _asia_fenster(text: str, heute: date, jetzt: datetime) -> tuple[datetime, datetime]:
    """Das Fenster des laufenden Handelstags."""
    sitzung = Sitzung.lesen("Asia", text)
    beginn = _tagesbeginn(heute)
    ende = _tagesbeginn(heute + timedelta(days=1))
    for tage in (-1, 0):
        von, bis = sitzung.grenzen(heute + timedelta(days=tage))
        if beginn <= von < ende and von < jetzt:
            return von, bis
    raise PremarketFehler("Die Asia-Session des laufenden Handelstags hat noch "
                          "nicht begonnen.")


# ---- Profile -------------------------------------------------------------
def _profil(candles: Sequence[Candle], cfg: PremarketConfig) -> Profil | None:
    """None, wenn zu vielen Kerzen das Volumen fehlt."""
    mit_volumen = sum(1 for c in candles if c.volume > 0)
    if not mit_volumen or mit_volumen < MIN_VOLUMEN * len(candles):
        return None
    p = Tagesprofil(cfg.price_step)
    for c in candles:
        p.dazu(c)
    poc, vah, val = p.bereich(cfg.value_area)
    lo, hi = min(p.vol), max(p.vol)
    return Profil(poc=poc, vah=vah, val=val,
                  stufen=tuple(p.vol.get(k, 0.0) for k in range(lo, hi + 1)),
                  unten=lo * cfg.price_step, hoehe=cfg.price_step)


def _bereich(name: str, candles: Sequence[Candle],
             cfg: PremarketConfig) -> Bereich | None:
    profil = _profil(candles, cfg)
    if profil is None:
        return None
    return Bereich(name=name, von=candles[0].ts,
                   bis=candles[-1].ts + timedelta(minutes=cfg.timeframe_minutes),
                   kerzen=len(candles), hoch=max(c.high for c in candles),
                   tief=min(c.low for c in candles), profil=profil)


def _pflicht(name: str, candles: Sequence[Candle], cfg: PremarketConfig) -> Bereich:
    b = _bereich(name, candles, cfg)
    if b is None:
        raise PremarketFehler(f"{name}: Den Kerzen fehlt das Volumen, ohne Volumen "
                              "gibt es kein Volumenprofil. Bitte die Kursquelle prüfen.")
    return b


def _konsolidierung(candles: Sequence[Candle], tage: tuple[date, date],
                    cfg: PremarketConfig) -> Bereich | None:
    """Die längste Seitwärtsphase der beiden Tage; bei Gleichstand die jüngere."""
    atr = ind.atr([c.high for c in candles], [c.low for c in candles],
                  [c.close for c in candles], cfg.atr_period)
    paare = [(c, a) for c, a in zip(candles, atr) if _handelstag(c.ts) in tage]
    drin = [c for c, _ in paare]
    # Eine Phase endet sonst erst mit dem Ausbruch. Ein erfundener am Schluss
    # sorgt dafür, dass auch die gestern noch laufende zählt.
    letzte = drin[-1]
    weit = letzte.close + 1e9
    ende = Candle(letzte.ts + timedelta(minutes=cfg.timeframe_minutes),
                  weit, weit, weit, weit)
    phasen = seitwaertsphasen(drin + [ende], [a for _, a in paare] + [None],
                              cfg.consolidation_min_bars, cfg.consolidation_max_atr)
    if not phasen:
        return None
    p = max(phasen, key=lambda p: (p.bis - p.von, p.von))
    return _bereich("Konsolidierung", drin[p.von:p.bis + 1], cfg)


def _vorwoche(candles: Sequence[Candle], volle_tage: Sequence[date], montag: date,
              cfg: PremarketConfig) -> Bereich | None:
    """None, wenn die Woche in den Daten nicht vollständig ist."""
    vor = montag - timedelta(days=7)
    von, bis = _tagesbeginn(vor), _tagesbeginn(montag)
    if candles[0].ts > von + timedelta(hours=2) or \
            sum(vor <= t < montag for t in volle_tage) < MIN_TAGE_VORWOCHE:
        return None
    return _bereich("Vorwoche", [c for c in candles if von <= c.ts < bis], cfg)


# ---- Trend und Szenarien -------------------------------------------------
def trend_aus(vorgestern: Bereich, gestern: Bereich, asia: Bereich,
              kurs: float) -> Trend:
    """Wertwanderung: POC und Mitte der Value Area steigen über alle drei
    Fenster = long, beide fallen = short, sonst neutral.

    Verglichen wird die Mitte, weil die Value Area der Nacht schmaler ist als
    die eines ganzen Tages. Die Lage des Kurses entscheidet nicht mit.
    """
    profile = [b.profil for b in (vorgestern, gestern, asia)]
    richtungen = []
    gruende = []
    for name, werte in (("POC", [p.poc for p in profile]),
                        ("Mitte der Value Area", [(p.vah + p.val) / 2 for p in profile])):
        a, b, c = werte
        r = 1 if a < b < c else -1 if a > b > c else 0
        richtungen.append(r)
        wort = {1: "steigt", -1: "fällt", 0: "wandert nicht klar"}[r]
        gruende.append(f"{name} {wort}: {_z(a)} → {_z(b)} → {_z(c)}.")
    summe = sum(richtungen)
    richtung = "long" if summe == 2 else "short" if summe == -2 else "neutral"

    p = gestern.profil
    if kurs > p.vah:
        lage, seite = f"über der gestrigen Value Area (VAH {_z(p.vah)})", "long"
    elif kurs < p.val:
        lage, seite = f"unter der gestrigen Value Area (VAL {_z(p.val)})", "short"
    else:
        lage, seite = (f"in der gestrigen Value Area ({_z(p.val)} bis {_z(p.vah)})",
                       "neutral")
    zusatz = ""
    if "neutral" not in (richtung, seite):
        zusatz = ", das passt dazu" if seite == richtung else ", das spricht dagegen"
    gruende.append(f"Kurs {_z(kurs)} liegt {lage}{zusatz}.")
    return Trend(richtung, tuple(gruende))


def _level(bereiche: Sequence[tuple[str, Bereich | None]]) -> dict[str, float]:
    return {f"{art} {name}": wert for name, b in bereiche if b is not None
            for art, wert in b.profil.level().items()}


def _szenarien(areas: Sequence[KeyArea], level: dict[str, float], richtung: str,
               stufe: float) -> tuple[Szenario, ...]:
    """Reaktion an einer Key Area, das nächste Volumenlevel dahinter als Ziel.

    Level, die näher liegen als die Zone hoch ist, zählen nicht als Ziel.
    """
    out: list[Szenario] = []
    for seite, art in (("long", "demand"), ("short", "supply")):
        if richtung not in (seite, "neutral"):
            continue
        g = 1 if seite == "long" else -1
        anzahl = 0
        for z in areas:
            if z.art != art or anzahl == MAX_SZENARIEN:
                continue
            nah, fern = (z.oben, z.unten) if g > 0 else (z.unten, z.oben)
            abstand = max(z.oben - z.unten, stufe)
            ziele = [(wert, name) for name, wert in level.items()
                     if (wert - nah) * g >= abstand]
            if not ziele:
                continue
            ziel, name = min(ziele, key=lambda x: abs(x[0] - nah))
            ungueltig = fern - g * stufe
            out.append(Szenario(
                seite, (z.unten, z.oben), ziel, ungueltig,
                f"{seite.capitalize()}: Reaktion an {art.capitalize()} {_z(z.unten)} bis "
                f"{_z(z.oben)} abwarten, nächstes Level {name} {_z(ziel)}, ungültig "
                f"{'unter' if g > 0 else 'über'} {_z(ungueltig)}."))
            anzahl += 1
        # Die stärksten Zonen, davon die nächste zuerst.
        out[len(out) - anzahl:] = sorted(
            out[len(out) - anzahl:], key=lambda s: -g * (s.zone[1] if g > 0 else s.zone[0]))
    return tuple(out)


# ---- Rechnen -------------------------------------------------------------
def berechnen(candles: Sequence[Candle], sitzung: str, jetzt: datetime,
              cfg: PremarketConfig) -> PreMarket:
    if sitzung not in SITZUNGEN:
        raise PremarketFehler(f"Unbekannte Sitzung {sitzung!r}, möglich sind: "
                              f"{', '.join(SITZUNGEN)}.")
    if jetzt.tzinfo is None:
        raise ValueError("jetzt braucht eine Zeitzone")
    dauer = timedelta(minutes=cfg.timeframe_minutes)
    candles = [c for c in candles if c.ts + dauer <= jetzt]
    if not candles:
        raise PremarketFehler("Zu wenig Historie: Es gibt keine abgeschlossene Kerze.")
    if len(candles) > 2:
        abstand = statistics.median(b.ts - a.ts for a, b in zip(candles, candles[1:]))
        if abstand != dauer:
            raise PremarketFehler(
                f"Der Bericht braucht {cfg.timeframe_minutes}-Minuten-Kerzen, die "
                f"Kursquelle liefert {abstand.total_seconds() / 60:g}-Minuten-Kerzen.")
    stand = candles[-1].ts + dauer
    if jetzt - stand > timedelta(minutes=cfg.max_age_minutes):
        raise PremarketFehler(
            f"Die Kurse sind zu alt: letzter Stand {_datum(stand)} {_uhr(stand)} Uhr "
            f"deutscher Zeit, erlaubt sind {cfg.max_age_minutes} Minuten. Läuft die "
            "Kursquelle, und ist der Markt offen?")

    heute = _handelstag(jetzt)
    tage: dict[date, list[Candle]] = {}
    for c in candles:
        tage.setdefault(_handelstag(c.ts), []).append(c)
    noetig = MIN_TAG * TAG_MINUTEN / cfg.timeframe_minutes
    volle = [t for t in sorted(tage)
             if t < heute and t.weekday() < 5 and len(tage[t]) >= noetig]
    if len(volle) < 2 or (heute - volle[-2]).days > MAX_ALTER_TAGE \
            or len(candles) < cfg.live_bars:
        raise PremarketFehler(
            "Zu wenig Historie: Für den Bericht braucht es zwei volle Handelstage vor "
            f"heute und {cfg.live_bars} Kerzen. Bitte mehr Kerzen laden.")
    tag_vor, tag_gestern = volle[-2:]

    von, bis = _asia_fenster(cfg.asia, heute, jetzt)
    nacht = [c for c in candles if von <= c.ts < bis]
    if len(nacht) * cfg.timeframe_minutes < MIN_ASIA_MINUTEN:
        raise PremarketFehler(
            f"Zu wenig Kerzen aus der Asia-Session der Nacht ({len(nacht)}). Es braucht "
            f"mindestens {MIN_ASIA_MINUTEN} Minuten Handel.")

    vorgestern = _pflicht("Vorgestern", tage[tag_vor], cfg)
    gestern = _pflicht("Gestern", tage[tag_gestern], cfg)
    asia = _pflicht("Asia", nacht, cfg)
    live = _pflicht(f"Letzte {cfg.live_bars}", candles[-cfg.live_bars:], cfg)
    konsolidierung = _konsolidierung(candles, (tag_vor, tag_gestern), cfg)
    montag = heute - timedelta(days=heute.weekday())
    vorwoche = _vorwoche(candles, volle, montag, cfg)
    wochenbeginn = _tagesbeginn(montag)
    woche = _bereich("Woche", [c for c in candles if c.ts >= wochenbeginn], cfg)

    # Am ersten Handelstag ist die Woche nur die Nacht: nicht doppelt zählen.
    erster_tag = not any(montag <= t < heute for t in tage)
    level = _level((("gestern", gestern), ("vorgestern", vorgestern), ("Asia", asia),
                    ("Vorwoche", vorwoche), ("Woche", None if erster_tag else woche)))
    if konsolidierung is not None:
        level["POC Konsolidierung"] = konsolidierung.profil.poc

    kurs = candles[-1].close
    # Erst hier: keyareas braucht selbst die Datenklassen aus diesem Modul.
    from .keyareas import key_areas
    areas = tuple(key_areas(candles, level, kurs, cfg))
    trend = trend_aus(vorgestern, gestern, asia, kurs)
    return PreMarket(sitzung=sitzung, stand=stand, kurs=kurs, vorgestern=vorgestern,
                     gestern=gestern, asia=asia, konsolidierung=konsolidierung,
                     live=live, vorwoche=vorwoche, woche=woche, key_areas=areas,
                     trend=trend,
                     szenarien=_szenarien(areas, level, trend.richtung, cfg.price_step))


# ---- Nachricht -----------------------------------------------------------
def _z(wert: float) -> str:
    """3590.27 -> 3.590,27"""
    return f"{wert:,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def _de(ts: datetime) -> datetime:
    return ts.astimezone(zeitzone("Europe/Berlin"))


def _uhr(ts: datetime) -> str:
    return f"{_de(ts):%H:%M}"


def _tag(t: date) -> str:
    return f"{('Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa', 'So')[t.weekday()]} {t:%d.%m.}"


def _datum(ts: datetime) -> str:
    return _tag(_de(ts).date())


def _spanne(b: Bereich) -> str:
    """"Mo 07.12. 14:00 bis 19:30", das zweite Datum nur, wenn es ein anderes ist."""
    ende = _uhr(b.bis)
    if _de(b.von).date() != _de(b.bis).date():
        ende = f"{_datum(b.bis)} {ende}"
    return f"{_datum(b.von)} {_uhr(b.von)} bis {ende}"


def _woche_text(b: Bereich) -> str:
    return f"{_tag(_handelstag(b.von))} bis {_tag(_handelstag(b.bis - timedelta(seconds=1)))}"


def _zone_text(z: KeyArea) -> list[str]:
    tests = "frisch" if z.tests == 0 else f"{z.tests}x getestet"
    punkt = "🔴" if z.art == "supply" else "🟢"
    out = [f"{punkt} {z.art.capitalize()} {_z(z.unten)} bis {_z(z.oben)} "
           f"({'+'.join(z.zeitrahmen)}, {tests})"]
    if z.treffer:
        rest = len(z.treffer) - MAX_TREFFER_TEXT
        out.append("   mit " + ", ".join(z.treffer[:MAX_TREFFER_TEXT])
                   + (f" (+{rest})" if rest > 0 else ""))
    return out


def text(pm: PreMarket) -> str:
    zeilen = [f"Pre-Market {SITZUNGEN.get(pm.sitzung, pm.sitzung)} · {_datum(pm.stand)}",
              f"Kurs {_z(pm.kurs)} · Stand {_uhr(pm.stand)} Uhr deutscher Zeit",
              "", f"TREND: {pm.trend.richtung.upper()}"]
    zeilen += [f"• {g}" for g in pm.trend.gruende]
    zeilen.append("Das beschreibt die Struktur und ist kein Einstiegssignal.")

    # Vor London läuft Asien noch: dann reicht das Profil nur bis zum Stand.
    asia = "bis jetzt" if pm.asia.bis == pm.stand else _spanne(pm.asia)
    zeilen += ["", "LEVEL (VAH / POC / VAL)"]
    for kopf, b in ((f"Asia ({asia})", pm.asia),
                    (f"Gestern ({_tag(_handelstag(pm.gestern.von))})", pm.gestern),
                    (f"Vorgestern ({_tag(_handelstag(pm.vorgestern.von))})", pm.vorgestern),
                    ("Diese Woche", pm.woche),
                    ("Vorwoche", pm.vorwoche),
                    (f"{pm.live.name} Kerzen", pm.live)):
        if b is None:
            zeilen.append(f"{kopf}: zu wenig Daten")
            continue
        p = b.profil
        zusatz = f" ({_woche_text(b)})" if b is pm.vorwoche else ""
        zeilen += [kopf + zusatz, f"   {_z(p.vah)} / {_z(p.poc)} / {_z(p.val)}"]
    if pm.konsolidierung is not None:
        zeilen += [f"POC Konsolidierung {_z(pm.konsolidierung.profil.poc)}",
                   f"   {_spanne(pm.konsolidierung)}"]
    else:
        zeilen.append("Konsolidierung: keine in den zwei Tagen")

    zeilen += ["", "KEY AREAS"]
    areas = sorted(pm.key_areas[:MAX_ZONEN_TEXT], key=lambda z: z.art != "supply")
    for z in areas:
        zeilen += _zone_text(z)
    if not areas:
        zeilen.append("Keine offene Supply- oder Demand-Zone gefunden.")

    zeilen += ["", "WOFÜR WIR GUCKEN"]
    zeilen += [f"• {s.text}" for s in pm.szenarien]
    if not pm.szenarien:
        zeilen.append("Keine passende Key Area in Trendrichtung, also abwarten.")
    zeilen += ["", "Nur Beobachtung der Lage, keine Anlageberatung."]
    return "\n".join(zeilen)
