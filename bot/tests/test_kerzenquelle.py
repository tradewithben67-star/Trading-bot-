"""Tests für die Kerzenquellen des Pre-Market-Berichts."""

from __future__ import annotations

import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from bengx_bot.config import Config
from bengx_bot.kerzenquelle import CsvQuelle, Mt5Quelle, quelle_aus
from bengx_bot.sitzungen import zeitzone

UTC = timezone.utc
NY = zeitzone("America/New_York")
M15 = timedelta(minutes=15)


def utc(*teile: int) -> datetime:
    return datetime(*teile, tzinfo=UTC)


def marke(ts: datetime, zone: str) -> int:
    """So beschriftet der Server: seine Wanduhr, als wäre sie UTC."""
    return int(ts.astimezone(zeitzone(zone)).replace(tzinfo=UTC).timestamp())


def offen(ts: datetime) -> bool:
    """Handelszeit von Gold: So 18:00 bis Fr 17:00 New York, täglich 17-18 zu."""
    ny = ts.astimezone(NY)
    tag, stunde = ny.weekday(), ny.hour
    if stunde == 17 or tag == 5:
        return False
    return stunde >= 18 if tag == 6 else not (tag == 4 and stunde >= 17)


class FakeTerminal:
    """Das Modul MetaTrader5, soweit die Quelle es benutzt."""

    TIMEFRAME_M15 = 15

    def __init__(self, jetzt: datetime, zone: str = "New_York+7", tage: int = 45,
                 symbole: tuple[str, ...] = ("EURUSD", "XAUUSD"),
                 verbunden: bool = False, tick_vor: int = 1) -> None:
        self.jetzt, self.verbunden = jetzt, verbunden
        self.symbole = [SimpleNamespace(name=n, visible=False) for n in symbole]
        self.aufrufe: list[str] = []
        self.startbar = self.online = True
        self.kerzen = []
        letzter = None
        ts = (jetzt - timedelta(days=tage)).replace(minute=0, second=0, microsecond=0)
        while ts <= jetzt:
            if offen(ts):
                self.kerzen.append({
                    "time": marke(ts, zone), "open": 3600.0, "high": 3602.0, "low": 3599.0,
                    "close": 3601.0, "tick_volume": 500 + len(self.kerzen),
                    "spread": 10, "real_volume": 0})
                letzter = ts
            ts += M15
        tick = min(jetzt - timedelta(seconds=tick_vor), letzter + timedelta(seconds=899))
        self.tick = marke(tick, zone)

    def uhr(self) -> float:
        return self.jetzt.timestamp()

    def last_error(self):
        return (-1, "Fehler")

    def terminal_info(self):
        return SimpleNamespace(connected=self.online) if self.verbunden else None

    def initialize(self) -> bool:
        self.aufrufe.append("initialize")
        self.verbunden = self.startbar
        return self.startbar

    def shutdown(self) -> None:
        self.aufrufe.append("shutdown")

    def symbols_get(self):
        return tuple(self.symbole)

    def symbol_info(self, name: str):
        return next((s for s in self.symbole if s.name == name), None)

    def symbol_select(self, name: str, an: bool) -> bool:
        self.symbol_info(name).visible = an
        return True

    def symbol_info_tick(self, name: str):
        s = self.symbol_info(name)
        return SimpleNamespace(time=self.tick) if s and s.visible else None

    def copy_rates_from_pos(self, name: str, rahmen: int, ab: int, anzahl: int):
        self.aufrufe.append(f"kerzen {name} {rahmen} {ab}")
        return self.kerzen[-anzahl:]


def quelle(t: FakeTerminal, symbol: str = "", zone: str = "") -> Mt5Quelle:
    return Mt5Quelle(symbol, zone, t, t.uhr, pause=lambda s: None)


