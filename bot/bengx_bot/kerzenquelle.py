"""Kerzen für den Pre-Market-Bericht: aus MetaTrader 5 oder aus einer CSV.

Beide Quellen liefern abgeschlossene 15-min-Kerzen in UTC, etwa 25 Handelstage.

MetaTrader beschriftet Kerzen und Ticks mit der **Uhr des Brokers**, verpackt
als Sekunden seit 1970. Die Dokumentation des Python-Pakets nennt das UTC; am
Terminal liegen die Werte aber um den Versatz des Servers daneben, meist zwei
oder drei Stunden. Welche Uhr gilt, sagt MT5_ZEITZONE. Fehlt sie, müssen zwei
Dinge zusammenpassen, sonst gibt es eine Meldung statt falscher Zeiten:

1. der jüngste Tick, verglichen mit der echten Uhr: der Versatz von heute
2. die Wochenöffnungen in den Kerzen: Gold öffnet um 18 Uhr New York. Das
   zeigt auch, nach welcher Regel der Broker auf Sommerzeit umstellt.
"""

from __future__ import annotations

import csv
import logging
import re
import time
from collections import Counter
from datetime import datetime, timedelta, timezone, tzinfo
from typing import Any, Callable, Mapping, Protocol, Sequence

from .config import Config
from .data import load_csv
from .maerkte import bereinigen
from .model import Candle
from .mt5bruecke import BrueckeSettings
from .sitzungen import zeitzone
from .timeframes import resample

log = logging.getLogger(__name__)

