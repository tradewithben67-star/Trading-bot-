"""Das Bild zum Pre-Market-Bericht, im Stil des Nutzer-Charts.

Von links nach rechts: 15-min-Kerzen seit vorgestern mit den Profilkästen, die
Namen der Level und Key Areas, das Profil der letzten Kerzen, die Preisachse.
Die Kerzen stehen nach ihrer Nummer, nicht nach der Uhr: Pausen und
Wochenenden kosten keinen Platz.

Pillow ist freiwillig. Fehlt es, gibt es kein Bild, der Bericht geht trotzdem.
"""

from __future__ import annotations

import io
import logging
import math
from bisect import bisect_left
from datetime import datetime
from typing import Any, Sequence

from .config import PremarketConfig
from .model import Candle
from .premarket import Bereich, KeyArea, PreMarket
from .sitzungen import Sitzung, zeitzone

log = logging.getLogger(__name__)

BREITE, HOEHE = 1600, 1000
LINKS, OBEN, UNTEN = 12, 104, 948       # Zeichenfläche
KERZEN_BIS = 1084                       # danach Namen, Profil, Achse
NAMEN = (1112, 1370)
LIVE = (1378, 1488)
ACHSE = 1496
RAND = 62                               # Luft für Kastennamen und Randhinweise
NAH = 0.12                              # so weit dehnt ein Level den Ausschnitt

SCHWARZ, WEISS = (0, 0, 0), (240, 240, 240)
GRAU, DUNKELGRAU = (165, 168, 175), (38, 40, 46)
BLAU, HELLBLAU = (41, 98, 255), (140, 175, 255)
ROT, HELLROT, GRUEN = (242, 54, 69), (255, 140, 145), (120, 225, 165)
TAGE = ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")
SITZUNGEN = {"london": "London", "newyork": "New York"}
UMLAUTE = {"ä": "a", "ö": "o", "ü": "u", "Ä": "A", "Ö": "O", "Ü": "U"}
ERSATZ = str.maketrans({"ß": "ss", "–": "-", "—": "-", "−": "-", "×": "x", "•": "·",
                        "→": ">", "„": '"', "“": '"', "”": '"', "’": "'", "…": "..."})


def preis(x: float) -> str:
    return f"{x:,.2f}".translate(str.maketrans(",.", ".,"))


def _datum(t: datetime) -> str:
    return f"{TAGE[t.weekday()]} {t:%d.%m.}"


class _Stift:
    """Zeichnet Text. Die Pillow-Schrift kennt keine Umlaute, also kommen die
    Punkte von Hand auf den Grundbuchstaben."""

    def __init__(self, bild: Any, zeichner: Any, schrift: Any) -> None:
        self.d = zeichner.Draw(bild, "RGBA")
        self._laden, self._schriften = schrift.load_default, {}

    def schrift(self, groesse: int) -> Any:
        if groesse not in self._schriften:
            self._schriften[groesse] = self._laden(groesse)
        return self._schriften[groesse]

    @staticmethod
    def _grund(text: str) -> str:
        return "".join(UMLAUTE.get(z, z) for z in text)

    def breite(self, text: str, groesse: int) -> float:
        return self.schrift(groesse).getlength(self._grund(text.translate(ERSATZ)))

    def text(self, x: float, y: float, text: str, groesse: int, farbe: tuple,
             anker: str = "l", fett: bool = False) -> None:
        """`y` ist die Mitte der Großbuchstaben, `anker` l, m oder r."""
        text = text.translate(ERSATZ)
        f = self.schrift(groesse)
        grund = self._grund(text)
        x -= {"l": 0.0, "m": 0.5, "r": 1.0}[anker] * f.getlength(grund)
        gross = -f.getbbox("H", anchor="ls")[1]
        fuss = round(y + gross / 2)
        dick = {"stroke_width": 0.4, "stroke_fill": farbe} if fett else {}
        self.d.text((x, fuss), grund, font=f, fill=farbe, anchor="ls", **dick)
        r = max(1.2, groesse * 0.06)
        for i, z in enumerate(text):
            if z not in UMLAUTE:
                continue
            links = f.getlength(grund[:i + 1]) - f.getlength(grund[i])
            mitte = x + links + f.getlength(grund[i]) / 2
            oben = fuss + f.getbbox(grund[i], anchor="ls")[1] - 2.2 * r
            for dx in (-2.0 * r, 2.0 * r):
                self.d.ellipse((mitte + dx - r, oben - r, mitte + dx + r, oben + r),
                               fill=farbe)

    def pfeil(self, x: float, y: float, r: float, hoch: bool, farbe: tuple) -> None:
        s = -1 if hoch else 1
        self.d.polygon([(x - r, y - s * r * 0.8), (x + r, y - s * r * 0.8),
                        (x, y + s * r)], fill=farbe)

    def gestrichelt(self, x0: float, x1: float, y: float, farbe: tuple,
                    strich: int = 8, luecke: int = 6) -> None:
        x = x0
        while x < x1:
            self.d.line((x, y, min(x + strich, x1), y), fill=farbe)
            x += strich + luecke


