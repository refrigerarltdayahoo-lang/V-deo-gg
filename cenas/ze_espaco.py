"""E se a bola fosse chutada pro ESPAÇO? Short 9:16 no motor v12.1.
Uso (de dentro de motor/): python3 ../cenas/ze_espaco.py SAIDA [still t...]"""
import os, sys, math, json, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'motor'))
import numpy as np
import engine as E
from engine import Camera, Part, T, S, Ry, Rx, chain
import estadio as ES
from estadio import FX, FZ
from jogador import jogador, bola
from extras import tecnico, taca
import objetos as OB
from objetos import B, RB, E as EL
from colisao import Objeto
import texto3d as TX
import luz as LZ
import camera as CM
import acoes as AC
import sons as SN
import audio as A
from animacao import passada, boca_fala
from ze import ze
import overlay as OV
OV.FB = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
import texto3d as _T3
_T3.FONTES.insert(0, OV.FB)
font = lambda sz: OV.font(sz, OV.FB)
from posfx import bloom, vinheta
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else 'saida_ze'
os.makedirs(OUT, exist_ok=True)
FR = json.load(open(os.path.join(HERE, 'frases_espaco.json')))
DUR, FPS = FR[-1][2] + 0.15, 30
R = E.Renderer()
ease = lambda u: (lambda v: v * v * (3 - 2 * v))(min(1.0, max(0.0, u)))
lerp = lambda a, b, u: np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * u


def F(i):                      # início da frase i
    return FR[i][1]


# palavras (estimadas por sílaba dentro de cada frase) para a boca do Zé
PAL = []
for txt, a, b in FR:
    ws = txt.split(); pesos = [max(2, len(w)) for w in ws]; tot = sum(pesos); c = a
    for w, p in zip(ws, pesos):
        d = (b - a - 0.1) * p / tot; PAL.append((w.strip('.,!?:').lower(), c, c + d)); c += d


# ================================================================ física da bola (altitude por chaves)
from scipy.interpolate import PchipInterpolator
T_K = F(3) + 0.15                                   # momento do chute
T_BATE = F(15) + 0.65                               # bate na Lua
T_CAB = F(19) + 1.2                                 # cai na cabeça do Zé
ALT_M = 4506.0
ZP = (1.9, 0.0, 1.6)                                # posição do Zé
KEYS = [(0, 0.11), (T_K, 0.11), (F(4), 6), (F(5), 30), (F(5) + 1.0, 48), (F(6), 62), (F(6) + 0.7, 85), (F(7), 115),
        (F(7) + 0.9, 160), (F(8), 180), (F(9), 240), (F(10), 450), (F(11), 900), (F(12), 1500), (F(13), 2400),
        (F(14), 3300), (F(15) - 0.4, 4300), (F(15), 4478), (T_BATE, ALT_M), (F(17) + 0.6, ALT_M), (F(18), 4440), (F(18) + 0.9, 1500),
        (F(19) - 0.3, 150), (F(19) + 0.5, 35), (T_CAB, 1.95), (999, 1.95)]
_ALT = PchipInterpolator([k[0] for k in KEYS], [k[1] for k in KEYS])
alt = lambda t: float(_ALT(t))


def bola_pos(t):
    A = alt(t)
    if t < T_K:
        return np.array([0.0, 0.11, 0.0])
    w = 1.0 if A < 4 else float(np.clip(1 - A / 250, 0, 1) ** 1.5) if t > F(17) else 0.0
    return np.array([ZP[0] * w, A, ZP[2] * w])


def bola_cena(t):
    p = bola_pos(t)
    if t < T_K:
        return bola(tuple(p))
    esc = 4.0 if p[1] > 3 else 1 + 3 * (p[1] - 0.11) / 3
    if t >= T_CAB + 0.3:
        esc = 1.0
        p = np.array([ZP[0] + 0.5 * min(1, (t - T_CAB - 0.3) / 0.5), max(0.11, 0.11 + 1.9 * max(0, 1 - ((t - T_CAB - 0.3) / 0.5) ** 2 * 3)), ZP[2] + 0.8 * min(1, (t - T_CAB - 0.3) / 0.8)])
        return bola(tuple(p), giro=t * 6)
    if t >= T_CAB:
        esc = 1.0
    r = []
    quente = (F(12) <= t < F(15) + 0.7) or (t >= F(18))
    for pt in bola((0, 0, 0), giro=t * 14):
        r.append(Part(pt.mesh, chain(T(*p), S(esc)) @ pt.M, glow=0.35 if quente else 0.0,
                      tint=((255, 150, 60, 0.55) if t >= F(18) else None)))
    return r


