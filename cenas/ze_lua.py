"""E se uma pena e uma geladeira caíssem juntas na Lua? Short 9:16 no motor v12.1.
Uso (de dentro do repo): python3 cenas/ze_lua.py SAIDA [still t...]   (motor em ../motor)"""
import os, sys, math, json, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'motor'))
import numpy as np
import engine as E
from engine import Camera, Part, T, S, Ry, Rx, Rz, chain, plane
import objetos as OB
from objetos import B, E as EL, _obj
import modelos_fog as MF
import colisao as CO
import texto3d as TX
import luz as LZ
import camera as CM
import acoes as AC
import sons as SN
import audio as A
import particulas as PT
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
OUT = sys.argv[1] if len(sys.argv) > 1 else 'saida_ze'
os.makedirs(OUT, exist_ok=True)
FR = json.load(open(os.path.join(HERE, 'frases_lua.json')))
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

ENV_TERRA = LZ.horario('tarde')
ENV_LUA = dict(sky_top=(2, 3, 12), sky_bot=(10, 14, 34), amb=0.55, dif=0.9, clouds=False, shadow_k=0.4, ao=0.3,
               sol=tuple(np.array([0.55, 0.55, 0.62]) / np.linalg.norm([0.55, 0.55, 0.62])), sombra_alcance=120)
G_LUA, G_TERRA = 1.62, 9.8
H1, H2 = 3.0, 2.0                       # alturas da plataforma
T1 = math.sqrt(2 * H1 / G_TERRA)
TE = F(3) - 0.3                          # solta na Terra
TM1 = F(10) - 0.25                       # solta na Lua (1)
TM2 = F(19) + 0.05 - math.sqrt(2 * H2 / G_LUA)
TM3 = F(23) + 0.5 - math.sqrt(2 * H2 / G_LUA)
L1, L2, L3 = TM1 + math.sqrt(2 * H1 / G_LUA), TM2 + math.sqrt(2 * H2 / G_LUA), TM3 + math.sqrt(2 * H2 / G_LUA)
TJ = F(7) + 0.1                          # pulo lento do Zé na Lua
FASE = lambda t: 'hook' if t < F(1) else 'terra' if t < F(7) else 'lua1' if t < F(14) else 'lua2' if t < F(22) else 'lua3'

# ------------------------------------------------------------------ objetos
@__import__('functools').lru_cache(2)
def pena():
    P = [EL(0.55, 0.15, 0.02, '#FF5FA2', (0.1, 0.0, 0.0), sub=2), B(1.5, 0.03, 0.03, '#FFF1C0', (0.0, 0.0, 0.0)),
         EL(0.2, 0.05, 0.022, '#FFC2DC', (0.35, 0.05, 0.0))]
    for k in range(-3, 4):
        for sg in (1, -1):
            P.append(B(0.36, 0.022, 0.03, '#C2185B', (0.1 + 0.16 * k, sg * 0.07, 0.0), (0, 0, -sg * 0.7)))
    return _obj('pena', P, 'natureza')


OBJ = {}
def obj(nome):
    if nome not in OBJ:
        OBJ[nome] = {'pena': pena, 'geladeira': OB.geladeira, 'carro': lambda: OB.carro('#D93B3B'), 'vaca': lambda: OB.vaca(0.0),
                     'predio': lambda: OB.predio(3, larg=5.0), 'maleta': OB.maleta, 'nota': lambda: OB.nota(100)}[nome]()
    return OBJ[nome]

# nome, x, escala, yaw, queda-forma
ITENS1 = [('geladeira', -0.8, 1.0, 0.0), ('pena', 0.9, 1.0, 0.0)]
ITENS2 = [('pena', -2.7, 1.4, 0.0), ('carro', -0.5, 0.5, math.pi / 2), ('vaca', 1.3, 0.7, math.pi / 2), ('predio', 3.5, 0.4, 0.0)]
ITENS3 = [('maleta', -0.9, 2.2, 0.3), ('nota', 0.9, 9.0, 0.0)]


