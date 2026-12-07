#!/usr/bin/env python3
"""Rendert die Telegram-Erklärvideos (Apple-Look) inkl. ruhiger, synthetischer Hintergrundmusik.
  python3 videos.py                       # Konfigurationen bauen (json/)
  python3 render.py [ziel-ordner] [id …]  # alle oder einzelne Videos rendern
Braucht: Node + Playwright, ffmpeg, numpy."""
import json, os, subprocess, sys, tempfile, shutil, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR, FPS, PROCS = 44100, 30, 4
rng = np.random.default_rng(7)
NODE_ENV = dict(os.environ, NODE_PATH=subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip())

# ── Musik: warmes Pad, leises Arpeggio, weicher Bass, dezenter Puls ──
midi = lambda n: 440.0 * 2 ** ((n - 69) / 12)
PROG = [  # D-Dur, ruhig und optimistisch: Dmaj9 – Bm11 – Gmaj9 – A6sus
    [50, 57, 62, 66, 69, 73, 76], [47, 54, 62, 66, 69, 73, 76], [43, 55, 62, 66, 69, 71, 74], [45, 52, 61, 64, 66, 69, 71]]
BEAT = 60 / 92; BAR = BEAT * 4


def env_adsr(n, a, r):
    t = np.arange(n) / SR; d = n / SR
    return np.clip(t / a, 0, 1) * np.clip((d - t) / r, 0, 1)


def pad_note(f, dur):
    n = int(dur * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for det in (-0.12, 0.0, 0.13):          # leicht verstimmte Stimmen = breit und weich
        ff = f * 2 ** (det / 12 / 4)
        for h in range(1, 7):
            s += np.sin(2 * np.pi * ff * h * t + rng.uniform(0, 6.28)) / h ** 2.1
    return s * env_adsr(n, 1.2, 1.4) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.23 * t))


def pluck(f, dur=1.6):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 6) + 0.12 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t * 9)
    return s * np.exp(-t * 3.2) * np.clip(t / 0.004, 0, 1)


def kick():
    t = np.arange(int(SR * 0.45)) / SR
    return np.sin(2 * np.pi * np.cumsum(42 + 70 * np.exp(-t * 26)) / SR) * np.exp(-t * 8)


def shaker():
    n = int(SR * 0.07); x = np.diff(rng.standard_normal(n + 1)); return x * np.exp(-np.arange(n) / SR * 70) * 0.5


def air(dur=1.2):  # weicher Übergang (Luft)
    n = int(SR * dur); x = rng.standard_normal(n)
    X = np.fft.rfft(x); fr = np.fft.rfftfreq(n, 1 / SR); X *= np.exp(-((np.log(fr + 1) - np.log(2500)) ** 2) / 1.2); x = np.fft.irfft(X, n)
    t = np.linspace(0, 1, n); return x / (np.abs(x).max() + 1e-9) * np.where(t < 0.6, (t / 0.6) ** 2, ((1 - t) / 0.4) ** 2)


def reverb(x, sec=2.8, wet=0.32):
    n = int(sec * SR); t = np.arange(n) / SR
    out = np.zeros((len(x) + n - 1, 2))
    for ch in range(2):
        ir = rng.standard_normal(n) * np.exp(-t * 3.0 / sec * 2.3); ir[0] = 0
        L = 1 << int(np.ceil(np.log2(len(x) + n)))
        y = np.fft.irfft(np.fft.rfft(x[:, ch], L) * np.fft.rfft(ir, L), L)[: len(x) + n - 1]
        out[:, ch] = y / (np.abs(y).max() + 1e-9)
    dry = np.pad(x, ((0, n - 1), (0, 0)))
    return (dry * (1 - wet) + out * wet * np.abs(x).max())[: len(x)]


