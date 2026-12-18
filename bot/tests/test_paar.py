"""Tests für den Paar-Bot: Gold gegen Silber."""

from __future__ import annotations

import io
import math
import random
import statistics
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

from bengx_bot.cli import build_parser, main
from bengx_bot.data import write_csv
from bengx_bot.model import Candle
from bengx_bot.paar import (Bein, Markt, PaarSignale, Regeln, Werte, _Fenster,
                            auf_5_minuten, berlin, new_york, rueckblick)
from bengx_bot.paarbot import MT5Kurse, PaarDienst, PaarSettings, telegram_sender
from bengx_bot.telegram import FakeTransport

UTC = timezone.utc


def ortszeit(jahr, monat, tag, stunde, minute=0):
    """Deutsche Ortszeit als UTC-Zeitpunkt."""
    for versatz in (1, 2):
        utc = datetime(jahr, monat, tag, stunde, minute, tzinfo=UTC) - timedelta(hours=versatz)
        b = berlin(utc)
        if (b.hour, b.minute, b.day) == (stunde, minute, tag):
            return utc
    raise AssertionError("keine eindeutige Ortszeit")


def montag(stunde, minute=0):
    return ortszeit(2026, 1, 12, stunde, minute)      # Montag, Winterzeit


def W(z, beta=0.6, sigma=0.002, hw=30.0):
    return Werte(beta=beta, z=z, sigma=sigma, halbwertszeit_min=hw, spread=0.0, mittel=0.0)


def markt(konto=10_000.0, g_spread=0.20, s_spread=0.03, g_slip=0.10, s_slip=0.01):
    return Markt(Bein("XAUUSD", g_spread, g_slip, 100.0),
                 Bein("XAGUSD", s_spread, s_slip, 5000.0, stellen=3), konto)


GOLD, SILBER = 4000.0, 50.0


def paarreihe(n, seed=1, phi=0.9, rauschen=0.0004, start=None):
    """Silber als Zufallspfad, Gold = 0,6 · Silber + zurücklaufender Abstand."""
    zufall = random.Random(seed)
    t = start or datetime(2026, 3, 2, tzinfo=UTC)
    s = math.log(48.0)
    abstand = 0.0
    gold, silber = [], []
    for _ in range(n):
        s += zufall.gauss(0, 0.0012)
        abstand = phi * abstand + zufall.gauss(0, rauschen)
        g = math.exp(math.log(4000.0) + 0.6 * (s - math.log(48.0)) + abstand)
        gold.append(Candle(t, g, g, g, g))
        silber.append(Candle(t, math.exp(s), math.exp(s), math.exp(s), math.exp(s)))
        t += timedelta(minutes=5)
    return gold, silber


# ---- Uhrzeiten --------------------------------------------------------------
class Uhrzeiten(unittest.TestCase):
    def test_winter_und_sommer(self):
        winter = datetime(2026, 1, 15, 12, tzinfo=UTC)
        sommer = datetime(2026, 7, 15, 12, tzinfo=UTC)
        self.assertEqual(berlin(winter).hour, 13)
        self.assertEqual(berlin(sommer).hour, 14)
        self.assertEqual(new_york(winter).hour, 7)
        self.assertEqual(new_york(sommer).hour, 8)

    def test_umstellung_europa(self):
        def h(*a):
            return berlin(datetime(*a, tzinfo=UTC)).utcoffset().total_seconds() / 3600
        self.assertEqual(h(2026, 3, 29, 0, 59), 1)
        self.assertEqual(h(2026, 3, 29, 1, 0), 2)
        self.assertEqual(h(2026, 10, 25, 0, 59), 2)
        self.assertEqual(h(2026, 10, 25, 1, 0), 1)

    def test_umstellung_usa(self):
        def h(*a):
            return new_york(datetime(*a, tzinfo=UTC)).utcoffset().total_seconds() / 3600
        self.assertEqual(h(2026, 3, 8, 6, 59), -5)
        self.assertEqual(h(2026, 3, 8, 7, 0), -4)
        self.assertEqual(h(2026, 11, 1, 5, 59), -4)
        self.assertEqual(h(2026, 11, 1, 6, 0), -5)

    def test_gleich_wie_zoneinfo(self):
        try:
            from zoneinfo import ZoneInfo
            be, ny = ZoneInfo("Europe/Berlin"), ZoneInfo("America/New_York")
        except Exception:                    # pragma: no cover - ohne tzdata
            self.skipTest("keine Zeitzonen-Datenbank auf diesem Rechner")
        t = datetime(2024, 1, 1, tzinfo=UTC)
        while t < datetime(2028, 1, 1, tzinfo=UTC):
            self.assertEqual(berlin(t).utcoffset(), t.astimezone(be).utcoffset(), t)
            self.assertEqual(new_york(t).utcoffset(), t.astimezone(ny).utcoffset(), t)
            t += timedelta(hours=1)


