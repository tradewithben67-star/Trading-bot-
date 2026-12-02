#!/usr/bin/env python3
"""
Erzeugt die Soundeffekte für das Werbevideo (promo.html) komplett synthetisch – keine fremden Samples, keine Rechte nötig.
  python3 sfx.py promo_sfx.wav
Die Zeitpunkte passen zu den Animationen in promo.html.
"""
import sys, wave
import numpy as np

SR = 44100
DUR = 30.0
rng = np.random.default_rng(7)
mix = np.zeros((int(SR * DUR), 2))


def env(n, a=0.01, r=0.3, shape=2.0):
    """Hüllkurve: Anstieg a Sekunden, dann Abklingen über den Rest."""
    t = np.arange(n) / SR
    up = np.clip(t / max(a, 1e-4), 0, 1)
    down = np.clip(1 - (t - a) / max(n / SR - a, 1e-4), 0, 1) ** shape
    return up * down


def bandpass_sweep(x, f0, f1, q=1.2):
    """Zeitvariabler Bandpass (Biquad) von f0 nach f1 – gibt Rauschen den 'Whoosh'-Charakter."""
    n = len(x); y = np.zeros(n); z1 = z2 = 0.0
    fs = np.geomspace(f0, f1, n)
    for i in range(n):
        w = 2 * np.pi * fs[i] / SR; al = np.sin(w) / (2 * q); cw = np.cos(w)
        b0, a0, a1, a2 = al, 1 + al, -2 * cw, 1 - al
        v = x[i] - (a1 / a0) * z1 - (a2 / a0) * z2
        y[i] = (b0 / a0) * v - (b0 / a0) * z2
        z2, z1 = z1, v
    return y


def place(sig, t, gain=1.0, pan=0.0):
    i = int(t * SR); sig = sig * gain
    if sig.ndim == 1:
        l, r = np.sqrt(0.5 * (1 - pan)), np.sqrt(0.5 * (1 + pan))
        sig = np.stack([sig * l, sig * r], 1)
    j = min(len(mix), i + len(sig))
    if i < len(mix):
        mix[i:j] += sig[: j - i]


def whoosh(dur=0.7, f0=300, f1=3500, peak=0.55):
    n = int(SR * dur)
    x = bandpass_sweep(rng.standard_normal(n), f0, f1, q=0.9)
    t = np.linspace(0, 1, n)
    e = np.where(t < peak, (t / peak) ** 2, ((1 - t) / (1 - peak)) ** 3)
    return x * e / (np.abs(x).max() + 1e-9)


def pop(f=1300, dur=0.09):
    n = int(SR * dur); t = np.arange(n) / SR
    fr = f * (1 + 0.6 * np.exp(-t * 60))
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 45)


def click(dur=0.03):
    n = int(SR * dur); t = np.arange(n) / SR
    return (rng.standard_normal(n) * 0.5 + np.sin(2 * np.pi * 3200 * t)) * np.exp(-t * 220)


def bell(freqs, dur=2.2, decay=3.0):
    n = int(SR * dur); t = np.arange(n) / SR
    s = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * decay * (1 + k * 0.6)) for k, (f, a) in enumerate(freqs))
    return s * np.clip(t / 0.004, 0, 1)


def riser(dur=2.2):
    n = int(SR * dur); t = np.arange(n) / SR
    tone = np.sin(2 * np.pi * np.cumsum(np.geomspace(180, 1400, n)) / SR) * 0.35
    noise = bandpass_sweep(rng.standard_normal(n), 400, 7000, q=0.7)
    noise /= np.abs(noise).max()
    return (tone + noise * 0.6) * (t / dur) ** 2.2


def impact(dur=2.8):
    n = int(SR * dur); t = np.arange(n) / SR
    sub = np.sin(2 * np.pi * np.cumsum(55 + 70 * np.exp(-t * 9)) / SR) * np.exp(-t * 2.2)
    hit = bandpass_sweep(rng.standard_normal(int(SR * 0.35)), 2500, 300, q=0.6)
    hit = np.pad(hit / np.abs(hit).max() * np.exp(-np.arange(len(hit)) / SR * 14), (0, n - len(hit)))
    return sub * 0.9 + hit * 0.45


def pad(dur):
    """Ruhiger, warmer Klangteppich (D-Dur-Akkord mit 9), leicht schwebend."""
    n = int(SR * dur); t = np.arange(n) / SR
    notes = [73.42, 110.0, 146.83, 185.0, 277.18, 329.63]
    s = np.zeros(n)
    for k, f in enumerate(notes):
        lfo = 1 + 0.003 * np.sin(2 * np.pi * (0.13 + 0.05 * k) * t)
        s += np.sin(2 * np.pi * f * lfo * t) * (0.55 if f < 150 else 0.3) + 0.12 * np.sin(2 * np.pi * 2 * f * t)
    s *= 0.35 + 0.15 * np.sin(2 * np.pi * 0.07 * t)
    return s / np.abs(s).max()


