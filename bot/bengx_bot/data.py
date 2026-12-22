"""Kerzendaten einlesen.

Unterstützt wird eine CSV-Datei mit den Spalten Zeit, Open, High, Low, Close
und optional Volumen. Die Spaltennamen dürfen variieren; Zeiten dürfen als
ISO-Text oder als Unix-Zeitstempel stehen. Zeiten ohne Zeitzone gelten in der
Zone aus `data.timezone`, ohne Angabe in UTC.

Auch der Kerzenexport aus MetaTrader 5 geht: Datum und Uhrzeit in zwei Spalten,
das Volumen in <TICKVOL>. <VOL> steht dort bei Gold auf 0.
"""

from __future__ import annotations

import csv
import math
import random
import re
from datetime import datetime, timedelta, timezone, tzinfo
from pathlib import Path
from typing import Iterable, Iterator, Sequence

from .model import Candle

_TIME_KEYS = ("time", "timestamp", "date", "datetime", "ts", "open_time")
_ALIASES = {
    "open": ("open", "o"),
    "high": ("high", "h"),
    "low": ("low", "l"),
    "close": ("close", "c", "price"),
    "volume": ("tickvol", "tickvolume", "tick_volume", "volume", "vol", "v"),
}


def _norm(name: str) -> str:
    return name.strip().lower().replace(" ", "").replace("<", "").replace(">", "")


def _parse_time(raw: str, tz: tzinfo = timezone.utc) -> datetime:
    raw = raw.strip()
    if not raw:
        raise ValueError("leerer Zeitstempel")
    if raw.isdigit() and len(raw) in (8, 12, 14):       # 20260715, kein Unix-Wert
        raw = datetime.strptime(raw.ljust(14, "0"), "%Y%m%d%H%M%S").isoformat()
    if raw.isdigit() or (raw.startswith("-") and raw[1:].isdigit()):
        value = int(raw)
        if value > 10_000_000_000:        # Millisekunden
            value //= 1000
        return datetime.fromtimestamp(value, tz=timezone.utc)
    text = raw.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y.%m.%d %H:%M", "%Y.%m.%d %H:%M:%S",
                    "%Y.%m.%d", "%d.%m.%Y %H:%M", "%d.%m.%Y %H:%M:%S",
                    "%Y/%m/%d %H:%M"):
            try:
                dt = datetime.strptime(raw, fmt)
                break
            except ValueError:
                continue
        else:
            raise ValueError(f"Zeitstempel nicht lesbar: {raw!r}")
    return (dt if dt.tzinfo else dt.replace(tzinfo=tz)).astimezone(timezone.utc)


def _parse_number(raw: str) -> float:
    text = re.sub(r"[\s'’]", "", raw)              # auch geschützte Leerzeichen
    if re.fullmatch(r"-?[1-9]\d{0,2}(,\d{3})+", text):
        raise ValueError(f"{raw!r} ist nicht eindeutig (Tausender- oder "
                         "Dezimalkomma?), bitte ohne Tausendertrennung exportieren")
    if text.rfind(",") > text.rfind("."):         # 3.600,10 oder 3600,10
        text = text.replace(".", "").replace(",", ".")
    return float(text.replace(",", ""))


def _kodierung(p: Path) -> str:
    """MetaTrader schreibt je nach Weg UTF-8 oder UTF-16."""
    with p.open("rb") as fh:
        anfang = fh.read(2)
    if anfang in (b"\xff\xfe", b"\xfe\xff"):
        return "utf-16"
    return "utf-16-le" if anfang[1:] == b"\0" else "utf-8-sig"


def _ohne_laufende(candles: list[Candle], stand: float) -> list[Candle]:
    """Lässt die letzte Kerze weg, wenn sie beim Schreiben der Datei noch lief."""
    if len(candles) < 2:
        return candles
    jetzt = datetime.now(timezone.utc)
    letzte = candles[-1].ts
    if letzte > jetzt + timedelta(minutes=5):
        raise ValueError(f"letzte Kerze {letzte.isoformat()} liegt in der Zukunft, "
                         "stimmt data.timezone?")
    dauer = min(b.ts - a.ts for a, b in zip(candles, candles[1:]))
    ende = min(datetime.fromtimestamp(stand, timezone.utc), jetzt)
    return candles[:-1] if letzte + dauer > ende else candles


