"""E se o goleiro fosse uma geladeira? Short 9:16 no motor v12.1.
Uso (de dentro de motor/): python3 ../cenas/ze_geladeira.py SAIDA [still t...]"""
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
FR = json.load(open(os.path.join(HERE, 'frases_trampolim.json')))
DUR, FPS = FR[-1][2] + 0.15, 30
R = E.Renderer()
ENV = LZ.horario('tarde')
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


# ================================================================ elenco e física
G_ = 20.0                                   # gravidade de desenho animado
GX = FX - 0.9


def salto(t, t0, A):
    """altura de um salto de amplitude A começando em t0"""
    T_ = 2 * math.sqrt(2 * A / G_)
    u = (t - t0) / T_
    return 4 * A * u * (1 - u) if 0 <= u <= 1 else 0.0


def cadeia(ts, te, ampf, g=G_):
    """lista de (t0, A, T) de saltos seguidos até te"""
    out = []; t = ts
    while t < te:
        A = max(0.15, ampf(t)); T_ = 2 * math.sqrt(2 * A / g)
        out.append((t, A, T_)); t += T_
    return out


def alt(lista, t):
    for t0, A, T_ in lista:
        if t0 <= t < t0 + T_:
            u = (t - t0) / T_
            return 4 * A * u * (1 - u)
    return 0.0


# --- elenco
ELENCO = []                                  # (x, z, time, id)
for k in range(10):
    ELENCO.append((-34 + 3.2 * k + (k % 2) * 1.0, -12 + 2.7 * k - (0 if k < 5 else 0), 'flamengo'))
for k in range(10):
    ELENCO.append((34 - 3.2 * k - (k % 2) * 1.0, 12 - 2.7 * k, 'cruzeiro'))
ZAG = 5                                       # zagueiro (flamengo)
ZAG_POS = (-18.0, 0.0)
ATK = 10                                      # atacante (cruzeiro)
ATK_POS = (2.0, 3.0)
ELENCO[ZAG] = (ZAG_POS[0], ZAG_POS[1], 'flamengo')
ELENCO[ATK] = (ATK_POS[0], ATK_POS[1], 'cruzeiro')
GOL_POS = (GX - 2.6, 0.0)

rng = np.random.default_rng(11)
FASE = rng.uniform(0, 1, 40); AMPK = rng.uniform(4, 16, 40)


def amp_geral(k):
    def f(t):
        if t < F(2):
            return 0.0
        if t < F(7) - 0.2:
            return 0.45
        if t < F(10) - 0.2:
            return AMPK[k]
        if t < F(10) + 1.6:
            return max(0.4, AMPK[k] * (1 - (t - F(10) + 0.2) / 1.8))
        return 0.4
    return f


SCHED = {}
for k in range(20):
    if k == ZAG:
        ls = cadeia(F(2) + 0.1, F(3) + 0.35, lambda t: 0.4) + [(F(3) + 0.4, 4.0, 2 * math.sqrt(8 / G_))]
        t_ = F(3) + 0.4 + 2 * math.sqrt(8 / G_)
        ls += cadeia(t_, F(7) - 0.2, lambda t: 0.45) + cadeia(max(t_, F(7) - 0.2), F(15), amp_geral(k))
    elif k == ATK:
        ls = cadeia(F(2) + 0.1, F(5) + 0.15, lambda t: 0.4) + [(F(5) + 0.2, 9.0, 2 * math.sqrt(18 / G_)), (F(5) + 0.2 + 2 * math.sqrt(18 / G_), 22.0, 2 * math.sqrt(44 / G_))]
        t_ = ls[-1][0] + ls[-1][2]
        ls += cadeia(t_, F(15), amp_geral(k))
    else:
        ls = cadeia(F(2) + 0.12 * FASE[k] * 3, F(15), amp_geral(k))
    SCHED[k] = [x for x in ls if x[0] < F(15)]
# goleiro cruzeiro (índice 20) sobe com a bola
SCHED[20] = cadeia(F(2) + 0.1, F(9) + 0.25, lambda t: 0.4) + [(F(9) + 0.3, 12.0, 2 * math.sqrt(24 / G_))]
SCHED[20] += cadeia(SCHED[20][-1][0] + SCHED[20][-1][2], F(15), lambda t: 0.4)
SCHED[21] = cadeia(F(7) - 0.1, F(15), amp_geral(21))
# bola normal
BOLA_S = cadeia(F(4) - 0.1, F(9), lambda t: min(6.0, 1.0 + 2.5 * (t - F(4) + 0.1))) 
BOLA_S2 = cadeia(F(9) + 0.3, F(15), lambda t: 11.0 if t < F(9) + 0.4 else 0.5)


