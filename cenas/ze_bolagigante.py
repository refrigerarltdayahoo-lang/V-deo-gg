"""E se a bola fosse do tamanho de um prédio? Short 9:16 no motor v12.1 (formato: comparação de tamanhos + desfecho no fim).
Uso: python3 cenas/ze_bolagigante.py SAIDA [still t...]   (motor em ../motor)"""
import os, sys, math, json, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'motor'))
import numpy as np
import engine as E
from engine import Camera, Part, T, S, Ry, Rx, Rz, chain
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
OUT = sys.argv[1] if len(sys.argv) > 1 else 'saida_bola'
os.makedirs(OUT, exist_ok=True)
FR = json.load(open(os.path.join(HERE, 'frases_bolagigante.json')))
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

CX = FX
C0 = (FX - 22.0, 0.0)                 # centro da bola gigante no chão
R2, R3 = 3.0, 10.0                    # casa, prédio
RB = 0.11 * 2.6
ZP = (FX - 8.5, 7.5)                  # Zé espera aqui
ZK = (FX - 12.7, 6.0)                 # Zé chuta aqui
T_DROP = F(3) + 0.2
T_G1 = F(11) + 0.1                    # começa a crescer
T_K = F(14) + 1.55                    # chute do Zé
T_FLY = F(15) + 1.15                  # Zé voa
T_ROLL = F(16)
T_GOL = F(18) + 0.95
T_END = T_GOL + 0.3
T_BR = [F(7) + 0.3]
JZ = (FX - 9.0, -14.0)
rolar = lambda t: (lambda u: u * u)(min(1.0, max(0.0, (t - T_ROLL) / (T_END - T_ROLL))))
ease_ = ease


def quica(t, ts, h0, e=0.5, base=0.0):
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


def bola_m(x, y, z, R, ang=0.0, giro=0.0):
    sc = R / 0.11
    return Part(_bola_mesh(), chain(T(x, y, z), Rz(-ang), Ry(giro * 0.7), S(sc)), shadow_y=0.0)


def raio(t):
    if t >= F(11):
        return R2 + (R3 - R2) * ease((t - T_G1) / 1.3)
    return R2


def gigante(t):
    """Parte da bola gigante (ou None)."""
    if t < F(1):                                       # gancho: prévia do prédio
        return bola_m(C0[0], R3, 0.0, R3, 0.0, 0.0)
    if t < T_DROP:
        return None
    R = raio(t)
    if t < F(11):
        y = quica(t, T_DROP, 12.0, 0.28, base=R2)
        return bola_m(C0[0], y, 0.0, R, 0.0, 0.3)
    u = rolar(t); x = C0[0] + 17.0 * u
    treme = 0.0
    if T_K <= t < T_FLY:
        treme = 0.03 * math.sin(t * 40) * (1 - (t - T_K) / (T_FLY - T_K))
    return bola_m(x + treme, R, 0.0, R, (x - C0[0]) / R, 0.3)


def bola_normal(t):
    if t < F(1) or t >= F(3):
        return None
    p0 = np.array([FX - 15.5, RB, 2.5]); p1 = np.array([FX - 1.9, 1.0, 0.45])
    ta, tb = F(1) + 0.35, F(2) + 0.35
    if t < ta:
        p = p0
    elif t < tb:
        p = parab(p0, p1, ta, tb - ta, 1.2, t)
    else:
        p = p1
    return bola_m(p[0], p[1], p[2], 0.11 * 2.6, giro=t * 6)


