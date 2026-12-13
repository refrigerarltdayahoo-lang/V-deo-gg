"""E se a bola do jogo fosse de BOLICHE? Short 9:16 no motor v12.1 (futebol com absurdo).
Uso (de dentro de motor/): python3 ../cenas/ze_boliche.py SAIDA [still t...]"""
import os, sys, math, json, subprocess, copy
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'motor'))
import numpy as np
import engine as E
from engine import Camera, Part, T, S, Ry, Rx, chain
import estadio as ES
from estadio import FX, FZ
from jogador import jogador, bola, _bola_mesh
from extras import tecnico, taca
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
FR = json.load(open(os.path.join(HERE, 'frases_boliche.json')))
DUR, FPS = FR[-1][2] + 0.15, 30
R = E.Renderer()
ENV = LZ.horario('tarde')
ease = lambda u: (lambda v: v * v * (3 - 2 * v))(min(1.0, max(0.0, u)))
lerp = lambda a, b, u: np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * u
clamp = lambda u: min(1.0, max(0.0, u))


def F(i):
    return FR[i][1]


PAL = []
for txt, a, b in FR:
    ws = txt.split(); pesos = [max(2, len(w)) for w in ws]; tot = sum(pesos); c = a
    for w, p in zip(ws, pesos):
        d = (b - a - 0.1) * p / tot; PAL.append((w.strip('.,!?:').lower(), c, c + d)); c += d


def rot(k, ang):
    k = np.asarray(k, float); k = k / (np.linalg.norm(k) + 1e-9); c, s = math.cos(ang), math.sin(ang)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    R3 = np.eye(3) + s * K + (1 - c) * K @ K
    M = np.eye(4, dtype=np.float32); M[:3, :3] = R3
    return M


def tombar(parts, pivo, d, ang, subir=0.0):
    """gira as partes em torno dos pés (pivo) caindo na direção horizontal d (ang rad); subir = pulinho"""
    d = np.asarray(d, float); d = d / (np.linalg.norm(d) + 1e-9)
    Mr = chain(T(pivo[0] + d[0] * ang * 0.35, pivo[1] + subir, pivo[2] + d[1] * ang * 0.35), rot((d[1], 0, -d[0]), ang), T(-pivo[0], -pivo[1], -pivo[2]))
    out = []
    for p in parts:
        q = copy.copy(p); q.M = Mr @ p.M; out.append(q)
    return out


# ================================================================ posições
GX = FX - 1.3                        # goleiro
ZX = FX - 15.0                       # Zé
BX0 = ZX + 0.95
T_K = F(3) - 0.1                     # chute 1
T_P = F(5)                           # pimba no goleiro
T_K2 = F(13) - 0.05                  # chute 2
T_H = T_K2 + 0.62                    # bola chega no pino da frente
T_J = F(16) + 0.9                    # bola bate no juiz
T_T = F(18)                          # bola bate no técnico
T_ZC = F(20)                         # Zé começa a correr
T_Z = F(22) - 0.02                   # bola pega o Zé
RB_ = 0.176                          # raio da bola de boliche
JUIZ = (FX - 3.8, -4.6)
TEC = (FX - 6.0, 4.0)
ZEND = (ZX - 5.0 * (T_Z - T_ZC), 0.0)
BFIM = (ZEND[0] - 2.6, 0.5)

# pinos (os 10 do time azul)
SLOTS = []
for r in range(4):
    for j in range(r + 1):
        SLOTS.append((FX - 9.4 + 1.55 * r, (j - r / 2.0) * 1.45, r, j))
PINS = []
for i, (x, z, r, j) in enumerate(SLOTS):
    lado = 1.0 if (z > 0 or (z == 0 and i % 2)) else -1.0
    t0 = 14.2 + 0.09 * i
    arr = 17.4 + 0.07 * i
    PINS.append(dict(x=x, z=z, r=r, j=j, lado=lado, t0=t0, arr=arr, z0=lado * 17.0))
