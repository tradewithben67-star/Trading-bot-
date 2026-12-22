import json
import os
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from tests.helpers import candle, rows_to_candles
from bengx_bot.backtest import run_backtest
from bengx_bot.bots import make_strategy
from bengx_bot.broker import PaperBroker
from bengx_bot.config import Config
from bengx_bot.data import load_csv, synthetic, write_csv
from bengx_bot.engine import TradeEngine
from bengx_bot.fibonacci import Bewegung, Zickzack, fib_level
from bengx_bot.konfluenz import Konfluenz, Treffer, datenluecken
from bengx_bot.model import Candle, ExitReason, Side
from bengx_bot.risk import RiskManager
from bengx_bot.runner import LiveGateError, Runner
from bengx_bot.sitzungen import Sitzung, sitzungsspanne, zeitzone
from bengx_bot.volumenprofil import Profil, seitwaertsphasen, volumenprofil
from bengx_bot.zonen import Zone, zonen_finden

UTC = timezone.utc
M15 = timedelta(minutes=15)


def cfg_konfluenz(**over) -> Config:
    cfg = Config()
    cfg.bot.name = "konfluenz"
    cfg.data.warmup_bars = 20
    for k, v in over.items():
        setattr(cfg.konfluenz, k, v)
    cfg.validate()
    return cfg


def pfad(start: datetime, punkte, docht: float = 1.5):
    """15-Minuten-Kerzen entlang von (Kerzenzahl, Zielkurs)-Stücken."""
    out, ts, kurs = [], start, punkte[0][1]
    for n, ziel in punkte[1:]:
        schritt = (ziel - kurs) / n
        for _ in range(n):
            o, c = kurs, kurs + schritt
            out.append(candle(ts, round(o, 2), round(max(o, c) + docht, 2),
                              round(min(o, c) - docht, 2), round(c, 2)))
            kurs, ts = c, ts + M15
    return out


def chart(nachlauf=((9, 3587.0), (12, 3600.0))):
    """Der Chart vom 22. Dezember, schematisch nachgebaut (Zeiten in UTC).

    Abverkauf bis zur ersten Seitwärtsphase, zweite Seitwärtsphase, Tief bei
    3567.58, Gegenbewegung bis 3621.66, Rücklauf an das 0,618 bei 3588.24.
    """
    pendel1 = [(4, 3608.5), (4, 3626.5)] * 6
    pendel2 = [(4, 3606.0), (4, 3587.0), (4, 3601.0), (4, 3587.0),
               (4, 3597.0), (4, 3587.0), (4, 3592.0)]
    return pfad(datetime(2026, 12, 21, 9, 0, tzinfo=UTC), [
        (0, 3690.0), (24, 3634.5), (3, 3612.0), *pendel1, (5, 3588.0),
        *pendel2, (5, 3569.08), (8, 3620.16), *nachlauf])


def signale(cfg, candles):
    return Konfluenz(cfg).prepare(candles).signals


class TestSitzungen(unittest.TestCase):
    def test_utc_bleibt_das_ganze_jahr_gleich(self):
        s = Sitzung.lesen("london", "07:00-16:00 UTC")
        for tag in (date(2026, 1, 15), date(2026, 7, 15)):
            self.assertEqual([t.hour for t in s.grenzen(tag)], [7, 16])

    def test_ortszeit_folgt_der_sommerzeit(self):
        s = Sitzung.lesen("london", "08:00-17:00 Europe/London")
        self.assertEqual(s.grenzen(date(2026, 1, 15))[0].hour, 8)
        self.assertEqual(s.grenzen(date(2026, 7, 15))[0].hour, 7)
        self.assertTrue(s.enthaelt(datetime(2026, 7, 15, 7, 0, tzinfo=UTC)))
        self.assertFalse(s.enthaelt(datetime(2026, 1, 15, 7, 0, tzinfo=UTC)))

    def test_tag_der_umstellung_ist_kuerzer(self):
        """29. März 2026: in London springt die Uhr von 01:00 auf 02:00."""
        von, bis = Sitzung.lesen("x", "00:00-08:00 Europe/London").grenzen(
            date(2026, 3, 29))
        self.assertEqual(bis - von, timedelta(hours=7))

    def test_ueber_mitternacht(self):
        s = Sitzung.lesen("nacht", "22:00-06:00 UTC")
        self.assertTrue(s.enthaelt(datetime(2026, 1, 5, 23, tzinfo=UTC)))
        self.assertTrue(s.enthaelt(datetime(2026, 1, 6, 5, tzinfo=UTC)))
        self.assertFalse(s.enthaelt(datetime(2026, 1, 6, 6, tzinfo=UTC)))
        von, bis = s.grenzen(date(2026, 1, 5))
        self.assertEqual((von.day, bis.day), (5, 6))

    def test_hoch_und_tief_mit_zeitpunkt(self):
        cs = rows_to_candles([(10, 99, 1, 10), (10, 12, 9, 11), (11, 15, 10, 14),
                              (14, 14, 5, 6), (6, 99, 1, 7)],
                             start=datetime(2026, 1, 5, 6, 0, tzinfo=UTC), minutes=60)
        sp = sitzungsspanne(cs, Sitzung.lesen("x", "07:00-10:00 UTC"),
                            date(2026, 1, 5))
        self.assertEqual((sp.high, sp.low), (15, 5))   # 99 und 1 liegen außerhalb
        self.assertLess(sp.high_ts, sp.low_ts)

    def test_leere_sitzung(self):
        s = Sitzung.lesen("x", "07:00-10:00 UTC")
        self.assertIsNone(sitzungsspanne([], s, date(2026, 1, 5)))

    def test_unlesbares_wird_abgelehnt(self):
        for text in ("7 bis 16", "07:00-07:00 UTC", "07:00-16:00 Mond/Krater"):
            with self.assertRaises(ValueError):
                Sitzung.lesen("x", text)


