"""E se chovesse bolas de futebol no meio do jogo? Short 9:16 no motor v12.1 (formato: contagem crescente + desfecho no fim).
Uso: python3 cenas/ze_chuva.py SAIDA [still t...]   (motor em ../motor)"""
import os, sys, math, json, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'motor'))
import numpy as np
import engine as E
from engine import Camera, Part, T, S, Ry, Rx, chain
import estadio as ES
from estadio import FX, FZ
from jogador import jogador, _bola_mesh
import particulas as PT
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
OUT = sys.argv[1] if len(sys.argv) > 1 else 'saida_chuva'
os.makedirs(OUT, exist_ok=True)
FR = json.load(open(os.path.join(HERE, 'frases_chuva.json')))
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

SC = 2.6                              # bola em escala de desenho (legível no celular)
RB = 0.11 * SC
ZP = (FX - 11.0, 4.0)                 # Zé (fica sempre aqui)
GK = (FX - 1.0, 0.0)                  # goleiro
T_ZB = F(17) + 0.15                   # Zé lança
T_GOL = F(17) + 1.2                   # bola entra no gol
HMAX = 1.45
HT = [(0, 0), (F(12), 0), (F(12) + 1.5, 0.2), (F(13) + 1.5, 0.55), (F(13) + 2.9, 1.05), (F(14) + 1.4, HMAX), (999, HMAX)]
H = lambda t: float(np.interp(t, [a for a, _ in HT], [b for _, b in HT]))


def bola_m(x, y, z, giro=0.0, sc=SC):
    return Part(_bola_mesh(), chain(T(x, y, z), Ry(giro * 0.7), Rx(giro), S(sc)), shadow_y=0.0 if y < 3 else None)


def quica(t, ts, h0, e=0.5, base=RB):
    """altura do centro: cai de h0 a partir de ts, quica (e) até parar. None = ainda não nasceu."""
    if t < ts:
        return None
    tau = t - ts; tf = math.sqrt(2 * h0 / 9.8)
    if tau < tf:
        return base + h0 - 4.9 * tau * tau
    tau -= tf; v = 9.8 * tf
    for _ in range(4):
        v *= e; d = 2 * v / 9.8
        if tau < d:
            return base + v * tau - 4.9 * tau * tau
        tau -= d
    return base


def parab(p0, p1, t0, dur, alt, t):
    u = min(1.0, max(0.0, (t - t0) / dur)); p = lerp(p0, p1, u); p[1] += alt * 4 * u * (1 - u); return p


# ---------------------------------------------------------------- chuva
HX = lambda r, a, b: float(a + (b - a) * r)
CHUVA = []                             # (ts, h0, x, z) bolas que ficam no chão (fase "cem")
_r = np.random.default_rng(7)
T_C0 = F(4) - 0.2
NC = 150
for k in range(NC):
    u = (k / NC) ** 1.4
    ts = (F(2) + 0.1 + 0.2 * k) if k < 6 else (T_C0 - 0.5 + (k - 6) / 100 * 1.6) if k < 106 else (F(5) + (k - 106) / 44 * (F(12) - 0.8 - F(5)))
    CHUVA.append((ts, float(_r.uniform(6, 13)), HX(_r.random(), FX - 25, FX - 3), HX(_r.random(), -13, 13)))
MIL = []                               # (ts, h0, x, z) fase "mil": pousam em cima do tapete de bolas
T_M0 = F(12) - 0.2
NM = 420
for k in range(NM):
    ts = T_M0 + (k / NM) * (F(18) - T_M0 - 0.2)
    MIL.append((ts, float(_r.uniform(10, 18)), HX(_r.random(), FX - 26, FX - 0.8), HX(_r.random(), -14, 14)))
SURF = [(HX(_r.random(), FX - 27, FX - 0.5), HX(_r.random(), -15, 15), _r.random() * 6.3) for _ in range(300)]
SURF.sort(key=lambda p: -p[0])


def bola0(t):
    """Primeira bola: desce devagar, depois cai e quica."""
    x, z = FX - 11.6, 7.4
    if t < F(1) - 0.2:
        return bola_m(x, RB + 2.6 - 0.1 * t, z, giro=t * 1.5)
    y = quica(t, F(1) - 0.2, 2.6 - 0.1 * (F(1) - 0.2), 0.45)
    return bola_m(x, y, z, giro=t * 2.5)