for p in PINS:
    out = (p['j'] - p['r'] / 2.0)
    p['dir'] = (1.0, 0.9 * out / max(1, p['r']) + (0.35 if p['r'] == 0 else 0.0))
    p['tf'] = T_H + 0.15 * p['r'] + 0.04 * p['j']


def pos_bola(t):
    """posição, deslocamento acumulado (para o giro) e direção"""
    y = RB_
    s0 = np.array([BX0, y, 0.0])
    if t < T_K:
        return s0, 0.0, np.array([1, 0, 0.0])
    if t < T_P:
        u = (t - T_K) / (T_P - T_K); p = lerp(s0, [GX - 0.4, y, 0.0], u); return p, np.linalg.norm(p - s0), np.array([1, 0, 0.0])
    if t < T_P + 0.7:
        u = (t - T_P) / 0.7; a = np.array([GX - 0.4, y, 0.0]); p = lerp(a, [FX + 1.6, y, 0.9], 1 - (1 - u) ** 2)
        return p, 13.5 + np.linalg.norm(p - a), np.array([1, 0, 0.0])
    if t < T_K2:
        return np.array([FX + 1.6, y, 0.9]), 0.0, np.array([1, 0, 0.0])
    # a bola do boliche volta ao pé do Zé? (nova bola do Zé pro 2º chute)
    s1 = np.array([ZX + 0.95, y, 0.0]); a = np.array([SLOTS[0][0] - 0.35, y, 0.0])
    if t < T_H:
        u = (t - T_K2) / (T_H - T_K2); p = lerp(s1, a, u); return p, np.linalg.norm(p - s1), np.array([1, 0, 0.0])
    b = np.array([JUIZ[0] - 0.35, y, JUIZ[1] + 0.1])
    if t < T_J:
        u = (t - T_H) / (T_J - T_H); p = lerp(a, b, 1 - (1 - u) ** 2); return p, 5 + np.linalg.norm(p - a), (b - a) / np.linalg.norm(b - a)
    c = np.array([TEC[0] + 0.3, y, TEC[1] - 0.35])
    if t < T_T:
        u = (t - T_J) / (T_T - T_J); p = lerp(b, c, u); return p, 12 + np.linalg.norm(p - b), (c - b) / np.linalg.norm(c - b)
    zc = lambda tt: np.array([ZX - 5.0 * max(0.0, tt - T_ZC), 0.0, 0.0])
    d = np.array([ZEND[0] + 0.45, y, 0.0])
    if t < T_Z:
        u = (t - T_T) / (T_Z - T_T); p = lerp(c, d, u ** 2.2); return p, 20 + np.linalg.norm(p - c), (d - c) / np.linalg.norm(d - c)
    e = np.array([BFIM[0], y, BFIM[1]])
    u = clamp((t - T_Z) / 1.0); p = lerp(d, e, 1 - (1 - u) ** 2); return p, 60 + np.linalg.norm(p - d), (e - d) / np.linalg.norm(e - d)


_hm = {}
def boliche(t):
    p, dist, d = pos_bola(t)
    if 'm' not in _hm:
        _hm['m'] = _bola_mesh(); _hm['h'] = E.box(0.026, 0.026, 0.026, '#15101F')
    ang = dist / RB_
    k = (d[2], 0.0, -d[0])
    Rr = rot(k, -ang) if False else rot((-d[2], 0.0, d[0]), ang) if False else rot((d[2], 0.0, -d[0]), ang)
    base = chain(T(*p), S(1.6), Rr)
    r = [Part(_hm['m'], base, tint=(112, 48, 196, 0.95))]
    for hx, hy, hz in ((-0.028, 0.104, 0.022), (0.028, 0.104, 0.022), (0.0, 0.104, -0.035)):
        r.append(Part(_hm['h'], chain(base, T(hx, hy, hz))))
    return r