class TestFibonacci(unittest.TestCase):
    RATIOS = (0.5, 0.618, 0.786, 0.882)

    def test_aufwaerts_wie_auf_dem_chart(self):
        lv = fib_level(3567.58, 3621.66, self.RATIOS)
        for r, soll in zip(self.RATIOS, (3594.62, 3588.24, 3579.16, 3573.96)):
            self.assertAlmostEqual(lv[r], soll, delta=0.01)

    def test_abwaerts_wie_auf_dem_chart(self):
        # 3567.95 ist aus 1 = 3636.03 und 0,5 = 3601.99 zurückgerechnet.
        lv = fib_level(3636.03, 3567.95, self.RATIOS)
        for r, soll in zip(self.RATIOS, (3601.99, 3610.02, 3621.46, 3628.00)):
            self.assertAlmostEqual(lv[r], soll, delta=0.01)

    def test_flache_spanne_hat_keine_level(self):
        self.assertEqual(fib_level(2000.0, 2000.0, self.RATIOS), {})

    def test_zickzack_findet_bewegung_und_gegenbewegung(self):
        cs = pfad(datetime(2026, 1, 5, tzinfo=UTC),
                  [(0, 100.0), (10, 200.0), (5, 140.0), (3, 150.0)], docht=0.0)
        z = Zickzack(cs, [1.0] * len(cs), min_atr=30.0)
        for i in range(len(cs)):
            z.weiter(i)
        self.assertEqual((z.vorige.start, z.vorige.ende, z.vorige.side),
                         (100.0, 200.0, Side.LONG))
        self.assertEqual((z.aktuell.start, z.aktuell.ende, z.aktuell.side),
                         (200.0, 140.0, Side.SHORT))


class TestVolumenprofil(unittest.TestCase):
    def _stufen(self, volumen):
        """Je Volumen eine Kerze, die genau eine Stufe von 1 USD füllt."""
        return [Candle(ts=datetime(2026, 1, 5, tzinfo=UTC) + i * M15,
                       open=100.0 + i, high=101.0 + i, low=100.0 + i,
                       close=101.0 + i, volume=v) for i, v in enumerate(volumen)]

    def test_bekannter_datensatz(self):
        # Summe 100, POC in Stufe 4 mit 40. Dazu oben 20, dann unten 15 = 75.
        p = volumenprofil(self._stufen([5, 5, 5, 15, 40, 20, 5, 3, 1, 1]), stufen=10)
        self.assertAlmostEqual(sum(p.stufen), 100.0)
        self.assertAlmostEqual(p.poc, 104.5)
        self.assertAlmostEqual(p.vah, 106.0)
        self.assertAlmostEqual(p.val, 103.0)

    def test_leere_stufen_stoeren_nicht(self):
        p = volumenprofil(self._stufen([10, 0, 0, 0, 10, 60, 10, 0, 0, 10]),
                          stufen=10, min_abdeckung=0.0)
        self.assertAlmostEqual(p.poc, 105.5)
        self.assertEqual(p.stufen[2], 0.0)

    def test_ohne_volumen_gibt_es_kein_profil(self):
        self.assertIsNone(volumenprofil(self._stufen([0] * 10)))
        self.assertIsNone(volumenprofil(self._stufen([1] * 5 + [0] * 5)))

    def test_flach_oder_leer(self):
        self.assertIsNone(volumenprofil([]))
        flach = candle(datetime(2026, 1, 5, tzinfo=UTC), 5, 5, 5, 5)
        self.assertIsNone(volumenprofil([flach] * 3))

    def test_seitwaertsphase_endet_mit_dem_ausbruch(self):
        cs = pfad(datetime(2026, 1, 5, tzinfo=UTC),
                  [(0, 100.0)] + [(2, 102.0), (2, 100.0)] * 5 + [(1, 130.0)])
        ph = seitwaertsphasen(cs, [1.0] * len(cs), min_kerzen=16, max_atr=4.0)
        self.assertEqual(len(ph), 1)
        self.assertEqual((ph[0].bis, ph[0].bekannt), (19, 20))

    def test_schrumpfende_atr_ist_kein_ausbruch(self):
        cs = pfad(datetime(2026, 1, 5, tzinfo=UTC),
                  [(0, 100.0)] + [(2, 102.0), (2, 100.0)] * 8 + [(1, 130.0)])
        atr = [1.0] * 20 + [0.1] * (len(cs) - 20)
        ph = seitwaertsphasen(cs, atr, min_kerzen=16, max_atr=4.0)
        self.assertEqual([(p.bis, p.bekannt) for p in ph], [(31, 32)])

    def test_ein_trend_ist_keine_seitwaertsphase(self):
        cs = pfad(datetime(2026, 1, 5, tzinfo=UTC), [(0, 100.0), (60, 220.0)])
        self.assertEqual(seitwaertsphasen(cs, [1.0] * 60, 16, 4.0), [])


