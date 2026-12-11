"""E se o juiz do jogo fosse uma vaca? Short 9:16 no motor v12.1.
Uso (de dentro de motor/): python3 ../cenas/ze_vaca.py SAIDA [still t...]"""
import os, sys, math, json, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'motor'))
import numpy as np
import engine as E
from engine import Camera, Part, T, S, Ry, Rx, chain
import estadio as ES
from estadio import FX, FZ
from jogador import jogador, bola
from extras import goleiro, cartao, taca, POSES_GOLEIRO
import objetos as OB
import texto3d as TX
import luz as LZ
import camera as CM
import acoes as AC
import sons as SN
import audio as A
import particulas as PT
from animacao import passada, boca_fala, lagrimas
from ze import ze, hand_pos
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
FR = json.load(open(os.path.join(HERE, 'frases_vaca.json')))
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

# ================================================================ cena
X0 = FX - 14.0
C = np.array([X0, 0.0, 0.0])
GX = FX - 0.9
NJ = 10
ANG = np.linspace(-1.15, 1.15, NJ)
POS_J = [C + 8.0 * np.array([math.sin(a), 0.0, -math.cos(a)]) for a in ANG]
T_FALTA1, T_FALTA2 = F(3) + 0.3, F(4) + 0.3
T_EXP = F(7) + 0.7                       # os dez começam a sair
T_ZE_IN = F(13) - 0.5
ZE_POS = np.array([X0 - 1.9, 0.0, 2.1])
ZE_YAW = math.atan2(X0 - ZE_POS[0], 0 - ZE_POS[2])
COW_YAW_ZE = math.atan2(ZE_POS[0] - X0, ZE_POS[2])
T_ZE_OUT = F(20)


def yaw_para(a, b): return math.atan2(b[0] - a[0], b[2] - a[2])


def cow_estado(t):
    """posição, yaw, escala-y (mastigar)"""
    sy = 1.0
    if t < F(1):
        return C.copy(), 0.25, sy, 0.0
    if t < F(2) - 0.2:                                   # entra em campo andando
        u = (t - F(1)) / (F(2) - 0.2 - F(1))
        p = lerp(C + [-14, 0, 7], C, ease(u)); p[1] = 0.07 * abs(math.sin(u * 9 * math.pi))
        return p, 0.25 + 0.6 * (1 - ease(u)), sy, 0.0
    if t < F(13):
        yw = 0.25
        if t >= F(6):
            yw = 0.25 + 0.5 * ease((t - F(6)) / 0.6) if t < F(7) else 0.75
        return C.copy(), yw, sy, 0.0
    yw = COW_YAW_ZE
    if F(15) <= t < F(17):
        sy = 1.0 + 0.04 * abs(math.sin((t - F(15)) * 9))
    return C.copy(), yw, sy, 0.0


def cartoes(t):
    """(cor, escala) dos cartões sobre a cabeça da vaca."""
    out = []
    def pop(t0, t1, cor, big=1.0, dx=0.0):
        if t0 <= t < t1:
            u = min(1.0, (t - t0) / 0.3); s = ease(u) * (1 + 0.3 * math.sin(math.pi * u) * (1 - u))
            out.append((cor, s * big, dx))
    pop(F(0) + 0.5, F(1), 'amarelo')
    pop(F(3) + 0.9, F(4) + 0.1, 'amarelo')
    pop(F(4) + 0.9, F(6) + 0.5, 'vermelho')
    pop(F(7) + 0.2, F(9), 'vermelho', 1.9)
    pop(F(17) + 0.2, F(19) + 0.3, 'vermelho', 1.5)
    pop(F(19) + 0.4, F(21), 'vermelho', 1.5, -0.45)
    pop(F(19) + 0.4, F(21), 'vermelho', 1.5, 0.45)
    return out


def vaca_partes(t, cam):
    p, yw, sy, _ = cow_estado(t)
    ob = OB.vaca(round(t * 10) / 10)
    M = chain(T(*p), Ry(yw), S(1.0, sy, 1.0)) if False else chain(T(*p), Ry(yw), S(1.0))
    ps = ob.partes(M=M)
    if sy != 1.0:
        M = chain(T(*p), Ry(yw), E.S(1.0, sy, 1.0)) if hasattr(E, 'S') else M
    for cor, s, dx in cartoes(t):
        cy = math.atan2(cam.pos[0] - p[0], cam.pos[2] - p[2])
        Mc = chain(T(*p), Ry(cy), T(dx, 1.9, 0.0), Rx(-0.1), S(3.6 * s))
        ps.append(Part(cartao(cor), Mc))
    return ps


