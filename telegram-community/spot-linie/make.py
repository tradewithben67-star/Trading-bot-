#!/usr/bin/env python3
"""„Vom Entry zum Ziel“ – Spot für den Telegram-Kanal, komplett in Code.
  python3 make.py [ziel-ordner] [v|h …]     v = 9:16 (1080×1920), h = 16:9 (1920×1080)
Ablauf: Bilder (spot.html, 4 Teilbilder je Frame) → Nachbearbeitung (Bewegungsunschärfe, Glow, Körnung, Vignette; numpy/OpenCV)
        → Musik + Sound-Cues (synthetisch) → optional Sprecher (vo/01.wav … 08.wav) → ffmpeg, 60 fps, −14 LUFS / −1,25 dBTP.
Braucht: Node + Playwright, ffmpeg, numpy, opencv-python-headless."""
import json, os, subprocess, sys, tempfile, shutil, wave
from multiprocessing import Pool
import numpy as np
import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SUB, PROCS, SR = 60, 4, 4, 48000
DUR = 21.2
TYPED = ['🟢 BUY · XAU/USD', '📍 Entry 4147 – 4153', '🛑 Stop 4140', '🎯 Ziel 4165 · 4180', '💡 Retest nach Ausbruch']
TYPE_A, TYPE_B = 5.0, 6.0
# Sprecher-Slots (Startzeit, Text) – Datei vo/NN.wav wird an dieser Stelle eingesetzt, Musik darunter ≥ 12 dB leiser
VO = [(0.50, 'Gold bewegt sich. Jeden Tag.'), (2.67, 'Die Frage ist nur: Hast du einen Plan?'), (5.40, 'Entry, Stop, Ziel – vor jedem Trade.'),
      (7.40, 'Und dann: live begleitet.'), (10.20, 'Ehrlich. Auch wenn es mal nicht klappt.'), (13.50, 'Alles, was du brauchst –'),
      (15.10, 'vom Entry zum Ziel.'), (17.50, 'GoldTraderBen.')]
FORMATS = {'v': (1080, 1920), 'h': (1920, 1080)}
NODE_ENV = dict(os.environ, NODE_PATH=subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip())

FRAMES_JS = r"""
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
(async () => {
  const [html, sp, out, a, b, fps, sub] = process.argv.slice(2); const spec = JSON.parse(fs.readFileSync(sp, 'utf8'));
  const br = await chromium.launch(); const p = await br.newPage({ viewport: { width: spec.W, height: spec.H } });
  p.on('pageerror', (e) => { console.error('Seitenfehler:', e.message); process.exit(1); });
  await p.addInitScript((s) => { window.SPEC = s; }, spec);
  await p.goto('file://' + path.resolve(html)); await p.evaluate(() => window.READY);
  for (let f = +a; f < +b; f++) for (let k = 0; k < +sub; k++) {
    // 180°-Verschluss: Teilbilder über die erste Hälfte des Frames
    await p.evaluate((t) => window.renderAt(t), (f + 0.5 * k / +sub) / +fps);
    await p.screenshot({ path: path.join(out, `${String(f).padStart(5, '0')}_${k}.jpg`), type: 'jpeg', quality: 95 });
  }
  await br.close();
})();
"""


# ── Nachbearbeitung ──
_VIG = {}


