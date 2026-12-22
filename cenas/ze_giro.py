"""E se a Terra girasse 17x mais rápido? Short 9:16 no motor v12.1.
Uso (de dentro do repo): python3 cenas/ze_terra.py SAIDA [still t...]   (motor em ../motor)"""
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
import modelos_fog as MF
OV.FB = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
import texto3d as _T3
_T3.FONTES.insert(0, OV.FB)
font = lambda sz: OV.font(sz, OV.FB)
from posfx import bloom, vinheta
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else 'saida_giro'
os.makedirs(OUT, exist_ok=True)
FR = json.load(open(os.path.join(HERE, 'frases_giro.json')))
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


FI = lambda i: FR[i][1]
ZX, PX, PZ = 0.9, 2.6, -1.6
KF = [(0, math.pi / 2), (6.9, math.pi / 2), (9.6, 1.5 * math.pi), (11.15, 2.5 * math.pi), (12.7, 3.5 * math.pi), (14.2, 4.5 * math.pi), (999, 4.5 * math.pi)]


def fase(t):
    for (a, pa), (b, pb) in zip(KF, KF[1:]):
        if a <= t < b:
            return pa + (pb - pa) * (t - a) / (b - a)
    return KF[-1][1]


def horario(t):
    ph = fase(t); s = math.sin(ph)
    kn = ease(min(1.0, max(0.0, (-s * 2.2 + 0.1))))
    env = LZ.entre('meio_dia', 'noite', kn)
    if s > 0:
        env['sol'] = tuple(np.array([math.cos(ph) * 0.8, max(0.35, s), 0.35]) / np.linalg.norm([math.cos(ph) * 0.8, max(0.35, s), 0.35]))
    return env, kn, ph


def rotp(ps, pivot, Mr):
    Mp = chain(T(*pivot), Mr, T(*(-np.asarray(pivot, float))))
    return mover(ps, Mp)


def mover(ps, M):
    return [Part(p.mesh, M @ p.M, layer=p.layer, shadow=p.shadow, shadow_y=p.shadow_y, unlit=p.unlit, bias=p.bias,
                 glow=p.glow, tint=p.tint, double=p.double, alpha=p.alpha) for p in ps]


_oc = {}
def obj(nome, *a, **k):
    key = (nome, a, tuple(sorted(k.items())))
    if key not in _oc:
        _oc[key] = getattr(OB, nome)(*a, **k)
    return _oc[key]


def flutuante(ob, h, x, y, z, yaw, a, b=0.0, esc=1.0):
    M = chain(T(x, y + h / 2 * esc, z), Ry(yaw), Rz(a), Rx(b), S(esc), T(0, -h / 2, 0))
    return ob.partes(M=M)


def sobe(t, t0, alto, dur=1.3):
    return alto * ease((t - t0) / dur)


def bob(t, k=1.0, f=1.7, ph=0.0):
    return k * math.sin(t * f + ph)


rng = np.random.default_rng(7)
ARV = [(float(rng.uniform(-30, 30)), float(rng.uniform(-30, -9)), int(rng.integers(1, 5))) for _ in range(14)] + [(-6.5, -3.0, 1), (7.5, -6.5, 2)]
SEEDS = {1: '#F5C518', 2: '#E85D9A', 3: '#7BC96F', 4: '#F5C518'}
T_Z = FI(16) + 0.15          # Zé pula e sobe
T_V, T_C, T_P = FI(12) + 0.05, FI(13) + 0.05, FI(14) + 0.05
T_AG = FI(18)                # onda de água
T_SOBE = FI(19)
T_VOLTA = FI(21)
NIVEL = 3.3


def nivel_agua(t):
    if t < T_SOBE:
        return 0.0
    if t < T_VOLTA:
        return NIVEL * ease((t - T_SOBE) / 4.0)
    return NIVEL * (1 - ease((t - T_VOLTA) / 0.5))


def chao():
    return [Part(plane(900, 300, '#6FA55A'), T(0, 0, -60), layer=-1, shadow=False),
            Part(E.box(900, 0.02, 5.0, '#4A4D52'), T(0, 0.0, -3.0), layer=0, shadow=False)]


def agua(t):
    n = nivel_agua(t)
    if t < T_AG:
        return []
    if t < T_SOBE:                                     # frente da onda correndo pro público
        zf = -70 + 85 * ease((t - T_AG) / 2.5) if False else -70 + 30 * (t - T_AG)
        zf = min(zf, 40.0)
        h = 0.35
        d = zf + 70
        return [Part(E.box(900, h, d, '#3A8DDE'), T(0, h / 2 + 0.01, (zf - 70) / 2 + 0.0 if False else -70 + d / 2), layer=0, shadow=False, alpha=0.62)]
    if n < 0.02:
        return []
    return [Part(E.box(900, n, 300, '#3A8DDE'), T(0, n / 2, -60), layer=0, shadow=False, alpha=0.6)]


