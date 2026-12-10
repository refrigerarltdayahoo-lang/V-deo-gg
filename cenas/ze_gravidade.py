"""E se a gravidade sumisse por 10 segundos? Short 9:16 no motor v12.1.
Uso (de dentro do repo): python3 cenas/ze_gravidade.py SAIDA [still t...]   (motor em ../motor)"""
import os, sys, math, json, subprocess, copy
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'motor'))
import numpy as np
import engine as E
from engine import Camera, Part, T, S, Ry, Rx, Rz, chain, plane
import objetos as OB
import particulas as PT
import texto3d as TX
import luz as LZ
import camera as CM
import acoes as AC
import sons as SN
import audio as A
from animacao import boca_fala
from ze import ze
import overlay as OV
OV.FB = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
import texto3d as _T3
_T3.FONTES.insert(0, OV.FB)
font = lambda sz: OV.font(sz, OV.FB)
from posfx import bloom, vinheta
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else 'saida_gravidade'
os.makedirs(OUT, exist_ok=True)
FR = json.load(open(os.path.join(HERE, 'frases_gravidade.json')))
DUR, FPS = FR[-1][2] + 0.15, 30
R = E.Renderer()
ease = lambda u: (lambda v: v * v * (3 - 2 * v))(min(1.0, max(0.0, u)))
lerp = lambda a, b, u: np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * u
F = lambda i: FR[i][1]

PAL = []
for txt, a, b in FR:
    ws = txt.split(); pesos = [max(2, len(w)) for w in ws]; tot = sum(pesos); c = a
    for w, p in zip(ws, pesos):
        d = (b - a - 0.1) * p / tot; PAL.append((w.strip('.,!?:').lower(), c, c + d)); c += d

PAL = []
for txt, a, b in FR:
    ws = txt.split(); pesos = [max(2, len(w)) for w in ws]; tot = sum(pesos); c = a
    for w, p in zip(ws, pesos):
        d = (b - a - 0.1) * p / tot; PAL.append((w.strip('.,!?:').lower(), c, c + d)); c += d

# ------------------------------------------------------------------ helpers
def rotp(ps, pivot, Mr):
    """gira lista de Parts em torno de um pivô"""
    Mp = chain(T(*pivot), Mr, T(*(-np.asarray(pivot, float))))
    out = []
    for p in ps:
        q = Part(p.mesh, Mp @ p.M, layer=p.layer, shadow=p.shadow, shadow_y=p.shadow_y, unlit=p.unlit, bias=p.bias,
                 glow=p.glow, tint=p.tint, double=p.double, alpha=p.alpha)
        out.append(q)
    return out


_oc = {}
def obj(nome, *a, **k):
    key = (nome, a, tuple(sorted(k.items())))
    if key not in _oc:
        _oc[key] = getattr(OB, nome)(*a, **k)
    return _oc[key]


# ------------------------------------------------------------------ cenário
rng = np.random.default_rng(7)
ARV = [(float(rng.uniform(-40, 40)), float(rng.uniform(-30, -9)), int(rng.integers(1, 5))) for _ in range(16)]
ARV += [(-2.6, -2.0, 1), (3.8, -5.5, 2)]
SEEDS = {1: '#F5C518', 2: '#E85D9A', 3: '#7BC96F', 4: '#F5C518'}


def arvores(cam_x, lista):
    ps = []
    for x, z, s in lista:
        if abs(x - cam_x) < 55:
            ps += obj('ipe', s, SEEDS[s]).partes(x, 0, z, yaw=s)
    return ps


def chao():
    return [Part(plane(900, 300, '#6FA55A'), T(0, 0, -60), layer=-1, shadow=False),
            Part(E.box(900, 0.02, 5.0, '#4A4D52'), T(0, 0.0, -3.0), layer=0, shadow=False)]


def pose_ze_base(t):
    p = dict(expr='feliz', armL=0.1, armR=0.15, elbowR=0.4, sideR=0.25); p['boca'] = boca_fala(PAL, t)
    return p


def mala_parts(x, y, z, yaw=0.0, ang=0.0, pivot=None):
    ps = obj('maleta').partes(M=chain(T(x + 0.42, y + 0.62, z + 0.05), Ry(yaw), Rz(1.5708)))
    return ps