# ---- Rechnen ----------------------------------------------------------------
class Rechnen(unittest.TestCase):
    def test_laufend_gleich_wie_direkt(self):
        r = Regeln(beta_kerzen=60, z_kerzen=30, hw_kerzen=60)
        p = PaarSignale(r)
        gold, silber = paarreihe(300, seed=5, phi=0.8)
        for a, b in zip(gold, silber):
            w = p.lernen(a.close, b.close)
        G = [math.log(c.close) for c in gold]
        S = [math.log(c.close) for c in silber]
        gb, sb = G[-60:], S[-60:]
        mg, ms = statistics.fmean(gb), statistics.fmean(sb)
        beta = (sum((a - mg) * (b - ms) for a, b in zip(gb, sb))
                / sum((b - ms) ** 2 for b in sb))
        spz = [a - beta * b for a, b in zip(G[-30:], S[-30:])]
        z = (spz[-1] - statistics.fmean(spz)) / statistics.pstdev(spz)
        sph = [a - beta * b for a, b in zip(G[-61:], S[-61:])]
        x, y = sph[:-1], sph[1:]
        mx, my = statistics.fmean(x), statistics.fmean(y)
        phi = (sum((a - mx) * (b - my) for a, b in zip(x, y))
               / sum((a - mx) ** 2 for a in x))
        self.assertAlmostEqual(w.beta, beta, places=7)
        self.assertAlmostEqual(w.z, z, places=6)
        self.assertAlmostEqual(w.sigma, statistics.pstdev(spz), places=9)
        self.assertAlmostEqual(w.halbwertszeit_min, -math.log(2) / math.log(phi) * 5, places=5)

    def test_halbwertszeit_trifft_ungefaehr(self):
        r = Regeln(beta_kerzen=3000, z_kerzen=100, hw_kerzen=3000)
        p = PaarSignale(r)
        gold, silber = paarreihe(3100, seed=2, phi=0.8)
        for a, b in zip(gold, silber):
            w = p.lernen(a.close, b.close)
        erwartet = -math.log(2) / math.log(0.8) * 5           # gut 15 Minuten
        self.assertLess(abs(w.halbwertszeit_min - erwartet) / erwartet, 0.25)
        self.assertAlmostEqual(w.beta, 0.6, delta=0.05)

    def test_fenster_rechnet_regelmaessig_neu(self):
        f = _Fenster(2, 10)
        f.NEU_RECHNEN = 7
        zufall = random.Random(4)
        werte = [(zufall.random(), zufall.random()) for _ in range(50)]
        for v in werte:
            f.dazu(v)
        x = [a for a, _ in werte[-10:]]
        y = [b for _, b in werte[-10:]]
        mx, my = statistics.fmean(x), statistics.fmean(y)
        cov = statistics.fmean((a - mx) * (b - my) for a, b in zip(x, y))
        self.assertAlmostEqual(f.cov(0, 1), cov, places=12)
        self.assertAlmostEqual(f.cov(1, 0), cov, places=12)

    def test_zu_wenig_kerzen(self):
        p = PaarSignale()
        self.assertIsNone(p.lernen(GOLD, SILBER))
        self.assertIn("zu wenig", p.stand_text())

    def test_kurs_null_geht_nicht(self):
        with self.assertRaises(ValueError):
            PaarSignale().lernen(0.0, SILBER)

    def test_regeln_werden_geprueft(self):
        with self.assertRaises(ValueError):
            Regeln(einstieg_z=4.0).pruefen()
        with self.assertRaises(ValueError):
            Regeln(risiko=0.2).pruefen()
        with self.assertRaises(ValueError):
            Regeln(start="18:00").pruefen()


