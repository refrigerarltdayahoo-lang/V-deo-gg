"""E se a Terra parasse de girar? Short 9:16 no motor v12.1.
Uso (de dentro do repo): python3 cenas/ze_terra.py SAIDA [still t...]   (motor em ../motor)"""
import os, sys, math, json, subprocess, copy
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'motor'))
import numpy as np
import engine as E
from engine import Camera, Part, T, S, Ry, Rx, Rz, chain, plane
import objetos as OB
import particulas as PT
import texto3d as TX
import luz as LZ
import camera as CM
import acoes as AC
import sons as SN
import audio as A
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
OUT = sys.argv[1] if len(sys.argv) > 1 else 'saida_terra'
os.makedirs(OUT, exist_ok=True)
FR = json.load(open(os.path.join(HERE, 'frases_terra.json')))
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

TS = F(4) + 1.12                       # "parou!"
T_VACA, T_CARRO, T_PRED = F(5) + 0.1, F(6) + 0.1, F(7) + 0.1
T_GRAB, T_SOLTA = F(9) + 0.3, F(10) + 0.25
T_FORM = F(11)                         # formação voando (montagem)
T_TUDO = F(12)
T_NOITE = F(14)
T_VOLTA = F(15)
ZX, PX, PZ = 0.9, 0.5, -0.3                      # Zé e poste
CY0 = 30.0                             # ponto de partida da formação voando


def horario(t):
    if T_NOITE <= t < T_NOITE + 2.7:
        k = ease((t - T_NOITE) / 2.0)
        return LZ.entre('meio_dia', 'noite', k), k
    if T_NOITE + 2.7 <= t < T_VOLTA:
        return LZ.horario('noite'), 1.0
    return LZ.horario('tarde'), 0.0


# ------------------------------------------------------------------ helpers
def rotp(ps, pivot, Mr):
    """gira lista de Parts em torno de um pivô"""
    Mp = chain(T(*pivot), Mr, T(*(-np.asarray(pivot, float))))
    out = []
    for p in ps:
        q = Part(p.mesh, Mp @ p.M, layer=p.layer, shadow=p.shadow, shadow_y=p.shadow_y, unlit=p.unlit, bias=p.bias,
                 glow=p.glow, tint=p.tint, double=p.double, alpha=p.alpha)
        out.append(q)
    return out


_oc = {}
def obj(nome, *a, **k):
    key = (nome, a, tuple(sorted(k.items())))
    if key not in _oc:
        _oc[key] = getattr(OB, nome)(*a, **k)
    return _oc[key]


def voar(t, t0, x0, z0, v=24.0, vy=6.0, g=3.0):
    u = t - t0
    if u < 0:
        return x0, 0.0, z0, 0.0
    x = x0 + v * u + 4.0 * u * u
    y = max(0.0, vy * u - g * u * u) + 0.0
    return x, y, z0, u


def flutuante(ob, h, x, y, z, yaw, a, b=0.0, esc=1.0):
    M = chain(T(x, y + h / 2 * esc, z), Ry(yaw), Rz(a), Rx(b), S(esc), T(0, -h / 2, 0))
    return ob.partes(M=M)


# ------------------------------------------------------------------ cenário
rng = np.random.default_rng(7)
ARV = [(float(rng.uniform(-40, 40)), float(rng.uniform(-30, -9)), int(rng.integers(1, 5))) for _ in range(16)]
ARV += [(-2.6, -2.0, 1), (3.8, -5.5, 2)]
ARV_LONGE = [(float(x), float(rng.uniform(-22, -8)), int(rng.integers(1, 5))) for x in np.arange(CY0 - 30, CY0 + 700, 9.0)]
SEEDS = {1: '#F5C518', 2: '#E85D9A', 3: '#7BC96F', 4: '#F5C518'}


def arvores(cam_x, lista):
    ps = []
    for x, z, s in lista:
        if abs(x - cam_x) < 55:
            ps += obj('ipe', s, SEEDS[s]).partes(x, 0, z, yaw=s)
    return ps


def chao():
    return [Part(plane(900, 300, '#6FA55A'), T(0, 0, -60), layer=-1, shadow=False),
            Part(E.box(900, 0.02, 5.0, '#4A4D52'), T(0, 0.0, -3.0), layer=0, shadow=False)]


def pose_ze_base(t):
    p = dict(expr='feliz', armL=0.1, armR=0.15, elbowR=0.4, sideR=0.25); p['boca'] = boca_fala(PAL, t)
    return p


