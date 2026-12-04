"""E se a bola do jogo fosse uma melancia? Short 9:16 no motor v12.1 (formato: desfecho no fim).
Uso: python3 cenas/ze_melancia.py SAIDA [still t...]"""
import os, sys, math, json, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'motor'))
import numpy as np
import engine as E
from engine import Camera, Part, T, S, Ry, Rx, chain
import estadio as ES
from estadio import FX, FZ
from jogador import jogador, bola
import objetos as OB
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
OUT = sys.argv[1] if len(sys.argv) > 1 else 'saida_mel'
os.makedirs(OUT, exist_ok=True)
FR = json.load(open(os.path.join(HERE, 'frases_melancia.json')))
DUR, FPS = FR[-1][2] + 0.15, 30
R = E.Renderer()
ENV = LZ.horario('tarde')
ease = lambda u: (lambda v: v * v * (3 - 2 * v))(min(1.0, max(0.0, u)))
lerp = lambda a, b, u: np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * u
F = lambda i: FR[i][1]

PAL = []
for txt, a, b in FR:
    ws = txt.split(); pesos = [max(2, len(w)) for w in ws]; tot = sum(pesos); c = a
    for w, p in zip(ws, pesos):
        d = (b - a - 0.1) * p / tot; PAL.append((w.strip('.,!?:').lower(), c, c + d)); c += d

GXK = FX - 1.0                       # linha do goleiro
SPOT = (FX - 12.5, 0.2)              # onde a melancia é chutada
T_K = F(4) - 0.2                     # chute
TE = F(6)                            # splash
MEL = OB.melancia(fatia=False)
GIG = 7.0                            # escala da melancia gigante
T_G0 = F(14)                         # começa a rolar
T_HIT = F(16) + 0.2                  # bate no goleiro
T_BURST = F(17) + 1.0                # estoura no fundo do gol
XG0 = FX - 16.0


def parab(p0, p1, t0, dur, alt, t):
    u = min(1.0, max(0.0, (t - t0) / dur)); p = lerp(p0, p1, u); p[1] += alt * 4 * u * (1 - u); return p


def mel(x, y, z, esc=1.0, roll=0.0):
    M = chain(T(x, 0, z), T(0, 0.16 * esc, 0), E.Rz(roll), T(0, -0.16 * esc, 0), T(0, y, 0), S(esc))
    return MEL.partes(M=M)


# ---------------------------------------------------------------- pedaços (determinístico)
_CH = {}
def pedaco_mesh(k, tam):
    key = (k, round(tam, 2))
    if key not in _CH:
        r = np.random.default_rng(100 + k); u = r.random()
        cor = '#F2414E' if u < 0.55 else '#FF8C94' if u < 0.72 else '#2E7D32' if u < 0.92 else '#1B1B1B'
        s = tam * (0.4 if u > 0.92 else 1.0)
        _CH[key] = E.box(s, s * 0.7, s, cor)
    return _CH[key]


def pedacos(t, t0, p0, n, vel, tam, seed, solo=False):
    out = []
    tau = t - t0
    if tau < 0:
        return out
    for k in range(n):
        r = np.random.default_rng(seed * 1000 + k)
        a = r.uniform(0, 2 * math.pi); v = r.uniform(0.3, 1.0) * vel
        v0 = np.array([v * math.cos(a) * 0.7 + (vel * 0.25 if solo else 0), r.uniform(0.4, 1.0) * vel * 0.9, v * math.sin(a)])
        p = np.array(p0, float) + v0 * tau - np.array([0, 4.9 * tau * tau, 0])
        s = tam * r.uniform(0.6, 1.4)
        if p[1] < s * 0.35:          # pousou: fica no chão
            tl = (v0[1] + math.sqrt(v0[1] ** 2 + 2 * 9.8 * max(p0[1] - s * 0.35, 0))) / 9.8
            p = np.array(p0, float) + v0 * tl * np.array([1, 0, 1]) * (1 + 0.15 * min(1, (tau - tl) * 2)) ; p[1] = s * 0.35
            tt = min(tau, tl); p[0] = p0[0] + v0[0] * tt; p[2] = p0[2] + v0[2] * tt
        out.append(Part(pedaco_mesh(k, tam), chain(T(*p), Ry(k + tau * 5), Rx(k * 0.7 + tau * 3), S(s / tam)), tint=None))
    return out