def _ausschnitt(pm: PreMarket, kerzen: Sequence[Candle]) -> tuple[float, float]:
    """Die Kerzen bestimmen den Maßstab; nur nahe Level dehnen ihn etwas."""
    unten = min(c.low for c in kerzen)
    oben = max(c.high for c in kerzen)
    spanne = max(oben - unten, oben * 1e-4)
    lo, hi = unten, oben
    for a, b in [(p, p) for _, p in _linien(pm)] + \
            [(k.unten, k.oben) for k in pm.key_areas]:
        if a >= unten - NAH * spanne and b <= oben + NAH * spanne:
            lo, hi = min(lo, a), max(hi, b)
    return (lo, hi) if hi > lo else (lo - spanne, hi + spanne)


def _linien(pm: PreMarket) -> list[tuple[str, float]]:
    out = [("POC gestern", pm.gestern.profil.poc),
           ("POC vorgestern", pm.vorgestern.profil.poc)]
    if pm.vorwoche is not None:
        out.append(("POC Vorwoche", pm.vorwoche.profil.poc))
    return out


def _verteilen(wunsch: Sequence[float], hoehen: Sequence[float],
               von: float, bis: float) -> list[float]:
    """Schiebt Schilder senkrecht auseinander, so nah am Wunsch wie möglich.

    Liefert die Mitten in der Reihenfolge der Eingabe."""
    reihe = sorted(range(len(wunsch)), key=lambda i: wunsch[i])
    gruppen: list[list] = []            # [Mitglieder, Oberkante, Höhe]
    for i in reihe:
        neu = [[i], wunsch[i] - hoehen[i] / 2, hoehen[i]]
        while True:
            neu[1] = max(von, min(neu[1], bis - neu[2]))
            if not gruppen or gruppen[-1][1] + gruppen[-1][2] <= neu[1]:
                break
            mitglieder = gruppen.pop()[0] + neu[0]
            versatz, summe = 0.0, 0.0
            for j in mitglieder:
                summe += wunsch[j] - (versatz + hoehen[j] / 2)
                versatz += hoehen[j]
            neu = [mitglieder, summe / len(mitglieder), versatz]
        gruppen.append(neu)
    out = [0.0] * len(wunsch)
    for mitglieder, kante, _ in gruppen:
        for j in mitglieder:
            out[j] = kante + hoehen[j] / 2
            kante += hoehen[j]
    return out


def _schritt(spanne: float, striche: int) -> float:
    roh = spanne / striche
    zehner = 10.0 ** math.floor(math.log10(roh))
    return next(f * zehner for f in (1, 2, 2.5, 5, 10) if f * zehner >= roh)


