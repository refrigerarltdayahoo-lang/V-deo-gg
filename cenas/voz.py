"""Voz grátis Kokoro. Uso: python3 voz.py ROTEIRO.txt SAIDA_FRASES.json SAIDA.wav [voz] [velocidade]
Gera frase por frase, pausa ~0,15 s (0,3 s depois do gancho), normaliza o volume."""
import re, sys, json, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
k = Kokoro('/tmp/kk/kokoro-v1.0.onnx', '/tmp/kk/voices-v1.0.bin')
rot, js, wav = sys.argv[1:4]
voz = sys.argv[4] if len(sys.argv) > 4 else 'pm_alex'
vel = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
txt = open(rot).read().strip()
frases = [f.strip() for f in re.split(r'(?<=[.!?])\s+', txt) if f.strip()]
SR = 24000; out = []; marcas = []; t = 0.0
for i, f in enumerate(frases):
    a, sr = k.create(f, voice=voz, speed=vel, lang='pt-br')
    a = np.asarray(a, np.float32)
    idx = np.where(np.abs(a) > 0.01)[0]
    a = a[idx[0]:idx[-1] + 1] if len(idx) else a
    a = np.concatenate([a, np.zeros(int(sr * (0.3 if i == 0 else 0.15)), np.float32)])
    marcas.append((f, t, t + len(a) / sr)); t += len(a) / sr; out.append(a)
v = np.concatenate(out); v = v / (np.max(np.abs(v)) + 1e-6) * 0.9
sf.write(wav, v, SR)
json.dump(marcas, open(js, 'w'), ensure_ascii=False, indent=0)
print(round(t, 2), voz, vel)