class TestZeitumrechnung(unittest.TestCase):
    def pruefen(self, t: FakeTerminal, zone: str = "") -> list:
        kerzen = quelle(t, zone=zone).laden()
        self.assertGreater(len(kerzen), 1500)
        self.assertTrue(all(offen(c.ts) for c in kerzen), "Kerze außerhalb der Handelszeit")
        self.assertEqual(kerzen, sorted(kerzen, key=lambda c: c.ts))
        return kerzen

    def test_winter_und_sommer(self):
        for jetzt in (utc(2026, 1, 21, 7, 30, 5), utc(2026, 7, 15, 6, 30, 5)):
            for zone in ("New_York+7", "Europe/Athens", "Europe/London", "UTC"):
                for fest in (zone, ""):
                    with self.subTest(jetzt=jetzt, zone=zone, fest=fest):
                        t = FakeTerminal(jetzt, zone)
                        self.assertEqual(self.pruefen(t, fest)[-1].ts + M15,
                                         jetzt.replace(second=0))

    def test_umstellung_innerhalb_der_historie(self):
        """USA und Europa stellen an verschiedenen Tagen um. Die Automatik muss
        die Regel treffen, nicht nur den Versatz von heute."""
        for jetzt in (utc(2026, 3, 18, 7, 0, 5), utc(2026, 4, 8, 7, 0, 5),
                      utc(2026, 10, 28, 7, 0, 5), utc(2026, 11, 18, 7, 0, 5)):
            for zone in ("New_York+7", "Europe/Athens"):
                with self.subTest(jetzt=jetzt, zone=zone):
                    auto = self.pruefen(FakeTerminal(jetzt, zone))
                    fest = self.pruefen(FakeTerminal(jetzt, zone), zone)
                    # Die Automatik lässt die angebrochene erste Woche weg
                    self.assertEqual(auto, [c for c in fest if c.ts >= auto[0].ts])
                    self.assertEqual(auto[0].ts.astimezone(NY).strftime("%a %H"), "Sun 18")

    def test_jeder_wochentag_eines_jahres(self):
        """Kein Tag, an dem die Automatik danebenliegt oder unnötig aufgibt."""
        for zone in ("New_York+7", "Europe/Athens"):
            for tag in range(0, 365, 3):
                jetzt = utc(2026, 1, 5, 13, 0, 5) + timedelta(days=tag)
                if jetzt.weekday() < 5:
                    auto = self.pruefen(FakeTerminal(jetzt, zone))
                    self.assertEqual(auto[-1].ts + M15, jetzt.replace(second=0))

    def test_falsche_sommerzeitregel_faellt_auf(self):
        t = FakeTerminal(utc(2026, 4, 8, 7, 0, 5), "New_York+7")
        with self.assertLogs("bengx_bot.kerzenquelle", "WARNING") as log:
            quelle(t, zone="Europe/Athens").laden()
        self.assertIn("18 Uhr New York", log.output[0])

    def test_volumen_ist_tickvolumen(self):
        t = FakeTerminal(utc(2026, 1, 21, 7, 30, 5))
        self.assertEqual(quelle(t).laden()[-1].volume, t.kerzen[-2]["tick_volume"])


class TestUnklareZeit(unittest.TestCase):
    def test_wochenende_wird_nicht_geraten(self):
        # Auch genau volle Stunden nach dem letzten Tick, wo der Abstand echt aussieht
        for jetzt in (utc(2026, 1, 24, 12, 17), utc(2026, 1, 23, 23, 0), utc(2026, 1, 24, 0, 0)):
            with self.subTest(jetzt=jetzt):
                with self.assertRaisesRegex(ValueError, "MT5_ZEITZONE") as f:
                    quelle(FakeTerminal(jetzt)).laden()
                self.assertIn("vermutlich New_York+7", str(f.exception))

    def test_wochenende_mit_fester_zone(self):
        kerzen = quelle(FakeTerminal(utc(2026, 1, 24, 12, 17)), zone="New_York+7").laden()
        self.assertEqual(kerzen[-1].ts, utc(2026, 1, 23, 21, 45))   # Fr 16:45 New York

    def test_ohne_wochenoeffnung_keine_automatik(self):
        t = FakeTerminal(utc(2026, 1, 21, 7, 30, 5), tage=1)
        with self.assertRaisesRegex(ValueError, "Wochenöffnung"):
            quelle(t).laden()

    def test_falsche_rechneruhr(self):
        t = FakeTerminal(utc(2026, 1, 21, 7, 30, 5))
        t.jetzt += timedelta(minutes=10)
        with self.assertRaisesRegex(ValueError, "Uhr deines Rechners"):
            quelle(t).laden()

    def test_feste_zone_mit_kurs_in_der_zukunft(self):
        t = FakeTerminal(utc(2026, 1, 21, 7, 30, 5), "New_York+7")
        with self.assertRaisesRegex(ValueError, "Zukunft"):
            quelle(t, zone="UTC").laden()

    def test_unbekannte_zone(self):
        t = FakeTerminal(utc(2026, 1, 21, 7, 30, 5))
        with self.assertRaisesRegex(ValueError, "MT5_ZEITZONE ist nicht brauchbar"):
            quelle(t, zone="Mond/Krater").laden()


