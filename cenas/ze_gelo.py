"""E se o campo de futebol virasse GELO? Short 9:16 no motor v12.1.
Uso (de dentro de motor/): python3 ../cenas/ze_gelo.py SAIDA [still t...]"""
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
FR = json.load(open(os.path.join(HERE, 'frases_gelo.json')))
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
GX = FX - 0.9
XEND = FX + 0.9                              # fundo da rede
rng = np.random.default_rng(7)
refl = lambda x, lo, hi: lo + abs(((x - lo) % (2 * (hi - lo))) - (hi - lo)) if False else (lo + (hi - lo) - abs(((x - lo) % (2 * (hi - lo))) - (hi - lo)))

ELENCO = []
for k in range(10):
    ELENCO.append((-36 + 3.4 * k, (6 + 2.4 * k) * (1 if k % 2 else -1), 'flamengo'))
for k in range(10):
    ELENCO.append((min(29.0, 36 - 3.4 * k), (7 + 2.4 * k) * (-1 if k % 2 else 1), 'cruzeiro'))
ZAG, ATK = 5, 10
ELENCO[ZAG] = (-18.0, 5.0, 'flamengo')
ELENCO[ATK] = (2.0, -1.0, 'cruzeiro')
VEL = [(rng.uniform(-6, 6), rng.uniform(-5, 5)) for _ in range(20)]
SPIN = [rng.uniform(-6, 6) for _ in range(20)]
T_ICE = F(2)
T_PISTA = F(8)


def pos_jog(k, t):
    """(x, z, yaw, deslizando)"""
    x0, z0, tm = ELENCO[k]
    yaw0 = math.pi / 2 if tm == 'flamengo' else -math.pi / 2
    if k == ATK:
        ts = F(6)
        if t < ts:
            return x0, z0, yaw0, False
        u = t - ts; x = min(XEND, x0 + 13.0 * ease(u / 0.6) * u if False else x0 + 13.0 * u)
        return min(x, XEND), z0, 0.0 + 0.3 * u, x < XEND
    if k == ZAG:
        ts = F(4)
        if t < ts:
            return x0, z0, yaw0, False
        u = t - ts; sp = min(1.0, u / 0.5)
        x = x0 - 3.0 * u * sp - 0 ; z = refl(z0 + 1.5 * u, 4.0, 30.0)
        return refl(x, -48.0, 48.0), z, yaw0 + 2.5 * u, True
    if t < T_PISTA:
        return x0, z0, yaw0, False
    u = t - T_PISTA; ramp = min(1.0, u / 0.6); uu = u - 0.3 * ramp * (1 - ramp) * 0 
    vx, vz = VEL[k]
    x = refl(x0 + vx * (u - 0.3 * (1 - ramp) * (1 if ramp < 1 else 0)), -48.0, 30.0)
    sg = 1 if z0 > 0 else -1
    z = sg * refl(abs(z0) + sg * vz * u, 4.0, 30.0)
    return x, z, yaw0 + SPIN[k] * u, True


GOL_X0, GOL_Z0 = GX - 2.6, 2.5


def pos_golA(t):                 # goleiro do cruzeiro (acaba dentro do gol)
    ts = F(10)
    if t < ts:
        return GOL_X0, GOL_Z0, -math.pi / 2, False
    u = t - ts; x = GOL_X0 + 7.0 * u
    return min(x, XEND), GOL_Z0, -math.pi / 2 + 4.0 * u, x < XEND


def pos_golB(t):                 # goleiro do outro lado, fica em pé e olha
    return -GX + 2.6, 0.0, math.pi / 2, False


def pose_desl(t, k=0):
    ph = t * 3 + k
    return dict(armL=1.6 + 0.4 * math.sin(ph), armR=1.6 + 0.4 * math.cos(ph), sideL=-0.6, sideR=-0.6, legL=0.5, legR=-0.4, expr='surpreso')