# ---- Einstieg ---------------------------------------------------------------
class Einstieg(unittest.TestCase):
    def setUp(self):
        self.p = PaarSignale()

    def rein(self, w, wann=None, m=None):
        return self.p.entscheiden(w, GOLD, SILBER, wann or montag(10), m or markt())

    def test_z_positiv_heisst_gold_verkaufen(self):
        raus = self.rein(W(2.2))
        self.assertEqual([m.art for m in raus], ["einstieg"])
        self.assertIn("Gold VERKAUFEN · Silber KAUFEN", raus[0].text)
        o = self.p.offen
        self.assertEqual(o.richtung, -1)
        self.assertAlmostEqual(o.risiko_usd, 50.0)
        self.assertAlmostEqual(o.gold_usd, 50.0 / (1.5 * 0.002))
        self.assertAlmostEqual(o.silber_usd, 0.6 * o.gold_usd)
        self.assertEqual(o.gold_lot, 0.04)            # 16.667 $ / (4000 $ · 100 oz)
        self.assertEqual(o.silber_lot, 0.04)          # 10.000 $ / (50 $ · 5000 oz)
        self.assertIn("Stop +3,50", raus[0].text)
        self.assertIn("Spätestens 12:00", raus[0].text)

    def test_z_negativ_heisst_gold_kaufen(self):
        raus = self.rein(W(-2.4))
        self.assertIn("Gold KAUFEN · Silber VERKAUFEN", raus[0].text)
        self.assertEqual(self.p.offen.richtung, 1)
        self.assertIn("Stop -3,50", raus[0].text)

    def test_unter_zwei_kein_signal(self):
        self.assertEqual(self.rein(W(1.95)), [])
        self.assertIn("kein Signal", self.p.grund)

    def test_nur_im_handelsfenster(self):
        self.assertEqual(self.rein(W(2.2), montag(8, 59)), [])
        self.assertIn("Handelszeit", self.p.grund)
        self.assertEqual(self.rein(W(2.2), montag(17, 0)), [])
        self.assertEqual(len(self.rein(W(2.2), montag(16, 55))), 1)

    def test_nicht_am_wochenende(self):
        self.assertEqual(self.rein(W(2.2), ortszeit(2026, 1, 17, 10)), [])
        self.assertEqual(self.p.grund, "Wochenende")

    def test_pause_vor_us_daten(self):
        self.assertEqual(self.rein(W(2.2), montag(14, 10)), [])   # 08:10 New York
        self.assertIn("US-Daten", self.p.grund)
        self.assertEqual(len(self.rein(W(2.2), montag(15, 0))), 1)

    def test_pause_wandert_wenn_usa_frueher_umstellen(self):
        # 16.03.2026: USA schon Sommerzeit, Europa noch nicht.
        self.assertEqual(self.rein(W(2.2), ortszeit(2026, 3, 16, 13, 10)), [])
        self.assertIn("US-Daten", self.p.grund)
        self.assertEqual(len(self.rein(W(2.2), ortszeit(2026, 3, 16, 14, 10))), 1)

    def test_zu_traege(self):
        self.assertEqual(self.rein(W(2.2, hw=90)), [])
        self.assertIn("Halbwertszeit 90 min", self.p.grund)
        self.assertEqual(self.rein(W(2.2, hw=math.inf)), [])
        self.assertIn("unendlich", self.p.grund)

    def test_beta_muss_positiv_sein(self):
        self.assertEqual(self.rein(W(2.2, beta=-0.1)), [])
        self.assertIn("β", self.p.grund)

    def test_jenseits_des_stops(self):
        self.assertEqual(self.rein(W(3.6)), [])
        self.assertIn("jenseits", self.p.grund)

    def test_kosten_zu_hoch(self):
        self.assertEqual(self.rein(W(2.2), m=markt(s_spread=0.20)), [])
        self.assertIn("Kosten", self.p.grund)

    def test_ohne_kontostand_kein_signal(self):
        self.assertEqual(self.rein(W(2.2), m=markt(konto=0)), [])
        self.assertIn("Kontostand", self.p.grund)

    def test_hebel_wird_begrenzt(self):
        billig = markt(g_spread=0.01, s_spread=0.001, g_slip=0.0, s_slip=0.0)
        raus = self.rein(W(2.2, sigma=0.0003), m=billig)
        o = self.p.offen
        self.assertAlmostEqual(o.gold_usd + o.silber_usd, 50_000.0)
        self.assertLess(o.risiko_usd, 50.0)
        self.assertIn("Größe begrenzt", raus[0].text)

    def test_konto_zu_klein_fuer_mindestgroesse(self):
        raus = self.rein(W(2.2), m=markt(konto=300))
        self.assertIn("Mindestgröße", raus[0].text)