# ---------------------------------------------------------------- elenco
def goleiro(t):
    x, y, z, yaw = GXK, 0.0, 0.0, -math.pi / 2
    pose = {}
    if t < F(5):
        pose = dict(armL=0.9, armR=0.9, sideL=0.35, sideR=0.35, elbowL=0.8, elbowR=0.8, expr='neutro', bob=0.04 * math.sin(t * 9))
    elif t < TE:
        u = (t - F(5)) / (TE - F(5)); y = 1.0 * math.sin(math.pi * min(1, u * 1.0)) * 1.0
        pose = dict(armL=2.95, armR=2.95, sideL=-0.3, sideR=-0.3, elbowL=0.2, elbowR=0.2, maoL='aberta', maoR='aberta', expr='panico')
    elif t < F(11):
        pose = AC.ACOES['susto'](t - TE) if t < TE + 1.2 else AC.ACOES['nao_sei'](t)
    elif t < T_HIT - 1.6:
        pose = AC.ACOES['nao_sei'](t)
    elif t < T_HIT:
        pose = dict(armL=2.3, armR=2.3, sideL=-0.9, sideR=-0.9, elbowL=0.3, elbowR=0.3, expr='panico', tremor=0.5)
    else:
        xm = melao_x(t)
        u = min(1.0, (t - T_HIT) / 0.8)
        x = max(GXK, xm + 1.6) if t < T_BURST else min(FX + 1.0, GXK + 3.5 + 3 * (t - T_BURST))
        y = 0.3 + 0.5 * math.sin(min(1, (t - T_HIT) / 1.5) * math.pi) if t < T_BURST else max(0.0, 0.5 - 4 * (t - T_BURST))
        pose = dict(armL=2.3, armR=2.3, sideL=-0.9, sideR=-0.9, elbowL=0.4, elbowR=0.4, expr='panico', lean=-0.9 * ease(u), tremor=0.3)
        if t > T_BURST + 1.2:
            pose = AC.ACOES['cansado'](t)
    ps = jogador(x, y, z, yaw, 'mirassol', pose=pose or None, t=t)
    if t >= TE:                                       # todo vermelho
        k = ease((t - TE) / 0.25) * 0.55
        if t >= T_BURST:
            k = 0.75
        for p in ps:
            p.tint = (242, 65, 78, k)
    return ps


def melao_x(t):
    if t < T_G0:
        return XG0
    u = t - T_G0
    return XG0 + 0.338 * u * u


def melao_gigante(t):
    if t < F(12) + 0.7:
        return []
    u = (t - F(12) - 0.7) / 0.5
    esc = GIG * (ease(u) * (1 + 0.15 * math.sin(math.pi * min(1, u)))) if u < 1 else GIG
    x = melao_x(t)
    if t >= T_BURST:
        return []
    roll = -(x - XG0) / (0.16 * GIG) * -1 if t >= T_G0 else 0.0
    return mel(x, 0.0, 0.0, max(esc, 0.05), roll=roll)


def melao_pequeno(t):
    if t < F(2) - 1.0:                                  # no centro, com o Zé
        return mel(0.6, 0.0 + 0.04 * math.sin(t * 6), 1.3, 1.5, roll=0.0)
    if t < T_K:
        return mel(SPOT[0], 0.0, SPOT[1], 1.5)
    if t < TE:
        p = parab(np.array([SPOT[0], 0.3, SPOT[1]]), np.array([GXK - 0.5, 2.0, 0.0]), T_K, TE - T_K, 7.0, t)
        return mel(p[0], p[1] - 0.2, p[2], 1.5, roll=t * 9)
    return []


