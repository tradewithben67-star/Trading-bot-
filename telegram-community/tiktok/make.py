#!/usr/bin/env python3
"""
Erzeugt ein TikTok-Video (1080x1920, MP4) aus einem Skript in scripts/*.json.

  python3 make.py scripts/01-600-euro.json out/01-600-euro.mp4
  python3 make.py scripts/01-600-euro.json out/01-600-euro.mp4 --audio elevenlabs.mp3

Mit --audio wird eine fertige Sprachaufnahme (z. B. ElevenLabs-Dialog) verwendet: Spracherkennung
(asr.py, Python mit faster-whisper über ASR_PY) liefert die Zeit jedes Wortes, das wird dem Skript zugeordnet.

Benötigt: piper (Text-zu-Sprache) mit deutschen Stimmen, ffmpeg, Node + Playwright.
Pfade zu piper und den Stimmen über Umgebungsvariablen PIPER und VOICES.
"""
import json, os, re, subprocess, sys, wave, shutil, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PIPER = os.environ.get('PIPER', 'piper')
VOICES = os.environ.get('VOICES', os.path.join(HERE, 'voices'))
FPS = 30
RATE = 44100

# Stimmen wie im ersten Video: Max = emotionale Thorsten-Stimme (Sprecher je nach Gefühl),
# Goldi = Karlsson. Natürliche Sprechweise erzeugen, dann sauber beschleunigen (atempo:
# Tonhöhe bleibt gleich) und klanglich aufräumen (Rauschen, Mitten, Präsenz, Kompressor).
EMO_SPEAKER = {'cry': 4, 'worried': 4, 'skeptic': 4, 'calm': 4, 'excited': 6}
VOICE = {
    'max':   {'model': 'de_DE-thorsten_emotional-medium.onnx', 'speaker': lambda emo: EMO_SPEAKER.get(emo, 4), 'tempo': 1.12},
    'goldi': {'model': 'de_DE-karlsson-low.onnx', 'speaker': lambda emo: None, 'tempo': 1.05},
}
# Nur sanfte Klangkorrektur – keine Rauschfilter oder Schnitte, die Übergänge zerhacken
CLEAN = 'aresample=44100:resampler=soxr,highpass=f=70,equalizer=f=3000:t=q:w=1.2:g=2'


def tts(text, who, emo, out):
    v = VOICE[who]
    raw = out + '.raw.wav'
    cmd = [PIPER, '-m', f"{VOICES}/{v['model']}", '-f', raw, '--length-scale', '1.0',
           '--noise-scale', '0.667', '--noise-w-scale', '0.8', '--sentence-silence', '0.12']
    spk = v['speaker'](emo)
    if spk is not None:
        cmd += ['-s', str(spk)]
    subprocess.run(cmd, input=text.encode(), check=True, stderr=subprocess.DEVNULL)
    # Tempo per Rubberband (nur Tempo, Tonhöhe bleibt, weiche Übergänge), Stille nur am Anfang/Ende entfernen
    af = (f"{CLEAN},rubberband=tempo={v['tempo']}:transients=smooth:detector=soft:phase=laminar:window=long,"
          'silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,areverse,'
          'silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.1,areverse,'
          'afade=t=in:d=0.015,loudnorm=I=-15:TP=-1.5:LRA=9')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', af, '-ar', str(RATE), '-ac', '1', '-sample_fmt', 's16', out], check=True)
    os.remove(raw)
    with wave.open(out) as w:
        return w.getnframes() / w.getframerate()


def word_times(text, dur):
    words = text.split()
    weights = [len(re.sub(r'\W', '', w)) + 2 for w in words]
    total = sum(weights)
    t, out = 0.0, []
    for w, k in zip(words, weights):
        d = dur * k / total
        out.append({'text': w, 'start': round(t, 3), 'end': round(t + d, 3)})
        t += d
    return out


NUM = {'eins': '1', 'ein': '1', 'zwei': '2', 'drei': '3', 'vier': '4', 'fünf': '5', 'sechs': '6', 'sieben': '7', 'acht': '8',
       'neun': '9', 'zehn': '10', 'elf': '11', 'zwölf': '12', 'prozent': '%', 'hab': 'habe'}


def norm(w):
    w = re.sub(r"[^\wäöüß%]", '', w.lower())
    return NUM.get(w, w)


