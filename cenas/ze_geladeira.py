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
FR = json.load(open(os.path.join(HERE, 'frases.json')))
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


# ================================================================ geladeira com porta
GLUVA = '#E53935'
_cache = {}


def geladeira_obj(abre):
    k = round(abre, 2)
    if k in _cache:
        return _cache[k]
    P = [RB(0.72, 1.8, 0.7, '#EEF1F4', (0, 0.9, 0), e=0.12, nu=20, nv=12),
         B(0.62, 1.7, 0.012, '#BFE3F2', (0, 0.9, 0.353)),
         B(0.62, 0.025, 0.18, '#8FB8CC', (0, 0.55, 0.27)), B(0.62, 0.025, 0.18, '#8FB8CC', (0, 1.05, 0.27)),
         B(0.62, 0.025, 0.18, '#8FB8CC', (0, 1.45, 0.27))]
    porta = [B(0.72, 1.8, 0.06, '#FFFFFF', (0.36, 0.9, 0.0)), B(0.04, 0.5, 0.04, '#B9C0C8', (0.62, 0.95, 0.05)),
             B(0.04, 0.32, 0.04, '#B9C0C8', (0.62, 1.48, 0.05)), B(0.16, 0.1, 0.01, '#E74C3C', (0.2, 1.5, 0.035))]
    Mp = chain(T(-0.36, 0, 0.385), Ry(-abre * 1.9))
    for m, M, o in porta:
        P.append((m, Mp @ M, o))
    # luvas amarelas nas laterais e olhinhos
    P += [(m, M, o) for m, M, o in (EL(0.13, 0.13, 0.13, GLUVA, (-0.47, 1.0, 0.1)), EL(0.13, 0.13, 0.13, GLUVA, (0.47, 1.0, 0.1)),
                                    B(0.14, 0.03, 0.01, '#222222', (-0.2, 1.7, 0.362)))]
    o = Objeto('gel', P, cat='casa'); _cache[k] = o
    return o


def gel(x, y, z, yaw, escala=1.0, abre=0.0, tilt=0.0, roll=0.0):
    ob = geladeira_obj(abre)
    M = chain(T(x, y, z), Ry(yaw), Rx(tilt), E.Rz(roll), S(escala))
    return ob.partes(M=M)


# ================================================================ elenco e física
GX = FX - 0.9                       # geladeira no gol
YAW_G = -math.pi / 2                # de frente para o campo
pe = lambda x, z: (x, z)
ATAC = [(FX - 16, -9 + 2 * k) for k in range(10)]            # linha de ataque
ATAC[2] = (FX - 14, -3)
T_C1, T_C2, T_C10 = F(3) + 0.7, F(6) + 0.9, F(9) - 0.1      # momentos dos chutes
BOLAS_10 = []
for k in range(10):
    z0 = -8.5 + 1.9 * k
    BOLAS_10.append((np.array([FX - 15 - (k % 3), 0.11, z0]), T_C10 + 0.03 * k))
T_ABRE = F(10)


def traj(p0, p1, t0, dur, alt, t):
    u = (t - t0) / dur
    p = lerp(p0, p1, min(1.0, max(0.0, u))); p[1] += alt * 4 * u * (1 - u) if 0 <= u <= 1 else 0
    return p