def post(args):
    raw, out, f, W, H = args
    acc = None
    for k in range(SUB):
        im = cv2.imread(os.path.join(raw, f'{f:05d}_{k}.jpg')).astype(np.float32) / 255.0
        acc = im if acc is None else acc + im
    img = acc / SUB                                                           # Bewegungsunschärfe
    lum = img.max(axis=2, keepdims=True)
    bright = img * np.clip((lum - 0.55) / 0.35, 0, 1)                         # nur helle Stellen glühen
    small = cv2.resize(bright, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    glow = cv2.GaussianBlur(small, (0, 0), 5) * 0.55 + cv2.GaussianBlur(small, (0, 0), 16) * 0.45
    img = img + cv2.resize(glow, (W, H), interpolation=cv2.INTER_LINEAR) * 0.7
    if (W, H) not in _VIG:
        y, x = np.mgrid[0:H, 0:W].astype(np.float32); r = np.hypot((x - W / 2) / (W / 2), (y - H / 2) / (H / 2)) / 1.414
        _VIG[(W, H)] = (1 - 0.32 * np.clip((r - 0.45) / 0.55, 0, 1) ** 1.6)[..., None]
    img = img * _VIG[(W, H)]
    rng = np.random.default_rng(f * 7919 + 13)
    g = cv2.GaussianBlur(rng.standard_normal((H // 2, W // 2)).astype(np.float32), (0, 0), 0.7)
    img = img + cv2.resize(g, (W, H))[..., None] * 0.016                       # feine Körnung
    cv2.imwrite(os.path.join(out, f'{f:05d}.jpg'), (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 96])


# ── Klang (alles synthetisch) ──
rng = np.random.default_rng(3)
midi = lambda n: 440.0 * 2 ** ((n - 69) / 12)


def tt(d): return np.arange(int(d * SR)) / SR


def lp(x, fc):   # einfacher Tiefpass über FFT
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X /= np.sqrt(1 + (f / fc) ** 4); return np.fft.irfft(X, len(x))


def bp(x, fc, q=1.2):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X *= np.exp(-((np.log((f + 1) / fc)) ** 2) * q * 2); return np.fft.irfft(X, len(x))


def keys(f, d=1.6, vel=1.0):   # Filz-Piano: weicher Anschlag, wenige Obertöne
    t = tt(d); s = sum(np.sin(2 * np.pi * f * h * t * (1 + 0.0004 * h)) / h ** 2.4 * np.exp(-t * (1.8 + 0.9 * h)) for h in range(1, 7))
    s += 0.06 * rng.standard_normal(len(t)) * np.exp(-t * 90)          # Filz-Geräusch beim Anschlag
    return s * np.clip(t / 0.008, 0, 1) * vel


def pluck(f, d=0.9):
    t = tt(d); return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t) * np.exp(-t * 9)) * np.exp(-t * 6) * np.clip(t / 0.003, 0, 1)


def pad(fs, d):
    t = tt(d); s = np.zeros(len(t))
    for f in fs:
        for det in (-0.004, 0, 0.005):
            s += sum(np.sin(2 * np.pi * f * (1 + det) * h * t + rng.uniform(0, 6)) / h ** 2 for h in range(1, 5))
    return lp(s, 1800) * np.clip(t / 0.6, 0, 1) * np.clip((d - t) / 0.8, 0, 1) / len(fs)


def sub(f, d):
    t = tt(d); return np.sin(2 * np.pi * f * t) * np.clip(t / 0.03, 0, 1) * np.clip((d - t) / 0.2, 0, 1)


def kick():
    t = tt(0.45); return np.sin(2 * np.pi * np.cumsum(46 + 90 * np.exp(-t * 30)) / SR) * np.exp(-t * 7.5)


def clap():
    t = tt(0.22); n = rng.standard_normal(len(t)); e = sum(np.exp(-np.clip(t - o, 0, None) * 60) * (t >= o) for o in (0, 0.011, 0.022)) + np.exp(-t * 14) * 0.6
    return bp(n, 1500, 0.8) * e


def hat(open_=False):
    t = tt(0.3 if open_ else 0.06); n = rng.standard_normal(len(t)); n = np.diff(n, prepend=0)
    return lp(n, 14000) * np.exp(-t * (9 if open_ else 70))


def whoosh(d=0.6, f0=300, f1=3000, peak=0.6):
    n = rng.standard_normal(int(d * SR)); t = np.linspace(0, 1, len(n)); out = np.zeros(len(n)); K = 24
    for i in range(K):   # gleitendes Bandpass in Stücken
        a, b = i * len(n) // K, (i + 1) * len(n) // K; fc = f0 * (f1 / f0) ** (i / (K - 1)); out[a:b] = bp(n, fc, 1.5)[a:b]
    e = np.where(t < peak, (t / peak) ** 2, ((1 - t) / (1 - peak)) ** 2.5); return out / (np.abs(out).max() + 1e-9) * e


def tick(f=4200):
    t = tt(0.018); return (np.sin(2 * np.pi * f * t) * 0.6 + rng.standard_normal(len(t)) * 0.4) * np.exp(-t * 320)


def click():
    t = tt(0.035); return (rng.standard_normal(len(t)) * 0.5 + np.sin(2 * np.pi * 2400 * t)) * np.exp(-t * 180)


def chime(notes, d=1.6, decay=2.4):
    t = tt(d); return sum(np.sin(2 * np.pi * midi(n) * t) * np.exp(-t * decay * (1 + k * .3)) * (t >= 0) for k, n in enumerate(notes)) * np.clip(t / 0.004, 0, 1)


def impact(d=1.6, depth=1.0):
    t = tt(d); s = np.sin(2 * np.pi * np.cumsum(38 + 80 * np.exp(-t * 12)) / SR) * np.exp(-t * 2.6)
    n = lp(rng.standard_normal(len(t)), 2500) * np.exp(-t * 16); return s * depth + n * 0.35


def thud():
    t = tt(0.35); return np.sin(2 * np.pi * np.cumsum(70 + 60 * np.exp(-t * 40)) / SR) * np.exp(-t * 14) + lp(rng.standard_normal(len(t)), 900) * np.exp(-t * 40) * .5


def shimmer(d=0.5, f=2600):
    t = tt(d); n = bp(rng.standard_normal(len(t)), f, 3) ; s = sum(np.sin(2 * np.pi * f * r * t) for r in (1, 1.5, 2.01)) * 0.15
    return (n / (np.abs(n).max() + 1e-9) * 0.6 + s) * np.sin(np.pi * np.linspace(0, 1, len(t))) ** 1.5


def riser(d=0.6):
    t = tt(d); s = np.sin(2 * np.pi * np.cumsum(np.geomspace(200, 1800, len(t))) / SR) * 0.3 + whoosh(d, 400, 7000, 0.95) * 0.7
    return s * (t / d) ** 2


def build_audio(path, vo_dir=None):
    N = int((DUR + 0.5) * SR); mus = np.zeros((N, 2)); sfx = np.zeros((N, 2)); cues = []

    def put(buf, sig, t, g=1.0, pan=0.0):
        i = int(round(t * SR)); j = min(N, i + len(sig))
        if i < 0 or i >= N: return
        buf[i:j, 0] += sig[: j - i] * g * np.sqrt(0.5 * (1 - pan)); buf[i:j, 1] += sig[: j - i] * g * np.sqrt(0.5 * (1 + pan))

    def fx(sig, t, g=1.0, pan=0.0, name=''):
        put(sfx, sig, t, g, pan); cues.append((round(t, 3), name))

    # Musik: warm, optimistisch, 100 BPM, F-Dur (Takt = 2,4 s)
    BEAT, BAR = 0.6, 2.4
    CH = [(41, [57, 60, 64, 67]), (38, [53, 57, 60, 64]), (34, [50, 53, 57, 60]), (36, [52, 55, 60, 62])]
    for b in range(7):                                   # 0 … 16,8 s
        t0 = b * BAR; root, ch = CH[b % 4]; end = min(t0 + BAR, 16.5)
        if t0 >= 16.5: break
        put(mus, pad([midi(n) for n in ch], end - t0 + 0.6), t0, 0.16)
        put(mus, sub(midi(root), end - t0), t0, 0.22)
        for bt, vel in ((0, 1.0), (1.5, 0.7), (2.5, 0.8)):   # Filz-Piano auf 1, 2+ und 3+
            if t0 + bt * BEAT < 16.5:
                for k, n in enumerate(ch): put(mus, keys(midi(n), 1.4, vel), t0 + bt * BEAT + k * 0.012, 0.05, (k - 1.5) * 0.25)
        for s8 in range(8):                              # Plucks in Achteln
            ts = t0 + s8 * BEAT / 2
            if ts < 16.5: put(mus, pluck(midi(ch[(s8 * 2 + b) % 4] + 12)), ts, 0.035 if ts < 12 else 0.05, (-1) ** s8 * 0.4)
            if ts >= 12.0 and ts < 16.5 and s8 % 2: put(mus, pluck(midi(ch[(s8 + b) % 4] + 24), 0.5), ts, 0.025, 0.5)   # Lift: höhere Lage
    for j in range(int((16.5 - 7.2) / BEAT)):            # Drums ab dem Drop (7,20)
        tb = 7.2 + j * BEAT
        put(mus, kick(), tb, 0.55)
        if j % 2: put(mus, clap(), tb, 0.12, 0.05)
        put(mus, hat(), tb + BEAT / 2, 0.07, 0.3); put(mus, hat(), tb, 0.035, -0.3)
        if tb >= 12.0: put(mus, hat(True), tb + BEAT / 2, 0.016, 0.2)
    put(mus, whoosh(1.2, 500, 9000, 0.98), 10.8, 0.06)     # Anlauf zum Lift
    # Atempause vor dem Helden: nur ein rückwärts laufender Schwell
    sw = pad([midi(n) for n in (57, 60, 64, 67, 72)], 1.4)[::-1] * np.linspace(0, 1, int(1.4 * SR)) ** 2
    put(mus, sw, 16.8 - 1.4, 0.32)
    # Held (16,80): voller warmer Akkord + tiefer Schlag, klingt unter der Endkarte aus
    hero_ch = [41, 53, 57, 60, 64, 67, 72]
    put(mus, pad([midi(n) for n in hero_ch], 4.4) * np.exp(-tt(4.4) * 0.35), 16.8, 0.26)
    for k, n in enumerate(hero_ch[1:]): put(mus, keys(midi(n), 4.0, 1.0), 16.8 + k * 0.008, 0.06, (k - 3) * 0.15)
    put(mus, sub(midi(29), 3.8) * np.exp(-tt(3.8) * 0.8), 16.8, 0.35)
    put(mus, impact(2.6, 1.2), 16.8, 0.42)

    # Sound-Cues: jede sichtbare Bewegung hat einen Klang
    fx(riser(0.17), 0.0, 0.25, 0.3, 'Streifen')
    fx(impact(1.8), 0.17, 0.55, 0, 'SLAM'); fx(thud(), 0.17, 0.4, 0, 'Sub'); fx(whoosh(0.3, 6000, 1500, 0.1), 0.17, 0.12, 0, 'Splitter')
    for k in range(12): fx(chime([96 + int(rng.integers(0, 8))], 0.4, 9), 0.19 + k * 0.03 + rng.uniform(0, .02), 0.025, rng.uniform(-.8, .8), 'Splitter')
    fx(shimmer(0.48, 3200), 0.22, 0.16, -0.3, 'Licht läuft a→z'); fx(chime([84, 88, 91], 1.4, 3), 0.67, 0.05, 0.2, 'Logo ruht')
    fx(whoosh(0.5, 800, 3500, 0.5), 1.55, 0.16, 0, 'Logo hebt ab'); fx(shimmer(0.4, 2200), 1.62, 0.09, 0.3, 'Licht-Kopie löst sich')
    fx(whoosh(0.35, 300, 1800, 0.85), 2.05, 0.2, 0, 'Handy steigt'); fx(thud(), 2.40, 0.38, 0, 'Handy landet'); fx(click(), 2.41, 0.08, 0, 'Glas')
    fx(whoosh(0.45, 1500, 600, 0.3), 2.5, 0.08, -0.4, 'Schrift')
    for k in range(14): fx(tick(3000 + 200 * (k % 3)), 2.5 + k * 0.145, 0.05, 0.3, 'Kurs-Tick')
    fx(whoosh(0.35, 900, 4000, 0.6), 4.78, 0.12, 0.3, 'Entry-Linie zieht')
    for t0 in (5.0, 5.25, 5.45): fx(click(), t0, 0.06, 0.2, 'Ebene')
    fx(whoosh(0.45, 1500, 600, 0.3), 4.95, 0.08, -0.4, 'Schrift')
    nchar = sum(len(l) for l in TYPED)
    for k in range(nchar): fx(tick(3600 + rng.uniform(-400, 400)), TYPE_A + (TYPE_B - TYPE_A) * k / nchar, 0.035, rng.uniform(-.2, .2), 'Tipp')
    fx(click(), 6.03, 0.14, 0, 'Senden'); fx(chime([77, 84], 1.2, 3.5), 6.05, 0.07, 0, 'Erfolg')
    fx(riser(0.6), 6.6, 0.22, 0, 'Flug durch den Bildschirm'); fx(whoosh(0.5, 400, 6000, 0.9), 6.7, 0.18, 0, 'Flug')
    fx(impact(1.2, 0.7), 7.2, 0.3, 0, 'Drop'); fx(whoosh(0.9, 2500, 400, 0.3), 7.22, 0.15, -0.3, 'Kamera schwenkt')
    fx(whoosh(0.45, 1500, 600, 0.3), 7.55, 0.07, -0.4, 'Schrift')
    fx(chime([79, 83, 86], 1.4, 3), 8.6, 0.09, 0.3, 'TP1'); fx(whoosh(0.3, 1200, 3500, 0.4), 8.58, 0.08, 0.3, 'Karte')
    fx(whoosh(0.4, 2500, 900, 0.3), 8.75, 0.07, -0.3, 'Stop rückt nach')
    fx(chime([84, 88, 91, 96], 1.6, 2.6), 9.6, 0.1, 0.3, 'TP2'); fx(whoosh(0.3, 1200, 3500, 0.4), 9.58, 0.08, 0.3, 'Karte')
    fx(whoosh(0.7, 3000, 300, 0.4), 9.62, 0.14, 0, 'Abtauchen')
    fx(shimmer(0.85, 2400), 10.02, 0.12, -0.2, 'Licht umrundet Recap'); fx(thud(), 10.83, 0.2, 0, 'Linie landet'); fx(shimmer(0.4, 1400), 11.2, 0.06, 0.3, 'Abkühlen')
    fx(whoosh(0.45, 1500, 600, 0.3), 10.4, 0.08, -0.4, 'Schrift')
    fx(chime([88, 83], 0.8, 5), 12.0, 0.1, 0.4, 'Benachrichtigung'); fx(whoosh(0.3, 900, 2500, 0.5), 11.95, 0.06, 0.4, 'Banner')
    fx(whoosh(0.4, 1200, 4000, 0.5), 13.0, 0.06, 0.4, 'Banner weg'); fx(whoosh(0.5, 2000, 300, 0.4), 12.9, 0.12, 0, 'Übergang')
    fx(whoosh(0.5, 1500, 600, 0.3), 13.3, 0.1, -0.2, 'Schrift'); fx(shimmer(0.5, 3000), 13.85, 0.06, 0.2, 'Buchstaben werden weiß')
    fx(whoosh(0.5, 600, 2500, 0.6), 14.55, 0.1, 0, 'Neu formen')
    fx(whoosh(0.8, 500, 5000, 0.85), 15.2, 0.16, -0.3, 'Pfeil läuft'); fx(tick(2400), 16.0, 0.12, 0.4, 'Haken')
    # 16,80: nichts außer dem Helden-Schlag in ±60 ms
    fx(whoosh(0.5, 1200, 500, 0.3), 17.35, 0.06, 0, 'Wortmarke'); fx(whoosh(0.7, 3000, 400, 0.4), 18.6, 0.08, 0, 'Unschärfe')
    fx(chime([96], 1.6, 2.2), 19.15, 0.07, 0, 'Punkt'); fx(click(), 19.95, 0.05, 0, 'Pill')
    print(f'  {len(cues)} Sound-Cues')

    # optional: Sprecher, Musik darunter ≥ 12 dB leiser
    voice = np.zeros((N, 2))
    if vo_dir and os.path.isdir(vo_dir):
        for k, (t0, _) in enumerate(VO):
            f = os.path.join(vo_dir, f'{k + 1:02d}.wav')
            if os.path.exists(f):
                x = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
                put(voice, np.frombuffer(x, np.float32).astype(float), t0, 1.0)
    env = np.convolve(np.abs(voice[:, 0]), np.ones(2400) / 2400, mode='same')
    duck = 1 - 0.78 * np.clip(env / (env.max() + 1e-9) * 6, 0, 1)   # bis −13 dB unter Worten
    mix = mus * duck[:, None] + sfx * (0.8 + 0.2 * duck[:, None]) + voice * 1.4
    t = np.arange(N) / SR; mix *= np.clip((DUR + 0.3 - t) / 0.8, 0, 1)[:, None]
    mix /= np.abs(mix).max() + 1e-9
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 0.9 * 32767).astype('<i2').tobytes())
    json.dump(cues, open(path + '.cues.json', 'w'), ensure_ascii=False)


