# Spracherkennung mit Wort-Zeitstempeln (faster-whisper). Aufruf: python asr.py audio.mp3 words.json
import sys, json, subprocess, numpy as np
from faster_whisper import WhisperModel
pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', sys.argv[1], '-f', 's16le', '-ac', '1', '-ar', '16000', '-'], capture_output=True, check=True).stdout
audio = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768.0
m = WhisperModel('small', device='cpu', compute_type='int8')
segs, info = m.transcribe(audio, language='de', word_timestamps=True, beam_size=5)
words = [{'w': w.word.strip(), 's': round(w.start, 3), 'e': round(w.end, 3)} for s in segs for w in s.words]
json.dump(words, open(sys.argv[2], 'w'), ensure_ascii=False)
print(len(words), 'Wörter'); print(' '.join(w['w'] for w in words))