def striker(t):
    x, z, pose = FX - 22.5, 0.2, {}
    if t < F(3):
        pass
    elif t < T_K - 0.15:
        u = (t - F(3)) / (T_K - 0.15 - F(3)); x = float(lerp(FX - 22.5, FX - 13.4, u)); pose = passada(6.0, t, correr=True)
    elif t < T_K + 0.2:
        x = FX - 13.2; pose = dict(chute=1.4 * ease((t - (T_K - 0.15)) / 0.2))
    else:
        x = FX - 13.0; pose = AC.ACOES['comemorar'](t) if t > TE else AC.ACOES['bravo'](t)
    if t < F(2) - 1.0:
        return []
    return jogador(x, 0, z, math.pi / 2, 'flamengo', pose=pose or None, t=t)


def juiz(t):
    if F(2) <= t < F(4):
        ap = F(2) + 0.7 <= t < F(2) + 1.3
        return jogador(FX - 8.0, 0, -3.0, -0.2, 'arbitro', pose=dict(armR=2.4 if ap else 0.1, sideR=-0.2, elbowR=1.6 if ap else 0.3), t=t)
    return []


FUGA = [(FX - 11 + 2.5 * (k % 3), -9 + 2.2 * k) for k in range(9)]
def time_fugindo(t):
    out = []
    if t < F(12) + 0.5:
        return out
    for k, (x0, z0) in enumerate(FUGA):
        x, z, pose = x0, z0, {}
        t_run = F(14) + 0.1 * (k % 4)
        if t < F(13):
            pose = AC.ACOES['susto'](t) if k % 2 else AC.ACOES['nao_sei'](t)
        elif t < t_run:
            pose = AC.ACOES['susto'](t)
        else:
            u = t - t_run
            x = x0 - 3.0 * u - 1.2 * u * u * 0.5; z = z0 + (1 if z0 > 0 else -1) * 1.5 * u
            pose = passada(6.5, t, correr=True)
        yaw = math.pi / 2 if t < t_run else -math.pi / 2 - (0.4 if z0 > 0 else -0.4)
        out += jogador(x, 0, z, yaw, 'flamengo', pose=pose or None, t=t, lod=0.7)
    return out


def zeu(t):
    """Zé: no começo no centro; reaparece correndo com a melancia gigante; no fim, joinha."""
    if t < F(2):
        p = dict(armL=1.25, elbowL=2.2, sideL=-0.25, armR=1.25, elbowR=2.2, sideR=-0.25, expr='arrogante')
        if F(1) <= t < F(1) + 1.3:
            p = dict(armR=1.0, elbowR=0.4, sideR=0.1, armL=1.0, elbowL=0.4, sideL=0.1, expr='feliz', lean=0.1)
        p['boca'] = boca_fala(PAL, t)
        return (-0.3, 0.0, 2.8), -0.45, p
    t0, t1 = F(12) - 0.5, F(12) + 1.0
    if t < t0:
        return None
    if t < t1:
        u = (t - t0) / (t1 - t0); x = float(lerp(FX - 32, XG0 - 3.6, u)); z = float(lerp(-6.0, -2.0, u))
        p = passada(6.5, t, correr=True); p.update(expr='feliz'); p['boca'] = boca_fala(PAL, t)
        return (x, 0.0, z), math.atan2(XG0 - 3.6 - (FX - 32), 4.0), p
    if t < T_G0 + 0.2:
        p = dict(armR=1.5, sideR=0.15, elbowR=0.05, maoR='aponta', expr='arrogante', armL=0.2); p['boca'] = boca_fala(PAL, t)
        return (XG0 - 3.6, 0.0, -2.0), math.pi / 2 + 0.5, p
    if t < F(18):
        p = AC.ACOES['susto'](t - T_G0); p['boca'] = boca_fala(PAL, t)
        return (XG0 - 3.6 - 0.3 * min(1, t - T_G0), 0.0, -2.0), math.pi / 2 + 0.5, p
    p = dict(armR=1.6, maoR='joinha', elbowR=1.2, expr='feliz'); p['boca'] = boca_fala(PAL, t)
    return (FX - 7.5, 0.0, 3.6), math.pi / 2 + 0.7, p