def jogadores(t):
    out = []
    for k, (x0, z0, tm) in enumerate(ELENCO):
        x, z, yaw, des = pos_jog(k, t)
        pose = None
        if des:
            pose = pose_desl(t, k)
        elif t >= T_ICE and not (k == ATK and t >= F(6)):
            pose = dict(expr='surpreso', armL=0.5, armR=0.5, sideL=-0.3, sideR=-0.3)
        if t >= F(20) and not des:
            pose = dict(expr='feliz', armL=2.9, armR=2.9)
        if k == ATK and x >= XEND - 0.01:
            pose = dict(expr='surpreso', armL=0.3, armR=0.3, head_pitch=0.3)
        out += jogador(x, 0.0, z, yaw, tm, pose=pose, t=t, shadow_y=0.04, **({'lod': 0.7} if abs(x) > 6 else {}))
    x, z, yaw, des = pos_golA(t)
    out += jogador(x, 0.0, z, yaw, 'athletico_2', pose=pose_desl(t, 3) if des else (dict(expr='surpreso', armL=0.4, armR=0.4) if t >= T_ICE else None), t=t, shadow_y=0.04, lod=0.8)
    x, z, yaw, des = pos_golB(t)
    out += jogador(x, 0.0, z, yaw, 'athletico_2', pose=dict(expr='surpreso', armL=0.5, armR=0.5) if t >= T_ICE else None, t=t, shadow_y=0.04, lod=0.8)
    return out


def juiz(t):
    if F(0) <= t < F(3):
        ap = F(1) + 0.6 <= t < F(1) + 1.1
        return jogador(-3.0, 0.0, -3.5, 0.3, 'arbitro', pose=dict(armR=2.4 if ap else 0.1, sideR=-0.2, elbowR=1.6 if ap else 0.3), t=t)
    return []


def mat(t):
    k = ease((t - T_ICE) / 0.7)
    if k <= 0:
        return []
    ps = [Part(E.box(106.0, 0.06, 70.0, '#26262B'), chain(T(0, -0.02, 0))),
          Part(E.box(max(0.1, 102.0 * k), 0.06, 66.0, '#6FB8EA'), chain(T(0, 0.0, 0)))]
    for i in range(7):
        zz = -28 + i * 9.3
        ps.append(Part(E.box(max(0.1, 100.0 * k), 0.07, 0.25, '#CFEBFF'), chain(T(0, 0.002, zz))))
    return ps


# ---- bola normal e bola de ouro
def bola_normal(t):
    if t < F(4):
        return bola((-0.5, 0.11, 2.2))
    a, b = F(4), F(9)
    s = min(1.0, (t - a) / (b - a))
    p = np.array([-0.5 + (XEND - 0.4 + 0.5) * s, 0.11, 2.2 + (-3.0 - 2.2) * s])
    return bola(tuple(p), giro=t * 10)


X0 = -8.0
TK = F(13) + 0.1
VZ = 5.5
T_GOL = F(20) + 0.1
VB = (XEND - 0.5 - (X0 + 0.6)) / (T_GOL - TK)


def ze_x(t):
    return min(XEND - 0.2, X0 + VZ * (t - TK))


def ouro_pos(t):
    if t < TK:
        return None
    x = X0 + 0.6 + VB * (t - TK)
    y = 0.35 + 0.9 * max(0.0, 1 - (t - TK) / 0.25) ** 2
    if x > XEND - 0.5:
        return np.array([XEND - 0.5 + 0.3 * (1 - math.exp(-(t - T_GOL) * 3)) * (1 if t > T_GOL else 0), 0.35, 0.0])
    return np.array([x, y, 0.0])


def ouro(p, g=0.0, esc=2.0):
    r = []
    for pt in bola((0, 0, 0), giro=g):
        r.append(Part(pt.mesh, chain(T(*p), S(esc)) @ pt.M, tint=(242, 194, 48, 0.9), glow=0.3))
    return r