def gel_estado(t):
    """x, y, z, escala, abre, tilt, roll, yaw"""
    x, y, z, esc, abre, tilt, roll, yaw = GX, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, YAW_G
    t_in = F(1)
    if t < t_in:                                     # no centro do campo, com o Zé
        return 1.7, 0.0, 0.8, 1.0, 0.0, 0.0, 0.0, -0.55
    if t < F(1) + 1.5:                               # pula até o gol
        u = (t - F(1)) / 1.5
        x = float(lerp(FX - 18, GX, ease(u)))
        y = 0.35 * abs(math.sin(u * 5 * math.pi)); roll = 0.07 * math.sin(u * 10 * math.pi)
        return x, y, 0.0, 1.0, 0.0, 0.0, roll, YAW_G
    # defesa 1: batidinha
    tt = T_C1 + 0.62
    if tt <= t < tt + 0.4:
        tilt = -0.08 * math.sin((t - tt) / 0.4 * math.pi) * 3
    # defesa 2: voa pro ângulo
    t2 = T_C2 + 0.5
    if t2 - 0.15 <= t < t2 + 1.0:
        u = (t - (t2 - 0.15)) / 1.15; s = math.sin(min(1.0, u) * math.pi)
        z = -2.2 * ease(u * 1.6) + 2.2 * ease(max(0, u - 0.6) * 2.5) * 0; y = 1.4 * s; roll = 0.9 * s
        if u > 0.75:
            z = -2.2 * (1 - ease((u - 0.75) / 0.25))
    # engole as dez
    if F(10) - 0.3 <= t < F(11) + 4.0:
        abre = ease((t - (F(10) - 0.3)) / 0.35) if t < F(11) + 3.4 else 1 - ease((t - (F(11) + 3.4)) / 0.5)
        if F(10) + 1.0 <= t < F(10) + 3.4:
            tilt = 0.0
    # engole: arroto (escala pulsa)
    if F(10) + 1.2 <= t < F(10) + 2.0:
        esc = 1 + 0.12 * math.sin((t - F(10) - 1.2) / 0.8 * math.pi)
    # cresce
    if t >= F(15):
        esc = 1 + 4.2 * ease((t - F(15)) / 1.1)
        if t >= F(16) + 1.7 and t < F(17) + 0.4:
            pass
    if t >= F(17):
        if F(17) <= t < F(17) + 3.0:
            abre = 0.0
        # congelou a bola: roda de felicidade no final
    return x, y, z, esc, abre, tilt, roll, yaw


def bolas_normais(t):
    out = []
    b1 = (traj((FX - 12.5, 0.11, 0.2), (GX - 0.5, 1.0, 0.1), T_C1, 0.62, 0.3, t), T_C1, 0.62)
    # chute 1 -> volta
    if T_C1 <= t < T_C1 + 0.62:
        out += bola(tuple(b1[0]), giro=t * 25)
    elif T_C1 + 0.62 <= t < T_C1 + 3.0:
        u = t - T_C1 - 0.62
        p = np.array([GX - 0.5 - 6 * u, 0.11, 0.1 + 1.0 * u]); p[1] = 1.0 * 0 + max(0.11, 1.0 + 3.0 * u - 4.9 * u * u)
        out += bola(tuple(p), giro=t * 20)
    else:
        if t < T_C1:
            out += bola(tuple([FX - 12.5, 0.11, 0.2])) if t > F(2) - 0.3 else []
    # chute 2
    if T_C2 <= t < T_C2 + 0.5:
        out += bola(tuple(traj((FX - 12.5, 0.11, -0.6), (GX - 0.4, 2.1, 1.7), T_C2, 0.5, 0.3, t)), giro=t * 25)
    elif T_C2 + 0.5 <= t < T_C2 + 2.8:
        u = t - T_C2 - 0.5
        p = np.array([GX - 0.4 - 5 * u, 0.11, 1.7 - 2.0 * u]); p[1] = max(0.11, 2.1 + 1.0 * u - 4.9 * u * u)
        out += bola(tuple(p), giro=t * 20)
    return out


def bolas_dez(t):
    out = []
    for k, (p0, t0) in enumerate(BOLAS_10):
        dur = 1.5
        alvo = np.array([GX - 0.3, 0.9 + 0.08 * (k % 5), 0.28 * (k - 4.5) / 4.5 * 0.9])
        if t < t0:
            continue
        if t < t0 + dur:
            out += bola(tuple(traj(p0, alvo, t0, dur, 1.2, t)), giro=t * 24 + k)
        elif t < t0 + dur + 0.25:                  # engolida: encolhe pra dentro
            u = (t - t0 - dur) / 0.25
            p = lerp(alvo, [GX + 0.2, 1.0, alvo[2]], u)
            out += [Part(pt.mesh, chain(T(*p), S(max(0.05, 1 - u))) @ np.eye(4, dtype=np.float32) if False else pt.M) for pt in bola(tuple(p))] if u < 0.0 else _bola_pequena(p, 1 - u, t)
    return out


def _bola_pequena(p, s, t):
    r = []
    for pt in bola((0, 0, 0), giro=t * 20):
        r.append(Part(pt.mesh, chain(T(*p), S(max(s, 0.05))) @ pt.M))
    return r