def music(cfg):
    dur = cfg['duration'] + 1.0; N = int(dur * SR); mix = np.zeros((N, 2))
    sc = cfg['scenes']; end_t = sc[-1]['t']; first_cut = sc[1]['t'] if len(sc) > 1 else 4

    def put(sig, t, g=1.0, pan=0.0):
        i = int(max(0, t) * SR); j = min(N, i + len(sig))
        if i >= N: return
        mix[i:j, 0] += sig[: j - i] * g * np.sqrt(0.5 * (1 - pan)); mix[i:j, 1] += sig[: j - i] * g * np.sqrt(0.5 * (1 + pan))

    nbars = int(np.ceil(dur / BAR)) + 1
    for b in range(nbars):
        t0 = b * BAR; ch = PROG[b % 4]
        for k, n in enumerate(ch[1:]):
            put(pad_note(midi(n), BAR + 1.4), t0, 0.05, (-1) ** k * 0.4)
        put(pad_note(midi(ch[0] - 12), BAR + 1.0), t0, 0.09)              # Bass
        if t0 + BAR > first_cut - 0.2:                                      # Arpeggio ab der ersten Szene danach
            tones = ch[2:]
            for s in range(8):
                ts = t0 + s * BEAT / 2
                if ts >= first_cut - 0.2 and ts < end_t + 0.2:
                    put(pluck(midi(tones[(s * 3 + b) % len(tones)] + 12)), ts, 0.075 if s % 2 == 0 else 0.05, (-1) ** s * 0.35)
        if t0 >= first_cut + BAR and t0 < end_t:                            # dezenter Puls
            for q in range(4):
                put(kick(), t0 + q * BEAT, 0.16 if q % 2 == 0 else 0.07)
    for s in sc[1:]:
        put(air(1.1), s['t'] - 0.75, 0.05, rng.uniform(-0.4, 0.4))
    # Endkarte: Schlussakkord als Glocke
    for k, n in enumerate([74, 78, 81, 85, 88]):
        t = np.arange(int(SR * 4.5)) / SR
        put(np.sin(2 * np.pi * midi(n) * t) * np.exp(-t * 1.1) * np.clip(t / 0.005, 0, 1), end_t + 0.15 + k * 0.06, 0.05, (-1) ** k * 0.3)
    tt = np.arange(N) / SR
    mix *= (np.clip(tt / 1.2, 0, 1) * np.clip((cfg['duration'] - tt) / 2.2, 0, 1))[:, None]
    mix = reverb(mix)
    return mix / (np.abs(mix).max() + 1e-9) * 0.8


def write_wav(path, x):
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())


def render(vid, outdir):
    cfgp = os.path.join(HERE, 'json', f'{vid}.json'); cfg = json.load(open(cfgp))
    n = int(np.ceil(cfg['duration'] * FPS)); tmp = tempfile.mkdtemp(prefix=f'{vid}-')
    cuts = [round(n * k / PROCS) for k in range(PROCS + 1)]
    ps = [subprocess.Popen(['node', os.path.join(HERE, 'frames.cjs'), os.path.join(HERE, 'apple.html'), cfgp, tmp, str(cuts[k]), str(cuts[k + 1]), str(FPS)], env=NODE_ENV)
          for k in range(PROCS)]
    if any(p.wait() for p in ps):
        raise SystemExit(f'{vid}: Bilder konnten nicht gerendert werden')
    wav = os.path.join(tmp, 'music.wav'); write_wav(wav, music(cfg))
    out = os.path.join(outdir, f'{vid}.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', os.path.join(tmp, '%05d.jpg'), '-i', wav,
                    '-c:v', 'libx264', '-preset', 'slow', '-crf', '19', '-maxrate', '9M', '-bufsize', '18M', '-pix_fmt', 'yuv420p', '-tune', 'animation',
                    '-af', 'loudnorm=I=-18:TP=-1.5:LRA=9', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
    shutil.rmtree(tmp)
    print(f'✓ {vid}  {cfg["duration"]:.1f} s  {os.path.getsize(out) / 1e6:.1f} MB  → {out}', flush=True)


if __name__ == '__main__':
    outdir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'out')
    os.makedirs(outdir, exist_ok=True)
    ids = sys.argv[2:] or sorted(f[:-5] for f in os.listdir(os.path.join(HERE, 'json')) if f.endswith('.json'))
    for v in ids:
        render(v, outdir)