# ================================================================ elenco
def goleiro(t):
    pose = dict(armL=0.5, armR=0.5, sideL=0.5, sideR=0.5, elbowL=1.9, elbowR=1.9, expr='arrogante')
    if t < T_P:
        return jogador(GX, 0, 0, -math.pi / 2, 'seu_time', pose=pose, t=t)
    u = (t - T_P) / 0.9
    if u < 1.0:
        x = GX + (FX + 1.35 - GX) * (1 - (1 - u) ** 2)
        ps = jogador(x, 0, 0.0, -math.pi / 2, 'seu_time', pose=dict(armL=2.6, armR=2.6, sideL=-0.4, sideR=-0.4, elbowL=0.5, elbowR=0.5, expr='bravo'), t=t)
        return tombar(ps, (x, 0, 0), (1, 0), 1.5 * ease(u * 1.5), subir=1.0 * 4 * u * (1 - u))
    ps = jogador(FX + 1.35, 0, 0.0, -math.pi / 2, 'seu_time', pose=dict(armL=2.6, armR=2.6, sideL=-0.4, sideR=-0.4, elbowL=0.5, elbowR=0.5, expr='bravo'), t=t)
    return tombar(ps, (FX + 1.35, 0, 0), (1, 0), 1.5, subir=0.12)


def pinos(t):
    out = []
    for i, p in enumerate(PINS):
        if t < p['t0']:
            continue
        if t < p['arr']:
            u = (t - p['t0']) / (p['arr'] - p['t0']); z = p['z0'] + (p['z'] - p['z0']) * u
            vel = abs(p['z'] - p['z0']) / (p['arr'] - p['t0'])
            yaw = 0.0 if p['lado'] < 0 else math.pi
            pose = passada(vel, t, correr=True)
            out += jogador(p['x'], 0, z, yaw, 'cruzeiro', pose=pose, t=t, lod=0.7)
            continue
        k = clamp((t - p['arr']) / 0.35)
        yaw = (math.pi if p['lado'] > 0 else 0.0) * (1 - ease(k)) + (-math.pi / 2) * ease(k) if True else 0
        pose = dict(expr='arrogante', armL=0.4, armR=0.4, sideL=0.3, sideR=0.3, elbowL=0.6, elbowR=0.6)
        if t >= p['tf'] - 0.25 and t < p['tf']:
            pose = dict(expr='panico', armL=2.4, armR=2.4, sideL=-0.5, sideR=-0.5)
        elif t >= p['tf']:
            pose = dict(expr='panico', armL=2.4, armR=2.4, sideL=-0.5, sideR=-0.5)
        ps = jogador(p['x'], 0, p['z'], yaw if k < 1 else -math.pi / 2, 'cruzeiro', pose=pose, t=t, lod=0.7)
        if t >= p['tf']:
            u = (t - p['tf']) / 0.6
            ps = tombar(ps, (p['x'], 0, p['z']), p['dir'], 1.5 * ease(u), subir=(0.5 * 4 * min(u, 1) * (1 - min(u, 1)) + 0.12 * min(u, 1)))
        out += ps
    return out


def juiz(t):
    pose = dict(armR=0.1, sideR=0.2, expr='arrogante')
    ps = jogador(JUIZ[0], 0, JUIZ[1], 2.2, 'arbitro', pose=pose, t=t)
    if t >= T_J:
        u = (t - T_J) / 0.6
        ps = tombar(ps, (JUIZ[0], 0, JUIZ[1]), (0.5, 1.0), 1.5 * ease(u), subir=0.5 * 4 * min(u, 1) * (1 - min(u, 1)) + 0.12 * min(u, 1))
    return ps if t >= F(15) - 1.0 else []


def tec(t):
    if t < F(17) - 0.3:
        return []
    u0 = clamp((t - (F(17) - 0.3)) / 1.6)
    x, z = TEC[0], TEC[1] + 8.0 * (1 - ease(u0))
    ps = tecnico(x, 0, z, math.pi, t=t, bravo=True)
    if t >= T_T:
        u = (t - T_T) / 0.6
        ps = tombar(ps, (x, 0, z), (0.7, -1.0), 1.5 * ease(u), subir=0.5 * 4 * min(u, 1) * (1 - min(u, 1)) + 0.12 * min(u, 1))
    return ps