# ---- Ausstieg ---------------------------------------------------------------
class Ausstieg(unittest.TestCase):
    def setUp(self):
        self.p = PaarSignale()
        self.m = markt()

    def offen(self, z=2.2, wann=None):
        self.p.entscheiden(W(z), GOLD, SILBER, wann or montag(10), self.m)
        self.assertIsNotNone(self.p.offen)

    def weiter(self, w, wann, gold=GOLD, silber=SILBER):
        return self.p.entscheiden(w, gold, silber, wann, self.m)

    def test_ziel(self):
        self.offen()
        raus = self.weiter(W(-0.1), montag(10, 30))
        self.assertEqual(raus[0].art, "ausstieg")
        self.assertIn("Ziel erreicht", raus[0].text)
        self.assertIn("Gold KAUFEN 0,04 Lot · Silber VERKAUFEN 0,04 Lot", raus[0].text)
        self.assertIsNone(self.p.offen)
        self.assertEqual(self.p.stops_heute, 0)

    def test_ziel_von_unten(self):
        self.offen(z=-2.2)
        raus = self.weiter(W(0.05), montag(10, 30))
        self.assertIn("Ziel erreicht", raus[0].text)

    def test_stop(self):
        self.offen()
        raus = self.weiter(W(3.6), montag(10, 15))
        self.assertIn("Stop", raus[0].text)
        self.assertEqual(self.p.stops_heute, 1)

    def test_halten_solange_nichts_passiert(self):
        self.offen()
        self.assertEqual(self.weiter(W(1.5), montag(11, 55)), [])
        self.assertIsNotNone(self.p.offen)

    def test_zeitstop(self):
        self.offen()
        raus = self.weiter(W(1.5), montag(12, 0))
        self.assertIn("Zeitstop", raus[0].text)

    def test_vor_us_daten_raus(self):
        self.offen(wann=montag(13, 0))
        self.assertEqual(self.weiter(W(1.5), montag(14, 20)), [])
        raus = self.weiter(W(1.5), montag(14, 25))            # 08:25 New York
        self.assertIn("US-Daten", raus[0].text)

    def test_einstieg_nennt_den_frueheren_schluss_vor_us_daten(self):
        raus = self.p.entscheiden(W(2.2), GOLD, SILBER, montag(13, 0), self.m)
        self.assertIn("Spätestens 14:25", raus[0].text)

    def test_tagesschluss_mit_bilanz(self):
        self.offen(wann=montag(16, 55))
        raus = self.weiter(W(1.5), montag(17, 30))
        self.assertEqual([m.art for m in raus], ["ausstieg", "bilanz"])
        self.assertIn("Tagesschluss 17:30", raus[0].text)
        self.assertIn("1 Trade(s)", raus[1].text)

    def test_ergebnis_wird_geschaetzt(self):
        self.offen()                                    # Gold verkauft, Silber gekauft
        o = self.p.offen
        raus = self.weiter(W(-0.1), montag(10, 30), gold=GOLD * 0.997)
        erwartet = o.gold_usd * 0.003 - o.kosten_usd
        self.assertAlmostEqual(self.p.alle[-1].ergebnis_usd, erwartet, places=6)
        self.assertAlmostEqual(self.p.alle[-1].r, erwartet / 50.0, places=6)
        self.assertIn("Ergebnis ≈ +", raus[0].text)

    def test_ohne_werte_nur_zeitregeln(self):
        self.offen()
        self.assertEqual(self.weiter(None, montag(10, 30)), [])
        raus = self.weiter(None, montag(12, 0))
        self.assertIn("Zeitstop", raus[0].text)