def pose_ze(t, nome=None, t0=0.0):
    if nome:
        p = AC.ze_acao(nome, t, t0)
    else:
        p = dict(expr='feliz', armL=0.1, armR=0.15, elbowR=0.4, sideR=0.25)
    p['boca'] = boca_fala(PAL, t)
    return p


def ze_cena(t):
    if t < FI(11):
        p = pose_ze(t)
    elif t < T_Z - 0.4:
        p = pose_ze(t, 'susto', FI(11))
    elif t < T_Z:
        p = pose_ze(t, 'pular', T_Z - 0.4)
    elif t < T_VOLTA:
        p = pose_ze(t, 'susto', T_Z)
    elif t < FI(22):
        p = pose_ze(t, 'joinha', T_VOLTA)
    else:
        p = pose_ze(t, 'apontar', FI(22))
    y = sobe(t, T_Z, 4.4, 1.6) if t < T_VOLTA else 0.0
    if T_Z + 1.6 <= t < T_VOLTA:
        y = 4.4 + bob(t, 0.12, 2.0)
        if t > T_SOBE + 1.5:
            y = max(4.4 + bob(t, 0.12, 2.0), 0.0)
    if t >= T_VOLTA:
        y = 4.4 * (1 - ease((t - T_VOLTA) / 0.6))
    ps = ze(ZX, 0, 0, 0.0, p, t=t) + obj('maleta').partes(M=chain(T(ZX + 0.42, 0.62, 0.05), Rz(1.5708)))
    if y > 0.001:
        tilt = 0.5 * math.sin(t * 1.3) * min(1.0, y / 3)
        ps = rotp(ps, (ZX, 0.9, 0.0), chain(Rz(tilt), Rx(0.25 * math.sin(t * 0.9) * min(1.0, y / 3))))
        ps = mover(ps, T(0, y, 0))
    return ps


def elenco(t, cam):
    ps = []
    for x, z, s in ARV:
        if abs(x - cam.pos[0]) < 55:
            ps += obj('ipe', s, SEEDS[s]).partes(x, 0, z, yaw=s)
    ps += chao()
    ps += obj('poste', False, 5.0).partes(PX, 0, PZ)
    ps += ze_cena(t)
    yv = sobe(t, T_V, 2.9) + (bob(t, 0.12, 2.2) if t > T_V + 1.3 else 0)
    ps += flutuante(obj('vaca', 0.0), 1.4, -2.4, yv, -1.2, 1.57 + 0.3 * (yv / 2.9) * math.sin(t), 0.35 * (yv / 2.9) * math.sin(t * 1.5), 0.25 * (yv / 2.9))
    yc = sobe(t, T_C, 2.3) + (bob(t, 0.1, 1.9, 1.0) if t > T_C + 1.3 else 0)
    ps += flutuante(obj('carro', '#D93B3B'), 1.6, 3.6, yc, -3.0, 0.3 * (yc / 2.3) * math.sin(t * 0.8), 0.25 * (yc / 2.3) * math.sin(t * 1.4), 0.4 * (yc / 2.3))
    yp = sobe(t, T_P, 2.4, 1.6)
    sh = 0.05 * math.sin(t * 38) * (1 if T_P <= t < T_P + 1.6 else 0)
    ps += flutuante(obj('predio', 3, '#E8D8B8', 6.0), 9.0, -9.0 + sh, yp + (bob(t, 0.1, 1.5) if t > T_P + 1.6 else 0), -14.0, 0.0, 0.03 * yp, 0.02 * yp)
    if T_P <= t < T_P + 2.2:
        ps += PT.poeira((-9.0, 0.1, -10.0), t, t0=T_P, n=10, raio=3.0)
    if T_V <= t < T_V + 1.8:
        ps += PT.poeira((-2.4, 0.1, -1.2), t, t0=T_V, n=6, raio=0.9)
    return ps


def ceu(t, cam, kn, ph):
    ps = []
    s = math.sin(ph)
    if s > -0.1:
        ps.append(Part(E.icosphere(1.0, 1, '#FFD84A'), T(math.cos(ph) * 30 + cam.pos[0], s * 18 + 1.0, -62) @ S(4.2), unlit=True, shadow=False, layer=0))
    if kn > 0.55:
        ps += MF.estrelas(cam.pos)
    return ps


