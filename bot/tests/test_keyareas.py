"""Key Areas aus künstlichen 15-min-Kerzen, deren Zonen von Hand stimmen."""

from __future__ import annotations

import unittest
from dataclasses import replace
from datetime import timedelta
from unittest import mock

from tests.helpers import START, candle
from bengx_bot.config import PremarketConfig
from bengx_bot.keyareas import _vereinen, _verfeinern, _Zone, key_areas
from bengx_bot.model import Side

CFG = PremarketConfig()


class Reihe:
    """Hängt 15-min-Kerzen aneinander; Start auf einer vollen Stunde."""

    def __init__(self, kurs: float = 100.0) -> None:
        self.kerzen = []
        self.kurs = kurs

    def dazu(self, close: float, spanne: float) -> "Reihe":
        ts = START + timedelta(minutes=15 * len(self.kerzen))
        o = self.kurs
        self.kerzen.append(candle(ts, o, max(o, close, self.kurs + spanne / 2),
                                  min(o, close, self.kurs - spanne / 2), close))
        self.kurs = close
        return self

    def ruhe(self, stunden: float, spanne: float = 1.0) -> "Reihe":
        for _ in range(int(stunden * 4)):
            self.dazu(self.kurs, spanne)
        return self

    def lauf(self, weg: float, kerzen: int = 4) -> "Reihe":
        for _ in range(kerzen):
            self.dazu(self.kurs + weg / kerzen, 0.0)
        return self

    def areas(self, level=None, cfg=CFG):
        return key_areas(self.kerzen, level or {}, self.kurs, cfg)


def demand(schub: float = 5.0) -> Reihe:
    """20 h normal, 1 h enge Basis 99,8 bis 100,2, dann der Schub."""
    return Reihe().ruhe(20).ruhe(1, 0.4).lauf(schub).ruhe(3)