def chuva(t, cam=None):
    out = [bola0(t)]
    cp = np.array(cam.pos if cam is not None else (0, 99, 0), float)
    perto = lambda x, y, z: np.linalg.norm(np.array([x, y, z]) - cp) < 3.2
    if t > F(12) + 0.5:
        pass
    for k, (ts, h0, x, z) in enumerate(CHUVA):
        y = quica(t, ts, h0, 0.5)
        if y is None:
            continue
        if t > F(12) + 0.6 and y <= RB + 0.01:
            continue
        out.append(bola_m(x, max(y, RB), z, giro=ts * 3 + (t - ts) * (0 if y <= RB + 0.01 else 4)))
    if t >= T_M0:
        h = H(t)
        for k, (ts, h0, x, z) in enumerate(MIL):
            y = quica(t, ts, h0, 0.35, base=0.0)
            if y is None:
                continue
            pous = (t - ts) > math.sqrt(2 * h0 / 9.8) + 0.9
            if pous:
                continue
            yy = y + H(ts + math.sqrt(2 * h0 / 9.8)) + RB
            if not perto(x, yy, z):
                out.append(bola_m(x, yy, z, giro=k + (t - ts) * 5))
        # tapete de bolas em cima da lâmina
        nvis = int(len(SURF) * min(1.0, (t - T_M0) / 2.5))
        for k in range(nvis):
            x, z, g = SURF[k]
            if not perto(x, h + RB, z):
                out.append(bola_m(x, h + RB * 0.85, z, giro=g))
    return out


def tapete(t):
    h = H(t)
    if h < 0.03:
        return []
    return [Part(E.box(2 * FX + 2, h, 2 * FZ + 2, '#D6D8D2'), T(0, h / 2, 0), shadow=False)]