def bola_normal(t):
    if t < F(2) - 0.2 or t >= F(15):
        return bola((-0.5, 0.11, 2.2)) if t < F(2) - 0.2 else bola((GX - 4.5, 0.11, 0.0), giro=t * 8)
    if t < F(9):
        h = alt(BOLA_S, t) if t > F(4) - 0.1 else 0.0
        return bola((0.0, 0.11 + h, 0.0), giro=t * 14)
    h = alt(BOLA_S2, t)
    return bola((GX - 4.5, 0.11 + h, 0.0), giro=t * 14)


def pose_jog(k, t, y):
    if t >= F(15):
        return dict(head_pitch=-0.7, armL=0.3, armR=0.3, expr='surpreso') if t < F(19) else dict(expr='feliz', armL=2.9, armR=2.9)
    if y > 0.25:
        return dict(armL=2.6, armR=2.6, sideL=-0.5, sideR=-0.5, legL=0.4, legR=-0.2, expr='surpreso')
    return {}


def jogadores(t):
    out = []
    for k, (x, z, tm) in enumerate(ELENCO):
        y = alt(SCHED[k], t)
        yaw = math.pi / 2 if tm == 'flamengo' else -math.pi / 2
        out += jogador(x, y, z, yaw, tm, pose=pose_jog(k, t, y) or None, t=t, shadow_y=0.04, **({'lod': 0.7} if abs(x) > 6 else {}))
    # goleiros
    for gx, tm, kk, yaw in ((-GX + 2.6, 'athletico_2', 21, math.pi / 2), (GOL_POS[0], 'athletico_2', 20, -math.pi / 2)):
        y = alt(SCHED[kk], t)
        out += jogador(gx, y, 0.0, yaw, tm, pose=pose_jog(kk, t, y) or None, t=t, shadow_y=0.04, lod=0.8)
    return out


def juiz(t):
    if F(0) <= t < F(3):
        ap = F(1) + 0.6 <= t < F(1) + 1.1
        return jogador(-3.0, 0.0, -3.5, 0.3, 'arbitro', pose=dict(armR=2.4 if ap else 0.1, sideR=-0.2, elbowR=1.6 if ap else 0.3), t=t)
    return []


def mat():
    return [Part(E.box(106.0, 0.06, 70.0, '#26262B'), chain(T(0, -0.02, 0))),
            Part(E.box(102.0, 0.06, 66.0, '#2F6BFF'), chain(T(0, 0.0, 0)))]


# ---- Zé e a bola de ouro
X0 = -8.0
TK = F(12) + 0.2
T_HIT = F(19)
H = 120.0


def ouro_pos(t):
    u = t - TK
    D1 = F(15) - TK
    if t < TK:
        return None
    if t < F(15):
        s = u / D1
        return np.array([X0 + 0.6 + 1.2 * s, 0.35 + H * (0.25 * s + 0.75 * s ** 3), 0.0])
    s = (t - F(15)) / (T_HIT - F(15))
    if s < 1.0:
        return np.array([X0 + 1.8 + (0.1 - 1.8) * s * s, 0.9 + (H - 0.9) * (1 - s * s), 0.0])
    v = t - T_HIT
    if v < 1.0:
        y = 0.9 + 2.2 * max(0.0, 1 - ((v - 0.3) / 0.3) ** 2) if v > 0.0 else 0.9
        return np.array([X0 + 0.1 + 0.9 * v, y, 0.0])
    return np.array([X0 + 1.0 + 0.5 * (v - 1.0), 0.45, 0.0])


def ouro(p, g=0.0, esc=2.0):
    r = []
    for pt in bola((0, 0, 0), giro=g):
        r.append(Part(pt.mesh, chain(T(*p), S(esc)) @ pt.M, tint=(242, 194, 48, 0.9), glow=0.3))
    return r