def boca_vaca(p, yw):
    f = np.array([math.sin(yw), 0, math.cos(yw)])
    return np.array(p) + f * 1.2 + np.array([0, 1.1, 0])


# ---------------------------------------------------------------- jogadores
def pos_jogador(k, t):
    p0 = POS_J[k]
    if t < T_EXP + 0.08 * k:
        return p0, yaw_para(p0, C), {}
    alvo = p0 + np.array([0.0, 0.0, -20.0])
    u = (t - T_EXP - 0.08 * k) / 4.5
    if u >= 1:
        return alvo, yaw_para(p0, alvo), {}
    p = lerp(p0, alvo, ease(min(u * 1.1, 1)) if False else u)
    pose = passada(3.6, t); pose.update(expr='panico' if k % 2 else 'bravo', head_pitch=0.4)
    return p, yaw_para(p0, alvo), pose


def jogadores(t):
    out = []
    if t >= F(0) + 0.0:
        for k in range(NJ):
            p, yw, pose = pos_jogador(k, t)
            if k == 0 and t < T_EXP:                      # o infrator
                pose = {}
                if T_FALTA1 - 0.2 <= t < T_FALTA1 + 0.3 or T_FALTA2 - 0.2 <= t < T_FALTA2 + 0.3:
                    pose = dict(chute=1.4 * ease(1 - abs((t - (T_FALTA1 if t < F(4) else T_FALTA2)) / 0.3)))
                if F(5) <= t < T_EXP:
                    pose = AC.ACOES['bravo'](t)
            elif t < T_EXP and F(4) + 1.2 <= t:
                pose = AC.ACOES['bravo'](t) if k % 3 == 0 else {}
            elif t < T_EXP and F(3) + 1.0 <= t < F(4):
                pose = AC.ACOES['susto'](t) if k % 4 == 0 else {}
            if k == 0 and t < T_EXP:
                p = C + np.array([-5.2, 0, 1.6])
                yw = yaw_para(p, C + [-3.8, 0, 3.4])
            out += jogador(p[0], 0, p[2], yw, 'flamengo', pose=pose or None, t=t, **({'lod': 0.7} if k >= 2 else {}))
    return out


def vitima(t):
    """Jogador do outro time que leva a falta (cai e levanta)."""
    if not (F(3) <= t < F(5)):
        return []
    pos = C + np.array([-3.8, 0.0, 3.4])
    M0, y0 = None, 0.0
    for tf in (T_FALTA1, T_FALTA2):
        if tf + 0.12 <= t < tf + 1.0:
            u = ease((t - tf - 0.12) / 0.25); M0 = chain(Rx(1.45 * u)); y0 = 0.12 * u
        elif tf + 1.0 <= t < tf + 1.5:
            u = ease((t - tf - 1.0) / 0.4); M0 = chain(Rx(1.45 * (1 - u))); y0 = 0.12 * (1 - u)
    pose = dict(expr='panico') if M0 is not None else None
    return jogador(pos[0], y0, pos[2], yaw_para(pos, C + [-5.2, 0, 1.6]), 'cruzeiro', pose=pose, t=t, M0=M0)


def goleiro_p(t):
    pose = dict(POSES_GOLEIRO['pronto'])
    if F(10) <= t < F(11):
        pose.update(head_yaw=0.9)
    elif F(11) <= t < F(12):
        pose.update(head_yaw=-0.9)
    elif F(12) <= t < F(13):
        pose.update(expr='panico', sweat=1.0, head_yaw=0.0)
    elif t >= F(13):
        pose.update(expr='curioso')
    return goleiro(GX, 0, 0, -math.pi / 2, cor='verde', pose=pose, t=t)