# ------------------------------------------------------------------ física do "gravidade desligada"
T_ZE, T_VACA, T_CARRO, T_PRED = F(3) + 0.15, F(7), F(9), F(11)
L_CARRO, L_VACA, L_PRED, L_ZE, L_MALA = F(22) + 0.1, F(23) + 0.1, F(24) + 0.1, F(25) + 0.02, F(26) + 0.25
ZX = 0.9
alt = lambda u: 0.25 * u + 0.02 * u * u            # altitude flutuando
QUEDA = 1.5


def estado(t, t0, L, spin=1.0):
    """(altura, ângulo, u) de um objeto que flutua desde t0 e cai pousando em L"""
    tf = L - QUEDA
    if t < t0:
        return 0.0, 0.0, 0.0
    yh = alt(tf - t0)
    if t < tf:
        u = t - t0
        return alt(u), spin * u * 0.9, u
    g = 2 * yh / QUEDA ** 2
    v = min(QUEDA, t - tf)
    y = max(0.0, yh - 0.5 * g * v * v)
    ang = spin * (tf - t0) * 0.9 * (1 - ease(v / QUEDA))
    return y, ang, tf - t0


def xf(ps, M):
    return [Part(q.mesh, M @ q.M, layer=q.layer, shadow=q.shadow, unlit=q.unlit, glow=q.glow, tint=q.tint,
                 double=q.double, alpha=q.alpha) for q in ps]


def centro(ps, h, x, y, z, yaw, a, b, sx=1.0, sy=1.0):
    return xf(ps, chain(T(x, y + h / 2, z), Ry(yaw), Rz(a), Rx(b), S(sx, sy, sx), T(0, -h / 2, 0)))


def pos_ze(t):
    y, a, u = estado(t, T_ZE, L_ZE, spin=0.5)
    dx = 0.5 * math.sin(0.5 * u) if t < L_ZE - QUEDA else 0.5 * math.sin(0.5 * (L_ZE - QUEDA - T_ZE)) * (1 - ease((t - (L_ZE - QUEDA)) / QUEDA))
    return ZX + dx, y, a


def pos_obj(t, t0, L, x0, z0, ph):
    y, a, u = estado(t, t0, L)
    tf = L - QUEDA
    uu = min(u, tf - t0) if t >= t0 else 0.0
    k = 1.0 if t < tf else 1 - ease((t - tf) / QUEDA)
    return x0 + 0.6 * math.sin(0.5 * uu + ph) * k - 0.6 * math.sin(ph) * (1 - k) * 0, y, z0 + 0.4 * math.cos(0.4 * uu + ph) * k, a, u


def zeparts(t):
    x, y, a = pos_ze(t)
    if t < F(2) + 0.2:
        p = pose_ze_base(t)
    elif t < L_ZE:
        p = AC.ze_acao('susto', t, F(2) + 0.2) if t < T_ZE + 3 else dict(expr='panico', armL=2.6, armR=2.6, elbowL=0.4, elbowR=0.4,
                                                                      sideL=0.5, sideR=0.5, tremor=0.3)
    elif t < F(27) + 0.3:
        p = AC.ze_acao('susto', t, L_ZE)
    else:
        p = AC.ze_acao('joinha', t, F(27) + 0.3)
    p['boca'] = boca_fala(PAL, t)
    base = ze(0, 0, 0, 0.0, p, t=t)
    sy = 1.0
    if t >= L_ZE:
        v = t - L_ZE
        sy = 0.45 + 0.2 * ease((v - 0.3) / 0.5) if t < L_MALA else 0.42
        if t >= F(27) + 0.3:
            sy = 0.42 + 0.58 * ease((t - F(27) - 0.3) / 0.6)
    ps = centro(base, 1.8, x, y, 0.0, 0.0, a, 0.4 * a, 1.0 + (1 - sy) * 0.5, sy)
    if t < L_ZE:
        ps += centro(mala_parts(0, 0, 0), 1.8, x, y, 0.0, 0.0, a, 0.4 * a)
    else:
        if t < L_MALA:
            k = (t - L_ZE) / (L_MALA - L_ZE); my = 0.9 + 3.0 * 4 * k * (1 - k)
        else:
            k = min(1.0, (t - L_MALA) / 0.4); my = 0.9 + 0.3 * math.sin(math.pi * k)
        w = min(1.0, max(0.0, (t - F(27) + 0.15) / 0.4)); w = ease(w)
        mx, mz = x + 0.1 + 0.6 * w, 0.7 * w
        if t >= L_MALA:
            my = my * (1 - w) + 0.1 * w
        ps += obj('maleta').partes(M=chain(T(mx, my, mz), Rz(1.5708)))
    return ps