def _hy(nome, esc): o = obj(nome); return float((o.bmax - o.bmin)[1] / 2 * esc)


def montar(itens, H, g, dur=5.0):
    q = CO.Queda(chao=0.0, dur=dur, g=g)
    for nome, x, esc, yaw in itens:
        i = q.add(obj(nome), (x, H + _hy(nome, esc) + 0.002, 0.0), yaw=yaw, forma='caixa', quique=0.0, atrito=0.9, deita=(nome == 'nota'), escala=esc)
        if nome != 'nota':
            q.corpos[i]['deita'] = 1        # fica em pé (o motor tombaria objeto alto sozinho)
    return q.simular()


Q_T = montar([i for i in ITENS1 if i[0] != 'pena'], H1, G_TERRA, 3.0)
Q_L1 = montar(ITENS1, H1, G_LUA, 4.0)
Q_L2 = montar(ITENS2, H2, G_LUA, 4.0)
Q_L3 = montar(ITENS3, H2, G_LUA, 4.0)
PX1 = ITENS1[1][1]


def pena_terra(t):
    """Na Terra o ar segura a pena: desce devagar, balançando."""
    tau = max(0.0, t - TE); hy = 0.13; vF = H1 / 5.0
    y = max(hy + 0.01, H1 + hy - vF * tau); k = min(1.0, (H1 - y) / 0.3) if tau > 0 else 0.0
    liv = 1.0 if y > hy + 0.02 else 0.0
    x = PX1 + 0.45 * math.sin(1.7 * tau) * liv; rz = 0.45 * math.sin(1.7 * tau + 1.2) * liv
    o = pena()
    return o.partes(M=chain(T(x, y, 0.0), Rz(rz), Ry(0.5 * math.sin(2.3 * tau) * liv)))


def pena_y(t): return max(0.03, H1 - (H1 / 5.0) * max(0.0, t - TE))


def pos_item(fase, k, t):
    q, tt = {'terra': (Q_T, TE), 'lua1': (Q_L1, TM1), 'lua2': (Q_L2, TM2), 'lua3': (Q_L3, TM3)}[fase]
    return q, max(0.0, t - tt)


def plataforma(H, larg, cx=0.0):
    P = [B(larg, 0.22, 2.2, '#5E6B80', (cx, H - 0.11, 0)), B(0.35, H - 0.22, 0.35, '#39414F', (cx - larg / 2 + 0.25, (H - 0.22) / 2, -0.7)),
         B(0.35, H - 0.22, 0.35, '#39414F', (cx + larg / 2 - 0.25, (H - 0.22) / 2, -0.7)),
         B(larg, 0.06, 2.2, '#F2C230', (cx, H - 0.25, 0))]
    return _obj('plataforma', P, 'casa').partes()


# ------------------------------------------------------------------ cenário
def mundo(fase, cam):
    if fase == 'terra':
        ps = [Part(plane(900, 300, '#6FA55A'), T(0, 0, -60), layer=-1, shadow=False)]
        for x, z, s in [(-5.0, -4.0, 2), (6.5, -6.0, 1), (-10, -9, 3), (11, -3, 4)]:
            ps += OB.ipe(s, '#F5C518').partes(x, 0, z, yaw=s)
        return ps
    return MF.estrelas(cam.pos) + MF.terra((-60, 50, -230), 22) + MF.chao_lua().partes()


ZE_P = np.array([-1.7, 0.0, 1.9])
ZE_YAW = 0.55