def carro_cmp(t):
    if F(13) - 0.1 <= t < F(14):
        return OB.carro('#3A86FF').partes(XG0 - 0.5, 0.0, 6.2, yaw=math.pi / 2)
    return []


def ZTXT_pos(t):
    return (XG0 - 2.0, 4.5, -2.0)


def partes(t, cam):
    ps = list(ES.estadio(mandante='flamengo', visitante='mirassol', modo='dia', redes=False))
    festa = (F(10) <= t < F(11) + 0.6) or t >= T_BURST - 0.2
    ES.animar_torcida(t, 'pulando' if festa else 'parada', 1.0)
    ps += ES.gol_rede(-1)
    if T_HIT <= t < T_BURST + 1.0:
        ps += ES.gol_rede(+1, estufa=(0.0, 1.2, ease((t - T_BURST + 0.4) / 0.5) * 0.8))
    elif t >= T_BURST + 1.0:
        ps += ES.gol_rede(+1, estufa=(0.0, 1.2, 0.5))
    else:
        ps += ES.gol_rede(+1)
    ps += melao_pequeno(t) + melao_gigante(t) + carro_cmp(t)
    ps += goleiro(t) + striker(t) + juiz(t) + time_fugindo(t)
    ps += pedacos(t, TE, (GXK - 0.5, 2.0, 0.0), 55, 5.0, 0.16, 1)
    ps += pedacos(t, T_BURST, (FX + 0.6, 1.1, 0.0), 110, 6.5, 0.3, 2, solo=False)
    z = zeu(t)
    if z:
        (x, y, zz), yaw, pose = z
        ps += ze(x, y, zz, yaw, pose, t=t)
    for tg, txt, pos, al in ():
        if tg <= t < tg + 1.4:
            u = min(1.0, (t - tg) / 0.4); esc = ease(u) * (1 + 0.25 * math.sin(math.pi * u) * (1 - u))
            yw = math.atan2(cam.pos[0] - pos[0], cam.pos[2] - pos[2])
            ps += TX.texto3d(txt, altura=al).partes(*pos, yaw=yw, escala=max(esc, 0.01))
    return ps