def nuvens(t):
    ps = []
    for cx, cz, cy in [(-9, -8, 17), (7, -12, 20), (-3, -16, 24), (12, -5, 15), (-14, -3, 19)]:
        for dx, dy, w in ((0, 0, 4), (2.4, 0.4, 3), (-2.4, 0.2, 3), (0.6, 0.9, 2.5)):
            ps.append(Part(E.box(w, 1.1, 2.0, '#FFFFFF'), T(cx + dx, cy + dy, cz), layer=0, shadow=False))
    return ps


def partes(t, cam):
    ps = chao() + arvores(cam.pos[0], ARV)
    ps += nuvens(t)
    ps += zeparts(t)
    x, y, z, a, u = pos_obj(t, T_VACA, L_VACA, -2.4, -1.2, 0.0)
    ps += centro(obj('vaca', 0.0).partes(), 1.4, x, y, z, 1.57, a * 1.1, 0.5 * a)
    x, y, z, a, u = pos_obj(t, T_CARRO, L_CARRO, 3.6, -3.0, 1.5)
    ps += centro(obj('carro', '#D93B3B').partes(), 1.6, x, y, z, 0.0, 0.4 * a, 1.3 * a)
    x, y, z, a, u = pos_obj(t, T_PRED, L_PRED, -9.0, -14.0, 3.0)
    ps += centro(obj('predio', 3, '#E8D8B8', 6.0).partes(), 9.0, x, y, z, 0.0, 0.25 * a, 0.2 * a)
    for L, p, rr in ((L_CARRO, (3.6, 0.1, -3.0), 1.4), (L_VACA, (-2.4, 0.1, -1.2), 1.4), (L_PRED, (-9.0, 0.1, -14.0), 3.0), (L_ZE, (ZX, 0.1, 0.0), 1.2)):
        if L <= t < L + 1.3:
            ps += PT.poeira(p, t, t0=L, n=10, raio=rr)
    return ps


def seg(t, i, j):
    return F(i) <= t < F(j)


def camera(t):
    zx, zy, _ = pos_ze(t)
    ze_c = np.array([zx, zy + 1.0, 0.0])
    tr = np.zeros(3)
    for tt in (L_CARRO, L_VACA, L_PRED, L_ZE):
        tr = tr + CM.tremor(t, tt, 0.16)
    fov = 52
    if t < F(1):
        u = ease(t / F(1)); p = lerp((0.9, 1.7, 7.5), (0.9, 1.5, 5.4), u); o = (0.8, 1.2, 0.0)
    elif t < F(3):
        u = ease((t - F(1)) / (F(3) - F(1))); p = lerp((-6.0, 1.8, 7.5), (-4.0, 1.8, 7.0), u); o = (0.0, 1.8, -3.0); fov = 56
    elif t < F(4):
        p = (2.4, 0.5, 3.6); o = (0.9, 0.5, 0.0)
    elif t < F(6):
        p = ze_c + np.array([2.2, 0.3, 5.0]); o = ze_c
    elif t < F(7):
        p = (-1.5, 0.6, 5.2); o = (-2.4, 1.0, -1.2)
    elif t < F(9):
        vx, vy, vz, _, _ = pos_obj(t, T_VACA, L_VACA, -2.4, -1.2, 0.0)
        o = np.array([vx, vy + 0.7, vz]); p = o + np.array([4.0, 0.5, 6.0])
    elif t < F(11):
        cx, cy, cz, _, _ = pos_obj(t, T_CARRO, L_CARRO, 3.6, -3.0, 1.5)
        o = np.array([cx, cy + 0.8, cz]); p = o + np.array([-3.5, 0.4, 6.0])
    elif t < F(12):
        u = ease((t - F(11)) / (F(12) - F(11))); p = lerp((-3.0, 0.8, 9.0), (-5.0, 1.0, 5.0), u); o = lerp((-9.0, 3.0, -14.0), (-9.0, 8.0, -14.0), u); fov = 60
    elif t < F(14):
        u = ease((t - F(12)) / (F(14) - F(12))); p = lerp((0.0, 3.0, 12.0), (0.0, 9.0, 52.0), u); o = lerp((0.0, 2.0, -2.0), (0.0, 7.0, -2.0), u); fov = 56
    elif t < F(18):
        u = (t - F(14)) / (F(18) - F(14)); ang = 0.9 - 1.8 * u
        o = np.array([-0.5, 7.0 + 1.5 * u, -2.0]); p = o + np.array([30.0 * math.sin(ang), 3.0, 30.0 * math.cos(ang)])
    elif t < F(21):
        p = ze_c + np.array([-3.5, -3.5, 6.0]); o = ze_c + np.array([0.0, 0.8, 0.0]); fov = 56
    elif t < F(25):
        u = ease((t - F(21)) / (F(25) - F(21))); p = lerp((0.0, 8.0, 36.0), (0.0, 5.0, 24.0), u); o = lerp((0.0, 8.0, -4.0), (0.0, 3.0, -2.0), u); fov = 58
    elif t < F(27):
        p = (2.0, 1.2, 4.3); o = (0.9, 0.6, 0.0)
    else:
        u = ease((t - F(27)) / (FR[-1][2] - F(27))); p = lerp((2.2, 1.5, 4.6), (1.8, 1.5, 3.8), u); o = (0.9, 1.1, 0.0)
    p = np.asarray(p, float) + tr
    return Camera(tuple(p), tuple(np.asarray(o, float)), fov=fov)


