# Tonspur für „Bens Geschichte“: Stimme (ElevenLabs) + selbst erzeugte Effekte + Lo-Fi-Musik, die zum Comeback episch wird.
#   python mix.py voice/story.mp3 out.wav
# Zeiten = Sekunden im fertigen Video (siehe Zeit-Anker in cartoon.html).
import os, sys, wave
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import make_spot as M
from make_spot import SR, whoosh, pop, click, bell, riser, impact, braam, thump, glitch, bandpass_sweep

DUR = 93.5
# Stimme: Absätze aus der ElevenLabs-Datei [von, bis, Platz im Video]
SEGMENTS = [(0, 4.3, 0.3), (4.3, 11.97, 4.6), (11.97, 19.26, 14.6), (19.26, 27.11, 22.4), (27.11, 31.58, 30.8), (31.58, 40.22, 36.8),
            (40.22, 46.2, 47.08), (46.2, 49.75, 53.64), (49.75, 61.12, 58.17), (61.12, 69.5, 72.3), (69.5, 74.8, 83.16), (74.8, 77.24, 89.12)]
N = int(SR * DUR)
rng = np.random.default_rng(5)


def lp(x, k=6):
    return np.convolve(x, np.ones(k) / k, 'same')


def put(buf, sig, t, g=1.0, pan=0.0):
    i = int(t * SR)
    if i >= len(buf): return
    j = min(len(buf), i + len(sig)); s = sig[: j - i] * g
    buf[i:j, 0] += s * (1 - max(0, pan)); buf[i:j, 1] += s * (1 + min(0, pan))


# ── Musik: Dm – Bb – F – C, 84 BPM ──
BPM = 84; BEAT = 60 / BPM; BAR = 4 * BEAT
CH = [(73.42, [146.83, 174.61, 220.0, 293.66]), (58.27, [116.54, 146.83, 174.61, 233.08]), (87.31, [174.61, 220.0, 261.63, 349.23]), (65.41, [130.81, 164.81, 196.0, 261.63])]


def section(t):
    """Wie voll die Musik an Stelle t ist."""
    if t < 14.5: return dict(pad=0.8, keys=0.7, drums=0.0, bass=0.4)
    if t < 47.0: return dict(pad=0.8, keys=0.7, drums=0.75, bass=0.8)
    if t < 53.6: return dict(pad=0.9, keys=0.8, drums=1.0, bass=1.0, hats2=True)
    if t < 63.9: return dict(pad=0.8, keys=0.7, drums=0.85, bass=0.9)
    if t < 65.2: return dict(pad=0, keys=0, drums=0, bass=0)                     # Absturz: Stille
    if t < 73.6: return dict(pad=0.55, keys=0.0, drums=0.0, bass=0.3, sad=True)   # Regen
    if t < 83.8: return dict(pad=0.8, keys=0.8, drums=0.35, bass=0.7)             # Hoffnung
    return dict(pad=1.0, keys=0.9, drums=1.2, bass=1.2, epic=True)                 # Comeback