def align_audio(script, audio, work):
    """Ordnet jedes Skript-Wort der erkannten Sprechzeit zu (fehlende Wörter werden interpoliert)."""
    import difflib
    words_json = os.path.join(work, 'words.json')
    subprocess.run([os.environ.get('ASR_PY', 'python3'), os.path.join(HERE, 'asr.py'), audio, words_json], check=True)
    rec = json.load(open(words_json))
    S = [(bi, w) for bi, b in enumerate(script['beats']) for w in b['text'].split()]
    sm = difflib.SequenceMatcher(None, [norm(w) for _, w in S], [norm(r['w']) for r in rec], autojunk=False)
    times = [None] * len(S)
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            times[a + k] = (rec[b + k]['s'], rec[b + k]['e'])
    # Lücken zwischen bekannten Zeiten gleichmäßig auffüllen
    known = [i for i, t in enumerate(times) if t]
    for i in range(len(S)):
        if times[i]:
            continue
        prev = max([k for k in known if k < i], default=None)
        nxt = min([k for k in known if k > i], default=None)
        t0 = times[prev][1] if prev is not None else 0.0
        t1 = times[nxt][0] if nxt is not None else t0 + 0.4 * (i - (prev or 0))
        span = (nxt if nxt is not None else len(S)) - (prev if prev is not None else -1)
        pos = i - (prev if prev is not None else -1)
        a_ = t0 + (t1 - t0) * (pos - 1) / span
        times[i] = (a_, t0 + (t1 - t0) * pos / span)
    beats = []
    for bi, b in enumerate(script['beats']):
        idx = [i for i, (k, _) in enumerate(S) if k == bi]
        st, en = times[idx[0]][0], times[idx[-1]][1]
        words = [{'text': S[i][1], 'start': round(times[i][0] - st, 3), 'end': round(times[i][1] - st, 3)} for i in idx]
        beats.append({**b, 'start': round(st, 3), 'dur': round(en - st, 3), 'end': round(en, 3), 'words': words})
    for i, b in enumerate(beats):
        b['gapAfter'] = round((beats[i + 1]['start'] - b['end']) if i + 1 < len(beats) else 0.6, 3)
    matched = sum(1 for _ in known)
    print(f'  Zuordnung: {matched}/{len(S)} Wörter direkt erkannt')
    return beats


def main(script_path, out_path, audio_in=None):
    script = json.load(open(script_path))
    work = tempfile.mkdtemp(prefix='tiktok-')
    if audio_in:
        audio = os.path.join(work, 'audio.wav')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', audio_in, '-af', 'loudnorm=I=-14:TP=-1.5', '-ar', str(RATE), '-ac', '1', audio], check=True)
        beats = align_audio(script, audio_in, work)
        with wave.open(audio) as w:
            total = w.getnframes() / w.getframerate() + 0.4
        return render(script, beats, total, audio, work, out_path)
    gap, t = 0.16, 0.3
    beats, pcm = [], bytearray(b'\x00\x00' * int(RATE * t))
    for i, b in enumerate(script['beats']):
        wav = os.path.join(work, f'b{i:02d}.wav')
        dur = tts(b['text'], b['who'], b.get('emo', 'calm'), wav)
        with wave.open(wav) as w:
            pcm += w.readframes(w.getnframes())
        pcm += b'\x00\x00' * int(RATE * gap)
        beats.append({**b, 'start': round(t, 3), 'dur': round(dur, 3), 'end': round(t + dur, 3), 'gapAfter': gap, 'words': word_times(b['text'], dur)})
        print(f'  {i:02d} {b["who"]:5s} {dur:4.1f}s  {b["text"][:60]}')
        t += dur + gap
    pcm += b'\x00\x00' * int(RATE * 0.6)
    total = len(pcm) / 2 / RATE
    audio = os.path.join(work, 'audio.wav')
    with wave.open(audio, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(bytes(pcm))
    return render(script, beats, total, audio, work, out_path)


def render(script, beats, total, audio, work, out_path):
    timeline = {'hook': script.get('hook'), 'beats': beats, 'duration': total}
    tl = os.path.join(work, 'timeline.json')
    json.dump(timeline, open(tl, 'w'))
    frames = os.path.join(work, 'frames')
    os.makedirs(frames)
    print(f'  Länge {total:.1f}s · {int(total * FPS)} Bilder rendern …')
    subprocess.run(['node', os.path.join(HERE, 'frames.js'), os.path.join(HERE, 'render.html'), tl, frames, str(FPS)], check=True)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', os.path.join(frames, '%05d.jpg'), '-i', audio,
                    '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k',
                    '-movflags', '+faststart', '-shortest', out_path], check=True)
    shutil.rmtree(work)
    print('  fertig:', out_path)


if __name__ == '__main__':
    args = sys.argv[1:]
    audio_in = None
    if '--audio' in args:
        k = args.index('--audio'); audio_in = args[k + 1]; del args[k:k + 2]
    main(args[0], args[1], audio_in)
