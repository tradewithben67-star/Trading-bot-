#!/usr/bin/env python3
"""Rendert die Telegram-Erklärvideos im Look des Spots „Vom Entry zum Ziel“.
  python3 videos.py                      # Texte/Szenen → json/
  python3 make.py [ziel-ordner] [id …]   # alle oder einzelne Videos → ziel/<id>.mp4 (+ .cover.jpg, .thumb.jpg)
Ablauf: Bilder (film.html, 60 fps, 2 Teilbilder je Frame) → Nachbearbeitung (Bewegungsunschärfe, Glow, Körnung, Vignette)
        → Musik + Sound-Cues (synthetisch, Klangbausteine aus ../spot-linie/make.py) → ffmpeg, −14 LUFS / −1,25 dBTP.
Braucht: Node + Playwright, ffmpeg, numpy, opencv-python-headless."""
import importlib.util, json, os, subprocess, sys, tempfile, shutil, wave
from multiprocessing import Pool
import numpy as np
import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SUB, PROCS = 60, 2, 4
_spec = importlib.util.spec_from_file_location('klang', os.path.join(HERE, '..', 'spot-linie', 'make.py'))
K = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(K)   # Klangbausteine und Mastering aus dem Spot
SR, midi, tt = K.SR, K.midi, K.tt
NODE_ENV = dict(os.environ, NODE_PATH=subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip())

FRAMES_JS = r"""
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
(async () => {
  const [html, cp, out, a, b, fps, sub] = process.argv.slice(2); const cfg = JSON.parse(fs.readFileSync(cp, 'utf8'));
  const br = await chromium.launch(); const p = await br.newPage({ viewport: { width: 1080, height: 1920 } });
  p.on('pageerror', (e) => { console.error('Seitenfehler:', e.message); process.exit(1); });
  await p.addInitScript((s) => { window.TIMELINE = s; }, cfg);
  await p.goto('file://' + path.resolve(html)); await p.evaluate(() => window.READY);
  for (let f = +a; f < +b; f++) for (let k = 0; k < +sub; k++) {
    await p.evaluate((t) => window.renderAt(t), (f + 0.5 * k / +sub) / +fps);   // 180°-Verschluss
    await p.screenshot({ path: path.join(out, `${String(f).padStart(5, '0')}_${k}.jpg`), type: 'jpeg', quality: 95 });
  }
  await br.close();
})();
"""


