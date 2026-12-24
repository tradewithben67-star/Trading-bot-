"""Tests für den Versand des Pre-Market-Berichts. Nichts geht ins Netz."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

from bengx_bot import cli, premarket, telegram
from bengx_bot.config import Config
from bengx_bot.model import Candle
from bengx_bot.premarket_versand import ABSTAND, KeinBericht, Versand
from bengx_bot.telegram import (FakeTransport, HttpTransport, TelegramBot,
                                TelegramSettings, Ungewiss)

MODUL = "bengx_bot.premarket_versand"


def utc(*teile) -> float:
    return datetime(*teile, tzinfo=timezone.utc).timestamp()


class Netz(FakeTransport):
    """`fehler` und `bildfehler` werden der Reihe nach geworfen."""

    def __init__(self):
        super().__init__()
        self.fehler, self.bildfehler, self.versuche = [], [], 0

    def call(self, method, payload):
        self.versuche += 1
        exc = self.fehler.pop(0) if self.fehler else None
        if exc:
            raise exc
        return super().call(method, payload)

    def upload(self, *args):
        if self.bildfehler:
            raise self.bildfehler.pop(0)
        return super().upload(*args)

    def texte(self):
        return [n["text"] for n in self.sent]


class Quelle:
    name = "Test"

    def __init__(self):
        self.fehler, self.abrufe = None, 0

    def laden(self):
        self.abrufe += 1
        if self.fehler:
            raise self.fehler
        return []


class Base(unittest.TestCase):
    def setUp(self):
        ordner = tempfile.TemporaryDirectory()
        self.addCleanup(ordner.cleanup)
        self.cfg = Config()
        self.cfg.premarket.state_file = str(Path(ordner.name) / "s" / "pm.json")
        self.jetzt = utc(2026, 3, 10, 7, 30)        # Dienstag, London 07:30
        self.netz, self.quelle = Netz(), Quelle()
        self.berechnen = self.ersetzen("bengx_bot.premarket.berechnen",
                                       side_effect=lambda c, s, j, cfg: s)
        self.text = self.ersetzen("bengx_bot.premarket.text",
                                  side_effect=lambda pm: f"Bericht {pm}")
        self.bild = self.ersetzen(MODUL + ".bild", return_value=b"PNG")
        aus = contextlib.redirect_stdout(io.StringIO())
        self.fenster = aus.__enter__()
        self.addCleanup(aus.__exit__, None, None, None)
        self.v = self.neu()

    def ersetzen(self, ziel, **kw):
        p = mock.patch(ziel, **kw)
        self.addCleanup(p.stop)
        return p.start()

    def neu(self, chat="42"):
        return Versand(self.cfg, self.quelle, self.netz, chat, lambda: self.jetzt)

    def lauf(self, minuten=0.0, v=None):
        self.jetzt += minuten * 60
        (v or self.v).nebenbei()

    def stand(self):
        return json.loads(Path(self.cfg.premarket.state_file).read_text("utf-8"))


class TestZeitplan(Base):
    def test_genau_einmal_auch_nach_neustart(self):
        self.lauf(-1)
        self.assertEqual(self.netz.sent, [])
        self.lauf(1)
        self.assertEqual(self.netz.texte(), ["Bericht london"])
        self.assertEqual(self.netz.uploads[0]["felder"]["chat_id"], "42")
        self.assertEqual(self.netz.uploads[0]["feld"], "photo")
        for _ in range(3):
            self.lauf(7)
        self.lauf(v=self.neu())
        self.assertEqual((len(self.netz.sent), len(self.netz.uploads)), (1, 1))
        self.assertEqual(self.stand()["erledigt"], {"london": "2026-03-10"})
        self.lauf(24 * 60 - 21)                     # nächster Tag
        self.assertEqual(len(self.netz.sent), 2)

    def test_beide_sitzungen(self):
        self.lauf()
        self.jetzt = utc(2026, 3, 10, 13, 0)        # 09:00 New York, schon Sommerzeit
        self.lauf()
        self.assertEqual(self.netz.texte(), ["Bericht london", "Bericht newyork"])

    def test_sommerzeit(self):
        self.jetzt = utc(2026, 7, 7, 6, 29)
        self.lauf()
        self.assertEqual(self.netz.sent, [])
        self.lauf(1)
        self.assertEqual(self.netz.texte(), ["Bericht london"])

    def test_kulanz(self):
        self.lauf(61)
        self.assertEqual(self.quelle.abrufe, 0)
        self.lauf(-1)
        self.assertEqual(len(self.netz.sent), 1)

    def test_kulanz_ueber_mitternacht(self):
        self.cfg.premarket.send_london = "23:30 UTC"
        self.jetzt = utc(2026, 3, 11, 0, 10)
        self.lauf(v=self.neu())
        self.assertEqual(len(self.netz.sent), 1)
        self.assertEqual(self.stand()["erledigt"], {"london": "2026-03-11"})

    def test_wochenende_und_ausgeschaltet(self):
        for tag in (14, 15):
            self.jetzt = utc(2026, 3, tag, 7, 30)
            self.lauf()
        self.cfg.premarket.send_london = ""
        self.jetzt = utc(2026, 3, 10, 7, 30)
        self.lauf(v=self.neu())
        self.assertEqual(self.quelle.abrufe, 0)

    def test_naechste_zeiten(self):
        self.jetzt = utc(2026, 3, 13, 20, 0)        # Freitagabend
        zeiten = self.v.naechste_zeiten()
        self.assertEqual([(s, t.isoformat()) for s, t in zeiten],
                         [("london", "2026-03-16T07:30:00+00:00"),
                          ("newyork", "2026-03-16T09:00:00-04:00")])
        self.jetzt = utc(2026, 3, 16, 8, 0)
        self.assertEqual(self.v.naechste_sitzung(), "newyork")

    def test_nie_an_eine_gruppe(self):
        for chat in ("-100", "", "@kanal"):
            v = self.neu(chat)
            self.lauf(v=v)
            with self.assertRaises(ValueError):
                v.senden("london")
        self.assertEqual((self.netz.calls, self.netz.uploads), ([], []))


class TestStoerungen(Base):
    def test_netzfehler_mit_abstand(self):
        self.netz.bildfehler = [ConnectionError("weg")]
        self.netz.fehler = [ConnectionError("weg")]
        self.lauf()
        self.assertFalse(Path(self.cfg.premarket.state_file).exists())
        self.lauf(1)
        self.assertEqual(self.netz.versuche, 1)
        self.lauf(ABSTAND / 60)
        self.assertEqual((len(self.netz.sent), len(self.netz.uploads)), (1, 1))

    def test_bild_scheitert_text_kommt(self):
        for exc in (ConnectionError("400"), Ungewiss("Zeit um"), RuntimeError("?")):
            with self.subTest(exc=exc):
                netz = self.netz = Netz()
                netz.bildfehler = [exc]
                self.neu().senden("london")
                self.assertEqual((netz.texte(), netz.uploads), (["Bericht london"], []))
        self.bild.side_effect = RuntimeError("Pillow kaputt")
        self.lauf()
        self.assertEqual(self.netz.texte()[-1], "Bericht london")

    def test_bild_kommt_nach_textfehler_nicht_doppelt(self):
        self.netz.fehler = [ConnectionError("weg")]
        self.lauf()
        self.lauf(6, self.neu())                    # auch nach einem Neustart
        self.assertEqual((len(self.netz.uploads), self.netz.texte()),
                         (1, ["Bericht london"]))

    def test_langer_text_setzt_nach_abbruch_fort(self):
        self.text.side_effect = lambda pm: "a" * 3000 + "\n" + "b" * 3000
        self.netz.fehler = [None, ConnectionError("weg")]
        self.lauf()
        self.lauf(6, self.neu())
        self.assertEqual([t[0] for t in self.netz.texte()], ["a", "b"])

    def test_ohne_bestaetigung_nur_ein_hinweis(self):
        self.netz.fehler = [Ungewiss("Zeit um")]
        self.lauf()
        self.lauf(6, self.neu())
        self.lauf(6, self.neu())
        self.assertEqual(len(self.netz.sent), 1)
        self.assertIn("/premarket london", self.netz.texte()[0])
        self.assertEqual(self.text.call_count, 1)

    def test_quellenfehler_eine_nachricht_dann_bericht(self):
        self.quelle.fehler = ConnectionError("Terminal ist zu")
        self.lauf()
        self.lauf(6)
        self.lauf(6, self.neu())
        self.assertEqual(self.quelle.abrufe, 3)
        self.assertEqual(len(self.netz.sent), 1)
        self.assertIn("Terminal ist zu", self.netz.texte()[0])
        self.assertIn("08:30 Uhr (Europe/London)", self.netz.texte()[0])
        self.quelle.fehler = None
        self.lauf(6)
        self.assertEqual(self.netz.texte()[1:], ["Bericht london"])

    def test_premarketfehler_und_programmfehler(self):
        for exc, wort in ((premarket.PremarketFehler("Kurse zu alt"), "Kurse zu alt"),
                          (KeyError("x"), "KeyError")):
            self.berechnen.side_effect = exc
            with self.assertRaisesRegex(KeinBericht, wort):
                self.v.senden("london")
        self.assertEqual(self.netz.sent, [])

    def test_hinweis_wird_nachgeholt_wenn_das_netz_weg_war(self):
        self.quelle.fehler = ValueError("leer")
        self.netz.fehler = [ConnectionError("weg")]
        self.lauf()
        self.lauf(6)
        self.assertEqual(len(self.netz.sent), 1)

    def test_kaputter_zustand_und_kein_schreibrecht(self):
        p = Path(self.cfg.premarket.state_file)
        p.parent.mkdir()
        p.write_text('{"erledigt": [', "utf-8")
        v = self.neu()
        with mock.patch.object(Path, "replace", side_effect=OSError("voll")):
            self.lauf(v=v)
            self.lauf(6, v)
        self.assertEqual(len(self.netz.sent), 1)

    def test_von_hand_ersetzt_den_ausstehenden(self):
        self.v.senden("london")
        self.lauf()
        self.assertEqual(len(self.netz.sent), 1)
        self.v.senden("newyork")                    # noch nicht fällig
        self.jetzt = utc(2026, 3, 10, 13, 0)
        self.lauf()
        self.assertEqual(self.netz.texte()[1:], ["Bericht newyork"] * 2)


class TestBot(Base):
    def bot(self, versand):
        return TelegramBot(self.cfg, TelegramSettings("t", "42"), self.netz,
                           versand=versand)

    def sag(self, text, versand):
        return self.bot(versand).handle(
            {"message": {"chat": {"id": 42}, "text": text}})

    def test_nebenbei_ohne_verteiler_und_mit_fehler(self):
        self.bot(self.v).poll_once()
        self.assertEqual(self.netz.texte(), ["Bericht london"])
        kaputt = mock.Mock()
        kaputt.nebenbei.side_effect = RuntimeError("bumm")
        self.bot(kaputt).poll_once()

    def test_befehl(self):
        self.assertEqual(self.sag("/premarket New York", self.v), [])
        self.jetzt = utc(2026, 3, 10, 6, 0)
        self.assertEqual(self.sag("/premarket", self.v), [])
        self.assertEqual(self.netz.texte(), ["Bericht newyork", "Bericht london"])
        self.assertIn("So:", self.sag("/premarket tokio", self.v)[0])
        self.assertIn("nicht eingerichtet", self.sag("/premarket", None)[0])
        self.quelle.fehler = ConnectionError("Terminal ist zu")
        self.assertIn("Terminal ist zu", self.sag("/premarket", self.v)[0])
        self.quelle.fehler = None
        self.netz.fehler = [Ungewiss("Zeit um")]
        self.assertIn("nicht bestätigt", self.sag("/premarket", self.v)[0])
        self.assertIn("/premarket", self.sag("/hilfe", self.v)[0])


class TestUpload(unittest.TestCase):
    """Echte HTTP-Anfragen an einen Server auf diesem Rechner."""

    def setUp(self):
        test = self
        self.antwort, self.anfragen = (200, b'{"ok": true}'), []

        class Griff(BaseHTTPRequestHandler):
            def do_POST(self):
                daten = self.rfile.read(int(self.headers["Content-Length"]))
                test.anfragen.append((self.path, self.headers["Content-Type"], daten))
                if test.antwort is None:
                    return                          # Verbindung ohne Antwort zu
                self.send_response(test.antwort[0])
                self.end_headers()
                self.wfile.write(test.antwort[1])

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Griff)
        faden = threading.Thread(target=server.serve_forever, daemon=True)
        faden.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        for p in (mock.patch.object(telegram, "API",
                                    f"http://127.0.0.1:{server.server_port}"),
                  mock.patch.dict("os.environ", {"no_proxy": "*"})):
            p.start()
            self.addCleanup(p.stop)
        self.netz = HttpTransport("GEHEIM", timeout=5)

    def hoch(self):
        return self.netz.upload("sendPhoto", {"chat_id": "42", "caption": "Grüße"},
                                "photo", 'a"b.png', b"\x89PNG\r\n\x00")

    def test_multipart(self):
        from email import message_from_bytes
        self.assertEqual(self.hoch(), {"ok": True})
        pfad, art, daten = self.anfragen[0]
        self.assertEqual(pfad, "/botGEHEIM/sendPhoto")
        post = message_from_bytes(b"Content-Type: " + art.encode() + b"\r\n\r\n" + daten)
        teile = {t.get_param("name", header="content-disposition"): t
                 for t in post.get_payload()}
        self.assertEqual(teile["caption"].get_payload(decode=True).decode(), "Grüße")
        self.assertEqual(teile["photo"].get_filename(), "a_b.png")
        self.assertEqual(teile["photo"].get_content_type(), "image/png")
        self.assertIn(b"\r\n\r\n\x89PNG\r\n\x00\r\n--", daten)

    def test_fehlerarten_ohne_token(self):
        for antwort, art in (((400, b"bot GEHEIM falsch"), ConnectionError),
                             ((502, b"GEHEIM"), Ungewiss),
                             ((200, b"kein json"), Ungewiss),
                             (None, Ungewiss)):
            self.antwort = antwort
            for senden in (self.hoch, lambda: self.netz.call("sendMessage", {})):
                with self.assertRaises(ConnectionError) as f:
                    senden()
                self.assertIs(type(f.exception), art)
                self.assertNotIn("GEHEIM", str(f.exception))

    def test_nicht_erreichbar_und_krummer_token(self):
        with mock.patch.object(telegram, "API", "http://127.0.0.1:1"):
            with self.assertRaises(ConnectionError) as f:
                self.hoch()
        self.assertIs(type(f.exception), ConnectionError)
        for token in ("GEHEIM x", "GEHEIMä"):
            self.netz = HttpTransport(token)
            with self.assertRaises(ConnectionError) as f:
                self.hoch()
            self.assertNotIn("GEHEIM", str(f.exception))
            self.assertTrue(f.exception.__suppress_context__)


class TestConfig(unittest.TestCase):
    def test_ungueltig(self):
        for feld, wert in (("asia", "18-3"), ("send_london", "07:30"),
                           ("send_london", "25:00 UTC"), ("send_newyork", "9:00 Mond/Krater"),
                           ("send_london", 730), ("grace_minutes", 0),
                           ("max_key_areas", 0), ("value_area", 1.5),
                           ("zone_timeframes", []), ("zone_timeframes", [20]),
                           ("zone_tolerance_atr", -1), ("zone_min_overlap", 2),
                           ("timeframe_minutes", 5), ("state_file", "")):
            with self.subTest(feld=feld, wert=wert):
                with self.assertRaisesRegex(ValueError, "premarket"):
                    Config.from_dict({"premarket": {feld: wert}})
        Config.from_dict({"premarket": {"send_london": "", "send_newyork": ""}})

    def test_ohne_zonendaten_laufen_die_anderen_bots(self):
        with mock.patch("bengx_bot.config.zeitzone", side_effect=ValueError("tzdata")):
            Config()._validate_premarket()


class TestCli(Base):
    def test_premarket_druckt_und_sendet_nicht(self):
        ordner = Path(self.cfg.premarket.state_file).parent
        ordner.mkdir()
        start = datetime(2026, 3, 9, tzinfo=timezone.utc)
        zeilen = ["time,open,high,low,close,volume"] + [
            f"{(start + timedelta(minutes=5 * i)).isoformat()},10,11,9,10,5"
            for i in range(600)]
        csv, png = ordner / "k.csv", ordner / "b.png"
        csv.write_text("\n".join(zeilen), "utf-8")
        with mock.patch("bengx_bot.premarket_bild.zeichnen", return_value=b"PNG"), \
                mock.patch.object(HttpTransport, "_anfrage") as netz, \
                contextlib.redirect_stderr(io.StringIO()):
            code = cli.main(["premarket", "--sitzung", "london", "--csv", str(csv),
                             "--jetzt", "2026-03-10T07:37", "--bild", str(png)])
        self.assertEqual((code, png.read_bytes()), (0, b"PNG"))
        self.assertIn("Bericht london", self.fenster.getvalue())
        netz.assert_not_called()
        kerzen: list[Candle] = self.berechnen.call_args.args[0]
        self.assertEqual(kerzen[-1].ts, datetime(2026, 3, 10, 7, 15, tzinfo=timezone.utc))
        self.assertEqual(kerzen[1].ts - kerzen[0].ts, timedelta(minutes=15))

    def test_start_zeigt_zeiten_oder_grund(self):
        fehler = io.StringIO()
        with contextlib.redirect_stderr(fehler):
            with mock.patch("bengx_bot.kerzenquelle.quelle_aus",
                            return_value=self.quelle):
                self.assertIsNotNone(cli._premarket_versand(self.cfg, {}, self.netz, "42"))
                self.assertIsNone(cli._premarket_versand(self.cfg, {}, self.netz, "-1"))
            self.cfg.data.csv = "/gibt/es/nicht.csv"
            self.assertIsNone(cli._premarket_versand(self.cfg, {}, self.netz, "42"))
        self.assertRegex(fehler.getvalue(), r"London \d\d\.\d\d\. 07:30 \(Europe/London\)")
        self.assertIn("nicht.csv gibt es nicht", fehler.getvalue())


if __name__ == "__main__":
    unittest.main()
