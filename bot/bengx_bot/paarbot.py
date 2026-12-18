"""Der Paar-Bot im Betrieb: Kurse holen, rechnen, nach Telegram schicken.

Alle paar Sekunden fragt er MetaTrader 5 nach den letzten abgeschlossenen
5-Minuten-Kerzen von Gold und Silber. Ist eine neue da, rechnet
`paar.PaarSignale` und entscheidet. Was dabei herauskommt — Einstieg,
Ausstieg, Tagesbilanz — geht als Nachricht an deinen Telegram-Chat.

Er schickt nur, er liest keine Nachrichten (kein getUpdates). Deshalb
läuft er mit demselben Token neben dem normalen Telegram-Bot, ohne dass
Telegram einen der beiden abweist.

Für die Uhr nimmt er die Uhr des Rechners, nicht die Zeitstempel der
Kerzen: MetaTrader zeigt je nach Broker Serverzeit, und die weicht oft
um zwei oder drei Stunden von UTC ab. Die Zeitstempel dienen nur dazu,
Gold- und Silberkerzen einander zuzuordnen.

Er handelt nicht. Er gibt Signale; die Orders stellst du selbst.
"""

from __future__ import annotations

import time
import traceback
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Callable, Protocol

from .gruppen import de
from .paar import Bein, Markt, Meldung, PaarSignale, Regeln, _hhmm

UTC = timezone.utc


def _zahl(text: str | None, ersatz: float) -> float:
    if text is None or not str(text).strip():
        return ersatz
    try:
        return float(str(text).strip().replace(",", "."))
    except ValueError as exc:
        raise ValueError(f"„{text}“ ist keine Zahl") from exc


@dataclass
class PaarSettings:
    gold: str = "XAUUSD"
    silber: str = "XAGUSD"
    konto_usd: float = 0.0             # 0 = aus MetaTrader lesen
    risiko_prozent: float = 0.5
    # Nur Ersatzwerte — mit MetaTrader gelten die echten Werte des Brokers.
    gold_kontrakt: float = 100.0       # Unzen je Lot (Annahme)
    silber_kontrakt: float = 5000.0    # Unzen je Lot (Annahme)
    gold_spread: float = 0.20          # $ (Annahme: 2 Pips)
    silber_spread: float = 0.03        # $ (Annahme: 3 Pips)
    gold_slippage: float = 0.10        # $ je Ausführung (Annahme: 1 Pip)
    silber_slippage: float = 0.01      # $ je Ausführung (Annahme: 1 Pip)
    intervall: int = 15                # Sekunden zwischen zwei Abfragen
    state_file: str = "state/paar.json"

    @staticmethod
    def from_env(env: dict[str, str]) -> "PaarSettings":
        d = PaarSettings()
        s = PaarSettings(
            gold=(env.get("PAAR_GOLD") or d.gold).strip(),
            silber=(env.get("PAAR_SILBER") or d.silber).strip(),
            konto_usd=_zahl(env.get("PAAR_KONTO"), d.konto_usd),
            risiko_prozent=_zahl(env.get("PAAR_RISIKO"), d.risiko_prozent),
            gold_kontrakt=_zahl(env.get("PAAR_GOLD_KONTRAKT"), d.gold_kontrakt),
            silber_kontrakt=_zahl(env.get("PAAR_SILBER_KONTRAKT"), d.silber_kontrakt),
            gold_spread=_zahl(env.get("PAAR_GOLD_SPREAD"), d.gold_spread),
            silber_spread=_zahl(env.get("PAAR_SILBER_SPREAD"), d.silber_spread),
            gold_slippage=_zahl(env.get("PAAR_GOLD_SLIPPAGE"), d.gold_slippage),
            silber_slippage=_zahl(env.get("PAAR_SILBER_SLIPPAGE"), d.silber_slippage),
            intervall=int(_zahl(env.get("PAAR_INTERVALL"), d.intervall)),
            state_file=(env.get("PAAR_STATE") or d.state_file).strip(),
        )
        if not 0 < s.risiko_prozent <= 5:
            raise ValueError("PAAR_RISIKO muss zwischen 0 und 5 (Prozent) liegen")
        if s.konto_usd < 0:
            raise ValueError("PAAR_KONTO darf nicht negativ sein")
        if not 5 <= s.intervall <= 120:
            raise ValueError("PAAR_INTERVALL muss zwischen 5 und 120 Sekunden liegen")
        return s

    def regeln(self) -> Regeln:
        return Regeln(risiko=self.risiko_prozent / 100.0)

    def ersatz_gold(self) -> Bein:
        return Bein(self.gold, self.gold_spread, self.gold_slippage, self.gold_kontrakt)

    def ersatz_silber(self) -> Bein:
        return Bein(self.silber, self.silber_spread, self.silber_slippage,
                    self.silber_kontrakt, stellen=3)

    def ersatz_markt(self, konto_usd: float | None = None) -> Markt:
        konto = self.konto_usd if konto_usd is None else konto_usd
        return Markt(self.ersatz_gold(), self.ersatz_silber(), konto)