def post(args):
    raw, out, f = args
    W, H = 1080, 1920
    img = sum(cv2.imread(os.path.join(raw, f'{f:05d}_{k}.jpg')).astype(np.float32) / 255.0 for k in range(SUB)) / SUB
    lum = img.max(axis=2, keepdims=True)
    bright = img * np.clip((lum - 0.6) / 0.35, 0, 1)
    small = cv2.resize(bright, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    glow = cv2.GaussianBlur(small, (0, 0), 5) * 0.55 + cv2.GaussianBlur(small, (0, 0), 16) * 0.45
    img = img + cv2.resize(glow, (W, H), interpolation=cv2.INTER_LINEAR) * 0.55
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); r = np.hypot((x - W / 2) / (W / 2), (y - H / 2) / (H / 2)) / 1.414
    img = img * (1 - 0.3 * np.clip((r - 0.45) / 0.55, 0, 1) ** 1.6)[..., None]
    g = cv2.GaussianBlur(np.random.default_rng(f * 7919 + 13).standard_normal((H // 2, W // 2)).astype(np.float32), (0, 0), 0.7)
    img = img + cv2.resize(g, (W, H))[..., None] * 0.014
    cv2.imwrite(os.path.join(out, f'{f:05d}.jpg'), (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 95])


def build_audio(cfg, path):
    """Musik (100 BPM, F-Dur, wie im Spot) und ein Klang für jede sichtbare Bewegung – aus den Szenenzeiten berechnet."""
    sc, END = cfg['scenes'], cfg['scenes'][-1]['t']; DUR = cfg['duration']
    N = int((DUR + 0.5) * SR); mus = np.zeros((N, 2)); sfx = np.zeros((N, 2)); cues = []
    rng = np.random.default_rng(11)

    def put(buf, sig, t, g=1.0, pan=0.0):
        i = int(round(t * SR)); j = min(N, i + len(sig))
        if i < 0 or i >= N: return
        buf[i:j, 0] += sig[: j - i] * g * np.sqrt(0.5 * (1 - pan)); buf[i:j, 1] += sig[: j - i] * g * np.sqrt(0.5 * (1 + pan))

    def fx(sig, t, g=1.0, pan=0.0, name=''):
        put(sfx, sig, t, g, pan); cues.append((round(t, 3), name))

    # ── Musik: ruhiger als der Spot, aber gleiche Welt ──
    BEAT, BAR = 0.6, 2.4
    CH = [(41, [57, 60, 64, 67]), (38, [53, 57, 60, 64]), (34, [50, 53, 57, 60]), (36, [52, 55, 60, 62])]
    stop = END - 1.2                                         # Atempause vor der Endkarte
    drums_from = sc[1]['t'] if len(sc) > 2 else 99
    lift_from = sc[max(1, len(sc) // 2)]['t']
    for b in range(int(np.ceil(stop / BAR))):
        t0 = b * BAR; root, ch = CH[b % 4]; end = min(t0 + BAR, stop)
        put(mus, K.pad([midi(n) for n in ch], end - t0 + 0.6), t0, 0.15)
        put(mus, K.sub(midi(root), end - t0), t0, 0.2)
        for bt, vel in ((0, 1.0), (1.5, 0.7), (2.5, 0.8)):
            if t0 + bt * BEAT < stop:
                for k, n in enumerate(ch): put(mus, K.keys(midi(n), 1.4, vel), t0 + bt * BEAT + k * 0.012, 0.045, (k - 1.5) * 0.25)
        for s8 in range(8):
            ts = t0 + s8 * BEAT / 2
            if ts < stop and ts >= 1.8: put(mus, K.pluck(midi(ch[(s8 * 2 + b) % 4] + 12)), ts, 0.03 if ts < lift_from else 0.04, (-1) ** s8 * 0.4)
            if ts >= lift_from and ts < stop and s8 % 2: put(mus, K.pluck(midi(ch[(s8 + b) % 4] + 24), 0.5), ts, 0.018, 0.5)
    tb = np.ceil(drums_from / BEAT) * BEAT
    while tb < stop:                                         # weicher Puls ab der zweiten Szene
        j = int(round(tb / BEAT))
        put(mus, K.kick(), tb, 0.36 if j % 2 == 0 else 0.22)
        if j % 4 == 2: put(mus, K.clap(), tb, 0.06, 0.05)
        put(mus, K.hat(), tb + BEAT / 2, 0.045, 0.3)
        tb += BEAT
    sw = K.pad([midi(n) for n in (57, 60, 64, 67, 72)], 1.2)[::-1] * np.linspace(0, 1, int(1.2 * SR)) ** 2
    put(mus, sw, END - 1.2, 0.3)
    hero = [41, 53, 57, 60, 64, 67, 72]                      # Endkarte: voller warmer Akkord + tiefer Schlag
    put(mus, K.pad([midi(n) for n in hero], DUR - END + 0.4) * np.exp(-tt(DUR - END + 0.4) * 0.35), END, 0.24)
    for k, n in enumerate(hero[1:]): put(mus, K.keys(midi(n), 4.0, 1.0), END + k * 0.008, 0.055, (k - 3) * 0.15)
    put(mus, K.sub(midi(29), 3.8) * np.exp(-tt(3.8) * 0.8), END, 0.3)
    put(mus, K.impact(2.6, 1.1), END, 0.36)

    # ── Intro: Einschlag ins Logo ──
    fx(K.riser(0.17), 0.0, 0.22, 0.3, 'Streifen')
    fx(K.impact(1.8), 0.17, 0.5, 0, 'Einschlag'); fx(K.thud(), 0.17, 0.35, 0, 'Sub')
    for k in range(10): fx(K.chime([96 + int(rng.integers(0, 8))], 0.4, 9), 0.19 + k * 0.03 + rng.uniform(0, .02), 0.022, rng.uniform(-.8, .8), 'Splitter')
    fx(K.shimmer(0.48, 3200), 0.22, 0.14, -0.3, 'Licht läuft a→z'); fx(K.chime([84, 88, 91], 1.4, 3), 0.67, 0.045, 0.2, 'Logo ruht')
    fx(K.whoosh(0.5, 800, 3500, 0.5), 1.15, 0.14, 0, 'Logo hebt ab'); fx(K.shimmer(0.9, 2200), 1.3, 0.07, 0.3, 'Licht wird Unterstreichung')

    up = [72, 74, 76, 79, 81, 84]
    for i, s in enumerate(sc):
        t0, typ = s['t'], s['type']
        if typ == 'end': continue
        fx(K.whoosh(0.45, 1500, 600, 0.3), t0 - 0.05, 0.08, -0.3, 'Schrift')
        if typ == 'hero':
            if i > 0: fx(K.shimmer(0.8, 2400), t0 + 0.75, 0.07, 0.2, 'Unterstreichung')
            fx(K.tick(2400), t0 + 1.55, 0.06, 0.4, 'Haken')
        if typ == 'stat':
            fx(K.thud(), t0 + 0.15, 0.25, 0, 'Zahl'); fx(K.shimmer(0.8, 2400), t0 + 0.75, 0.07, 0.2, 'Unterstreichung')
        if typ == 'bento':
            for k in range(len(s['cards'])): fx(K.click(), t0 + 0.45 + k * 0.16, 0.05, (-1) ** k * 0.3, 'Karte')
        if typ == 'list':
            for k in range(len(s['items'])):
                tk = t0 + 0.5 + k * s.get('step', 0.3); fx(K.click(), tk, 0.04, 0.2, 'Zeile'); fx(K.chime([up[k % 6]], 0.9, 4), tk, 0.025, 0.3, 'Ton')
        if typ == 'steps':
            for k in range(len(s['items'])):
                tk = t0 + 0.5 + k * 0.45; fx(K.thud(), tk, 0.1, 0, 'Schritt'); fx(K.chime([up[k * 2 % 6]], 1.1, 3.5), tk, 0.04, 0.2, 'Ton')
        if typ == 'timeline':
            st = s.get('step', 0.9); fx(K.shimmer(st * (len(s['items']) - 1) + 0.4, 2000), t0 + 0.5, 0.05, -0.2, 'Licht läuft die Schiene')
            for k in range(len(s['items'])): fx(K.chime([up[k % 6]], 1.0, 3.5), t0 + 0.5 + k * st, 0.035, 0.3, 'Punkt')
        if typ == 'phone':
            fx(K.whoosh(0.5, 300, 1800, 0.85), t0 + 0.45, 0.16, 0, 'Handy steigt'); fx(K.thud(), t0 + 0.95, 0.3, 0, 'Handy landet'); fx(K.click(), t0 + 0.96, 0.06, 0, 'Glas')
            for f in s.get('focus', []):
                fx(K.chime([84, 91], 0.9, 4), t0 + f['at'], 0.04, 0.3, 'Fokus'); fx(K.whoosh(0.35, 1200, 600, 0.3), t0 + f['at'] + 0.15, 0.05, -0.3, 'Überschrift')
            if s['screen'] in ('updates', 'recap', 'join', 'topics', 'poll'):
                for k in range(3): fx(K.tick(3200 + 300 * k), t0 + 0.9 + k * 0.6, 0.035, 0.3, 'Nachricht')
            if s['screen'] == 'poll':
                for k in range(10): fx(K.tick(2600 + 120 * k), t0 + 1.0 + k * 0.14, 0.03, 0.2, 'Umfrage zählt')
        if i + 2 < len(sc):                                   # Übergang: Lichtstreifen quer durchs Bild
            fx(K.whoosh(0.9, 500, 5000, 0.5), s['end'] + 0.02, 0.13, -0.3 if i % 2 else 0.3, 'Lichtstreifen'); fx(K.shimmer(0.7, 2800), s['end'] + 0.15, 0.05, 0, 'Glanz')
        elif i + 2 == len(sc):
            fx(K.whoosh(END - s['end'], 400, 6000, 0.95), s['end'], 0.14, 0, 'Streifen zur Endkarte')
    # Endkarte (auf den Schlag nichts außer dem Helden-Schlag)
    fx(K.whoosh(0.5, 1200, 500, 0.3), END + 0.5, 0.06, 0, 'Wortmarke'); fx(K.click(), END + 0.85, 0.05, 0, 'Pill'); fx(K.chime([96], 1.6, 2.2), END + 1.0, 0.05, 0, 'Badge')
    print(f'  {len(cues)} Sound-Cues', flush=True)

    mix = mus + sfx * 0.9
    t = np.arange(N) / SR; mix *= (np.clip((DUR + 0.2 - t) / 1.2, 0, 1))[:, None]
    mix /= np.abs(mix).max() + 1e-9
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 0.9 * 32767).astype('<i2').tobytes())


def render(vid, outdir):
    cfgp = os.path.join(HERE, 'json', f'{vid}.json'); cfg = json.load(open(cfgp))
    tmp = tempfile.mkdtemp(prefix=f'{vid}-'); raw, fin = os.path.join(tmp, 'raw'), os.path.join(tmp, 'fin'); os.makedirs(raw); os.makedirs(fin)
    js = os.path.join(tmp, 'frames.cjs'); open(js, 'w').write(FRAMES_JS)
    n = int(round(cfg['duration'] * FPS)); cuts = [round(n * k / PROCS) for k in range(PROCS + 1)]
    print(f'{vid}: {n} Frames × {SUB} Teilbilder …', flush=True)
    ps = [subprocess.Popen(['node', js, os.path.join(HERE, 'film.html'), cfgp, raw, str(cuts[k]), str(cuts[k + 1]), str(FPS), str(SUB)], env=NODE_ENV) for k in range(PROCS)]
    if any(p.wait() for p in ps): raise SystemExit(f'{vid}: Rendern fehlgeschlagen')
    print(f'{vid}: Nachbearbeitung …', flush=True)
    with Pool(PROCS) as pool: pool.map(post, [(raw, fin, f) for f in range(n)], chunksize=8)
    shutil.rmtree(raw)
    wav, mwav = os.path.join(tmp, 'mix.wav'), os.path.join(tmp, 'master.wav')
    build_audio(cfg, wav); K.master(wav, mwav)
    out = os.path.join(outdir, f'{vid}.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', os.path.join(fin, '%05d.jpg'), '-i', mwav,
                    '-c:v', 'libx264', '-preset', 'slow', '-crf', '19', '-maxrate', '6M', '-bufsize', '12M', '-pix_fmt', 'yuv420p', '-profile:v', 'high',
                    '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
    # Vorschaubild für Telegram: die erste Szene mit fertiger Unterstreichung
    cov = os.path.join(fin, f'{int(round((cfg["scenes"][0]["t"] + 2.2) * FPS)):05d}.jpg')
    shutil.copy(cov, out[:-4] + '.cover.jpg')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', cov, '-vf', 'scale=180:320', '-q:v', '4', out[:-4] + '.thumb.jpg'], check=True)
    shutil.rmtree(tmp); print(f'✓ {vid}  {cfg["duration"]:.1f} s  {os.path.getsize(out) / 1e6:.1f} MB  → {out}', flush=True)


if __name__ == '__main__':
    outdir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'out'); os.makedirs(outdir, exist_ok=True)
    ids = sys.argv[2:] or sorted(f[:-5] for f in os.listdir(os.path.join(HERE, 'json')) if f.endswith('.json'))
    for v in ids: render(v, outdir)