# ---- Tageslimits und Bilanz -----------------------------------------------------
class Tageslimits(unittest.TestCase):
    def setUp(self):
        self.p = PaarSignale()
        self.m = markt()

    def schritt(self, w, wann):
        return self.p.entscheiden(w, GOLD, SILBER, wann, self.m)

    def test_hoechstens_vier_trades(self):
        t = montag(9, 0)
        for _ in range(4):
            self.assertEqual(self.schritt(W(2.2), t)[0].art, "einstieg")
            t += timedelta(minutes=5)
            self.assertEqual(self.schritt(W(-0.1), t)[0].art, "ausstieg")
            t += timedelta(minutes=5)
        self.assertEqual(self.schritt(W(2.2), t), [])
        self.assertIn("4 Trades", self.p.grund)

    def test_nach_zwei_stops_schluss(self):
        t = montag(9, 0)
        for i in range(2):
            self.schritt(W(2.2), t)
            t += timedelta(minutes=5)
            raus = self.schritt(W(3.7), t)
            t += timedelta(minutes=5)
        self.assertIn("letzte Stop", raus[0].text)
        self.assertEqual(self.schritt(W(2.2), t), [])
        self.assertIn("2 Stops", self.p.grund)

    def test_neuer_tag_setzt_zurueck(self):
        t = montag(9, 0)
        for _ in range(2):
            self.schritt(W(2.2), t)
            t += timedelta(minutes=5)
            self.schritt(W(3.7), t)
            t += timedelta(minutes=5)
        raus = self.schritt(W(2.2), ortszeit(2026, 1, 13, 10))
        self.assertEqual(raus[0].art, "einstieg")
        self.assertEqual(self.p.stops_heute, 0)

    def test_neuer_tag_schliesst_altes_paar(self):
        self.schritt(W(2.2), montag(10))
        raus = self.schritt(W(1.0), ortszeit(2026, 1, 13, 8, 0))
        self.assertIn("Neuer Tag", raus[0].text)
        self.assertIsNone(self.p.offen)

    def test_bilanz_genau_einmal(self):
        self.schritt(W(0.5), montag(10))
        raus = self.schritt(W(0.5), montag(17, 30))
        self.assertEqual(raus[0].art, "bilanz")
        self.assertIn("Heute kein Signal", raus[0].text)
        self.assertEqual(self.schritt(W(0.5), montag(17, 35)), [])

    def test_keine_bilanz_wenn_der_bot_erst_abends_startet(self):
        self.assertEqual(self.schritt(W(0.5), montag(19, 0)), [])


# ---- Speichern --------------------------------------------------------------
class Speichern(unittest.TestCase):
    def test_offenes_paar_ueberlebt_den_neustart(self):
        with tempfile.TemporaryDirectory() as d:
            datei = Path(d) / "paar.json"
            p = PaarSignale(zustand_datei=datei)
            p.entscheiden(W(2.2), GOLD, SILBER, montag(10), markt())
            neu = PaarSignale(zustand_datei=datei)
            self.assertEqual(neu.offen, p.offen)
            self.assertEqual(neu.trades_heute, 1)
            raus = neu.entscheiden(W(-0.2), GOLD, SILBER, montag(10, 20), markt())
            self.assertIn("SCHLIESSEN", raus[0].text)

    def test_kaputte_datei_wird_gemeldet(self):
        with tempfile.TemporaryDirectory() as d:
            datei = Path(d) / "paar.json"
            datei.write_text("{kaputt", encoding="utf-8")
            with self.assertRaises(ValueError):
                PaarSignale(zustand_datei=datei)