_fg = {}
def fogo_obj():
    if 'o' not in _fg:
        _fg['o'] = Objeto('fogo', [OB.CN(0.14, 1.0, '#FF8A1F', (0, 0, 0), (math.pi, 0, 0), n=12, op=OB.LUZ),
                                   OB.CN(0.08, 0.7, '#FFE066', (0, 0.0, 0), (math.pi, 0, 0), n=10, op=OB.LUZ)], cat='fx')
    return _fg['o']


def chama(t):
    p = bola_pos(t)
    if p[1] < 3:
        return []
    fl = 1.0 + 0.2 * math.sin(t * 40) + 0.12 * math.sin(t * 23)
    if (F(12) <= t < F(15) + 0.7):
        return fogo_obj().partes(M=chain(T(*p), S(3.2 * fl)))
    if t >= F(18):
        return fogo_obj().partes(M=chain(T(*p), Rx(math.pi), S(3.6 * fl)))
    if F(4) <= t < F(12):
        return fogo_obj().partes(M=chain(T(*p), S(1.6 * fl)))
    return []


# ================================================================ cenário vertical
def cenario(t, cam):
    ps = []
    A = alt(t)
    if F(4) <= t < F(12):
        ps += OB.predio(14, '#E8D8B8', 10.0).partes(3.0, 0.0, -14.0)
    if F(5) + 0.8 <= t < F(7) + 0.3:                          # avião cruza
        u = (t - (F(6) + 0.55)) / 1.0
        ps += OB.jatinho().partes(M=chain(T(-4 + 24 * u, alt(F(6) + 0.55) - 2.0, -3.0), Ry(math.pi / 2), S(0.8)))
    if F(7) - 0.3 <= t < F(9):                                # foguete sobe ao lado, ela passa
        ya = alt(t) + 9 - 11 * (t - F(7)) / 1.5
        ps += OB.foguete(t).partes(M=chain(T(2.8, ya, -2.0), S(2.2)))
    if F(9) - 0.2 <= t < F(12):                               # nuvens e passarinhos
        rng = np.random.default_rng(5)
        for k in range(14):
            y = 480 + 420 * k / 13 + rng.uniform(-25, 25)
            x, z = rng.uniform(-18, 18), rng.uniform(-14, 6)
            for dx, dy, r in ((0, 0, 7), (6, -1, 5), (-6, -1, 5), (2, 3, 5)):
                ps.append(Part(E.icosphere(r * 0.8, 2, '#FFFFFF'), chain(T(x + dx, y + dy, z - 4)), shadow=False, unlit=True))
        for k in range(6):
            ps += OB.passaro(t).partes(M=chain(T(-10 + 5 * k, 560 + 60 * k, -3 + 2 * (k % 3)), Ry(1.2 + 0.2 * k), S(2.5)))
    if A > 900 and t < F(18) + 1.0:                            # estrelas
        rng = np.random.default_rng(11)
        for k in range(110):
            d = rng.normal(size=3); d[1] = abs(d[1]) * 0.8 - 0.1 * 0.3; d /= np.linalg.norm(d)
            r = rng.uniform(25, 60)
            c = np.array([0.0, A, 0.0]) + d * r
            if abs(d[1]) < 2:
                ps.append(Part(E.icosphere(0.22, 1, '#FFFFFF'), chain(T(*c)), unlit=True, shadow=False))
    if F(13) - 0.2 <= t < F(14):                               # Terra bolinha azul embaixo
        cy = A - 110.0
        ps.append(Part(E.icosphere(80, 3, '#2E7BD6'), chain(T(0, cy, -8)), shadow=False))
        for (ox, oz, r) in ((-18, -4, 14), (14, 0, 11), (0, -22, 9), (26, 10, 8)):
            ps.append(Part(E.icosphere(r, 2, '#4FAE5A'), chain(T(ox, cy + math.sqrt(6400 - ox * ox - oz * oz) - 2, -8 + oz)), shadow=False))
    if F(14) - 0.2 <= t < F(15):                               # satélite
        ps += OB.satelite().partes(M=chain(T(4.0, alt(t) + 5 - 10 * (t - F(14)) / 1.6, -2.0), Ry(0.6 + t), S(3.2)))
    if F(14) <= t < F(18) + 0.5:                               # Lua
        ps.append(Part(E.icosphere(40, 3, '#C9CCD2'), chain(T(0, ALT_M + 42.5, 0)), shadow=False))
        for (ox, oz, r) in ((8, 0, 4), (-9, 7, 3), (3, 12, 5), (-4, -12, 3.5), (13, 9, 2.5)):
            ps.append(Part(E.icosphere(r, 2, '#A9ACB3'), chain(T(ox * 1.5, ALT_M + 42.5 - math.sqrt(1600 - (ox * 1.5) ** 2 - (oz * 0.8) ** 2) + 0.3, oz * 0.8)), shadow=False))
    if F(16) <= t < F(18) + 1.0:                               # astronauta
        ps += OB.robo(t).partes(M=chain(T(6.0, ALT_M - 6.5 + 0.4 * math.sin(t * 2), 3.0), Ry(-0.9), S(2.2)))
    return ps