class TestZonen(unittest.TestCase):
    def _finden(self, rows):
        cs = rows_to_candles(rows, minutes=15)
        return zonen_finden(cs, [2.0] * len(cs), 2, 3, 1.5, 4, 100)

    # Swing-Hoch 104 bei Index 2, Gegenkerze bei 5, Schub darüber bei 6.
    ROWS = [(100, 101, 99, 100.5), (100.5, 102, 100, 101.5), (101.5, 104, 101, 102),
            (102, 102.5, 100, 101), (101, 101.5, 99.5, 100.5),
            (100.5, 101, 98, 99), (99, 106, 98.8, 105.5)]

    def test_orderblock_ist_die_letzte_gegenkerze(self):
        ob = [z for z in self._finden(self.ROWS) if z.art == "OB"]
        self.assertEqual(len(ob), 1)
        self.assertEqual((ob[0].side, ob[0].low, ob[0].high, ob[0].bekannt),
                         (Side.LONG, 98, 101, 6))

    def test_ohne_strukturbruch_kein_orderblock(self):
        rows = self.ROWS[:-1] + [(99, 103.9, 98.8, 103.5)]
        self.assertFalse([z for z in self._finden(rows) if z.art == "OB"])

    def test_nachfragezone_aus_ruhiger_basis(self):
        rows = [(100, 103, 97, 103), (103, 103.5, 102.5, 103.1),
                (103.1, 103.6, 102.6, 103.0), (103, 108, 102.9, 107.5)]
        z = [z for z in self._finden(rows) if z.art == "Nachfrage"][0]
        self.assertEqual((z.side, z.low, z.high), (Side.LONG, 102.5, 103.6))

    def test_schluss_jenseits_entwertet(self):
        z = [z for z in self._finden(self.ROWS + [(105.5, 105.6, 96, 97)])
             if z.art == "OB"][0]
        self.assertTrue(z.gilt(6, 100))
        self.assertFalse(z.gilt(7, 100))
        self.assertFalse(z.gilt(5, 100), "vor dem Schub ist sie nicht bekannt")


class TestKonfluenz(unittest.TestCase):
    T0 = datetime(2026, 1, 5, tzinfo=UTC)
    B = Bewegung(0, T0, 3567.58, 10, T0, 3621.66)          # 0,618 = 3588.24

    def _treffer(self, val, zonen=(), **over):
        profil = Profil(poc=3500.0, vah=3510.0, val=val, stufen=(), unten=0, hoehe=1)
        bot = Konfluenz(cfg_konfluenz(**over))
        return bot.treffer(self.B, None, [profil], list(zonen), atr=4.0)

    def test_toleranz_ist_die_grenze(self):                # 0,25 × 4 = 1 USD
        over = dict(tolerance_mode="atr", tolerance=0.25)
        self.assertEqual([t.ratio for t in self._treffer(3587.30, **over)], [0.618])
        self.assertEqual(self._treffer(3587.20, **over), [])

    def test_toleranz_als_anteil_der_bewegung(self):       # 2 % von 54 = 1,08
        over = dict(tolerance_mode="range", tolerance=0.02)
        self.assertTrue(self._treffer(3587.20, **over))
        self.assertFalse(self._treffer(3587.10, **over))

    def test_zone_erhoeht_die_punkte(self):
        zone = Zone("OB", Side.LONG, 3586.0, 3589.0, 1, 2, None)
        self.assertEqual(self._treffer(3588.0)[0].punkte, 1.0)
        self.assertEqual(self._treffer(3588.0, [zone])[0].punkte, 2.0)

    def test_zone_der_gegenseite_zaehlt_nicht(self):
        zone = Zone("OB", Side.SHORT, 3586.0, 3589.0, 1, 2, None)
        self.assertEqual(self._treffer(3588.0, [zone])[0].punkte, 1.0)

    def test_zone_als_pflicht(self):
        zone = Zone("Nachfrage", Side.LONG, 3586.0, 3589.0, 1, 2, None)
        self.assertEqual(self._treffer(3588.0, zone_required=True), [])
        self.assertTrue(self._treffer(3588.0, [zone], zone_required=True))

    def test_am_stop_level_wird_nicht_eingestiegen(self):
        self.assertEqual(self._treffer(3573.96), [])