# ---- Rückblick ----------------------------------------------------------------
class Rueckblick(unittest.TestCase):
    def test_rechnet_und_berichtet(self):
        gold, silber = paarreihe(12 * 24 * 40, seed=3, phi=0.93)
        bericht = rueckblick(gold, silber, markt())
        text = bericht.text()
        self.assertIn("Rückblick Gold gegen Silber", text)
        self.assertGreater(len(bericht.abschluesse), 0)
        self.assertIn("Kein Versprechen auf Gewinn", text)
        # Gleiche Daten, gleiches Ergebnis.
        noch_mal = rueckblick(gold, silber, markt())
        self.assertEqual([a.r for a in noch_mal.abschluesse],
                         [a.r for a in bericht.abschluesse])

    def test_minutenkerzen_werden_zusammengefasst(self):
        t = datetime(2026, 3, 2, tzinfo=UTC)
        roh = [Candle(t + timedelta(minutes=i), 10 + i, 10 + i, 10 + i, 10 + i)
               for i in range(20)]
        fuenf = auf_5_minuten(roh)
        self.assertEqual(len(fuenf), 4)
        self.assertEqual(fuenf[0].close, 14)

    def test_falscher_abstand(self):
        t = datetime(2026, 3, 2, tzinfo=UTC)
        roh = [Candle(t + timedelta(minutes=15 * i), 1, 1, 1, 1) for i in range(10)]
        with self.assertRaises(ValueError):
            auf_5_minuten(roh)

    def test_zu_wenig_gemeinsame_kerzen(self):
        gold, silber = paarreihe(300)
        with self.assertRaises(ValueError):
            rueckblick(gold, silber, markt())


# ---- Betrieb --------------------------------------------------------------------
class FakeQuelle:
    def __init__(self, n=700, seed=1):
        gold, silber = paarreihe(n, seed=seed)
        self.reihen = {
            "XAUUSD": [(int(c.ts.timestamp()), c.close) for c in gold],
            "XAGUSD": [(int(c.ts.timestamp()), c.close) for c in silber],
        }
        self.m = markt()

    def kerzen(self, symbol, anzahl):
        return self.reihen[symbol][-anzahl:]

    def markt(self):
        return self.m

    def beschreibung(self):
        return "Testdaten"

    def neue_kerze(self, schritte=1):
        for _ in range(schritte):
            for symbol, faktor in (("XAUUSD", 1.0001), ("XAGUSD", 1.0)):
                t, kurs = self.reihen[symbol][-1]
                self.reihen[symbol].append((t + 300, kurs * faktor))


class Uhr:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