class KeyAreas(unittest.TestCase):
    def test_demand_aus_beiden_zeitrahmen_wird_eine(self):
        areas = demand().areas()
        self.assertEqual(len(areas), 1)
        a = areas[0]
        self.assertEqual((a.art, a.zeitrahmen, a.tests), ("demand", ("30m", "1h"), 0))
        self.assertAlmostEqual(a.unten, 99.8)
        self.assertAlmostEqual(a.oben, 100.2)
        self.assertEqual(a.seit, START + timedelta(hours=20))
        self.assertEqual(a.punkte, 5.0)         # 3 Zeitrahmen + 2 unberührt

    def test_supply_gespiegelt(self):
        a, = demand(-5.0).areas()
        self.assertEqual((a.art, a.zeitrahmen), ("supply", ("30m", "1h")))
        self.assertAlmostEqual(a.unten, 99.8)
        self.assertAlmostEqual(a.oben, 100.2)

    def test_ein_zeitrahmen_allein(self):
        a, = demand().areas(cfg=replace(CFG, zone_timeframes=[60]))
        self.assertEqual((a.zeitrahmen, a.punkte), (("1h",), 4.0))
        a, = demand().areas(cfg=replace(CFG, zone_timeframes=[30]))
        self.assertEqual((a.zeitrahmen, a.punkte), (("30m",), 3.0))

    def test_gebrochen_faellt_weg_auch_wenn_der_kurs_zurueckkommt(self):
        r = demand().lauf(-8.0).ruhe(1).lauf(8.0).ruhe(2)
        self.assertFalse([a for a in r.areas() if a.unten < 100 < a.oben])

    def test_docht_bricht_nicht_zaehlt_aber_als_test(self):
        r = demand()
        ts = START + timedelta(minutes=15 * len(r.kerzen))
        r.kerzen.append(candle(ts, r.kurs, r.kurs, 99.0, r.kurs))
        r.ruhe(1.75)
        a = next(a for a in r.areas() if a.unten < 100 < a.oben)
        self.assertEqual(a.tests, 1)

    def test_verweilen_ist_ein_test_rueckkehr_ein_zweiter(self):
        weg = demand().lauf(-4.9).ruhe(2, 0.2)
        a = next(a for a in weg.areas() if a.unten < 100 < a.oben)
        self.assertEqual(a.tests, 1)
        weg.lauf(4.0).lauf(-4.0).ruhe(1, 0.2)
        a = next(a for a in weg.areas() if a.unten < 100 < a.oben)
        self.assertEqual(a.tests, 2)

    def test_treffer_mit_toleranz(self):
        r = demand()
        # ATR 1 h liegt hier über 1, die Toleranz also über 0,25 und unter 1.
        a, = r.areas({"VAH gestern": 100.4, "POC Woche": 100.0, "VAL fern": 101.5})
        self.assertEqual(a.treffer, ("POC Woche", "VAH gestern"))
        self.assertEqual(a.punkte, 8.0)
        eng, = r.areas({"VAH gestern": 100.4}, replace(CFG, zone_tolerance_atr=0.0))
        self.assertEqual(eng.treffer, ())

    def test_levelpunkte_sind_gedeckelt(self):
        a, = demand().areas({f"POC {i}": 100.0 for i in range(9)})
        self.assertEqual((len(a.treffer), a.punkte), (9, 11.0))

    def treppe(self) -> Reihe:
        r = demand()
        for _ in range(4):
            r.ruhe(1, 0.4).lauf(5.0).ruhe(3)
        return r

    def test_begrenzung_je_seite(self):
        r = self.treppe()
        self.assertEqual(len(r.areas()), 3)
        self.assertEqual(len(r.areas(cfg=replace(CFG, max_key_areas=1))), 1)

    def test_staerkste_zuerst_sonst_die_naehere(self):
        r = self.treppe()
        ohne = r.areas()
        self.assertEqual([a.unten for a in ohne],
                         sorted((a.unten for a in ohne), reverse=True))
        mit = r.areas({"POC gestern": 115.0})
        self.assertTrue(mit[0].unten < 115.0 < mit[0].oben)
        self.assertEqual([a.punkte for a in mit],
                         sorted((a.punkte for a in mit), reverse=True))

    def test_schub_zaehlt_erst_nach_dem_schluss_seiner_kerze(self):
        cfg = replace(CFG, zone_timeframes=[60])
        r = Reihe().ruhe(20).ruhe(1, 0.4).lauf(5.0, 4)
        self.assertEqual(len(r.areas(cfg=cfg)), 1)
        vorher = r.kerzen[:-1]
        self.assertEqual(key_areas(vorher, {}, vorher[-1].close, cfg), ())

    def test_zu_alte_zonen_fallen_weg(self):
        r = demand().ruhe(48)
        self.assertEqual(len(r.areas()), 1)
        self.assertEqual(r.areas(cfg=replace(CFG, zone_lookback_days=1)), ())

    def test_zu_ferne_zone_faellt_weg(self):
        self.assertEqual(demand().areas(cfg=replace(CFG, zone_max_distance_atr=1.0)), ())

    def hoch(self) -> Reihe:
        """1-h-Gegenkerze 97 bis 100, ihre letzte 15-min-Gegenkerze 97 bis 97,5."""
        r = Reihe().ruhe(10).lauf(0.8, 1).lauf(-0.8, 1).ruhe(9.5)    # Swing-Hoch zum Brechen
        for weg in (-1.5, -1.0, 0.0, -0.5):
            r.dazu(r.kurs + weg, 0.0)
        return r.lauf(8.0).ruhe(4)

    def test_zu_hohe_zone_wird_auf_die_letzte_gegenkerze_verfeinert(self):
        cfg = replace(CFG, zone_timeframes=[60])
        a, = self.hoch().areas(cfg=replace(cfg, zone_max_height_atr=9.0))
        self.assertEqual((a.unten, a.oben), (97.0, 100.0))
        a, = self.hoch().areas(cfg=replace(cfg, zone_max_height_atr=0.9))
        self.assertEqual((a.unten, a.oben), (97.0, 97.5))
        self.assertEqual(a.seit, START + timedelta(hours=20, minutes=45))
        # Keine Kerze klein genug: von unten her gekürzt, das Tief bleibt.
        a, = self.hoch().areas(cfg=replace(cfg, zone_max_height_atr=0.1))
        self.assertEqual(a.unten, 97.0)
        self.assertLess(a.oben, 97.5)

    def test_gebrochene_enge_zone_wird_durch_die_gekuerzte_ersetzt(self):
        z = _Zone(Side.LONG, 95.0, 100.0, START, START, frozenset((60,)))
        ts = START
        feine = [candle(ts, 99.0, 99.0, 98.0, 98.0), candle(ts, 98.0, 100.0, 95.0, 99.0)]
        heil = [candle(ts, 101.0, 101.0, 96.0, 98.5)]
        bruch = [candle(ts, 101.0, 101.0, 96.0, 97.0)]      # über 95, unter 98
        eng = _verfeinern(z, feine, heil, 1.0)
        self.assertEqual((eng.unten, eng.oben), (98.0, 99.0))
        # Die enge ist gebrochen, die hohe nicht: gekürzt ab ihrer Außenkante.
        kurz = _verfeinern(z, feine, bruch, 1.0)
        self.assertEqual((kurz.unten, kurz.oben), (95.0, 96.0))

    def test_ueberdeckung(self):
        def zone(unten, oben, minuten, std=0):
            t = START + timedelta(hours=std)
            return _Zone(Side.LONG, unten, oben, t, t, frozenset((minuten,)))
        a, b = zone(100, 104, 60), zone(102, 106, 30)
        eine, = _vereinen([a, b], 6.0, 0.5)
        self.assertEqual((eine.unten, eine.oben, eine.minuten), (100, 106, {30, 60}))
        # Zu hoch: die Grenzen der 1-h-Zone bleiben, beide Zeitrahmen zählen.
        eine, = _vereinen([a, b], 5.0, 0.5)
        self.assertEqual((eine.unten, eine.oben, eine.minuten), (100, 104, {30, 60}))
        # Gleicher Zeitrahmen oder wenig Deckung: darüber entscheiden die Punkte.
        self.assertEqual(len(_vereinen([a, zone(102, 106, 60, 1)], 5.0, 0.5)), 2)
        self.assertEqual(len(_vereinen([a, zone(103, 107, 30)], 9.0, 0.5)), 2)

    def test_von_teils_ueberlappenden_bleibt_nur_die_staerkere(self):
        alt = START
        schwach = _Zone(Side.LONG, 99.0, 99.9, alt, alt, frozenset((30,)))
        stark = _Zone(Side.LONG, 99.8, 100.2, alt, alt, frozenset((30, 60)))
        with mock.patch("bengx_bot.keyareas._vereinen", return_value=[schwach, stark]):
            a, = demand().areas()
        self.assertAlmostEqual(a.unten, 99.8)

    def test_leer_und_kurz(self):
        self.assertEqual(key_areas([], {}, 100.0, CFG), ())
        self.assertEqual(Reihe().ruhe(0.25).areas(), ())
        self.assertEqual(Reihe().ruhe(5).lauf(5.0).areas(), ())


if __name__ == "__main__":
    unittest.main()