def ze_estado(t):
    """(x, z, yaw, pose, queda)"""
    ycl = math.pi / 2
    pose = {}
    if t < F(12):
        pose = dict(expr='arrogante', armL=0.4, armR=0.4, sideL=0.4, sideR=0.4)
        if F(1) <= t < F(2):
            pose = dict(expr='feliz', armL=0.3, armR=1.6, elbowR=0.5, sideL=0.3)
        pose = dict(pose); pose['boca'] = boca_fala(PAL, t)
    # chutes
    for tk in (T_K, T_K2):
        if tk - 0.35 <= t < tk + 0.35:
            pose = dict(expr='feliz', armL=0.8, sideL=0.4)
            pose['legR'] = (-0.9 * ease((t - (tk - 0.35)) / 0.35)) if t < tk else 1.3
            pose['boca'] = boca_fala(PAL, t)
    if F(12) <= t < F(13) - 0.3:
        pose = dict(AC.ACOES['pensar'](t)); pose['breathe'] = 1.0; pose['boca'] = boca_fala(PAL, t)
    if F(13) - 0.3 <= t < T_K2 - 0.35:
        pose = dict(expr='arrogante', armL=0.8, sideL=0.4); pose['boca'] = boca_fala(PAL, t)
    if T_K + 0.35 <= t < F(12):
        pose = dict(expr='feliz', armL=0.4, armR=0.4); pose['boca'] = boca_fala(PAL, t)
    if T_K2 + 0.35 <= t < T_ZC - 0.3:
        pose = dict(AC.ACOES['bravo'](t)) if t < F(16) else dict(AC.ACOES['susto'](t))
        pose['boca'] = boca_fala(PAL, t)
    if t >= T_ZC - 0.3:
        ycl = math.pi / 2 + (-math.pi) * ease((t - (T_ZC - 0.3)) / 0.3)
    x, z = ZX, 0.0
    if t >= T_ZC:
        x = ZX - 5.0 * (min(t, T_Z) - T_ZC)
        pose = passada(5.0, t, correr=True); pose.update(expr='panico', armL=1.0, armR=1.0, sideL=0.5, sideR=0.5); pose['boca'] = boca_fala(PAL, t)
    queda = t >= T_Z
    if queda:
        pose = dict(expr='panico', armL=2.4, armR=2.4, sideL=-0.5, sideR=-0.5)
        if t >= F(24):
            pose = dict(expr='cansado' if False else 'feliz', armL=2.4, armR=2.4, sideL=-0.5, sideR=-0.5)
        pose['boca'] = boca_fala(PAL, t)
    return x, z, ycl, pose, queda


def parte_ze(t):
    x, z, yaw, pose, queda = ze_estado(t)
    ps = ze(x, 0, z, yaw, pose, t=t)
    if queda:
        u = (t - T_Z) / 0.6
        ps = tombar(ps, (x, 0, z), (-1, 0), 1.5 * ease(u), subir=0.6 * 4 * min(u, 1) * (1 - min(u, 1)) + 0.12 * min(u, 1))
    return ps


def partes(t, cam):
    ps = list(ES.estadio(mandante='flamengo', visitante='cruzeiro', modo='dia', redes=False))
    festa = (F(7) <= t < F(9)) or (F(14) <= t < F(17)) or t >= F(22)
    ES.animar_torcida(t, 'pulando' if festa else 'parada', 1.0)
    ps += ES.gol_rede(+1)
    ps += ES.gol_rede(-1)
    ps += goleiro(t) + pinos(t) + juiz(t) + tec(t) + parte_ze(t) + boliche(t)
    if t >= F(24) - 0.3:
        px = BFIM[0] - 1.2
        ps += [Part(taca(), chain(T(px - 0.6, 0.0, BFIM[1] - 2.2), S(1.2)))]
    for tg, txt, pos, al in ((F(7), 'GOL!', (FX - 4.5, 3.0, 0.0), 0.8), (F(14), 'STRIKE!', (FX - 7.5, 2.6, 0.0), 0.55),
                             (F(22), 'STRIKE!', (ZEND[0] + 0.5, 2.6, ZEND[1]), 0.75)):
        if tg <= t < tg + 1.1:
            u = min(1.0, (t - tg) / 0.4); esc = ease(u) * (1 + 0.25 * math.sin(math.pi * u) * (1 - u))
            yaw = math.atan2(cam.pos[0] - pos[0], cam.pos[2] - pos[2])
            ps += TX.texto3d(txt, altura=al).partes(*pos, yaw=yaw, escala=max(esc, 0.01))
    return ps