# ---------------------------------------------------------------- Zé
def ze_estado(t):
    """None se fora de cena."""
    if t < F(1):
        p = dict(armL=1.25, elbowL=2.2, sideL=-0.25, armR=1.25, elbowR=2.2, sideR=-0.25, expr='arrogante')
        p['boca'] = boca_fala(PAL, t)
        pos = C + np.array([-1.3, 0.0, 2.6])
        return pos, yaw_para(pos, C + [0.5, 0, 0]), p
    if t < T_ZE_IN:
        return None
    ta, tb = T_ZE_IN, F(14) - 0.3
    if t < tb:
        u = (t - ta) / (tb - ta); a = np.array([X0 - 22.0, 0.0, 9.0])
        pos = lerp(a, ZE_POS, ease(u) * 0.0 + u)
        p = passada(7.0, t, correr=True); p.update(hold='dinheiro', expr='feliz'); p['boca'] = boca_fala(PAL, t)
        return pos, yaw_para(a, ZE_POS), p
    if t < F(17):
        p = dict(hold='dinheiro', expr='arrogante' if t < F(15) else 'surpreso', armR=1.1, elbowR=0.5)
        if t >= F(16) + 1.6:
            p.pop('hold'); p.update(armR=0.3, expr='surpreso')
        p['boca'] = boca_fala(PAL, t)
        return ZE_POS.copy(), ZE_YAW, p
    if t < F(19) + 0.2:
        p = AC.ACOES['susto'](t); p['boca'] = boca_fala(PAL, t)
        return ZE_POS.copy(), ZE_YAW, p
    if t < T_ZE_OUT + 0.4:
        p = dict(expr='bravo', armL=1.6, sideL=-0.3, armR=1.6, sideR=-0.3, elbowL=0.8, elbowR=0.8); p['boca'] = boca_fala(PAL, t)
        return ZE_POS.copy(), ZE_YAW, p
    u = (t - T_ZE_OUT - 0.4) / 5.0
    a = ZE_POS; b = np.array([X0 - 24.0, 0.0, 14.0])
    if u >= 1:
        return None
    pos = lerp(a, b, u)
    p = passada(3.2, t); p.update(expr='panico', head_pitch=0.45, armL=0.3, armR=0.3)
    return pos, yaw_para(a, b), p


def notas(t):
    out = []
    if not (F(15) <= t < F(17) + 0.5):
        return out
    z = ze_estado(F(15))
    zp = ZE_POS
    cp, cyw, _, _ = cow_estado(F(15)); boca = boca_vaca(cp, cyw)
    ini = zp + np.array([0.25, 1.0, 0.1])
    for k in range(9):
        t0 = F(15) + 0.12 + 0.19 * k; d = 0.45
        if t0 <= t < t0 + d:
            u = (t - t0) / d
            p = lerp(ini, boca, u); p[1] += 0.8 * 4 * u * (1 - u)
            ob = OB.nota(100)
            out += ob.partes(M=chain(T(*p), Ry(cyw + 0.4 * u), Rx(t * 6 + k), S(3.0)))
    return out


def ze_partes(t):
    z = ze_estado(t)
    if not z:
        return []
    pos, yaw, pose = z
    ps = ze(pos[0], pos[1], pos[2], yaw, pose, t=t)
    if F(19) + 0.2 <= t < T_ZE_OUT + 3.5:
        ps += lagrimas(pos[0], pos[1], pos[2], yaw, t, jorro=True, t0=F(19) + 0.2)
    return ps


# ---------------------------------------------------------------- textos 3D e cena
def textos(t, cam):
    ps = []
    cp = cow_estado(t)[0]
    for tg, txt, pos, al, dur in (
            (F(2) + 0.1, 'MUUU!', cp + [0, 3.4, 0], 1.0, 1.4), (F(3) + 0.35, 'FALTA!', C + [-4.5, 2.8, 2.4], 0.7, 1.0),
            (F(4) + 0.35, 'FALTA!', C + [-4.5, 2.8, 2.4], 0.7, 1.0), (F(8) + 0.1, '10 EXPULSOS!', C + [0, 3.6, -9], 1.3, 2.0),
            (F(12) + 0.05, 'SOZINHO!', np.array([GX - 3.0, 3.2, 0.0]), 0.9, 1.0),
            (F(16) + 0.2, 'NHAC!', cp + [0, 2.9, 0], 0.9, 1.0), (F(18), 'VERMELHO!', cp + [0, 3.9, 0], 1.0, 1.4)):
        if tg <= t < tg + dur:
            u = min(1.0, (t - tg) / 0.3); esc = ease(u) * (1 + 0.25 * math.sin(math.pi * u) * (1 - u))
            yaw = math.atan2(cam.pos[0] - pos[0], cam.pos[2] - pos[2])
            dist = float(np.linalg.norm(np.array(cam.pos) - np.array(pos))); al = min(al, 0.42 * dist / (0.74 * len(txt)))
            ps += TX.texto3d(txt, altura=al, cor=('#E53935' if txt == 'VERMELHO!' else '#F2C230')).partes(*pos, yaw=yaw, escala=max(esc, 0.01))
    return ps