def explode_toc(t):
    if T_BATE <= t < T_BATE + 0.7:
        u = (t - T_BATE) / 0.7; ps = []
        for k in range(14):
            a = k / 14 * 2 * math.pi
            r = 1 + 7 * u
            ps.append(Part(E.icosphere(0.35 * (1 - u) + 0.05, 1, '#FFE066'), chain(T(math.cos(a) * r, ALT_M + 1 + 0.4 * math.sin(k) * 3, math.sin(a) * r)), unlit=True, shadow=False))
        return ps
    return []


# ================================================================ Zé, jogador, juiz
def ze_pose(t):
    p = dict(armL=1.25, elbowL=2.2, sideL=-0.25, armR=1.25, elbowR=2.2, sideR=-0.25, expr='arrogante')
    if t >= F(19) + 0.6 and t < F(20):                       # leva a bolada
        p = AC.ACOES['susto'](t)
    elif F(20) <= t < F(22):
        p = AC.ACOES['cansado'](t)
    elif t >= F(22):
        p = dict(armR=1.6, maoR='joinha', elbowR=1.2, expr='feliz', armL=0.1)
    elif F(14) <= t < F(18):
        p = dict(armL=1.25, elbowL=2.2, sideL=-0.25, armR=1.25, elbowR=2.2, sideR=-0.25, expr='neutro', head_pitch=-0.35)
    p['boca'] = boca_fala(PAL, t)
    return p


def kicker(t):
    x0, z0 = -11.0, 0.0
    ta = F(2) + 0.3
    if t < ta:
        return jogador(x0, 0, z0, math.pi / 2, 'flamengo', t=t)
    if t < T_K - 0.15:
        u = (t - ta) / (T_K - 0.15 - ta)
        return jogador(float(lerp(x0, -0.9, u)), 0, z0, math.pi / 2, 'flamengo', pose=passada(6.5, t, correr=True), t=t)
    k = ease((t - (T_K - 0.15)) / 0.2)
    if t < T_K + 0.9:
        return jogador(-0.9, 0, z0, math.pi / 2, 'flamengo', pose=dict(chute=1.4 * k), t=t)
    if t < F(4) + 0.4 or True:
        pose = AC.ACOES['susto'](t) if t < F(12) else (AC.ACOES['comemorar'](t) if t >= F(19) else AC.ACOES['susto'](t))
        return jogador(-0.9, 0, z0, math.pi / 2, 'flamengo', pose=pose, t=t) if t < F(9) + 2.0 or t >= F(18) else []


