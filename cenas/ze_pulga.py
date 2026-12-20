"""E se o Zé pulasse como uma pulga? Short 9:16 no motor v12.1 (curiosidade, formato comparação de alturas + desfecho com cartão).
Uso: python3 ze_pulga.py SAIDA [still t...]   (o motor fica em ../motor, fora do repositório)"""
import os, sys, math, json, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'motor'))
import numpy as np
import engine as E
from engine import Camera, Part, T, S, Ry, Rx, chain
import estadio as ES
from estadio import FX, FZ
from jogador import jogador, bola
from extras import goleiro, arbitro_cartao
import objetos as OB
from objetos import B, E as EL, TB
from colisao import Objeto
import texto3d as TX
import luz as LZ
import camera as CM
import acoes as AC
import sons as SN
import audio as A
import particulas as PT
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
FR = json.load(open(os.path.join(HERE, 'frases_pulga.json')))
DUR, FPS = FR[-1][2] + 0.15, 30
R = E.Renderer()
ENV = LZ.horario('tarde')
ease = lambda u: (lambda v: v * v * (3 - 2 * v))(min(1.0, max(0.0, u)))
lerp = lambda a, b, u: np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * u


def F(i):                      # início da frase i
    return FR[i][1]


PAL = []
for txt, a, b in FR:
    ws = txt.split(); pesos = [max(2, len(w)) for w in ws]; tot = sum(pesos); c = a
    for w, p in zip(ws, pesos):
        d = (b - a - 0.1) * p / tot; PAL.append((w.strip('.,!?:').lower(), c, c + d)); c += d

# ================================================================ pulga (modelo novo, cartoon gigante)
def _pulga():
    cor, cl = '#7A3F1D', '#5A2A12'
    P = [EL(0.26, 0.21, 0.19, cor, (0, 0.30, 0)), EL(0.13, 0.12, 0.11, '#8A4A25', (0.3, 0.38, 0)),
         EL(0.035, 0.035, 0.035, '#FFFFFF', (0.39, 0.43, 0.07)), EL(0.035, 0.035, 0.035, '#FFFFFF', (0.39, 0.43, -0.07)),
         EL(0.018, 0.018, 0.018, '#111111', (0.42, 0.43, 0.07)), EL(0.018, 0.018, 0.018, '#111111', (0.42, 0.43, -0.07)),
         TB((0.36, 0.5, 0.04), (0.5, 0.68, 0.1), 0.012, cl), TB((0.36, 0.5, -0.04), (0.5, 0.68, -0.1), 0.012, cl)]
    for s in (-1, 1):
        P += [TB((-0.08, 0.28, s * 0.14), (-0.32, 0.5, s * 0.24), 0.04, cl), TB((-0.32, 0.5, s * 0.24), (-0.2, 0.0, s * 0.26), 0.035, cl),
              TB((0.1, 0.22, s * 0.14), (0.16, 0.0, s * 0.24), 0.025, cl), TB((0.0, 0.22, s * 0.14), (0.0, 0.0, s * 0.26), 0.025, cl)]
    return Objeto('pulga', P, cat='bicho')


PULGA = _pulga()
GX = FX - 0.9
XA, XB, XC, XD, XE = FX - 18.0, FX - 9.0, FX - 6.5, FX - 5.0, FX - 3.0
GOLEIRO_X = FX - 13.5
PX, PZ = FX - 19.3, 1.8                    # pulga parada ao lado do Zé
TP = F(1) + 1.0                            # pulga pula 50 m (cem vezes o corpo de 0,5 m)
H = 175.0
J1, J2, J3 = F(4) + 0.5, F(5) + 0.28, F(6) + 0.3
TH0 = F(12) + 0.73                         # começa a cair
TLAND = F(17)
TTOC = F(13)


def zpos(t):
    """(x, y, z) do Zé"""
    if t < J1:
        return np.array([XA, 0.0, 0.0])
    if t < J1 + 1.5:
        u = (t - J1) / 1.5; return np.array([float(lerp(XA, XB, u)), 5.5 * 4 * u * (1 - u), 0.0])
    if t < J2:
        return np.array([XB, 0.0, 0.0])
    if t < J2 + 1.8:
        u = (t - J2) / 1.8; return np.array([float(lerp(XB, XC, u)), 22.0 * 4 * u * (1 - u), 0.0])
    if t < J3:
        return np.array([XC, 0.0, 0.0])
    if t < J3 + 4.0:
        u = (t - J3) / 4.0; return np.array([float(lerp(XC, XD, ease(u))), H * (1 - (1 - u) ** 2.2), 0.0])
    if t < TH0:
        k = (t - (J3 + 4.0)) / ((TH0 - J3 - 4.0) / 3); return np.array([XD, H + 2.0 * math.sin(2 * math.pi * k), 0.0])
    if t < TLAND:
        w = (t - TH0) / (TLAND - TH0)
        return np.array([float(lerp(XD, XE, w)), H * (1 - w * w), 0.0])
    return np.array([XE, 0.0, 0.0])