# ================================================================ câmera
def PL(a, b, p0, o0, p1, o1): return (a, b, np.array(p0, float), np.array(o0, float), np.array(p1, float), np.array(o1, float))


PLANOS = [
    PL(F(0), F(1), (ZX + 3.6, 1.5, 3.0), (ZX, 1.15, 0.0), (ZX + 2.9, 1.4, 2.3), (ZX + 0.2, 1.1, 0.0)),
    PL(F(1), F(2), (ZX + 2.2, 0.5, 1.8), (BX0, 0.3, 0.0), (ZX + 1.9, 0.5, 1.5), (BX0, 0.3, 0.0)),
    PL(F(2), T_K, (FX - 7.0, 1.5, 4.5), (GX, 1.2, 0.0), (FX - 6.0, 1.5, 3.8), (GX, 1.2, 0.0)),
    PL(T_K, F(4), (ZX + 1.5, 0.6, 3.6), (ZX + 3.0, 0.3, 0.0), (ZX + 4.5, 0.7, 3.8), (ZX + 6.0, 0.3, 0.0)),
    PL(F(4), T_P - 0.1, (FX - 9.0, 1.2, 6.0), (FX - 6.0, 0.5, 0.0), (FX - 6.0, 1.3, 4.8), (GX, 0.9, 0.0)),
    PL(T_P - 0.1, F(6), (FX - 5.0, 1.4, 4.0), (GX + 0.5, 1.0, 0.0), (FX - 3.8, 1.8, 4.5), (FX + 1.0, 1.0, 0.0)),
    PL(F(6), F(8), (FX - 7.0, 1.6, 6.0), (FX, 1.0, 0.0), (FX - 6.0, 1.6, 5.2), (FX + 0.5, 0.9, 0.0)),
    PL(F(8), F(9), (FX - 6.0, 1.4, -5.5), (FX + 1.0, 0.5, 0.0), (FX - 5.0, 1.4, -5.0), (FX + 1.2, 0.5, 0.0)),
    PL(F(9), F(10), (ZX + 3.2, 1.5, 2.6), (ZX, 1.2, 0.0), (ZX + 2.6, 1.5, 2.2), (ZX, 1.25, 0.0)),
    PL(F(10), F(10) + 2.2, (FX - 20, 3.6, 14.0), (FX - 7, 1.0, 0.0), (FX - 17, 3.2, 12.5), (FX - 7, 1.0, 0.0)),
    PL(F(10) + 2.2, F(11), (FX - 24, 2.2, 7.5), (FX - 8, 1.0, 0.0), (FX - 20, 2.0, 6.0), (FX - 7, 1.0, 0.0)),
    PL(F(11), F(12), (ZX - 3.0, 1.1, 1.1), (FX - 6.5, 1.0, 0.0), (ZX - 2.0, 1.1, 0.8), (FX - 6.5, 1.0, 0.0)),
    PL(F(12), F(13) - 0.3, (ZX + 2.6, 1.5, 1.2), (ZX, 1.45, 0.0), (ZX + 2.1, 1.5, 0.9), (ZX, 1.45, 0.0)),
    PL(F(13) - 0.3, F(14), (FX - 12.5, 0.9, 5.0), (FX - 10, 0.6, 0.0), (FX - 11.5, 1.0, 4.6), (FX - 8.5, 0.6, 0.0)),
    PL(F(14), F(15) + 0.2, (FX - 14.5, 2.4, 7.5), (FX - 6.5, 0.8, 0.0), (FX - 11.5, 3.2, 8.5), (FX - 6.0, 0.7, 0.0)),
    PL(F(15) + 0.2, F(16), (FX - 11.0, 3.5, 4.5), (FX - 5.0, 0.6, 0.0), (FX - 9.0, 3.4, 3.8), (FX - 5.0, 0.6, 0.0)),
    PL(F(16), F(17), (FX - 9.0, 1.6, -9.0), (JUIZ[0], 0.9, JUIZ[1]), (FX - 8.0, 1.6, -8.0), (JUIZ[0], 0.9, JUIZ[1])),
    PL(F(17), F(18) + 0.5, (FX - 13.0, 2.0, 9.5), (TEC[0], 1.0, TEC[1] - 1.0), (FX - 11.5, 2.0, 9.0), (TEC[0], 1.0, TEC[1] - 1.5)),
    PL(F(18) + 0.5, F(19), (FX - 15.0, 2.6, 10.0), (FX - 8.0, 0.6, 3.0), (FX - 17.0, 2.6, 9.0), (FX - 11.0, 0.6, 2.0)),
    PL(F(19), T_ZC, (ZX - 1.5, 1.4, 4.5), (ZX + 6.0, 0.8, 0.0), (ZX - 1.5, 1.4, 4.0), (ZX + 7.0, 0.8, 0.0)),
]
TREM = [T_P, T_H + 0.1, T_H + 0.5, T_J, T_T, T_Z]