def mala_parts(x, y, z, yaw=0.0, ang=0.0, pivot=None):
    ps = obj('maleta').partes(M=chain(T(x + 0.42, y + 0.62, z + 0.05), Ry(yaw), Rz(1.5708)))
    return ps


def zefly(t):
    """Zé: devolve (partes, posição) para os trechos de agarrar / voar"""
    pz = np.array([0.0, 0.0, 0.0])
    if t < T_GRAB:
        p = pose_ze_base(t)
        if t >= F(8) - 0.2:
            p = AC.ze_acao('susto', t, F(8) - 0.2); p['boca'] = boca_fala(PAL, t)
        elif t >= TS:
            p = AC.ze_acao('susto', t, TS); p['boca'] = boca_fala(PAL, t)
        ps = ze(ZX, 0, 0, 0.0, p, t=t) + mala_parts(ZX, 0, 0)
        return ps
    if t < T_SOLTA:                               # agarra o poste e vira bandeira
        k = ease((t - T_GRAB) / 0.55)
        p = dict(armL=2.9, armR=2.9, elbowL=0.5, elbowR=0.5, sideL=0.1, sideR=0.1, expr='panico', tremor=0.6)
        p['boca'] = boca_fala(PAL, t)
        ps = ze(ZX, 0.0, 0.1, 0.0, p, t=t) + mala_parts(ZX, 0.0, 0.1)
        ang = 1.25 * k + 0.07 * math.sin(t * 40)
        return rotp(ps, (PX, 1.9, PZ), Rz(ang))
    # solto: voa com o poste
    x, y, z, u = voar(t, T_SOLTA, 0.0, 0.0, v=22.0, vy=5.0, g=2.0)
    p = AC.ze_acao('susto', t, T_SOLTA); p['boca'] = boca_fala(PAL, t)
    ps = ze(ZX, 0.0, 0.0, 0.0, p, t=t) + mala_parts(ZX, 0.0, 0.0)
    ps = rotp(ps, (PX, 1.9, PZ), Rz(1.25))
    ps = rotp(ps, (ZX, 0.9, 0.0), chain(Rz(-1.6 * u), Rx(0.5 * u)))
    return [Part(q.mesh, T(x, y + 0.2, z) @ q.M, layer=q.layer, shadow=q.shadow, unlit=q.unlit, glow=q.glow, tint=q.tint,
                 double=q.double, alpha=q.alpha) for q in ps]


def zefly_voando_ate(t):
    return t >= T_SOLTA


def poste_parts(t):
    if t < T_SOLTA:
        k = 0.0
        if t >= T_GRAB:
            k = 0.03 * math.sin(t * 36) * ease((t - T_GRAB) / 0.5)
        return obj('poste', False, 5.0).partes(M=chain(T(PX, 0, PZ), Rz(k)))
    x, y, z, u = voar(t, T_SOLTA, PX, PZ, v=14.0, vy=3.0, g=1.5)
    return flutuante(obj('poste', False, 5.0), 5.0, x, y, z, 0.0, -0.6 * u, 0.0)


# elementos que voam na tela "tudo que não está preso"
TUDO = [('geladeira', 1.8, -1.5, 0.5), ('sofa', 0.9, 0.5, -1.0), ('cadeira', 0.9, 1.5, 0.2), ('lixeira', 0.9, -0.5, -2.0),
        ('bicicleta', 1.0, 2.2, -1.2), ('moto', 1.0, -2.2, -0.5), ('caixa_papelao', 0.5, 0.0, 0.8), ('melancia', 0.4, 1.0, 1.0)]


def tudo_voando(t):
    ps = []
    for i, (nm, h, x0, z0) in enumerate(TUDO):
        t0 = T_TUDO + 0.12 + 0.17 * i
        x, y, z, u = voar(t, t0, x0 - 4.0, z0, v=20.0 + 2 * (i % 3), vy=4.0 + (i % 3), g=2.5)
        ps += flutuante(obj(nm), h, x, y, z, 0.3 * i, 1.5 * u * (1 if i % 2 else -1), 0.9 * u)
    return ps