class TestBensTrades(unittest.TestCase):
    """Die vier eingezeichneten Trades: Bewegung und Volumenlevel vom Chart
    abgelesen, Einstieg, Stop und Ziel müssen dazu passen."""

    T0 = datetime(2026, 12, 21, 10, tzinfo=UTC)

    def _pruefen(self, start, ende, level, ratio, einstieg, stop, crv):
        bot = Konfluenz(cfg_konfluenz(trade_sessions=["asien", "london", "newyork"]))
        b = Bewegung(0, self.T0, start, 1, self.T0 + M15, ende)
        profile = [Profil(poc=p, vah=h, val=l, stufen=(), unten=0, hoehe=1)
                   for h, p, l in level]
        t = {t.ratio: t for t in bot.treffer(b, None, profile, [], atr=5.0)}[ratio]
        self.assertAlmostEqual(t.kurs, einstieg, delta=2.1)
        self.assertAlmostEqual(bot.stop_kurs(b), stop, delta=1.0)
        davor, bei = t.kurs - b.side.sign * -5, t.kurs
        cs = rows_to_candles([(davor,) * 4, (davor, max(davor, bei), min(davor, bei), bei)],
                             start=self.T0, minutes=15)
        s = bot._einstieg(cs, 1, b, t, 5.0)
        self.assertIsNotNone(s)
        self.assertIn(f"CRV {crv}", s.reason)

    def test_short_am_0618(self):
        self._pruefen(3726.3, 3613.51, [(3690, 3684, 3680.5), (3662.5, 3661, 3653)],
                      0.618, 3683.16, 3715.27, "2.2")

    def test_short_am_05(self):
        self._pruefen(3712.32, 3627.39, [(3676.5, 3672, 3669), (3656, 3650, 3647)],
                      0.5, 3671.88, 3703.40, "1.3")

    def test_short_am_0786(self):
        self._pruefen(3636.03, 3567.95, [(3623.7, 3619, 3612.8), (3600.2, 3590.7, 3587.5)],
                      0.786, 3621.33, 3629.60, "7.1")

    def test_long_am_0618(self):
        self._pruefen(3567.58, 3621.66, [(3600.2, 3590.7, 3587.5)],
                      0.618, 3588.21, 3573.18, "2.2")


