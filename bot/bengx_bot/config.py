"""Konfiguration. Alles, was man drehen kann, steht in einer TOML-Datei —
nichts davon ist im Code festgenagelt.
"""

from __future__ import annotations

import hashlib
import json
import tomllib
from dataclasses import dataclass, asdict, field
from datetime import time, tzinfo
from pathlib import Path
from typing import Any

from .sitzungen import Sitzung, sitzungen_lesen, zeitzone


BOT_NAMEN = ("dauerlaeufer", "swing", "kopierer", "konfluenz", "value")


@dataclass
class MarketConfig:
    symbol: str = "XAU/USD"
    pip: float = 0.1              # bei Gold üblich: 0,10 USD je Pip
    min_size: float = 0.01        # kleinste handelbare Menge in Unzen
    size_step: float = 0.01
    max_size: float = 1000.0


@dataclass
class CostConfig:
    spread_pips: float = 2.0
    slippage_pips: float = 1.0
    commission_per_unit: float = 0.0


@dataclass
class StrategyConfig:
    """Das Regelwerk des Dauerläufers."""

    trend_ema: int = 200
    trend_slope_bars: int = 20
    breakout: int = 20
    atr_period: int = 14
    adx_period: int = 14
    adx_min: float = 18.0
    min_atr_pips: float = 25.0
    max_atr_pips: float = 400.0
    stop_atr: float = 2.0
    trail_atr: float = 2.5
    partial_r: float = 1.5
    partial_fraction: float = 0.5
    time_stop_bars: int = 48
    session_start_hour: int = 7       # UTC, London-Eröffnung
    session_end_hour: int = 20        # UTC, bis in den New-Yorker Nachmittag
    friday_cutoff_hour: int = 19
    cooldown_bars: int = 12
    cooldown_after_losses: int = 2


@dataclass
class BotConfig:
    name: str = "dauerlaeufer"        # einer aus BOT_NAMEN


@dataclass
class SwingConfig:
    """Das Regelwerk des Swing-Bots: 1h-Sweep, 5m-Fortsetzung, 1m-Einstieg."""

    atr_period: int = 14
    swing_lookback_h1: int = 2        # Fraktalgröße für die Stunden-Swings
    swing_lookback_m1: int = 2        # Fraktalgröße für die Minuten-Struktur
    continuation_window_minutes: int = 120   # Sweep → Fortsetzungskerze
    trigger_window_minutes: int = 60         # Fortsetzung → BOS/FVG
    entry_window_minutes: int = 60           # scharf → Einstieg
    min_continuation_body: float = 0.5       # Körperanteil der 5m-Kerze
    min_gap_pips: float = 3.0                # kleinere Lücken ignorieren
    entry_fill: float = 0.5                  # 0 = nahe Kante, 1 = ferne Kante
    allow_pullback: bool = True
    allow_ifvg: bool = True
    stop_source: str = "structure"           # structure | sweep | fvg
    stop_buffer_pips: float = 5.0
    min_stop_pips: float = 15.0
    max_stop_pips: float = 250.0
    target_mode: str = "r"                   # r | liquidity
    target_r: float = 3.0
    partial_r: float = 1.5
    partial_fraction: float = 0.5
    trail_atr: float = 2.0
    max_hold_minutes: int = 480
    session_start_hour: int = 7
    session_end_hour: int = 20
    friday_cutoff_hour: int = 19