def zpose(t):
    p = {}
    if t < F(1):
        p = dict(armL=1.25, elbowL=2.2, sideL=-0.25, armR=1.25, elbowR=2.2, sideR=-0.25, expr='arrogante')
    elif t < F(2):
        p = dict(expr='curioso', head_pitch=0.2, head_yaw=-0.5)
    elif t < F(3):
        p = dict(expr='surpreso', armL=2.9, armR=2.9, sideL=-0.5, sideR=-0.5)
    elif t < J1:
        k = 0.7 + 0.2 * math.sin((t - F(3)) * 9)
        p = dict(expr='feliz', kneeL=k, kneeR=k, lean=0.18, armL=0.7, armR=0.7, sideL=0.3, sideR=0.3)
    elif t < J1 + 1.5 or t < J2 + 1.8 and t >= J2:
        p = dict(expr='feliz', kneeL=0.6, kneeR=0.6, armL=2.5, armR=2.5, sideL=-0.3, sideR=-0.3)
    elif t < J3:
        p = dict(expr='feliz', kneeL=0.85, kneeR=0.85, lean=0.2, armL=0.7, armR=0.7, sideL=0.3, sideR=0.3)
    elif t < J3 + 4.0:
        p = dict(expr='feliz', kneeL=0.5, kneeR=0.5, armL=2.9, armR=2.9, sideL=-0.35, sideR=-0.35)
    elif t < F(11):
        p = dict(expr='surpreso', head_pitch=0.45, armL=1.3, armR=1.3, sideL=0.3, sideR=0.3, kneeL=0.3, kneeR=0.3)
    elif t < TH0:
        p = dict(expr='panico', head_pitch=0.3, armL=0.9, armR=0.9, sideL=0.4, sideR=0.4)
    elif t < TLAND:
        s = math.sin(t * 16)
        p = dict(expr='panico', armL=2.6 + 0.3 * s, armR=2.6 - 0.3 * s, sideL=-0.5, sideR=-0.5, legL=0.5 * s, legR=-0.5 * s, kneeL=0.4, kneeR=0.4)
    elif t < F(19) + 1.2:
        p = dict(expr='panico', lean=1.45, armL=0.4, armR=0.4, sideL=0.9, sideR=0.9, head_pitch=-0.5)
    elif t < F(20):
        u = ease((t - F(19) - 1.2) / 0.9)
        p = dict(expr='cansado' if False else 'curioso', lean=1.45 * (1 - u) + 0.3 * u, armL=0.4, armR=0.4, sideL=0.5, sideR=0.5, kneeL=0.3 * u, kneeR=0.3 * u)
    else:
        p = dict(expr='inocente', armL=0.1, armR=0.1, head_pitch=0.1)
    p['boca'] = boca_fala(PAL, t)
    return p


def zyaw(t):
    if t < F(1):
        return -0.45 + 0.9
    if t < TLAND and t >= F(2) or t >= TLAND:
        return math.pi / 2 if t < F(19) + 1.2 else math.pi / 2 - 0.9
    return 0.0 + math.pi / 2


def pulga_pos(t):
    """(x, y, z), squash"""
    if t < TP - 0.25:
        return (PX, 0.0, PZ), (1.0, 1.0)
    if t < TP:
        k = (t - TP + 0.25) / 0.25; return (PX, 0.0, PZ), (1.0 + 0.15 * k, 1.0 - 0.45 * k)
    if t < TP + 1.0:
        u = (t - TP) / 1.0; return (PX, 50.0 * (1 - (1 - u) ** 2), PZ), (0.8, 1.3)
    if t < TP + 1.95:
        w = (t - TP - 1.0) / 0.95; return (PX, 50.0 * (1 - w * w), PZ), (0.9, 1.2)
    if F(16) - 0.1 <= t < F(19):                     # a pulga feliz perto de onde o Zé vai cair
        h = 0.9 * abs(math.sin((t - F(16)) * 5.5))
        return (XE + 1.8, h, -2.5), (1.6, 1.6)
    return (PX, 0.0, PZ), (1.0, 1.0)