def textos(t, cam):
    ps = []
    for tg, txt, pos, al, dur in ((FI(1) + 1.9, '1h24', (ZX, 3.3, 0.0), 0.7, 1.7), (FI(11) + 0.9, 'SEM PESO!', (ZX, 3.2, 0.0), 0.5, 1.5)):
        if tg <= t < tg + dur:
            uu = min(1.0, (t - tg) / 0.25); esc = ease(uu) * (1 + 0.25 * math.sin(math.pi * uu) * (1 - uu))
            yaw = math.atan2(cam.pos[0] - pos[0], cam.pos[2] - pos[2])
            pos = (pos[0] - 0.31 * al * len(txt) * math.cos(yaw), pos[1], pos[2] + 0.31 * al * len(txt) * math.sin(yaw))
            ps += TX.texto3d(txt, altura=al).partes(*pos, yaw=yaw, escala=max(esc, 0.01))
    return ps


def partes(t, cam, kn, ph):
    return elenco(t, cam) + ceu(t, cam, kn, ph) + agua(t) + textos(t, cam)


def PL(a, b, p0, o0, p1, o1): return (a, b, np.array(p0, float), np.array(o0, float), np.array(p1, float), np.array(o1, float))


PLANOS = [
    PL(FI(0), FI(1), (0.9, 1.7, 7.0), (0.7, 1.4, 0.0), (0.9, 1.6, 5.6), (0.7, 1.5, 0.0)),
    PL(FI(1), FI(2), (-4.0, 2.2, 9.0), (0.9, 2.2, -2.0), (-2.5, 2.2, 8.0), (0.9, 2.5, -2.0)),
    PL(FI(2), FI(3), (0.9, 1.5, 6.0), (4.0, 7.0, -40.0), (0.9, 1.4, 6.0), (6.0, 11.0, -40.0)),
    PL(FI(3), FI(5), (-3.0, 1.5, 7.5), (4.0, 5.0, -40.0), (-1.0, 1.5, 7.0), (4.0, 7.0, -40.0)),
    PL(FI(5), FI(7), (6.0, 1.3, 6.0), (1.0, 3.0, -30.0), (4.0, 1.3, 6.0), (1.0, 5.0, -30.0)),
    PL(FI(7), FI(9), (0.9, 6.0, 12.0), (0.9, 1.0, -8.0), (0.9, 5.0, 10.0), (0.9, 1.0, -6.0)),
    PL(FI(9), FI(10), (2.4, 1.3, 4.0), (0.9, 1.2, 0.0), (2.0, 1.3, 3.4), (0.9, 1.2, 0.0)),
    PL(FI(10), FI(11), (-2.5, 0.9, 4.5), (0.9, 1.5, 0.0), (-1.8, 0.9, 4.0), (0.9, 1.9, 0.0)),
    PL(FI(11), FI(12), (3.0, 1.6, 6.5), (0.9, 1.6, 0.0), (2.2, 1.9, 5.2), (0.9, 2.0, 0.0)),
    PL(FI(12), FI(13), (-0.5, 0.8, 5.5), (-2.4, 2.0, -1.2), (-0.9, 1.0, 5.0), (-2.4, 2.8, -1.2)),
    PL(FI(13), FI(14), (6.5, 1.0, 4.5), (3.6, 2.0, -3.0), (5.5, 1.1, 4.0), (3.6, 2.6, -3.0)),
    PL(FI(14), FI(15), (-3.0, 1.2, 12.0), (-8.0, 4.0, -14.0), (-2.0, 1.2, 11.0), (-8.0, 5.0, -14.0)),
    PL(FI(15), FI(16), (2.2, 1.5, 4.4), (0.9, 1.3, 0.0), (1.9, 1.5, 3.8), (0.9, 1.3, 0.0)),
    PL(FI(16), FI(17), (3.5, 1.0, 7.5), (0.9, 2.2, 0.0), (3.0, 1.0, 8.0), (0.9, 4.2, 0.0)),
    PL(FI(17), FI(18), (-3.0, 2.0, 11.0), (0.9, 3.5, -2.0), (-1.5, 2.3, 10.0), (0.9, 4.0, -2.0)),
    PL(FI(18), FI(19), (0.0, 3.2, 12.0), (0.9, 0.5, -20.0), (0.0, 3.6, 12.0), (0.9, 0.5, -10.0)),
    PL(FI(19), FI(20), (-5.0, 1.6, 9.0), (0.9, 2.0, -2.0), (-4.0, 2.4, 9.5), (0.9, 3.0, -2.0)),
    PL(FI(20), FI(21), (4.5, 3.0, 8.5), (0.9, 3.8, 0.0), (3.2, 4.0, 7.5), (0.9, 4.2, 0.0)),
    PL(FI(21), FI(22), (2.4, 1.5, 4.0), (0.9, 1.2, 0.0), (2.0, 1.5, 3.4), (0.9, 1.2, 0.0)),
    PL(FI(22), 999, (2.0, 1.5, 4.5), (0.9, 1.2, 0.0), (1.6, 1.5, 3.8), (0.9, 1.2, 0.0)),
]
TREM = [(T_V, 0.06), (T_C, 0.06), (T_P, 0.1), (T_AG, 0.08), (FI(11) + 0.1, 0.06)]


