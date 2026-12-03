import re, json, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
k = Kokoro('/tmp/kk/kokoro-v1.0.onnx', '/tmp/kk/voices-v1.0.bin')
txt = open('roteiro.txt').read().strip()
frases = [f.strip() for f in re.split(r'(?<=[.!?])\s+', txt) if f.strip()]
SR = 24000; out = []; marcas = []; t = 0.0
for f in frases:
    a, sr = k.create(f, voice='pm_alex', speed=1.08, lang='pt-br')
    a = np.asarray(a, np.float32)
    # corta silêncio das pontas
    idx = np.where(np.abs(a) > 0.01)[0]
    a = a[idx[0]:idx[-1] + 1] if len(idx) else a
    a = np.concatenate([a, np.zeros(int(sr * 0.12), np.float32)])
    marcas.append((f, t, t + len(a) / sr)); t += len(a) / sr; out.append(a)
sf.write('voz.wav', np.concatenate(out), SR)
json.dump(marcas, open('frases.json', 'w'), ensure_ascii=False, indent=0)
print(t); [print(m) for m in marcas]