# ---------------------------------------------------------------- elenco
def ps_time(t):
    """Jogadores do time: olham pro céu, chutam tudo, nadam."""
    out = []
    for k in range(8):
        x = FX - 24 + 2.6 * (k % 4) + 0.7 * (k // 4); z = -9 + 2.5 * k
        pose = {}
        if t < F(5):
            pose = dict(head_pitch=-0.7, armL=0.6, armR=0.6) if t > F(2) else {}
        elif t < F(7):
            ph = (t - F(6) + 0.16 * k) % 0.7
            pose = dict(chute=1.3 * ease(1 - abs(ph - 0.15) / 0.2)) if t > F(6) else dict(head_pitch=-0.5)
        elif t < F(15):
            pose = AC.ACOES['susto'](t + k) if k % 2 else AC.ACOES['nao_sei'](t + k)
        else:
            s = math.sin(t * 5 + k)
            pose = dict(armL=2.2 + 0.7 * s, armR=2.2 - 0.7 * s, sideL=0.3, sideR=0.3, lean=0.6, expr='feliz')
        out += jogador(x, 0, z, math.pi / 2 + 0.25 * math.sin(k), 'flamengo', pose=pose or None, t=t, lod=0.7)
    return out


def chutes(t):
    out = []
    if F(6) <= t < F(7) + 0.5:
        for k in range(8):
            for j in range(3):
                ts = F(6) + 0.16 * k + 0.7 * j + 0.15
                if ts <= t < ts + 1.6:
                    x0 = FX - 24 + 2.6 * (k % 4) + 0.7 * (k // 4) + 0.5; z0 = -9 + 2.5 * k
                    r = np.random.default_rng(k * 10 + j)
                    p1 = np.array([x0 + r.uniform(4, 14), 0.2, z0 + r.uniform(-8, 8)])
                    p = parab(np.array([x0, 0.4, z0]), p1, ts, 1.4, r.uniform(3, 6), t)
                    out.append(bola_m(p[0], p[1], p[2], giro=t * 9))
    return out


def juiz(t):
    y = -1.35 * ease((t - F(15)) / 3.6) if t >= F(15) else 0.0
    x, z = FX - 12.0, -2.2
    pose = {}
    if F(5) + 0.4 <= t < F(5) + 1.3:
        pose = dict(armR=2.4, sideR=-0.2, elbowR=1.6)
    elif t >= F(15):
        s = math.sin(t * 6)
        pose = dict(armL=2.8 + 0.3 * s, armR=2.8 - 0.3 * s, sideL=-0.4, sideR=-0.4, expr='panico')
    elif t >= F(11):
        pose = AC.ACOES['susto'](t)
    return jogador(x, y, z, 0.3, 'arbitro', pose=pose or None, t=t)


def goleiro(t):
    x, y, z = GK[0], 0.0, 0.0
    pose = dict(armL=0.9, armR=0.9, sideL=0.35, sideR=0.35, elbowL=0.8, elbowR=0.8, expr='neutro', bob=0.04 * math.sin(t * 9))
    if t >= F(7):
        u = t - F(7)
        if u < 2.2:                                   # três defesas
            k = min(2, int(u / 0.73)); ph = (u % 0.73) / 0.73
            zz = (-1.6, 1.8, -1.0)[k]
            z = zz * math.sin(math.pi * min(1, ph * 1.1)); y = 0.6 * math.sin(math.pi * ph)
            pose = dict(armL=2.9, armR=2.9, sideL=-0.3, sideR=-0.3, elbowL=0.2, elbowR=0.2, maoL='aberta', maoR='aberta', expr='panico', lean=0.5 * (1 if zz > 0 else -1))
        elif t < F(8) + 0.3:
            pose = AC.ACOES['susto'](t)
        else:
            pose = AC.ACOES['nao_sei'](t)
    if t >= F(15):
        pose = dict(armL=2.8, armR=2.8, sideL=-0.5, sideR=-0.5, expr='panico')
    return jogador(x, y, z, -math.pi / 2, 'mirassol', pose=pose, t=t)


def tecnico(t):
    x, z = FX - 13.0, -FZ - 1.6
    pose = dict(armL=2.6, armR=2.6, sideL=-0.4, sideR=-0.4, expr='bravo') if t < F(8) + 1.9 else AC.ACOES['bravo'](t)
    return jogador(x, 0, z, 0.0, 'mirassol', pose=pose, t=t)


def bolas_especiais(t):
    out = []
    # defesas: bolas chutadas no goleiro
    if F(7) <= t < F(8):
        for k, zz in enumerate((-1.6, 1.8, -1.0)):
            ts = F(7) + 0.73 * k
            if ts - 0.45 <= t < ts + 0.9:
                p = parab(np.array([FX - 16.0, 0.5, zz * 0.3]), np.array([GK[0] - 0.6, 1.0, zz]), ts - 0.45, 0.6, 0.3, t) if t < ts + 0.15 else \
                    parab(np.array([GK[0] - 0.6, 1.0, zz]), np.array([GK[0] - 6, 0.2, zz * 3]), ts + 0.15, 0.75, 2.5, t)
                out.append(bola_m(p[0], p[1], p[2], giro=t * 12))
        # a quarta cai na cabeça
        ts = F(7) + 2.2
        y = quica(t, ts, 8.0, 0.5, base=2.0 + 0.0) if t >= ts else None
        if y is not None:
            tf = math.sqrt(2 * 8.0 / 9.8)
            out.append(bola_m(GK[0], y, GK[1], giro=t * 5))
    # técnico leva na boca
    ts = F(8) + 1.4
    if t >= ts:
        y = quica(t, ts, 9.0, 0.55, base=1.55)
        out.append(bola_m(FX - 13.0, y, -FZ - 1.4, giro=t * 6))
    # Zé lança
    if T_ZB <= t < T_GOL + 0.5:
        p0 = np.array([ZP[0] + 0.6, HMAX + 0.55, ZP[1]]); p1 = np.array([FX - 0.5, 1.1, 0.3])
        p = parab(p0, p1, T_ZB, T_GOL - T_ZB, 3.5, t) if t < T_GOL else p1 + np.array([0.2, -0.3, 0.0]) * (t - T_GOL)
        out.append(bola_m(p[0], p[1], p[2], giro=t * 10))
    elif F(16) <= t < T_ZB:
        pass
    return out


def zeu(t):
    p = {}
    y = -0.12 if t >= F(14) else 0.0
    if t < F(9):
        p = dict(expr='feliz', armL=0.4, armR=0.4); yaw = 0.0
    elif t < F(11):
        p = dict(armL=1.25, elbowL=2.2, sideL=-0.25, armR=1.25, elbowR=2.2, sideR=-0.25, expr='arrogante'); yaw = 0.0
    elif t < F(16):
        p = dict(armL=1.25, elbowL=2.2, sideL=-0.25, armR=1.25, elbowR=2.2, sideR=-0.25, expr='arrogante'); yaw = 0.0
    elif t < T_ZB:
        p = dict(armR=1.8, elbowR=0.5, sideR=0.2, expr='feliz', armL=0.3); yaw = 0.5
    elif t < T_ZB + 0.35:
        u = (t - T_ZB) / 0.35
        p = dict(armR=1.8 + 1.0 * ease(u), elbowR=0.3, sideR=0.1, expr='feliz', armL=0.3); yaw = 0.8
    else:
        p = AC.ACOES['comemorar'](t); yaw = 0.8
    p['boca'] = boca_fala(PAL, t)
    return ze(ZP[0], y, ZP[1], yaw, p, t=t)


def partes(t, cam):
    ps = list(ES.estadio(mandante='flamengo', visitante='mirassol', modo='dia', redes=False))
    festa = t >= T_GOL
    ES.animar_torcida(t, 'pulando' if festa else ('ola' if F(9) <= t < F(11) else 'parada'), 1.0)
    ps += ES.gol_rede(-1)
    if t >= T_GOL:
        ps += ES.gol_rede(+1, estufa=(0.3, 1.1, min(1.0, ease((t - T_GOL) / 0.3)) * 0.9))
    else:
        ps += ES.gol_rede(+1)
    ps += tapete(t) + chuva(t, cam) + bolas_especiais(t) + chutes(t)
    ps += ps_time(t) + juiz(t) + goleiro(t) + tecnico(t) + zeu(t)
    if t >= T_GOL:
        ps += PT.confete3d((FX - 4, 2.0, 0.0), t, t0=T_GOL, n=110, raio=3.0, seed=11)
    if T_GOL <= t < T_GOL + 2.6:
        u = min(1.0, (t - T_GOL) / 0.4); esc = ease(u) * (1 + 0.25 * math.sin(math.pi * u) * (1 - u))
        yw = math.atan2(cam.pos[0] - (FX - 5), cam.pos[2] - 0.0)
        ps += TX.texto3d('GOL!', altura=2.2).partes(FX - 5, 3.0, 0.0, yaw=yw, escala=max(esc, 0.01))
    return ps


# ---------------------------------------------------------------- câmera
def PL(a, b, p0, o0, p1, o1): return (a, b, np.array(p0, float), np.array(o0, float), np.array(p1, float), np.array(o1, float))
ZH = (ZP[0], 1.5, ZP[1])
PLANOS = [
    PL(0, 1.7, (FX - 11.6, 0.7, 11.0), (FX - 10.6, 2.0, 3.8), (FX - 11.2, 0.8, 9.6), (FX - 10.4, 1.9, 3.6)),
    PL(1.7, F(1), (FX - 26, 3.0, 14.0), (FX - 12, 1.5, 0), (FX - 23, 2.8, 12.0), (FX - 11, 1.5, 0)),
    PL(F(1), F(2), (FX - 14.5, 1.2, 10.5), (FX - 11.6, 0.7, 7.4), (FX - 14.0, 1.2, 10.2), (FX - 11.6, 0.6, 7.4)),
    PL(F(2), F(3), (FX - 28, 5.5, 11.0), (FX - 13, 1.0, 0), (FX - 25, 5.0, 10.0), (FX - 12, 1.0, 0)),
    PL(F(3), F(4), (FX - 17, 1.2, 5.0), (FX - 12, 0.5, -1), (FX - 16, 1.2, 4.0), (FX - 11, 0.5, -1)),
    PL(F(4), F(4) + 1.5, (FX - 27, 1.2, 0.0), (FX - 14, 6.0, 0), (FX - 25, 1.2, 1.0), (FX - 13, 5.0, 0)),
    PL(F(4) + 1.5, F(5), (FX - 30, 8.0, 0.0), (FX - 11, 2.0, 0), (FX - 28, 7.0, 3.0), (FX - 10, 1.5, 0)),
    PL(F(5), F(6), (FX - 9.0, 1.6, -6.5), (FX - 12, 1.3, -2.2), (FX - 9.4, 1.6, -6.0), (FX - 12, 1.4, -2.2)),
    PL(F(6), F(6) + 1.3, (FX - 28, 1.5, 6.0), (FX - 15, 1.0, 0), (FX - 25, 1.5, 5.5), (FX - 14, 1.0, 0)),
    PL(F(6) + 1.3, F(7), (FX - 18, 2.4, 9.0), (FX - 12, 1.6, 0), (FX - 16, 2.4, 8.0), (FX - 10, 1.6, 0)),
    PL(F(7), F(7) + 1.5, (FX - 6.0, 1.6, 5.0), (FX, 1.2, 0), (FX - 5.5, 1.6, 4.6), (FX, 1.2, 0)),
    PL(F(7) + 1.5, F(7) + 2.1, (FX - 5.5, 1.6, -4.5), (FX, 1.2, 0), (FX - 5.0, 1.6, -4.0), (FX, 1.2, 0)),
    PL(F(7) + 2.1, F(8), (FX - 4.2, 2.1, 2.8), (FX - 1.0, 1.9, 0), (FX - 3.6, 2.0, 2.4), (FX - 1.0, 1.9, 0)),
    PL(F(8), F(8) + 1.5, (FX - 8.0, 1.8, -FZ + 5.0), (FX - 13, 1.8, -FZ - 1.6), (FX - 9.0, 1.8, -FZ + 4.5), (FX - 13, 1.8, -FZ - 1.6)),
    PL(F(8) + 1.5, F(9), (FX - 10.5, 1.9, -FZ + 3.0), (FX - 13, 1.8, -FZ - 1.5), (FX - 11.0, 1.9, -FZ + 2.8), (FX - 13, 1.8, -FZ - 1.5)),
    PL(F(9), F(11), (FX - 8.6, 1.5, 8.2), (FX - 11, 1.2, 4), (FX - 9.4, 1.5, 7.0), (FX - 11, 1.25, 4)),
    PL(F(11), F(12), (FX - 9.8, 1.6, 6.4), (FX - 11, 1.55, 4), (FX - 10.4, 1.6, 5.6), (FX - 11, 1.6, 4)),
    PL(F(12), F(13), (FX - 30, 10.0, 12.0), (FX - 10, 0.5, 0), (FX - 27, 9.0, 11.0), (FX - 10, 0.5, 0)),
    PL(F(13), F(13) + 1.5, (FX - 9.0, 1.0, 7.0), (FX - 13, 0.6, 0), (FX - 9.5, 1.0, 6.5), (FX - 13, 0.7, 0)),
    PL(F(13) + 1.5, F(14), (FX - 19, 1.8, 9.0), (FX - 12, 1.0, 0), (FX - 18, 1.8, 8.0), (FX - 12, 1.1, 0)),
    PL(F(14), F(15), (FX - 33, 9.0, 14.0), (FX - 10, 1.0, 0), (FX - 27, 6.5, 10.0), (FX - 10, 1.0, 0)),
    PL(F(15), F(16), (FX - 14.5, 2.6, 2.5), (FX - 12, 1.8, -2.2), (FX - 14.0, 2.4, 2.0), (FX - 12, 1.6, -2.2)),
    PL(F(16), F(17), (FX - 9.3, 1.9, 7.4), (FX - 11, 1.5, 4), (FX - 9.9, 1.9, 6.4), (FX - 11, 1.55, 4)),
    PL(F(17), T_ZB + 0.6, (FX - 14.5, 2.4, 7.6), (FX - 5, 1.8, 1.5), (FX - 13.0, 2.4, 7.0), (FX - 4, 1.6, 1.0)),
    PL(T_ZB + 0.6, F(18), (FX - 12.0, 1.9, 6.2), (FX - 1.0, 1.2, 0), (FX - 10.0, 1.9, 5.2), (FX - 0.5, 1.2, 0)),
    PL(F(18), F(19), (FX - 14.0, 2.4, 8.0), (FX - 6, 2.2, 0.5), (FX - 12.5, 2.4, 7.0), (FX - 6, 2.2, 0.5)),
    PL(F(19), 999, (FX - 9.0, 1.9, 7.4), (FX - 11, 1.5, 4), (FX - 9.8, 1.9, 6.6), (FX - 11, 1.55, 4)),
]
TREM = [F(1) + 0.75, F(4) + 0.4, F(7) + 2.3, F(8) + 1.4, T_GOL, F(12) + 0.3]


def camera(t):
    for a, b, p0, o0, p1, o1 in PLANOS:
        if a <= t < b:
            u = ease((t - a) / (b - a)); p, o = lerp(p0, p1, u), lerp(o0, o1, u)
            for tt in TREM:
                p = p + CM.tremor(t, tt, 0.08)
            return Camera(tuple(p), tuple(o), fov=52)
    return Camera((FX - 9.0, 1.9, 7.4), (FX - 11, 1.5, 4), fov=52)


# ---------------------------------------------------------------- legendas
AMARELO, BRANCO, TINTA = (242, 194, 48), (255, 255, 255), (20, 20, 24)
LEG = [(0, 'E SE CHOVESSE *BOLAS* DE FUTEBOL NO JOGO?'), (1, 'TUDO NORMAL, ATÉ QUE *CAI UMA*'), (2, 'DEPOIS, *CINCO!*'), (3, 'CADA UMA QUICA EM UM LUGAR'),
       (4, 'DEPOIS, *CEM!*'), (5, 'O JUIZ APITA, MAS QUAL É A BOLA?'), (6, 'TODO MUNDO *CHUTA TUDO!*'), (7, 'O GOLEIRO DEFENDE 1, 2, 3...'),
       (8, 'O TÉCNICO GRITA...'), (9, 'E O ZÉ?'), (10, 'TRANQUILO, DE BRAÇOS CRUZADOS'), (11, 'MAS CALMA, QUE *FICA PIOR*'),
       (12, 'AGORA CAEM *MIL BOLAS!*'), (13, 'ATÉ O *JOELHO*, ATÉ A *CINTURA*'), (14, 'O CAMPO VIROU *PISCINA DE BOLAS*'),
       (15, 'O JUIZ *AFUNDA*, OS JOGADORES NADAM'), (16, 'SÓ DÁ PRA VER A *CABEÇA DO ZÉ*'), (17, 'ELE PEGA UMA E *LANÇA!*'),
       (18, '*GOL DE MIL BOLAS!*'), (19, 'COMENTA: QUAL *BOLA* VOCÊ CHUTARIA?')]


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
            legenda(im, txt, t - a, y=(270 if i in (0, 19) else 940), tam=(84 if i in (0, 19) else 64))
    d = ImageDraw.Draw(im)
    if F(5) + 0.4 <= t < F(5) + 1.3:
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
    ev = [(F(1) + 0.75, 'quique', -4), (F(1) + 1.3, 'quique', -10), (F(5) + 0.4, 'apito', -6), (F(7) + 2.2 + 1.28, 'tombo', -3),
          (F(8) + 1.4 + 1.37, 'pop', -2), (F(8) + 1.4 + 1.4, 'boing', -6), (F(12), 'whoosh', -6), (F(15), 'splash', -8),
          (T_ZB, 'whoosh', -6), (T_GOL, 'gol', -8), (T_GOL, 'pop', -4), (F(11), 'susto', -12)]
    for k, (ts, h0, x, z) in enumerate(CHUVA):          # batidas na grama
        if ts + math.sqrt(2 * h0 / 9.8) < F(12):
            ev.append((ts + math.sqrt(2 * h0 / 9.8), 'quique', -22 if k > 5 else -8))
    for k, (ts, h0, x, z) in enumerate(MIL[::3]):       # batidas no tapete de bolas
        ev.append((ts + math.sqrt(2 * h0 / 9.8), 'quique', -26))
    for k in range(8):
        for j in range(3):
            ev.append((F(6) + 0.16 * k + 0.7 * j + 0.15, 'chute', -14))
    for k in range(3):
        ev.append((F(7) + 0.73 * k + 0.15, 'tombo', -8))
    ev += [(T_GOL + 0.15 * k, 'pop', -16) for k in range(1, 8)]
    for i, _ in LEG:
        ev.append((FR[i][1], 'whoosh', -26))
    x = SN.trilha(ev, DUR, ambientes=['estadio'], db_ambiente=-26, musica=-26)
    return SN.salvar_wav(x, os.path.join(OUT, 'som.wav'))


def mixar():
    import soundfile as sf, scipy.signal as sg
    v, sr = sf.read(os.path.join(HERE, 'voz_chuva.wav')); v = v.astype(np.float32)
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
    final = os.path.join(OUT, 'ze_chuva.mp4')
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