def partes(t, cam):
    ps = list(ES.estadio(mandante='flamengo', visitante='cruzeiro', modo='dia', redes=False))
    ES.animar_torcida(t, 'pulando' if (T_K - 0.2 < t < F(9)) or t >= T_CAB else 'parada', 1.0)
    ps += cenario(t, cam) + bola_cena(t) + chama(t) + explode_toc(t) + kicker(t)
    if t < F(1) + 1.0 or True:
        ps += ze(ZP[0], 0.0, ZP[2], -0.5 if t < F(18) else -0.2, ze_pose(t), t=t) if True else []
    for tg, txt, pos, al in ((F(20) + 0.1, '3 DIAS', (ZP[0] - 0.4, 2.7, ZP[2]), 0.45),):
        if tg <= t < tg + 1.2:
            if pos is None:
                b = bola_pos(t); pos = (b[0] + 3.5, b[1] + 3.5, b[2] + 1.0)
            u = min(1.0, (t - tg) / 0.3); esc = ease(u) * (1 + 0.25 * math.sin(math.pi * u) * (1 - u))
            yaw = math.atan2(cam.pos[0] - pos[0], cam.pos[2] - pos[2])
            ps += TX.texto3d(txt, altura=al).partes(*pos, yaw=yaw, escala=max(esc, 0.01))
    return ps


# ================================================================ câmera
def PL(a, b, p0, o0, p1, o1): return (a, b, np.array(p0, float), np.array(o0, float), np.array(p1, float), np.array(o1, float))


def seguir(off0, off1, look=(0, 0, 0), look1=None):
    return ('seg', np.array(off0, float), np.array(off1, float), np.array(look, float), np.array(look1 if look1 is not None else look, float))


SOLO = [
    PL(0, 1.7, (-1.0, 1.7, 7.0), (1.4, 1.3, 1.5), (0.2, 1.5, 5.5), (1.4, 1.3, 1.5)),
    PL(1.7, F(1), (-7.5, 1.1, 5.5), (-0.2, 0.7, 0.2), (-6.5, 1.1, 5.0), (-0.2, 0.8, 0.2)),
    PL(F(1), F(2), (4.5, 1.3, 6.0), (1.4, 1.1, 1.5), (3.8, 1.3, 5.2), (1.4, 1.1, 1.5)),
    PL(F(2), T_K - 0.25, (-12.5, 1.3, 6.0), (-4.5, 1.0, 0.0), (-8.0, 1.2, 5.0), (-2.5, 1.0, 0.0)),
    PL(T_K - 0.25, F(4), (-4.0, 0.7, 5.0), (0.0, 1.5, 0.0), (-3.0, 0.6, 4.6), (0.0, 7.0, 0.0)),
]
SEG = {  # frase -> deslocamento da câmera em relação à bola
    4: seguir((-7, -4, 9), (-8, -2, 9), (0, 0, 0)),
    5: seguir((-12, 3, 11), (-12, 6, 11), (4, -2, 0)),
    6: seguir((-3, 1, 28), (-5, 1, 28), (0, 0, 0)),
    7: seguir((9, 0, 12), (9, -1, 12), (0, 0, 0)),
    8: seguir((-8, -3, 10), (-7, -1, 10), (0, 2, 0)),
    9: seguir((5, 11, 7), (6, 14, 7), (-3, -28, -6)),
    10: seguir((-9, 0, 13), (-9, 3, 13), (0, 0, 0)),
    11: seguir((7, -4, 11), (7, -2, 11), (0, 2, 0)),
    12: seguir((0, -9, 5), (0, -9, 3), (0, 6, 0)),
    13: seguir((3, 9, 13), (3, 11, 13), (0, -16, -3)),
    14: seguir((-11, 1, 12), (-9, 1, 10), (3, 0, 0)),
    15: seguir((-15, -3, 22), (-12, -2, 18), (0, 2, 0)),
    16: seguir((-5, -2, 9), (-4.5, -2, 8.5), (0, 0.8, 0)),
    17: seguir((-9, 0, 10), (-9, 0, 10), (3, 0, 1)),
    18: seguir((8, -14, 12), (7, -10, 9), (0, 0, 0)),
}


