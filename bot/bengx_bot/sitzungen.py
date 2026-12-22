"""Handelssitzungen: Asien, London, New York.

Eine Sitzung ist ein Zeitfenster in einer Zeitzone, geschrieben als
`"07:00-16:00 UTC"` oder `"08:00-17:00 Europe/London"`.

**Sommerzeit:** Die Zeitzone entscheidet. Ein Fenster in `UTC` liegt das ganze
Jahr auf denselben UTC-Stunden. Ein Fenster in `Europe/London` folgt der Uhr in
London und rutscht in UTC im Sommer eine Stunde nach vorn.

Der Anfang gehört dazu, das Ende nicht. Liegt das Ende vor dem Anfang, geht
das Fenster über Mitternacht.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone, tzinfo
from typing import Mapping, Sequence

from .model import Candle


def zeitzone(name: str) -> tzinfo:
    """`UTC` geht immer; alles andere braucht die Zeitzonendaten des Systems."""
    if name.upper() == "UTC":
        return timezone.utc
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, OSError) as exc:
        raise ValueError(
            f"Zeitzone {name!r} nicht gefunden. Unter Windows fehlen die Daten "
            "oft: pip install tzdata") from exc


@dataclass(frozen=True, slots=True)
class Sitzung:
    name: str
    von: time
    bis: time
    tz: tzinfo

    @staticmethod
    def lesen(name: str, text: str) -> "Sitzung":
        try:
            fenster, _, zone = text.strip().partition(" ")
            a, b = fenster.split("-")
            von, bis = time.fromisoformat(a), time.fromisoformat(b)
        except ValueError as exc:
            raise ValueError(f"Sitzung {name}: {text!r} ist nicht lesbar, "
                             'erwartet wird z. B. "07:00-16:00 UTC"') from exc
        if von == bis:
            raise ValueError(f"Sitzung {name}: Anfang und Ende sind gleich")
        return Sitzung(name, von, bis, zeitzone(zone.strip() or "UTC"))

    def enthaelt(self, ts: datetime) -> bool:
        t = ts.astimezone(self.tz).time()
        if self.von < self.bis:
            return self.von <= t < self.bis
        return t >= self.von or t < self.bis

    def grenzen(self, tag: date) -> tuple[datetime, datetime]:
        """Anfang und Ende in UTC für die Sitzung, die an `tag` beginnt."""
        ende = tag if self.von < self.bis else tag + timedelta(days=1)
        return (datetime.combine(tag, self.von, self.tz).astimezone(timezone.utc),
                datetime.combine(ende, self.bis, self.tz).astimezone(timezone.utc))


def sitzungen_lesen(texte: Mapping[str, str]) -> dict[str, Sitzung]:
    return {name: Sitzung.lesen(name, text) for name, text in texte.items()}


@dataclass(frozen=True, slots=True)
class Spanne:
    """Hoch und Tief einer Sitzung, dazu wann sie entstanden sind."""

    high: float
    high_ts: datetime
    low: float
    low_ts: datetime


def sitzungsspanne(candles: Sequence[Candle], sitzung: Sitzung,
                   tag: date) -> Spanne | None:
    """Hoch und Tief der Sitzung; None, wenn darin keine Kerze liegt."""
    von, bis = sitzung.grenzen(tag)
    drin = [c for c in candles if von <= c.ts < bis]
    if not drin:
        return None
    hoch = max(drin, key=lambda c: c.high)
    tief = min(drin, key=lambda c: c.low)
    return Spanne(hoch.high, hoch.ts, tief.low, tief.ts)