def zeu(t):
    """(x, y, z), yaw, pose"""
    def fala(p):
        p['boca'] = boca_fala(PAL, t); return p
    skate = lambda ph: dict(legL=0.45 * math.sin(ph), legR=-0.45 * math.sin(ph), sideL=-0.5, sideR=-0.5, armL=1.0, armR=1.0, expr='feliz')
    if t < F(1):
        return (0.0, 0.0, 3.0), 0.3, fala(dict(armL=1.25, elbowL=2.2, sideL=-0.25, armR=1.25, elbowR=2.2, sideR=-0.25, expr='arrogante'))
    if t < F(12):
        return None
    if t < TK - 0.3:
        p = skate(t * 3); p.update(armR=0.5, elbowR=1.6, maoR='aberta')
        return (ze_x(t), 0.0, 0.0), math.pi / 2, fala(p)
    if t < TK + 0.3:
        k = ease((t - (TK - 0.3)) / 0.3)
        p = dict(legR=-0.9 * k if t < TK else 1.3, expr='feliz', armL=0.8, sideL=0.4)
        return (ze_x(t), 0.0, 0.0), math.pi / 2, fala(p)
    if t < F(21):
        p = skate(t * 2); p.update(head_pitch=-0.2, expr='curioso')
        return (ze_x(t), 0.0, 0.0), math.pi / 2, fala(p)
    p = dict(armL=2.9, armR=2.9, sideL=-0.5, sideR=-0.5, legL=0.5, legR=-0.3, expr='surpreso') if ze_x(t) < XEND - 0.25 else dict(expr='feliz', armL=2.9, armR=2.9, head_pitch=0.2)
    return (ze_x(t), 0.0, 0.0), math.pi / 2, fala(p)


def partes(t, cam):
    ps = list(ES.estadio(mandante='flamengo', visitante='cruzeiro', modo='dia', redes=False))
    festa = (F(7) <= t < F(8)) or t >= F(20)
    ES.animar_torcida(t, 'pulando' if festa else 'parada', 1.0)
    ps += ES.gol_rede(+1) + ES.gol_rede(-1)
    ps += mat(t)
    ps += jogadores(t) + juiz(t) + bola_normal(t)
    o = ouro_pos(t)
    z = zeu(t)
    if z:
        (x, y, zz), yaw, pose = z
        ps += ze(x, y, zz, yaw, pose, t=t)
    if F(12) <= t < TK:
        (x, y, zz), yaw, _ = z
        ps += ouro((x + 0.5, 1.0 + 0.04 * math.sin(t * 14), zz + 0.05), t * 2)
    elif o is not None:
        ps += ouro(o, t * 12, 2.0)
    for tg, txt, pos, al, dur in ((F(2), 'CRAC!', (-15.0, 3.8, 0.0), 1.6, 1.4), (F(12) + 0.6, 'R$ 1.000.000', (ze_x(F(12) + 0.6) + 1.0, 3.0, 0.0), 0.5, 1.4),
                                  (F(20), 'GOL DE OURO!', (GX - 3.0, 3.4, 0.0), 0.38, 3.0)):
        if tg <= t < tg + dur:
            u = min(1.0, (t - tg) / 0.4); esc = ease(u) * (1 + 0.25 * math.sin(math.pi * u) * (1 - u))
            yaw = math.atan2(cam.pos[0] - pos[0], cam.pos[2] - pos[2])
            ps += TX.texto3d(txt, altura=al).partes(*pos, yaw=yaw, escala=max(esc, 0.01))
    return ps


# ================================================================ câmera
def PL(a, b, p0, o0, p1, o1): return (a, b, np.array(p0, float), np.array(o0, float), np.array(p1, float), np.array(o1, float))


def seg(i, fp, fo):                      # plano que segue algo (funções de t)
    return (F(i), F(i + 1), fp, fo)


def ball_n(t): return np.array(bola_normal(t)[0].M[:3, 3]) if False else np.array([-0.5 + (XEND + 0.1) * min(1.0, max(0.0, (t - F(4)) / (F(9) - F(4)))) if t >= F(4) else -0.5, 0.3, 2.2 - 5.2 * min(1.0, max(0.0, (t - F(4)) / (F(9) - F(4)))) if t >= F(4) else 2.2])


def ball_g(t):
    p = ouro_pos(t)
    return p if p is not None else np.array([X0, 1.0, 0.0])


def zpos(t):
    z = zeu(t)
    return np.array([z[0][0], 1.2, z[0][2]]) if z else np.array([X0, 1.2, 0.0])