def ouro(p, g=0.0, cong=0.0):
    r = []
    for pt in bola((0, 0, 0), giro=g):
        r.append(Part(pt.mesh, chain(T(*p), S(2.0)) @ pt.M, tint=((142, 224, 255, 0.85) if cong else (242, 194, 48, 0.9)), glow=0.0 if cong else 0.3))
    return r


def bola_ouro(t):
    if t < F(13) - 0.4:
        return []
    if t < TK:
        (x, y, z), yaw, _ = zeu_pose(t)
        return ouro((x + math.sin(yaw) * 0.5, 1.0 + 0.04 * math.sin(t * 14), z + math.cos(yaw) * 0.5 + 0.05), t * 2)
    alvo = np.array([GX - 1.9, 1.5, 0.0])
    if t < TK + 0.55:
        return ouro(traj((ZX0 + 0.7, 0.2, 0.0), alvo, TK, 0.55, 0.4, t), t * 30)
    u = t - TK - 0.55
    p = np.array([max(ZX0 + 0.8, GX - 1.9 - 12.0 * u), 0.2, 0.0]); p[1] = max(0.16, 1.5 + 2.5 * u - 6 * u * u)
    return ouro(p, t * 18, cong=1.0)


# ================================================================ cena
TK = F(17) + 0.15                                   # chute da bola de ouro
ZX0 = FX - 14.8


def zeu_pose(t):
    """Zé: no começo no meio do campo; depois corre até a bola de ouro e chuta."""
    if t < F(1):
        p = dict(armL=1.25, elbowL=2.2, sideL=-0.25, armR=1.25, elbowR=2.2, sideR=-0.25, expr='arrogante')
        p['boca'] = boca_fala(PAL, t)
        return (-0.3, 0.0, 2.4), -0.45, p
    if t < F(13) - 0.4:
        return None
    t0, t1 = F(13) - 0.4, F(14)
    if t < t1:
        u = (t - t0) / (t1 - t0)
        x = float(lerp(FX - 40, ZX0, u)); z = float(lerp(-6.0, 0.0, u))
        p = passada(7.0, t, correr=True)
        p.update(armR=0.5, elbowR=1.6, maoR='aberta', expr='feliz'); p['boca'] = boca_fala(PAL, t)
        return (x, 0.0, z), math.atan2(ZX0 - (FX - 40), 6.0), p
    if t < TK - 0.4:
        p = dict(expr='arrogante', armR=0.5, elbowR=1.6, armL=0.2); p['boca'] = boca_fala(PAL, t)
        return (ZX0, 0.0, 0.0), math.pi / 2, p
    if t < TK + 0.3:
        k = ease((t - (TK - 0.4)) / 0.4)
        p = dict(legR=-0.9 * k if t < TK else 1.3, expr='feliz', armL=0.8, sideL=0.4); p['boca'] = boca_fala(PAL, t)
        return (ZX0, 0.0, 0.0), math.pi / 2, p
    if t < TK + 1.6:
        p = AC.ACOES['susto'](t); p['boca'] = boca_fala(PAL, t)
        return (ZX0, 0.0, 0.0), math.pi / 2, p
    if t < F(19):
        p = AC.ACOES['cansado'](t); p['boca'] = boca_fala(PAL, t)
        return (ZX0, 0.0, 0.0), math.pi / 2, p
    p = dict(armR=1.6, maoR='joinha', elbowR=1.2, expr='feliz')
    p['boca'] = boca_fala(PAL, t)
    return (GX - 4.5, 0.0, 2.8), math.pi / 2 + 0.6, p


_bo = {}
def ES_BOLA_OURO():
    if 'm' not in _bo:
        _bo['m'] = bola((0, 0, 0))[0].mesh
    return _bo['m']