AMARELO, BRANCO, TINTA = (242, 194, 48), (255, 255, 255), (20, 20, 24)
LEG = [(0, 'E SE A *GRAVIDADE* SUMISSE POR *10 SEGUNDOS*?'), (1, 'O ZÉ E A MALA DE *R$ 1 MILHÃO*'), (2, 'GRAVIDADE *DESLIGADA!*'),
       (3, '*1* SEGUNDO'), (4, 'O ZÉ *FLUTUA!*'), (5, 'A MALA *TAMBÉM*'), (6, '*3* SEGUNDOS'), (7, 'A *VACA* DECOLA!'),
       (8, '*5* SEGUNDOS'), (9, 'O *CARRO* SOBE RODANDO'), (10, '*7* SEGUNDOS'), (11, 'O *PRÉDIO* DESGRUDA DO CHÃO!'),
       (12, 'MAS CALMA, *FICA PIOR*'), (13, 'O CAMPO VIROU *UM PONTO*'), (14, '*TODO MUNDO* GIRANDO'), (15, 'A VACA FAZ *PIRUETAS*'),
       (16, 'O CARRO DÁ *CAMBALHOTA*'), (17, '*9* SEGUNDOS'), (18, 'O ZÉ PASSOU DAS *NUVENS*'), (19, '*10* SEGUNDOS'),
       (20, 'A GRAVIDADE *VOLTOU!*'), (21, 'E *TUDO CAI* DE UMA VEZ'), (22, 'O *CARRO!*'), (23, 'A *VACA!*'), (24, 'O *PRÉDIO!*'),
       (25, '*PLAFT!*'), (26, 'BEM EM CIMA DO *ZÉ*'), (27, 'MAS A *MALA* CONTINUA INTEIRA'), (28, 'COMENTA: O QUE VOCÊ DEIXARIA *FLUTUANDO*?')]


def _linhas(txt, f, d, maxw=620):
    out, cur = [], ''
    for w in txt.split():
        tst = (cur + ' ' + w).strip()
        if d.textlength(tst.replace('*', ''), font=f) > maxw and cur:
            out.append(cur); cur = w
        else:
            cur = tst
    return out + [cur]


def legenda(im, txt, idade, y=900, tam=64):
    s = 1.0 + 0.18 * math.sin(math.pi * min(1.0, idade / 0.22)) * (1 - min(1.0, idade / 0.22)) if idade < 0.22 else 1.0
    f = font(int(tam * s)); d = ImageDraw.Draw(im)
    linhas = _linhas(txt, f, d); alt = tam * 1.18; y0 = y - alt * len(linhas) / 2
    am = False
    for i, ln in enumerate(linhas):
        partes_ = []
        for pedaco in ln.split('*'):
            partes_.append((pedaco, am)); am = not am
        am = (ln.count('*') % 2 == 1) != am if False else am
        largura = sum(d.textlength(p, font=f) for p, _ in partes_)
        x = (720 - largura) / 2
        for p, a in partes_:
            d.text((x, y0 + i * alt), p, font=f, fill=AMARELO if a else BRANCO, stroke_width=7, stroke_fill=TINTA)
            x += d.textlength(p, font=f)