def atkpos(t):
    x, z, _, _ = pos_jog(ATK, t); return np.array([x, 1.2, z])


def zagpos(t):
    x, z, _, _ = pos_jog(ZAG, t); return np.array([x, 1.2, z])


def golpos(t):
    x, z, _, _ = pos_golA(t); return np.array([x, 1.2, z])


SEGUE = {
    4: (lambda t: zagpos(t) + [6, 0.2, 8], lambda t: zagpos(t)),
    5: (lambda t: ball_n(t) + [-3, 0.9, 6.5], lambda t: ball_n(t) + [0.6, 0.2, 0]),
    6: (lambda t: atkpos(t) + [-6, 0.2, 9], lambda t: atkpos(t) + [1.2, 0, 0]),
    10: (lambda t: golpos(t) + [-9, 1.0, 8], lambda t: golpos(t)),
    12: (lambda t: zpos(t) + [3, 0.4, 7], lambda t: zpos(t) + [1, 0, 0]),
    13: (lambda t: zpos(t) + [3.0, -0.2, 4.2], lambda t: zpos(t)),
    14: (lambda t: ball_g(t) + [-5, 0.9, 5], lambda t: ball_g(t) + [1.5, 0.3, 0]),
    15: (lambda t: ball_g(t) + [-9, 5.0, 12], lambda t: ball_g(t) + [2.0, 0.3, 0]),
    21: (lambda t: zpos(t) + [-6, 0.4, 8], lambda t: zpos(t) + [3, 0, 0]),
}
PLANOS = [
    PL(F(0), F(1), (3.2, 1.6, 9.5), (0.0, 1.2, 3.0), (2.2, 1.6, 8.0), (0.0, 1.2, 3.0)),
    PL(F(1), F(2), (2.5, 1.5, 3.0), (-3.0, 1.5, -3.5), (1.5, 1.5, 2.0), (-3.0, 1.5, -3.5)),
    PL(F(2), F(3), (-26, 7.0, 24), (-14, 2.0, 0.0), (-24, 6.0, 20), (-15, 2.0, 0.0)),
    PL(F(3), F(4), (-10.5, 1.2, 8.0), (-18, 0.8, 3), (-10.5, 2.0, 8.0), (-18, 1.0, 3)),
    PL(F(7), F(8), (GX - 13, 1.8, 9.0), (GX + 0.5, 1.2, -1), (GX - 11, 1.8, 8.0), (GX + 0.5, 1.2, -1)),
    PL(F(8), F(9), (-42, 14.0, 30), (-5, 4.0, 0), (-38, 12.0, 28), (-5, 5.0, 0)),
    PL(F(9), F(10), (-3, 0.8, 12.0), (0, 1.5, -2), (-3, 1.0, 10.0), (0, 2.5, -2)),
    PL(F(11), F(12), (-30, 9.0, 26), (-4, 4.0, 0), (-26, 8.0, 22), (-4, 4.0, 0)),
    PL(F(16), F(17), (GX - 22, 3.0, 11.0), (GX, 1.5, 0), (GX - 18, 2.5, 10.0), (GX, 1.5, 0)),
    PL(F(17), F(18), (GX - 15, 1.5, 8.5), (GX, 1.1, 0), (GX - 14, 1.5, 8.0), (GX, 1.1, 0)),
    PL(F(18), F(19), (GX - 12, 1.3, 7.5), (GX, 1.0, 0), (GX - 11, 1.3, 7.0), (GX, 1.0, 0)),
    PL(F(19), F(20), (GX - 9, 1.2, 6.0), (GX, 0.9, 0), (GX - 8, 1.2, 5.5), (GX, 0.9, 0)),
    PL(F(20), F(21), (GX - 9, 1.8, 7.0), (GX + 0.3, 1.3, 0), (GX - 8, 2.2, 8.0), (GX + 0.3, 1.8, 0)),
    PL(F(22), 999, (GX - 24, 6.0, 20), (GX, 2.0, 0), (GX - 20, 5.0, 17), (GX, 2.0, 0)),
]
TREM = [F(2), F(7) + 1.2, F(11), TK, T_GOL]