def pulga(t):
    if F(16) - 0.1 > t >= F(3):
        return []
    (x, y, z), (sx, sy) = pulga_pos(t)
    yaw = -0.2 if t < F(16) else 1.2
    return PULGA.partes(M=chain(T(x, y, z), Ry(yaw + math.pi / 2 * 0), S(sx, sy, sx)))


def drone_pos(t):
    yh = float(zpos(TTOC)[1]) + 0.8
    if t < F(12):
        return None
    if t < TTOC:
        u = (t - F(12)) / (TTOC - F(12)); return np.array([float(lerp(XD - 32, XD - 1.0, u)), yh - 0.5, 0.0]), 0.0
    v = t - TTOC
    D = (F(16) - 0.05) - TTOC
    if v < D:
        w = v / D; return np.array([XD - 1.0 - 6.0 * w, max(0.35, (yh - 0.5) * (1 - w * w)), 8.0 * w]), 1.0 + 9.0 * w
    return np.array([XD - 7.0, 0.35, 8.0]), 10.0


def drone(t):
    r = drone_pos(t)
    if r is None:
        return []
    p, inc = r
    return OB.drone(t).partes(M=chain(T(*p), Ry(t * 3), Rx(0.3 * inc), S(4.5)))


def predio(t):
    if not (F(9) - 0.05 <= t < F(10)):
        return []
    k = ease((t - F(9)) / 0.6)
    return OB.predio(58, '#E8D8B8', 8.0).partes(M=chain(T(XD, 0, -14.0), S(1, max(k, 0.01), 1)))


def elenco(t):
    out = []
    sinc = t >= F(6)
    pos = [(FX - 24, 4, 'flamengo'), (FX - 24, -4, 'cruzeiro'), (FX - 31, 0, 'flamengo'), (FX - 22, 10, 'cruzeiro'), (FX - 22, -10, 'flamengo'),
           (FX - 35, 7, 'cruzeiro'), (FX - 35, -7, 'flamengo'), (FX - 15, 9, 'cruzeiro'), (FX - 15, -9, 'flamengo')]
    for k, (x, z, tm) in enumerate(pos):
        pose = dict(head_pitch=-0.7, armL=0.3, armR=0.3, expr='surpreso') if J3 + 0.4 <= t < TLAND else {}
        yaw = math.pi / 2 if tm == 'flamengo' else -math.pi / 2
        out += jogador(x, 0, z, yaw, tm, pose=pose or None, t=t, lod=0.6)
    pose_g = dict(expr='surpreso', armL=2.6, armR=2.6, sideL=-0.5, sideR=-0.5, head_pitch=-0.6) if J1 + 0.5 < t < TLAND else 'pronto'
    out += goleiro(GOLEIRO_X, 0, 0.0, -math.pi / 2, 'verde', pose=pose_g, t=t)
    return out


def juiz(t):
    t0 = F(19) - 0.1
    if t < t0 or t >= F(22):
        return []
    xi, zi = FX - 30, 12.0
    xf, zf = XE - 2.2, 1.4
    t1 = F(19) + 1.6
    if t < t1:
        u = (t - t0) / (t1 - t0)
        x, z = float(lerp(xi, xf, u)), float(lerp(zi, zf, u))
        yaw = math.atan2(xf - xi, zf - zi)
        return jogador(x, 0, z, yaw, 'arbitro', pose=passada(8.0, t, correr=True), t=t)
    return arbitro_cartao(xf, 0, zf, math.atan2(XE - xf, 0 - zf), t=t)


def ouro_dummy():
    return []


