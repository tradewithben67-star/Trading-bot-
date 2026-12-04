#!/usr/bin/env python3
"""
Baut kurze Werbe-Spots (spot.html) inkl. passender, synthetischer Soundeffekte.
  python3 make_spot.py spots/teaser.json out/teaser.mp4
Braucht: Node + Playwright, ffmpeg, numpy.
"""
import json, os, subprocess, sys, tempfile, shutil, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 44100
rng = np.random.default_rng(11)


# ── Klangbausteine (alle synthetisch, keine fremden Samples) ──
def bandpass_sweep(x, f0, f1, q=1.0):
    n = len(x); y = np.zeros(n); z1 = z2 = 0.0
    fs = np.geomspace(f0, f1, n)
    for i in range(n):
        w = 2 * np.pi * fs[i] / SR; al = np.sin(w) / (2 * q); cw = np.cos(w); a0 = 1 + al
        v = x[i] - (-2 * cw / a0) * z1 - ((1 - al) / a0) * z2
        y[i] = (al / a0) * v - (al / a0) * z2
        z2, z1 = z1, v
    return y


def whoosh(dur=0.7, f0=300, f1=3200, peak=0.55):
    n = int(SR * dur); x = bandpass_sweep(rng.standard_normal(n), f0, f1, 0.9)
    t = np.linspace(0, 1, n); e = np.where(t < peak, (t / peak) ** 2, ((1 - t) / (1 - peak)) ** 3)
    return x * e / (np.abs(x).max() + 1e-9)


def pop(f=1300, dur=0.09):
    t = np.arange(int(SR * dur)) / SR
    return np.sin(2 * np.pi * np.cumsum(f * (1 + 0.6 * np.exp(-t * 60))) / SR) * np.exp(-t * 45)


def click(dur=0.03):
    t = np.arange(int(SR * dur)) / SR
    return (rng.standard_normal(len(t)) * 0.5 + np.sin(2 * np.pi * 3200 * t)) * np.exp(-t * 220)


def bell(freqs, dur=2.0, decay=2.6):
    t = np.arange(int(SR * dur)) / SR
    return sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * decay * (1 + k * 0.6)) for k, (f, a) in enumerate(freqs)) * np.clip(t / 0.004, 0, 1)


def riser(dur=2.0):
    n = int(SR * dur); t = np.arange(n) / SR
    tone = np.sin(2 * np.pi * np.cumsum(np.geomspace(180, 1400, n)) / SR) * 0.35
    noise = bandpass_sweep(rng.standard_normal(n), 400, 7000, 0.7); noise /= np.abs(noise).max()
    return (tone + noise * 0.6) * (t / dur) ** 2.2


def impact(dur=2.6):
    n = int(SR * dur); t = np.arange(n) / SR
    sub = np.sin(2 * np.pi * np.cumsum(55 + 70 * np.exp(-t * 9)) / SR) * np.exp(-t * 2.2)
    hit = bandpass_sweep(rng.standard_normal(int(SR * 0.35)), 2500, 300, 0.6)
    hit = np.pad(hit / np.abs(hit).max() * np.exp(-np.arange(len(hit)) / SR * 14), (0, n - len(hit)))
    return sub * 0.9 + hit * 0.45


def braam(dur=3.0, root=55.0):
    """Tiefer, kinoartiger Blechbläser-Hit („BRAAAM“) – Obertöne + weicher Tiefpass."""
    n = int(SR * dur); t = np.arange(n) / SR; s = np.zeros(n)
    for f in (root, root * 1.5, root * 2, root * 3):
        for h in range(1, 9):
            s += np.sin(2 * np.pi * f * h * t * (1 + 0.002 * np.sin(2 * np.pi * 5 * t))) / h ** 1.1
    k = 24; s = np.convolve(s, np.ones(k) / k, mode='same')
    e = np.clip(t / 0.06, 0, 1) * np.exp(-t * 1.1)
    return s * e / (np.abs(s * e).max() + 1e-9)


def thump(dur=0.5):
    t = np.arange(int(SR * dur)) / SR
    return np.sin(2 * np.pi * np.cumsum(38 + 90 * np.exp(-t * 30)) / SR) * np.exp(-t * 9)


