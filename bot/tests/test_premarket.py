"""Pre-Market-Bericht: Handelstage, Profile, Trend, Szenarien und Text."""

from __future__ import annotations

import sys
import types
import unittest
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from unittest import mock

from tests import helpers  # noqa: F401  (setzt den Suchpfad)

from bengx_bot import premarket as pre
from bengx_bot.config import PremarketConfig
from bengx_bot.model import Candle
from bengx_bot.sitzungen import zeitzone

NY = zeitzone("America/New_York")
UTC = timezone.utc
VIERTEL = timedelta(minutes=15)
CFG = PremarketConfig()


def ny(jahr, monat, tag, stunde, minute=0) -> datetime:
    return datetime(jahr, monat, tag, stunde, minute, tzinfo=NY).astimezone(UTC)


def markt(von: date, bis: date, kurs=None, ohne=(), kurz=()) -> list[Candle]:
    """Kerzen für alle Handelstage von..bis (einschließlich), 18:00 bis 17:00.

    `kurs(tag, k)` gibt die Mitte der k-ten Kerze; `ohne` sind freie Tage,
    `kurz` Feiertage mit Schluss um 13:00.
    """
    kurs = kurs or (lambda tag, k: 2000.0 + tag.toordinal() % 7 + (k % 8) * 0.5)
    out = []
    tag = von
    while tag <= bis:
        if tag.weekday() < 5 and tag not in ohne:
            vortag = tag - timedelta(days=1)
            ts = ny(vortag.year, vortag.month, vortag.day, 18)
            for k in range(76 if tag in kurz else 92):
                m = kurs(tag, k)
                out.append(Candle(ts + k * VIERTEL, m - 0.2, m + 1, m - 1, m + 0.2, 100.0))
        tag += timedelta(days=1)
    return out


def area(art="demand", unten=1990.0, oben=1992.0, treffer=(), tests=0) -> pre.KeyArea:
    return pre.KeyArea(art, unten, oben, datetime(2026, 7, 1, tzinfo=UTC), ("1h",),
                       tests, tuple(treffer), 1.0)


def bereich(poc: float, breite=5.0) -> pre.Bereich:
    p = pre.Profil(poc, poc + breite, poc - breite, (1.0,), poc, 0.5)
    t = datetime(2026, 7, 1, tzinfo=UTC)
    return pre.Bereich("X", t, t + VIERTEL, 1, poc + 9, poc - 9, p)


class MitPlatzhalter(unittest.TestCase):
    """`keyareas` wird ersetzt: hier zählt nur, was premarket daraus macht."""

    def setUp(self):
        self.areas = ()
        self.aufrufe = []
        modul = types.ModuleType("bengx_bot.keyareas")

        def key_areas(candles, level, kurs, cfg):
            self.aufrufe.append((list(candles), dict(level), kurs))
            return self.areas
        modul.key_areas = key_areas
        p = mock.patch.dict(sys.modules, {"bengx_bot.keyareas": modul})
        p.start()
        self.addCleanup(p.stop)

    def fehler(self, muster, *args):
        with self.assertRaisesRegex(pre.PremarketFehler, muster):
            pre.berechnen(*args)