def ze_estado(t):
    f = FASE(t); p = None; pos = ZE_P.copy(); yaw = ZE_YAW
    if f == 'hook':
        p = dict(armL=1.25, elbowL=2.2, sideL=-0.25, armR=1.25, elbowR=2.2, sideR=-0.25, expr='arrogante')
    elif f == 'terra':
        solto = t >= TE
        p = dict(armR=1.9, sideR=-0.25, elbowR=0.3, expr='arrogante') if not solto else dict(armR=0.4, expr='feliz' if t < F(5) else 'curioso')
    elif f == 'lua1':
        yaw = ZE_YAW
        if TJ <= t < TJ + 3.5:
            u = (t - TJ) / 3.5; pos = pos + [0, 2.4 * 4 * u * (1 - u), 0]
            p = dict(AC.ACOES['comemorar'](t)); p['expr'] = 'feliz'
        elif t < TM1:
            p = dict(armR=1.9, sideR=-0.25, elbowR=0.3, expr='arrogante')
        else:
            p = dict(armR=0.4, expr='surpreso' if t > L1 - 0.5 else 'feliz')
    elif f == 'lua2':
        pos = np.array([-4.3, 0.0, 2.0]); yaw = 0.7
        p = dict(armR=1.9, sideR=-0.25, elbowR=0.3, expr='arrogante') if t < TM2 else dict(AC.ACOES['susto'](t)) if t < L2 + 0.6 else dict(armR=0.4, expr='feliz')
        if t >= TM2 and t < L2 + 0.6:
            p['expr'] = 'surpreso'
    elif f == 'lua3':
        pos = np.array([-1.9, 0.0, 1.6])
        if t < TM3:
            p = dict(armR=1.9, sideR=-0.25, elbowR=0.3, expr='arrogante')
        elif t < F(25):
            p = dict(armR=0.4, expr='surpreso' if t < L3 + 0.6 else 'feliz')
        else:
            pos = np.array([0.0, 0.0, 3.2]); yaw = 0.0; p = dict(AC.ACOES['comemorar'](t))
    p['boca'] = boca_fala(PAL, t)
    return pos, yaw, p


def ze_partes(t):
    pos, yaw, pose = ze_estado(t)
    return ze(pos[0], pos[1], pos[2], yaw, pose, t=t)


def itens_partes(t):
    f = FASE(t); ps = []
    if f in ('hook', 'lua1'):
        ps += plataforma(H1, 3.4, 0.0)
        q, tau = Q_L1, max(0.0, t - TM1) if f == 'lua1' else 0.0
        ps += q.partes(tau)
    elif f == 'terra':
        ps += plataforma(H1, 3.4, 0.0)
        q, tau = Q_T, max(0.0, t - TE)
        ps += q.partes(tau) + pena_terra(t)
    elif f == 'lua2':
        ps += plataforma(H2, 9.2, 0.3)
        ps += Q_L2.partes(max(0.0, t - TM2)) if t >= F(14) + 0.0 else []
        # os de antes ficam no chão até a plataforma grande entrar
    else:
        ps += plataforma(H2, 3.6, 0.0)
        ps += Q_L3.partes(max(0.0, t - TM3))
    return ps


def poeiras(t):
    ps = []
    ev = []
    f = FASE(t)
    if f == 'terra':
        ev = [(TE + T1, (ITENS1[0][1], 0.05, 0.0), 1.2, '#CDB892')]
    elif f == 'lua1':
        ev = [(L1, (x, 0.05, 0.0), 1.1, '#BDB8AE') for _, x, _, _ in ITENS1]
    elif f == 'lua2':
        ev = [(L2, (x, 0.05, 0.0), 1.4, '#BDB8AE') for _, x, _, _ in ITENS2]
    elif f == 'lua3':
        ev = [(L3, (x, 0.05, 0.0), 0.8, '#BDB8AE') for _, x, _, _ in ITENS3]
    for t0, p, r, cor in ev:
        ps += PT.poeira(p, t, t0=t0, n=12, raio=r, cor=cor)
    return ps