class TestLaufendeKerze(unittest.TestCase):
    def test_laufende_faellt_weg_fertige_bleibt(self):
        for sekunde, letzte in ((utc(2026, 1, 21, 7, 29, 59), utc(2026, 1, 21, 7, 0)),
                                (utc(2026, 1, 21, 7, 30, 2), utc(2026, 1, 21, 7, 15))):
            t = FakeTerminal(sekunde)
            self.assertEqual(quelle(t).laden()[-1].ts, letzte)

    def test_rechneruhr_geht_etwas_vor(self):
        """Die Uhr sagt 7:30, der Server ist noch bei 7:29: Kerze läuft noch."""
        t = FakeTerminal(utc(2026, 1, 21, 7, 29, 0))
        t.jetzt += timedelta(seconds=90)
        self.assertEqual(quelle(t).laden()[-1].ts, utc(2026, 1, 21, 7, 0))


class TestVerbindung(unittest.TestCase):
    JETZT = utc(2026, 1, 21, 7, 30, 5)

    def test_bestehende_verbindung_bleibt_unberuehrt(self):
        t = FakeTerminal(self.JETZT, verbunden=True)
        quelle(t).laden()
        self.assertNotIn("initialize", t.aufrufe)
        self.assertNotIn("shutdown", t.aufrufe)

    def test_verbindet_einmal_und_trennt_nie(self):
        t = FakeTerminal(self.JETZT)
        q = quelle(t)
        q.laden()
        q.laden()
        self.assertEqual(t.aufrufe.count("initialize"), 1)
        self.assertNotIn("shutdown", t.aufrufe)

    def test_paket_fehlt(self):
        with mock.patch.dict(sys.modules, {"MetaTrader5": None}):
            q = quelle_aus(Config(), {"MT5": "1"})      # hier noch kein Fehler
            with self.assertRaisesRegex(ConnectionError, "pip install MetaTrader5"):
                q.laden()

    def test_terminal_zu_oder_offline(self):
        t = FakeTerminal(self.JETZT)
        t.startbar = False
        with self.assertRaisesRegex(ConnectionError, "Terminal offen"):
            quelle(t).laden()
        t = FakeTerminal(self.JETZT, verbunden=True)
        t.online = False
        with self.assertRaisesRegex(ConnectionError, "Verbindung zum Broker"):
            quelle(t).laden()

    def test_veraltete_historie_wird_nachgeladen(self):
        t = FakeTerminal(self.JETZT)
        voll, t.kerzen = t.kerzen, t.kerzen[:-8]
        with self.assertRaisesRegex(ConnectionError, "M15-Chart"):
            quelle(t).laden()
        q = quelle(t)
        q.pause = lambda s: setattr(t, "kerzen", voll)
        self.assertEqual(q.laden()[-1].ts, utc(2026, 1, 21, 7, 15))


class TestSymbol(unittest.TestCase):
    JETZT = utc(2026, 1, 21, 7, 30, 5)

    def test_gold_wird_gefunden(self):
        for symbole, erwartet in ((("EURUSD", "XAUUSD.a"), "XAUUSD.a"),
                                  (("GOLD", "SILVER"), "GOLD"),
                                  (("GOLD#", "SILVER"), "GOLD#"),
                                  (("GOLD", "XAUUSDm"), "XAUUSDm"),
                                  (("XAUUSD.r", "XAUUSD"), "XAUUSD")):
            with self.subTest(symbole=symbole):
                q = quelle(FakeTerminal(self.JETZT, symbole=symbole))
                q.laden()
                self.assertEqual(q.name, f"MetaTrader 5 {erwartet}")

    def test_sichtbares_geht_vor(self):
        t = FakeTerminal(self.JETZT, symbole=("XAUUSD", "XAUUSD.r"))
        t.symbole[1].visible = True
        q = quelle(t)
        q.laden()
        self.assertEqual(q.name, "MetaTrader 5 XAUUSD.r")

    def test_kein_gold(self):
        t = FakeTerminal(self.JETZT, symbole=("EURUSD", "GOLD-DEC26", "GOLDEN", "XAUEUR"))
        with self.assertRaisesRegex(ValueError, "MT5_SYMBOL"):
            quelle(t).laden()

    def test_falscher_name_nennt_den_richtigen(self):
        with self.assertRaisesRegex(ValueError, "Gold heißt dort: GOLD"):
            quelle(FakeTerminal(self.JETZT, symbole=("GOLD",)), "XAUUSD").laden()