def zeu(t):
    """(x, y, z), yaw, pose, escala_y ou None"""
    if t < F(1):
        p = dict(armL=1.25, elbowL=2.2, sideL=-0.25, armR=1.25, elbowR=2.2, sideR=-0.25, expr='arrogante'); p['boca'] = boca_fala(PAL, t)
        return (0.0, 0.0, 3.0), 0.3, p
    if t < F(10):
        return None
    t0, t1 = F(10), F(12) - 0.45
    if t < t1:
        u = (t - t0) / (t1 - t0)
        x = float(lerp(X0 - 24, X0, u)); zr = -18.0 * (1 - ease(u)); p = passada(7.0, t, correr=True)
        p.update(armR=0.5, elbowR=1.6, maoR='aberta', expr='feliz'); p['boca'] = boca_fala(PAL, t)
        return (x, 0.0, zr), math.atan2(24.0, 18.0 * 0.9 + 0.01), p
    if t < TK - 0.3:
        p = dict(expr='arrogante', armR=0.5, elbowR=1.6, armL=0.2); p['boca'] = boca_fala(PAL, t)
        return (X0, 0.0, 0.0), math.pi / 2, p
    if t < TK + 0.3:
        k = ease((t - (TK - 0.3)) / 0.3)
        p = dict(legR=-0.9 * k if t < TK else 1.3, expr='feliz', armL=0.8, sideL=0.4); p['boca'] = boca_fala(PAL, t)
        return (X0, 0.0, 0.0), math.pi / 2, p
    if t < T_HIT:
        p = dict(head_pitch=-0.7, armL=0.3, armR=0.3, expr='curioso'); p['boca'] = boca_fala(PAL, t)
        return (X0, 0.0, 0.0), math.pi / 2, p
    if t < F(21):
        p = AC.ACOES['susto'](t); p['boca'] = boca_fala(PAL, t)
        return (X0, 0.0, 0.0), math.pi / 2, p
    # quica até o céu
    u = t - F(21)
    if u < 0.55:
        y = 4 * 1.5 * (u / 0.55) * (1 - u / 0.55)
    elif u < 1.55:
        v = (u - 0.55) / 1.0; y = 4 * 5.0 * v * (1 - v)
    else:
        v = (u - 1.55) / 0.9; y = 3.0 * v + 70 * v * v * v
        if y > 400: y = 400
    p = dict(armL=2.9, armR=2.9, sideL=-0.5, sideR=-0.5, legL=0.4, expr='feliz')
    return (X0 + 0.3 * u, y, 0.0), math.pi / 2, p


def partes(t, cam):
    global T_
    T_ = t
    ps = list(ES.estadio(mandante='flamengo', visitante='cruzeiro', modo='dia', redes=False))
    festa = (F(7) <= t < F(10)) or t >= F(21)
    ES.animar_torcida(t, 'pulando' if festa else 'parada', 1.0)
    ps += ES.gol_rede(+1) + ES.gol_rede(-1)
    ps += mat()
    ps += jogadores(t) + juiz(t) + bola_normal(t)
    o = ouro_pos(t)
    z = zeu(t)
    if z:
        (x, y, zz), yaw, pose = z
        ps += ze(x, y, zz, yaw, pose, t=t)
    if F(10) <= t < TK:
        (x, y, zz), yaw, _ = z
        ps += ouro((x + 0.5, 1.0 + 0.04 * math.sin(t * 14), zz + 0.05), t * 2)
    elif o is not None:
        e = 2.0 + max(0.0, o[1]) / 9.0
        ps += ouro(o, t * 30, e)
    for tg, txt, pos, al in ((F(2), 'BOING!', (-6.0, 3.6, 0.0), 1.0), (F(11) + 0.4, 'R$ 1.000.000', (X0 + 1.0, 3.0, 0.0), 0.5),
                             (T_HIT, 'PLAFT!', (X0 + 1.5, 3.2, 0.0), 1.0)):
        if tg <= t < tg + 1.4:
            u = min(1.0, (t - tg) / 0.4); esc = ease(u) * (1 + 0.25 * math.sin(math.pi * u) * (1 - u))
            yaw = math.atan2(cam.pos[0] - pos[0], cam.pos[2] - pos[2])
            ps += TX.texto3d(txt, altura=al).partes(*pos, yaw=yaw, escala=max(esc, 0.01))
    return ps


# ================================================================ câmera
def PL(a, b, p0, o0, p1, o1): return (a, b, np.array(p0, float), np.array(o0, float), np.array(p1, float), np.array(o1, float))


def y_atk(t): return alt(SCHED[ATK], t)
def y_zag(t): return alt(SCHED[ZAG], t)