def camera(t):
    for a, b, p0, o0, p1, o1 in SOLO:
        if a <= t < b:
            u = ease((t - a) / (b - a)); return Camera(tuple(lerp(p0, p1, u)), tuple(lerp(o0, o1, u)), fov=52)
    B_ = bola_pos(t)
    for i in range(4, 19):
        if F(i) <= t < F(i + 1) or (i == 4 and t >= SOLO[-1][1] and t < F(5)):
            if i == 18 and t >= F(19) - 0.1:
                break
            _, o0, o1, l0, l1 = SEG[i]
            u = ease((t - F(i)) / (F(i + 1) - F(i)))
            off = lerp(o0, o1, u); lk = lerp(l0, l1, u)
            p = B_ + off
            if i == 9:
                p = np.array([B_[0] + off[0], B_[1] + off[1], B_[2] + off[2]]); look = np.array([0.0, 0.0, 0.0]) if False else B_ + lk
            else:
                look = B_ + lk
            if p[1] < 0.8:
                p[1] = 0.8
            return Camera(tuple(p), tuple(look), fov=54)
    # queda final no gramado
    if t < F(20):
        u = ease((t - (F(19) - 0.1)) / (F(20) - F(19) + 0.1))
        p = lerp((-6.0, 1.3, 9.0), (-3.4, 1.3, 5.0), u)
        look = np.array([ZP[0], max(float(B_[1]), 1.5), ZP[2]]) if t < T_CAB + 0.3 else np.array([ZP[0], 1.5, ZP[2]])
        return Camera(tuple(p), tuple(look), fov=54)
    if t < F(22):
        return Camera((ZP[0] - 3.8, 1.5, ZP[2] + 4.4), (ZP[0], 1.5, ZP[2]), fov=52)
    return Camera((ZP[0] - 4.2, 1.5, ZP[2] + 4.6), (ZP[0] + 0.3, 1.5, ZP[2]), fov=52)


def ENVT(t):
    k = float(np.clip((alt(t) - 700) / 900, 0, 1))
    e = LZ.entre('tarde', 'noite', k)
    kk = float(np.clip((alt(t) - 1100) / 700, 0, 1))
    if kk > 0:
        e['sky_top'] = tuple(np.asarray(e['sky_top']) * (1 - kk) + np.array([1, 2, 8]) * kk)
        e['sky_bot'] = tuple(np.asarray(e['sky_bot']) * (1 - kk) + np.array([3, 4, 14]) * kk)
        e['amb'] = max(e['amb'], 0.55); e['dif'] = max(e['dif'], 0.4)
    e['clouds'] = (alt(t) < 400)
    return e


# ================================================================ legendas
AMARELO, BRANCO, TINTA = (242, 194, 48), (255, 255, 255), (20, 20, 24)
LEG = [(0, 'E SE O CHUTE FOSSE TÃO FORTE QUE A BOLA VAI PRO *ESPAÇO*?'), (1, 'O ZÉ COLOCA A BOLA'), (2, 'O JOGADOR PEGA DISTÂNCIA'),
       (3, '*CHUTE!*'), (4, 'A BOLA SAI *VOANDO*'), (5, 'PASSA POR CIMA DO *PRÉDIO*'), (6, 'PASSA POR UM *AVIÃO*'),
       (7, 'OLHA O *FOGUETE*!'), (8, 'ELA *PASSOU ELE*!'), (9, 'O ESTÁDIO PARECE UMA *FORMIGA*'),
       (10, 'NUVENS E *PASSARINHOS*'), (11, 'O CÉU FICA *PRETO* E CHEIO DE ESTRELAS'), (12, 'MAS CALMA: *AINDA NÃO PAROU*!'),
       (13, 'A TERRA PARECE UMA *BOLINHA AZUL*'), (14, 'PASSA POR UM *SATÉLITE*'), (15, 'E *BATE NA LUA*!'), (16, '*TOC!*'),
       (17, 'O ASTRONAUTA NEM ENTENDEU'), (18, 'AGORA ELA VOLTA *PEGANDO FOGO*'), (19, 'E CAI NA CABEÇA DO *ZÉ*!'),
       (20, 'DEMOROU *TRÊS DIAS* PRA VOLTAR'), (21, '*AI!*'), (22, 'MAS O ZÉ GOSTOU'), (23, 'O *MELHOR CHUTE* DA HISTÓRIA'),
       (24, 'COMENTA: ATÉ ONDE VOCÊ *CHUTARIA*?')]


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
        partes = []
        for pedaco in ln.split('*'):
            partes.append((pedaco, am)); am = not am
        am = (ln.count('*') % 2 == 1) != False if False else am
        largura = sum(d.textlength(p, font=f) for p, _ in partes)
        x = (720 - largura) / 2
        for p, a in partes:
            d.text((x, y0 + i * alt), p, font=f, fill=AMARELO if a else BRANCO, stroke_width=7, stroke_fill=TINTA)
            x += d.textlength(p, font=f)
        # destaque aberto continua na linha seguinte
        am = am if ln.count('*') % 2 == 0 and False else am


