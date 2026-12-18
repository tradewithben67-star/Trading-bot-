"""Gold gegen Silber: Signale für den Paarhandel.

Statistische Arbitrage im Kleinen. Gold und Silber laufen meist
zusammen. Reißt der Abstand zwischen beiden ungewöhnlich weit auf, wird
das zurückliegende Metall gekauft und das vorauslaufende verkauft — in
der Erwartung, dass sich der Abstand wieder schließt. Die Richtung des
Gesamtmarkts ist damit größtenteils abgesichert.

Dieses Modul rechnet und entscheidet nur. Es spricht mit niemandem:
Kurse kommen von außen herein (MetaTrader oder CSV), Meldungen gehen als
Text hinaus. So ist alles ohne Netz und ohne Terminal prüfbar.

Die Regeln (Startwerte, siehe `Regeln`):

* Spread = ln(Gold) − β · ln(Silber). β aus den letzten 500 Kerzen
  (5 Minuten, also knapp zwei Handelstage).
* z = Abstand des Spreads von seinem Mittel der letzten 100 Kerzen
  (gut 8 Stunden), gemessen in Schwankungen.
* Halbwertszeit aus den letzten 500 Kerzen. Über 60 Minuten: kein Trade.
* Einstieg bei |z| ≥ 2. z positiv: Gold verkaufen, Silber kaufen.
  z negativ: Gold kaufen, Silber verkaufen.
* Ausstieg bei z = 0 (Ziel), |z| ≥ 3,5 (Stop), nach 2 Stunden, vor den
  US-Daten um 08:30 New Yorker Zeit und um 17:30 deutscher Zeit.
* Neue Trades nur 09:00–17:00 deutscher Zeit und nicht 08:00–09:00
  New Yorker Zeit. Höchstens 4 Trades und 2 Stops am Tag, immer nur ein
  Paar gleichzeitig.
* Risiko 0,5 % des Kontos bis zum Stop. Die Kosten beider Seiten dürfen
  höchstens ein Viertel des erwarteten Wegs zurück zu z = 0 sein.

Uhrzeiten ohne Zeitzonen-Datenbank: Unter Windows bringt Python keine
IANA-Datenbank mit (`zoneinfo` bräuchte dort das Zusatzpaket `tzdata`).
Die Regeln für die Sommerzeit in Europa und den USA sind kurz und fest,
deshalb stehen sie hier selbst.

Kein Versprechen auf Gewinn: Ob das innerhalb eines Tages nach Kosten
trägt, ist nicht belegt. Erst über echte Daten zurückrechnen
(`paar --gold-csv … --silber-csv …`), dann auf dem Demokonto mitlaufen.
"""

from __future__ import annotations

import json
import math
from collections import deque
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta, timezone
from datetime import time as Uhrzeit
from pathlib import Path
from typing import Any, Sequence

from .gruppen import de
from .model import Candle

UTC = timezone.utc


# ---- Uhrzeiten --------------------------------------------------------------
def _sonntage(jahr: int, monat: int) -> list[date]:
    tag = date(jahr, monat, 1)
    tag += timedelta(days=(6 - tag.weekday()) % 7)
    raus = []
    while tag.month == monat:
        raus.append(tag)
        tag += timedelta(days=7)
    return raus


def _um(tag: date, stunde: int) -> datetime:
    return datetime(tag.year, tag.month, tag.day, stunde, tzinfo=UTC)


def berlin(zeitpunkt: datetime) -> datetime:
    """Deutsche Zeit. Sommerzeit: letzter Sonntag im März bis letzter
    Sonntag im Oktober, jeweils um 01:00 UTC."""
    utc = zeitpunkt.astimezone(UTC)
    beginn = _um(_sonntage(utc.year, 3)[-1], 1)
    ende = _um(_sonntage(utc.year, 10)[-1], 1)
    stunden = 2 if beginn <= utc < ende else 1
    return utc.astimezone(timezone(timedelta(hours=stunden)))


def new_york(zeitpunkt: datetime) -> datetime:
    """New Yorker Zeit. Sommerzeit: zweiter Sonntag im März 02:00 Ortszeit
    (07:00 UTC) bis erster Sonntag im November 02:00 Ortszeit (06:00 UTC)."""
    utc = zeitpunkt.astimezone(UTC)
    beginn = _um(_sonntage(utc.year, 3)[1], 7)
    ende = _um(_sonntage(utc.year, 11)[0], 6)
    stunden = -4 if beginn <= utc < ende else -5
    return utc.astimezone(timezone(timedelta(hours=stunden)))