def partes(t, cam):
    ps = list(ES.estadio(mandante='flamengo', visitante='cruzeiro', modo='dia', redes=False))
    festa = F(7) + 0.2 <= t < F(9)
    ES.animar_torcida(t, 'pulando' if festa or t >= F(21) else 'parada', 1.0)
    ps += ES.gol_rede(+1) + ES.gol_rede(-1)
    ps += vaca_partes(t, cam) + jogadores(t) + vitima(t) + goleiro_p(t) + ze_partes(t) + notas(t) + textos(t, cam)
    if t < F(3):
        ps += bola((C[0] - 1.2, 0.11, 1.6))
    if t >= F(21):
        ps += [Part(taca(), chain(T(X0 + 3.4, 0.0, 0.6), S(1.7)))]
        ps += PT.confete3d((X0 + 3.4, 3.0, 0.6), t, t0=F(21) + 0.1, n=90, raio=3.0)
    if F(2) + 0.2 <= t < F(2) + 0.9 or F(7) + 0.3 <= t < F(7) + 0.9:
        t0 = F(2) + 0.2 if t < F(3) else F(7) + 0.3
        ps += PT.poeira(cow_estado(t)[0] + [0, 0.1, 0], t, t0=t0, n=14, raio=1.5)
    return ps


# ---------------------------------------------------------------- câmera
def PL(a, b, p0, o0, p1, o1): return (a, b, np.array(p0, float), np.array(o0, float), np.array(p1, float), np.array(o1, float))
c_ = lambda x, y, z: (X0 + x, y, z)
G_ = lambda x, y, z: (GX + x, y, z)