def textos(t, cam):
    ps = []
    for tg, txt, pos, al, dur in (
            (F(1) + 0.05, 'TERRA', (0.0, 4.6, 1.0), 0.8, 1.5),             (F(7) + 0.05, 'LUA', (0.0, 4.9, 1.0), 1.4, 1.8), (L1 + 0.05, 'JUNTAS!', (0.1, 2.4, 1.7), 0.8, 1.6),
            (F(19), 'PLAFT!', (-0.3, 3.2, 1.8), 0.6, 1.1),             (F(12) + 0.2, 'SEM AR', (0.1, 2.5, 1.7), 0.7, 1.6)):
        if tg <= t < tg + dur:
            u = min(1.0, (t - tg) / 0.3); esc = ease(u) * (1 + 0.25 * math.sin(math.pi * u) * (1 - u))
            yaw = math.atan2(cam.pos[0] - pos[0], cam.pos[2] - pos[2])
            dist = float(np.linalg.norm(np.array(cam.pos) - np.array(pos))); al = min(al, 0.42 * dist / (0.74 * len(txt)))
            ps += TX.texto3d(txt, altura=al, cor='#F2C230').partes(*pos, yaw=yaw, escala=max(esc, 0.01))
    if F(17) <= t < F(18):
        pass
    return ps


def partes(t, cam):
    f = FASE(t)
    ps = list(mundo('terra' if f == 'terra' else 'lua', cam))
    ps += itens_partes(t) + ze_partes(t) + poeiras(t) + textos(t, cam)
    if f == 'lua2' and t < F(14):
        pass
    return ps


# ---------------------------------------------------------------- câmera
def PL(a, b, p0, o0, p1, o1): return (a, b, np.array(p0, float), np.array(o0, float), np.array(p1, float), np.array(o1, float))

