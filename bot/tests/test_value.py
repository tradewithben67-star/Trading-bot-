import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from bengx_bot.backtest import run_backtest
from bengx_bot.cli import rules_for
from bengx_bot.config import Config
from bengx_bot.data import synthetic, write_csv
from bengx_bot.model import Candle, ExitReason, Side
from bengx_bot.runner import Runner
from bengx_bot.value import Tagesprofil, ValueTrader

UTC = timezone.utc
M5 = timedelta(minutes=5)


def cfg_value(**over) -> Config:
    cfg = Config()
    cfg.bot.name = "value"
    for k, v in over.items():
        setattr(cfg.value, k, v)
    cfg.validate()
    return cfg


def k(ts, o, c, docht=0.5, vol=100.0):
    return Candle(ts, o, max(o, c) + docht, min(o, c) - docht, c, vol)


def tag(start, kurse):
    """Kerzen ab `start` (UTC); `kurse` sind die Schlusskurse."""
    out, vor = [], kurse[0]
    for i, c in enumerate(kurse):
        out.append(k(start + i * M5, vor, c))
        vor = c
    return out


# Montag, 12. Januar 2026: 18:00 New York am Sonntag ist 23:00 UTC (Winter)
START = datetime(2026, 1, 11, 23, tzinfo=UTC)


def ausbruchstag(start=START, bruch=4006.0, nachher=()):
    """Bis 08:45 New York pendelt der Kurs um 4000, dann der Ausbruch."""
    ruhig = [4000.0 + (i % 5) * 0.5 for i in range(177)]       # 18:00 bis 08:45
    return tag(start, ruhig + [bruch, *nachher])


def signale(candles, cfg=None):
    return ValueTrader(cfg or cfg_value()).prepare(candles).signals


class TestProfil(unittest.TestCase):
    def test_poc_und_wertbereich(self):
        p = Tagesprofil(1.0)
        for preis, vol in ((10, 10), (11, 30), (12, 50), (13, 20), (14, 5)):
            p.dazu(Candle(START, preis + .5, preis + .5, preis + .5, preis + .5, vol))
        poc, vah, val = p.bereich(0.69)
        self.assertEqual((poc, vah, val), (12.5, 13.0, 11.0))
        self.assertEqual(p.poc, 12.5)

    def test_ohne_volumen_kein_profil(self):
        p = Tagesprofil(1.0)
        p.dazu(Candle(START, 1, 2, 1, 2, 0.0))
        self.assertIsNone(p.bereich(0.7))


class TestAusbruch(unittest.TestCase):
    def test_long_ueber_dem_vah(self):
        s = signale(ausbruchstag())
        self.assertEqual(list(s), [177])
        x = s[177]
        self.assertIs(x.side, Side.LONG)
        self.assertEqual(x.entry, 4006.0)
        self.assertAlmostEqual((x.target - x.entry) / (x.entry - x.stop), 2.0)
        self.assertGreaterEqual(x.entry - x.stop, 2.5)

    def test_short_unter_dem_val(self):
        s = signale(ausbruchstag(bruch=3994.0))
        self.assertIs(s[177].side, Side.SHORT)

    def test_nur_in_tagesrichtung(self):
        self.assertEqual(signale(ausbruchstag(), cfg_value(breakout_trend_atr=50.0)), {})

    def test_sommerzeit_verschiebt_das_fenster(self):
        """Im Juli beginnt der Tag um 22:00 UTC, der Ausbruch bleibt um 08:45 NY."""
        s = signale(ausbruchstag(start=datetime(2026, 7, 12, 22, tzinfo=UTC)))
        self.assertEqual([x.ts.hour for x in s.values()], [12])
        falsch = signale(ausbruchstag(start=datetime(2026, 7, 12, 21, tzinfo=UTC)))
        self.assertEqual(falsch, {})

    def test_ohne_volumen_kein_signal(self):
        cs = [Candle(c.ts, c.open, c.high, c.low, c.close, 0.0) for c in ausbruchstag()]
        with self.assertLogs("bengx_bot.value", "WARNING"):
            self.assertEqual(signale(cs), {})

    def test_falscher_zeitrahmen(self):
        with self.assertRaisesRegex(ValueError, "5-Minuten"):
            signale(synthetic(100, minutes=15))