@dataclass
class CopyConfig:
    """Der Signal-Kopierer: woher die Signale kommen und wie streng er folgt."""

    source: str = "file"              # file | http
    path: str = "../signals.json"     # bei source = "file"
    url: str = ""                     # bei source = "http"
    timeout_seconds: float = 10.0
    entry_mode: str = "limit"         # limit = nur nahe am Originalkurs, market = sofort
    max_slippage_pips: float = 30.0   # wie weit der Kurs weg sein darf
    max_age_minutes: float = 30.0     # wie alt ein Signal sein darf
    follow_stop: bool = True          # Bens Stop übernehmen
    follow_target: bool = True        # Bens Ziel übernehmen
    fallback_stop_atr: float = 2.0    # falls kein Stop mitkommt
    min_stop_pips: float = 10.0
    max_stop_pips: float = 400.0
    close_with_source: bool = True    # mitschließen, wenn Ben schließt
    partial_fraction: float = 0.0     # 0 = kein Teilverkauf, reine Kopie
    trail_atr: float = 2.0
    max_hold_bars: int = 480
    friday_cutoff_hour: int = 19
    atr_period: int = 14


@dataclass
class KonfluenzConfig:
    """Der Konfluenz-Bot: Fibonacci trifft Volumenprofil."""

    timeframe_minutes: int = 15
    atr_period: int = 14

    # Bewegungen und Fibonacci
    fib_ratios: list[float] = field(
        default_factory=lambda: [0.5, 0.618, 0.786, 0.882])
    min_leg_atr: float = 5.0          # so weit muss der Kurs drehen
    confirm_bars: int = 2             # so lange muss das Ende stehen
    max_leg_age_bars: int = 96

    # Seitwärtsphasen und Volumenprofil
    phase_min_bars: int = 16
    phase_max_atr: float = 4.0        # Band der Schlusskurse in ATR
    profile_bins: int = 24
    value_area: float = 0.70
    profile_source: str = "leg"       # leg = Phasen in der Bewegung | recent = jüngste
    max_profiles: int = 2             # nur bei "recent": so viele jüngste Phasen
    profile_max_age_bars: int = 192
    min_volume_coverage: float = 0.8  # Anteil der Kerzen mit Volumen

    # Konfluenz
    tolerance_mode: str = "range"     # atr | range (Anteil der Bewegung)
    tolerance: float = 0.035
    zone_required: bool = False
    min_score: float = 1.0
    score_extra_level: float = 0.5    # je weiterem Volumenlevel
    score_zone: float = 1.0           # je Orderblock oder Zone
    score_fib: float = 0.5            # Level der anderen Bewegung

    # Zonen und Orderblocks
    structure_lookback: int = 2
    impulse_bars: int = 3
    impulse_atr: float = 1.5
    base_max_bars: int = 4
    zone_max_age_bars: int = 192

    # Trade
    stop_level: float = 0.882
    stop_buffer: float = 0.015        # Anteil der Bewegung
    min_rr: float = 1.2               # so ist auch das 0,5 handelbar
    min_stop_pips: float = 20.0
    max_stop_pips: float = 600.0
    breakeven_pips: float = 50.0      # dann Stop auf Einstand, 0 = aus
    partial_pips: float = 100.0       # dann ein Teil raus
    partial_fraction: float = 0.5     # so viel, 0 = kein Teilverkauf
    max_hold_bars: int = 96
    friday_cutoff_hour: int = 19      # UTC

    # Sitzungen: "von-bis Zeitzone"
    sessions: dict[str, str] = field(default_factory=lambda: {
        "asien": "00:00-08:00 UTC",
        "london": "07:00-16:00 UTC",
        "newyork": "12:00-21:00 UTC",
    })
    trade_sessions: list[str] = field(
        default_factory=lambda: ["london", "newyork"])


def uhrzeit(text: str) -> int:
    """"08:30" als Minuten seit Mitternacht."""
    h, _, m = text.partition(":")
    if not (h.isdigit() and m.isdigit() and int(h) < 24 and int(m) < 60):
        raise ValueError(f"keine Uhrzeit: {text!r} (erwartet HH:MM)")
    return int(h) * 60 + int(m)