PLANOS = [
    PL(F(0), F(1), c_(-0.3, 1.5, 8.4), c_(-1.1, 1.5, 0.5), c_(-0.5, 1.5, 6.8), c_(-1.1, 1.5, 0.5)),
    PL(F(1), F(2), c_(-9, 1.4, 10), c_(-3, 0.9, 3), c_(-6, 1.4, 8), c_(0, 0.9, 1.5)),
    PL(F(2), F(3), c_(3.0, 1.5, 6.5), c_(0, 1.6, 0.5), c_(2.4, 1.6, 5.5), c_(0, 1.9, 0.5)),
    PL(F(3), F(4), c_(-10, 1.4, 7.5), c_(-4.4, 1.0, 2.5), c_(-9, 1.4, 6.8), c_(-4.4, 1.0, 2.5)),
    PL(F(4), F(5), c_(-9.5, 1.4, 7.5), c_(-4.4, 1.0, 2.5), c_(-8.8, 1.4, 6.8), c_(-4.4, 1.0, 2.5)),
    PL(F(5), F(6), c_(-9.5, 1.3, 6.0), c_(-5.2, 1.4, 1.6), c_(-8.4, 1.3, 5.0), c_(-5.2, 1.4, 1.6)),
    PL(F(6), F(7), c_(2.6, 1.0, 5.0), c_(0, 1.1, 0.5), c_(2.0, 1.0, 4.2), c_(0, 1.2, 0.5)),
    PL(F(7), F(8), c_(5.0, 2.6, 8.5), c_(0, 2.2, 0), c_(3.6, 2.4, 6.6), c_(0, 2.4, 0)),
    PL(F(8), F(9), c_(0, 17, 4), c_(0, 0, -12), c_(0, 19, 6), c_(0, 0, -14)),
    PL(F(9), F(10), G_(-9, 1.7, 5.0), G_(0, 1.2, 0), G_(-7, 1.7, 4.0), G_(0, 1.2, 0)),
    PL(F(10), F(11), G_(-4.5, 1.5, 3.0), G_(0, 1.5, 0), G_(-4.0, 1.5, 2.6), G_(0, 1.5, 0)),
    PL(F(11), F(12), G_(-4.5, 1.5, -3.0), G_(0, 1.5, 0), G_(-4.0, 1.5, -2.6), G_(0, 1.5, 0)),
    PL(F(12), F(13), G_(-3.0, 1.2, 2.0), G_(0, 1.5, 0), G_(-2.4, 1.2, 1.6), G_(0, 1.5, 0)),
    PL(F(13), F(14) - 0.2, c_(-9, 1.6, 6), c_(-3, 1.4, 3), c_(-6, 1.6, 6), c_(-1.5, 1.4, 1.5)),
    PL(F(14) - 0.2, F(15), c_(3.8, 1.6, 5.8), c_(-0.9, 1.3, 1.2), c_(3.2, 1.6, 5.0), c_(-0.9, 1.3, 1.2)),
    PL(F(15), F(16), c_(2.8, 1.5, 4.8), c_(0.4, 1.2, 1.2), c_(2.2, 1.4, 4.2), c_(0.4, 1.2, 1.2)),
    PL(F(16), F(17), c_(-3.0, 1.2, 4.5), c_(0.2, 1.1, 1.0), c_(-2.4, 1.2, 4.0), c_(0.2, 1.1, 1.0)),
    PL(F(17), F(18), c_(-1.6, 1.8, 6.5), c_(-0.6, 2.0, 1.5), c_(-1.4, 1.9, 5.8), c_(-0.6, 2.2, 1.5)),
    PL(F(18), F(19), c_(2.5, 2.2, 6.0), c_(-0.3, 2.3, 0.8), c_(2.0, 2.2, 5.0), c_(-0.3, 2.4, 0.8)),
    PL(F(19), F(20), c_(-6.0, 1.5, 6.5), c_(-1.9, 1.3, 2.1), c_(-5.0, 1.5, 5.5), c_(-1.9, 1.3, 2.1)),
    PL(F(20), F(21), c_(-12, 2.0, 9), c_(-6, 1.3, 4), c_(-10, 2.0, 11), c_(-9, 1.3, 8)),
    PL(F(21), F(22), c_(7, 2.4, 9), c_(1.2, 1.3, 1.0), c_(5.6, 2.2, 7.5), c_(1.2, 1.3, 1.0)),
    PL(F(22), F(23), c_(4.0, 1.4, 7.5), c_(0.8, 1.4, 1.0), c_(3.2, 1.4, 6.0), c_(0.8, 1.4, 1.0)),
    PL(F(23), 999, c_(2.0, 1.5, 4.6), c_(0.2, 1.7, 0.6), c_(1.6, 1.5, 4.0), c_(0.2, 1.7, 0.6)),
]
TREM = [F(2) + 0.1, T_FALTA1 + 0.2, T_FALTA2 + 0.2, F(7) + 0.3, F(16) + 0.2, F(18), F(19) + 0.5]


def camera(t):
    for a, b, p0, o0, p1, o1 in PLANOS:
        if a <= t < b:
            u = ease((t - a) / (b - a)); p, o = lerp(p0, p1, u), lerp(o0, o1, u)
            if F(13) <= t < F(14) - 0.2:
                z = ze_estado(t)
                if z:
                    zp = np.array(z[0]); p = zp + [4.0, 1.5, 5.0]; o = zp + [0.5, 1.3, 0.0]
            for tt in TREM:
                p = p + CM.tremor(t, tt, 0.07)
            return Camera(tuple(p), tuple(o), fov=52)
    return Camera(c_(2.0, 1.5, 4.6), c_(0.2, 1.7, 0.6), fov=52)