PLANOS = [
    PL(F(0), F(1), (-0.2, 2.0, 10.8), (-0.1, 2.1, 0.5), (-0.1, 2.0, 9.4), (-0.1, 2.1, 0.5)),
    PL(F(1), F(2), (3.4, 2.4, 10.5), (-0.1, 2.0, 0.5), (2.4, 2.3, 9.5), (-0.2, 2.0, 0.5)),
    PL(F(2), F(3) - 0.2, (-0.2, 2.0, 10.5), (-0.1, 2.1, 0.5), (-0.1, 2.1, 9.2), (-0.1, 2.1, 0.5)),
    PL(F(3) - 0.2, F(4), (3.0, 0.9, 5.2), (-0.8, 0.8, 0.0), (2.4, 1.0, 4.6), (-0.4, 1.2, 0.0)),
    PL(F(4), F(7), (3.5, 1.8, 6.5), (0.9, 1.8, 0.0), (3.0, 1.2, 5.5), (0.9, 0.6, 0.0)),
    PL(F(7), F(8), (-0.5, 1.4, 9.5), (-1.5, 2.8, 1.9), (-0.9, 1.2, 8.5), (-1.5, 3.4, 1.9)),
    PL(F(8), F(9), (-2.6, 0.5, 6.5), (-1.6, 3.0, 1.9), (-2.2, 0.5, 6.0), (-1.6, 3.8, 1.9)),
    PL(F(9), F(10), (-0.2, 2.0, 10.5), (-0.1, 2.1, 0.5), (-0.1, 2.1, 9.2), (-0.1, 2.1, 0.5)),
    PL(F(10), F(11), (3.2, 1.9, 6.0), (0.0, 1.8, 0.0), (2.8, 1.2, 5.2), (0.0, 0.9, 0.0)),
    PL(F(11), F(12), (2.6, 1.0, 6.4), (0.1, 0.8, 0.0), (2.0, 0.9, 5.6), (0.1, 0.8, 0.0)),
    PL(F(12), F(13), (2.0, 1.0, 5.2), (0.1, 0.8, 0.0), (1.4, 0.9, 4.0), (0.1, 0.7, 0.0)),
    PL(F(13), F(14), (1.0, 0.7, 2.6), (0.9, 0.2, 0.0), (0.6, 0.6, 2.2), (0.9, 0.2, 0.0)),
    PL(F(14), F(15), (-2.0, 1.9, 8.5), (-4.0, 1.6, 2.0), (-2.6, 1.8, 6.5), (-4.2, 1.6, 2.0)),
    PL(F(15), F(16), (-1.5, 1.0, 15.5), (-0.5, 2.6, 0.0), (2.3, 1.0, 15.5), (1.3, 2.6, 0.0)),
    PL(F(16), F(17), (-2.6, 1.2, 6.5), (-2.7, 2.4, 0.0), (0.4, 1.0, 15.5), (0.4, 2.4, 0.0)),
    PL(F(17), F(18), (0.4, 1.0, 15.5), (0.4, 2.4, 0.0), (0.4, 1.0, 14.5), (0.4, 2.4, 0.0)),
    PL(F(18), F(19) + 0.1, (0.4, 1.6, 15.0), (0.4, 1.5, 0.0), (0.4, 1.0, 13.5), (0.4, 0.9, 0.0)),
    PL(F(19) + 0.1, F(20), (0.4, 0.9, 13.5), (0.4, 0.9, 0.0), (0.4, 1.2, 14.5), (0.4, 1.2, 0.0)),
    PL(F(20), F(21), (-3.0, 0.8, 10.0), (-1.5, 0.8, 0.0), (3.4, 0.8, 10.0), (2.0, 0.8, 0.0)),
    PL(F(21), F(22), (-1.8, 0.6, 5.6), (-2.7, 0.3, 0.0), (-2.4, 0.6, 4.8), (-2.7, 0.3, 0.0)),
    PL(F(22), F(23), (-0.3, 2.9, 6.2), (-0.5, 2.0, 0.5), (0.0, 2.9, 5.0), (0.0, 2.0, 0.3)),
    PL(F(23), F(24), (2.8, 1.5, 5.0), (0.0, 1.0, 0.0), (2.2, 0.8, 4.0), (0.0, 0.4, 0.0)),
    PL(F(24), F(25), (0.4, 1.5, 5.2), (0.0, 0.3, 0.0), (0.2, 1.3, 4.4), (0.0, 0.3, 0.0)),
    PL(F(25), 999, (0.0, 1.9, 6.5), (0.0, 1.9, 3.2), (0.0, 1.9, 5.6), (0.0, 1.9, 3.2)),
]
TREM = [TE + T1, L1, L2, L3]


def camera(t):
    for a, b, p0, o0, p1, o1 in PLANOS:
        if a <= t < b:
            u = ease((t - a) / (b - a)); p, o = lerp(p0, p1, u), lerp(o0, o1, u)
            if FASE(t) == 'terra' and F(4) <= t < F(7):                  # segue a pena
                y = pena_y(t); o = np.array([PX1, y, 0.0]); p = np.array([PX1 + 0.6, y + 0.4, 6.4]); o = np.array([PX1 - 0.3, y - 0.2, 0.0])
            for tt in TREM:
                p = p + CM.tremor(t, tt, 0.06)
            return Camera(tuple(p), tuple(o), fov=52)
    return Camera((0, 1.9, 5.6), (0, 1.9, 3.2), fov=52)