def sendezeit(text: str) -> tuple[time, tzinfo] | None:
    """"07:30 Europe/London" als Uhrzeit und Zone; None, wenn leer."""
    if not text.strip():
        return None
    uhr, _, zone = text.strip().partition(" ")
    if not zone.strip():
        raise ValueError(f"{text!r} braucht eine Zeitzone, "
                         'z. B. "07:30 Europe/London"')
    minuten = uhrzeit(uhr)
    return time(minuten // 60, minuten % 60), zeitzone(zone.strip())


@dataclass
class ValueConfig:
    """Der Value-Bot: Volumenprofil des Tages. Uhrzeiten in New York."""

    timeframe_minutes: int = 5
    atr_period: int = 48
    price_step: float = 0.5           # USD je Preisstufe im Profil
    value_area: float = 0.70
    max_trades_per_day: int = 2
    flat_at: str = "16:45"            # Schluss dieser Kerze: alles zu

    # Ausbruch aus dem Wertbereich von Asien und London
    profile_until: str = "08:30"
    breakout_window: list[str] = field(default_factory=lambda: ["08:45", "14:00"])
    breakout_trend_atr: float = 1.0   # so weit muss der Tag schon gelaufen sein
    breakout_stop_atr: float = 3.0
    breakout_min_stop_pips: float = 25.0
    breakout_rr: float = 2.0
    breakout_max_hold_bars: int = 48

    # Rücksetzer auf ein Volumenlevel, wenn der POC wandert
    pullback_window: list[str] = field(default_factory=lambda: ["08:00", "15:00"])
    pullback_stop_atr: float = 5.0
    pullback_min_stop_pips: float = 45.0
    pullback_rr: float = 2.0
    pullback_max_hold_bars: int = 144


@dataclass
class PremarketConfig:
    """Pre-Market-Bericht für London und New York. Handelt nicht, meldet nur.

    Fenster wie in `Sitzung`: "von-bis Zeitzone". Der Handelstag beginnt um
    18:00 New York, das ist fast immer 00:00 deutscher Zeit.
    """

    timeframe_minutes: int = 15
    asia: str = "18:00-03:00 America/New_York"
    value_area: float = 0.70
    price_step: float = 0.5           # USD je Preisstufe im Profil
    live_bars: int = 100              # Profil am rechten Rand
    zone_timeframes: list[int] = field(default_factory=lambda: [30, 60])
    zone_impulse_bars: int = 3        # so schnell muss der Schub kommen
    zone_impulse_atr: float = 1.5     # so groß muss er sein
    zone_base_max_bars: int = 4       # ruhige Kerzen vor dem Schub
    zone_lookback_days: int = 10      # Handelstage, aus denen Zonen zählen
    zone_tolerance_atr: float = 0.25  # so nah gilt ein Volumenlevel als Treffer
    zone_max_height_atr: float = 1.5  # in ATR auf timeframe_minutes; höhere werden verfeinert
    zone_max_distance_atr: float = 10.0  # weiter weg vom Kurs ist heute kein Thema
    zone_min_overlap: float = 0.5     # ab diesem Anteil der kleineren gilt: dieselbe Zone
    zone_max_level_points: float = 6.0   # so viel zählen Volumenlevel höchstens
    zone_structure_bars: int = 2      # Kerzen links und rechts eines Swing-Punkts
    max_key_areas: int = 3            # je Seite im Bericht
    consolidation_min_bars: int = 16
    consolidation_max_atr: float = 4.0
    atr_period: int = 14
    max_age_minutes: int = 45         # ältere Kurse: kein Bericht, sondern Hinweis
    send_london: str = "07:30 Europe/London"      # leer = aus
    send_newyork: str = "09:00 America/New_York"  # leer = aus
    grace_minutes: int = 60           # so spät darf ein Bericht noch kommen
    image: bool = True                # Bild mitschicken, braucht Pillow
    state_file: str = "state/premarket.json"


@dataclass
class RiskConfig:
    risk_per_trade: float = 0.005     # 0,5 % des Kontos je Position
    max_positions: int = 2
    daily_loss_limit: float = 0.02    # 2 % Tagesverlust, dann Feierabend
    drawdown_halve: float = 0.08      # ab 8 % Rückgang halbe Größe
    drawdown_stop: float = 0.15       # ab 15 % Rückgang kein neuer Trade
    start_equity: float = 10000.0


@dataclass
class DataConfig:
    csv: str = "data/xauusd_h1.csv"
    timeframe_minutes: int = 60
    warmup_bars: int = 260
    timezone: str = "UTC"             # für Zeiten ohne Zone, z. B. MetaTrader


@dataclass
class LiveConfig:
    enabled: bool = False             # muss bewusst eingeschaltet werden
    broker: str = "paper"             # "paper" ist der einzige fertige Anschluss
    poll_seconds: int = 60
    retries: int = 5                  # Versuche, wenn die Kursdatei nicht lesbar ist
    retry_seconds: float = 2.0        # erste Wartezeit, danach je verdoppelt
    killswitch_file: str = "state/KILLSWITCH"
    state_dir: str = "state"
    journal: str = "state/trades.jsonl"
    signals_out: str = "../signals.json"


@dataclass
class Config:
    bot: BotConfig = field(default_factory=BotConfig)
    market: MarketConfig = field(default_factory=MarketConfig)
    costs: CostConfig = field(default_factory=CostConfig)
    strategy: StrategyConfig = field(default_factory=StrategyConfig)
    swing: SwingConfig = field(default_factory=SwingConfig)
    copy: CopyConfig = field(default_factory=CopyConfig)
    konfluenz: KonfluenzConfig = field(default_factory=KonfluenzConfig)
    value: ValueConfig = field(default_factory=ValueConfig)
    premarket: PremarketConfig = field(default_factory=PremarketConfig)
    risk: RiskConfig = field(default_factory=RiskConfig)
    data: DataConfig = field(default_factory=DataConfig)
    live: LiveConfig = field(default_factory=LiveConfig)

    @staticmethod
    def load(path: str | Path | None) -> "Config":
        if path is None:
            return Config()
        p = Path(path)
        if not p.exists():
            raise FileNotFoundError(f"Konfiguration nicht gefunden: {p}")
        with p.open("rb") as fh:
            raw = tomllib.load(fh)
        return Config.from_dict(raw)

    @staticmethod
    def from_dict(raw: dict[str, Any]) -> "Config":
        def build(cls, key):
            data = raw.get(key, {}) or {}
            known = {f for f in cls.__dataclass_fields__}
            unknown = set(data) - known
            if unknown:
                raise ValueError(f"unbekannte Einstellungen in [{key}]: {sorted(unknown)}")
            return cls(**data)

        cfg = Config(
            bot=build(BotConfig, "bot"),
            market=build(MarketConfig, "market"),
            costs=build(CostConfig, "costs"),
            strategy=build(StrategyConfig, "strategy"),
            swing=build(SwingConfig, "swing"),
            copy=build(CopyConfig, "copy"),
            konfluenz=build(KonfluenzConfig, "konfluenz"),
            value=build(ValueConfig, "value"),
            premarket=build(PremarketConfig, "premarket"),
            risk=build(RiskConfig, "risk"),
            data=build(DataConfig, "data"),
            live=build(LiveConfig, "live"),
        )
        cfg.validate()
        return cfg

    def validate(self) -> None:
        s, r, m = self.strategy, self.risk, self.market
        if self.bot.name not in BOT_NAMEN:
            raise ValueError(f"unbekannter Bot: {self.bot.name!r} "
                             f"(erlaubt: {', '.join(BOT_NAMEN)})")
        self._validate_swing()
        self._validate_copy()
        self._validate_konfluenz()
        self._validate_value()
        self._validate_premarket()
        zeitzone(self.data.timezone)
        if self.live.retries < 1 or self.live.retry_seconds < 0:
            raise ValueError("live.retries muss mindestens 1 sein, "
                             "retry_seconds nicht negativ")
        if m.pip <= 0:
            raise ValueError("market.pip muss größer als 0 sein")
        if s.breakout < 2:
            raise ValueError("strategy.breakout muss mindestens 2 sein")
        if s.stop_atr <= 0 or s.trail_atr <= 0:
            raise ValueError("Stop- und Trail-Abstand müssen größer als 0 sein")
        if not 0 < r.risk_per_trade <= 0.05:
            raise ValueError("risk.risk_per_trade muss zwischen 0 und 0,05 liegen")
        if not 0 < r.daily_loss_limit <= 0.5:
            raise ValueError("risk.daily_loss_limit muss zwischen 0 und 0,5 liegen")
        if r.drawdown_halve >= r.drawdown_stop:
            raise ValueError("drawdown_halve muss kleiner als drawdown_stop sein")
        if not 0 <= s.session_start_hour < s.session_end_hour <= 24:
            raise ValueError("Die Handelszeit muss innerhalb eines Tages liegen")
        if not 0 <= s.partial_fraction < 1:
            raise ValueError("partial_fraction muss zwischen 0 und 1 liegen")
        if r.max_positions < 1:
            raise ValueError("risk.max_positions muss mindestens 1 sein")

    def _validate_swing(self) -> None:
        w = self.swing
        if w.stop_source not in ("structure", "sweep", "fvg"):
            raise ValueError("swing.stop_source muss structure, sweep oder fvg sein")
        if w.target_mode not in ("r", "liquidity"):
            raise ValueError("swing.target_mode muss r oder liquidity sein")
        if not 0.0 <= w.entry_fill <= 1.0:
            raise ValueError("swing.entry_fill muss zwischen 0 und 1 liegen")
        if not 0.0 < w.min_continuation_body <= 1.0:
            raise ValueError("swing.min_continuation_body muss zwischen 0 und 1 liegen")
        if w.min_stop_pips >= w.max_stop_pips:
            raise ValueError("swing.min_stop_pips muss kleiner als max_stop_pips sein")
        if w.swing_lookback_h1 < 1 or w.swing_lookback_m1 < 1:
            raise ValueError("swing: die Fraktalgröße muss mindestens 1 sein")
        for name in ("continuation_window_minutes", "trigger_window_minutes",
                     "entry_window_minutes", "max_hold_minutes"):
            if getattr(w, name) < 1:
                raise ValueError(f"swing.{name} muss mindestens 1 sein")
        if not w.allow_pullback and not w.allow_ifvg:
            raise ValueError("swing: mindestens eine Einstiegsart muss erlaubt sein")
        if not 0 <= w.session_start_hour < w.session_end_hour <= 24:
            raise ValueError("swing: die Handelszeit muss innerhalb eines Tages liegen")

    def _validate_copy(self) -> None:
        c = self.copy
        if c.source not in ("file", "http"):
            raise ValueError("copy.source muss file oder http sein")
        if c.entry_mode not in ("limit", "market"):
            raise ValueError("copy.entry_mode muss limit oder market sein")
        if c.min_stop_pips >= c.max_stop_pips:
            raise ValueError("copy.min_stop_pips muss kleiner als max_stop_pips sein")
        if not 0 <= c.partial_fraction < 1:
            raise ValueError("copy.partial_fraction muss zwischen 0 und 1 liegen")
        if c.max_age_minutes < 0 or c.max_slippage_pips < 0:
            raise ValueError("copy: Alter und Slippage dürfen nicht negativ sein")
        if c.max_hold_bars < 1:
            raise ValueError("copy.max_hold_bars muss mindestens 1 sein")
        if self.bot.name == "kopierer" and c.source == "http" and not c.url:
            raise ValueError("copy.source ist \"http\", aber copy.url ist leer")

    def _validate_value(self) -> None:
        v = self.value
        for name in ("breakout_window", "pullback_window"):
            fenster = getattr(v, name)
            if len(fenster) != 2 or uhrzeit(fenster[0]) >= uhrzeit(fenster[1]):
                raise ValueError(f"value.{name} braucht Anfang und Ende")
        if not (uhrzeit(v.profile_until) <= uhrzeit(v.breakout_window[0])
                and uhrzeit(v.breakout_window[1]) <= uhrzeit(v.flat_at) < 18 * 60
                and uhrzeit(v.pullback_window[1]) <= uhrzeit(v.flat_at)):
            raise ValueError("value: erst profile_until, dann die Fenster, dann "
                             "flat_at, alles vor 18:00")
        if not 0 < v.value_area <= 1:
            raise ValueError("value.value_area muss zwischen 0 und 1 liegen")
        for name in ("timeframe_minutes", "atr_period", "price_step",
                     "max_trades_per_day", "breakout_stop_atr", "breakout_rr",
                     "breakout_min_stop_pips", "breakout_max_hold_bars",
                     "pullback_stop_atr", "pullback_rr", "pullback_min_stop_pips",
                     "pullback_max_hold_bars"):
            if getattr(v, name) <= 0:
                raise ValueError(f"value.{name} muss größer als 0 sein")

    def _validate_premarket(self) -> None:
        p = self.premarket
        for name in ("asia", "send_london", "send_newyork", "state_file"):
            if not isinstance(getattr(p, name), str):
                raise ValueError(f"premarket.{name} muss Text in "
                                 "Anführungszeichen sein")
        try:
            zeitzone("America/New_York")
            zonendaten = True
        except ValueError:      # Windows ohne tzdata: die anderen Bots laufen trotzdem
            zonendaten = False
        if zonendaten:
            try:
                Sitzung.lesen("asia", p.asia)
                sendezeit(p.send_london)
                sendezeit(p.send_newyork)
            except ValueError as exc:
                raise ValueError(f"premarket: {exc}") from exc
        if not p.state_file.strip():
            raise ValueError("premarket.state_file darf nicht leer sein")
        for name in ("timeframe_minutes", "price_step", "live_bars",
                     "zone_impulse_bars", "zone_impulse_atr", "zone_base_max_bars",
                     "zone_lookback_days", "zone_max_height_atr",
                     "zone_max_distance_atr", "zone_min_overlap",
                     "zone_structure_bars", "max_key_areas",
                     "consolidation_min_bars", "consolidation_max_atr",
                     "atr_period", "max_age_minutes", "grace_minutes"):
            if getattr(p, name) <= 0:
                raise ValueError(f"premarket.{name} muss größer als 0 sein")
        if p.grace_minutes >= 24 * 60:
            raise ValueError("premarket.grace_minutes muss unter einem Tag liegen")
        if p.timeframe_minutes != 15:
            raise ValueError("premarket.timeframe_minutes muss 15 sein, "
                             "die Kursquelle liefert nur 15-Minuten-Kerzen")
        if p.zone_tolerance_atr < 0 or p.zone_max_level_points < 0:
            raise ValueError("premarket.zone_tolerance_atr und zone_max_level_points "
                             "dürfen nicht negativ sein")
        if not 0 < p.value_area <= 1 or p.zone_min_overlap > 1:
            raise ValueError("premarket: value_area und zone_min_overlap sind "
                             "Anteile zwischen 0 und 1")
        if not p.zone_timeframes or any(
                m <= 0 or m % p.timeframe_minutes for m in p.zone_timeframes):
            raise ValueError("premarket.zone_timeframes braucht Vielfache von "
                             "timeframe_minutes")

    def _validate_konfluenz(self) -> None:
        k = self.konfluenz
        if not k.fib_ratios or not all(0 < r <= 1 for r in k.fib_ratios):
            raise ValueError("konfluenz.fib_ratios braucht Zahlen über 0 bis 1")
        if not 0 < k.stop_level <= 1.5 or k.stop_buffer < 0:
            raise ValueError("konfluenz: stop_level muss zwischen 0 und 1,5 liegen, "
                             "stop_buffer darf nicht negativ sein")
        if min(k.fib_ratios) >= k.stop_level:
            raise ValueError("konfluenz: mindestens ein Fibonacci-Level muss vor "
                             "dem stop_level liegen")
        if k.tolerance_mode not in ("atr", "range"):
            raise ValueError("konfluenz.tolerance_mode muss atr oder range sein")
        if k.profile_source not in ("leg", "recent"):
            raise ValueError("konfluenz.profile_source muss leg oder recent sein")
        if k.tolerance < 0:
            raise ValueError("konfluenz.tolerance darf nicht negativ sein")
        if not 0 < k.value_area <= 1 or not 0 <= k.min_volume_coverage <= 1:
            raise ValueError("konfluenz: value_area und min_volume_coverage "
                             "sind Anteile zwischen 0 und 1")
        for name in ("timeframe_minutes", "atr_period", "confirm_bars",
                     "max_leg_age_bars", "phase_min_bars", "max_profiles",
                     "profile_max_age_bars", "structure_lookback",
                     "impulse_bars", "base_max_bars", "zone_max_age_bars",
                     "max_hold_bars"):
            if getattr(k, name) < 1:
                raise ValueError(f"konfluenz.{name} muss mindestens 1 sein")
        if k.profile_bins < 3:
            raise ValueError("konfluenz.profile_bins muss mindestens 3 sein")
        for name in ("min_leg_atr", "phase_max_atr", "impulse_atr", "min_rr"):
            if getattr(k, name) <= 0:
                raise ValueError(f"konfluenz.{name} muss größer als 0 sein")
        if k.breakeven_pips < 0 or k.partial_pips < 0:
            raise ValueError("konfluenz.breakeven_pips und partial_pips dürfen "
                             "nicht negativ sein")
        if not 0 <= k.partial_fraction < 1:
            raise ValueError("konfluenz.partial_fraction muss zwischen 0 und 1 liegen")
        if k.partial_fraction > 0 and not 0 < k.breakeven_pips <= k.partial_pips:
            raise ValueError("konfluenz.breakeven_pips muss über 0 und höchstens "
                             "partial_pips sein, wenn ein Teil verkauft wird")
        if k.min_stop_pips >= k.max_stop_pips:
            raise ValueError("konfluenz.min_stop_pips muss kleiner als "
                             "max_stop_pips sein")
        sitzungen_lesen(k.sessions)
        fremd = set(k.trade_sessions) - set(k.sessions)
        if fremd or not k.trade_sessions:
            raise ValueError("konfluenz.trade_sessions muss Namen aus sessions "
                             f"enthalten, unbekannt: {sorted(fremd)}")

    def to_dict(self) -> dict[str, Any]:
        return {k: asdict(v) for k, v in asdict(self).items()} if False else asdict(self)

    def fingerprint(self) -> str:
        """Fingerabdruck über alles, was das Handelsergebnis beeinflusst.

        Der Live-Betrieb verlangt einen Backtest-Bericht zu genau diesem
        Fingerabdruck. Wer eine Regel ändert, muss neu nachrechnen.
        """
        relevant = {
            "bot": asdict(self.bot),
            "market": asdict(self.market),
            "costs": asdict(self.costs),
            "strategy": asdict(self.strategy),
            "swing": asdict(self.swing),
            "copy": asdict(self.copy),
            "risk": asdict(self.risk),
        }
        # Nur für den eigenen Bot: sonst würden die Freigaben und gespeicherten
        # Zustände der anderen Bots ungültig, obwohl sich dort nichts ändert.
        if self.bot.name == "konfluenz":
            relevant["konfluenz"] = asdict(self.konfluenz)
        if self.bot.name == "value":
            relevant["value"] = asdict(self.value)
        blob = json.dumps(relevant, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]