# ---- Kurse ------------------------------------------------------------------
class Kursquelle(Protocol):
    def kerzen(self, symbol: str, anzahl: int) -> list[tuple[int, float]]:
        """Die letzten abgeschlossenen 5-Minuten-Kerzen: (Zeitstempel, Schluss)."""
        ...

    def markt(self) -> Markt: ...

    def beschreibung(self) -> str: ...


class MT5Kurse:
    """Holt Kerzen, Spreads, Lotgrößen und Kontostand aus MetaTrader 5.

    Nur Windows, nur bei offenem und angemeldetem Terminal. Für Tests lässt
    sich statt des echten Pakets ein Ersatz mit denselben Funktionen
    übergeben.
    """

    def __init__(self, settings: PaarSettings, mt5=None) -> None:
        if mt5 is None:
            try:
                import MetaTrader5 as mt5      # noqa: N813
            except ImportError as exc:         # pragma: no cover - nur Windows
                raise RuntimeError(
                    "Das Paket MetaTrader5 fehlt. Es gibt es nur für Windows.\n"
                    "Installieren mit:  pip install MetaTrader5") from exc
            if not mt5.initialize():           # pragma: no cover - nur Windows
                raise RuntimeError(
                    "MetaTrader 5 antwortet nicht. Ist das Terminal offen und "
                    f"angemeldet? ({mt5.last_error()})")
        self.mt5 = mt5
        self.s = settings
        for symbol, name in ((settings.gold, "PAAR_GOLD"), (settings.silber, "PAAR_SILBER")):
            if not mt5.symbol_select(symbol, True):
                raise RuntimeError(
                    f"Das Symbol {symbol} kennt dein Broker nicht. Schau in "
                    "MetaTrader in die Marktübersicht, wie Gold und Silber dort "
                    "heißen (zum Beispiel XAUUSD.r, GOLD, XAGUSD, SILVER), und "
                    f"trag den Namen als {name} in bot/.env ein.")

    def beschreibung(self) -> str:
        return f"MetaTrader 5 ({self.s.gold} / {self.s.silber})"

    def kerzen(self, symbol: str, anzahl: int) -> list[tuple[int, float]]:
        # Position 0 ist die Kerze, die gerade noch läuft — ab 1 sind sie fertig.
        roh = self.mt5.copy_rates_from_pos(symbol, self.mt5.TIMEFRAME_M5, 1, anzahl)
        if roh is None:
            raise RuntimeError(f"Keine Kerzen für {symbol} ({self.mt5.last_error()})")
        return [(int(k["time"]), float(k["close"])) for k in roh]

    def _bein(self, ersatz: Bein) -> Bein:
        info = self.mt5.symbol_info(ersatz.symbol)
        if info is None:
            return ersatz
        ask = float(getattr(info, "ask", 0) or 0)
        bid = float(getattr(info, "bid", 0) or 0)
        if ask > 0 and bid > 0 and ask >= bid:
            spread = ask - bid
        else:
            spread = float(getattr(info, "spread", 0) or 0) * float(getattr(info, "point", 0) or 0)
        return Bein(
            symbol=ersatz.symbol,
            spread=spread if spread > 0 else ersatz.spread,
            slippage=ersatz.slippage,
            kontrakt=float(getattr(info, "trade_contract_size", 0) or ersatz.kontrakt),
            schritt=float(getattr(info, "volume_step", 0) or ersatz.schritt),
            minimum=float(getattr(info, "volume_min", 0) or ersatz.minimum),
            stellen=int(getattr(info, "digits", 0) or ersatz.stellen),
        )

    def konto_usd(self) -> float | None:
        """Das Kapital des angemeldeten Kontos, umgerechnet in Dollar."""
        info = self.mt5.account_info()
        if info is None:
            return None
        wert = float(getattr(info, "equity", 0) or getattr(info, "balance", 0) or 0)
        waehrung = str(getattr(info, "currency", "") or "USD").upper()
        if wert <= 0:
            return None
        if waehrung == "USD":
            return wert
        for symbol, umgekehrt in ((f"{waehrung}USD", False), (f"USD{waehrung}", True)):
            if not self.mt5.symbol_select(symbol, True):
                continue
            tick = self.mt5.symbol_info_tick(symbol)
            kurs = float(getattr(tick, "bid", 0) or 0) if tick is not None else 0.0
            if kurs > 0:
                return wert / kurs if umgekehrt else wert * kurs
        return None

    def markt(self) -> Markt:
        konto = self.s.konto_usd or self.konto_usd() or 0.0
        return Markt(self._bein(self.s.ersatz_gold()), self._bein(self.s.ersatz_silber()),
                     konto)