# ================================================================ legendas
AMARELO, BRANCO, TINTA = (242, 194, 48), (255, 255, 255), (20, 20, 24)
LEG = [(0, 'E SE UMA *PENA* E UMA *GELADEIRA* CAÍSSEM JUNTAS NA *LUA*?'), (1, 'PRIMEIRO, NA *TERRA*!'), (2, 'O ZÉ *SOLTA* AS DUAS'),
       (3, '*PLAFT!*'), (4, 'A *GELADEIRA* CHEGA PRIMEIRO!'), (5, 'E A *PENA*?'), (6, 'VAI BALANÇANDO, DE *BOBEIRA*'),
       (7, 'AGORA, NA *LUA*!'), (8, 'AQUI NÃO TEM *AR* NENHUM'), (9, 'O ZÉ *SOLTA* AS DUAS'), (10, 'E ELAS CAEM *JUNTAS*!'),
       (11, 'AO *MESMO TEMPO*!'), (12, 'PARECE *MÁGICA*, MAS É SÓ A *FALTA DE AR*'), (13, 'NADA *SEGURA* A PENA!'),
       (14, 'MAS CALMA, QUE O ZÉ *QUER MAIS*!'), (15, 'UM *CARRO*, UMA *VACA* E UM *PRÉDIO*!'), (16, 'TUDO JUNTO, COM A *PENA*!'),
       (17, '*TRÊS*, *DOIS*, *UM*, JÁ!'), (18, 'OLHA SÓ, OLHA SÓ!'), (19, '*PLAFT!*'), (20, 'CHEGARAM NO *MESMO INSTANTE*!'),
       (21, 'ATÉ A *PENA*!'), (22, 'A MALA DE *UM MILHÃO* E UMA *NOTINHA*!'), (23, 'E CAEM *JUNTAS*!'),
       (24, 'UM MILHÃO = UMA *NOTINHA*!'), (25, 'COMENTA: O QUE VOCÊ *SOLTARIA* NA LUA?')]


def overlays(img, t):
    im = Image.fromarray(img)
    for i, txt in LEG:
        a = FR[i][1]; b = FR[i + 1][1] if i + 1 < len(FR) else DUR
        if a <= t < b:
            legenda(im, txt, t - a, y=1000, tam=(70 if i in (0, 25) else 64))
    return np.asarray(im)


def quadro(t):
    cam = camera(t)
    img = R.finish(R.render(partes(t, cam), cam, ENV_TERRA if FASE(t) == 'terra' else ENV_LUA))
    img = vinheta(bloom(img, limiar=225, forca=0.35), 0.2)
    return overlays(img, t)


# ================================================================ som
def trilha():
    ev = [(TE + T1, 'tombo', -3), (L1, 'tombo', -5), (L1 + 0.05, 'pop', -10), (L2, 'tombo', -2), (L2 + 0.05, 'tombo', -5),
          (L3, 'tombo', -5), (F(7) + 0.05, 'whoosh', -8), (F(14) + 0.05, 'pop', -8), (F(14) + 0.1, 'whoosh', -10),
          (TE, 'whoosh', -10), (TM1, 'whoosh', -10), (TM2, 'whoosh', -8), (TM3, 'whoosh', -10), (F(22) + 1.5, 'kaching', -10),
          (F(13) + 0.1, 'susto', -14), (F(19), 'susto', -8), (F(17), 'pop', -10), (F(17) + 0.45, 'pop', -10), (F(17) + 0.9, 'pop', -10)]
    for i, _ in LEG:
        ev.append((FR[i][1], 'whoosh', -26))
    x = SN.trilha(ev, DUR, ambientes=[], db_ambiente=-26, musica=-26)
    return SN.salvar_wav(x, os.path.join(OUT, 'som.wav'))


def mixar():
    import soundfile as sf
    v, sr = sf.read(os.path.join(HERE, 'voz_lua.wav')); v = v.astype(np.float32)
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
    hi = False
    for i, ln in enumerate(linhas):
        partes = []
        for k, pedaco in enumerate(ln.split('*')):
            if k > 0:
                hi = not hi
            partes.append((pedaco, hi))
        largura = sum(d.textlength(p, font=f) for p, _ in partes)
        x = (720 - largura) / 2
        for p, a in partes:
            d.text((x, y0 + i * alt), p, font=f, fill=AMARELO if a else BRANCO, stroke_width=7, stroke_fill=TINTA)
            x += d.textlength(p, font=f)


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
    final = os.path.join(OUT, 'ze_lua.mp4')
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