def camera(t):
    for i, (fp, fo) in SEGUE.items():
        if F(i) <= t < F(i + 1):
            p, o = np.asarray(fp(t), float), np.asarray(fo(t), float)
            p[1] = max(p[1], 0.6)
            for tt in TREM:
                p = p + CM.tremor(t, tt, 0.07)
            return Camera(tuple(p), tuple(o), fov=52)
    for a, b, p0, o0, p1, o1 in PLANOS:
        if a <= t < b:
            u = ease((t - a) / (b - a)); p, o = lerp(p0, p1, u), lerp(o0, o1, u)
            for tt in TREM:
                p = p + CM.tremor(t, tt, 0.07)
            return Camera(tuple(p), tuple(o), fov=52)
    return Camera((-26, 8.0, 22), (-4, 4.0, 0), fov=52)


# ================================================================ legendas
AMARELO, BRANCO, TINTA = (242, 194, 48), (255, 255, 255), (20, 20, 24)
LEG = [(0, 'E SE O CAMPO VIRASSE *GELO*?'), (1, 'O JUIZ APITA'), (2, '*CRAC!*'), (3, 'O CAMPO *CONGELA*'),
       (4, 'O ZAGUEIRO *ESCORREGA*'), (5, 'A BOLA DESLIZA *SOZINHA*'), (6, 'O ATACANTE VEM *DE LADO*'),
       (7, 'DIRETO PRA *DENTRO* DA REDE!'), (8, 'PISTA DE *PATINAÇÃO*'), (9, '*VINTE* JOGADORES GIRANDO'),
       (10, 'GOLEIRO *DENTRO* DO GOL'), (11, 'MAS *CALMA*...'), (12, 'O ZÉ DE PATINS, BOLA DE *OURO*'),
       (13, 'ELE *CHUTA*!'), (14, 'DESLIZA, DESLIZA, *DESLIZA*'), (15, 'ATRAVESSA O *CAMPO*'),
       (16, 'TODO MUNDO *ESPERA*'), (17, '*1*'), (18, '*2*'), (19, '*3*'), (20, '*GOL* DE OURO!'),
       (21, 'O ZÉ *SEM FREIO* ENTRA NO GOL'), (22, 'COMENTA: QUE *CAMPO* VOCÊ QUERIA?')]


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
            if i in (17, 18, 19):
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
    ev = [(F(1) + 0.6, 'apito', -6), (F(2), 'faisca', -2), (F(2) + 0.05, 'tombo', -3), (F(4) + 0.4, 'boing', -6), (F(5), 'whoosh', -8),
          (F(6), 'whoosh', -4), (F(7) + 1.0, 'tombo', -1), (F(7) + 1.05, 'pop', -4), (F(8), 'whoosh', -8), (F(10) + 0.5, 'whoosh', -6),
          (F(10) + 1.4, 'tombo', -3), (F(11), 'susto', -10), (F(12) + 0.6, 'kaching', -8), (TK, 'chute', -2), (TK + 0.1, 'whoosh', -8),
          (F(17), 'pop', -10), (F(18), 'pop', -10), (F(19), 'pop', -10), (T_GOL, 'tombo', -2), (F(20), 'gol', -6), (F(20) + 0.1, 'kaching', -6),
          (F(21) + 1.0, 'tombo', -2), (F(21) + 0.3, 'whoosh', -8)]
    for k in range(20):
        if k % 4 == 0:
            ev.append((T_PISTA + 0.2 * k % 1.5, 'whoosh', -22))
    for i, _ in LEG:
        ev.append((FR[i][1], 'whoosh', -26))
    x = SN.trilha(ev, DUR, ambientes=['estadio'], db_ambiente=-26, musica=-26)
    return SN.salvar_wav(x, os.path.join(OUT, 'som.wav'))


def mixar():
    import soundfile as sf
    v, sr = sf.read(os.path.join(HERE, 'voz_gelo.wav')); v = v.astype(np.float32)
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
    final = os.path.join(OUT, 'ze_gelo.mp4')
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