class TestChart(unittest.TestCase):
    """Der Trade aus dem Screenshot entsteht von allein."""

    def setUp(self):
        self.cfg = cfg_konfluenz()
        self.candles = chart()

    def _long(self, candles=None, cfg=None):
        s = signale(cfg or self.cfg, candles or self.candles)
        return [(i, x) for i, x in s.items() if x.side is Side.LONG]

    def test_long_am_0618(self):
        treffer = self._long()
        self.assertEqual(len(treffer), 1)
        s = treffer[0][1]
        self.assertAlmostEqual(s.entry, 3588.24, delta=0.02)
        self.assertAlmostEqual(s.stop, 3573.18, delta=0.05)
        self.assertAlmostEqual(s.final_target, 3621.66, delta=0.01)
        self.assertIn("Fib 0.618", s.reason)
        self.assertIn("CRV 2.2", s.reason)

    def test_hoeheres_mindest_crv_verhindert_den_trade(self):
        self.assertEqual(self._long(cfg=cfg_konfluenz(min_rr=3.0)), [])

    def test_luecke_macht_kein_level_handelbar(self):
        """Reicht das CRV am 0,5 nicht, hilft auch eine günstigere Eröffnung nicht."""
        bot = Konfluenz(cfg_konfluenz(min_rr=2.0, trade_sessions=["asien", "london", "newyork"]))
        t0 = datetime(2026, 1, 5, 10, tzinfo=UTC)
        b = Bewegung(0, t0, 3567.58, 0, t0, 3621.66)
        cs = rows_to_candles([(3600, 3601, 3599, 3600), (3585, 3586, 3584, 3585)],
                             start=t0, minutes=15)
        t = Treffer(0.5, b.kurs(0.5), (), (), False, 1.0)
        self.assertIsNone(bot._einstieg(cs, 1, b, t, 5.0))

    def test_ausserhalb_der_sitzung_kein_einstieg(self):
        self.assertEqual(self._long(cfg=cfg_konfluenz(trade_sessions=["asien"])), [])

    def test_ohne_volumen_kein_signal(self):
        ohne = [Candle(c.ts, c.open, c.high, c.low, c.close, 0.0)
                for c in self.candles]
        with self.assertLogs("bengx_bot.konfluenz", "WARNING"):
            self.assertEqual(signale(self.cfg, ohne), {})

    def test_kein_blick_in_die_zukunft(self):
        i, s = self._long()[0]
        self.assertEqual(signale(self.cfg, self.candles[:i + 1])[i], s)

    def test_dieselbe_bewegung_wird_nur_einmal_gehandelt(self):
        nochmal = chart(((9, 3587.0), (6, 3600.0), (6, 3586.0), (6, 3600.0)))
        self.assertEqual(len(self._long(nochmal)), 1)

    def test_stop_in_der_einstiegskerze_zaehlt(self):
        """Eine Kerze fällt durch Limit und Stop: das ist ein Verlust."""
        cs = chart(((4, 3600.0), (1, 3560.0), (30, 3640.0)))
        res = run_backtest(self.cfg, cs)
        t = [t for t in res.trades if t.side is Side.LONG][0]
        self.assertEqual((t.reason, t.opened_at), (ExitReason.STOP, t.closed_at))
        self.assertLess(t.pnl, 0)


class TestAusfuehrung(unittest.TestCase):
    def _maschine(self, kerzen):
        cfg = cfg_konfluenz()
        broker, risk = PaperBroker(cfg), RiskManager(cfg)
        m = TradeEngine(cfg, mock.Mock(wraps=Konfluenz(cfg)), risk, broker)
        m.strategy.stop_mit_luecke = True
        m.strategy.exit_now = None
        m._forced_exit = lambda *a: None
        m.strategy.evaluate = lambda *a: None
        cs = rows_to_candles(kerzen, minutes=15)
        broker.open(Side.LONG, 50.0, 4000.0, cs[0].ts, 0, 3990.0, 4050.0,
                    final_target=4050.0)
        ctx = mock.Mock(atr=[5.0] * len(cs))
        return m, cs, ctx

    def test_kursluecke_ueber_den_stop(self):
        m, cs, ctx = self._maschine([(4000, 4001, 3999, 4000),
                                     (3950, 3955, 3945, 3950)])
        t = m.step(cs, ctx, 1)[0]
        self.assertAlmostEqual(t.exit_price, 3949.80)

    def test_verlust_vor_dem_ersten_signal_zaehlt_zum_tag(self):
        m, cs, ctx = self._maschine([(4000, 4001, 3999, 4000),
                                     (3999, 4000, 3980, 3985)])
        m.step(cs, ctx, 1)
        m.risk.roll_day(cs[1].ts)
        self.assertGreater(m.risk.day_loss, 0.02)

    def test_bericht_nennt_den_stillstand(self):
        cfg = cfg_konfluenz()
        cfg.risk.drawdown_halve, cfg.risk.drawdown_stop = 0.001, 0.002
        res = run_backtest(cfg, synthetic(6000, seed=3, minutes=15))
        self.assertIsNotNone(res.halted_since)
        self.assertIn("ACHTUNG: Drawdown-Grenze", res.report())