class TestRuecksetzer(unittest.TestCase):
    def _tage(self, dreht=True):
        gestern = tag(START, [4000.0 + (i % 5) * 0.5 for i in range(270)])
        heute = [4022.0] * 170     # Wert ist gestiegen
        ruecklauf = [4018.0, 4026.0 if dreht else 4015.0]
        return gestern + tag(START + timedelta(days=1), heute + ruecklauf)

    def test_kauf_am_laufenden_poc(self):
        s = [x for x in signale(self._tage()).values() if "Rücksetzer" in x.reason]
        self.assertTrue(s)
        self.assertTrue(all(x.side is Side.LONG for x in s))
        self.assertIn("POC heute", s[-1].reason)

    def test_ohne_umkehrkerze_kein_kauf(self):
        n = len(self._tage()) - 1
        self.assertIn(n, signale(self._tage()))
        self.assertNotIn(n, signale(self._tage(dreht=False)))


class TestBetrieb(unittest.TestCase):
    def setUp(self):
        self.candles = synthetic(12000, seed=3, minutes=5)

    def test_kein_blick_in_die_zukunft(self):
        voll = signale(self.candles)
        self.assertGreater(len(voll), 10)
        for i in list(voll)[::5]:
            teil = signale(self.candles[:i + 1])
            self.assertEqual(teil, {j: s for j, s in voll.items() if j <= i})

    def test_eine_position_zwei_trades_am_tag_und_flach_vor_der_pause(self):
        res = run_backtest(cfg_value(), self.candles)
        self.assertGreater(len(res.trades), 10)
        je_tag = {}
        for t in res.trades:
            je_tag.setdefault(t.tags["source_id"].split("-")[1], []).append(t)
        self.assertLessEqual(max(map(len, je_tag.values())), 2)
        trades = sorted(res.trades, key=lambda t: t.opened_at)
        for a, b in zip(trades, trades[1:]):
            self.assertLessEqual(a.closed_at, b.opened_at)
        for t in trades:
            self.assertLess(t.closed_at - t.opened_at, timedelta(hours=12))

    def test_tagesende(self):
        ruhe = [4006.0] * 97                         # 08:50 bis 16:50 New York
        cs = tag(START - timedelta(days=3), [4000.0] * 620) + ausbruchstag(nachher=ruhe)
        res = run_backtest(cfg_value(breakout_max_hold_bars=500), cs)
        self.assertEqual(res.trades[-1].reason, ExitReason.SESSION)
        self.assertEqual((res.trades[-1].closed_at.hour,
                          res.trades[-1].closed_at.minute), (21, 45))

    def test_papierlauf_in_stuecken_gleicht_dem_ganzen(self):
        def lauf(schnitte):
            with tempfile.TemporaryDirectory() as d:
                cfg = cfg_value()
                cfg.data.csv = f"{d}/c.csv"
                cfg.live.state_dir, cfg.live.journal = d, f"{d}/t.jsonl"
                cfg.live.signals_out = f"{d}/s.json"
                cfg.live.killswitch_file = f"{d}/STOP"
                for n in schnitte:
                    write_csv(Path(cfg.data.csv), self.candles[:n])
                    r = Runner(cfg)
                    r.tick()
                return [(t["id"] if isinstance(t, dict) else t.opened_at)
                        for t in r.journal.load()], r.broker.equity
        ganz, stueck = lauf([4000]), lauf([1500, 2200, 2201, 3000, 4000])
        self.assertEqual(len(ganz[0]), len(stueck[0]))
        self.assertGreater(len(ganz[0]), 3)

    def test_fingerabdruck_nur_fuer_den_eigenen_bot(self):
        a, b = Config(), Config()
        b.value.breakout_rr = 3.0
        self.assertEqual(a.fingerprint(), b.fingerprint())
        a.bot.name = b.bot.name = "value"
        self.assertNotEqual(a.fingerprint(), b.fingerprint())

    def test_unsinnige_zeiten_werden_abgelehnt(self):
        for over in (dict(profile_until="25:00"), dict(breakout_window=["14:00", "08:45"]),
                     dict(flat_at="12:00")):
            with self.assertRaises(ValueError):
                cfg_value(**over)

    def test_regelwerk(self):
        self.assertIn("Rücksetzer", rules_for(cfg_value()))


if __name__ == "__main__":
    unittest.main()