# ---------------------------------------------------------------- câmera
def PL(a, b, p0, o0, p1, o1): return (a, b, np.array(p0, float), np.array(o0, float), np.array(p1, float), np.array(o1, float))
G = np.array([GXK, 1.0, 0.0])
PLANOS = [
    PL(F(0), F(0) + 1.2, (-0.9, 1.4, 8.6), (-0.2, 1.0, 2.0), (-0.7, 1.4, 7.4), (-0.2, 1.0, 2.0)),
    PL(F(0) + 1.2, F(1), (4.5, 1.2, 6.0), (0.4, 0.9, 1.5), (3.8, 1.2, 5.2), (0.2, 0.9, 1.5)),
    PL(F(1), F(2), (3.0, 1.5, 6.0), (-0.1, 1.2, 2.2), (2.4, 1.5, 5.4), (-0.1, 1.2, 2.2)),
    PL(F(2), F(3), (FX - 6, 1.5, -5.0), (FX - 8.0, 1.3, -3.0), (FX - 6.4, 1.5, -4.5), (FX - 8.0, 1.3, -3.0)),
    PL(F(3), F(4), (FX - 27, 1.4, 4.5), (FX - 14, 0.9, 0.2), (FX - 21, 1.4, 3.8), (FX - 12, 0.9, 0.2)),
    PL(F(4), F(4) + 1.2, (FX - 16, 2.0, 5.5), (FX - 10, 2.5, 0.0), (FX - 12, 2.0, 5.0), (FX - 6, 3.5, 0.0)),
    PL(F(4) + 1.2, F(5), (FX - 9, 1.6, 6.5), (FX - 3, 3.5, 0.0), (FX - 7, 1.6, 6.0), (FX - 2, 3.5, 0.0)),
    PL(F(5), TE - 0.35, (FX - 6.5, 1.3, 5.0), (GXK, 1.4, 0.0), (FX - 5.0, 1.3, 4.5), (GXK, 1.6, 0.0)),
    PL(TE - 0.35, F(8), (FX - 7.0, 2.0, 5.5), (GXK - 0.5, 1.8, 0.0), (FX - 6.0, 2.0, 5.0), (GXK - 0.5, 1.6, 0.0)),
    PL(F(8), F(9), (GXK - 3.0, 1.6, 3.0), (GXK, 1.5, 0.0), (GXK - 2.4, 1.6, 2.6), (GXK, 1.5, 0.0)),
    PL(F(9), F(10), (GXK - 2.2, 1.7, 1.4), (GXK, 1.6, 0.0), (GXK - 1.8, 1.7, 1.2), (GXK, 1.6, 0.0)),
    PL(F(10), F(11), (FX - 24, 4.0, 22.0), (FX - 8, 3.5, 0.0), (FX - 21, 4.0, 20.0), (FX - 8, 3.5, 0.0)),
    PL(F(11), F(12), (FX - 20, 1.6, 8.0), (FX - 22, 1.2, 0.0), (FX - 19, 1.6, 7.0), (FX - 22, 1.2, 0.0)),
    PL(F(12), F(12) + 1.5, (XG0 - 14, 1.8, 6.5), (XG0 - 3, 1.4, -1.5), (XG0 - 10, 1.8, 6.0), (XG0 - 3, 1.4, -1.0)),
    PL(F(12) + 1.5, F(13), (XG0 - 9, 1.6, 10.5), (XG0 - 1.5, 1.5, 0.0), (XG0 - 8, 1.6, 10.0), (XG0 - 1.0, 1.6, 0.0)),
    PL(F(13), F(14), (XG0 - 8, 2.2, 12.5), (XG0, 1.6, 2.5), (XG0 - 7, 2.2, 12.0), (XG0, 1.6, 2.5)),
    PL(F(14), F(15), (XG0 - 5, 2.0, 11.0), (XG0 + 1.5, 1.6, 0.0), (XG0 + 2, 2.2, 11.0), (XG0 + 6, 1.6, 0.0)),
    PL(F(15), T_HIT - 0.4, (FX - 9, 1.7, 6.0), (GXK - 2, 1.4, 0.0), (FX - 8, 1.7, 5.5), (GXK - 2, 1.4, 0.0)),
    PL(T_HIT - 0.4, T_BURST, (FX - 8.0, 1.8, 8.5), (FX - 1.0, 1.6, 0.0), (FX - 3.5, 1.8, 7.5), (FX, 1.5, 0.0)),
    PL(T_BURST, F(18), (FX - 7.0, 2.2, 7.5), (FX + 0.5, 1.8, 0.0), (FX - 6.0, 2.4, 7.0), (FX + 0.5, 2.0, 0.0)),
    PL(F(18), F(19), (FX - 24, 5.0, 20.0), (FX - 3, 2.5, 0.0), (FX - 21, 4.5, 18.0), (FX - 3, 2.5, 0.0)),
    PL(F(19), F(21), (FX - 8.5, 1.3, 3.0), (FX + 0.5, 0.8, 0.0), (FX - 6.5, 1.3, 2.4), (FX + 0.5, 0.8, 0.0)),
    PL(F(21), 999, (FX - 13.0, 1.6, 8.5), (FX - 7.5, 1.7, 3.6), (FX - 11.0, 1.6, 7.0), (FX - 7.5, 1.7, 3.6)),
]
TREM = [TE, F(12) + 0.7, T_HIT, T_BURST]


def camera(t):
    for a, b, p0, o0, p1, o1 in PLANOS:
        if a <= t < b:
            u = ease((t - a) / (b - a)); p, o = lerp(p0, p1, u), lerp(o0, o1, u)
            if a == F(4) and False:
                pass
            for tt in TREM:
                p = p + CM.tremor(t, tt, 0.08)
            return Camera(tuple(p), tuple(o), fov=52)
    return Camera((FX - 11.0, 1.6, 7.0), (FX - 7.5, 1.7, 3.6), fov=52)