# ---- Telegram ---------------------------------------------------------------
def telegram_sender(chat_id: str, transport) -> Callable[[str], None]:
    """Eine Funktion, die Text an genau diesen Chat schickt."""
    from .telegram import _split

    def senden(text: str) -> None:
        for stueck in _split(text):
            transport.call("sendMessage", {
                "chat_id": chat_id, "text": stueck,
                "disable_web_page_preview": True,
            })
    return senden


# ---- Betrieb ----------------------------------------------------------------
class PaarDienst:
    """Die Schleife: neue Kerzen erkennen, rechnen lassen, Meldungen verschicken."""

    STILL_MINUTEN = 15

    def __init__(self, settings: PaarSettings, quelle: Kursquelle,
                 senden: Callable[[str], None], signale: PaarSignale,
                 uhr: Callable[[], datetime] | None = None,
                 ausgabe: Callable[[str], None] = print) -> None:
        self.s = settings
        self.quelle = quelle
        self._senden_roh = senden
        self.signale = signale
        self.uhr = uhr or (lambda: datetime.now(UTC))
        self.ausgabe = ausgabe
        self.letzte: int | None = None
        self.zuletzt_neu: datetime | None = None
        self.gewarnt = False
        self.warteschlange: list[str] = []

    # ---- Versand mit Wiederholung -------------------------------------------------
    def _senden(self, text: str) -> None:
        self.warteschlange.append(text)
        self._nachsenden()

    def _nachsenden(self) -> None:
        while self.warteschlange:
            try:
                self._senden_roh(self.warteschlange[0])
            except (ConnectionError, OSError) as exc:
                self.ausgabe(f"Telegram gerade nicht erreichbar ({exc}) – "
                             f"{len(self.warteschlange)} Nachricht(en) warten.")
                return
            self.warteschlange.pop(0)

    # ---- Kerzen ---------------------------------------------------------------
    def _paare(self, anzahl: int) -> list[tuple[int, float, float]]:
        gold = dict(self.quelle.kerzen(self.s.gold, anzahl))
        silber = dict(self.quelle.kerzen(self.s.silber, anzahl))
        return sorted((t, gold[t], silber[t]) for t in gold.keys() & silber.keys())

    def _aufwaermen(self, ohne_letzte: bool = False) -> list[tuple[int, float, float]]:
        """Fenster neu füllen, ohne zu entscheiden."""
        self.signale.kerzen_vergessen()
        paare = self._paare(self.signale.r.kerzen_noetig + 100)
        lernen = paare[:-1] if ohne_letzte else paare
        for _, g, s in lernen:
            self.signale.lernen(g, s)
        if lernen:
            self.letzte = lernen[-1][0]
        return paare

    def start(self) -> None:
        geladen = len(self._aufwaermen())
        self.zuletzt_neu = self.uhr()
        markt = self.quelle.markt()
        r = self.signale.r
        zeilen = [
            "Paar-Bot läuft: Gold gegen Silber",
            f"Quelle: {self.quelle.beschreibung()}",
            f"Konto ≈ {de(markt.konto_usd, 0)} $ · Risiko {de(r.risiko * 100, 2)} % je Trade",
            f"{geladen} Kerzen geladen. {self.signale.stand_text()}",
            f"Signale {r.start}–{r.ende}, alles zu um {r.schluss} (deutsche Zeit).",
            "Ich schicke nur Signale – die Orders stellst du selbst.",
        ]
        if self.signale.offen is not None:
            zeilen.append(f"Offen aus der letzten Sitzung: Paar #{self.signale.offen.nummer}. "
                          "Ich führe es weiter.")
        if markt.konto_usd <= 0:
            zeilen.append("Den Kontostand konnte ich nicht lesen – trag PAAR_KONTO "
                          "(in Dollar) in bot/.env ein, sonst gibt es keine Signale.")
        self._senden("\n".join(zeilen))
        self.ausgabe("\n".join(zeilen))

    def runde(self) -> list[Meldung]:
        self._nachsenden()
        jetzt = self.uhr()
        paare = self._paare(30)
        neu = [p for p in paare if self.letzte is None or p[0] > self.letzte]
        if paare and len(neu) == len(paare) and self.letzte is not None:
            # Lücke: der Rechner hat geschlafen. Lieber alles neu laden als
            # mit einem Loch in den Fenstern weiterrechnen.
            self.ausgabe("Lücke in den Kerzen – lade neu.")
            neu = self._aufwaermen(ohne_letzte=True)[-1:]
        if not neu:
            self._still_pruefen(jetzt)
            return []
        for _, g, s in neu[:-1]:
            self.signale.lernen(g, s)
        t, g, s = neu[-1]
        meldungen = self.signale.kerze(g, s, jetzt, self.quelle.markt())
        self.letzte = t
        self.zuletzt_neu = jetzt
        self.gewarnt = False
        for m in meldungen:
            self._senden(m.text)
        self.ausgabe(f"{_hhmm(jetzt)}  {self.signale.stand_text()}")
        return meldungen

    def _still_pruefen(self, jetzt: datetime) -> None:
        if self.gewarnt or self.zuletzt_neu is None:
            return
        if not self.signale._im_fenster(jetzt):
            return
        if jetzt - self.zuletzt_neu < timedelta(minutes=self.STILL_MINUTEN):
            return
        self.gewarnt = True
        text = (f"Seit {_hhmm(self.zuletzt_neu)} keine neuen Kurse. Ist MetaTrader "
                "offen und verbunden?")
        if self.signale.offen is not None:
            text += (f"\nPaar #{self.signale.offen.nummer} ist offen – solange ich "
                     "nichts sehe, kann ich keinen Ausstieg melden. Im Zweifel "
                     "beide Seiten selbst schließen.")
        self._senden(text)

    def run(self) -> None:
        while True:
            try:
                self.runde()
            except KeyboardInterrupt:
                raise
            except Exception as exc:          # die Schleife darf nicht sterben
                self.ausgabe(f"Runde fehlgeschlagen: {exc}")
                self.ausgabe(traceback.format_exc(limit=3))
            time.sleep(self.s.intervall)