class TestHandelstage(MitPlatzhalter):
    def test_sommerzeit(self):
        cs = markt(date(2026, 7, 1), date(2026, 7, 15))
        pm = pre.berechnen(cs, "london", ny(2026, 7, 15, 2, 30), CFG)
        self.assertEqual(pm.gestern.von, datetime(2026, 7, 13, 22, tzinfo=UTC))
        self.assertEqual(pm.gestern.bis, datetime(2026, 7, 14, 21, tzinfo=UTC))
        self.assertEqual(pm.asia.von, datetime(2026, 7, 14, 22, tzinfo=UTC))

    def test_winterzeit(self):
        cs = markt(date(2026, 1, 5), date(2026, 1, 21))
        pm = pre.berechnen(cs, "london", ny(2026, 1, 21, 2, 30), CFG)
        self.assertEqual(pm.gestern.von, datetime(2026, 1, 19, 23, tzinfo=UTC))
        self.assertEqual(pm.asia.von, datetime(2026, 1, 20, 23, tzinfo=UTC))

    def test_umstellung_in_new_york(self):
        # Am 8. März 2026 springt New York vor, Deutschland erst am 29.
        cs = markt(date(2026, 2, 23), date(2026, 3, 10))
        pm = pre.berechnen(cs, "newyork", ny(2026, 3, 10, 9), CFG)
        self.assertEqual(pm.vorgestern.von, datetime(2026, 3, 5, 23, tzinfo=UTC))
        self.assertEqual(pm.gestern.von, datetime(2026, 3, 8, 22, tzinfo=UTC))
        self.assertEqual(pm.gestern.kerzen, 92)
        self.assertIn("Stand 14:00 Uhr", pre.text(pm))

    def test_montag_nimmt_freitag_und_donnerstag(self):
        cs = markt(date(2026, 7, 1), date(2026, 7, 13))
        pm = pre.berechnen(cs, "newyork", ny(2026, 7, 13, 9), CFG)
        self.assertEqual(pm.gestern.von, ny(2026, 7, 9, 18))        # Freitag, 10.
        self.assertEqual(pm.vorgestern.von, ny(2026, 7, 8, 18))
        self.assertEqual(pm.woche.von, ny(2026, 7, 12, 18))
        self.assertEqual((pm.vorwoche.von, pm.vorwoche.bis),
                         (ny(2026, 7, 5, 18), ny(2026, 7, 10, 17)))
        # Die Woche ist hier dieselbe Nacht wie Asia und zählt nicht doppelt.
        level = self.aufrufe[0][1]
        self.assertNotIn("POC Woche", level)
        self.assertIn("VAH Vorwoche", level)

    def test_dienstag_kennt_die_woche(self):
        cs = markt(date(2026, 7, 1), date(2026, 7, 14))
        pre.berechnen(cs, "newyork", ny(2026, 7, 14, 9), CFG)
        self.assertIn("POC Woche", self.aufrufe[0][1])

    def test_freier_tag_faellt_weg_kurzer_zaehlt(self):
        cs = markt(date(2026, 7, 1), date(2026, 7, 16), ohne={date(2026, 7, 14)},
                   kurz={date(2026, 7, 15)})
        pm = pre.berechnen(cs, "newyork", ny(2026, 7, 16, 9), CFG)
        self.assertEqual(pm.gestern.von, ny(2026, 7, 14, 18))       # Mittwoch, verkürzt
        self.assertEqual(pm.vorgestern.von, ny(2026, 7, 12, 18))    # Montag

    def test_asia_laeuft_noch_oder_ist_fertig(self):
        cs = markt(date(2026, 7, 1), date(2026, 7, 15))
        frueh = pre.berechnen(cs, "london", ny(2026, 7, 14, 21), CFG)
        self.assertEqual((frueh.asia.kerzen, frueh.asia.bis),
                         (12, ny(2026, 7, 14, 21)))
        spaet = pre.berechnen(cs, "newyork", ny(2026, 7, 15, 9), CFG)
        self.assertEqual((spaet.asia.kerzen, spaet.asia.bis), (36, ny(2026, 7, 15, 3)))

    def test_asia_in_anderer_zeitzone(self):
        cs = markt(date(2026, 7, 1), date(2026, 7, 15))
        cfg = replace(CFG, asia="09:00-15:00 Asia/Tokyo")
        pm = pre.berechnen(cs, "newyork", ny(2026, 7, 15, 9), cfg)
        self.assertEqual(pm.asia.von, datetime(2026, 7, 15, 0, tzinfo=UTC))
        self.fehler("noch nicht begonnen", cs, "london", ny(2026, 7, 14, 19), cfg)