def music():
    out = np.zeros((N, 2))
    nb = int(DUR / BEAT) + 1
    for b in range(nb):
        t = b * BEAT; S = section(t + 0.01); ci = (b // 4) % 4; root, chord = CH[ci]
        if S.get('sad'): root, chord = CH[0]
        if b % 4 == 0:   # Akkordfläche + Bass pro Takt
            n = int(SR * BAR * 1.05); tt = np.arange(n) / SR
            env = np.clip(tt / 0.4, 0, 1) * np.clip((BAR * 1.05 - tt) / 0.5, 0, 1)
            pad = sum(np.sin(2 * np.pi * f * tt * (1 + 0.003 * np.sin(2 * np.pi * 0.3 * tt + k))) for k, f in enumerate(chord)) / len(chord)
            pad = lp(pad + 0.25 * np.sin(2 * np.pi * 2 * chord[0] * tt), 10) * env
            put(out, pad, t, 0.22 * S['pad'], -0.2); put(out, pad, t + 0.012, 0.22 * S['pad'], 0.2)
            if S['bass']:
                bass = np.sin(2 * np.pi * root * tt) * np.exp(-tt * 0.6) * np.clip(tt / 0.01, 0, 1)
                put(out, np.tanh(bass * 1.5), t, 0.3 * S['bass'])
            if S.get('epic'):
                put(out, braam(BAR * 1.1, root), t, 0.14)
        if S['keys']:   # E-Piano-Arpeggio, achtel
            for h in range(2):
                f = chord[(b * 2 + h) % len(chord)] * (2 if (b + h) % 3 else 4)
                put(out, bell([(f, 1.0), (f * 2, 0.25), (f * 3.01, 0.08)], 1.2, 3.5), t + h * BEAT / 2 + 0.004 * h, 0.075 * S['keys'], 0.35 if h else -0.35)
        if S['drums']:
            d = S['drums']
            if b % 2 == 0 or S.get('epic'): put(out, M.thump(0.45), t, 0.55 * d)
            if b % 2 == 1:
                sn = bandpass_sweep(rng.standard_normal(int(SR * 0.22)), 2400, 1200, 0.7); sn = sn / np.abs(sn).max() * np.exp(-np.arange(len(sn)) / SR * 18)
                put(out, sn, t, 0.22 * d)
            for h in range(4 if S.get('hats2') or S.get('epic') else 2):
                put(out, click(0.025), t + h * BEAT / (4 if S.get('hats2') or S.get('epic') else 2), 0.05 * d, 0.3)
    # Lo-Fi-Wärme
    for c in range(2): out[:, c] = lp(out[:, c], 3)
    fade = np.clip((DUR - np.arange(N) / SR) / 1.2, 0, 1); out *= fade[:, None]
    return out


# ── Effekte ──
def wood(n=10, spread=0.7):
    s = np.zeros(int(SR * (spread + 0.3)))
    for k in range(n):
        i = int(rng.random() * spread * SR); p = pop(220 + rng.random() * 380, 0.12) * (0.6 + rng.random() * 0.5)
        s[i:i + len(p)] += p
    return s


def rain(dur):
    n = int(SR * dur); x = rng.standard_normal(n); x = x - lp(x, 4)
    drops = (rng.random(n) > 0.9995) * rng.random(n) * 3
    return (lp(x, 2) * 0.35 + lp(drops, 30)) * np.clip(np.arange(n) / SR / 0.5, 0, 1)


def ticks(dur, every):
    s = np.zeros(int(SR * dur))
    for k in range(int(dur / every)):
        c = click(0.02); i = int(k * every * SR); s[i:i + len(c)] += c * (0.8 if k % 2 else 0.5)
    return s


def sfx():
    out = np.zeros((N, 2))
    E = [
        # Titel
        (0.5, whoosh(0.9), 0.35, 0), (1.3, thump(), 0.5, 0),
        # Kindergarten
        *[(6.9 + k * 0.16, pop(170, 0.06), 0.25, -0.3) for k in range(10)],   # Trippelschritte
        (11.2, impact(1.6), 0.55, 0), (11.25, wood(12, 0.9), 0.6, 0.2), (12.05, pop(1600, 0.12), 0.3, 0.4),
        # Schule
        (16.6, whoosh(1.1, 600, 4000), 0.35, 0.3), (17.8, pop(330, 0.25), 0.7, 0.3), (17.8, thump(0.3), 0.5, 0),
        (18.1, whoosh(0.6, 800, 5000), 0.25, 0), (18.9, whoosh(0.5, 300, 1500), 0.3, 0), (20.2, thump(0.4), 0.8, 0), (20.2, impact(1.0), 0.35, 0),
        # Gymnasium
        *[(t, click(0.05), 0.5, p) for t, p in [(24.16, -0.5), (25.0, -0.2), (25.88, 0.2), (26.4, 0.5)]],
        *[(t, thump(0.2), 0.3, 0) for t in (24.16, 25.0, 25.88, 26.4)],
        (26.7, whoosh(0.6, 300, 2000), 0.3, 0.4), (27.7, thump(0.4), 0.8, 0), (27.7, impact(1.0), 0.3, 0),
        # Amerika
        (31.0, whoosh(2.3, 150, 1800, 0.45), 0.45, -0.3),
        # Der Moment
        (40.4, pop(900), 0.25, 0.3), (41.9, pop(900), 0.25, 0.3),
        (43.95, bell([(1568, 1), (2349, 0.5), (3136, 0.3)], 2.0, 2.2), 0.4, -0.3), (44.0, pop(2000, 0.15), 0.35, -0.3), (44.0, riser(0.4)[::-1], 0.2, 0),
        # Obsessed
        (47.0, ticks(1.2, 0.07), 0.35, 0.4), *[(47.4 + k * 0.1, pop(1100 + k * 90), 0.15, -0.4) for k in range(6)],
        (48.2, glitch(0.5), 0.45, 0), (48.2, impact(1.8), 0.6, 0), (48.2, braam(2.4, 41.2), 0.4, 0),
        # Lernen: Level-ups
        *[(t, bell([(f, 1), (f * 1.5, 0.5), (f * 2, 0.3)], 1.0, 4), 0.28, 0.3) for t, f in [(54.76, 784), (55.69, 880), (56.63, 988), (57.56, 1175)]],
        # Der erste Versuch
        (59.12, pop(1200), 0.25, 0), (60.25, pop(1300), 0.25, 0), (61.37, pop(1400), 0.25, 0),
        (63.1, whoosh(0.8, 3000, 200, 0.8), 0.45, 0), (63.9, impact(2.6), 0.8, 0), (63.9, glitch(0.6), 0.5, 0),
        (63.9, bandpass_sweep(rng.standard_normal(int(SR * 0.5)), 6000, 2500, 0.5) * np.exp(-np.arange(int(SR * 0.5)) / SR * 9) * 0.5, 0.6, 0),
        *[(t, thump(0.35), 0.45, 0) for t in (64.4, 66.5, 68.15)], (69.4, thump(0.5), 0.8, 0), (69.4, impact(1.5), 0.4, 0),
        # Die Lektion
        (70.9, rain(4.2) * np.clip((4.2 - np.arange(int(SR * 4.2)) / SR) / 1.5, 0, 1), 0.5, 0),
        (74.4, whoosh(0.5, 300, 1800), 0.25, 0), *[(t, pop(700, 0.07), 0.25, 0.2) for t in (75.75, 77.15, 78.75, 79.6)],
        (80.5, whoosh(0.5, 200, 2500), 0.35, 0), (80.6, thump(0.4), 0.4, 0),
        # Comeback
        (81.9, riser(1.9), 0.4, 0), (83.8, impact(2.6), 0.7, 0), (83.8, braam(3.2, 55), 0.5, 0),
        (86.4, impact(2.0), 0.5, 0), (86.4, braam(2.6, 49), 0.45, 0),
        *[(84.5 + k * 0.55, bell([(2093 + 200 * (k % 3), 1), (3136, 0.3)], 0.6, 6), 0.08, (k % 3 - 1) * 0.5) for k in range(7)],
        (88.6, whoosh(0.9), 0.35, 0), (89.0, thump(), 0.4, 0), (90.6, bell([(1047, 1), (1568, 0.6), (2093, 0.4)], 2.2, 2), 0.35, 0),
    ]
    for t, sig, g, pan in E:
        sig = np.asarray(sig, float); m = np.abs(sig).max()
        if m > 0: put(out, sig / m, t, g, pan)
    return out


def main(voice, out_path):
    bg = music() * 0.9 + sfx()
    bg /= np.abs(bg).max() + 1e-9
    seg = SEGMENTS
    M.HERE = os.path.dirname(os.path.abspath(voice))
    mix = M.add_voice({'file': os.path.basename(voice), 'segments': seg, 'duck': 0.55, 'bed': 0.62, 'room': 0.08, 'gain': 1.0}, bg)
    pcm = (np.clip(mix, -1, 1) * 32767).astype(np.int16)
    with wave.open(out_path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    print('ok', out_path)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