def camera(t):
    for a, b, p0, o0, p1, o1 in PLANOS:
        if a <= t < b:
            u = ease((t - a) / (b - a)); p, o = lerp(p0, p1, u), lerp(o0, o1, u)
            for tt, f in TREM:
                p = p + CM.tremor(t, tt, f)
            return Camera(tuple(p), tuple(o), fov=52)
    return Camera((2.0, 1.5, 4.0), (0.9, 1.2, 0.0), fov=52)


AMARELO, BRANCO, TINTA = (242, 194, 48), (255, 255, 255), (20, 20, 24)
LEG = [(0, 'E SE A *TERRA* GIRASSE *17x* MAIS RÁPIDO?'), (1, 'O DIA DURA SÓ *1h24*'), (2, 'OLHA O *SOL* CORRENDO!'), (3, '*ZUM!*'),
       (4, '*NOITE!*'), (5, '*ZUM!*'), (6, '*DIA!*'), (7, '*ZUM!*'), (8, '*NOITE* DE NOVO!'), (9, 'O PIOR É O SEU *PESO*'),
       (10, 'A TERRA TE *JOGA PRA CIMA*'), (11, 'NO EQUADOR: *SEM PESO!*'), (12, 'A *VACA* FLUTUA!'), (13, 'O *CARRO* FLUTUA!'),
       (14, 'O *PRÉDIO* DESCOLA DO CHÃO!'), (15, 'E O *ZÉ*?'), (16, 'PULA E *NÃO DESCE MAIS!*'), (17, 'MAS CALMA, *FICA PIOR*'),
       (18, 'OS *OCEANOS* ESCORREM PRO EQUADOR'), (19, 'A *ÁGUA* SOBE, SOBE, SOBE!'), (20, 'COBRE ATÉ O *ZÉ BOIANDO*'),
       (21, 'POR SORTE ELA GIRA *DEVAGAR*'), (22, 'COMENTA: O QUE VOCÊ FARIA *SEM PESO*?')]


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
            legenda(im, txt, t - a, y=(270 if i in (0, 22) else 960), tam=(84 if i in (0, 22) else 64))
    return np.asarray(im)


def quadro(t):
    cam = camera(t)
    env, kn, ph = horario(t)
    img = R.finish(R.render(partes(t, cam, kn, ph), cam, env))
    img = vinheta(bloom(img, limiar=225, forca=0.3), 0.2)
    return overlays(img, t)


# ------------------------------------------------------------------ som
def trilha():
    ev = [(FI(1) + 1.9, 'pop', -8), (FI(3), 'whoosh', -6), (FI(5), 'whoosh', -6), (FI(7), 'whoosh', -6), (FI(11) + 0.9, 'pop', -8),
          (T_V, 'boing', -8), (T_C, 'boing', -8), (T_P, 'tombo', -4), (T_P + 0.05, 'whoosh', -6), (T_Z, 'boing', -6),
          (T_Z + 0.1, 'whoosh', -6), (T_AG, 'whoosh', -4), (T_AG + 0.1, 'tombo', -6), (T_SOBE, 'pop', -10), (FI(21), 'pop', -8),
          (FI(21) + 0.2, 'kaching', -10)]
    for i, _ in LEG:
        ev.append((FR[i][1], 'whoosh', -26))
    x = SN.trilha(ev, DUR, ambientes=[], db_ambiente=-26, musica=-26)
    return SN.salvar_wav(x, os.path.join(OUT, 'som.wav'))


def mixar():
    import soundfile as sf
    import scipy.signal as sg
    v, sr = sf.read(os.path.join(HERE, 'voz_giro.wav')); v = v.astype(np.float32)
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
    final = os.path.join(OUT, 'ze_giro.mp4')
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