def zeichnen(pm: PreMarket, candles: Sequence[Candle],
             cfg: PremarketConfig) -> bytes | None:
    """PNG des Pre-Market-Charts. None ohne Pillow oder ohne Kerzen im Fenster."""
    try:
        from PIL import Image, ImageDraw, ImageFont
        ImageFont.load_default(20)
    except (ImportError, TypeError, OSError):   # TypeError: Pillow vor 10.1
        log.info("Kein Pre-Market-Bild: Pillow ab 10.1 fehlt (pip install pillow)")
        return None
    kerzen = [c for c in candles if pm.vorgestern.von <= c.ts < pm.stand]
    if not kerzen:
        log.warning("Kein Pre-Market-Bild: keine Kerzen seit vorgestern")
        return None
    bild = Image.new("RGB", (BREITE, HOEHE), SCHWARZ)
    _Chart(pm, kerzen, cfg, _Stift(bild, ImageDraw, ImageFont)).malen()
    puffer = io.BytesIO()
    bild.save(puffer, "PNG", optimize=True)
    return puffer.getvalue()


class _Chart:
    def __init__(self, pm: PreMarket, kerzen: list[Candle], cfg: PremarketConfig,
                 stift: _Stift) -> None:
        self.pm, self.kerzen, self.cfg = pm, kerzen, cfg
        self.s, self.d = stift, stift.d
        self.zeit = zeitzone("Europe/Berlin")
        self.zeiten = [c.ts for c in kerzen]
        self.lo, self.hi = _ausschnitt(pm, kerzen)
        self.schritt = (KERZEN_BIS - LINKS) / max(len(kerzen), 40)

    # ---- Umrechnung ---------------------------------------------------------
    def y(self, kurs: float) -> float:
        hoehe = UNTEN - OBEN - 2 * RAND
        return UNTEN - RAND - (kurs - self.lo) / (self.hi - self.lo) * hoehe

    def y_drin(self, kurs: float) -> float:
        return max(OBEN, min(UNTEN, self.y(kurs)))

    def x(self, t: datetime) -> float:
        """Linke Kante der ersten Kerze ab `t`."""
        return LINKS + bisect_left(self.zeiten, t) * self.schritt

    def malen(self) -> None:
        self.achsen()
        kaesten = [b for b in (self.pm.vorgestern, self.pm.gestern, self.pm.asia,
                               self.pm.konsolidierung) if b is not None]
        for b in kaesten:
            self.kasten(b)
        self.live()
        for k in self.pm.key_areas:
            self.zone(k)
        for _, kurs in _linien(self.pm):
            if OBEN < self.y(kurs) < UNTEN:
                self.d.line((LINKS, self.y(kurs), ACHSE, self.y(kurs)), fill=BLAU, width=2)
        self.kerzen_malen()
        for b in kaesten:
            self.level(b)
        self.kastennamen(kaesten)
        self.schilder()
        self.kurs()
        self.kopf()

    # ---- Achsen -------------------------------------------------------------
    def achsen(self) -> None:
        stufe = _schritt(self.hi - self.lo, 10)
        kurs_y = self.y(self.pm.kurs)
        k = math.ceil(self.lo / stufe - 1)
        while (y := self.y(k * stufe)) > OBEN + 10:
            if y < UNTEN - 10:
                self.d.line((LINKS, y, ACHSE, y), fill=(24, 25, 28))
                if abs(y - kurs_y) > 28:        # dort steht der aktuelle Kurs
                    self.s.text(ACHSE + 6, y, preis(k * stufe), 21, GRAU)
            k += 1
        self.d.line((LINKS, UNTEN, ACHSE, UNTEN), fill=DUNKELGRAU)

        # Erst die Tage (der jüngste zuerst), dann die Uhrzeiten in den Platz dazwischen.
        tage, stunden = [], []
        vorher = None
        for i, t in enumerate(self.zeiten):
            t = t.astimezone(self.zeit)
            x = LINKS + i * self.schritt
            if vorher is None or t.date() != vorher.date():
                rest = sum(1 for u in self.zeiten[i:i + 24]
                           if u.astimezone(self.zeit).date() == t.date())
                if rest >= 12:          # Sonntagabend: der Montag folgt gleich
                    tage.append((x, _datum(t), WEISS))
            elif t.hour % 6 == 0 and t.hour != vorher.hour:
                stunden.append((x, f"{t:%H:%M}", GRAU))
            vorher = t
        belegt: list[tuple[float, float]] = []
        for x, name, farbe in tage[::-1] + stunden:
            b = self.s.breite(name, 20)
            links = max(LINKS, x - b / 2)
            if links + b > ACHSE or any(links < r + 5 and links + b > l - 5
                                        for l, r in belegt):
                continue
            belegt.append((links, links + b))
            self.d.line((x, UNTEN, x, UNTEN + 6), fill=GRAU)
            self.s.text(links, UNTEN + 26, name, 20, farbe)
        self.s.text(BREITE - 8, UNTEN + 26, "dt. Zeit", 18, GRAU, "r")

    # ---- Profile ------------------------------------------------------------
    def balken(self, b: Bereich, x: float, breite: float, nach_links: bool,
               innen: tuple, aussen: tuple) -> None:
        p = b.profil
        groesste = max(p.stufen, default=0.0)
        if groesste <= 0:
            return
        # Je Bildzeile die größte Stufe: so bleibt es auch bei feinen Stufen sauber.
        dicke = abs(self.y(p.unten) - self.y(p.unten + p.hoehe))
        luecke = 1 if dicke >= 3 else 0
        for k, v in enumerate(p.stufen):
            if v <= 0:
                continue
            oben = round(self.y_drin(p.unten + (k + 1) * p.hoehe))
            unten = round(self.y_drin(p.unten + k * p.hoehe)) - 1 - luecke
            if unten < oben:
                continue
            mitte = p.unten + (k + 0.5) * p.hoehe
            w = max(1.0, v / groesste * breite)
            self.d.rectangle((x - w, oben, x, unten) if nach_links else
                             (x, oben, x + w, unten),
                             fill=innen if p.val <= mitte <= p.vah else aussen)

    def kasten(self, b: Bereich) -> None:
        x0, x1 = self.x(b.von), self.x(b.bis)
        if x1 <= x0:
            return
        self.d.rectangle((x0, self.y_drin(b.hoch), x1, self.y_drin(b.tief)),
                         fill=(255, 255, 255, 24))
        self.balken(b, x0, (x1 - x0) * 0.3, False, (*ROT, 130), (*ROT, 65))

    def level(self, b: Bereich) -> None:
        x0, x1 = self.x(b.von), self.x(b.bis)
        if x1 <= x0:
            return
        for kurs, farbe in ((b.profil.vah, BLAU), (b.profil.val, ROT),
                            (b.profil.poc, GRUEN)):
            y = self.y(kurs)
            if OBEN < y < UNTEN:
                self.d.line((x0, y, x1, y), fill=farbe, width=3)

    def live(self) -> None:
        b = self.pm.live
        self.balken(b, LIVE[1], LIVE[1] - LIVE[0], True,
                    (190, 192, 198, 190), (130, 132, 138, 130))
        y = self.y(b.profil.poc)
        if OBEN < y < UNTEN:
            self.d.line((LIVE[0], y, LIVE[1], y), fill=GRUEN, width=2)
        self.s.text(LIVE[1], max(OBEN + 14, self.y_drin(b.hoch) - 18),
                    f"letzte {b.kerzen}", 19, GRAU, "r")

    # ---- Kerzen -------------------------------------------------------------
    def kerzen_malen(self) -> None:
        halb = max(1, int((self.schritt - 1) / 2))
        for i, c in enumerate(self.kerzen):
            x = round(LINKS + (i + 0.5) * self.schritt)
            farbe = WEISS if c.close >= c.open else BLAU
            self.d.line((x, self.y(c.high), x, self.y(c.low)), fill=farbe)
            self.d.rectangle((x - halb, round(self.y(max(c.open, c.close))),
                              x + halb, round(self.y(min(c.open, c.close)))), fill=farbe)

    def zone(self, k: KeyArea) -> None:
        if self.y(k.unten) <= OBEN or self.y(k.oben) >= UNTEN:
            return                      # steht nur als Schild am Rand
        x0, x1 = min(self.x(k.seit), KERZEN_BIS), NAMEN[1]
        oben, unten = self.y_drin(k.oben), self.y_drin(k.unten)
        self.d.rectangle((x0, oben, x1, max(unten, oben + 2)),
                         fill=(*BLAU, 34), outline=BLAU, width=2)
        mitte = self.y((k.oben + k.unten) / 2)
        if oben < mitte < unten:        # sonst liegt sie außerhalb des Bildes
            self.s.gestrichelt(x0, x1, mitte, HELLBLAU)

    # ---- Beschriftung -------------------------------------------------------
    def kastennamen(self, kaesten: Sequence[Bereich]) -> None:
        """Name über oder unter den Kasten: wo kein anderer steht und möglichst
        wenige Kerzen liegen."""
        belegt: list[tuple[float, float, float, float]] = []
        for b in kaesten:
            x0, x1 = self.x(b.von), self.x(b.bis)
            if x1 <= x0:
                continue
            name = b.name
            if b.name.lower() in ("gestern", "vorgestern"):
                # Der Handelstag beginnt am Vorabend; die Mitte trifft den Tag.
                name += " " + _datum((b.von + (b.bis - b.von) / 2).astimezone(self.zeit))
            elif b is self.pm.asia and self.asia_laeuft():
                name += " (bis jetzt)"
            w = self.s.breite(name, 21) + 12
            plaetze = []
            for y in (self.y_drin(b.hoch) - 17, self.y_drin(b.tief) + 17):
                for x in (x0, (x0 + x1 - w) / 2, x1 - w):
                    x = max(LINKS, min(x, KERZEN_BIS - w))
                    y = max(OBEN + 14, min(y, UNTEN - 14))
                    r = (x, y - 14, x + w, y + 14)
                    stoss = any(r[0] < q[2] and q[0] < r[2] and r[1] < q[3] and
                                q[1] < r[3] for q in belegt)
                    plaetze.append((stoss, self._kerzen_in(r), len(plaetze), r))
            r = min(plaetze)[3]
            belegt.append(r)
            self.d.rectangle(r, fill=(0, 0, 0, 170))
            self.s.text(r[0] + 6, (r[1] + r[3]) / 2, name, 21, WEISS)

    def _kerzen_in(self, r: tuple[float, float, float, float]) -> int:
        a = max(0, int((r[0] - LINKS) / self.schritt))
        b = int((r[2] - LINKS) / self.schritt) + 1
        return sum(1 for c in self.kerzen[a:b]
                   if self.y(c.high) < r[3] and self.y(c.low) > r[1])

    def asia_laeuft(self) -> bool:
        return self.pm.asia.bis >= self.pm.stand and \
            Sitzung.lesen("Asia", self.cfg.asia).enthaelt(self.pm.stand)

    def _treffer(self, treffer: Sequence[str], platz: float) -> list[str]:
        """Die zwei stärksten (sie stehen vorn), der Rest als Anzahl; auf zwei
        Zeilen, wenn eine nicht reicht."""
        teile = list(treffer[:2])
        if len(treffer) > 2:
            teile[-1] += f" +{len(treffer) - 2}"
        eine = "mit " + ", ".join(teile)
        if len(teile) < 2 or self.s.breite(eine, 18) <= platz:
            return [eine]
        return [f"mit {teile[0]},", teile[1]]

    def schilder(self) -> None:
        """Namen der Linien und Key Areas in einer Spalte ohne Überdeckung. Was
        außerhalb des Ausschnitts liegt, steht mit Pfeil am oberen oder unteren Rand."""
        x0, platz = NAMEN[0], NAMEN[1] - NAMEN[0] - 20
        teile = []                      # (Höhe im Bild, Zeilen, Farbe)
        rand: dict[bool, list[tuple[str, tuple]]] = {True: [], False: []}
        for name, kurs in _linien(self.pm):
            y, text = self.y(kurs), f"{name} {preis(kurs)}"
            if OBEN < y < UNTEN:
                teile.append((y, [text], HELLBLAU))
            else:
                rand[y <= OBEN].append((text, HELLBLAU))
        for k in self.pm.key_areas:
            supply = k.art == "supply"
            farbe = HELLROT if supply else GRUEN
            name = f"{'Supply' if supply else 'Demand'} {'+'.join(k.zeitrahmen)}"
            spanne = f"{preis(k.unten)} - {preis(k.oben)}"
            if self.y(k.unten) <= OBEN or self.y(k.oben) >= UNTEN:
                rand[self.y(k.unten) <= OBEN].append((f"{name} {spanne}", farbe))
                continue
            zeilen = [name, spanne]
            if k.treffer:
                zeilen += self._treffer(k.treffer, platz)
            teile.append(((self.y_drin(k.unten) + self.y_drin(k.oben)) / 2, zeilen, farbe))

        for hoch, hinweise in rand.items():
            self._randhinweise(hinweise, hoch)
        hoehen = [24 * len(z) + 8 for _, z, _ in teile]
        mitten = _verteilen([w for w, _, _ in teile], [h + 6 for h in hoehen],
                            OBEN + (30 if rand[True] else 2),
                            UNTEN - (30 if rand[False] else 2))
        for (w, zeilen, farbe), h, m in zip(teile, hoehen, mitten):
            groessen = [20, 20, 18, 18][:len(zeilen)]
            breit = max(self.s.breite(z, g) for z, g in zip(zeilen, groessen))
            if abs(m - w) > h / 2:      # verschoben: Verbindung zum Level
                self.d.line((KERZEN_BIS + 4, w, x0, m), fill=farbe, width=2)
            self.d.rectangle((x0, m - h / 2, x0 + breit + 16, m + h / 2),
                             fill=(8, 10, 18), outline=farbe)
            for i, (z, g) in enumerate(zip(zeilen, groessen)):
                self.s.text(x0 + 8, m - h / 2 + 16 + 24 * i, z, g, WEISS if i else farbe)

    def _randhinweise(self, hinweise: Sequence[tuple[str, tuple]], hoch: bool) -> None:
        x, y = LINKS, OBEN + 13 if hoch else UNTEN - 13
        for text, farbe in hinweise:
            w = self.s.breite(text, 19) + 32
            if x + w > ACHSE:
                break
            self.d.rectangle((x, y - 13, x + w, y + 12), fill=(8, 10, 18))
            self.s.pfeil(x + 12, y, 7, hoch, farbe)
            self.s.text(x + 26, y, text, 19, farbe)
            x += w + 14

    def kurs(self) -> None:
        y = self.y_drin(self.pm.kurs)
        for x0, x1 in ((LINKS, NAMEN[0]), (NAMEN[1], ACHSE)):
            self.s.gestrichelt(x0, x1, y, WEISS, 2, 5)
        self.d.rectangle((ACHSE, y - 16, BREITE - 1, y + 16), fill=WEISS)
        self.s.text(ACHSE + 6, y, preis(self.pm.kurs), 22, SCHWARZ, fett=True)

    def kopf(self) -> None:
        pm = self.pm
        stand = pm.stand.astimezone(self.zeit)
        sitzung = SITZUNGEN.get(pm.sitzung, pm.sitzung)
        self.s.text(LINKS, 32, f"Pre-Market {sitzung} · {_datum(stand)}{stand:%Y}", 36,
                    WEISS, fett=True)
        self.s.text(LINKS, 74, f"XAUUSD {self.cfg.timeframe_minutes} min · Kurs "
                               f"{preis(pm.kurs)} · Stand {stand:%H:%M} Uhr", 23, GRAU)

        farbe = {"long": GRUEN, "short": HELLROT}.get(pm.trend.richtung, GRAU)
        wort = f"Trend {pm.trend.richtung.upper()}"
        w = self.s.breite(wort, 32)
        self.s.text(BREITE - 12, 32, wort, 32, farbe, "r", fett=True)
        if pm.trend.richtung in ("long", "short"):
            self.s.pfeil(BREITE - 12 - w - 22, 32, 12, pm.trend.richtung == "long", farbe)

        x = BREITE - 12.0
        for name, f in (("Key Area", None), ("VAL", ROT), ("POC", GRUEN), ("VAH", BLAU)):
            self.s.text(x, 74, name, 21, WEISS, "r")
            x -= self.s.breite(name, 21) + 38
            if f is None:
                self.d.rectangle((x, 65, x + 28, 83), fill=(*BLAU, 60), outline=BLAU, width=2)
            else:
                self.d.line((x, 74, x + 28, 74), fill=f, width=4)
            x -= 24
