"""Pre-Market-Bericht verschicken: je Sitzung und Handelstag genau einmal.

Kein Hintergrundfaden: die Abrufschleife des Telegram-Bots ruft bei jedem
Durchgang `nebenbei()`. Was raus ist, steht in einer Datei und überlebt einen
Neustart.

Doppelt senden ist schlimmer als einmal nachfragen. Bleibt nach dem Senden die
Antwort von Telegram aus, kann der Bericht angekommen sein. Dann kommt er nicht
noch einmal, sondern ein kurzer Hinweis, wie man ihn neu anfordert.

Empfänger ist nur der eigene Chat (TELEGRAM_CHAT_ID), nie eine Gruppe.
"""

from __future__ import annotations

import json
import os
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Sequence

from . import premarket
from .config import Config, PremarketConfig, sendezeit
from .model import Candle
from .sitzungen import zeitzone
from .telegram import Ungewiss, _split

NAMEN = {"london": "London", "newyork": "New York"}
ABSTAND = 300             # Sekunden zwischen zwei Versuchen
BILDTEXT_LIMIT = 1024     # Grenze von Telegram für Bildunterschriften


class KeinBericht(ValueError):
    """Quelle oder Berechnung geben nichts her; der Text ist für den Nutzer."""


def bild(pm: Any, candles: Sequence[Candle], cfg: PremarketConfig) -> bytes | None:
    from . import premarket_bild
    return premarket_bild.zeichnen(pm, candles, cfg)


def handelstag(ts: datetime) -> date:
    """Der Handelstag beginnt um 18:00 New York am Vorabend."""
    return (ts.astimezone(zeitzone("America/New_York")) + timedelta(hours=6)).date()