def partes(t, cam):
    ps = list(ES.estadio(mandante='flamengo', visitante='cruzeiro', modo='dia', redes=False))
    festa = (J3 <= t < TLAND)
    ES.animar_torcida(t, 'pulando' if festa else 'parada', 1.0)
    ps += ES.gol_rede(+1) + ES.gol_rede(-1)
    ps += elenco(t) + juiz(t) + pulga(t) + drone(t) + predio(t)
    ps += ze(*zpos(t), zyaw(t), zpose(t), t=t)
    if t < F(2) - 0.3 or True:
        pass
    ps += PT.poeira((XE, 0.0, 0.0), t, t0=TLAND, n=22, raio=2.0) if TLAND <= t < TLAND + 1.8 else []
    ps += PT.poeira((XB, 0.0, 0.0), t, t0=J1 + 1.5, n=8, raio=1.0, seed=5) if J1 + 1.5 <= t < J1 + 3.3 else []
    ps += PT.poeira((XC, 0.0, 0.0), t, t0=J2 + 1.8, n=8, raio=1.0, seed=6) if J2 + 1.8 <= t < J2 + 3.6 else []
    ps += PT.confete3d((XA, 1.0, 0.0), t, t0=F(2), n=50, raio=1.4) if F(2) <= t < F(2) + 2.0 else []
    zp = zpos(t)
    pp = pulga_pos(t)[0]
    textos = [(F(2), 'POF!', (XA + 0.2, 3.1, 0.2), 0.9), (TP + 0.2, '100X', (PX, min(pp[1], 50.0) + 1.3, PZ), 0.9), (F(8) + 0.1, '175 M', (XD, 178.6, 0.0), 0.8),
              (TTOC, 'TOC!', (XD - 0.8, float(zpos(TTOC)[1]) + 2.3, 0.5), 0.8), (TLAND, 'PLAFT!', (XE - 0.8, 3.0, 0.0), 0.9)]
    for tg, txt, pos, al in textos:
        if tg <= t < tg + 1.3:
            if txt == '100X':
                pos = (PX, pulga_pos(t)[0][1] + 1.3, PZ)
            u = min(1.0, (t - tg) / 0.35); esc = ease(u) * (1 + 0.25 * math.sin(math.pi * u) * (1 - u))
            yaw = math.atan2(cam.pos[0] - pos[0], cam.pos[2] - pos[2])
            ps += TX.texto3d(txt, altura=al).partes(*pos, yaw=yaw, escala=max(esc, 0.01))
    return ps


# ================================================================ câmera
def V(*a): return np.array(a, float)


def camera_base(t):
    z = zpos(t); zc = z + V(0, 1.0, 0)
    pg, _ = pulga_pos(t); pg = V(*pg)
    if t < F(1):
        return zc + V(1.2, 0.9, 6.6), zc + V(0, 0.55, 0)
    if t < TP - 0.3:
        return V(XA - 1.0, 1.2, 8.5), V(XA - 1.2, 0.8, 0.8)
    if t < F(2) - 0.05:
        o = pg + V(0, 0.4, 0); o[1] = max(o[1], 0.5)
        return o + V(-9.0 + 0, 0.5, 9.0) + V(0, 2.0, 0) * 0, o
    if t < F(3):
        return zc + V(1.6, 0.8, 3.6), zc + V(0, 0.3, 0)
    if t < F(4):
        return V(XA + 3.5, 0.6, 5.0), V(XB, 1.2, 0)
    if t < F(5):
        return V((XA + XB) / 2 - 1, 2.2, 14.5), V((XA + XB) / 2, 2.8, 0)
    if t < F(6):
        o = zc + V(0, 0, 0); return o + V(3.0, 0.5, 15.0), o + V(0, -1.0, 0)
    if t < F(6) + 1.3:
        return zc + V(3.0, -0.5, 7.5), zc + V(0, 0.3, 0)
    if t < F(7):
        return zc + V(-4.0, 2.5, 10.0), zc + V(0, -1.2, 0)
    if t < F(8):
        return zc + V(-5.0, -1.0, 11.0), zc + V(0, 0.0, 0)
    if t < F(9):
        return zc + V(2.2, 0.5, 8.2), zc + V(0.0, 0.5, 0)
    if t < F(10):
        return V(XD + 3.2, H - 3.5, 10.5), V(XD - 1.2, H - 0.5, -4.0)
    if t < F(11):
        return V(XD - 26.0, H + 22.0, 52.0), V(XD + 6.0, H - 62.0, -2.0)
    if t < F(12):
        return zc + V(1.8, 0.2, 3.6), zc + V(0, 0.1, 0)
    if t < F(13):
        return zc + V(13.0, -2.0, 21.0), zc + V(-7.0, 0.0, 0.0)
    if t < F(14):
        return zc + V(3.8, -0.6, 6.0), zc + V(-0.6, 0.2, 0)
    if t < F(16):
        return zc + V(-5.0, 1.0, 10.5), zc + V(0, 0, 0)
    if t < TLAND - 0.1:
        return V(XE - 6.0, 1.5, 4.0), V(XE + 1.8, 1.6, -2.5)
    if t < F(18):
        return V(XE - 4.5, 0.9, 6.5), V(XE, 1.0, 0)
    if t < F(19):
        return V(XE - 3.6, 1.0, 4.4), V(XE, 0.5, 0)
    if t < F(20):
        return V(XE - 11.5, 1.6, 9.5), V(XE - 4.0, 1.0, 1.2)
    if t < F(21):
        return V(XE - 1.1, 1.8, 8.2), V(XE - 1.1, 1.7, 0.8)
    if t < F(22):
        return V(XE + 1.8, 1.4, 4.2), V(XE, 1.3, 0)
    return V(XE - 6.0, 1.6, 7.5), V(XE - 0.5, 1.4, 0)