PLANOS = [
    PL(F(0), F(1), (3.2, 1.6, 9.5), (0.0, 1.2, 3.0), (2.2, 1.6, 8.0), (0.0, 1.2, 3.0)),
    PL(F(1), F(2), (2.5, 1.5, 3.0), (-3.0, 1.5, -3.5), (1.5, 1.5, 2.0), (-3.0, 1.5, -3.5)),
    PL(F(2), F(3), (-26, 7.0, 24), (-14, 2.0, 0.0), (-24, 6.0, 20), (-15, 2.0, 0.0)),
    PL(F(3), F(4), (-10.5, 1.2, 8.0), (-18, 1.5, 0), (-10.5, 2.5, 8.0), (-18, 4.5, 0)),
    PL(F(4), F(5), (6.0, 1.3, 6.0), (0, 2.0, 0), (6.0, 2.0, 6.0), (0, 4.0, 0)),
    PL(F(5), F(6), (9.0, 1.5, 11.0), (2, 3.0, 3), (9.0, 2.5, 11.0), (2, 7.0, 3)),
    PL(F(6), F(7), (11.0, 1.0, 14.0), (2, 6.0, 3), (11.0, 1.5, 14.0), (2, 17.0, 3)),
    PL(F(7), F(8), (-42, 14.0, 30), (-5, 4.0, 0), (-38, 12.0, 28), (-5, 5.0, 0)),
    PL(F(8), F(9), (-3, 0.7, 12.0), (0, 8.0, -2), (-3, 0.7, 11.0), (0, 10.0, -2)),
    PL(F(9), F(10), (GX - 14, 1.8, 7.0), (GX - 3.5, 2.0, 0), (GX - 13, 2.0, 6.0), (GX - 3.5, 8.0, 0)),
    PL(F(10), F(11), (-26, 3.0, 13.0), (-14, 1.0, 0.0), (-20, 3.0, 12.0), (-10, 1.2, 0.0)),
    PL(F(11), F(12), (X0 - 6, 1.6, 6.0), (X0 + 1, 1.3, 0.0), (X0 - 4, 1.6, 5.0), (X0 + 1, 1.3, 0.0)),
    PL(F(12), F(13), (X0 + 1.5, 0.9, 6.5), (X0 + 0.8, 1.0, 0.0), (X0 + 1.0, 0.9, 6.0), (X0 + 1.0, 1.4, 0.0)),
    PL(F(13), F(14), (X0 + 30, 1.2, 22.0), (X0 + 1, 12.0, 0), (X0 + 30, 1.2, 22.0), (X0 + 1, 12.0, 0)),
    PL(F(14), F(15), (X0 - 45, 3.0, 30.0), (X0 + 1, 40.0, 0), (X0 - 45, 3.0, 30.0), (X0 + 1, 50.0, 0)),
    PL(F(15), F(16), (X0 - 7, 1.4, 7.0), (X0 + 1, 60.0, 0), (X0 - 7, 1.4, 7.0), (X0 + 1, 70.0, 0)),
    PL(F(16), F(17), (X0 + 3, 1.0, 5.0), (X0 + 1, 40.0, 0), (X0 + 3, 1.0, 5.0), (X0 + 1, 45.0, 0)),
    PL(F(17), F(18), (X0 - 3, 1.0, 5.5), (X0 + 1, 40.0, 0), (X0 - 3, 1.0, 5.5), (X0 + 1, 35.0, 0)),
    PL(F(18), F(19), (X0 + 4, 1.2, 6.0), (X0 + 0.5, 12.0, 0), (X0 + 4, 1.2, 6.0), (X0 + 0.3, 6.0, 0)),
    PL(F(19), F(20), (X0 + 2.6, 1.1, 3.8), (X0, 1.1, 0), (X0 + 2.2, 1.1, 3.4), (X0, 1.1, 0)),
    PL(F(20), F(21), (X0 + 4.5, 1.7, 5.5), (X0, 1.2, 0), (X0 + 4.0, 1.7, 5.0), (X0, 1.2, 0)),
    PL(F(21), F(22), (X0 + 5.0, 1.2, 8.0), (X0 + 0.3, 2.0, 0), (X0 + 5.0, 1.2, 8.0), (X0 + 1.0, 18.0, 0)),
    PL(F(22), 999, (-30, 9.0, 26), (-4, 4.0, 0), (-26, 8.0, 22), (-4, 4.0, 0)),
]
TREM = [F(2), F(6) + 0.3, F(12) + 0.2, T_HIT]