def _uhrzeit(text: str) -> Uhrzeit:
    stunde, _, minute = text.strip().partition(":")
    return Uhrzeit(int(stunde), int(minute or 0))


def _hhmm(zeitpunkt: datetime) -> str:
    return berlin(zeitpunkt).strftime("%H:%M")


# ---- Regeln und Marktdaten ----------------------------------------------------
@dataclass
class Regeln:
    """Alle Zahlen der Strategie an einer Stelle. Es sind Startwerte."""

    einstieg_z: float = 2.0
    stop_z: float = 3.5
    ziel_z: float = 0.0
    beta_kerzen: int = 500
    z_kerzen: int = 100
    hw_kerzen: int = 500
    hw_max_min: float = 60.0
    kerze_min: int = 5
    zeitstop_min: int = 120
    max_trades: int = 4
    max_stops: int = 2
    kostenfaktor: float = 4.0          # erwarteter Weg ≥ 4 × Kosten
    risiko: float = 0.005              # 0,5 % des Kontos bis zum Stop
    max_hebel: float = 5.0             # Gold + Silber zusammen höchstens 5 × Konto
    start: str = "09:00"               # deutsche Zeit: neue Trades ab
    ende: str = "17:00"                # deutsche Zeit: neue Trades bis
    schluss: str = "17:30"             # deutsche Zeit: alles zu
    news_von: str = "08:00"            # New Yorker Zeit: keine neuen Trades
    news_schliessen: str = "08:25"     # New Yorker Zeit: offene Trades schließen
    news_bis: str = "09:00"            # New Yorker Zeit: Pause vorbei

    def pruefen(self) -> None:
        if not 0 < self.einstieg_z < self.stop_z:
            raise ValueError("einstieg_z muss zwischen 0 und stop_z liegen")
        if not 0 <= self.ziel_z < self.einstieg_z:
            raise ValueError("ziel_z muss zwischen 0 und einstieg_z liegen")
        for name in ("beta_kerzen", "z_kerzen", "hw_kerzen"):
            if getattr(self, name) < 20:
                raise ValueError(f"{name} braucht mindestens 20 Kerzen")
        if not 0 < self.risiko <= 0.05:
            raise ValueError("risiko muss zwischen 0 und 5 % liegen")
        if self.max_trades < 1 or self.max_stops < 1:
            raise ValueError("max_trades und max_stops müssen mindestens 1 sein")
        if self.kostenfaktor < 1:
            raise ValueError("kostenfaktor muss mindestens 1 sein")
        if self.max_hebel <= 0:
            raise ValueError("max_hebel muss größer als 0 sein")
        if not _uhrzeit(self.start) < _uhrzeit(self.ende) <= _uhrzeit(self.schluss):
            raise ValueError("start < ende ≤ schluss, bitte")
        if not (_uhrzeit(self.news_von) <= _uhrzeit(self.news_schliessen)
                < _uhrzeit(self.news_bis)):
            raise ValueError("news_von ≤ news_schliessen < news_bis, bitte")

    @property
    def kerzen_noetig(self) -> int:
        return max(self.beta_kerzen, self.z_kerzen, self.hw_kerzen + 1)


@dataclass
class Bein:
    """Was man über eine Seite des Paares zum Handeln wissen muss."""

    symbol: str
    spread: float          # Abstand Geld/Brief in Kurseinheiten ($)
    slippage: float        # angenommener Schlupf je Ausführung, in $
    kontrakt: float        # Unzen je Lot
    schritt: float = 0.01  # kleinster Lot-Schritt
    minimum: float = 0.01  # kleinste Lotgröße
    stellen: int = 2       # Nachkommastellen des Kurses

    def kostenanteil(self, preis: float) -> float:
        """Kosten für Hin und Zurück als Anteil am Nominalwert."""
        if preis <= 0:
            return math.inf
        return (self.spread + 2.0 * self.slippage) / preis


@dataclass
class Markt:
    gold: Bein
    silber: Bein
    konto_usd: float


