#!/usr/bin/env python3
"""
Erzeugt ein TikTok-Video (1080x1920, MP4) aus einem Skript in scripts/*.json.

  python3 make.py scripts/01-600-euro.json out/01-600-euro.mp4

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
CLEAN = ('aresample=44100:resampler=soxr,highpass=f=75,lowpass=f=11500,afftdn=nf=-28,'
         'equalizer=f=250:t=q:w=1.2:g=-2,equalizer=f=3200:t=q:w=1.0:g=3,'
         'acompressor=threshold=-20dB:ratio=3:attack=5:release=60:makeup=2')


def tts(text, who, emo, out):
    v = VOICE[who]
    raw = out + '.raw.wav'
    cmd = [PIPER, '-m', f"{VOICES}/{v['model']}", '-f', raw, '--length-scale', '1.0',
           '--noise-scale', '0.6', '--noise-w-scale', '0.8', '--sentence-silence', '0.1']
    spk = v['speaker'](emo)
    if spk is not None:
        cmd += ['-s', str(spk)]
    subprocess.run(cmd, input=text.encode(), check=True, stderr=subprocess.DEVNULL)
    # Pausen im Satz auf einen kurzen, natürlichen Atemzug kürzen (unnatürliche Lücken zwischen Wörtern weg)
    af = (f"{CLEAN},atempo={v['tempo']},"
          'silenceremove=stop_periods=-1:stop_duration=0.07:stop_threshold=-42dB:stop_silence=0.045,'
          'silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.04,areverse,'
          'silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.08,areverse,'
          'afade=t=in:d=0.02,loudnorm=I=-15:TP=-1.5:LRA=7')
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


def main(script_path, out_path):
    script = json.load(open(script_path))
    work = tempfile.mkdtemp(prefix='tiktok-')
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
    main(sys.argv[1], sys.argv[2])