def fase_formacao(t):
    """montagem: Zé, vaca, carro e mala voando juntos, árvores passando embaixo"""
    u = t - T_FORM
    cx = CY0 + 26.0 * u; cy = 6.0 + 0.4 * math.sin(u * 3)
    ps = []
    p = AC.ze_acao('susto', t, T_FORM); p['boca'] = boca_fala(PAL, t)
    zp = ze(0, 0, 0, 0.0, p, t=t) + mala_parts(0, 0, 0)
    zp = rotp(zp, (0, 0.9, 0), chain(Rz(-1.0 + 0.3 * math.sin(u * 2)), Rx(0.6 * u)))
    ps += [Part(q.mesh, T(cx, cy, 0.0) @ q.M, layer=q.layer, shadow=q.shadow, unlit=q.unlit, glow=q.glow, tint=q.tint,
                double=q.double, alpha=q.alpha) for q in zp]
    ps += flutuante(obj('vaca', 0.0), 1.4, cx + 2.3, cy + 1.3 + 0.3 * math.sin(u * 4), -1.0, 0.0, 0.5 * math.sin(u * 3) + 0.4, 0.4 * u)
    ps += flutuante(obj('carro', '#D93B3B'), 1.6, cx - 2.5, cy - 1.0 + 0.3 * math.sin(u * 3 + 1), 0.6, 1.57, 0.4 * math.sin(u * 2.5), 0.8 * u)
    ps += obj('poste', False, 5.0).partes(M=chain(T(cx + 0.4, cy + 2.2, 0.0), Rz(-1.2 + u)))
    return ps, (cx, cy)


def partes(t, cam):
    ps = chao()
    emcena = t < T_FORM or t >= T_FORM + (F(12) - F(11))
    ARVS = arvores(cam.pos[0], ARV if True else [])
    ps += ARVS
    if T_FORM <= t < T_TUDO:
        fp, c = fase_formacao(t)
        ps += arvores(c[0], ARV_LONGE) + fp
        return ps
    if t < T_VOLTA or True:
        pass
    # --- elenco principal (campo)
    # vaca
    x, y, z, u = voar(t, T_VACA, -2.4, -1.2, v=17.0, vy=7.0, g=3.0)
    if u < 4.5:
        ps += flutuante(obj('vaca', 0.0), 1.4, x, y, z, 1.57 if u == 0 else 1.57 - 0.0, 3.2 * u if u else 0.0, 0.0)
    x, y, z, u = voar(t, T_CARRO, 3.6, -3.0, v=19.0, vy=5.0, g=2.0)
    if u < 4.5:
        ps += flutuante(obj('carro', '#D93B3B'), 1.6, x, y, z, 0.0, 0.9 * u, 1.5 * u)
    x, y, z, u = voar(t, T_PRED, -9.0, -14.0, v=11.0, vy=3.0, g=1.0)
    if u < 6:
        ps += flutuante(obj('predio', 3, '#E8D8B8', 6.0), 9.0, x, y, z, 0.0, 0.25 * u, 0.15 * u)
    if t < T_TUDO or t >= T_VOLTA:
        pass
    if t < T_FORM:
        ps += zefly(t) + poste_parts(t)
        if TS <= t < TS + 1.8:
            ps += PT.poeira((ZX, 0.1, 0.3), t, t0=TS, n=8, raio=0.9)
    if T_TUDO <= t < F(13):
        ps += tudo_voando(t)
    # volta ao normal: cenário calmo no fim
    if t >= T_VOLTA:
        p = AC.ze_acao('joinha', t, T_VOLTA) if t < F(16) else AC.ze_acao('apontar', t, F(16))
        p['boca'] = boca_fala(PAL, t)
        ps += ze(ZX, 0, 0, 0.0, p, t=t) + mala_parts(ZX, 0, 0)
        ps += obj('poste', False, 5.0).partes(PX, 0, PZ)
        ps += flutuante(obj('vaca', 0.0), 1.4, -2.4, 0, -1.2, 1.57, 0.0)
        ps += flutuante(obj('carro', '#D93B3B'), 1.6, 3.6, 0, -3.0, 0.0, 0.0)
        ps += obj('predio', 3, '#E8D8B8', 6.0).partes(-9.0, 0, -14.0)
    elif t < TS:
        ps += flutuante(obj('vaca', 0.0), 1.4, -2.4, 0, -1.2, 1.57, 0.0)
        ps += flutuante(obj('carro', '#D93B3B'), 1.6, 3.6, 0, -3.0, 0.0, 0.0)
        ps += obj('predio', 3, '#E8D8B8', 6.0).partes(-9.0, 0, -14.0)
    # textos 3D
    for tg, txt, pos, al, dur in ((F(1) + 0.25, '1.600 km/h', (0.9, 3.6, -1.0), 0.5, 2.8),
                                  (F(4) + 0.05, '3', (ZX, 2.8, 0.0), 0.8, 0.4), (F(4) + 0.42, '2', (ZX, 2.8, 0.0), 0.8, 0.4),
                                  (F(4) + 0.78, '1', (ZX, 2.8, 0.0), 0.8, 0.36), (TS, 'PAROU!', (ZX, 2.9, 0.0), 0.5, 1.3)):
        if tg <= t < tg + dur:
            uu = min(1.0, (t - tg) / 0.25); esc = ease(uu) * (1 + 0.25 * math.sin(math.pi * uu) * (1 - uu))
            yaw = math.atan2(cam.pos[0] - pos[0], cam.pos[2] - pos[2])
            pos = (pos[0] - 0.31 * al * len(txt) * math.cos(yaw), pos[1], pos[2] + 0.31 * al * len(txt) * math.sin(yaw))
            ps += TX.texto3d(txt, altura=al).partes(*pos, yaw=yaw, escala=max(esc, 0.01))
    if F(14) <= t < F(15):
        pass
    return ps