def fuga(k):
    """(x0,z0) -> alvo na lateral, e o ponto de chegada na perseguição."""
    a = k * math.pi / 4 + 0.4
    x0, z0 = C0[0] + 7.0 * math.cos(a), 7.0 * math.sin(a)
    sg = 1 if math.sin(a) >= 0 else -1
    z1 = sg * (15.0 + 2.2 * (k // 2))
    x1 = min(FX - 6.0, max(FX - 44.0, x0 + 13.0 * math.cos(a)))
    return x0, z0, x1, z1


def ps_time(t):
    out = []
    for k in range(8):
        x0, z0, x1, z1 = fuga(k)
        pose, yaw, x, z = None, math.atan2(x0 - C0[0], z0), x0, z0
        if t < F(3) or t < F(1):
            pose = dict(head_pitch=-0.3)
            if t < F(1):
                continue
        elif t < T_DROP + 1.3:
            pose = dict(head_pitch=-0.7, armL=0.6, armR=0.6, expr='panico') if t > T_DROP else dict()
        elif t < F(5):
            pose = AC.ACOES['susto'](t + k)
        elif t < F(5) + 2.0:
            u = (t - F(5)) / 2.0; x, z = lerp((x0, z0), (x1, z1), ease(u)); yaw = math.atan2(x1 - x0, z1 - z0)
            pose = passada(math.hypot(x1 - x0, z1 - z0) / 2.0 * 1.4, t, correr=True)
        elif t < F(17):
            x, z = x1, z1; yaw = math.atan2(C0[0] - x1, -z1)
            pose = AC.ACOES['susto'](t + k) if k % 2 else AC.ACOES['nao_sei'](t + k)
        elif t < T_END + 0.2:
            u = min(1.0, (t - F(17)) / (T_END - F(17))); x2 = min(FX - 3.0, x1 + 11.0 + k)
            x, z = lerp((x1, z1), (x2, z1), u); yaw = math.pi / 2
            pose = passada((x2 - x1) / (T_END - F(17)) * 1.3, t, correr=True)
        else:
            x, z = min(FX - 3.0, x1 + 11.0 + k), z1; yaw = math.atan2(C0[0] + 17 - x, -z)
            s = math.sin(t * 5 + k); pose = dict(armL=2.2 + 0.7 * s, armR=2.2 - 0.7 * s, sideL=0.3, sideR=0.3, lean=0.6, expr='feliz')
        out += jogador(float(x), 0, float(z), yaw, 'flamengo', pose=pose, t=t, lod=0.7)
    return out


def juiz(t):
    pose = {}
    if T_BR[0] <= t < T_BR[0] + 0.9:
        pose = dict(armR=2.4, sideR=-0.2, elbowR=1.6)
    elif F(5) <= t < F(7):
        pose = AC.ACOES['susto'](t)
    elif F(19) <= t < F(19) + 1.1:
        pose = AC.ACOES['pensar'](t)
    elif t >= F(19) + 1.1 and t < F(20):
        pose = dict(armR=2.7, sideR=-0.3, expr='feliz')
    elif t >= F(20):
        pose = AC.ACOES['comemorar'](t)
    return jogador(JZ[0], 0, JZ[1], 0.0, 'arbitro', pose=pose or None, t=t)


def goleiro(t):
    G1 = (FX - 12.0, 11.5)
    x, z, yaw = FX - 1.0, 0.0, -math.pi / 2
    pose = dict(armL=0.9, armR=0.9, sideL=0.35, sideR=0.35, elbowL=0.8, elbowR=0.8, expr='neutro', bob=0.04 * math.sin(t * 9))
    if F(2) - 0.4 <= t < F(2) + 0.35:
        pose = dict(armL=1.6, armR=1.6, sideL=0.1, sideR=0.1, elbowL=0.3, elbowR=0.3, maoL='aberta', maoR='aberta', expr='neutro')
    elif F(2) + 0.35 <= t < F(3):
        pose = dict(armL=1.2, armR=1.2, sideL=0.2, sideR=0.2, elbowL=1.3, elbowR=1.3, expr='feliz')
    elif F(3) <= t < F(5) + 0.4:
        pose = AC.ACOES['susto'](t)
    elif t >= F(5) + 0.4:
        T1 = F(6) - 0.1
        if t < T1:
            u = (t - F(5) - 0.4) / (T1 - F(5) - 0.4); x, z = lerp((FX - 1.0, 0.0), G1, ease(u))
            yaw = math.atan2(G1[0] - (FX - 1.0), G1[1]); pose = passada(math.hypot(G1[0] - FX + 1, G1[1]) / (T1 - F(5) - 0.4) * 1.45, t, correr=True)
        else:
            x, z = G1; yaw = math.atan2(C0[0] - x, -z)
            pose = AC.ACOES['nao_sei'](t) if t < T_GOL else AC.ACOES['comemorar'](t)
    return jogador(float(x), 0, float(z), float(yaw), 'mirassol', pose=pose, t=t)


def zeu(t):
    p = {}; x, y, z = ZP[0], 0.0, ZP[1]; yaw = 0.0
    if t < F(13) + 0.3:
        p = dict(expr='feliz', armL=0.4, armR=0.4) if t < F(8) else dict(armL=1.25, elbowL=2.2, sideL=-0.25, armR=1.25, elbowR=2.2, sideR=-0.25, expr='arrogante')
        if t < F(1):
            x, z, yaw = FX - 9.0, 13.0, 0.4
        else:
            yaw = math.atan2(C0[0] - x, -z)
    elif t < T_K - 0.45:                                   # caminha até a bola
        u = (t - F(13) - 0.3) / (T_K - 0.45 - F(13) - 0.3); x, z = lerp(ZP, ZK, ease(u)); yaw = -math.pi / 2 + 0.0
        p = passada(math.hypot(ZK[0] - ZP[0], ZK[1] - ZP[1]) / (T_K - 0.45 - F(13) - 0.3) * 1.2, t)
        p.update(expr='bravo'); yaw = math.atan2(ZK[0] - ZP[0], ZK[1] - ZP[1]) * (1 - ease(u)) + (-math.pi / 2) * ease(u)
    elif t < T_K + 0.2:
        x, z = ZK; yaw = -math.pi / 2; u = (t - (T_K - 0.45)) / 0.65
        p = dict(legR=-1.3 * math.sin(math.pi * min(1, u)) if False else (-0.8 * u if u < 0.7 else 1.3), armL=0.5, armR=-0.4, expr='bravo', lean=0.1)
    elif t < T_FLY:                                         # dói
        x, z = ZK; yaw = -math.pi / 2; p = dict(expr='dor', armL=0.5, armR=0.5, legR=0.0, lean=-0.1, tremor=1.0) if 'dor' in {} else dict(expr='panico', tremor=1.0)
    elif t < T_FLY + 1.4:
        u = (t - T_FLY) / 1.4; pp = parab(np.array([ZK[0], 0.0, ZK[1]]), np.array([FX - 5.0, 0.0, 15.0]), T_FLY, 1.4, 6.0, t)
        x, y, z = pp; yaw = -math.pi / 2; p = dict(armL=2.8, armR=2.8, sideL=-0.4, sideR=-0.4, legL=0.6, legR=-0.6, expr='panico', apoio=False)
    else:
        x, z = FX - 5.0, 15.0; yaw = math.pi / 2 + 0.6
        if t < T_FLY + 2.2:
            p = AC.ACOES['nao_sei'](t)
        elif t < T_GOL:
            p = dict(expr='feliz', armL=0.4, armR=0.4)
        else:
            p = AC.ACOES['comemorar'](t); yaw = math.pi / 4
    p['boca'] = boca_fala(PAL, t)
    return ze(float(x), float(y), float(z), float(yaw), p, t=t)


def partes(t, cam):
    ps = list(ES.estadio(mandante='flamengo', visitante='mirassol', modo='dia', redes=False))
    ES.animar_torcida(t, 'pulando' if t >= T_GOL else ('ola' if F(13) <= t < F(14) else 'parada'), 1.0)
    ps += ES.gol_rede(-1)
    if t >= T_GOL:
        ps += ES.gol_rede(+1, estufa=(0.0, 1.2, min(1.0, ease((t - T_GOL) / 0.5)) * 0.95))
    else:
        ps += ES.gol_rede(+1)
    g = gigante(t); b = bola_normal(t)
    for q in (g, b):
        if q is not None:
            ps.append(q)
    ps += ps_time(t) + juiz(t) + goleiro(t) + zeu(t)
    if t >= T_GOL:
        ps += PT.confete3d((FX - 4, 3.0, 0.0), t, t0=T_GOL, n=120, raio=4.0, seed=11)
    if T_GOL <= t < T_GOL + 2.8:
        u = min(1.0, (t - T_GOL) / 0.4); esc = ease(u) * (1 + 0.25 * math.sin(math.pi * u) * (1 - u))
        fw = cam.target - cam.pos; fw = fw / np.linalg.norm(fw); pp = cam.pos + 11.0 * fw + np.array([0.0, 1.4, 0.0])
        yw = math.atan2(cam.pos[0] - pp[0], cam.pos[2] - pp[2])
        ps += TX.texto3d('GOL!', altura=1.7).partes(float(pp[0]), float(pp[1]), float(pp[2]), yaw=yw, escala=max(esc, 0.01))
    return ps


def PL(a, b, p0, o0, p1, o1): return (a, b, np.array(p0, float), np.array(o0, float), np.array(p1, float), np.array(o1, float))
BB = (FX - 22, 6.0, 0.0)
PLANOS = [
    PL(0, 1.4, (FX - 2.0, 2.2, 24.0), (FX - 18, 6.5, 2), (FX - 3.0, 2.2, 23.0), (FX - 18, 6.5, 2)),
    PL(1.4, F(1), (FX - 3, 3.0, 23.0), (FX - 18, 6.5, 2), (FX - 8.0, 2.4, 20.0), (FX - 18, 6.5, 2)),
    PL(F(1), F(1) + 1.3, (FX - 20, 1.3, 7.0), (FX - 14, 0.5, 2.5), (FX - 18, 1.3, 6.0), (FX - 12, 0.6, 2.0)),
    PL(F(1) + 1.3, F(2), (FX - 9, 1.0, 5.5), (FX - 6, 0.8, 1.5), (FX - 7.5, 1.0, 4.5), (FX - 4.5, 0.9, 1.0)),
    PL(F(2), F(3), (FX - 5.0, 1.6, 3.4), (FX - 1.5, 1.3, 0.3), (FX - 4.4, 1.6, 3.0), (FX - 1.5, 1.3, 0.3)),
    PL(F(3), F(3) + 0.85, (FX - 31, 1.0, 9.0), (FX - 22, 9.0, 0), (FX - 30, 1.0, 8.5), (FX - 22, 7.0, 0)),
    PL(F(3) + 0.85, F(4) + 0.1, (FX - 34, 1.2, 8.0), (FX - 22, 4.5, 0), (FX - 31, 1.2, 8.0), (FX - 22, 3.2, 0)),
    PL(F(4) + 0.1, F(5), (FX - 42, 5.0, 18.0), (FX - 22, 3.0, 0), (FX - 38, 4.0, 16.0), (FX - 22, 3.0, 0)),
    PL(F(5), F(5) + 1.2, (FX - 34, 1.4, -13.0), (FX - 22, 1.5, -6), (FX - 33, 1.4, -11.0), (FX - 22, 1.5, -6)),
    PL(F(5) + 1.2, F(6), (FX - 36, 9.0, 24.0), (FX - 22, 1.0, 0), (FX - 33, 8.0, 22.0), (FX - 22, 1.0, 0)),
    PL(F(6), F(7), (FX - 8.0, 1.0, 16.0), (FX - 20, 3.0, 4), (FX - 8.6, 1.0, 15.4), (FX - 20, 3.0, 4)),
    PL(F(7), F(7) + 1.4, (FX - 11, 1.7, -9.0), (FX - 9, 1.6, -14), (FX - 11, 1.7, -9.3), (FX - 9, 1.6, -14)),
    PL(F(7) + 1.4, F(8), (FX - 34, 6.0, 26.0), (FX - 22, 2.0, 0), (FX - 30, 5.0, 25.0), (FX - 22, 2.0, 0)),
    PL(F(8), F(9), (FX - 10.0, 1.6, 10.5), (FX - 7, 1.5, 6), (FX - 9.4, 1.6, 10.0), (FX - 7, 1.5, 6)),
    PL(F(9), F(10), (FX - 9.0, 1.5, 11.2), (FX - 7, 1.6, 6), (FX - 9.6, 1.5, 10.0), (FX - 7, 1.6, 6)),
    PL(F(10), F(11), (FX - 10.3, 1.7, 9.4), (FX - 7, 1.7, 6), (FX - 9.6, 1.7, 8.0), (FX - 7, 1.7, 6)),
    PL(F(11), F(11) + 1.6, (FX - 2, 1.0, 24), (FX - 22, 6.0, 0), (FX - 4, 1.0, 22), (FX - 22, 8.0, 0)),
    PL(F(11) + 1.6, F(12), (FX - 3, 8.0, 34), (FX - 22, 6.0, 0), (FX - 6, 6.0, 33), (FX - 22, 6.0, 0)),
    PL(F(12), F(13), (FX - 3, 0.8, 27.0), (FX - 22, 9.0, 0), (FX - 5, 0.8, 26.0), (FX - 22, 12.0, 0)),
    PL(F(13), F(14), (FX - 20, 1.6, 21.0), (FX - 22, 4, 34), (FX - 20, 1.7, 22.0), (FX - 22, 6, 34)),
    PL(F(14), T_K - 0.5, (FX - 3.0, 1.4, 13.0), (FX - 10, 1.0, 6), (FX - 7.5, 1.3, 11.0), (FX - 12.5, 0.9, 6)),
    PL(T_K - 0.5, F(15), (FX - 6.0, 1.0, 8.6), (FX - 12.7, 1.0, 6), (FX - 6.4, 1.0, 8.2), (FX - 12.7, 1.0, 6)),
    PL(F(15), T_FLY, (FX - 20.0, 3.5, 24.0), (FX - 16.0, 4.0, 4), (FX - 18.0, 3.5, 23.0), (FX - 16.0, 4.0, 4)),
    PL(T_FLY, F(16), (FX - 22, 2.5, 22.0), (FX - 9.0, 3.0, 11), (FX - 20, 2.5, 21.0), (FX - 7.0, 2.0, 12)),
    PL(F(16), F(17), (FX - 22, 3.0, 28.0), (FX - 18, 6.0, 0), (FX - 18, 3.0, 28.0), (FX - 14, 6.0, 0)),
    PL(F(17), F(17) + 1.3, (FX - 26, 1.6, 20.0), (FX - 20, 1.5, 15), (FX - 22, 1.6, 20.0), (FX - 17, 1.5, 15)),
    PL(F(17) + 1.3, F(18), (FX - 20, 9.0, 30.0), (FX - 14, 4.0, 0), (FX - 14, 8.0, 30.0), (FX - 10, 4.0, 0)),
    PL(F(18), F(18) + 1.0, (FX - 8, 3.0, 28.0), (FX - 7, 4.0, 0), (FX - 4, 3.0, 27.0), (FX - 4, 4.0, 0)),
    PL(F(18) + 1.0, F(19), (FX - 6, 2.5, 22.0), (FX - 4, 4.0, 0), (FX - 3, 2.5, 21.0), (FX - 4, 4.0, 0)),
    PL(F(19), F(20), (FX - 11, 1.8, -8.5), (FX - 9, 1.7, -14), (FX - 10.2, 1.8, -9.5), (FX - 9, 1.7, -14)),
    PL(F(20), F(21), (FX - 14, 6.0, 32.0), (FX - 8, 5, 0), (FX - 10, 5.0, 31.0), (FX - 8, 5, 0)),
    PL(F(21), 999, (FX - 1.0, 1.7, 22.0), (FX - 5, 1.6, 15), (FX - 2.0, 1.7, 21.0), (FX - 5, 1.6, 15)),
]
TREM = [T_DROP + 1.55, F(11) + 1.3, T_K, T_FLY + 1.4, T_GOL]


def camera(t):
    for a, b, p0, o0, p1, o1 in PLANOS:
        if a <= t < b:
            u = ease((t - a) / (b - a)); p, o = lerp(p0, p1, u), lerp(o0, o1, u)
            for tt in TREM:
                p = p + CM.tremor(t, tt, 0.12 if tt in (T_DROP + 1.55, F(11) + 1.3) else 0.08)
            return Camera(tuple(p), tuple(o), fov=54)
    return Camera((FX - 2.0, 1.7, 21.0), (FX - 5, 1.6, 15), fov=54)


AMARELO, BRANCO, TINTA = (242, 194, 48), (255, 255, 255), (20, 20, 24)
LEG = [(0, 'E SE A BOLA FOSSE DO TAMANHO DE *UM PRÉDIO?*'), (1, 'PRIMEIRO, UMA *BOLA NORMAL*'), (2, 'O GOLEIRO PEGA COM UMA MÃO'), (3, 'AGORA, DO TAMANHO DE *UMA CASA!*'),
       (4, 'ELA CAI DO CÉU, E O *CAMPO TREME!*'), (5, 'TODO MUNDO *CORRE!*'), (6, 'O GOLEIRO FICA *PEQUENININHO*'), (7, 'O JUIZ APITA, MAS *NINGUÉM CHUTA*'),
       (8, 'E O ZÉ?'), (9, 'TRANQUILO, DE BRAÇOS CRUZADOS'), (10, 'MAS CALMA, QUE *FICA PIOR*'), (11, 'AGORA É DO TAMANHO DE *UM PRÉDIO!*'),
       (12, 'A *SOMBRA* COBRE O ESTÁDIO'), (13, 'A TORCIDA OLHA PRA CIMA'), (14, 'O ZÉ CHEGA E *CHUTA!*'), (15, 'A BOLA *NEM SE MEXE...*'),
       (16, 'ELA COMEÇA A *ROLAR*'), (17, 'TODO MUNDO CORRE ATRÁS'), (18, 'ROLA ATÉ O GOL... *E É GOL!*'), (19, 'O JUIZ OLHA, PENSA... E CONFIRMA'),
       (20, '*GOL DE PRÉDIO!*'), (21, 'COMENTA: QUAL O *TAMANHO* DA SUA BOLA?')]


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
        for j, pedaco in enumerate(ln.split('*')):
            if j:
                am = not am
            partes_.append((pedaco, am))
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
            legenda(im, txt, t - a, y=(270 if i in (0, 21) else 940), tam=(84 if i in (0, 21) else 64))
    return np.asarray(im)




def quadro(t):
    cam = camera(t)
    k = ease((t - F(12)) / 1.2) * (1 - ease((t - F(16) - 1.0) / 2.0)) if t >= F(12) else 0.0
    img = R.finish(R.render(partes(t, cam), cam, LZ.entre('tarde', 'nublado', 0.85 * k) if k > 0.01 else ENV))
    img = vinheta(bloom(img, limiar=225, forca=0.35), 0.2)
    return overlays(img, t)


def trilha():
    SN.SONS['chute'] = A.kick
    ev = [(T_DROP + 1.55, 'tombo', -2), (T_DROP + 1.55, 'quique', -4), (T_BR[0], 'apito', -6), (F(11), 'whoosh', -4), (F(11) + 1.3, 'tombo', -3),
          (F(11), 'susto', -12), (T_K, 'chute', -4), (T_K + 0.05, 'boing', -8), (T_FLY, 'susto', -8), (T_FLY + 1.4, 'tombo', -4),
          (T_GOL, 'gol', -6), (T_GOL, 'pop', -4), (F(2) + 0.35, 'pop', -8), (F(1) + 0.35, 'chute', -14), (F(3), 'whoosh', -8), (F(21) - 0.1, 'ding', -14)]
    ev += [(T_GOL + 0.15 * k, 'pop', -16) for k in range(1, 8)]
    for i, _ in LEG:
        ev.append((FR[i][1], 'whoosh', -26))
    x = SN.trilha(ev, DUR, ambientes=['estadio'], db_ambiente=-26, musica=-26)
    return SN.salvar_wav(x, os.path.join(OUT, 'som.wav'))


def mixar():
    import soundfile as sf, scipy.signal as sg
    v, sr = sf.read(os.path.join(HERE, 'voz_bolagigante.wav')); v = v.astype(np.float32)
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
    final = os.path.join(OUT, 'ze_bolagigante.mp4')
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