TREM = [J1 + 1.5, J2 + 1.8, J3, TTOC, TLAND, F(15) + 0.1]


def camera(t):
    p, o = camera_base(t)
    for tt in TREM:
        p = p + CM.tremor(t, tt, 0.08)
    return Camera(tuple(p), tuple(o), fov=52)


# ================================================================ legendas
AMARELO, BRANCO, TINTA = (242, 194, 48), (255, 255, 255), (20, 20, 24)
LEG = [(0, 'E SE O ZÉ PULASSE COMO UMA *PULGA*?'), (1, 'A PULGA PULA *100 VEZES* O PRÓPRIO CORPO'), (2, '*POF!*'),
       (3, 'O ZÉ GANHOU PERNAS DE *PULGA*'), (4, 'PRIMEIRO PULO: POR CIMA DO *GOLEIRO*'), (5, 'SEGUNDO PULO: O GOL FICA *PEQUENO*'),
       (6, 'TERCEIRO PULO: PASSOU DO *TETO*!'), (7, 'E *NÃO PARA* DE SUBIR'), (8, '*175 METROS* DE ALTURA'),
       (9, 'MAIS ALTO QUE UM PRÉDIO DE *50 ANDARES*'), (10, 'O ESTÁDIO PARECE UM *PRATINHO*'), (11, 'MAS *CALMA*...'),
       (12, 'UM *DRONE* PASSANDO!'), (13, '*TOC!*'), (14, 'O ZÉ BATE NO *DRONE*'), (15, 'O DRONE CAI... E O *ZÉ* TAMBÉM'),
       (16, 'A PULGA CAI E *NEM SENTE*'), (17, '*PLAFT!*'), (18, 'O ZÉ CAI DE *CARA* NO GRAMADO'), (19, 'O JUIZ MOSTRA O *CARTÃO*'),
       (20, '*AMARELO!*'), (21, 'PULO *IRREGULAR*'), (22, 'COMENTA: ATÉ ONDE VOCÊ *PULARIA*?')]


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
            legenda(im, txt, t - a, y=(270 if i in (0, 22) else 960), tam=(84 if i in (0, 22) else 64))
    return np.asarray(im)


def quadro(t):
    cam = camera(t)
    img = R.finish(R.render(partes(t, cam), cam, ENV))
    img = vinheta(bloom(img, limiar=225, forca=0.35), 0.2)
    return overlays(img, t)


# ================================================================ som
def trilha():
    SN.SONS['chute'] = A.kick
    ev = [(F(2), 'pop', -4), (F(2) + 0.1, 'whoosh', -10), (TP, 'boing', -6), (TP + 0.05, 'whoosh', -8), (TP + 1.9, 'tombo', -8),
          (J1, 'boing', -4), (J1 + 1.5, 'tombo', -4), (J2, 'boing', -4), (J2 + 1.8, 'tombo', -4), (J3, 'boing', -2), (J3 + 0.05, 'whoosh', -2),
          (F(8), 'ding', -10), (F(9), 'pop', -10), (F(12) + 0.1, 'whoosh', -10), (TTOC, 'tombo', -2), (TTOC + 0.02, 'pop', -4),
          (F(15), 'susto', -8), (F(16) - 0.05, 'tombo', -6), (TLAND, 'tombo', -1), (TLAND + 0.04, 'quique', -3),
          (F(19) + 1.5, 'apito', -6), (F(20), 'ding', -8)]
    for k in range(5):
        ev.append((F(16) + 0.18 * k * 3 + 0.1, 'quique', -22))
    for i, _ in LEG:
        ev.append((FR[i][1], 'whoosh', -26))
    x = SN.trilha(ev, DUR, ambientes=['estadio'], db_ambiente=-28, musica=-26)
    return SN.salvar_wav(x, os.path.join(OUT, 'som.wav'))


def mixar():
    import soundfile as sf
    v, sr = sf.read(os.path.join(HERE, 'voz_pulga.wav')); v = v.astype(np.float32)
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
    final = os.path.join(OUT, 'ze_pulga.mp4')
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