# ---------------------------------------------------------------- legendas
AMARELO, BRANCO, TINTA = (242, 194, 48), (255, 255, 255), (20, 20, 24)
LEG = [(0, 'E SE A BOLA DO JOGO FOSSE UMA *MELANCIA*?'), (1, 'O ZÉ COLOCA NO MEIO DO CAMPO'), (2, 'O JUIZ APITA'), (3, 'UM JOGADOR *CORRE E CHUTA!*'),
       (4, 'A MELANCIA *VOA!*'), (5, 'O GOLEIRO PULA, E...'), (6, '*SPLASH!*'), (7, 'A MELANCIA *EXPLODIU!*'),
       (8, 'O GOLEIRO FICOU *TODO VERMELHO*'), (9, 'PARECE UM *TOMATE!*'), (10, 'A TORCIDA GRITA!'), (11, 'MAS O JOGO *CONTINUA!*'),
       (12, 'O ZÉ CHEGA COM OUTRA: *GIGANTE!*'), (13, 'DO TAMANHO DE UM *CARRO!*'), (14, 'ELA *ROLA* E TODO MUNDO CORRE'),
       (15, 'O GOLEIRO TENTA PARAR'), (16, '*NÃO PARA!*'), (17, 'ENTRA NO GOL E *LEVA O GOLEIRO*'),
       (18, 'FIM DE JOGO'), (19, 'E O GOLEIRO?'), (20, 'VIROU *SALADA DE FRUTAS!*'), (21, 'NINGUÉM FEZ GOL, MAS A TORCIDA GANHOU *SUCO*'),
       (22, 'COMENTA: QUE *FRUTA* SERIA A SUA BOLA?')]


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
        am = ln.count('*') % 2 == 1 and not (partes_ and False) if False else am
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
            legenda(im, txt, t - a, y=(270 if i in (0, 22) else 940), tam=(84 if i in (0, 22) else 64))
    d = ImageDraw.Draw(im)
    if F(2) + 0.7 <= t < F(2) + 1.5:
        d.text((400, 330), 'PRIII!', font=font(70), fill=(255, 82, 82), stroke_width=7, stroke_fill=TINTA)
    return np.asarray(im)


def quadro(t):
    cam = camera(t)
    img = R.finish(R.render(partes(t, cam), cam, ENV))
    img = vinheta(bloom(img, limiar=225, forca=0.35), 0.2)
    return overlays(img, t)


# ---------------------------------------------------------------- som
def trilha():
    SN.SONS['chute'] = A.kick
    ev = [(F(2) + 0.7, 'apito', -6), (T_K, 'chute', -4), (T_K + 0.1, 'whoosh', -10), (TE, 'splash', -2), (TE + 0.05, 'pop', -4),
          (TE + 0.3, 'tombo', -10), (F(12) + 0.7, 'boing', -4), (F(12) + 0.7, 'pop', -8), (F(14), 'whoosh', -8), (T_HIT, 'tombo', -2),
          (T_HIT, 'susto', -10), (T_BURST, 'splash', 0), (T_BURST, 'tombo', -3), (T_BURST + 0.1, 'gol', -14), (F(1), 'whoosh', -14),
          (F(9), 'pop', -10)]
    ev += [(T_BURST + 0.15 * k, 'pop', -18) for k in range(1, 8)]
    ev += [(F(14) + 0.5 * k, 'tombo', -22) for k in range(0, 6)]
    for i, _ in LEG:
        ev.append((FR[i][1], 'whoosh', -26))
    x = SN.trilha(ev, DUR, ambientes=['estadio'], db_ambiente=-26, musica=-26)
    return SN.salvar_wav(x, os.path.join(OUT, 'som.wav'))


def mixar():
    import soundfile as sf, scipy.signal as sg
    v, sr = sf.read(os.path.join(HERE, 'voz_melancia.wav')); v = v.astype(np.float32)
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
    final = os.path.join(OUT, 'ze_melancia.mp4')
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