def overlays(img, t):
    im = Image.fromarray(img)
    for i, txt in LEG:
        a = FR[i][1]; b = FR[i + 1][1] if i + 1 < len(FR) else DUR
        if a <= t < b:
            legenda(im, txt, t - a, y=(270 if i in (0, 24) else 1000), tam=(78 if i in (0, 24) else 62))
    return np.asarray(im)


def quadro(t):
    cam = camera(t)
    img = R.finish(R.render(partes(t, cam), cam, ENVT(t)))
    img = vinheta(bloom(img, limiar=225, forca=0.35), 0.2)
    return overlays(img, t)


# ================================================================ som
def trilha():
    SN.SONS['chute'] = A.kick
    ev = [(T_K, 'chute', -3), (F(2) + 0.2, 'whoosh', -14), (F(6) + 0.3, 'whoosh', -10), (F(7) + 0.5, 'whoosh', -8), (F(8), 'whoosh', -6),
          (F(12), 'whoosh', -6), (F(15) + 0.2, 'whoosh', -8), (T_BATE, 'tombo', -2), (T_BATE + 0.05, 'pop', -6), (F(18), 'whoosh', -4),
          (F(18) + 0.8, 'whoosh', -6), (T_CAB, 'tombo', -1), (T_CAB + 0.02, 'susto', -8), (F(21), 'boing', -8), (F(22), 'gol', -16)]
    for i, _ in LEG:
        ev.append((FR[i][1], 'whoosh', -28))
    x = SN.trilha(ev, DUR, ambientes=['estadio'], db_ambiente=-28, musica=-26)
    return SN.salvar_wav(x, os.path.join(OUT, 'som.wav'))


def mixar():
    import soundfile as sf
    v, sr = sf.read(os.path.join(HERE, 'voz_espaco.wav')); v = v.astype(np.float32)
    s, ssr = sf.read(os.path.join(OUT, 'som.wav'))
    import scipy.signal as sg
    if ssr != sr:
        s = sg.resample_poly(s, sr, ssr)
    n = int(DUR * sr)
    V = np.zeros(n, np.float32); V[:min(n, len(v))] = v[:n] / (np.max(np.abs(v)) + 1e-6) * 0.85
    S_ = np.zeros(n, np.float32); S_[:min(n, len(s))] = s[:n]
    env = np.abs(V); k = int(sr * 0.15); env = np.convolve(env, np.ones(k) / k, 'same'); duck = 1 - 0.55 * np.clip(env * 4, 0, 1)
    m = V + S_ * 0.8 * duck
    sf.write(os.path.join(OUT, 'mix.wav'), np.clip(m, -1, 1), sr)
    return os.path.join(OUT, 'mix.wav')


# ================================================================ render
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
    wav = trilha()
    for p in ps:
        assert p.wait() == 0
    lst = os.path.join(tmp, 'lista.txt')
    open(lst, 'w').write(''.join(f"file '{os.path.abspath(os.path.join(tmp, f'p{i}.mp4'))}'\n" for i in range(N)))
    sem = os.path.join(tmp, 'video.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', sem], check=True)
    mx = mixar()
    final = os.path.join(OUT, 'ze_espaco.mp4')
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