def overlays(img, t):
    im = Image.fromarray(img)
    for i, txt in LEG:
        a = FR[i][1]; b = FR[i + 1][1] if i + 1 < len(FR) else DUR
        if a <= t < b:
            legenda(im, txt, t - a, y=(270 if i in (0, 28) else 1000), tam=(78 if i in (0, 28) else 64))
    return np.asarray(im)


def quadro(t):
    cam = camera(t)
    env = LZ.horario('meio_dia')
    img = R.finish(R.render(partes(t, cam), cam, env))
    img = vinheta(bloom(img, limiar=225, forca=0.3), 0.2)
    return overlays(img, t)


def trilha():
    ev = [(F(2), 'pop', -8), (T_ZE, 'whoosh', -8), (T_VACA, 'boing', -8), (T_CARRO, 'whoosh', -8), (T_PRED, 'tombo', -6),
          (F(12), 'susto', -8), (F(19), 'pop', -8), (F(20), 'kaching', -10),
          (L_CARRO, 'tombo', -4), (L_VACA, 'tombo', -4), (L_PRED, 'tombo', -2), (L_ZE, 'tombo', -2), (L_MALA, 'boing', -6),
          (F(27) + 0.3, 'kaching', -10)]
    for i, _ in LEG:
        ev.append((FR[i][1], 'whoosh', -26))
    x = SN.trilha(ev, DUR, ambientes=[], db_ambiente=-26, musica=-26)
    return SN.salvar_wav(x, os.path.join(OUT, 'som.wav'))


def mixar():
    import soundfile as sf
    import scipy.signal as sg
    v, sr = sf.read(os.path.join(HERE, 'voz_gravidade.wav')); v = v.astype(np.float32)
    s, ssr = sf.read(os.path.join(OUT, 'som.wav'))
    if ssr != sr:
        s = sg.resample_poly(s, sr, ssr)
    n = int(DUR * sr)
    V = np.zeros(n, np.float32); V[:min(n, len(v))] = v[:n] / (np.max(np.abs(v)) + 1e-6) * 0.85
    S_ = np.zeros(n, np.float32); S_[:min(n, len(s))] = s[:n]
    env = np.abs(V); k = int(sr * 0.15); env = np.convolve(env, np.ones(k) / k, 'same'); duck = 1 - 0.55 * np.clip(env * 4, 0, 1)
    m = V + S_ * 0.8 * duck
    sf.write(os.path.join(OUT, 'mix.wav'), np.clip(m, -1, 1), sr)
    return os.path.join(OUT, 'mix.wav')


# ------------------------------------------------------------------ render
def trecho(a, b, arq):
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '720x1280', '-r', str(FPS),
                           '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', arq + '.tmp.mp4'], stdin=subprocess.PIPE)
    for k in range(a, b):
        ff.stdin.write(quadro(k / FPS).tobytes())
    ff.stdin.close(); ff.wait(); os.replace(arq + '.tmp.mp4', arq)


def tudo():
    n = int(DUR * FPS); N = 4; cortes = [n * i // N for i in range(N + 1)]
    tmp = os.path.join(OUT, '_partes'); os.makedirs(tmp, exist_ok=True)
    ps = [subprocess.Popen([sys.executable, os.path.abspath(__file__), OUT, '_trecho', str(cortes[i]), str(cortes[i + 1]), os.path.join(tmp, f'p{i}.mp4')]) for i in range(N)]
    trilha()
    for p in ps:
        assert p.wait() == 0
    lst = os.path.join(tmp, 'lista.txt')
    open(lst, 'w').write(''.join(f"file '{os.path.abspath(os.path.join(tmp, f'p{i}.mp4'))}'\n" for i in range(N)))
    sem = os.path.join(tmp, 'video.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', sem], check=True)
    mx = mixar()
    final = os.path.join(OUT, 'ze_gravidade.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', sem, '-i', mx, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-ac', '1',
                    '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-t', f'{DUR:.2f}', final], check=True)
    print(final)


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[2] == '_trecho':
        trecho(int(sys.argv[3]), int(sys.argv[4]), sys.argv[5])
    elif len(sys.argv) > 2 and sys.argv[2] == 'still':
        ims = [Image.fromarray(quadro(float(t))).resize((360, 640)) for t in sys.argv[3:]]
        f = Image.new('RGB', (360 * len(ims), 640))
        for i, im in enumerate(ims):
            f.paste(im, (360 * i, 0))
        f.save(os.path.join(OUT, 'stills.jpg'), quality=85)
    else:
        tudo()