def glitch(dur=0.45):
    """Digitales Zerreißen: zerhackte, bandbegrenzte Störgeräusche."""
    n = int(SR * dur); x = bandpass_sweep(rng.standard_normal(n), 3000, 600, 0.8); x /= np.abs(x).max() + 1e-9
    gate = (rng.random(n // 600 + 1) > 0.45).repeat(600)[:n]
    tone = np.sign(np.sin(2 * np.pi * 90 * np.arange(n) / SR)) * 0.4
    return (x * 0.8 + tone) * gate * np.exp(-np.arange(n) / SR * 5)


def pad(dur):
    n = int(SR * dur); t = np.arange(n) / SR; s = np.zeros(n)
    for k, f in enumerate([73.42, 110.0, 146.83, 185.0, 277.18, 329.63]):
        s += np.sin(2 * np.pi * f * (1 + 0.003 * np.sin(2 * np.pi * (0.13 + 0.05 * k) * t)) * t) * (0.55 if f < 150 else 0.3) + 0.12 * np.sin(2 * np.pi * 2 * f * t)
    return s * (0.35 + 0.15 * np.sin(2 * np.pi * 0.07 * t)) / np.abs(s).max()


def movavg(x, k):
    """Gleitender Mittelwert (wie np.convolve(x, ones(k)/k, 'same'), aber in O(n))."""
    c = np.concatenate([[0.0], np.cumsum(np.pad(x, (k // 2, k - 1 - k // 2)))])
    return (c[k:] - c[:-k]) / k


def add_voice(vc, bg):
    """Sprecher (z. B. ElevenLabs-MP3) satzweise an die Folien legen; Musik/Effekte darunter absenken (Ducking)."""
    pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, vc['file']), '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    src = np.frombuffer(pcm, np.int16).astype(np.float64) / 32768
    v = np.zeros(len(bg)); fade = int(SR * 0.015)
    for a, b, t in vc['segments']:
        piece = src[int(a * SR):int(b * SR)].copy()
        ramp = np.linspace(0, 1, fade); piece[:fade] *= ramp; piece[-fade:] *= ramp[::-1]
        i = int(t * SR); j = min(len(v), i + len(piece))
        if i < len(v): v[i:j] += piece[: j - i]
    v /= np.abs(v).max() + 1e-9
    # kurzer, dunkler Raum für den Kino-Klang
    ir_n = int(SR * 0.9); ir = rng.standard_normal(ir_n) * np.exp(-np.arange(ir_n) / SR * 6.0); ir[: int(SR * 0.02)] = 0
    ir = np.convolve(ir, np.ones(8) / 8, 'same'); L = len(v) + ir_n
    wet = np.fft.irfft(np.fft.rfft(v, L) * np.fft.rfft(ir, L))[: len(v)]
    v = v + wet / (np.abs(wet).max() + 1e-9) * vc.get('room', 0.14)
    v = np.tanh(v * 1.6) / np.tanh(1.6) * 0.92
    k = int(SR * 0.25); env = movavg(np.abs(v), k)
    env = movavg(np.clip(env / (env.max() * 0.35 + 1e-9), 0, 1), k)
    duck = 1 - vc.get('duck', 0.6) * env
    out = bg * (duck * vc.get('bed', 0.7))[:, None] + v[:, None] * vc.get('gain', 1.0)
    return out / (np.abs(out).max() + 1e-9) * 0.97


def build_audio(cfg, out_path):
    dur = cfg['duration']
    mix = np.zeros((int(SR * dur), 2))

    def place(sig, t, gain=1.0, pan=0.0):
        i = int(max(0, t) * SR); sig = sig * gain
        st = np.stack([sig * np.sqrt(0.5 * (1 - pan)), sig * np.sqrt(0.5 * (1 + pan))], 1)
        j = min(len(mix), i + len(st))
        if i < len(mix): mix[i:j] += st[: j - i]

    bed = pad(dur); tt = np.arange(len(bed)) / SR
    end_t = next((s['t'] for s in cfg['slides'] if s['type'] == 'end'), dur)
    vol = np.clip(tt / 1.5, 0, 1) * np.clip((dur - tt) / 1.5, 0, 1) * (0.10 + 0.06 * np.clip((tt - end_t) / 0.5, 0, 1))
    place(bed * vol, 0)

    # Dezenter Beat (100 BPM): startet nach dem Hook, baut sich auf, endet auf dem Logo-Impact
    if cfg.get('aura'):
        # dunkler Unterton + Herzschlag (lub-dub) statt Club-Beat
        dr_t = np.arange(int(SR * dur)) / SR
        drone = (np.sin(2 * np.pi * 41.2 * dr_t) + 0.5 * np.sin(2 * np.pi * 61.7 * dr_t)) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.11 * dr_t))
        place(drone * np.clip(dr_t / 2.0, 0, 1) * np.clip((end_t - dr_t) / 1.0, 0, 1) * 0.07, 0)
        kick_t = np.arange(int(SR * 0.4)) / SR
        kick = np.sin(2 * np.pi * np.cumsum(40 + 80 * np.exp(-kick_t * 22)) / SR) * np.exp(-kick_t * 7)
        bt = 0.85; b0 = cfg['slides'][0]['t'] + 0.4
        for j in range(int(max(0, end_t - b0) / bt)):
            tb = b0 + j * bt; ramp = min(1.0, 0.4 + j / 14)
            place(kick, tb, 0.34 * ramp); place(kick, tb + 0.2, 0.2 * ramp)
        for ht, kind, *_ in cfg.get('hits', []):
            if kind == 'big':
                place(riser(0.8), ht - 0.8, 0.16); place(braam(3.0), ht - 0.02, 0.36); place(impact(1.8), ht - 0.01, 0.3)
            elif kind == 'fail':
                place(braam(2.6, 41.2), ht - 0.02, 0.3); place(impact(2.2), ht, 0.38); place(glitch(), ht, 0.22)
            elif kind == 'soft':
                place(thump(), ht, 0.3); place(whoosh(0.5, 2200, 300, 0.3), ht - 0.15, 0.08)
        for k2, s2 in enumerate([] if 'hits' in cfg else cfg['slides']):
            big = s2['type'] in ('stat', 'count') or (s2['type'] == 'text' and any(l.get('gold') and l.get('size', 120) >= 150 for l in s2['lines']))
            if big:
                place(braam(3.0), s2['t'] + 0.05, 0.34)
    elif cfg.get('beat', True) and len(cfg['slides']) > 1:
        bt = 0.6; b0 = cfg['slides'][0]['end'] - 0.3; n_beats = int(max(0, end_t - b0) / bt)
        kick_t = np.arange(int(SR * 0.35)) / SR
        kick = np.sin(2 * np.pi * np.cumsum(45 + 110 * np.exp(-kick_t * 28)) / SR) * np.exp(-kick_t * 9)
        hat = rng.standard_normal(int(SR * 0.05)); hat = np.diff(hat, prepend=0) * np.exp(-np.arange(len(hat)) / SR * 90)
        clap = bandpass_sweep(rng.standard_normal(int(SR * 0.18)), 1400, 1100, 1.2) * np.exp(-np.arange(int(SR * 0.18)) / SR * 22)
        clap /= np.abs(clap).max() + 1e-9
        for j in range(n_beats):
            tb = b0 + j * bt; ramp = min(1.0, 0.35 + j / 16)
            place(kick, tb, 0.30 * ramp)
            place(hat, tb + bt / 2, 0.05 * ramp, 0.3)
            if j % 2 == 1 and j >= 8: place(clap, tb, 0.06 * ramp, -0.1)

    for k, s in enumerate(cfg['slides']):
        t, e = s['t'], s['end']
        if s['type'] == 'text':
            for j, line in enumerate(s['lines']):
                place(whoosh(0.7, 250 + 80 * j, 3000), t + s.get('step', 0.35) * j - 0.2, 0.2 if line.get('sub') else 0.28, (-1) ** j * 0.25)
                if line.get('gold') and line.get('size', 120) >= 200:
                    place(bell([(1318.5, 0.5), (1975.5, 0.3), (2637, 0.15)], 2.4, 1.6), t + s.get('step', 0.35) * j + 0.1, 0.16)
            if s.get('art'):   # Illustration ploppt rein
                place(pop(520, 0.14), t + 0.12, 0.22, -0.2); place(pop(880, 0.1), t + 0.32, 0.14, 0.2)
            place(whoosh(0.6, 3000, 400, 0.3), e - 0.05, 0.16)
        elif s['type'] == 'chapter':
            place(whoosh(0.8, 200, 2800), t - 0.25, 0.26)
            place(impact(1.6) * 0.6, t + 0.05, 0.34)
            place(bell([(880, 0.5), (1318.5, 0.35), (1760, 0.15)], 1.8, 2.0), t + 0.1, 0.12)
            place(whoosh(0.6, 3000, 400, 0.3), e - 0.05, 0.16)
        elif s['type'] == 'bullets':
            place(whoosh(0.7, 300, 3000), t - 0.2, 0.22)
            for j in range(len(s['items'])):
                place(pop(1050 + 60 * (j % 4), 0.08), t + 0.85 + j * s.get('step', 0.55), 0.15, (-1) ** j * 0.25)
            place(whoosh(0.6, 3000, 400, 0.3), e - 0.05, 0.16)
        elif s['type'] == 'stat':
            place(whoosh(0.7, 250, 3000), t - 0.2, 0.24)
            place(impact(2.0) * 0.8, t + 0.25, 0.42)
            place(whoosh(0.6, 3000, 400, 0.3), e - 0.05, 0.16)
        elif s['type'] == 'candles':
            place(whoosh(0.7, 300, 3000), t - 0.2, 0.22)
            for j in range(21):
                place(click(0.02), t + 0.5 + j * 0.06, 0.05, (j / 10 - 1) * 0.6)
            place(riser(1.0), t + 1.3, 0.16)
            place(impact(1.6), t + 2.3, 0.45)
            for j in range(12):
                place(click(), t + 2.9 + 1.2 * (1 - (1 - j / 11) ** 2), 0.1, (-1) ** j * 0.2)
            place(whoosh(0.6, 3000, 400, 0.3), e - 0.05, 0.16)
        elif s['type'] == 'count':
            place(whoosh(0.6, 300, 3000), t - 0.2, 0.22)
            for j in range(10):
                place(click(), t + 1.0 * (1 - (1 - j / 10) ** 2), 0.12, (-1) ** j * 0.2)
            place(impact(2.0) * 0.8, t + 1.0, 0.5)
            place(bell([(587.33, 0.5), (880, 0.4), (1174.7, 0.3)], 2.4, 1.6), t + 1.02, 0.14)
            place(whoosh(0.6, 3000, 400, 0.3), e - 0.05, 0.16)
        elif s['type'] == 'phone':
            place(whoosh(1.2, 120, 2200, 0.7), t - 0.2, 0.4)
            for f in s.get('focus', []):
                place(pop(1500, 0.08), t + f['at'], 0.2); place(whoosh(0.4, 800, 4000, 0.4), t + f['at'] - 0.25, 0.12)
            place(impact(1.0) * 0.5, t + 0.85, 0.3)
            place(whoosh(0.6, 300, 3000), t + 0.1, 0.18)
            sc = s['screen']
            if sc == 'signal':
                place(pop(1500), t + 0.5, 0.18); place(pop(1250), t + 1.8, 0.24)
                place(bell([(1046.5, 0.5), (1568, 0.4), (2093, 0.25)], 1.8, 2.5), t + 1.85, 0.2)
            elif sc == 'alert':
                place(pop(1700, 0.12), t + 0.6, 0.2); place(pop(2100, 0.12), t + 0.77, 0.2)
                for j in range(15):
                    place(click(), t + 1.3 + 1.6 * (1 - (1 - j / 14) ** 2), 0.12 + 0.01 * j, (-1) ** j * 0.2)
            elif sc == 'calc':
                for x in [0.9, 1.05, 1.25, 1.4, 1.6]:
                    place(click(0.025), t + x, 0.16, 0.1)
                place(pop(1100), t + 1.8, 0.24); place(bell([(1567.98, 0.45), (2093, 0.35), (3136, 0.18)], 1.6, 3.0), t + 1.85, 0.16)
            elif sc in ('topics', 'join', 'updates', 'recap'):
                delays = {'topics': [0.5 + k * 0.18 for k in range(9)], 'join': [0.6, 1.0, 2.6], 'updates': [0.7, 1.4, 2.1, 2.8], 'recap': [0.6]}[sc]
                for j, d in enumerate(delays):
                    place(pop(1200 + (j % 3) * 120, 0.08), t + d + 0.6, 0.13 if sc == 'topics' else 0.2, (-1) ** j * 0.2)
                if sc in ('updates', 'join'):
                    place(bell([(1046.5, 0.5), (1568, 0.4), (2093, 0.25)], 1.6, 2.5), t + delays[-1] + 0.65, 0.16)
            elif sc == 'challenge':
                place(pop(1400), t + 0.6, 0.18)
                for j, x in enumerate([1.7, 1.9, 2.1, 2.3]):
                    place(pop(900 + 150 * j, 0.08), t + x, 0.14, (-1) ** j * 0.3)
            place(whoosh(0.9, 2600, 200, 0.25), e - 0.1, 0.3)
        elif s['type'] == 'trade':   # Kerzen ticken, Einstieg, Rücksetzer, TP1, TP2 (Zeiten wie in spot.html)
            place(whoosh(0.8, 250, 3000), t - 0.15, 0.22)
            for j in range(40):
                place(click(0.02), t + 0.9 + 7.6 * j / 40, 0.07, (j / 20 - 1) * 0.5)
            te, td, t1, t2 = [t + 0.9 + 7.6 * i / 40 for i in (7, 11, 21, 34)]
            place(pop(1300, 0.1), te, 0.26); place(thump(0.4), td, 0.35); place(whoosh(0.5, 2000, 300, 0.4), td - 0.2, 0.12)
            for tt in (t1, t2):
                place(bell([(1046.5, 0.5), (1568, 0.4), (2093, 0.3), (3136, 0.15)], 2.0, 2.2), tt, 0.24)
                for j in range(8):
                    place(bell([(2093 + 260 * (j % 4), 1.0)], 0.4, 9), tt + 0.12 + j * 0.06, 0.05, (-1) ** j * 0.4)
            place(pop(900, 0.12), t1 + 0.9, 0.18)
            place(whoosh(0.6, 3000, 400, 0.3), e - 0.05, 0.16)
        elif s['type'] == 'chart':
            place(whoosh(0.8, 250, 3000), t - 0.15, 0.22)
            n = int(SR * 2.0); tt2 = np.arange(n) / SR
            place(np.sin(2 * np.pi * np.cumsum(np.geomspace(330, 990, n)) / SR) * np.clip(tt2 / 0.3, 0, 1) * np.clip((2 - tt2) / 0.4, 0, 1), t + 0.4, 0.05)
            place(pop(1800), t + 2.4, 0.16)
            place(whoosh(0.6, 3000, 400, 0.3), e - 0.05, 0.15)
        elif s['type'] == 'end':
            if t > 2.2: place(riser(2.0), t - 2.0, 0.26)
            place(impact(2.6), t, 0.6)
            if cfg.get('aura'): place(braam(3.6, 49.0), t + 0.02, 0.4)
            place(bell([(587.33, 0.5), (880, 0.4), (1174.7, 0.3), (1760, 0.15)], 3.0, 1.2), t + 0.02, 0.2)
            place(whoosh(0.6, 300, 3200), t + 0.5, 0.2, -0.2); place(whoosh(0.6, 300, 3200), t + 1.0, 0.16, 0.2)
            place(pop(1000, 0.12), t + 1.75, 0.26); place(click(), t + 2.25, 0.1)

    ir_n = int(SR * 1.5)
    ir = rng.standard_normal((ir_n, 2)) * np.exp(-np.arange(ir_n) / SR * 3.2)[:, None]; ir[0] = 0
    L = len(mix) + ir_n
    wet = np.stack([np.fft.irfft(np.fft.rfft(mix[:, c], L) * np.fft.rfft(ir[:, c], L))[: len(mix)] for c in range(2)], 1)
    out = mix + wet / (np.abs(wet).max() + 1e-9) * np.abs(mix).max() * 0.22
    out = np.tanh(out / (np.abs(out).max() + 1e-9) * 1.4) * 0.9
    if cfg.get('voice'):
        out = add_voice(cfg['voice'], out)
    out *= np.clip((dur - np.arange(len(out)) / SR) / 0.8, 0, 1)[:, None]
    with wave.open(out_path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype(np.int16).tobytes())


def main(cfg_path, out_path):
    cfg = json.load(open(cfg_path))
    work = tempfile.mkdtemp(prefix='spot-')
    tl = os.path.join(work, 'cfg.json'); json.dump(cfg, open(tl, 'w'), ensure_ascii=False)
    frames = os.path.join(work, 'frames'); os.makedirs(frames)
    subprocess.run(['node', os.path.join(HERE, 'frames.js'), os.path.join(HERE, 'spot.html'), tl, frames, '30'], check=True, stdout=subprocess.DEVNULL)
    audio = os.path.join(work, 'sfx.wav'); build_audio(cfg, audio)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '30', '-i', os.path.join(frames, '%05d.jpg'), '-i', audio,
                    '-c:v', 'libx264', '-preset', 'slow', '-crf', '21', '-maxrate', '8M', '-bufsize', '16M', '-pix_fmt', 'yuv420p', '-af', 'loudnorm=I=-14:TP=-1.0:LRA=11',
                    '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out_path], check=True)
    shutil.rmtree(work)
    print('fertig:', out_path)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