def camera(t):
    if t >= T_ZC and t < T_Z:
        zx = ZX - 5.0 * (t - T_ZC); p = np.array([zx + 5.5, 1.5, 4.5]); o = np.array([zx + 1.6, 0.8, 0.0])
        return Camera(tuple(p), tuple(o), fov=52)
    if T_Z <= t < F(23):
        p = np.array([ZEND[0] + 2.6, 1.4, 3.4]); o = np.array([ZEND[0] - 0.4, 0.6, 0.0])
        for tt in TREM:
            p = p + CM.tremor(t, tt, 0.07)
        return Camera(tuple(p), tuple(o), fov=52)
    if F(23) <= t < F(24):
        u = ease((t - F(23)) / (F(24) - F(23)))
        return Camera(tuple(lerp((BFIM[0] + 5, 3.5, 6.0), (BFIM[0] + 3.5, 3.0, 5.0), u)), (BFIM[0] - 0.5, 0.4, 0.2), fov=52)
    if F(24) <= t < F(25):
        u = ease((t - F(24)) / (F(25) - F(24)))
        return Camera(tuple(lerp((BFIM[0] + 2.2, 0.55, 2.3), (BFIM[0] + 1.6, 0.6, 1.9), u)), (BFIM[0] - 0.7, 0.55, BFIM[1] - 0.3), fov=52)
    if t >= F(25):
        return Camera((BFIM[0] + 5.5, 2.0, 5.5), (BFIM[0] - 0.8, 0.6, 0.2), fov=52)
    for a, b, p0, o0, p1, o1 in PLANOS:
        if a <= t < b:
            u = ease((t - a) / (b - a)); p, o = lerp(p0, p1, u), lerp(o0, o1, u)
            for tt in TREM:
                p = p + CM.tremor(t, tt, 0.07)
            return Camera(tuple(p), tuple(o), fov=52)
    return Camera((ZX + 3, 1.5, 3), (ZX, 1.2, 0), fov=52)