# ---- Rechnen ------------------------------------------------------------------
class _Fenster:
    """Laufende Summen und Produktsummen über die letzten `laenge` Vektoren.

    Spart das Neurechnen über 500 Kerzen bei jeder neuen Kerze — sonst
    dauerte ein Rückblick über Jahre Stunden. Damit sich Rundungsfehler
    nicht aufsummieren, wird regelmäßig von vorn gerechnet.
    """

    NEU_RECHNEN = 5000

    def __init__(self, dim: int, laenge: int) -> None:
        self.dim, self.laenge = dim, laenge
        self.werte: deque[tuple[float, ...]] = deque()
        self._seit = 0
        self._null()

    def _null(self) -> None:
        self.s = [0.0] * self.dim
        self.ss = [[0.0] * self.dim for _ in range(self.dim)]

    def _addieren(self, v: tuple[float, ...], faktor: float) -> None:
        for i in range(self.dim):
            self.s[i] += faktor * v[i]
            for j in range(i, self.dim):
                self.ss[i][j] += faktor * v[i] * v[j]

    def dazu(self, v: tuple[float, ...]) -> None:
        self.werte.append(v)
        self._addieren(v, 1.0)
        if len(self.werte) > self.laenge:
            self._addieren(self.werte.popleft(), -1.0)
        self._seit += 1
        if self._seit >= self.NEU_RECHNEN:
            self._null()
            for w in self.werte:
                self._addieren(w, 1.0)
            self._seit = 0

    @property
    def voll(self) -> bool:
        return len(self.werte) >= self.laenge

    def mittel(self, i: int) -> float:
        return self.s[i] / len(self.werte)

    def cov(self, i: int, j: int) -> float:
        if i > j:
            i, j = j, i
        n = len(self.werte)
        return self.ss[i][j] / n - (self.s[i] / n) * (self.s[j] / n)


@dataclass(frozen=True)
class Werte:
    """Der Stand nach einer Kerze."""

    beta: float
    z: float
    sigma: float                 # Schwankung des Spreads (log), aus dem z-Fenster
    halbwertszeit_min: float     # math.inf, wenn der Spread nicht zurückläuft
    spread: float
    mittel: float


# ---- Zustand ------------------------------------------------------------------
@dataclass
class Offen:
    nummer: int
    richtung: int            # +1: Gold kaufen, Silber verkaufen. −1: umgekehrt
    seit: str                # ISO, UTC
    z: float
    beta: float
    gold_preis: float
    silber_preis: float
    gold_usd: float
    silber_usd: float
    gold_lot: float
    silber_lot: float
    risiko_usd: float
    kosten_usd: float

    @property
    def seit_dt(self) -> datetime:
        return datetime.fromisoformat(self.seit)


@dataclass
class Abschluss:
    nummer: int
    richtung: int
    seit: str
    bis: str
    grund: str
    z_ein: float
    z_aus: float | None
    ergebnis_usd: float
    r: float


@dataclass
class Meldung:
    art: str                 # einstieg, ausstieg, bilanz
    text: str
    daten: dict[str, Any] = field(default_factory=dict)


GRUENDE = {
    "ziel": "Ziel erreicht – z ist zurück bei 0",
    "stop": "Stop – z hat ±3,5 erreicht, die Beziehung bricht",
    "zeit": "Zeitstop – 2 Stunden ohne Rückkehr",
    "news": "Gleich kommen US-Daten – vorher raus",
    "schluss": "Tagesschluss",
    "tageswechsel": "Neuer Tag – das Paar hätte gestern schon zu sein müssen",
}


def _seiten(richtung: int) -> tuple[str, str]:
    return ("KAUFEN", "VERKAUFEN") if richtung > 0 else ("VERKAUFEN", "KAUFEN")


def _vz(z: float) -> str:
    return ("+" if z >= 0 else "-") + de(abs(z), 2)


def _geld(usd: float) -> str:
    return ("+" if usd >= 0 else "-") + de(abs(usd), 0) + " $"


def _lots(usd: float, preis: float, bein: Bein) -> float:
    if bein.kontrakt <= 0 or preis <= 0 or usd <= 0:
        return 0.0
    schritt = bein.schritt if bein.schritt > 0 else 0.01
    roh = usd / (preis * bein.kontrakt)
    return round(math.floor(roh / schritt + 1e-9) * schritt, 8)


def _lot_text(lot: float) -> str:
    return de(lot, 2) if abs(round(lot, 2) - lot) < 1e-9 else de(lot, 3)


