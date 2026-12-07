"""E se o Zé cavasse um buraco até o outro lado da Terra? Short 9:16 no motor v12.1 (formato: desfecho no fim + descida em camadas).
Uso: python3 cenas/ze_buraco.py SAIDA [still t...]"""
import os, sys, math, json, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'motor'))
import numpy as np
from scipy.interpolate import PchipInterpolator
import engine as E
from engine import Camera, Part, T, S, Ry, Rx, Rz, chain
import objetos as OB
import modelos_fog as MF
import particulas as PT
import texto3d as TX
import luz as LZ
import camera as CM
import acoes as AC
import sons as SN
from colisao import Cena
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
OUT = sys.argv[1] if len(sys.argv) > 1 else 'saida_buraco'
os.makedirs(OUT, exist_ok=True)
FR = json.load(open(os.path.join(HERE, 'frases_buraco.json')))
DUR, FPS = FR[-1][2] + 0.1, 30
R = E.Renderer()
ease = lambda u: (lambda v: v * v * (3 - 2 * v))(min(1.0, max(0.0, u)))
lerp = lambda a, b, u: a + (b - a) * u
F = lambda i: FR[i][1]

PAL = []
for txt, a, b in FR:
    ws = txt.split(); pesos = [max(2, len(w)) for w in ws]; tot = sum(pesos); c = a
    for w, p in zip(ws, pesos):
        d = (b - a - 0.1) * p / tot; PAL.append((w.strip('.,!?:').lower(), c, c + d)); c += d

# ------------------------------------------------------------------ tempos
T_CAVA0 = F(1) + 0.15          # começa a cavar
T_QUEDA = F(3) - 0.35          # chão cede
T_SHAFT = F(3)                 # corte pro poço
T_SAI = F(12)                  # sai do outro lado
T_TOPO = F(13) + 1.55          # ponto mais alto
T_CAI = F(15)                  # começa a cair de novo
T_CORTE = F(16)                # corte pro corte da Terra
ALTO = 14.0
DEPTH = PchipInterpolator([T_SHAFT, F(4), F(5), F(6), F(7), F(8), F(9), F(10), F(11), F(12) - 1.1, T_SAI],
                          [0, 8, 60, 160, 260, 430, 520, 630, 740, 800, 830])


def prof(t):
    return float(DEPTH(min(max(t, T_SHAFT), T_SAI)))