def master(wav, out_wav):   # zwei Durchgänge: genau −14 LUFS, −1,25 dBTP
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', wav, '-af', 'loudnorm=I=-14:TP=-1.25:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    m = json.loads(r[r.rindex('{'):r.rindex('}') + 1])
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-af',
                    f"loudnorm=I=-14:TP=-1.25:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true",
                    '-ar', str(SR), out_wav], check=True)


def render(fmt, outdir):
    W, H = FORMATS[fmt]
    tmp = tempfile.mkdtemp(prefix=f'linie-{fmt}-'); raw, fin = os.path.join(tmp, 'raw'), os.path.join(tmp, 'fin'); os.makedirs(raw); os.makedirs(fin)
    spec = os.path.join(tmp, 'spec.json'); json.dump({'W': W, 'H': H, 'typed': TYPED, 'typeA': TYPE_A, 'typeB': TYPE_B, 'duration': DUR}, open(spec, 'w'), ensure_ascii=False)
    js = os.path.join(tmp, 'frames.cjs'); open(js, 'w').write(FRAMES_JS)
    n = int(round(DUR * FPS)); cuts = [round(n * k / PROCS) for k in range(PROCS + 1)]
    print(f'{fmt}: {n} Frames × {SUB} Teilbilder …', flush=True)
    ps = [subprocess.Popen(['node', js, os.path.join(HERE, 'spot.html'), spec, raw, str(cuts[k]), str(cuts[k + 1]), str(FPS), str(SUB)], env=NODE_ENV) for k in range(PROCS)]
    if any(p.wait() for p in ps): raise SystemExit('Rendern fehlgeschlagen')
    print(f'{fmt}: Nachbearbeitung …', flush=True)
    with Pool(PROCS) as pool: pool.map(post, [(raw, fin, f, W, H) for f in range(n)], chunksize=8)
    shutil.rmtree(raw)
    wav, mwav = os.path.join(tmp, 'mix.wav'), os.path.join(tmp, 'master.wav')
    build_audio(wav, os.path.join(HERE, 'vo')); master(wav, mwav)
    out = os.path.join(outdir, f'vom-entry-zum-ziel-{"9x16" if fmt == "v" else "16x9"}.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', os.path.join(fin, '%05d.jpg'), '-i', mwav,
                    '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-r', str(FPS),
                    '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', out], check=True)
    shutil.copy(wav + '.cues.json', os.path.join(outdir, 'cues.json'))
    shutil.rmtree(tmp); print(f'✓ {out}  {os.path.getsize(out) / 1e6:.1f} MB', flush=True)


if __name__ == '__main__':
    outdir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'out'); os.makedirs(outdir, exist_ok=True)
    for fmt in (sys.argv[2:] or ['v', 'h']): render(fmt, outdir)