class Dienst(unittest.TestCase):
    def setUp(self):
        self.quelle = FakeQuelle()
        self.gesendet = []
        self.ausgabe = []
        self.uhr = Uhr(montag(10))
        self.signale = PaarSignale()
        self.dienst = PaarDienst(PaarSettings(), self.quelle, self.gesendet.append,
                                 self.signale, uhr=self.uhr, ausgabe=self.ausgabe.append)

    def test_start_meldet_sich_und_laedt_kerzen(self):
        self.dienst.start()
        self.assertIn("Paar-Bot läuft", self.gesendet[0])
        self.assertIn("Testdaten", self.gesendet[0])
        self.assertEqual(self.signale.kerzen, self.signale.r.kerzen_noetig + 100)
        self.assertIsNotNone(self.signale.werte)

    def test_ohne_neue_kerze_passiert_nichts(self):
        self.dienst.start()
        vorher = self.signale.kerzen
        self.assertEqual(self.dienst.runde(), [])
        self.assertEqual(self.signale.kerzen, vorher)

    def test_neue_kerze_wird_entschieden(self):
        self.dienst.start()
        aufrufe = []
        echt = self.signale.entscheiden
        self.signale.entscheiden = lambda *a: aufrufe.append(a) or echt(*a)
        self.quelle.neue_kerze(3)
        self.uhr.t += timedelta(minutes=15)
        vorher = self.signale.kerzen
        self.dienst.runde()
        self.assertEqual(self.signale.kerzen, vorher + 3)
        self.assertEqual(len(aufrufe), 1)            # nur die jüngste entscheidet
        self.assertEqual(aufrufe[0][3], self.uhr.t)  # mit der Uhr des Rechners

    def test_luecke_laedt_neu(self):
        self.dienst.start()
        self.quelle.neue_kerze(40)
        self.dienst.runde()
        self.assertTrue(any("Lücke" in z for z in self.ausgabe))
        self.assertEqual(self.signale.kerzen, self.signale.r.kerzen_noetig + 100)

    def test_nur_gemeinsame_kerzen(self):
        self.dienst.start()
        t, kurs = self.quelle.reihen["XAUUSD"][-1]
        self.quelle.reihen["XAUUSD"].append((t + 300, kurs))     # Silber fehlt noch
        vorher = self.signale.kerzen
        self.dienst.runde()
        self.assertEqual(self.signale.kerzen, vorher)
        t2, kurs2 = self.quelle.reihen["XAGUSD"][-1]
        self.quelle.reihen["XAGUSD"].append((t2 + 300, kurs2))
        self.dienst.runde()
        self.assertEqual(self.signale.kerzen, vorher + 1)

    def test_meldungen_gehen_raus(self):
        self.dienst.start()
        self.signale.entscheiden = lambda *a: [
            __import__("bengx_bot.paar", fromlist=["Meldung"]).Meldung("einstieg", "SIGNAL")]
        self.quelle.neue_kerze()
        self.dienst.runde()
        self.assertEqual(self.gesendet[-1], "SIGNAL")

    def test_warnung_wenn_keine_kurse_kommen(self):
        self.dienst.start()
        self.uhr.t += timedelta(minutes=20)
        self.dienst.runde()
        self.dienst.runde()
        warnungen = [g for g in self.gesendet if "keine neuen Kurse" in g]
        self.assertEqual(len(warnungen), 1)

    def test_nachrichten_warten_bei_netzfehler(self):
        kaputt = {"an": True}
        angekommen = []

        def senden(text):
            if kaputt["an"]:
                raise ConnectionError("weg")
            angekommen.append(text)
        dienst = PaarDienst(PaarSettings(), self.quelle, senden, self.signale,
                            uhr=self.uhr, ausgabe=self.ausgabe.append)
        dienst.start()
        self.assertEqual(len(dienst.warteschlange), 1)
        kaputt["an"] = False
        dienst.runde()
        self.assertEqual(dienst.warteschlange, [])
        self.assertIn("Paar-Bot läuft", angekommen[0])


# ---- MetaTrader -------------------------------------------------------------------
class FakeMT5Paket:
    TIMEFRAME_M5 = 5

    def __init__(self, waehrung="USD", ask=4000.30, bid=4000.00):
        self.symbole = {"XAUUSD", "XAGUSD", "EURUSD"}
        self.abrufe = []
        self.waehrung = waehrung
        self.ask, self.bid = ask, bid

    def symbol_select(self, symbol, an):
        return symbol in self.symbole

    def copy_rates_from_pos(self, symbol, rahmen, start, anzahl):
        self.abrufe.append((symbol, rahmen, start, anzahl))
        return [{"time": 1000 + 300 * i, "close": 10.0 + i} for i in range(anzahl)]

    def symbol_info(self, symbol):
        return SimpleNamespace(ask=self.ask, bid=self.bid, spread=25, point=0.01,
                               trade_contract_size=100.0, volume_step=0.01,
                               volume_min=0.01, digits=2)

    def account_info(self):
        return SimpleNamespace(equity=10_000.0, balance=9_000.0, currency=self.waehrung)

    def symbol_info_tick(self, symbol):
        return SimpleNamespace(bid=1.10) if symbol == "EURUSD" else None

    def last_error(self):
        return (1, "Test")