# ── Klangteppich: weich einblenden, beim Logo kurz anheben, am Ende ausblenden ──
bed = pad(DUR)
tt = np.arange(len(bed)) / SR
vol = np.clip(tt / 2.5, 0, 1) * np.clip((DUR - tt) / 2.0, 0, 1) * (0.10 + 0.06 * np.clip((tt - 25) / 0.5, 0, 1))
place(bed * vol, 0, 1.0)

# ── Szene 1–2: Text ──
place(bell([(1318.5, 0.5), (1975.5, 0.3), (2637, 0.15)], 2.6, 1.6), 0.25, 0.18)   # feiner Glanz bei „Gold.“
place(whoosh(0.9, 200, 2600), 0.05, 0.30, -0.2)
place(whoosh(0.7, 350, 3200), 0.75, 0.22, 0.2)
place(whoosh(0.6, 3000, 400, peak=0.3), 2.55, 0.18)
for k, t0 in enumerate([2.9, 3.25, 3.7]):
    place(whoosh(0.6, 300 + 100 * k, 3000), t0, 0.2, (-1) ** k * 0.25)
place(whoosh(0.6, 3000, 400, peak=0.3), 4.55, 0.16)

# ── Handy fährt herein + landet ──
place(whoosh(1.3, 120, 2200, peak=0.7), 4.7, 0.42)
place(impact(1.2) * 0.5, 5.75, 0.35)

# ── Signal, TP1 erreicht ──
place(pop(1500), 5.3, 0.18)
place(pop(1250), 7.4, 0.25)
place(bell([(1046.5, 0.5), (1568, 0.4), (2093, 0.25)], 1.8, 2.5), 7.45, 0.22)

# ── Bildschirmwechsel + Überschriften ──
for t0 in [9.15, 12.95, 16.75]:
    place(whoosh(0.45, 600, 4500, peak=0.4), t0, 0.22, 0.3)
place(bell([(880, 0.5), (1318.5, 0.35)], 1.6, 2.2), 9.5, 0.16)           # sanfter Morgen-Gong

# ── Alarm: zwei Töne + Zähler-Ticks ──
place(pop(1700, 0.12), 13.25, 0.2); place(pop(2100, 0.12), 13.42, 0.2)
ticks = [13.6 + 1.6 * (1 - (1 - k / 14) ** 2) for k in range(15)]
for k, t0 in enumerate(ticks):
    place(click(), t0, 0.12 + 0.01 * k, (-1) ** k * 0.2)

# ── Rechner: Tastentippen + Ergebnis ──
for t0 in [17.35, 17.5, 17.7, 17.85, 18.05]:
    place(click(0.025), t0, 0.16, 0.1)
place(pop(1100), 18.35, 0.24)
place(bell([(1567.98, 0.45), (2093, 0.35), (3136, 0.18)], 1.6, 3.0), 18.4, 0.16)  # Münz-Glanz

# ── Handy raus, „Transparent.“, Linie zeichnet sich ──
place(whoosh(0.9, 2600, 200, peak=0.25), 20.5, 0.32)
place(whoosh(0.8, 250, 3000), 20.85, 0.22)
n = int(SR * 2.0); t_ = np.arange(n) / SR
sweep = np.sin(2 * np.pi * np.cumsum(np.geomspace(330, 990, n)) / SR) * np.clip(t_ / 0.3, 0, 1) * np.clip((2.0 - t_) / 0.4, 0, 1)
place(sweep, 21.4, 0.05)
place(pop(1800), 23.4, 0.16)

# ── Riser → Logo-Impact → Text → Button ──
place(riser(2.2), 22.8, 0.26)
place(whoosh(0.6, 3000, 400, peak=0.3), 24.35, 0.15)
place(impact(2.8), 25.0, 0.62)
place(bell([(587.33, 0.5), (880, 0.4), (1174.7, 0.3), (1760, 0.15)], 3.2, 1.2), 25.02, 0.2)
place(whoosh(0.6, 300, 3200), 25.5, 0.2, -0.2)
place(whoosh(0.6, 300, 3200), 26.0, 0.16, 0.2)
place(pop(1000, 0.12), 26.75, 0.26)
place(click(), 27.25, 0.1)

# ── Hall + Mastering ──
ir_n = int(SR * 1.6)
ir = rng.standard_normal((ir_n, 2)) * np.exp(-np.arange(ir_n) / SR * 3.2)[:, None]
ir[0] = 0
wet = np.stack([np.fft.irfft(np.fft.rfft(mix[:, c], len(mix) + ir_n) * np.fft.rfft(ir[:, c], len(mix) + ir_n))[: len(mix)] for c in range(2)], 1)
wet /= np.abs(wet).max() + 1e-9
out = mix + wet * np.abs(mix).max() * 0.22
out = np.tanh(out / (np.abs(out).max() + 1e-9) * 1.4) * 0.9   # sanfter Limiter
fade = np.clip((DUR - np.arange(len(out)) / SR) / 1.0, 0, 1)[:, None]
out *= fade

with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((out * 32767).astype(np.int16).tobytes())
print('ok', sys.argv[1])