# ================================================================ legendas
AMARELO, BRANCO, TINTA = (242, 194, 48), (255, 255, 255), (20, 20, 24)
LEG = [(0, 'E SE O *JUIZ* DO JOGO FOSSE UMA *VACA*?'), (1, 'ELA ENTRA EM CAMPO'), (2, 'O APITO DELA É UM *MUUU!*'),
       (3, 'PRIMEIRA FALTA: *AMARELO!*'), (4, 'SEGUNDA FALTA: *VERMELHO!*'), (5, 'O JOGADOR RECLAMA'), (6, 'A VACA *NEM LIGA*'),
       (7, 'VERMELHO PRO *TIME INTEIRO*!'), (8, '*DEZ* EXPULSOS DE UMA VEZ!'), (9, 'SOBROU SÓ O *GOLEIRO*'),
       (10, 'ELE OLHA PRA UM LADO'), (11, 'OLHA PRO OUTRO'), (12, '*TÁ SOZINHO!*'),
       (13, 'AÍ CHEGA O *ZÉ MILIONÁRIO*'), (14, 'ELE TENTA *COMPRAR* A VACA!'), (15, 'MAS ELA *MASTIGA TUDO*!'),
       (16, '*NOTA* POR NOTA!'), (17, 'AÍ ELA MOSTRA O CARTÃO PRO ZÉ'), (18, '*VERMELHO!*'), (19, 'ELE RECLAMA E LEVA *MAIS UM*!'),
       (20, 'O ZÉ SAI DE CAMPO *CHORANDO*'), (21, '*FIM DE JOGO*'), (22, 'O MELHOR JUIZ É UMA *VACA*'),
       (23, 'COMENTA: QUE *BICHO* SERIA SEU JUIZ?')]


def overlays(img, t):
    im = Image.fromarray(img)
    for i, txt in LEG:
        a = FR[i][1]; b = FR[i + 1][1] if i + 1 < len(FR) else DUR
        if a <= t < b:
            legenda(im, txt, t - a, y=(270 if i in (0, 23) else 940), tam=(84 if i in (0, 23) else 64))
    return np.asarray(im)


def quadro(t):
    cam = camera(t)
    img = R.finish(R.render(partes(t, cam), cam, ENV))
    img = vinheta(bloom(img, limiar=225, forca=0.35), 0.2)
    return overlays(img, t)


# ================================================================ som
def moo(dur=1.0, f0=150.0, f1=105.0):
    sr = SN.SR; n = int(sr * dur); tt = np.arange(n) / sr
    f = f0 + (f1 - f0) * tt / dur + 4 * np.sin(2 * np.pi * 5.5 * tt)
    ph = 2 * np.pi * np.cumsum(f) / sr
    x = np.zeros(n)
    for h in range(1, 18):
        fh = f * h
        form = np.exp(-((fh - 520) / 260) ** 2) + 0.7 * np.exp(-((fh - 1050) / 340) ** 2) + 0.1
        x += np.sin(h * ph) * form / h ** 0.7
    env = np.minimum(1, tt / 0.08) * np.minimum(1, (dur - tt) / 0.25)
    x = x * env; return (x / (np.max(np.abs(x)) + 1e-9) * 0.9).astype(np.float32)


def trilha():
    SN.SONS['moo'] = lambda: moo(1.0)
    SN.SONS['moo2'] = lambda: moo(1.4, 140, 95)
    SN.SONS['moo3'] = lambda: moo(0.8, 170, 120)
    SN.SONS['nhac'] = lambda: A.tok(420)
    ev = [(F(2) + 0.1, 'moo', -3), (F(7) + 0.3, 'moo2', -2), (F(18), 'moo3', -3), (F(0) + 1.4, 'moo3', -12),
          (T_FALTA1 + 0.15, 'tombo', -4), (T_FALTA2 + 0.15, 'tombo', -4), (T_FALTA1 + 0.9, 'apito', -8), (T_FALTA2 + 0.9, 'apito', -8),
          (F(3) + 0.9, 'pop', -8), (F(4) + 0.9, 'pop', -8), (F(7) + 0.2, 'pop', -6), (F(17) + 0.2, 'pop', -6), (F(19) + 0.4, 'pop', -6),
          (F(12) + 0.05, 'susto', -10), (F(13) - 0.4, 'whoosh', -12), (F(21) + 0.1, 'gol', -14), (F(14) + 0.2, 'kaching', -10)]
    ev += [(F(15) + 0.12 + 0.19 * k + 0.4, 'nhac', -10) for k in range(9)]
    ev += [(F(8) + 0.1, 'susto', -10), (F(16) + 0.2, 'pop', -8)]
    for i, _ in LEG:
        ev.append((FR[i][1], 'whoosh', -26))
    x = SN.trilha(ev, DUR, ambientes=['estadio'], db_ambiente=-26, musica=-26)
    return SN.salvar_wav(x, os.path.join(OUT, 'som.wav'))


def mixar():
    import soundfile as sf
    v, sr = sf.read(os.path.join(HERE, 'voz_vaca.wav')); v = v.astype(np.float32)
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
    final = os.path.join(OUT, 'ze_vaca.mp4')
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