def atacantes(t):
    out = []
    if t >= F(12):
        return out
    ps = [(FX - 16, -9 + 2 * k) for k in range(10)]
    for k in range(10):
        yaw = math.pi / 2; pose = {}
        x, z = ps[k]
        if t < F(8):                                  # fase 1: só os dois primeiros atacam
            if k == 0:
                t0 = F(2) - 1.0
                if t < t0:
                    x, z = FX - 24, 0.2
                elif t < T_C1 - 0.15:
                    u = (t - t0) / (T_C1 - 0.15 - t0); x, z = float(lerp(FX - 24, FX - 13.2, u)), 0.2; pose = passada(6.0, t, correr=True)
                elif t < T_C1 + 0.2:
                    x, z = FX - 13.0, 0.2; pose = dict(chute=1.4 * ease((t - (T_C1 - 0.15)) / 0.2))
                else:
                    x, z = FX - 12.8, 0.2; pose = AC.ACOES['bravo'](t)
            elif k == 1:
                t0 = F(5)
                if t < t0:
                    x, z = FX - 24, -0.7
                elif t < T_C2 - 0.15:
                    u = (t - t0) / (T_C2 - 0.15 - t0); x, z = float(lerp(FX - 24, FX - 13.2, u)), -0.7; pose = passada(6.0, t, correr=True)
                elif t < T_C2 + 0.2:
                    x, z = FX - 13.0, -0.7; pose = dict(chute=1.4 * ease((t - (T_C2 - 0.15)) / 0.2))
                else:
                    x, z = FX - 12.8, -0.7; pose = AC.ACOES['bravo'](t)
            else:
                continue
        else:                                         # fase 2: linha de dez
            tk = T_C10 + 0.03 * k
            if t >= tk - 0.15 and t < tk + 0.3:
                pose = dict(chute=1.4 * ease((t - (tk - 0.15)) / 0.2))
            elif t >= tk + 1.0:
                pose = AC.ACOES['comemorar'](t) if k % 2 else AC.ACOES['susto'](t)
        out += jogador(x, 0, z, yaw, 'flamengo', pose=pose or None, t=t, **({'lod': 0.7} if k >= 2 else {}))
    return out


def juiz(t):
    if F(2) <= t < F(4) + 0.3:
        ap = F(2) + 0.7 <= t < F(2) + 1.3
        return jogador(FX - 8.0, 0, -3.0, -0.2, 'arbitro', pose=dict(armR=2.4 if ap else 0.1, sideR=-0.2, elbowR=1.6 if ap else 0.3), t=t)
    return []


def conteudo_geladeira(t):
    x, y, z, esc, abre, tilt, roll, yaw = gel_estado(t)
    ps = gel(x, y, z, yaw, escala=esc, abre=abre, tilt=tilt, roll=roll)
    # dentro da geladeira: pizza, melancia, gelo
    if abre > 0.3 and F(10) + 0.8 <= t < F(11) + 3.8:
        base = lambda lx, ly, lz: np.array([x, y, z]) + np.array([-lz * esc * -1, 0, 0]) * 0
        for nm, h, dz in (('pizza', 0.58, 0.0), ('melancia', 1.08, 0.0)):
            obj = OB.pizza() if nm == 'pizza' else OB.melancia(fatia=False)
            # frente da geladeira aponta para -x: local +z = mundo -x
            wx = x - 0.28 * esc; wy = y + h * esc
            ps += obj.partes(wx, wy, z + dz, yaw=YAW_G, escala=0.8 * esc)
        # gelo: cubos que saem pra torcida
        r = np.random.default_rng(3)
        for k in range(14):
            t0 = F(11) + 1.9 + 0.12 * k
            if t < t0:
                continue
            u = t - t0; v = r.uniform(3, 7)
            ang = r.uniform(-0.9, 0.9)
            p = np.array([x - 0.4 - v * u * math.cos(ang) * 0.9, y + 1.2 + 3.5 * u - 4.9 * u * u, z + v * u * math.sin(ang) * 0.9])
            if p[1] > 0.06:
                ps.append(Part(E.box(0.14, 0.14, 0.14, '#DFF4FF'), chain(T(*p), Ry(k + u * 4)), tint=None))
    return ps


def ZTXT(t):
    z = zeu_pose(max(t, F(13) - 0.4))
    return (z[0][0] + 0.9, 3.0, z[0][2] - 0.5)