# ================================================================ legendas
AMARELO, BRANCO, TINTA = (242, 194, 48), (255, 255, 255), (20, 20, 24)
LEG = [(0, 'E SE A BOLA DO JOGO FOSSE DE *BOLICHE*?'), (1, 'O ZÉ CHEGA COM A *BOLA ROXA*'), (2, 'O GOLEIRO *NEM LIGA*'), (3, '*CHUTE!*'),
       (4, 'A BOLA ROLA DEVAGAR'), (5, '*PIMBA!*'), (6, 'O GOLEIRO *VOA* PRA DENTRO DO GOL'), (7, '*GOL!*'), (8, 'UM *PINO* DERRUBADO'),
       (9, 'MAS O ZÉ QUER *MAIS*'), (10, 'OS *DEZ JOGADORES* VIRAM PINOS'), (11, 'A TORCIDA PRENDE A RESPIRAÇÃO'), (12, 'O ZÉ *RESPIRA FUNDO*'),
       (13, 'E CHUTA!'), (14, '*STRIKE!*'), (15, '*CAIU TODO MUNDO!*'), (16, 'NEM O *JUIZ* ESCAPOU'), (17, 'O *TÉCNICO* ENTRA NA FRENTE'),
       (18, 'TAMBÉM CAIU!'), (19, 'A BOLA VOLTA ROLANDO NA DIREÇÃO DO *ZÉ*'), (20, 'ELE TENTA *CORRER*'), (21, 'MAS A BOLA É *MAIS RÁPIDA*'),
       (22, '*STRIKE NO ZÉ!*'), (23, 'FIM DE JOGO'), (24, 'O MELHOR JOGADOR É A *BOLA DE BOLICHE*'), (25, 'COMENTA: QUE *BOLA* VOCÊ USARIA?')]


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
        am = (len(partes) > 1 and (len(partes) - 1) % 2 == 1) != (not am) if False else am
        largura = sum(d.textlength(p, font=f) for p, _ in partes)
        x = (720 - largura) / 2
        for p, a in partes:
            d.text((x, y0 + i * alt), p, font=f, fill=AMARELO if a else BRANCO, stroke_width=7, stroke_fill=TINTA)
            x += d.textlength(p, font=f)


def overlays(img, t):
    im = Image.fromarray(img)
    for i, txt in LEG:
        a = FR[i][1]; b = FR[i + 1][1] if i + 1 < len(FR) else DUR
        if a <= t < b:
            legenda(im, txt, t - a, y=(270 if i in (0, 25) else 960), tam=(84 if i in (0, 25) else 64))
    d = ImageDraw.Draw(im)
    if T_P <= t < T_P + 0.9:
        d.text((150, 380), 'PIMBA!', font=font(100), fill=(255, 82, 82), stroke_width=8, stroke_fill=TINTA)
    return np.asarray(im)


def quadro(t):
    cam = camera(t)
    img = R.finish(R.render(partes(t, cam), cam, ENV))
    img = vinheta(bloom(img, limiar=225, forca=0.35), 0.2)
    return overlays(img, t)


# ================================================================ som
def trilha():
    SN.SONS['chute'] = A.kick
    ev = [(T_K, 'chute', -4), (T_K2, 'chute', -4), (T_P, 'tombo', -2), (T_P + 0.05, 'boing', -8), (T_P + 0.9, 'tombo', -6),
          (F(7), 'gol', -14), (T_H, 'tombo', -2), (T_J, 'tombo', -3), (T_T, 'tombo', -3), (T_Z, 'tombo', -2), (T_Z + 0.02, 'boing', -6),
          (F(19), 'susto', -12), (F(10), 'whoosh', -12), (F(14) + 0.1, 'gol', -14), (F(22) + 0.1, 'gol', -16), (F(24), 'pop', -8)]
    ev += [(p['tf'] + 0.05, 'tombo', -10) for p in PINS] + [(p['tf'] + 0.1, 'pop', -16) for p in PINS[::2]]
    ev += [(p['arr'], 'passo', -22) for p in PINS]
    for i, _ in LEG:
        ev.append((FR[i][1], 'whoosh', -26))
    x = SN.trilha(ev, DUR, ambientes=['estadio'], db_ambiente=-26, musica=-26)
    return SN.salvar_wav(x, os.path.join(OUT, 'som.wav'))


def mixar():
    import soundfile as sf
    v, sr = sf.read(os.path.join(HERE, 'voz_boliche.wav')); v = v.astype(np.float32)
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
    final = os.path.join(OUT, 'ze_boliche.mp4')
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