# ------------------------------------------------------------------ chão com buraco
def gb(x0, x1, z0, z1, y0, y1, cor, sh=True):
    return Part(E.box(x1 - x0, y1 - y0, z1 - z0, cor), T((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), shadow=sh)


def chao_buraco(h, grama, terra):
    L = 70.0; ps = []
    for (a, b, c, d) in ((-L, -h, -L, L), (h, L, -L, L), (-h, h, -L, -h), (-h, h, h, L)):
        ps += [gb(a, b, c, d, -0.3, 0.0, grama), gb(a, b, c, d, -3.0, -0.3, terra)]
    ps.append(gb(-L, L, -L, L, -3.4, -3.0, '#120A06', sh=False))
    return ps


def tronco_buraco():
    return []


_oc = {}
def obj(nome, *a, **k):
    key = (nome, a, tuple(sorted(k.items())))
    if key not in _oc:
        _oc[key] = getattr(OB, nome)(*a, **k)
    return _oc[key]


def cena_sup(noite=False):
    c = Cena()
    if noite:
        c.por(obj('poste', True), 4.2, -2.0, sobre='auto')
        c.por(obj('pedra', 3, 1.0), -5.0, -4.0, sobre='auto')
    else:
        for x, z, s in ((-6.0, -5.0, 2), (7.0, -6.5, 1), (-11, -10, 3), (12, -4, 4), (4.5, -3.5, 3)):
            c.por(obj('ipe', s, '#F5C518'), x, z, yaw=s, sobre='auto')
        c.por(obj('pedra', 2, 1.0), -4.2, 2.4, sobre='auto')
        c.por(obj('pedra', 5, 0.8), 5.0, 3.0, sobre='auto')
    c.resolver()
    assert c.checar() == [], c.checar()
    return c


CENA_D, CENA_N = cena_sup(False), cena_sup(True)

ZX = -1.45
def hburaco(t):
    if t < T_CAVA0:
        return 0.8
    if t < T_QUEDA - 0.5:
        return lerp(0.8, 1.2, ease((t - T_CAVA0) / (T_QUEDA - 0.5 - T_CAVA0)))
    return lerp(1.2, 2.4, ease((t - (T_QUEDA - 0.5)) / 0.5))


def pa(t, x, y, z, yaw, phi):
    M = chain(T(x, y, z), Ry(yaw), T(0, 0.95, 0.38), Rx(-phi), T(0, -0.62, 0))
    return [Part(E.box(0.06, 1.5, 0.06, '#8B5E34'), M),
            Part(E.box(0.3, 0.38, 0.05, '#9AA3AD'), chain(M, T(0, -0.9, 0.0), Rx(0.1)))]


PERIODO = 0.62
def cavando(t):
    u = ((t - T_CAVA0) / PERIODO) % 1.0
    s = 0.5 - 0.5 * math.cos(2 * math.pi * u)
    return u, s


def cena_dia(t, cam):
    ps = []
    ps += chao_buraco(hburaco(t), '#6FA55A', '#7A5A3A')
    ps += CENA_D.partes()
    # montinho de terra
    cres = ease((t - T_CAVA0) / (T_QUEDA - T_CAVA0)) if t >= T_CAVA0 else 0.0
    ps.append(Part(E.icosphere(1.0, 1, '#7A5A3A'), chain(T(2.6, 0.0, -1.6), S(0.25 + 0.95 * cres, 0.15 + 0.7 * cres, 0.25 + 0.95 * cres))))
    # o Zé
    if t < T_CAVA0:
        pose = dict(expr='feliz', armR=1.35, sideR=-0.15, lean=0.04)
        pose['boca'] = boca_fala(PAL, t)
        ps += ze(ZX, 0, 0, math.pi / 2, pose, t=t)
        ps += pa(t, ZX, 0, 0, math.pi / 2, 0.15)
    elif t < T_QUEDA:
        u, s = cavando(t)
        pose = dict(expr='feliz', armL=0.8, armR=0.8, sideL=0.0, sideR=0.0, elbowL=0.5, elbowR=0.5, lean=0.16 * (1 - s), kneeL=0.25, kneeR=0.25,
                    legL=0.1, legR=0.1)
        pose['boca'] = boca_fala(PAL, t)
        ps += ze(ZX, 0, 0, math.pi / 2, pose, t=t)
        ps += pa(t, ZX, 0, 0, math.pi / 2, 0.95 - 0.8 * s)
        k0 = int((t - T_CAVA0) / PERIODO)
        for k in (k0 - 1, k0):
            tk = T_CAVA0 + k * PERIODO
            if k >= 0 and tk >= T_CAVA0:
                ps += PT.poeira((ZX + 1.1, 0.05, 0.0), t, t0=tk + 0.02, n=6, raio=0.35, cor='#6B4A2B', dur=0.7)
    else:
        # chão cede: o Zé afunda de braços pra cima
        d = t - T_QUEDA
        y = -0.5 * 9.0 * d * d
        pose = dict(expr='surpreso', armL=2.8, armR=2.8, sideL=-0.5, sideR=-0.5, kneeL=0.3, kneeR=0.3)
        ps += ze(ZX, y, 0, math.pi / 2, pose, t=t)
        ps += PT.poeira((ZX, 0.05, 0.0), t, t0=T_QUEDA - 0.5, n=14, raio=1.4, cor='#6B4A2B', dur=1.2)
    return ps


# ------------------------------------------------------------------ poço
CAMADAS = [(0, 60, '#8B6B4A', '#6E5238', False), (60, 520, '#C4501E', '#E0702A', False),
           (520, 580, '#FF8A1F', '#FFA028', True), (580, 680, '#FFD24A', '#FFE27A', True),
           (680, 740, '#FF8A1F', '#FFA028', True), (740, 800, '#C4501E', '#E0702A', False), (800, 900, '#8B6B4A', '#6E5238', False)]


def camada(d):
    for a, b, c1, c2, u in CAMADAS:
        if a <= d < b:
            return c1, c2, u
    return CAMADAS[-1][2:]


SEGL = 6.0
LADO = 4.5
def poco(zy):
    """partes do poço em volta da altura do Zé (zy, negativo). Profundidade d = -y."""
    ps = []
    d0 = -zy
    i0 = int(max(0, d0 - 60) // SEGL); i1 = int((d0 + 60) // SEGL) + 1
    for i in range(i0, i1):
        da = i * SEGL; db = da + SEGL
        c1, c2, u = camada((da + db) / 2)
        cor = c1 if i % 2 == 0 else c2
        yc = -(da + db) / 2
        for (x, z, sx, sz) in ((-LADO, 0, 1.0, 2 * LADO + 2), (LADO, 0, 1.0, 2 * LADO + 2), (0, -LADO, 2 * LADO + 2, 1.0), (0, LADO, 2 * LADO + 2, 1.0)):
            ps.append(Part(E.box(sx, SEGL, sz, cor), T(x, yc, z), unlit=u, shadow=False))
        # pedras / raízes saindo da parede (paralaxe)
        rng = np.random.default_rng(i * 7 + 3)
        for k in range(3):
            lado = int(rng.integers(0, 4)); a = float(rng.uniform(-3.2, 3.2)); yy = -(da + float(rng.uniform(0, SEGL)))
            w = float(rng.uniform(0.5, 1.3)); h = float(rng.uniform(0.4, 1.0))
            pos = [(-LADO + 0.5 + w / 2 - 0.45, a), (LADO - 0.5 - w / 2 + 0.45, a), (a, -LADO + 0.5 + w / 2 - 0.45), (a, LADO - 0.5 - w / 2 + 0.45)][lado]
            x, z = (pos if lado < 2 else (pos[0], pos[1]))
            if lado < 2:
                x, z = pos
            else:
                x, z = pos
            cc = c2 if k % 2 else c1
            ps.append(Part(E.box(w, h, w, cc), T(x, yy, z), unlit=u, shadow=False))
    # fios de velocidade
    j0 = int(d0 // 9) - 4
    for j in range(j0, j0 + 9):
        rng = np.random.default_rng(abs(j) * 13 + 1)
        a = float(rng.uniform(0, 2 * math.pi)); r = float(rng.uniform(1.6, 3.3))
        ps.append(Part(E.box(0.05, 3.2, 0.05, '#FFFFFF'), T(r * math.cos(a), -(j * 9 + float(rng.uniform(0, 9))), r * math.sin(a)), unlit=True, shadow=False))
    return ps


def pose_queda(t):
    d = prof(t)
    w = math.sin(t * 9.0)
    p = dict(armL=2.7 + 0.2 * w, armR=2.7 - 0.2 * w, sideL=-0.5, sideR=-0.5, elbowL=0.2, elbowR=0.2, legL=0.35 * w, legR=-0.35 * w,
             kneeL=0.35, kneeR=0.35, expr='surpreso')
    if d >= 520 and d < 800:   # núcleo: o Zé de faz de conta nem sente
        p.update(expr='arrogante', armL=0.3 + 0.1 * w, armR=0.3 - 0.1 * w, sideL=0.9, sideR=0.9, elbowL=1.9, elbowR=1.9)
    p['boca'] = boca_fala(PAL, t)
    return p


LAB = [(F(4), F(5), 'CROSTA'), (F(5), F(6) - 0.2, 'MANTO'), (F(7), F(8), '28.000 KM/H'), (F(9), F(10), 'NÚCLEO')]


def rotulo(txt, pos, al, cam, t, t0, dur):
    if not (t0 <= t < t0 + dur):
        return []
    uu = min(1.0, (t - t0) / 0.3); esc = ease(uu) * (1 + 0.25 * math.sin(math.pi * uu) * (1 - uu))
    o = TX.texto3d(txt, altura=al, cor='#F2C230', lado='#B8860B')
    cx = (o.bmin[0] + o.bmax[0]) / 2
    return o.partes(pos[0] - cx * max(esc, 0.01), pos[1], pos[2], yaw=0.0, escala=max(esc, 0.01))


def cena_poco(t, cam):
    d = prof(t); zy = -d
    ps = poco(zy)
    gl = 0.35 if 520 <= d < 800 else 0.0
    ps += ze(0.0, zy, 0.0, 0.0, pose_queda(t), t=t, glow=gl, shadow_y=zy - 50)
    for a, b, txt in LAB:
        al = 0.8 if 'KM' in txt else 1.0
        ps += rotulo(txt, (0.0, zy + 1.0, -3.5), al, cam, t, a, b - a + 0.4)
    return ps


# ------------------------------------------------------------------ outro lado (noite)
def yze_saida(t):
    if t < T_SAI:
        return 0.0
    if t < T_TOPO:
        u = (t - T_SAI) / (T_TOPO - T_SAI)
        return ALTO * (1 - (1 - u) ** 2)
    if t < T_CAI:
        return ALTO + 0.25 * math.sin((t - T_TOPO) * 3.0)
    dt = t - T_CAI
    return ALTO + 0.25 * math.sin((T_CAI - T_TOPO) * 3.0) * max(0.0, 1 - dt * 3) - 17.3 * dt * dt


def cena_noite(t, cam):
    ps = chao_buraco(1.4, '#2F5A4A', '#4A3A2A')
    ps += CENA_N.partes()
    ps += MF.estrelas(cam.pos) + MF.lua((-4, 17, -60), 8, unlit=True)
    y = yze_saida(t)
    if t < T_TOPO:
        pose = dict(expr='surpreso', armL=2.8, armR=2.8, sideL=-0.5, sideR=-0.5, kneeL=0.3, kneeR=0.3)
        ps += PT.poeira((0, 0.1, 0), t, t0=T_SAI, n=14, raio=1.6, cor='#6B4A2B', dur=1.4)
    elif t < T_CAI:
        w = math.sin((t - T_TOPO) * 3.0)
        pose = dict(expr='feliz', armL=1.7 + 0.2 * w, armR=1.7 - 0.2 * w, sideL=-0.9, sideR=-0.9, kneeL=0.5, kneeR=0.35, legL=0.2 * w, legR=-0.2 * w)
    else:
        pose = dict(expr='susto' if False else 'surpreso', armL=2.8, armR=2.8, sideL=-0.5, sideR=-0.5, kneeL=0.3, kneeR=0.3)
    pose['boca'] = boca_fala(PAL, t)
    ps += ze(0.0, y, 0.0, 0.0, pose, t=t, shadow_y=0.0)
    return ps


# ------------------------------------------------------------------ corte da Terra
RC = 4.0
def cena_corte(t, cam):
    ps = [Part(E.box(60, 60, 0.5, '#16203A'), T(0, 0, -1.0), unlit=True, shadow=False)]
    for r, cor, z, u in ((RC, '#8B6B4A', 0.0, False), (RC * 0.92, '#E0702A', 0.2, False), (RC * 0.52, '#FFB02E', 0.4, True), (RC * 0.24, '#FFF1A8', 0.6, True)):
        ps.append(Part(E.cyl(r, 0.1, 56, cor), chain(T(0, 0, z), Rx(math.pi / 2)), unlit=u, shadow=False))
    ps.append(Part(E.box(0.28, 2 * RC, 0.1, '#1B120C'), T(0, 0, 0.8), shadow=False))
    ps += rotulo('OUTRO LADO', (0.0, -RC - 1.3, 0.8), 0.8, cam, t, T_CORTE, 99)
    if t < F(17):
        y = (RC - 0.2) * math.cos(math.pi * (t - T_CORTE) / (F(17) - T_CORTE))
    else:
        y = -(RC - 0.2) * math.cos(2 * math.pi * (t - F(17)) / 1.8)
    w = math.sin(t * 9)
    pose = dict(armL=2.7 + 0.2 * w, armR=2.7 - 0.2 * w, sideL=-0.5, sideR=-0.5, legL=0.3 * w, legR=-0.3 * w, kneeL=0.3, kneeR=0.3, expr='surpreso')
    pose['boca'] = boca_fala(PAL, t)
    ps += ze(0.0, y - 1.3, 1.2, 0.0, pose, t=t, shadow_y=-30, scale=1.6)
    return ps


# ------------------------------------------------------------------ câmera
def tipo(t):
    if t < T_SHAFT:
        return 'dia'
    if t < T_SAI:
        return 'poco'
    if t < T_CORTE:
        return 'noite'
    return 'corte'


CORTES_POCO = sorted(set([F(i) for i in range(3, 12)] + [F(4) + 1.1, F(5) + 1.3, F(7) + 1.5, F(10) + 1.1, F(11) + 1.0]))
CORTES_DIA = sorted(set([0.0, 1.5, F(1), F(2), F(2) + 1.0, T_QUEDA - 0.1] + [T_CAVA0 + 0.0]))


def camera(t):
    k = tipo(t)
    if k == 'dia':
        n = sum(1 for c in CORTES_DIA if c <= t)
        tr = 0.0
        if n <= 1:
            return Camera((0.4 + 0.05 * t, 3.2, 5.6), (-0.35, 1.55, 0.0), fov=54)
        sty = (n - 2) % 5
        h = hburaco(t)
        if sty == 0:   # perto do Zé e da pá, de lado
            c = Camera((ZX + 0.4, 1.0, 3.6), (ZX + 0.4, 0.7, 0.0), fov=52)
        elif sty == 1:  # baixo, olhando a pá bater
            c = Camera((0.7, 0.45, 4.2), (-0.4, 0.6, 0.0), fov=55)
        elif sty == 2:  # de cima, olhando o buraco
            c = Camera((0.2, 6.2, 2.6), (0.0, -0.3, 0.0), fov=55)
        elif sty == 3:  # do outro lado do buraco
            c = Camera((3.6, 1.6, 4.4), (-0.5, 0.6, 0.0), fov=52)
        else:
            c = Camera((0.0, 4.0, 5.6), (-0.4, 0.4, 0.0), fov=55)
        if t > T_QUEDA - 0.5:
            p = np.array(c.pos) + CM.tremor(t, T_QUEDA - 0.5, 0.12)
            c = Camera(tuple(p), c.alvo if hasattr(c, 'alvo') else (ZX, 0.5, 0.0), fov=c.fov) if False else c
        return c
    if k == 'poco':
        d = prof(t); zy = -d
        n = sum(1 for c in CORTES_POCO if c <= t)
        sty = n % 5
        c0 = zy + 0.9
        if sty == 0:
            return Camera((0.9, c0 + 0.3, 4.0), (0.0, c0, 0.0), fov=56)
        if sty == 1:
            return Camera((0.6, c0 - 4.4, 2.0), (0.0, c0 - 0.4, 0.0), fov=60)
        if sty == 2:
            return Camera((-3.2, c0 + 0.1, 2.4), (0.0, c0, 0.0), fov=56)
        if sty == 3:
            return Camera((0.5, c0 + 4.6, 1.8), (0.0, c0 - 0.6, 0.0), fov=60)
        return Camera((0.0, c0 + 0.4, 3.9), (0.0, c0, 0.0), fov=62)
    if k == 'noite':
        y = yze_saida(t)
        if t < F(13):
            return Camera((2.8, 0.9, 6.0), (0.0, 2.2, 0.0), fov=58)
        if t < T_TOPO:
            return Camera((2.6, y * 0.85 + 1.2, 7.5), (0.0, y + 1.0, 0.0), fov=54)
        if t < T_CAI:
            return Camera((3.0, ALTO + 0.6, 7.0), (0.0, ALTO + 0.6, 0.0), fov=52)
        return Camera((3.2, max(2.0, y * 0.8 + 1.2), 8.5), (0.0, max(1.0, y + 0.8), 0.0), fov=56)
    u = ease((t - T_CORTE) / (DUR - T_CORTE))
    return Camera((0.0, 0.0, 16.0 - 0.8 * u), (0.0, 0.0, 0.0), fov=52)


ENVS = {'dia': LZ.horario('tarde'), 'poco': dict(sky_top=(5, 4, 4), sky_bot=(12, 8, 8), amb=0.7, dif=0.5, clouds=False, shadow_k=0.2),
        'noite': LZ.horario('noite', luzes=[LZ.poste((4.2, 0.0, -2.0))]),
        'corte': dict(sky_top=(14, 20, 40), sky_bot=(20, 28, 54), amb=0.85, dif=0.5, clouds=False, shadow_k=0.1)}


# ------------------------------------------------------------------ legendas
AMARELO, BRANCO, TINTA = (242, 194, 48), (255, 255, 255), (20, 20, 24)
LEG = [(0, 'E SE O ZÉ *CAVASSE* ATÉ O *OUTRO LADO* DA TERRA?'), (1, 'ELE PEGA A *PÁ*'), (2, '*CAVA, CAVA,* CAVA...'), (3, 'O ZÉ *DESPENCA!*'),
       (4, '1º: A *CROSTA*'), (5, '2º: O *MANTO* DERRETENDO!'), (6, 'CADA VEZ *MAIS RÁPIDO*'), (7, '*28.000 KM/H* NO MEIO DA TERRA'),
       (8, 'MAIS RÁPIDO QUE UM *AVIÃO!*'), (9, 'MAS CALMA: TEM O *NÚCLEO*'), (10, 'TÃO QUENTE QUANTO A *SUPERFÍCIE DO SOL*'),
       (11, 'O ZÉ É DE *FAZ DE CONTA*'), (12, 'DO *OUTRO LADO!*'), (13, 'SOBE, SOBE... *PARA NO AR*'), (14, 'POR UM SEGUNDINHO, *FLUTUA*'),
       (15, 'E *CAI* DE NOVO!'), (16, '*42 MINUTOS* PRA ATRAVESSAR A TERRA'), (17, 'E FICA *IDA E VOLTA* PRA SEMPRE'),
       (18, 'COMENTA: PRA *ONDE* VOCÊ CAVARIA?')]


def _linhas(txt, f, d, maxw=620):
    out, cur = [], ''
    for w in txt.split():
        tst = (cur + ' ' + w).strip()
        if d.textlength(tst.replace('*', ''), font=f) > maxw and cur:
            out.append(cur); cur = w
        else:
            cur = tst
    return out + [cur]


def legenda(im, txt, idade, y=1000, tam=64):
    s = 1.0 + 0.18 * math.sin(math.pi * min(1.0, idade / 0.22)) * (1 - min(1.0, idade / 0.22)) if idade < 0.22 else 1.0
    f = font(int(tam * s)); d = ImageDraw.Draw(im)
    linhas = _linhas(txt, f, d); alt = tam * 1.18; y0 = y - alt * len(linhas) / 2
    am = False
    for i, ln in enumerate(linhas):
        partes_ = []
        for pedaco in ln.split('*'):
            partes_.append((pedaco, am)); am = not am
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
            y = 255 if i == 0 else (230 if i in (16, 17, 18) else 1000)
            legenda(im, txt, t - a, y=y, tam=(70 if i in (0, 18) else 64))
    return np.asarray(im)


def partes(t, cam):
    k = tipo(t)
    return {'dia': cena_dia, 'poco': cena_poco, 'noite': cena_noite, 'corte': cena_corte}[k](t, cam)


def quadro(t):
    cam = camera(t)
    k = tipo(t)
    env = dict(ENVS[k])
    img = R.finish(R.render(partes(t, cam), cam, env))
    img = vinheta(bloom(img, limiar=222, forca=0.32), 0.2)
    return overlays(img, t)


# ------------------------------------------------------------------ som
def trilha():
    ev = []
    n = int((T_QUEDA - T_CAVA0) / PERIODO)
    for k in range(n):
        ev.append((T_CAVA0 + k * PERIODO + 0.02, 'tombo', -16))
    ev += [(T_QUEDA - 0.4, 'susto', -10), (T_SHAFT, 'whoosh', -8), (T_SAI, 'boing', -6), (T_TOPO + 0.1, 'pop', -8), (T_CAI, 'susto', -10),
           (T_CORTE, 'whoosh', -8), (F(17), 'whoosh', -10), (F(9) + 0.3, 'faisca', -12)]
    for c in CORTES_POCO:
        ev.append((c, 'whoosh', -20))
    for a, b, _ in LAB:
        ev.append((a + 0.05, 'pop', -8))
    for i, _ in LEG:
        ev.append((FR[i][1], 'whoosh', -28))
    x = SN.trilha(ev, DUR, ambientes=[], db_ambiente=-26, musica=-26)
    return SN.salvar_wav(x, os.path.join(OUT, 'som.wav'))


def mixar():
    import soundfile as sf
    import scipy.signal as sg
    v, sr = sf.read(os.path.join(HERE, 'voz_buraco.wav')); v = v.astype(np.float32)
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


def trecho(a, b, arq):
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '720x1280', '-r', str(FPS),
                           '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', arq + '.tmp.mp4'], stdin=subprocess.PIPE)
    for k in range(a, b):
        ff.stdin.write(quadro(k / FPS).tobytes())
    ff.stdin.close(); ff.wait(); os.replace(arq + '.tmp.mp4', arq)


def tudo():
    n = int(DUR * FPS); N = 6; cortes = [n * i // N for i in range(N + 1)]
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
    final = os.path.join(OUT, 'ze_buraco.mp4')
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