def partes(t, cam):
    ps = list(ES.estadio(mandante='flamengo', visitante='cruzeiro', modo='dia', redes=False))
    festa = (F(8) + 1.4 <= t < F(10)) or (F(11) + 2 <= t < F(12)) or t >= F(18)
    ES.animar_torcida(t, 'pulando' if festa else 'parada', 1.0)
    ps += ES.gol_rede(+1)
    ps += ES.gol_rede(-1)
    ps += conteudo_geladeira(t)
    ps += atacantes(t) + juiz(t) + bolas_normais(t) + bolas_dez(t) + bola_ouro(t)
    if t >= F(7) + 0.2 and False:
        pass
    # bola parada no começo
    if t < F(2) - 0.3:
        ps += bola((-0.5, 0.11, 2.2))
    z = zeu_pose(t)
    if z:
        (x, y, zz), yaw, pose = z
        ps += ze(x, y, zz, yaw, pose, t=t)
    if F(11) + 0.6 <= t < F(12):                                   # técnico acena
        ps += tecnico(FX - 22, 0, 9.0, -0.6, t=t)
    elif F(12) <= t < F(13):
        ps += tecnico(FX - 22, 0, 9.0, -0.6, t=t, bravo=True)
    if t >= F(19):                                                 # taça em cima do campo ao lado do Zé
        ps += [Part(taca(), chain(T(GX - 4.5, 0.0, -1.2), S(2.0)))]
    # textos 3D
    for tg, txt, pos, al in ((F(5), 'DEFENDEU!', (GX - 3.2, 3.2, 0.0), 0.7), (F(7), 'DEFENDEU!', (GX - 3.2, 3.2, 0.0), 0.7),
                             (F(9) - 0.0, '10 BOLAS!', (FX - 18, 3.0, 0.0), 1.4), (F(13), 'R$ 1.000.000', ZTXT(F(13) + 0.4), 0.3)):
        if tg <= t < tg + 1.5:
            if txt.startswith('R$'):
                pos = ZTXT(t)
            u = min(1.0, (t - tg) / 0.4); esc = ease(u) * (1 + 0.25 * math.sin(math.pi * u) * (1 - u))
            yaw = math.atan2(cam.pos[0] - pos[0], cam.pos[2] - pos[2])
            ps += TX.texto3d(txt, altura=al).partes(*pos, yaw=yaw, escala=max(esc, 0.01))
    return ps


# ================================================================ câmera
def gpos(): return np.array([GX, 1.0, 0.0])


def PL(a, b, p0, o0, p1, o1): return (a, b, np.array(p0, float), np.array(o0, float), np.array(p1, float), np.array(o1, float))