class TestRechnen(MitPlatzhalter):
    def test_kein_blick_in_die_zukunft(self):
        cs = markt(date(2026, 7, 1), date(2026, 7, 17),
                   lambda tag, k: 2000 + tag.day * 3 + (k * 7 % 13) + k * 0.1)
        for jetzt in (ny(2026, 7, 14, 2, 30), ny(2026, 7, 15, 9), ny(2026, 7, 15, 9, 7)):
            with self.subTest(jetzt=jetzt):
                bisher = [c for c in cs if c.ts + VIERTEL <= jetzt]
                mit = pre.berechnen(cs, "london", jetzt, CFG)
                self.assertEqual(mit, pre.berechnen(bisher, "london", jetzt, CFG))
                self.assertLessEqual(mit.stand, jetzt)
                self.assertEqual(self.aufrufe[-1], self.aufrufe[-2])

    def test_profil_passt_zum_volumen(self):
        cs = markt(date(2026, 7, 1), date(2026, 7, 15))
        pm = pre.berechnen(cs, "newyork", ny(2026, 7, 15, 9), CFG)
        p = pm.gestern.profil
        self.assertAlmostEqual(sum(p.stufen), 92 * 100.0)
        self.assertEqual(p.hoehe, CFG.price_step)
        staerkste = max(range(len(p.stufen)), key=p.stufen.__getitem__)
        self.assertAlmostEqual(p.stufen[staerkste],
                               p.stufen[round((p.poc - p.unten) / p.hoehe - 0.5)])
        self.assertTrue(p.unten <= p.val < p.poc < p.vah <= p.unten + len(p.stufen) * p.hoehe)
        self.assertEqual(pm.live.kerzen, CFG.live_bars)
        self.assertEqual(pm.live.bis, pm.stand)

    def test_konsolidierung_ueber_die_tagesgrenze(self):
        # Seitwärts von der Mitte des 13. bis zur Mitte des 14. Juli.
        def kurs(tag, k):
            n = (tag - date(2026, 7, 13)).days * 92 + k
            if n < 46:
                return 1900.0 + n * 2
            return 1992.0 + k % 2 * 0.5 if n < 138 else 1992.0 + (n - 137) * 2
        cs = markt(date(2026, 7, 1), date(2026, 7, 15), kurs)
        k = pre.berechnen(cs, "newyork", ny(2026, 7, 15, 9), CFG).konsolidierung
        self.assertLess(k.von, ny(2026, 7, 13, 18))
        self.assertGreater(k.bis, ny(2026, 7, 14, 4))
        self.assertAlmostEqual(k.profil.poc, 1992, delta=1.5)

    def test_konsolidierung_die_noch_laeuft_zaehlt(self):
        def kurs(tag, k):
            return 1990.0 + k % 2 * 0.5 if tag >= date(2026, 7, 14) else 1800.0 + k * 2
        cs = markt(date(2026, 7, 1), date(2026, 7, 15), kurs)
        k = pre.berechnen(cs, "newyork", ny(2026, 7, 15, 9), CFG).konsolidierung
        self.assertEqual(k.bis, ny(2026, 7, 14, 17))

    def test_ohne_konsolidierung(self):
        def kurs(tag, k):               # steigt stetig, ohne Sprung am Wochenende
            n = tag.toordinal() - date(2026, 7, 1).toordinal()
            return 1000.0 + (n - n // 7 * 2 - 2 * (n % 7 > 2)) * 184 + k * 2
        cs = markt(date(2026, 7, 1), date(2026, 7, 15), kurs)
        pm = pre.berechnen(cs, "newyork", ny(2026, 7, 15, 9), CFG)
        self.assertIsNone(pm.konsolidierung)
        self.assertNotIn("POC Konsolidierung", self.aufrufe[0][1])
        self.assertIn("Konsolidierung: keine", pre.text(pm))

    def test_angebrochene_vorwoche_fehlt(self):
        cs = markt(date(2026, 7, 8), date(2026, 7, 15))
        pm = pre.berechnen(cs, "newyork", ny(2026, 7, 15, 9), CFG)
        self.assertIsNone(pm.vorwoche)
        self.assertIn("Vorwoche: zu wenig Daten", pre.text(pm))


class TestFehler(MitPlatzhalter):
    def setUp(self):
        super().setUp()
        self.cs = markt(date(2026, 7, 1), date(2026, 7, 15))
        self.jetzt = ny(2026, 7, 15, 9)

    def test_unbekannte_sitzung(self):
        self.fehler("Unbekannte Sitzung", self.cs, "tokio", self.jetzt, CFG)

    def test_zu_wenig_historie(self):
        self.fehler("Zu wenig Historie", [], "london", self.jetzt, CFG)
        self.fehler("Zu wenig Historie", markt(date(2026, 7, 14), date(2026, 7, 15)),
                    "london", self.jetzt, CFG)

    def test_leere_asia(self):
        cs = [c for c in self.cs
              if not ny(2026, 7, 14, 18) <= c.ts < ny(2026, 7, 15, 3)]
        self.fehler("Asia-Session", cs, "newyork", self.jetzt, CFG)

    def test_kein_volumen(self):
        cs = [replace(c, volume=0.0) for c in self.cs]
        self.fehler("fehlt das Volumen", cs, "london", self.jetzt, CFG)

    def test_alte_kurse(self):
        self.fehler("zu alt.*Mi 15.07. 23:00", self.cs, "london",
                    ny(2026, 7, 15, 17, 46), CFG)
        pre.berechnen(self.cs, "london", ny(2026, 7, 15, 17, 45), CFG)

    def test_falscher_zeitrahmen(self):
        cs = [c for c in self.cs if c.ts.minute % 30 == 0]
        self.fehler("15-Minuten-Kerzen", cs, "london", self.jetzt, CFG)


class TestTrend(unittest.TestCase):
    def richtung(self, a, b, c, kurs=100.0):
        return pre.trend_aus(a, b, c, kurs)

    def test_richtungen(self):
        t = self.richtung(bereich(100), bereich(110), bereich(120), 130.0)
        self.assertEqual(t.richtung, "long")
        self.assertIn("passt dazu", t.gruende[-1])
        t = self.richtung(bereich(120), bereich(110), bereich(100), 130.0)
        self.assertEqual(t.richtung, "short")
        self.assertIn("spricht dagegen", t.gruende[-1])
        self.assertEqual(self.richtung(bereich(100), bereich(110), bereich(105)).richtung,
                         "neutral")

    def test_poc_und_value_area_uneins(self):
        c = bereich(120)
        c = replace(c, profil=replace(c.profil, vah=108.0, val=90.0))
        self.assertEqual(self.richtung(bereich(100), bereich(110), c).richtung, "neutral")


class TestSzenarien(unittest.TestCase):
    LEVEL = {"POC gestern": 1992.5, "VAH gestern": 2004.0, "VAL Asia": 1985.0}

    def test_long(self):
        s, = pre._szenarien([area(), area("supply", 2010, 2012)], self.LEVEL, "long", 0.5)
        # 1992,5 liegt praktisch an der Zone und taugt nicht als Ziel.
        self.assertEqual((s.seite, s.ziel, s.ungueltig), ("long", 2004.0, 1989.5))
        self.assertIn("VAH gestern 2.004,00", s.text)

    def test_neutral_beide_seiten(self):
        s = pre._szenarien([area(), area("supply", 2010, 2012)], self.LEVEL, "neutral", 0.5)
        self.assertEqual([x.seite for x in s], ["long", "short"])
        self.assertEqual((s[1].ziel, s[1].ungueltig), (2004.0, 2012.5))

    def test_ohne_level_kein_szenario(self):
        self.assertEqual(pre._szenarien([area("supply", 1980, 1982)], self.LEVEL,
                                        "short", 0.5), ())


class TestText(MitPlatzhalter):
    def test_nachricht(self):
        self.areas = (area(treffer=("POC gestern",)), area("supply", 2030.0, 2033.5, tests=2))
        cs = markt(date(2026, 7, 1), date(2026, 7, 15))
        t = pre.text(pre.berechnen(cs, "newyork", ny(2026, 7, 15, 9), CFG))
        self.assertTrue(t.startswith("Pre-Market New York · Mi 15.07."))
        for teil in ("Stand 15:00 Uhr", "TREND: ", "Gestern (Di 14.07.)", "WOFÜR WIR GUCKEN",
                     "Supply 2.030,00 bis 2.033,50 (1h, 2x getestet)", "mit POC gestern",
                     "🔴 Supply", "🟢 Demand", "kein Einstiegssignal",
                     "Asia (Mi 15.07. 00:00 bis 09:00)", "LEVEL (VAH / POC / VAL)",
                     "keine Anlageberatung"):
            self.assertIn(teil, t)
        self.assertLess(t.index("Supply 2.030"), t.index("Demand 1.990"))
        for zeichen in "*_`<>":
            self.assertNotIn(zeichen, t)

    def test_asia_bis_jetzt(self):
        cs = markt(date(2026, 7, 1), date(2026, 7, 15))
        pm = pre.berechnen(cs, "london", ny(2026, 7, 15, 2, 30), CFG)
        self.assertEqual(pm.asia.bis, pm.stand)
        self.assertIn("Asia (bis jetzt)", pre.text(pm))

    def test_immer_unter_der_grenze(self):
        treffer = [f"{a} {n}" for a in ("POC", "VAH", "VAL")
                   for n in ("gestern", "vorgestern", "Vorwoche", "Asia")]
        self.areas = tuple(area(a, 1990, 1992, treffer, 12)
                           for a in ("demand", "supply") * 10)
        cs = markt(date(2026, 7, 1), date(2026, 7, 15))
        pm = pre.berechnen(cs, "newyork", ny(2026, 7, 15, 9), CFG)
        szenarien = pre._szenarien(self.areas, {"VAH vorgestern": 9999.0, "VAL Vorwoche": 1.0},
                                   "neutral", 0.5)
        self.assertEqual(len(szenarien), 4)
        self.assertLess(len(pre.text(replace(pm, szenarien=szenarien))), 3500)

    def test_zahlen(self):
        self.assertEqual(pre._z(3590.27), "3.590,27")
        self.assertEqual(pre._z(1234567.5), "1.234.567,50")


if __name__ == "__main__":
    unittest.main()