# ------------------------------------------------------------------ câmera
def PL(a, b, p0, o0, p1, o1): return (a, b, np.array(p0, float), np.array(o0, float), np.array(p1, float), np.array(o1, float))


PLANOS = [
    PL(F(0), F(1), (0.9, 1.7, 7.0), (0.7, 1.4, 0.0), (0.9, 1.6, 5.6), (0.7, 1.4, 0.0)),
    PL(F(1), F(2), (-5.5, 1.9, 6.0), (0.5, 1.8, -1.0), (-3.5, 1.9, 5.5), (0.5, 1.8, -1.0)),
    PL(F(2), F(3), (7.0, 1.0, 3.0), (3.6, 1.1, -3.0), (5.5, 1.0, 2.0), (3.6, 1.1, -3.0)),
    PL(F(3), F(4), (2.4, 1.3, 3.4), (0.9, 1.1, 0.0), (2.0, 1.3, 2.8), (0.9, 1.1, 0.0)),
    PL(F(4), F(5), (0.9, 2.2, 8.0), (0.9, 1.8, 0.0), (0.9, 2.0, 7.5), (0.9, 1.8, 0.0)),
    PL(F(5), F(6), (-1.5, 1.3, 5.5), (2.5, 2.0, -1.0), (-0.5, 1.4, 5.0), (5.0, 2.8, -1.0)),
    PL(F(6), F(7), (2.5, 1.4, 5.5), (3.6, 1.4, -3.0), (5.0, 1.6, 5.0), (9.0, 2.2, -3.0)),
    PL(F(7), F(8), (-3.0, 3.5, 12.0), (-4.5, 4.5, -14.0), (-1.0, 3.5, 12.0), (-1.5, 5.5, -14.0)),
    PL(F(8), F(9), (2.2, 1.5, 3.8), (0.9, 1.4, 0.0), (2.0, 1.5, 3.3), (0.9, 1.5, 0.0)),
    PL(F(9), F(10), (3.4, 1.8, 5.0), (1.3, 1.9, 0.0), (3.0, 1.9, 4.6), (1.4, 1.9, 0.0)),
    PL(F(10), F(11), (3.4, 2.0, 5.0), (1.6, 2.0, 0.0), (3.8, 2.0, 5.5), (4.5, 2.4, 0.0)),
    PL(F(11), F(12), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0)),     # tratado à parte (segue a formação)
    PL(F(12), F(13), (-8.0, 2.4, 10.0), (4.0, 2.4, -1.0), (-7.0, 2.4, 9.0), (6.0, 2.8, -1.0)),
    PL(F(13), F(14), (-3.0, 1.6, 8.0), (-2.6, 2.2, -2.0), (-2.0, 1.6, 7.0), (-2.6, 2.4, -2.0)),
    PL(F(14), F(15), (-6.0, 3.0, 14.0), (3.0, 5.0, -4.0), (-4.0, 3.0, 12.0), (3.0, 6.0, -4.0)),
    PL(F(15), F(16), (2.4, 1.5, 4.0), (0.9, 1.2, 0.0), (2.0, 1.5, 3.4), (0.9, 1.2, 0.0)),
    PL(F(16), 999, (2.0, 1.5, 4.5), (0.9, 1.2, 0.0), (1.6, 1.5, 3.8), (0.9, 1.2, 0.0)),
]
TREM = [(TS, 0.14), (T_VACA, 0.06), (T_CARRO, 0.06), (T_PRED, 0.08), (T_SOLTA, 0.08)]


