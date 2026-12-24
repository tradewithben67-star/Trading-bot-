"""Das Bild zum Pre-Market-Bericht."""

import struct
import sys
import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from unittest import mock

from tests.helpers import series
from bengx_bot import premarket_bild as pb
from bengx_bot.config import PremarketConfig
from bengx_bot.premarket import Bereich, KeyArea, PreMarket, Trend
from bengx_bot.volumenprofil import volumenprofil

try:
    import PIL  # noqa: F401
    PILLOW = True
except ImportError:
    PILLOW = False

VON = datetime(2026, 12, 7, 23, 0, tzinfo=timezone.utc)      # 18:00 New York


def bereich(name, kerzen):
    hoch, tief = max(c.high for c in kerzen), min(c.low for c in kerzen)
    return Bereich(name, kerzen[0].ts, kerzen[-1].ts + timedelta(minutes=15),
                   len(kerzen), hoch, tief, volumenprofil(kerzen, 60))


def bericht():
    kurse = [3600 + 25 * ((i * 7 % 40) / 40 - 0.5) + i * 0.1 for i in range(230)]
    k = series(kurse, VON, 15)
    zone = KeyArea("supply", 3612.0, 3618.0, k[20].ts, ("30m", "1h"), 1,
                   ("POC gestern", "VAH gestern", "VAH Vorwoche"), 3.0)
    pm = PreMarket(
        "london", k[-1].ts + timedelta(minutes=15), k[-1].close,
        bereich("Vorgestern", k[:92]), bereich("Gestern", k[92:184]),
        bereich("Asia", k[184:220]), bereich("Konsolidierung", k[60:110]),
        bereich("Letzte 100", k[-100:]), bereich("Vorwoche", k[:50]),
        bereich("Woche", k), (zone, replace(zone, art="demand", unten=3585.0, oben=3588.0)),
        Trend("long", ("über dem Wert",)), ())
    return pm, k


class Verteilen(unittest.TestCase):
    def test_kein_schild_ueberdeckt_ein_anderes(self):
        wunsch, hoehen = [100, 104, 90, 500, 100], [30, 60, 30, 30, 30]
        m = pb._verteilen(wunsch, hoehen, 0, 600)
        kanten = sorted((y - h / 2, y + h / 2) for y, h in zip(m, hoehen))
        for (_, unten), (oben, _) in zip(kanten, kanten[1:]):
            self.assertLessEqual(unten, oben + 1e-6)
        self.assertGreaterEqual(kanten[0][0], 0)
        self.assertEqual(m[3], 500)                 # allein: bleibt am Level

    def test_bleibt_im_rahmen(self):
        m = pb._verteilen([0, 0, 600, 600], [30] * 4, 0, 600)
        self.assertEqual(sorted(m), [15, 45, 555, 585])


class Ausschnitt(unittest.TestCase):
    def test_fernes_level_sprengt_den_massstab_nicht(self):
        pm, k = bericht()
        nah = pb._ausschnitt(pm, k)
        fern = replace(pm.key_areas[0], unten=4600.0, oben=4610.0)
        wo = replace(pm.vorwoche, profil=replace(pm.vorwoche.profil, poc=2500.0))
        self.assertEqual(pb._ausschnitt(
            replace(pm, key_areas=pm.key_areas + (fern,), vorwoche=wo), k), nah)

    def test_preis_deutsch(self):
        self.assertEqual(pb.preis(3590.267), "3.590,27")


class OhnePillow(unittest.TestCase):
    def test_none(self):
        pm, k = bericht()
        with mock.patch.dict(sys.modules, {"PIL": None}):
            self.assertIsNone(pb.zeichnen(pm, k, PremarketConfig()))


@unittest.skipUnless(PILLOW, "Pillow fehlt")
class Zeichnen(unittest.TestCase):
    def png(self, pm, k):
        daten = pb.zeichnen(pm, k, PremarketConfig())
        self.assertEqual(daten[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack(">II", daten[16:24]), (pb.BREITE, pb.HOEHE))
        return daten

    def texte(self, pm, k):
        """Alles, was im Bild steht."""
        out, echt = [], pb._Stift.text

        def merken(stift, x, y, text, *a, **kw):
            out.append(text)
            echt(stift, x, y, text, *a, **kw)
        with mock.patch.object(pb._Stift, "text", merken):
            self.png(pm, k)
        return out

    def test_signatur_und_groesse(self):
        self.png(*bericht())

    def test_ohne_freiwillige_teile(self):
        pm, k = bericht()
        self.png(replace(pm, konsolidierung=None, vorwoche=None, woche=None,
                         key_areas=(), trend=Trend("neutral", ())), k)

    def test_ferne_level_stehen_am_rand(self):
        pm, k = bericht()
        z = pm.key_areas[0]
        fern = tuple(replace(z, unten=z.unten + d, oben=z.oben + d)
                     for d in (-900, -800, 800, 900, 1000))
        t = self.texte(replace(pm, key_areas=fern), k)
        for f in fern:
            self.assertIn(f"Supply 30m+1h {pb.preis(f.unten)} - {pb.preis(f.oben)}", t)

    def test_treffer_hoechstens_zwei_und_nie_gekuerzt(self):
        pm, k = bericht()
        z = pm.key_areas[0]

        def zeilen(*treffer):
            t = self.texte(replace(pm, key_areas=(replace(z, treffer=treffer),)), k)
            i = next(i for i, x in enumerate(t) if x.startswith("mit "))
            return t[i:i + 2]
        self.assertEqual(zeilen("POC Asia")[0], "mit POC Asia")
        self.assertEqual(zeilen("POC Konsolidierung", "POC vorgestern", "VAH Asia",
                                "VAL gestern"),
                         ["mit POC Konsolidierung,", "POC vorgestern +2"])

    def test_laufende_asia_session(self):
        pm, k = bericht()
        # 02:30 New York: Asia läuft bis 03:00.
        stand = datetime(2026, 12, 10, 7, 30, tzinfo=timezone.utc)
        for bis, name in ((stand, "Asia (bis jetzt)"),
                          (stand + timedelta(minutes=30), "Asia")):
            pm2 = replace(pm, stand=bis, asia=replace(pm.asia, bis=bis))
            self.assertIn(name, self.texte(pm2, k))

    def test_zone_aelter_als_der_ausschnitt(self):
        pm, k = bericht()
        alt = replace(pm.key_areas[0], seit=VON - timedelta(days=8))
        self.png(replace(pm, key_areas=(alt,)), k)

    def test_spaetere_kerzen_aendern_nichts(self):
        pm, k = bericht()
        mehr = k + series([5000.0] * 5, pm.stand, 15)
        self.assertEqual(self.png(pm, k), self.png(pm, mehr))

    def test_ohne_kerzen_kein_bild(self):
        self.assertIsNone(pb.zeichnen(bericht()[0], [], PremarketConfig()))

    def test_umlaute_bekommen_punkte(self):
        from PIL import Image, ImageDraw, ImageFont

        def male(text):
            bild = Image.new("RGB", (300, 80))
            stift = pb._Stift(bild, ImageDraw, ImageFont)
            stift.text(10, 50, text, 40, pb.WEISS)
            return bild
        mit, ohne = male("Öäü"), male("Oau")
        self.assertLess(mit.getbbox()[1], ohne.getbbox()[1])
        self.assertEqual(mit.getbbox()[3], ohne.getbbox()[3])


if __name__ == "__main__":
    unittest.main()