class TestCsv(unittest.TestCase):
    def setUp(self):
        ordner = tempfile.TemporaryDirectory()
        self.addCleanup(ordner.cleanup)
        self.pfad = Path(ordner.name) / "gold.csv"

    def schreiben(self, minuten: int, anzahl: int, start=utc(2026, 1, 21, 6, 0)) -> CsvQuelle:
        zeilen = ["time,open,high,low,close,volume"]
        for i in range(anzahl):
            ts = start + timedelta(minutes=minuten * i)
            zeilen.append(f"{ts.isoformat()},{10 + i},{12 + i},{9 + i},{11 + i},1")
        self.pfad.write_text("\n".join(zeilen), encoding="utf-8")
        return CsvQuelle(str(self.pfad))

    def test_raster_werden_zusammengefasst(self):
        for minuten in (1, 3, 5, 15):
            je = 15 // minuten
            with self.subTest(minuten=minuten):
                kerzen = self.schreiben(minuten, 4 * je).laden()
                self.assertEqual([c.ts for c in kerzen],
                                 [utc(2026, 1, 21, 6, 0) + i * M15 for i in range(4)])
                erste = kerzen[0]
                self.assertEqual((erste.open, erste.high, erste.low, erste.close, erste.volume),
                                 (10, 11 + je, 9, 10 + je, je))

    def test_angebrochene_kerze_faellt_weg(self):
        self.assertEqual(self.schreiben(5, 8).laden()[-1].ts, utc(2026, 1, 21, 6, 15))

    def test_fehlende_minute_kostet_keine_kerze(self):
        q = self.schreiben(1, 60)
        zeilen = self.pfad.read_text(encoding="utf-8").splitlines()
        del zeilen[50]
        self.pfad.write_text("\n".join(zeilen), encoding="utf-8")
        self.assertEqual(len(q.laden()), 4)

    def test_zu_grob_oder_nicht_teilbar(self):
        for minuten, grund in ((60, "zu grob"), (30, "zu grob"), (10, "nicht glatt")):
            with self.subTest(minuten=minuten):
                with self.assertRaisesRegex(ValueError, grund):
                    self.schreiben(minuten, 20).laden()

    def test_nur_die_letzten_wochen(self):
        kerzen = self.schreiben(15, 60 * 96, utc(2025, 11, 1)).laden()
        self.assertEqual(kerzen[-1].ts - kerzen[0].ts, timedelta(days=40))

    def test_datei_fehlt_oder_leer(self):
        with self.assertRaisesRegex(ConnectionError, "Keine Kursdatei"):
            CsvQuelle(str(self.pfad)).laden()
        with self.assertRaisesRegex(ValueError, "zu wenige"):
            self.schreiben(15, 1).laden()

    def test_auswahl(self):
        cfg = Config()
        self.assertIsInstance(quelle_aus(cfg, {}), CsvQuelle)
        self.assertIsInstance(quelle_aus(cfg, {"MT5": "0"}), CsvQuelle)
        t = FakeTerminal(utc(2026, 1, 21, 7, 30, 5), "Europe/Athens")
        q = quelle_aus(cfg, {"MT5": "1", "MT5_SYMBOL": "XAUUSD",
                             "MT5_ZEITZONE": "Europe/Athens"}, t, t.uhr)
        self.assertEqual(q.laden()[-1].ts, utc(2026, 1, 21, 7, 15))


if __name__ == "__main__":
    unittest.main()