def camera(t):
    if F(11) <= t < F(12):
        u = t - T_FORM; cx = CY0 + 26.0 * u; cy = 6.0
        ang = 0.5 + 0.25 * (t - F(11))
        p = np.array([cx + 0.0, cy - 0.3, 12.5]); o = np.array([cx, cy + 0.4, 0.0])
        return Camera(tuple(p), tuple(o), fov=56)
    for a, b, p0, o0, p1, o1 in PLANOS:
        if a <= t < b:
            u = ease((t - a) / (b - a)); p, o = lerp(p0, p1, u), lerp(o0, o1, u)
            for tt, f in TREM:
                p = p + CM.tremor(t, tt, f)
            return Camera(tuple(p), tuple(o), fov=52)
    return Camera((2.0, 1.5, 4.0), (0.9, 1.2, 0.0), fov=52)


# ------------------------------------------------------------------ legendas
AMARELO, BRANCO, TINTA = (242, 194, 48), (255, 255, 255), (20, 20, 24)
LEG = [(0, 'E SE A *TERRA* PARASSE DE GIRAR?'), (1, 'ELA GIRA A *1.600 KM/H* NO EQUADOR'), (2, 'VOCÊ NEM SENTE'),
       (3, 'O ZÉ E A MALA DE *R$ 1 MILHÃO*'), (4, 'TRÊS, DOIS, UM... *PAROU!*'), (5, 'A *VACA* DECOLA!'),
       (6, 'O *CARRO* SAI VOANDO!'), (7, 'ATÉ O *PRÉDIO* VAI JUNTO!'), (8, 'MAS CALMA, *FICA PIOR*'),
       (9, 'O ZÉ AGARRA NO *POSTE*'), (10, 'O POSTE *NÃO AGUENTA!*'), (11, 'O ZÉ *VOA* COM A MALA'),
       (12, 'TUDO QUE NÃO ESTÁ *PRESO* VAI PRA FRENTE'), (13, 'SÓ AS *ÁRVORES* FICAM: TÊM RAIZ'),
       (14, 'O DIA DURARIA *6 MESES*'), (15, 'AINDA BEM QUE ELA *NÃO PARA*'), (16, 'COMENTA: O QUE VOCÊ QUERIA VER *VOANDO*?')]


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
        am = (ln.count('*') % 2 == 1) != am if False else am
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
            legenda(im, txt, t - a, y=(270 if i in (0, 16) else 960), tam=(84 if i in (0, 16) else 64))
    return np.asarray(im)


def quadro(t):
    cam = camera(t)
    env, k = horario(t)
    if k > 0.3 or (T_NOITE <= t < T_VOLTA):
        env = dict(env, luzes=[LZ.poste((1.4, 0, 0.0), alt=5.0)] if False else [])
    img = R.finish(R.render(partes(t, cam), cam, env))
    img = vinheta(bloom(img, limiar=225, forca=0.3), 0.2)
    return overlays(img, t)


# ------------------------------------------------------------------ som
def trilha():
    ev = [(F(1) + 0.25, 'pop', -8), (F(4) + 0.05, 'pop', -10), (F(4) + 0.42, 'pop', -10), (F(4) + 0.78, 'pop', -10),
          (TS, 'tombo', -2), (TS + 0.05, 'susto', -10), (T_VACA, 'whoosh', -6), (T_VACA + 0.1, 'boing', -8),
          (T_CARRO, 'whoosh', -6), (T_PRED, 'whoosh', -4), (T_PRED + 0.05, 'tombo', -4), (T_GRAB, 'kaching', -10),
          (T_SOLTA, 'tombo', -4), (T_SOLTA + 0.05, 'whoosh', -4), (T_FORM, 'whoosh', -6), (T_FORM + 1.0, 'boing', -10),
          (T_TUDO, 'whoosh', -6), (F(13), 'pop', -10), (F(15), 'pop', -8), (F(15) + 0.2, 'kaching', -10)]
    ev += [(T_TUDO + 0.12 + 0.17 * i, 'whoosh', -14) for i in range(8)]
    for i, _ in LEG:
        ev.append((FR[i][1], 'whoosh', -26))
    x = SN.trilha(ev, DUR, ambientes=[], db_ambiente=-26, musica=-26)
    return SN.salvar_wav(x, os.path.join(OUT, 'som.wav'))


def mixar():
    import soundfile as sf
    import scipy.signal as sg
    v, sr = sf.read(os.path.join(HERE, 'voz_terra.wav')); v = v.astype(np.float32)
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


# ------------------------------------------------------------------ render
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
    trilha()
    for p in ps:
        assert p.wait() == 0
    lst = os.path.join(tmp, 'lista.txt')
    open(lst, 'w').write(''.join(f"file '{os.path.abspath(os.path.join(tmp, f'p{i}.mp4'))}'\n" for i in range(N)))
    sem = os.path.join(tmp, 'video.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', sem], check=True)
    mx = mixar()
    final = os.path.join(OUT, 'ze_terra.mp4')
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