def load_csv(path: str | Path, tz: tzinfo = timezone.utc) -> list[Candle]:
    """Liest eine CSV-Datei und gibt die Kerzen nach Zeit sortiert zurück."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(
            f"Keine Kursdatei unter {p}. Lege eine CSV mit den Spalten "
            "time,open,high,low,close ab oder setze data.csv in der Konfiguration."
        )
    stand = p.stat().st_mtime
    with p.open(newline="", encoding=_kodierung(p)) as fh:
        sample = fh.read(4096)
        fh.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        reader = csv.DictReader(fh, dialect=dialect)
        if not reader.fieldnames:
            raise ValueError(f"{p} hat keine Kopfzeile")
        kopf = list(reader.fieldnames)
        if kopf[0].strip()[:1].isdigit():       # MT4 und HistData: ohne Kopfzeile
            zeit = ["date", "time"] if ":" in "".join(kopf[1:2]) else ["time"]
            kopf = zeit + ["open", "high", "low", "close", "volume"]
            fh.seek(0)
            reader = csv.DictReader(fh, fieldnames=kopf, dialect=dialect)
        # Doppelte Namen: der erste gilt, dahinter stehen Indikatoren
        normiert = [_norm(name) for name in kopf]
        reader.fieldnames = [name if normiert.index(k) == i else f"{name}#{i}"
                             for i, (name, k) in enumerate(zip(kopf, normiert))]
        lookup = {_norm(name): name for name in reader.fieldnames}

        def column(keys: Sequence[str], label: str) -> str:
            for k in keys:
                if k in lookup:
                    return lookup[k]
            raise ValueError(
                f"{p}: keine Spalte für {label} gefunden "
                f"(gesucht: {', '.join(keys)}; vorhanden: {', '.join(reader.fieldnames)})"
            )

        t_col = column(_TIME_KEYS, "die Zeit")
        # Datum und Uhrzeit getrennt, wie im Export aus MetaTrader
        d_col = lookup.get("date") if t_col == lookup.get("time") else None
        cols = {k: column(v, k) for k, v in _ALIASES.items() if k != "volume"}
        try:
            v_col = column(_ALIASES["volume"], "Volumen")
        except ValueError:
            v_col = None

        candles: dict[datetime, Candle] = {}     # doppelte Zeit: die spätere gilt
        for n, row in enumerate(reader, start=2):
            if not row.get(t_col):
                continue
            if any(row[c] is None for c in cols.values()):
                raise ValueError(f"{p}, Zeile {n}: unvollständig")
            try:
                ts = _parse_time(f"{row[d_col]} {row[t_col]}" if d_col
                                 else row[t_col], tz)
                candles[ts] = Candle(
                    ts=ts,
                    open=_parse_number(row[cols["open"]]),
                    high=_parse_number(row[cols["high"]]),
                    low=_parse_number(row[cols["low"]]),
                    close=_parse_number(row[cols["close"]]),
                    volume=_parse_number(row[v_col]) if v_col and row.get(v_col) else 0.0,
                )
            except ValueError as exc:
                raise ValueError(f"{p}, Zeile {n}: {exc}") from exc

    return _ohne_laufende(sorted(candles.values(), key=lambda c: c.ts), stand)


def write_csv(path: str | Path, candles: Iterable[Candle]) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["time", "open", "high", "low", "close", "volume"])
        for c in candles:
            w.writerow([c.ts.isoformat(), f"{c.open:.2f}", f"{c.high:.2f}",
                        f"{c.low:.2f}", f"{c.close:.2f}", f"{c.volume:.0f}"])


def synthetic(bars: int = 3000, start: float = 2000.0, seed: int = 7,
              begin: datetime | None = None,
              minutes: int = 60) -> list[Candle]:
    """Erfundene Kerzen für Tests und Trockenläufe.

    Ausdrücklich keine echten Kurse: ein Zufallspfad mit wechselnden Phasen.
    Ergebnisse darauf sagen nichts über den echten Markt — sie zeigen nur,
    dass die Mechanik läuft.
    """
    rng = random.Random(seed)
    t = begin or datetime(2024, 1, 1, tzinfo=timezone.utc)
    step = timedelta(minutes=minutes)
    price = start
    drift = 0.0
    out: list[Candle] = []
    for i in range(bars):
        if i % 180 == 0:                       # alle paar Tage dreht die Lage
            drift = rng.uniform(-0.35, 0.35)
        vol = 2.0 + 1.4 * abs(math.sin(i / 90.0))
        move = rng.gauss(drift, vol)
        o = price
        c = max(1.0, o + move)
        wick = abs(rng.gauss(0, vol * 0.7))
        h = max(o, c) + wick
        l = max(0.5, min(o, c) - abs(rng.gauss(0, vol * 0.7)))
        out.append(Candle(ts=t, open=round(o, 2), high=round(h, 2),
                          low=round(l, 2), close=round(c, 2),
                          volume=round(rng.uniform(500, 5000))))
        price = c
        t += step
    return out


def iter_closed(candles: Sequence[Candle], warmup: int) -> Iterator[int]:
    """Indizes der Kerzen, die der Bot bewerten darf."""
    for i in range(max(warmup, 1), len(candles)):
        yield i