RASTER = 15                                # Minuten
KERZE = RASTER * 60                        # Sekunden
HANDELSTAGE = 25
ANZAHL = (HANDELSTAGE + 5) * 24 * 60 // RASTER     # eine Woche Reserve, siehe _zone
SPANNE = timedelta(days=HANDELSTAGE * 7 // 5 + 5)
TOLERANZ = 180                             # so alt darf der Tick sein, Sekunden
VERSUCHE = 3                               # das Terminal lädt Historie nach
WOCHENENDE = 40 * 3600                     # ab dieser Lücke zählt eine Öffnung
ZONEN = ("New_York+7", "Europe/Athens", "Europe/London", "Europe/Berlin", "UTC")
HINWEIS = ("Trag in bot/.env die Serverzeit deines Brokers ein, "
           "zum Beispiel MT5_ZEITZONE=New_York+7 oder MT5_ZEITZONE=Europe/Athens.")


class Quelle(Protocol):
    name: str

    def laden(self) -> list[Candle]: ...


def quelle_aus(cfg: Config, umgebung: Mapping[str, str], mt5: Any = None,
               uhr: Callable[[], float] = time.time) -> Quelle:
    """MetaTrader bei MT5=1, sonst die CSV. Verbunden wird erst in `laden`."""
    if BrueckeSettings.from_env(dict(umgebung)).an:
        return Mt5Quelle(umgebung.get("MT5_SYMBOL", ""),
                         umgebung.get("MT5_ZEITZONE", ""), mt5, uhr)
    return CsvQuelle(cfg.data.csv, cfg.data.timezone)


# ---- CSV ------------------------------------------------------------------
class CsvQuelle:
    def __init__(self, pfad: str, zone: str = "UTC") -> None:
        self.pfad, self.zone = pfad, zone
        self.name = f"CSV {pfad}"

    def laden(self) -> list[Candle]:
        try:
            kerzen = load_csv(self.pfad, zeitzone(self.zone))
        except OSError as exc:
            raise ConnectionError(f"Kursdatei nicht lesbar: {exc}") from exc
        except (UnicodeError, csv.Error) as exc:
            raise ValueError(f"{self.pfad} ist keine lesbare CSV-Datei: {exc}") from exc
        if len(kerzen) < 2:
            raise ValueError(f"{self.pfad} enthält zu wenige Kerzen")
        ab = kerzen[-1].ts - SPANNE
        kerzen = [c for c in kerzen if c.ts >= ab]
        return self._zusammenfassen(kerzen)

    def _zusammenfassen(self, kerzen: list[Candle]) -> list[Candle]:
        abstaende = Counter(int((b.ts - a.ts).total_seconds())
                            for a, b in zip(kerzen, kerzen[1:]))
        if not abstaende:
            raise ValueError(f"{self.pfad} enthält zu wenige Kerzen")
        raster = abstaende.most_common(1)[0][0]
        if raster <= 0 or KERZE % raster:
            grund = "zu grob" if raster > KERZE else "nicht glatt in 15 min teilbar"
            raise ValueError(
                f"Die Kerzen in {self.pfad} haben {raster / 60:g} min, das ist {grund}. "
                "Der Pre-Market-Bericht braucht 1, 3, 5 oder 15 min: andere CSV in "
                "data.csv eintragen oder mit MT5=1 direkt aus MetaTrader lesen.")
        # Nur volle Kerzen: die letzte muss bis an ihr Ende belegt sein.
        ende = kerzen[-1].ts + timedelta(seconds=raster)
        return [c for c in resample(kerzen, RASTER, drop_incomplete=False)
                if c.ts + timedelta(seconds=KERZE) <= ende]


# ---- MetaTrader 5 -----------------------------------------------------------
class Mt5Quelle:
    """Liest M15 aus dem offenen Terminal. Handelt nie und trennt nie."""

    def __init__(self, symbol: str = "", zone: str = "", mt5: Any = None,
                 uhr: Callable[[], float] = time.time,
                 pause: Callable[[float], None] = time.sleep) -> None:
        self.symbol, self.zone = symbol.strip(), zone.strip()
        self.mt5, self.uhr, self.pause = mt5, uhr, pause
        self.name = f"MetaTrader 5 {self.symbol}".strip()

    def laden(self) -> list[Candle]:
        mt5 = self._verbinden()
        symbol = self._symbol(mt5)
        self.name = f"MetaTrader 5 {symbol}"
        jetzt, tick, kerzen = self._holen(mt5, symbol)
        marken = [int(k["time"]) for k in kerzen]
        zone, ab = self._zone(tick, jetzt, marken)
        raus = {}
        for marke, k in zip(marken, kerzen):
            if marke < ab:
                continue
            # Fertig, wenn der Server schon weiter ist oder längst Ruhe herrscht.
            ts = _utc(marke, zone)
            if marke + KERZE > tick and ts.timestamp() + KERZE + TOLERANZ > jetzt:
                continue
            raus[ts] = Candle(ts, float(k["open"]), float(k["high"]), float(k["low"]),
                              float(k["close"]), float(k["tick_volume"]))
        return [raus[ts] for ts in sorted(raus)]

    # ---- Verbindung -------------------------------------------------------
    def _verbinden(self) -> Any:
        if self.mt5 is None:
            try:
                import MetaTrader5             # noqa: N813
            except ImportError as exc:
                raise ConnectionError(
                    "Das Paket MetaTrader5 fehlt. Es gibt es nur für Windows.\n"
                    "Installieren mit:  pip install MetaTrader5") from exc
            self.mt5 = MetaTrader5
        mt5 = self.mt5
        # Die Verbindung gilt für das ganze Programm. Hat die Brücke sie schon,
        # wird sie mitbenutzt; shutdown() würde sie auch der Brücke wegnehmen.
        info = mt5.terminal_info()
        if info is None:
            if not mt5.initialize():
                raise ConnectionError(
                    "MetaTrader 5 antwortet nicht. Ist das Terminal offen und "
                    f"angemeldet? ({mt5.last_error()})")
            info = mt5.terminal_info()
        if info is not None and not getattr(info, "connected", True):
            raise ConnectionError("MetaTrader 5 ist offen, hat aber keine "
                                  "Verbindung zum Broker.")
        return mt5

    def _symbol(self, mt5: Any) -> str:
        if self.symbol:
            info = mt5.symbol_info(self.symbol)
            if info is None:
                gold = ", ".join(s.name for s in _goldsymbole(mt5)[:5])
                raise ValueError(
                    f"MT5_SYMBOL={self.symbol} gibt es bei deinem Broker nicht."
                    + (f" Gold heißt dort: {gold}" if gold else ""))
        else:
            gold = _goldsymbole(mt5)
            if not gold:
                raise ValueError(
                    "Ich finde bei deinem Broker kein Gold-Symbol. Trag den Namen "
                    "aus der Marktübersicht in bot/.env ein, zum Beispiel "
                    "MT5_SYMBOL=XAUUSD")
            info = gold[0]
        # Ohne Eintrag in der Marktübersicht liefert das Terminal keine Ticks.
        if not info.visible and not mt5.symbol_select(info.name, True):
            raise ConnectionError(f"{info.name} lässt sich nicht in die Marktübersicht "
                                  f"holen ({mt5.last_error()})")
        return info.name

    def _holen(self, mt5: Any, symbol: str) -> tuple[float, int, Any]:
        """Uhrzeit, jüngster Tick und Kerzen, die zueinander passen.

        Die Kerzen kommen zuletzt: So ist eine Kerze, die nach Uhr und Tick
        vorbei ist, auch wirklich vollständig gelesen.
        """
        for n in range(VERSUCHE):
            if n:
                self.pause(1.0)
            jetzt = self.uhr()
            tick = mt5.symbol_info_tick(symbol)
            kerzen = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, ANZAHL)
            if tick is None or not tick.time or kerzen is None or not len(kerzen):
                continue
            if int(kerzen[-1]["time"]) + KERZE > tick.time:
                return jetzt, int(tick.time), kerzen
        raise ConnectionError(
            f"MetaTrader liefert für {symbol} keine aktuellen 15-min-Kerzen "
            f"({mt5.last_error()}). Öffne den M15-Chart einmal, damit das Terminal "
            "die Historie lädt.")

    # ---- Zeitzone -----------------------------------------------------------
    def _zone(self, tick: int, jetzt: float, marken: Sequence[int]) -> tuple[tzinfo, int]:
        """Die Zone des Servers und die erste Marke, für die sie belegt ist.

        Die angebrochene Woche am Anfang hat keine Öffnung in den Daten. Wurde
        direkt danach die Uhr umgestellt, wäre ihre Zeit geraten: Sie fällt weg.
        """
        oeffnungen = [b for a, b in zip(marken, marken[1:]) if b - a >= WOCHENENDE]
        if self.zone:
            return self._feste_zone(tick, jetzt, oeffnungen), marken[0]

        moeglich = [(n, zeitzone(n)) for n in ZONEN]
        moeglich += [(f"UTC{h:+d}", timezone(timedelta(hours=h))) for h in range(-12, 15)]
        nach_kerzen = [(n, z) for n, z in moeglich
                       if oeffnungen and all(_oeffnet_richtig(m, z) for m in oeffnungen)]
        passend = [z for _, z in nach_kerzen
                   if abs(_utc(tick, z).timestamp() - jetzt) <= TOLERANZ]
        # Mehrere Regeln sind in Ordnung, solange sie dieselben Zeiten ergeben.
        if passend and all(_utc(m, z) == _utc(m, passend[0])
                           for z in passend[1:] for m in marken if m >= oeffnungen[0]):
            return passend[0], oeffnungen[0]

        rest = (tick - jetzt + 1800) % 3600 - 1800
        if not oeffnungen:
            grund = "in der Historie fehlt eine Wochenöffnung zum Vergleich"
        elif abs(rest) > TOLERANZ:
            grund = ("der letzte Kurs ist alt (Wochenende, Feiertag oder Handelspause) "
                     "oder die Uhr deines Rechners geht falsch")
        else:
            grund = "der letzte Kurs und die Wochenöffnungen in den Kerzen widersprechen sich"
        tipp = next((n for n, _ in nach_kerzen if n in ZONEN), "")
        raise ValueError(
            f"Die Serverzeit von MetaTrader ist nicht sicher erkennbar: {grund}. {HINWEIS}"
            + (f" Nach den Kerzen passt vermutlich {tipp}." if tipp else ""))

    def _feste_zone(self, tick: int, jetzt: float, oeffnungen: Sequence[int]) -> tzinfo:
        try:
            zone = zeitzone(self.zone)
        except ValueError as exc:
            raise ValueError(f"MT5_ZEITZONE ist nicht brauchbar: {exc}. {HINWEIS}") from exc
        voraus = _utc(tick, zone).timestamp() - jetzt
        if voraus > TOLERANZ:
            raise ValueError(
                f"Mit MT5_ZEITZONE={self.zone} läge der letzte Kurs {voraus / 60:.0f} min in "
                "der Zukunft. Die Zone oder die Uhr deines Rechners stimmt nicht.")
        if not all(_oeffnet_richtig(m, zone) for m in oeffnungen):
            log.warning("Mit MT5_ZEITZONE=%s öffnet Gold nicht jede Woche um 18 Uhr New "
                        "York. Bitte prüfen, ob die Zone stimmt.", self.zone)
        return zone


def _utc(marke: int, zone: tzinfo) -> datetime:
    """Serverzeit, als Unix-Sekunden verkleidet, in echtes UTC."""
    wand = datetime.fromtimestamp(marke, timezone.utc).replace(tzinfo=zone)
    return wand.astimezone(timezone.utc)


def _oeffnet_richtig(marke: int, zone: tzinfo) -> bool:
    return _utc(marke, zone).astimezone(zeitzone("America/New_York")).hour == 18


def _goldsymbole(mt5: Any) -> list[Any]:
    """Gold-Symbole des Brokers, das beste zuerst.

    XAUUSD vor GOLD, denn GOLD kann auch eine Aktie sein. Danach zählt, was in
    der Marktübersicht steht. GOLD mit Ziffern wäre ein Future und fällt weg.
    """
    def rang(s: Any) -> tuple:
        return (bereinigen(s.name) != "XAUUSD", not s.visible, len(s.name), s.name)

    return sorted((s for s in mt5.symbols_get() or ()
                   if bereinigen(s.name) == "XAUUSD"
                   or re.fullmatch(r"GOLD([._\-#]?[A-Z]?|[._\-#][A-Z]+)", s.name.upper())),
                  key=rang)