def camera(t):
    for a, b, p0, o0, p1, o1 in PLANOS:
        if a <= t < b:
            u = ease((t - a) / (b - a)); p, o = lerp(p0, p1, u), lerp(o0, o1, u)
            if a == F(11):
                zz_ = zeu(t)[0]; zx = zz_[0]; p = np.array([zx + 7.0, 1.5, zz_[2] + 10.0]); o = np.array([zx + 0.5, 1.3, zz_[2]])
            if a == F(21):
                z = zeu(t); o = np.array([z[0][0], z[0][1] + 1.2, 0.0]); p = o + [5.0, 0.0, 8.0]; p[1] = max(1.2, o[1] * 0.4)
            for tt in TREM:
                p = p + CM.tremor(t, tt, 0.07)
            return Camera(tuple(p), tuple(o), fov=52)
    return Camera((-26, 8.0, 22), (-4, 4.0, 0), fov=52)


# ================================================================ legendas
AMARELO, BRANCO, TINTA = (242, 194, 48), (255, 255, 255), (20, 20, 24)
LEG = [(0, 'E SE O CAMPO FOSSE UM *TRAMPOLIM*?'), (1, 'O JUIZ APITA'), (2, '*BOING!*'), (3, 'O ZAGUEIRO VÊ A *TORCIDA* DE CIMA'),
       (4, 'E A BOLA NÃO PARA DE *QUICAR*'), (5, 'O ATACANTE PULA *MAIS ALTO*'), (6, 'PASSOU DO *TETO* DO ESTÁDIO!'),
       (7, 'O CAMPO INTEIRO *PULA*'), (8, '*VINTE* JOGADORES NO AR'), (9, 'ATÉ O GOLEIRO *SOBE*'), (10, 'MAS *CALMA*...'),
       (11, 'BOLA DE OURO DE *R$ 1 MILHÃO*'), (12, 'ELE *CHUTA*!'), (13, 'SOBE, SOBE, *SOBE*...'), (14, 'SAIU DO *ESTÁDIO*!'),
       (15, 'TODO MUNDO OLHA PRA *CIMA*'), (16, '*1*'), (17, '*2*'), (18, '*3*'), (19, '*PLAFT!*'), (20, 'CAIU EM CIMA DO *ZÉ*'),
       (21, 'ELE QUICA ATÉ O *CÉU*'), (22, 'COMENTA: QUE *CAMPO* VOCÊ QUERIA?')]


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
        for ip, pedaco in enumerate(ln.split('*')):
            if ip > 0:
                am = not am
            partes.append((pedaco, am))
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
            if i in (16, 17, 18):
                legenda(im, txt, t - a, y=560, tam=260)
            else:
                legenda(im, txt, t - a, y=(270 if i in (0, 22) else 940), tam=(84 if i in (0, 22) else 64))
    d = ImageDraw.Draw(im)
    if F(1) + 0.6 <= t < F(1) + 1.2:
        d.text((400, 330), 'PRIII!', font=font(70), fill=(255, 82, 82), stroke_width=7, stroke_fill=TINTA)
    return np.asarray(im)


def quadro(t):
    cam = camera(t)
    img = R.finish(R.render(partes(t, cam), cam, ENV))
    img = vinheta(bloom(img, limiar=225, forca=0.35), 0.2)
    return overlays(img, t)


# ================================================================ som
def trilha():
    SN.SONS['chute'] = A.kick
    ev = [(F(1) + 0.6, 'apito', -6), (F(2), 'boing', -4), (F(6) + 0.3, 'whoosh', -6), (F(12) + 0.2, 'chute', -2), (F(13), 'whoosh', -8),
          (F(11) + 0.4, 'kaching', -8), (T_HIT, 'tombo', -1), (T_HIT + 0.05, 'pop', -4), (F(21), 'boing', -4), (F(21) + 0.55, 'boing', -4),
          (F(21) + 1.55, 'whoosh', -4), (F(16), 'pop', -10), (F(17), 'pop', -10), (F(18), 'pop', -10), (F(10), 'whoosh', -14)]
    for k in range(20):
        for t0, A_, T_ in SCHED[k][:60]:
            if A_ >= 3 and k % 3 == 0:
                ev.append((t0, 'boing', -22))
    for t0, A_, T_ in BOLA_S[:4]:
        ev.append((t0, 'tombo', -14))
    for i, _ in LEG:
        ev.append((FR[i][1], 'whoosh', -26))
    x = SN.trilha(ev, DUR, ambientes=['estadio'], db_ambiente=-26, musica=-26)
    return SN.salvar_wav(x, os.path.join(OUT, 'som.wav'))


def mixar():
    import soundfile as sf
    v, sr = sf.read(os.path.join(HERE, 'voz_tramp.wav')); v = v.astype(np.float32)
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
    final = os.path.join(OUT, 'ze_trampolim.mp4')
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