class MetaTrader(unittest.TestCase):
    def test_unbekanntes_symbol(self):
        with self.assertRaises(RuntimeError) as fehler:
            MT5Kurse(PaarSettings(gold="GOLD#"), mt5=FakeMT5Paket())
        self.assertIn("PAAR_GOLD", str(fehler.exception))

    def test_nur_fertige_kerzen(self):
        paket = FakeMT5Paket()
        kerzen = MT5Kurse(PaarSettings(), mt5=paket).kerzen("XAUUSD", 3)
        self.assertEqual(paket.abrufe[-1], ("XAUUSD", 5, 1, 3))
        self.assertEqual(kerzen[0], (1000, 10.0))

    def test_markt_mit_echten_werten(self):
        m = MT5Kurse(PaarSettings(), mt5=FakeMT5Paket()).markt()
        self.assertAlmostEqual(m.gold.spread, 0.30)
        self.assertEqual(m.gold.kontrakt, 100.0)
        self.assertEqual(m.konto_usd, 10_000.0)

    def test_spread_aus_punkten_ohne_kurs(self):
        m = MT5Kurse(PaarSettings(), mt5=FakeMT5Paket(ask=0, bid=0)).markt()
        self.assertAlmostEqual(m.gold.spread, 0.25)

    def test_euro_konto_wird_umgerechnet(self):
        m = MT5Kurse(PaarSettings(), mt5=FakeMT5Paket(waehrung="EUR")).markt()
        self.assertAlmostEqual(m.konto_usd, 11_000.0)

    def test_konto_aus_env_geht_vor(self):
        m = MT5Kurse(PaarSettings(konto_usd=2500), mt5=FakeMT5Paket()).markt()
        self.assertEqual(m.konto_usd, 2500)


# ---- Einstellungen, Telegram, Kommandozeile ------------------------------------------
class Einstellungen(unittest.TestCase):
    def test_standard(self):
        s = PaarSettings.from_env({})
        self.assertEqual((s.gold, s.silber), ("XAUUSD", "XAGUSD"))
        self.assertAlmostEqual(s.regeln().risiko, 0.005)

    def test_komma_und_namen(self):
        s = PaarSettings.from_env({"PAAR_GOLD": "XAUUSD.r", "PAAR_RISIKO": "0,25",
                                   "PAAR_KONTO": "5000"})
        self.assertEqual(s.gold, "XAUUSD.r")
        self.assertAlmostEqual(s.risiko_prozent, 0.25)
        self.assertEqual(s.konto_usd, 5000)

    def test_unsinn_wird_abgelehnt(self):
        for env in ({"PAAR_RISIKO": "10"}, {"PAAR_INTERVALL": "1"},
                    {"PAAR_KONTO": "abc"}):
            with self.assertRaises(ValueError):
                PaarSettings.from_env(env)

    def test_telegram_sender(self):
        netz = FakeTransport()
        telegram_sender("42", netz)("Hallo")
        self.assertEqual(netz.sent[0]["chat_id"], "42")
        self.assertEqual(netz.sent[0]["text"], "Hallo")


class Kommandozeile(unittest.TestCase):
    def test_befehl_ist_da(self):
        args = build_parser().parse_args(["paar", "--probe"])
        self.assertTrue(args.probe)

    def test_rueckblick_ueber_csv(self):
        gold, silber = paarreihe(12 * 24 * 20, seed=3, phi=0.93)
        with tempfile.TemporaryDirectory() as d:
            write_csv(Path(d) / "g.csv", gold)
            write_csv(Path(d) / "s.csv", silber)
            raus, fehler = io.StringIO(), io.StringIO()
            with redirect_stdout(raus), redirect_stderr(fehler):
                code = main(["paar", "--env", str(Path(d) / "keine.env"),
                             "--gold-csv", str(Path(d) / "g.csv"),
                             "--silber-csv", str(Path(d) / "s.csv")])
        self.assertEqual(code, 0)
        self.assertIn("Rückblick Gold gegen Silber", raus.getvalue())

    def test_ohne_token_abbruch(self):
        with tempfile.TemporaryDirectory() as d:
            fehler = io.StringIO()
            with redirect_stderr(fehler), redirect_stdout(io.StringIO()):
                import os
                alt = {k: os.environ.pop(k) for k in ("TELEGRAM_TOKEN", "TELEGRAM_CHAT_ID")
                       if k in os.environ}
                try:
                    code = main(["paar", "--env", str(Path(d) / "keine.env")])
                finally:
                    os.environ.update(alt)
        self.assertEqual(code, 1)
        self.assertIn("TELEGRAM_TOKEN", fehler.getvalue())


if __name__ == "__main__":
    unittest.main()