PLANOS = [
    PL(F(0), F(0) + 1.1, (-0.2, 1.8, 9.5), (-0.2, 1.15, 1.5), (-0.2, 1.6, 7.8), (-0.2, 1.15, 1.5)),
    PL(F(0) + 1.1, F(1), (5.5, 1.3, 8.0), (-0.3, 1.1, 1.5), (4.8, 1.3, 7.0), (-0.3, 1.1, 1.5)),
    PL(F(1), F(2), (FX - 16, 1.6, 8.0), (FX - 6, 0.9, 0), (FX - 12, 1.5, 7.0), (FX - 4, 0.9, 0)),
    PL(F(2), F(3), (FX - 6, 1.5, -5.0), (FX - 8.0, 1.3, -3.0), (FX - 6.4, 1.5, -4.5), (FX - 8.0, 1.3, -3.0)),
    PL(F(3), F(3) + 1.0, (FX - 27, 1.5, 4.5), (FX - 13, 0.9, 0.2), (FX - 22, 1.4, 3.8), (FX - 10, 0.9, 0.2)),
    PL(F(3) + 1.0, F(4), (FX - 7, 1.2, 7.0), (FX - 1.5, 1.0, 0.0), (FX - 5.5, 1.2, 6.0), (FX - 1.5, 1.0, 0.0)),
    PL(F(4), F(5), (FX - 5.5, 1.2, -5.0), (FX - 1.5, 1.0, 0.0), (FX - 4.0, 1.2, -4.0), (FX - 1.5, 1.0, 0.0)),
    PL(F(5), F(6), (FX - 5.0, 1.1, 3.5), (GX, 1.2, 0.0), (FX - 4.4, 1.1, 3.0), (GX, 1.2, 0.0)),
    PL(F(6), F(6) + 1.3, (FX - 27, 1.8, 6.0), (FX - 12, 1.3, -0.5), (FX - 21, 1.8, 5.0), (FX - 8, 1.4, -0.5)),
    PL(F(6) + 1.3, F(7), (FX - 6.5, 2.0, 5.0), (GX, 1.8, 0.5), (FX - 5.5, 2.0, 4.5), (GX, 1.8, 0.0)),
    PL(F(7), F(8), (FX - 9.0, 1.6, 6.5), (GX, 1.3, -1.0), (FX - 8.0, 1.6, 6.0), (GX, 1.3, -0.5)),
    PL(F(8), F(9), (FX - 28, 3.0, 17.0), (FX - 16, 1.0, 0.0), (FX - 25, 3.0, 15.0), (FX - 16, 1.0, 0.0)),
    PL(F(9), F(10), (FX - 22, 1.2, -5.0), (FX - 10, 1.8, 0.0), (FX - 12, 1.4, -3.0), (GX, 1.0, 0.0)),
    PL(F(10), F(10) + 1.4, (FX - 6.0, 1.6, 4.0), (GX, 1.1, 0.0), (FX - 4.4, 1.5, 3.2), (GX, 1.1, 0.0)),
    PL(F(10) + 1.4, F(11), (FX - 9.0, 3.0, 8.0), (GX, 1.0, 0.0), (FX - 7.5, 2.6, 6.5), (GX, 1.0, 0.0)),
    PL(F(11), F(11) + 1.7, (GX - 2.4, 1.1, 1.8), (GX, 0.9, 0.0), (GX - 1.9, 1.1, 1.4), (GX, 0.9, 0.0)),
    PL(F(11) + 1.7, F(12), (FX - 12, 2.5, 7.5), (GX - 3.0, 1.2, -1.5), (FX - 10, 2.2, 5.0), (GX - 4.0, 1.6, 0.0)),
    PL(F(12), F(13), (FX - 18, 1.3, 11.0), (FX - 22, 1.2, 9.0), (FX - 17, 1.3, 10.0), (FX - 22, 1.3, 9.0)),
    PL(F(13), F(14), (FX - 40 + 4.0, 1.5, 6.5), (FX - 40 + 12.0, 1.4, -2.0), (FX - 40 + 17.0, 1.5, 5.5), (FX - 40 + 20.0, 1.3, -1.0)),
    PL(F(14), F(15), (FX - 5.5, 1.4, 3.8), (GX, 1.3, 0.0), (FX - 4.5, 1.4, 3.3), (GX, 1.3, 0.0)),
    PL(F(15), F(16), (FX - 13.0, 0.7, 7.5), (GX, 3.0, 0.0), (FX - 12.0, 0.6, 6.5), (GX, 6.0, 0.0)),
    PL(F(16), F(17), (FX - 28, 2.0, 12.0), (FX - 5, 4.0, 0.0), (FX - 26, 2.0, 11.0), (FX - 4, 4.5, 0.0)),
    PL(F(17), F(18), (FX - 21, 2.2, 9.0), (FX - 11.0, 2.6, 0.0), (FX - 19, 2.2, 8.0), (FX - 11.5, 2.4, 0.0)),
    PL(F(18), F(19), (FX - 22, 6.0, 20.0), (GX, 3.0, 0.0), (FX - 20, 5.0, 17.0), (GX, 3.5, 0.0)),
    PL(F(19), F(20), (GX - 12, 1.8, 7.5), (GX - 2, 3.0, 0.5), (GX - 10.5, 1.8, 6.5), (GX - 2.0, 3.5, 0.5)),
    PL(F(20), F(21), (GX - 12.5, 1.6, 6.5), (GX - 3.0, 1.6, 1.8), (GX - 10.0, 1.6, 5.6), (GX - 3.0, 1.8, 1.8)),
    PL(F(21), 999, (GX - 11.0, 1.6, 6.5), (GX - 3.0, 1.7, 1.8), (GX - 9.5, 1.6, 5.6), (GX - 3.0, 1.7, 1.8)),
]
TREM = [T_C1 + 0.62, T_C2 + 0.5, F(10) + 0.2, F(15), F(17) + 0.7]


def camera(t):
    for a, b, p0, o0, p1, o1 in PLANOS:
        if a <= t < b:
            u = ease((t - a) / (b - a)); p, o = lerp(p0, p1, u), lerp(o0, o1, u)
            if a == F(13):
                zp = np.array(zeu_pose(t)[0]); p = zp + [4.0, 1.6, 6.0]; o = zp + [1.0, 1.3, 0.0]
            for tt in TREM:
                p = p + CM.tremor(t, tt, 0.07)
            return Camera(tuple(p), tuple(o), fov=52)
    return Camera((GX - 9.5, 1.6, 6.0), (GX - 4.5, 1.6, 1.5), fov=52)


