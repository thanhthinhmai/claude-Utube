"""The free voice step (specs/044): Kokoro reads each sentence of episode.json's script, faster-whisper gives the word
times, then the pauses follow voice.py's rules (episode.json "gaps"). `sh bin/studio remotion wi <film> voice` runs it
when episode.json "voice" has "engine": "kokoro" (moved from the owner's films/whatif-dark/tools-local/kokoro_take.py;
only the library path changed). Runs from the stage with the library's Python (kokoro-onnx, faster-whisper).
Writes public/<slug>/voice.wav (44.1 kHz mono) and src/episodes/<slug>/words.json ([{w, s, e, p}]).
Each sentence is cached in public/<slug>/take/ by its text, so retuning gaps is free."""
import hashlib, json, os, re, sys, wave, pathlib
import numpy as np

slug = sys.argv[1]
S = pathlib.Path.cwd()
LIBTTS = pathlib.Path(os.environ.get('STUDIO_LIB') or pathlib.Path(__file__).resolve().parents[3] / 'lib' / 'lemo-opuscar') / 'core' / 'tts'
ep = json.loads((S / 'src/episodes' / slug / 'episode.json').read_text())
V = {'voice': 'am_michael', 'speed': 1.1, **ep.get('voice', {})}
G = {'word': 0.12, 'comma': 0.2, 'sentence': 0.3, 'question': 0.45, 'beat': 0.3}
G.update(ep.get('gaps', {}))
SR = 44100
take = S / 'public' / slug / 'take'
take.mkdir(parents=True, exist_ok=True)

sents = []  # (beat index, sentence)
for bi, b in enumerate(ep['script']):
    for s in re.findall(r"[^.?!]+[.?!]+", b['text']):
        sents.append((bi, s.strip(), b.get('voice', V['voice'])))

kok = whisper = None
def synth(text, voice):
    global kok
    if kok is None:
        from kokoro_onnx import Kokoro
        kok = Kokoro(str(LIBTTS / 'kokoro-v1.0.onnx'), str(LIBTTS / 'voices-v1.0.bin'))
    x, sr = kok.create(text, voice=voice, speed=V['speed'], lang='en-us')
    return np.interp(np.arange(0, len(x) * SR / sr) * sr / SR, np.arange(len(x)), x).astype(np.float32)

def times(path, n):
    global whisper
    if whisper is None:
        from faster_whisper import WhisperModel
        whisper = WhisperModel('small.en', device='cpu', compute_type='int8')
    segs, _ = whisper.transcribe(str(path), word_timestamps=True, language='en')
    ws = [(w.start, w.end) for sg in segs for w in sg.words]
    if len(ws) != n:  # numbers or contractions split differently: spread the words over the heard span
        a, b = (ws[0][0], ws[-1][1]) if ws else (0.0, 1.0)
        ws = [(a + (b - a) * k / n, a + (b - a) * (k + 1) / n) for k in range(n)]
    return ws

def rd(p):
    with wave.open(str(p)) as f:
        return np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768

def wr(p, x):
    with wave.open(str(p), 'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())

out, W, t = [], [], 0.0
for i, (bi, s, vo) in enumerate(sents):
    key = hashlib.sha1(f"{vo}|{V['speed']}|{s}".encode()).hexdigest()[:10]
    wav, js = take / f'{key}.wav', take / f'{key}.json'
    toks = s.split()
    if not wav.exists():
        x = synth(s, vo)
        loud = np.flatnonzero(np.abs(x) > 0.02 * np.abs(x).max())
        x = x[max(0, loud[0] - int(.02 * SR)):loud[-1] + int(.06 * SR)]
        wr(wav, x)
        js.write_text(json.dumps(times(wav, len(toks))))
    x, ws = rd(wav), json.loads(js.read_text())
    # voice.py's rule inside a sentence too: a pause longer than its punctuation allows is cut down to it
    ws = [list(w) for w in ws]
    for k in range(len(ws) - 1, 0, -1):
        keep = G['comma'] if re.search(r"[,—-]$", toks[k - 1]) else G['word']
        gap = ws[k][0] - ws[k - 1][1]
        if gap > keep + 0.03:
            rm = gap - keep
            c0 = int((ws[k - 1][1] + keep / 2) * SR); c1 = c0 + int(rm * SR)
            x = np.concatenate([x[:c0], x[c1:]])
            for j in range(k, len(ws)):
                ws[j][0] -= rm; ws[j][1] -= rm
    f = int(.004 * SR); x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
    for k, (tok, (a, b)) in enumerate(zip(toks, ws)):
        W.append({'w': re.sub(r"[^\w'’]", '', tok), 's': round(t + a, 3), 'e': round(t + b, 3), 'p': re.sub(r"[\w'’]", '', tok), 'b': bi})
    out.append(x); t += len(x) / SR
    if i + 1 < len(sents):
        g = G['question'] if s[-1] in '?!' else G['beat'] if sents[i + 1][0] != bi else G['sentence']
        out.append(np.zeros(int(g * SR), np.float32)); t += g

y = np.concatenate(out); y *= 0.9 / np.abs(y).max()
wr(S / 'public' / slug / 'voice.wav', y)
(S / 'src/episodes' / slug / 'words.json').write_text(json.dumps(W, indent=1))
print(f'voice {t:.2f} s, {len(W)} words')
print(' '.join(f"{w['w']}@{w['s']}" for w in W))