class TestPositionsfuehrung(unittest.TestCase):
    """Bens Regeln: ab 50 Pips Einstand, bei 100 Pips die Hälfte raus."""

    def _lauf(self, kerzen, side=Side.LONG, **over):
        cfg = cfg_konfluenz(**over)
        broker, risk = PaperBroker(cfg), RiskManager(cfg)
        bot = Konfluenz(cfg)
        bot.evaluate = lambda *a: None
        m = TradeEngine(cfg, bot, risk, broker)
        cs = rows_to_candles(kerzen, minutes=15, start=datetime(2026, 1, 5, 8, tzinfo=UTC))
        g = side.sign
        pos = broker.open(side, 10.0, 4000.0, cs[0].ts, 0, 4000 - g * 15,
                          4000 + g * 10, final_target=4000 + g * 30)
        ctx, zu = mock.Mock(atr=[5.0] * len(cs)), []
        for i in range(1, len(cs)):
            zu += m.step(cs, ctx, i)
        return pos, zu

    START = (4000, 4001, 3999, 4000)

    def test_einstand_ab_50_pips(self):
        pos, zu = self._lauf([self.START, (4000, 4006, 3999, 4005), (4005, 4005, 3990, 3992)])
        self.assertEqual(zu[0].reason, ExitReason.TRAIL)
        self.assertAlmostEqual(zu[0].r_multiple, 0, delta=0.05)

    def test_unter_50_pips_bleibt_der_stop(self):
        pos, zu = self._lauf([self.START, (4000, 4004.9, 3999, 4004), (4004, 4004, 3990, 3992)])
        self.assertEqual((zu, pos.stop), ([], 3985))

    def test_teilgewinn_bei_100_pips_und_rest_am_ziel(self):
        pos, zu = self._lauf([self.START, (4000, 4011, 3999.5, 4010), (4010, 4031, 4009, 4030)])
        self.assertTrue(pos.partial_done)
        self.assertEqual(zu[0].reason, ExitReason.TARGET)
        self.assertAlmostEqual(zu[0].pnl, 5 * 9.6 + 5 * 29.6, delta=0.01)

    def test_nach_dem_teilgewinn_wird_nicht_nachgezogen(self):
        pos, zu = self._lauf([self.START, (4000, 4028, 3999.5, 4027), (4027, 4027, 4002, 4003)])
        self.assertEqual((zu, pos.stop), ([], pos.entry))

    def test_short_gespiegelt(self):
        pos, zu = self._lauf([self.START, (4000, 4001, 3989, 3990), (3990, 4001, 3989, 4000)],
                             side=Side.SHORT)
        self.assertTrue(pos.partial_done)
        self.assertGreater(zu[0].pnl, 0)

    def test_abschaltbar(self):
        pos, zu = self._lauf([self.START, (4000, 4020, 3999, 4019)],
                             breakeven_pips=0.0, partial_fraction=0.0)
        self.assertEqual((pos.stop, pos.partial_done), (3985, False))

    def test_teilverkauf_ohne_einstand_wird_abgelehnt(self):
        with self.assertRaisesRegex(ValueError, "breakeven_pips"):
            cfg_konfluenz(breakeven_pips=0.0)


class TestRandfaelle(unittest.TestCase):
    def test_voellig_flacher_markt(self):
        cs = rows_to_candles([(2000.0,) * 4] * 200, minutes=15)
        self.assertEqual(signale(cfg_konfluenz(), cs), {})

    def test_leere_daten(self):
        self.assertEqual(signale(cfg_konfluenz(), []), {})

    def test_falscher_zeitrahmen_wird_abgelehnt(self):
        with self.assertRaisesRegex(ValueError, "15-Minuten"):
            signale(cfg_konfluenz(), synthetic(200, minutes=60))

    def test_luecken_ohne_wochenende(self):
        t = datetime(2026, 1, 5, 10, tzinfo=UTC)            # Montag
        c = [candle(x, 1, 1, 1, 1) for x in (
            t, t + M15, t + timedelta(hours=6),
            datetime(2026, 1, 9, 21, 45, tzinfo=UTC),       # Freitag
            datetime(2026, 1, 11, 23, tzinfo=UTC))]         # Sonntag
        self.assertEqual(len(datenluecken(c)), 2)

    def test_ergebnis_haengt_nicht_an_spaeteren_kerzen(self):
        cs = synthetic(3000, seed=5, minutes=15)
        cfg = cfg_konfluenz()
        voll = signale(cfg, cs)
        self.assertGreater(len(voll), 3)
        for n in (900, 1700, 2500):
            self.assertEqual(signale(cfg, cs[:n]),
                             {i: s for i, s in voll.items() if i < n})