# ================================================================ legendas
AMARELO, BRANCO, TINTA = (242, 194, 48), (255, 255, 255), (20, 20, 24)
LEG = [(0, 'E SE O SEU GOLEIRO FOSSE UMA *GELADEIRA*?'), (1, 'ELA ENTRA EM CAMPO'), (2, 'O JUIZ APITA'), (3, 'PRIMEIRO CHUTE: *FORTE!*'),
       (4, 'E A GELADEIRA NEM SE MEXE'), (5, '*DEFENDEU!*'), (6, 'SEGUNDO CHUTE: *NO ÂNGULO!*'), (7, 'DEFENDEU DE NOVO!'),
       (8, 'O TIME INTEIRO CHUTA JUNTO'), (9, '*DEZ BOLAS* DE UMA VEZ!'), (10, 'ELA ABRE A PORTA E *ENGOLE TODAS*'),
       (11, 'TINHA *PIZZA*, MELANCIA E GELO'), (12, 'O TÉCNICO CHAMA O *ZÉ MILIONÁRIO*'), (13, 'BOLA DE OURO DE *R$ 1 MILHÃO*'),
       (14, 'E A GELADEIRA?'), (15, 'ELA *CRESCE*'), (16, 'DO TAMANHO DO *GOL INTEIRO*'), (17, 'A BOLA DE OURO VOLTA *CONGELADA*'),
       (18, 'FIM DE JOGO'), (19, '*NINGUÉM* FEZ GOL'), (20, 'O MELHOR GOLEIRO É UMA *GELADEIRA*'), (21, 'COMENTA: QUAL *OBJETO* SERIA SEU GOLEIRO?')]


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
            legenda(im, txt, t - a, y=(270 if i in (0, 21) else 940), tam=(84 if i in (0, 21) else 64))
    d = ImageDraw.Draw(im)
    if F(2) + 0.7 <= t < F(2) + 1.5:
        d.text((400, 330), 'PRIII!', font=font(70), fill=(255, 82, 82), stroke_width=7, stroke_fill=TINTA)
    if F(10) + 1.3 <= t < F(10) + 2.2:
        d.text((130, 360), 'GLUP!', font=font(96), fill=(120, 220, 255), stroke_width=8, stroke_fill=TINTA)
    return np.asarray(im)


def quadro(t):
    cam = camera(t)
    img = R.finish(R.render(partes(t, cam), cam, ENV))
    img = vinheta(bloom(img, limiar=225, forca=0.35), 0.2)
    return overlays(img, t)


# ================================================================ som
def trilha():
    SN.SONS['chute'] = A.kick
    SN.SONS['glup'] = lambda: A.slide_whistle(900, 200, 0.5)
    ev = [(F(2) + 0.7, 'apito', -6), (T_C1, 'chute', -4), (T_C1 + 0.62, 'tombo', -3), (T_C2, 'chute', -4), (T_C2 + 0.5, 'tombo', -3),
          (T_C2 + 0.2, 'whoosh', -12), (F(15), 'tombo', -2), (F(15) + 0.3, 'boing', -6), (F(10) + 1.3, 'glup', -6), (F(10) + 0.1, 'pop', -8),
          (F(13), 'kaching', -8), (TK, 'chute', -3), (TK + 0.55, 'tombo', -2), (TK + 1.4, 'susto', -10),
          (F(5), 'pop', -10), (F(7), 'pop', -10), (F(9), 'pop', -10), (F(1), 'whoosh', -14)]
    ev += [(T_C10 + 0.03 * k, 'chute', -14) for k in range(0, 10, 2)]
    ev += [(T_C10 + 1.5 + 0.03 * k + 0.2 * (k % 3) * 0, 'pop', -16) for k in range(10)]
    ev += [(F(11) + 1.9 + 0.12 * k, 'pop', -22) for k in range(14)]
    ev += [(F(18) + 0.2, 'gol', -14)]
    for i, _ in LEG:
        ev.append((FR[i][1], 'whoosh', -26))
    x = SN.trilha(ev, DUR, ambientes=['estadio'], db_ambiente=-26, musica=-26)
    return SN.salvar_wav(x, os.path.join(OUT, 'som.wav'))


def mixar():
    import soundfile as sf
    v, sr = sf.read(os.path.join(HERE, 'voz.wav')); v = v.astype(np.float32)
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
    final = os.path.join(OUT, 'ze_geladeira.mp4')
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