class PaarSignale:
    """Merkt sich die Kerzen, rechnet die Werte und entscheidet."""

    def __init__(self, regeln: Regeln | None = None,
                 zustand_datei: str | Path | None = None) -> None:
        self.r = regeln or Regeln()
        self.r.pruefen()
        self._anker: tuple[float, float] | None = None
        self._letzt: tuple[float, float] | None = None
        self.werte: Werte | None = None
        self.kerzen_vergessen()
        self.grund = ""                       # warum zuletzt kein Einstieg

        self.offen: Offen | None = None
        self.tag = ""                         # deutsches Datum, ISO
        self.trades_heute = 0
        self.stops_heute = 0
        self.heute: list[Abschluss] = []
        self.alle: list[Abschluss] = []
        self.nummer = 0
        self.fenster_tag = ""                 # an diesem Tag lief der Bot im Handelsfenster
        self.bilanz_tag = ""                  # an diesem Tag ging die Bilanz raus
        self.datei = Path(zustand_datei) if zustand_datei else None
        self._laden()

    # ---- Kerzen ------------------------------------------------------------
    def kerzen_vergessen(self) -> None:
        """Leert die Rechenfenster. Ein offenes Paar und die Tageszähler bleiben."""
        self._fb = _Fenster(2, self.r.beta_kerzen)
        self._fz = _Fenster(2, self.r.z_kerzen)
        self._fh = _Fenster(4, self.r.hw_kerzen)
        self._anker = None
        self._letzt = None
        self.kerzen = 0
        self.werte = None

    def lernen(self, gold: float, silber: float) -> Werte | None:
        """Nimmt eine abgeschlossene Kerze auf und rechnet neu."""
        if gold <= 0 or silber <= 0:
            raise ValueError("Kurse müssen größer als 0 sein")
        g, s = math.log(gold), math.log(silber)
        if self._anker is None:
            self._anker = (g, s)
        # Um den ersten Kurs herum rechnen hält die Zahlen klein und genau.
        g -= self._anker[0]
        s -= self._anker[1]
        self._fb.dazu((g, s))
        self._fz.dazu((g, s))
        if self._letzt is not None:
            self._fh.dazu((self._letzt[0], self._letzt[1], g, s))
        self._letzt = (g, s)
        self.kerzen += 1
        self.werte = self._rechnen()
        return self.werte

    def _rechnen(self) -> Werte | None:
        if not (self._fb.voll and self._fz.voll and self._fh.voll):
            return None
        var_s = self._fb.cov(1, 1)
        if var_s <= 0:
            return None
        beta = self._fb.cov(0, 1) / var_s

        fz = self._fz
        mittel = fz.mittel(0) - beta * fz.mittel(1)
        var = fz.cov(0, 0) + beta * beta * fz.cov(1, 1) - 2 * beta * fz.cov(0, 1)
        if var <= 1e-18:
            return None
        sigma = math.sqrt(var)
        g, s = self._letzt
        spread = g - beta * s
        z = (spread - mittel) / sigma

        # Halbwertszeit: S(t) = c + φ·S(t−1); zurück zur Mitte in −ln2/ln φ Kerzen.
        fh = self._fh
        var_vor = (fh.cov(0, 0) + beta * beta * fh.cov(1, 1)
                   - 2 * beta * fh.cov(0, 1))
        cov_vn = (fh.cov(0, 2) - beta * fh.cov(0, 3) - beta * fh.cov(1, 2)
                  + beta * beta * fh.cov(1, 3))
        hw = math.inf
        if var_vor > 0:
            phi = cov_vn / var_vor
            if 0 < phi < 1:
                hw = -math.log(2) / math.log(phi) * self.r.kerze_min
        return Werte(beta, z, sigma, hw, spread, mittel)

    def kerze(self, gold: float, silber: float, jetzt: datetime,
              markt: Markt) -> list[Meldung]:
        """Neue Kerze aufnehmen und entscheiden."""
        w = self.lernen(gold, silber)
        return self.entscheiden(w, gold, silber, jetzt, markt)

    # ---- Entscheiden ---------------------------------------------------------
    def entscheiden(self, w: Werte | None, gold: float, silber: float,
                    jetzt: datetime, markt: Markt) -> list[Meldung]:
        jetzt = jetzt.astimezone(UTC)
        raus = self._neuer_tag(jetzt, gold, silber)
        if self._im_fenster(jetzt):
            self.fenster_tag = self.tag
        if self.offen is not None:
            m = self._ausstieg(w, gold, silber, jetzt)
            if m:
                raus.append(m)
        else:
            m, self.grund = self._einstieg(w, gold, silber, jetzt, markt)
            if m:
                raus.append(m)
        m = self._bilanz(jetzt)
        if m:
            raus.append(m)
        self._sichern()
        return raus

    def _im_fenster(self, jetzt: datetime) -> bool:
        b = berlin(jetzt)
        return (b.weekday() < 5
                and _uhrzeit(self.r.start) <= b.time() < _uhrzeit(self.r.schluss))

    def _neuer_tag(self, jetzt: datetime, gold: float, silber: float) -> list[Meldung]:
        tag = berlin(jetzt).date().isoformat()
        if self.tag == tag:
            return []
        raus = []
        if self.tag and self.offen is not None:
            raus.append(self._schliessen("tageswechsel", None, gold, silber, jetzt))
        self.tag = tag
        self.trades_heute = 0
        self.stops_heute = 0
        self.heute = []
        return raus

    def _einstieg(self, w: Werte | None, gold: float, silber: float,
                  jetzt: datetime, markt: Markt) -> tuple[Meldung | None, str]:
        r = self.r
        b, ny = berlin(jetzt), new_york(jetzt)
        if b.weekday() >= 5:
            return None, "Wochenende"
        if not _uhrzeit(r.start) <= b.time() < _uhrzeit(r.ende):
            return None, f"außerhalb der Handelszeit ({r.start}–{r.ende})"
        if ny.weekday() < 5 and _uhrzeit(r.news_von) <= ny.time() < _uhrzeit(r.news_bis):
            return None, "Pause wegen der US-Daten"
        if self.trades_heute >= r.max_trades:
            return None, f"heute schon {r.max_trades} Trades"
        if self.stops_heute >= r.max_stops:
            return None, f"heute schon {r.max_stops} Stops"
        if w is None:
            return None, f"noch zu wenig Kerzen ({self.kerzen} von {r.kerzen_noetig})"
        if w.beta <= 0:
            return None, "β ist nicht positiv – Gold und Silber laufen nicht zusammen"
        if w.halbwertszeit_min > r.hw_max_min:
            hw = "unendlich" if math.isinf(w.halbwertszeit_min) else \
                f"{w.halbwertszeit_min:.0f} min"
            return None, f"Halbwertszeit {hw} – zu träge"
        az = abs(w.z)
        if az < r.einstieg_z:
            return None, f"z {_vz(w.z)} – kein Signal"
        if az >= r.stop_z:
            return None, f"z {_vz(w.z)} liegt schon jenseits des Stops"

        anteil = markt.gold.kostenanteil(gold) + w.beta * markt.silber.kostenanteil(silber)
        if az * w.sigma < r.kostenfaktor * anteil:
            return None, "Kosten zu hoch für den erwarteten Weg"
        if markt.konto_usd <= 0:
            return None, "Kontostand unbekannt"

        richtung = -1 if w.z > 0 else 1
        risiko_usd = markt.konto_usd * r.risiko
        gold_usd = risiko_usd / ((r.stop_z - r.einstieg_z) * w.sigma)
        silber_usd = w.beta * gold_usd
        begrenzt = False
        grenze = r.max_hebel * markt.konto_usd
        if gold_usd + silber_usd > grenze:
            faktor = grenze / (gold_usd + silber_usd)
            gold_usd *= faktor
            silber_usd *= faktor
            risiko_usd *= faktor
            begrenzt = True
        kosten_usd = (gold_usd * markt.gold.kostenanteil(gold)
                      + silber_usd * markt.silber.kostenanteil(silber))
        gold_lot = _lots(gold_usd, gold, markt.gold)
        silber_lot = _lots(silber_usd, silber, markt.silber)

        self.nummer += 1
        self.trades_heute += 1
        self.offen = Offen(
            nummer=self.nummer, richtung=richtung, seit=jetzt.isoformat(),
            z=w.z, beta=w.beta, gold_preis=gold, silber_preis=silber,
            gold_usd=gold_usd, silber_usd=silber_usd, gold_lot=gold_lot,
            silber_lot=silber_lot, risiko_usd=risiko_usd, kosten_usd=kosten_usd)

        g_seite, s_seite = _seiten(richtung)
        grenzen = [jetzt + timedelta(minutes=r.zeitstop_min), self._schluss_utc(jetzt)]
        news = self._news_utc(jetzt)
        if news > jetzt:
            grenzen.append(news)
        spaetestens = min(grenzen)
        zeilen = [
            f"PAAR-SIGNAL #{self.nummer} – jetzt einsteigen",
            f"Gold {g_seite} · Silber {s_seite}",
            "",
            f"Gold   {de(gold, markt.gold.stellen)} → {_lot_text(gold_lot)} Lot"
            f" (≈ {de(gold_usd, 0)} $)",
            f"Silber {de(silber, markt.silber.stellen)} → {_lot_text(silber_lot)} Lot"
            f" (≈ {de(silber_usd, 0)} $)",
            "",
            f"z {_vz(w.z)} · Ziel {de(r.ziel_z, 1)} · Stop "
            f"{'+' if richtung < 0 else '-'}{de(r.stop_z, 2)}",
            f"β {de(w.beta, 2)} · Halbwertszeit {w.halbwertszeit_min:.0f} min",
            f"Risiko ≈ {de(risiko_usd, 0)} $ ({de(risiko_usd / markt.konto_usd * 100, 2)} %)"
            f" · Kosten ≈ {de(kosten_usd, 0)} $",
            "",
            "Beide Orders sofort nacheinander. Geht nur eine durch: sofort wieder schließen.",
            f"Den Ausstieg melde ich. Spätestens {_hhmm(spaetestens)} ist das Paar zu.",
        ]
        if begrenzt:
            zeilen.append(f"Größe begrenzt: Gold und Silber zusammen höchstens "
                          f"{de(r.max_hebel, 0)} × Konto.")
        zu_klein = [n for n, lot, bein in (("Gold", gold_lot, markt.gold),
                                           ("Silber", silber_lot, markt.silber))
                    if lot < bein.minimum]
        if zu_klein:
            zeilen.append(f"Achtung: {' und '.join(zu_klein)} unter der Mindestgröße "
                          "deines Brokers – mit diesem Konto nicht genau handelbar. "
                          "Nur auf dem Demokonto mitzählen.")
        return Meldung("einstieg", "\n".join(zeilen), asdict(self.offen)), ""

    def _schluss_utc(self, jetzt: datetime) -> datetime:
        b = berlin(jetzt)
        s = _uhrzeit(self.r.schluss)
        return b.replace(hour=s.hour, minute=s.minute, second=0,
                         microsecond=0).astimezone(UTC)

    def _news_utc(self, jetzt: datetime) -> datetime:
        """Wann heute vor den US-Daten geschlossen wird, in UTC."""
        ny = new_york(jetzt)
        s = _uhrzeit(self.r.news_schliessen)
        return ny.replace(hour=s.hour, minute=s.minute, second=0,
                          microsecond=0).astimezone(UTC)

    def _ausstieg(self, w: Werte | None, gold: float, silber: float,
                  jetzt: datetime) -> Meldung | None:
        r, o = self.r, self.offen
        b, ny = berlin(jetzt), new_york(jetzt)
        grund = None
        if w is not None:
            if o.richtung < 0:              # eingestiegen bei z über 0
                if w.z >= r.stop_z:
                    grund = "stop"
                elif w.z <= r.ziel_z:
                    grund = "ziel"
            else:                           # eingestiegen bei z unter 0
                if w.z <= -r.stop_z:
                    grund = "stop"
                elif w.z >= -r.ziel_z:
                    grund = "ziel"
        if (grund is None and ny.weekday() < 5
                and _uhrzeit(r.news_schliessen) <= ny.time() < _uhrzeit(r.news_bis)):
            grund = "news"
        if grund is None and b.time() >= _uhrzeit(r.schluss):
            grund = "schluss"
        if grund is None and jetzt - o.seit_dt >= timedelta(minutes=r.zeitstop_min):
            grund = "zeit"
        if grund is None:
            return None
        return self._schliessen(grund, w, gold, silber, jetzt)

    def ergebnis(self, gold: float, silber: float) -> float:
        """Geschätztes Ergebnis des offenen Paares in $, nach Kosten."""
        o = self.offen
        if o is None:
            return 0.0
        gold_pnl = o.richtung * o.gold_usd * (gold / o.gold_preis - 1.0)
        silber_pnl = -o.richtung * o.silber_usd * (silber / o.silber_preis - 1.0)
        return gold_pnl + silber_pnl - o.kosten_usd

    def _schliessen(self, grund: str, w: Werte | None, gold: float, silber: float,
                    jetzt: datetime) -> Meldung:
        o = self.offen
        usd = self.ergebnis(gold, silber)
        r_wert = usd / o.risiko_usd if o.risiko_usd > 0 else 0.0
        fertig = Abschluss(
            nummer=o.nummer, richtung=o.richtung, seit=o.seit, bis=jetzt.isoformat(),
            grund=grund, z_ein=o.z, z_aus=None if w is None else w.z,
            ergebnis_usd=usd, r=r_wert)
        self.offen = None
        if grund == "stop":
            self.stops_heute += 1
        self.heute.append(fertig)
        self.alle.append(fertig)

        dauer = int((jetzt - datetime.fromisoformat(o.seit)).total_seconds() // 60)
        g_zu, s_zu = _seiten(-o.richtung)
        text = GRUENDE[grund]
        if grund == "schluss":
            text += f" {self.r.schluss}"
        zeilen = [
            f"PAAR #{o.nummer} SCHLIESSEN – {text}",
            "Beide Seiten jetzt schließen:",
            f"Gold {g_zu} {_lot_text(o.gold_lot)} Lot · "
            f"Silber {s_zu} {_lot_text(o.silber_lot)} Lot",
            "",
            ("z " + _vz(w.z) + " · " if w is not None else "") + f"Dauer {dauer} min",
            f"Ergebnis ≈ {_geld(usd)} ({'+' if r_wert >= 0 else '-'}"
            f"{de(abs(r_wert), 2)} R) nach Kosten, geschätzt",
            f"Heute: {self.trades_heute} Trade(s), {self.stops_heute} Stop(s)",
        ]
        if self.stops_heute >= self.r.max_stops:
            zeilen.append("Das war der letzte Stop für heute – ich melde erst morgen wieder.")
        elif self.trades_heute >= self.r.max_trades:
            zeilen.append("Das war der letzte Trade für heute.")
        return Meldung("ausstieg", "\n".join(zeilen), asdict(fertig))

    def _bilanz(self, jetzt: datetime) -> Meldung | None:
        b = berlin(jetzt)
        if (b.weekday() >= 5 or b.time() < _uhrzeit(self.r.schluss)
                or self.bilanz_tag == self.tag or self.fenster_tag != self.tag):
            return None
        self.bilanz_tag = self.tag
        kopf = f"TAGESBILANZ {b.strftime('%d.%m.%Y')}"
        if not self.heute:
            return Meldung("bilanz", f"{kopf}\nHeute kein Signal. Morgen ab "
                                     f"{self.r.start} wieder.")
        zaehler: dict[str, int] = {}
        for a in self.heute:
            zaehler[a.grund] = zaehler.get(a.grund, 0) + 1
        summe_r = sum(a.r for a in self.heute)
        summe_usd = sum(a.ergebnis_usd for a in self.heute)
        teile = ", ".join(f"{n} {g}" for g, n in sorted(zaehler.items()))
        text = "\n".join([
            kopf,
            f"{len(self.heute)} Trade(s): {teile}",
            f"Summe ≈ {'+' if summe_r >= 0 else '-'}{de(abs(summe_r), 2)} R "
            f"({_geld(summe_usd)}), geschätzt",
            f"Morgen ab {self.r.start} wieder.",
        ])
        return Meldung("bilanz", text, {"r": summe_r, "usd": summe_usd})

    # ---- Speichern ------------------------------------------------------------
    def _sichern(self) -> None:
        if self.datei is None:
            return
        daten = {
            "offen": asdict(self.offen) if self.offen else None,
            "tag": self.tag,
            "trades_heute": self.trades_heute,
            "stops_heute": self.stops_heute,
            "heute": [asdict(a) for a in self.heute],
            "nummer": self.nummer,
            "fenster_tag": self.fenster_tag,
            "bilanz_tag": self.bilanz_tag,
        }
        self.datei.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.datei.with_suffix(self.datei.suffix + ".neu")
        tmp.write_text(json.dumps(daten, indent=1), encoding="utf-8")
        tmp.replace(self.datei)

    def _laden(self) -> None:
        if self.datei is None or not self.datei.exists():
            return
        try:
            daten = json.loads(self.datei.read_text(encoding="utf-8"))
            self.offen = Offen(**daten["offen"]) if daten.get("offen") else None
            self.tag = str(daten.get("tag", ""))
            self.trades_heute = int(daten.get("trades_heute", 0))
            self.stops_heute = int(daten.get("stops_heute", 0))
            self.heute = [Abschluss(**a) for a in daten.get("heute", [])]
            self.nummer = int(daten.get("nummer", 0))
            self.fenster_tag = str(daten.get("fenster_tag", ""))
            self.bilanz_tag = str(daten.get("bilanz_tag", ""))
        except (ValueError, TypeError, KeyError, OSError) as exc:
            raise ValueError(f"{self.datei} ist beschädigt ({exc}). Datei "
                             "löschen, dann startet der Paar-Bot leer.") from exc

    # ---- Anzeige --------------------------------------------------------------
    def stand_text(self) -> str:
        w = self.werte
        if w is None:
            return f"Noch zu wenig Kerzen: {self.kerzen} von {self.r.kerzen_noetig}."
        hw = "unendlich" if math.isinf(w.halbwertszeit_min) else \
            f"{w.halbwertszeit_min:.0f} min"
        teile = [f"z {_vz(w.z)} · β {de(w.beta, 2)} · Halbwertszeit {hw}"]
        if self.offen:
            teile.append(f"Offen: Paar #{self.offen.nummer} seit "
                         f"{_hhmm(self.offen.seit_dt)}")
        elif self.grund:
            teile.append(f"Kein Einstieg: {self.grund}")
        return " | ".join(teile)


# ---- Rückblick über historische Daten ----------------------------------------------
@dataclass
class Bericht:
    abschluesse: list[Abschluss]
    kerzen: int
    von: datetime | None
    bis: datetime | None

    def text(self) -> str:
        a = self.abschluesse
        kopf = [
            "Rückblick Gold gegen Silber (5-Minuten-Kerzen)",
            f"Zeitraum: {self.von:%d.%m.%Y} bis {self.bis:%d.%m.%Y}, "
            f"{self.kerzen} gemeinsame Kerzen" if self.von and self.bis else
            f"{self.kerzen} gemeinsame Kerzen",
        ]
        if not a:
            return "\n".join(kopf + ["Kein einziger Trade."])
        rs = [x.r for x in a]
        gewinner = [x for x in rs if x > 0]
        kurve, hoch, tief, serie, laengste = 0.0, 0.0, 0.0, 0, 0
        for x in rs:
            kurve += x
            hoch = max(hoch, kurve)
            tief = min(tief, kurve - hoch)
            serie = serie + 1 if x <= 0 else 0
            laengste = max(laengste, serie)
        gruende: dict[str, int] = {}
        for x in a:
            gruende[x.grund] = gruende.get(x.grund, 0) + 1
        jahre: dict[str, list[float]] = {}
        for x in a:
            jahre.setdefault(x.seit[:4], []).append(x.r)
        zeilen = kopf + [
            "",
            f"Trades            {len(a)}",
            f"davon im Plus     {len(gewinner)} ({len(gewinner) / len(a) * 100:.0f} %)",
            f"Schnitt je Trade  {sum(rs) / len(rs):+.3f} R (nach Kosten)",
            f"Summe             {sum(rs):+.2f} R",
            f"größter Rückgang  {tief:.2f} R",
            f"längste Serie ohne Gewinn  {laengste}",
            "Ausstiege         " + ", ".join(f"{g} {n}" for g, n in sorted(gruende.items())),
            "",
            "Je Jahr:",
        ]
        for jahr, werte in sorted(jahre.items()):
            zeilen.append(f"  {jahr}: {len(werte)} Trades, Schnitt {sum(werte) / len(werte):+.3f} R,"
                          f" Summe {sum(werte):+.2f} R")
        zeilen += ["", "Geschätzt mit Schlusskursen und festen Kosten. Echte "
                       "Ausführung ist schlechter, vor allem bei Nachrichten. "
                       "Kein Versprechen auf Gewinn."]
        return "\n".join(zeilen)


def auf_5_minuten(kerzen: Sequence[Candle]) -> list[Candle]:
    """1-Minuten-Kerzen werden zu 5-Minuten-Kerzen; 5-Minuten bleiben, wie sie sind."""
    from .timeframes import resample
    if len(kerzen) < 3:
        return list(kerzen)
    abstaende = [(b.ts - a.ts).total_seconds() / 60
                 for a, b in zip(kerzen[:500], kerzen[1:501]) if b.ts > a.ts]
    schritt = min(abstaende) if abstaende else 0
    if schritt == 1:
        return resample(kerzen, 5, source_minutes=1)
    if schritt == 5:
        return list(kerzen)
    raise ValueError(f"Kerzen im Abstand von {schritt:g} Minuten – bitte 1- oder "
                     "5-Minuten-Kerzen verwenden.")


def rueckblick(gold: Sequence[Candle], silber: Sequence[Candle], markt: Markt,
               regeln: Regeln | None = None) -> Bericht:
    """Rechnet die Regeln über historische Kerzen beider Metalle.

    Die Zeit der Kerzen gilt als UTC (so liest `data.load_csv` sie ein).
    Entschieden wird zum Schluss jeder Kerze, also Öffnungszeit + 5 Minuten.
    """
    g5, s5 = auf_5_minuten(gold), auf_5_minuten(silber)
    silber_nach_zeit = {c.ts: c.close for c in s5}
    paare = [(c.ts, c.close, silber_nach_zeit[c.ts]) for c in g5 if c.ts in silber_nach_zeit]
    signale = PaarSignale(regeln)
    if len(paare) < signale.r.kerzen_noetig + 1:
        raise ValueError(f"Nur {len(paare)} gemeinsame Kerzen – es braucht mindestens "
                         f"{signale.r.kerzen_noetig + 1}. Liegen beide Dateien im "
                         "selben Zeitraum?")
    letzte = paare[-1]
    for ts, g, s in paare:
        signale.kerze(g, s, ts + timedelta(minutes=signale.r.kerze_min), markt)
    if signale.offen is not None:
        signale._schliessen("schluss", signale.werte, letzte[1], letzte[2],
                            letzte[0] + timedelta(minutes=signale.r.kerze_min))
    return Bericht(signale.alle, len(paare), paare[0][0], letzte[0])