class TestBetrieb(unittest.TestCase):
    def _cfg(self, d, **over):
        cfg = cfg_konfluenz(**over)
        cfg.data.csv = f"{d}/m15.csv"
        cfg.live.state_dir = d
        cfg.live.journal = f"{d}/trades.jsonl"
        cfg.live.killswitch_file = f"{d}/KILLSWITCH"
        cfg.live.signals_out = f"{d}/signals.json"
        return cfg

    def test_backtest_mit_signalen_trades_und_ergebnis(self):
        res = run_backtest(cfg_konfluenz(), synthetic(6000, seed=3, minutes=15))
        d = res.to_dict()
        self.assertGreater(d["trades"], 0)
        self.assertIsNotNone(d["winrate"])
        self.assertEqual(d["signals"], len(d["signal_log"]))
        self.assertEqual(d["trades"], sum(
            1 for s in d["signal_log"] if s["result"] == "gehandelt"))
        self.assertAlmostEqual(sum(t["pnl"] for t in d["trade_log"]),
                               d["net_pnl"], delta=0.05)

    def test_nie_long_und_short_zugleich(self):
        res = run_backtest(cfg_konfluenz(), synthetic(20000, seed=3, minutes=15))
        for a in res.trades:
            for b in res.trades:
                if a.side is not b.side:
                    self.assertFalse(a.opened_at < b.opened_at < a.closed_at)

    def _offen(self, d):
        """Runner mit offener Position aus dem Chart."""
        cfg = self._cfg(d)
        cs = chart()
        write_csv(cfg.data.csv, cs)
        return cfg, cs

    def test_schleife_und_neustart_eroeffnen_nichts_doppelt(self):
        with tempfile.TemporaryDirectory() as d:
            cfg, cs = self._offen(d)
            r = Runner(cfg)
            offen = r.tick()["open"]
            self.assertGreaterEqual(offen, 1)
            for _ in range(3):
                self.assertEqual(r.tick()["open"], offen)
            self.assertEqual(Runner(cfg).tick()["open"], offen)

    def test_gehandelte_kennung_ueberlebt_den_neustart(self):
        """Selbst wenn dieselbe Kerze noch einmal verarbeitet würde."""
        with tempfile.TemporaryDirectory() as d:
            cfg, cs = self._offen(d)
            offen = Runner(cfg).tick()["open"]
            p = Path(d) / "state.json"
            st = json.loads(p.read_text(encoding="utf-8"))
            self.assertTrue(st["gehandelt"])
            st["last_bar_ts"] = None
            st["positions"] = []
            p.write_text(json.dumps(st), encoding="utf-8")
            r = Runner(cfg)
            self.assertGreaterEqual(offen, 1)
            self.assertEqual(r.tick()["open"], 0)
            self.assertIn("Signal schon gehandelt", r.engine.rejections)

    def test_kursdatei_wird_mit_pause_erneut_gelesen(self):
        with tempfile.TemporaryDirectory() as d:
            cfg, cs = self._offen(d)
            r = Runner(cfg)
            with mock.patch("bengx_bot.runner.load_csv",
                            side_effect=[OSError("weg"), ValueError("halb"), cs]), \
                    mock.patch("bengx_bot.runner.time.sleep") as pause, \
                    self.assertLogs("bengx_bot.runner", "WARNING"):
                self.assertEqual(r.tick(versuche=5)["status"], "ok")
            self.assertEqual([c.args[0] for c in pause.call_args_list], [2.0, 4.0])

    def test_nach_dem_letzten_versuch_kommt_der_fehler(self):
        with tempfile.TemporaryDirectory() as d:
            r = Runner(self._cfg(d))
            with mock.patch("bengx_bot.runner.time.sleep"), \
                    self.assertLogs("bengx_bot.runner", "ERROR"), \
                    self.assertRaises(FileNotFoundError):
                r.tick(versuche=3)

    def test_live_bleibt_gesperrt(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = self._cfg(d)
            with self.assertRaisesRegex(LiveGateError, "live.enabled"):
                Runner(cfg, live=True)
            cfg.live.enabled = True
            with self.assertRaisesRegex(LiveGateError, "Backtest"):
                Runner(cfg, live=True)


class TestMetaTraderExport(unittest.TestCase):
    TEXT = ("<DATE>\t<TIME>\t<OPEN>\t<HIGH>\t<LOW>\t<CLOSE>\t<TICKVOL>\t<VOL>\t<SPREAD>\n"
            "2026.07.15\t10:00:00\t3600.10\t3602.00\t3599.00\t3601.50\t1834\t0\t12\n"
            "2026.07.15\t10:15:00\t3601.50\t3603.00\t3600.00\t3602.25\t1622\t0\t12\n")

    def _lesen(self, *tz):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "mt5.csv"
            p.write_text(self.TEXT, encoding="utf-8")
            return load_csv(p, *tz)

    def test_datum_uhrzeit_und_tickvolumen(self):
        a, b = self._lesen()
        self.assertEqual(a.ts, datetime(2026, 7, 15, 10, 0, tzinfo=UTC))
        self.assertEqual((b.ts - a.ts, a.volume, a.close), (M15, 1834.0, 3601.5))

    def test_serverzeit_wird_umgerechnet(self):
        a, _ = self._lesen(zeitzone("Europe/Athens"))       # Sommer: UTC+3
        self.assertEqual(a.ts, datetime(2026, 7, 15, 7, 0, tzinfo=UTC))


class TestImport(unittest.TestCase):
    KOPF = "time,open,high,low,close,volume\n"

    def _lesen(self, text, tz=UTC, kodierung="utf-8", stand=None):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.csv"
            p.write_text(text, encoding=kodierung)
            if stand:
                os.utime(p, (stand.timestamp(),) * 2)
            return load_csv(p, tz)

    def test_us_umstellung_weicht_von_athen_ab(self):
        """10. März 2026: USA schon Sommerzeit, Europa noch nicht."""
        ts = datetime(2026, 3, 10, 15, 30)
        self.assertEqual(ts.replace(tzinfo=zeitzone("New_York+7")).astimezone(UTC).hour, 12)
        self.assertEqual(ts.replace(tzinfo=zeitzone("Europe/Athens")).astimezone(UTC).hour, 13)

    def test_deutsche_tausenderpunkte(self):
        c = self._lesen("time;open;high;low;close\n"
                        "2026-01-05T10:00;3.600,10;3.602,00;3.599,00;3.601,50\n")[0]
        self.assertEqual((c.open, c.high), (3600.10, 3602.0))

    def test_mehrdeutiges_komma_wird_abgelehnt(self):
        with self.assertRaisesRegex(ValueError, "nicht eindeutig"):
            self._lesen("time;open;high;low;close\n"
                        "2026-01-05T10:00;3,600;3,602;3,599;3,601\n")

    def test_tickvolumen_geht_vor(self):
        c = self._lesen("Time,Open,High,Low,Close,Volume,Tick Volume\n"
                        "2026-01-05T10:00,1,1,1,1,0,1834\n")[0]
        self.assertEqual(c.volume, 1834)

    def test_laufende_kerze_faellt_weg(self):
        text = self.KOPF + ("2026-01-05T10:00,1,1,1,1,5\n2026-01-05T10:15,1,1,1,1,5\n"
                            "2026-01-05T10:30,1,1,1,1,5\n")
        um = lambda m: datetime(2026, 1, 5, 10, m, tzinfo=UTC)
        self.assertEqual(len(self._lesen(text, stand=um(40))), 2)
        self.assertEqual(len(self._lesen(text, stand=um(45))), 3)

    def test_doppelte_zeile_und_utf16(self):
        text = self.KOPF + "2026-01-05T10:00,1,1,1,1,5\n2026-01-05T10:00,2,2,2,2,5\n"
        for k in ("utf-8", "utf-16"):
            cs = self._lesen(text, kodierung=k)
            self.assertEqual([c.close for c in cs], [2.0])

    def test_halbe_zeile_ist_ein_lesbarer_fehler(self):
        with self.assertRaisesRegex(ValueError, "unvollständig"):
            self._lesen(self.KOPF + "2026-01-05T10:00,1,1\n")

    def test_ohne_kopfzeile_wie_mt4(self):
        c = self._lesen("2026.01.05,10:00,1.5,2,1,1.5,77\n")[0]
        self.assertEqual((c.ts.hour, c.open, c.volume), (10, 1.5, 77))

    def test_zeiten_in_der_zukunft(self):
        t = datetime.now(UTC) + timedelta(hours=2)
        zeilen = "".join(f"{(t + i * M15).isoformat()},1,1,1,1,5\n" for i in range(2))
        with self.assertRaisesRegex(ValueError, "Zukunft"):
            self._lesen(self.KOPF + zeilen)


class TestKonfiguration(unittest.TestCase):
    def test_bot_ist_angeschlossen(self):
        self.assertEqual(make_strategy(cfg_konfluenz()).name, "Konfluenz")

    def test_beispieldatei_entspricht_den_standards(self):
        cfg = Config.load(Path(__file__).resolve().parents[1] / "config.example.toml")
        self.assertEqual(cfg.konfluenz, Config().konfluenz)

    def test_fingerabdruck_nur_fuer_den_eigenen_bot(self):
        a, b = Config(), Config()
        b.konfluenz.min_rr = 3.0
        self.assertEqual(a.fingerprint(), b.fingerprint())
        a.bot.name = b.bot.name = "konfluenz"
        self.assertNotEqual(a.fingerprint(), b.fingerprint())

    def test_unsinn_wird_abgelehnt(self):
        for over in ({"fib_ratios": []}, {"fib_ratios": [0.9]},
                     {"tolerance_mode": "pips"}, {"value_area": 1.2},
                     {"trade_sessions": ["mond"]}, {"trade_sessions": []},
                     {"sessions": {"london": "kaputt"}}, {"min_rr": 0}):
            with self.subTest(over), self.assertRaises(ValueError):
                cfg_konfluenz(**over)


if __name__ == "__main__":
    unittest.main()