class Versand:
    def __init__(self, cfg: Config, quelle: Any, netz: Any, chat_id: str,
                 uhr: Callable[[], float] = time.time) -> None:
        self.cfg = cfg.premarket
        self.quelle = quelle
        self.netz = netz
        self.chat_id = str(chat_id).strip()
        self.uhr = uhr
        self._zeiten = {"london": sendezeit(self.cfg.send_london),
                        "newyork": sendezeit(self.cfg.send_newyork)}
        self._pause: dict[str, float] = {}       # Sitzung -> nächster Versuch
        self._stand = self._laden()

    # ---- Zeitplan ---------------------------------------------------------
    def erlaubt(self) -> bool:
        """Nur ein Einzelchat; Gruppen und Kanäle haben andere Kennungen."""
        return self.chat_id.isdigit()

    def _jetzt(self) -> datetime:
        return datetime.fromtimestamp(self.uhr(), timezone.utc)

    @staticmethod
    def _termin(zeit, tag: date) -> datetime:
        return datetime.combine(tag, zeit[0], zeit[1])

    def naechste_zeiten(self) -> list[tuple[str, datetime]]:
        """Die nächste Sendezeit je eingeschalteter Sitzung, früheste zuerst."""
        return self._naechste(self._zeiten)

    def _naechste(self, zeiten) -> list[tuple[str, datetime]]:
        jetzt, raus = self._jetzt(), []
        for sitzung, zeit in zeiten.items():
            if zeit is None:
                continue
            heute = jetzt.astimezone(zeit[1]).date()
            for i in range(8):
                t = self._termin(zeit, heute + timedelta(days=i))
                if t.astimezone(timezone.utc) > jetzt and handelstag(t).weekday() < 5:
                    raus.append((sitzung, t))
                    break
        return sorted(raus, key=lambda x: x[1].astimezone(timezone.utc))

    def naechste_sitzung(self) -> str:
        """Auch abgeschaltete Sitzungen zählen, dann mit der Vorgabezeit."""
        vorgabe = PremarketConfig()
        return self._naechste({
            "london": self._zeiten["london"] or sendezeit(vorgabe.send_london),
            "newyork": self._zeiten["newyork"] or sendezeit(vorgabe.send_newyork),
        })[0][0]

    def _faellig(self, sitzung: str) -> tuple[str, datetime] | None:
        """Handelstag und Ende der Kulanzzeit, falls noch etwas aussteht."""
        zeit = self._zeiten[sitzung]
        if zeit is None:
            return None
        jetzt = self._jetzt()
        heute = jetzt.astimezone(zeit[1]).date()
        for tag in (heute, heute - timedelta(days=1)):     # Kulanz über Mitternacht
            t = self._termin(zeit, tag)
            ende = t.astimezone(timezone.utc) + timedelta(minutes=self.cfg.grace_minutes)
            if not t.astimezone(timezone.utc) <= jetzt <= ende:
                continue
            handel = handelstag(t)
            if (handel.weekday() < 5
                    and self._stand["erledigt"].get(sitzung) != handel.isoformat()):
                return handel.isoformat(), ende.astimezone(zeit[1])
        return None

    # ---- Zustand ----------------------------------------------------------
    def _laden(self) -> dict[str, dict[str, Any]]:
        """erledigt und hinweis: Sitzung -> Tag. rest: was nach einem
        Abbruch noch fehlt, Sitzung -> {tag, teile, letzter}."""
        try:
            roh = json.loads(Path(self.cfg.state_file).read_text(encoding="utf-8"))
        except (ValueError, OSError):
            roh = {}
        if not isinstance(roh, dict):
            roh = {}
        return {k: roh[k] if isinstance(roh.get(k), dict) else {}
                for k in ("erledigt", "hinweis", "rest")}

    def _sichern(self) -> None:
        p = Path(self.cfg.state_file)
        tmp = p.with_suffix(p.suffix + ".neu")
        try:
            p.parent.mkdir(parents=True, exist_ok=True)
            with tmp.open("w", encoding="utf-8") as fh:
                json.dump(self._stand, fh, ensure_ascii=False, indent=2)
                fh.flush()
                os.fsync(fh.fileno())
            tmp.replace(p)
        except OSError as exc:      # im Speicher gilt der Stand trotzdem
            print(f"Pre-Market: Zustand nicht gespeichert: {exc}", flush=True)

    def _erledigt(self, sitzung: str, tag: str | None) -> None:
        if tag is None:
            return
        self._stand["erledigt"][sitzung] = tag
        self._stand["rest"].pop(sitzung, None)
        self._sichern()

    def _offen(self, sitzung: str, tag: str | None, teile: list[str],
               letzter: bool = False) -> None:
        if tag is None:
            return
        self._stand["rest"][sitzung] = {"tag": tag, "teile": teile,
                                        "letzter": letzter}
        self._sichern()

    # ---- Versand ----------------------------------------------------------
    def nebenbei(self) -> None:
        """Schickt, was fällig ist. Wirft nie."""
        if not self.erlaubt():
            return
        for sitzung in NAMEN:
            try:
                self._versuchen(sitzung)
            except Exception as exc:
                print(f"Pre-Market {NAMEN[sitzung]} nicht verschickt: {exc}",
                      flush=True)

    def _versuchen(self, sitzung: str) -> None:
        offen = self._faellig(sitzung)
        if offen is None or self.uhr() < self._pause.get(sitzung, 0.0):
            return
        self._pause[sitzung] = self.uhr() + ABSTAND
        tag, ende = offen
        try:
            self._liefern(sitzung, tag)
        except KeinBericht as exc:
            print(f"Pre-Market {NAMEN[sitzung]}: {exc}", flush=True)
            self._hinweis(sitzung, tag, ende, str(exc))
            return
        if self._stand["erledigt"].get(sitzung) == tag:
            print(f"Pre-Market {NAMEN[sitzung]} verschickt.", flush=True)

    def senden(self, sitzung: str) -> None:
        """Sofort. Wirft KeinBericht oder ConnectionError.

        Steht der geplante Bericht gerade aus, ist er damit erledigt.
        """
        if sitzung not in NAMEN:
            raise ValueError(f"Sitzung {sitzung!r} kenne ich nicht: london oder newyork.")
        if not self.erlaubt():
            raise ValueError("Der Pre-Market-Bericht geht nur an deinen eigenen "
                             "Chat. TELEGRAM_CHAT_ID ist leer oder eine Gruppe.")
        offen = self._faellig(sitzung)
        self._liefern(sitzung, offen[0] if offen else None, von_hand=True)

    def _liefern(self, sitzung: str, tag: str | None, von_hand: bool = False) -> None:
        rest = self._stand["rest"].get(sitzung) or {}
        letzter = False
        if not von_hand and rest.get("tag") == tag:
            teile, letzter = list(rest["teile"]), bool(rest.get("letzter"))
        else:
            text, png = self._bericht(sitzung)
            teile = _split(text)
            if png and self._bild_senden(sitzung, png):
                self._offen(sitzung, tag, teile)      # Bild nie ein zweites Mal
        while teile:
            try:
                self._text_senden(teile[0])
            except Ungewiss:
                if letzter or von_hand:
                    self._erledigt(sitzung, tag)
                else:
                    self._offen(sitzung, tag, [
                        f"Beim Pre-Market-Bericht für {NAMEN[sitzung]} kam von "
                        "Telegram keine Bestätigung. Falls er oben fehlt oder "
                        f"unvollständig ist: /premarket {sitzung}"], letzter=True)
                raise
            teile = teile[1:]
            if teile:
                self._offen(sitzung, tag, teile)
        self._erledigt(sitzung, tag)

    def _bericht(self, sitzung: str) -> tuple[str, bytes | None]:
        try:
            candles = self.quelle.laden()
        except (ConnectionError, ValueError, OSError) as exc:
            raise KeinBericht(f"Keine Kursdaten: {exc}") from exc
        except Exception as exc:
            raise KeinBericht("Keine Kursdaten: unerwarteter Fehler "
                              f"({type(exc).__name__}).") from exc
        try:
            pm = premarket.berechnen(candles, sitzung, self._jetzt(), self.cfg)
            text = premarket.text(pm)
        except premarket.PremarketFehler as exc:
            raise KeinBericht(str(exc)) from exc
        except Exception as exc:
            raise KeinBericht("Die Berechnung ist gescheitert "
                              f"({type(exc).__name__}: {exc}).") from exc
        if not text.strip():
            raise KeinBericht("Der Bericht ist leer.")
        png = None
        if self.cfg.image:
            try:
                png = bild(pm, candles, self.cfg)
            except Exception as exc:                 # der Text zählt
                print(f"Pre-Market-Bild nicht gezeichnet: {exc}", flush=True)
        return text, png

    def _bild_senden(self, sitzung: str, png: bytes) -> bool:
        """True, wenn das Bild angekommen ist oder sein könnte."""
        titel = f"Pre-Market {NAMEN[sitzung]}, {handelstag(self._jetzt()):%d.%m.%Y}"
        try:
            self.netz.upload("sendPhoto", {
                "chat_id": self.chat_id, "caption": titel[:BILDTEXT_LIMIT],
            }, "photo", f"premarket_{sitzung}.png", png)
            return True
        except Exception as exc:
            print(f"Pre-Market-Bild nicht verschickt: {exc}", flush=True)
            return isinstance(exc, Ungewiss)

    def _text_senden(self, text: str) -> None:
        self.netz.call("sendMessage", {
            "chat_id": self.chat_id, "text": text,
            "disable_web_page_preview": True})

    def _hinweis(self, sitzung: str, tag: str, ende: datetime, grund: str) -> None:
        """Genau eine Nachricht je Sitzung und Tag, danach still."""
        if self._stand["hinweis"].get(sitzung) == tag:
            return
        text = (f"Noch kein Pre-Market-Bericht für {NAMEN[sitzung]}.\n\n{grund}\n\n"
                f"Ich versuche es bis {ende:%H:%M} Uhr ({ende.tzinfo}) still weiter.")
        try:
            self._text_senden(_split(text)[0])
        except Ungewiss:
            pass
        self._stand["hinweis"][sitzung] = tag
        self._sichern()
