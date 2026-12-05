"""E se você pulasse na Lua e em Plutão? Short 9:16 no motor v12.1 (formato: escadinha + comparação).
Uso: python3 cenas/ze_planetas.py SAIDA [still t...]"""
import os, sys, math, json, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'motor'))
import numpy as np
import engine as E
from engine import Camera, Part, T, S, Ry, Rx, Rz, chain, plane
import objetos as OB
import modelos_fog as MF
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
OUT = sys.argv[1] if len(sys.argv) > 1 else 'saida_planetas'
os.makedirs(OUT, exist_ok=True)
FR = json.load(open(os.path.join(HERE, 'frases_planetas.json')))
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

# ------------------------------------------------------------------ pulos: (t0, subida, flutua, descida, altura)
JUMPS = {
    'terra': (F(1) + 0.9, 0.32, 0.0, 0.32, 0.5),
    'marte': (F(2) + 0.5, 0.85, 0.0, 0.85, 1.3),
    'lua': (9.0, 2.0, 0.0, 4.4, 3.0),
    'lua2': (15.9, 1.0, 0.0, 2.0, 1.2),
    'plutao': (25.0, 2.8, 1.1, 4.7, 8.0),
    'terra2': (F(20) + 0.5, 0.32, 0.0, 0.32, 0.5),
}
ENV_ESP = dict(sky_top=(2, 3, 12), sky_bot=(10, 14, 34), amb=0.5, dif=0.8, clouds=False, shadow_k=0.4, ao=0.3,
               sol=tuple(np.array([0.55, 0.55, 0.62]) / np.linalg.norm([0.55, 0.55, 0.62])), sombra_alcance=120)
ENV_MARTE = dict(sky_top=(150, 92, 70), sky_bot=(236, 168, 124), amb=0.62, dif=0.5, clouds=False, shadow_k=0.34,
                 sol=tuple(np.array([-0.45, 1.0, 0.55]) / np.linalg.norm([-0.45, 1.0, 0.55])))
ENVS = {'terra': LZ.horario('tarde'), 'marte': ENV_MARTE, 'lua': ENV_ESP, 'plutao': ENV_ESP, 'barras': LZ.horario('meio_dia')}


def jy(k, t):
    t0, r, h, f, H = JUMPS[k]
    u = t - t0
    if u <= 0:
        return 0.0
    if u < r:
        return H * (1 - (1 - u / r) ** 2)
    if u < r + h:
        return H + 0.18 * math.sin((u - r) * 2.2)
    v = (u - r - h) / f
    return max(0.0, H * (1 - v * v)) if v < 1 else 0.0


def crouch(k, t):
    t0 = JUMPS[k][0]; tl = t0 + JUMPS[k][1] + JUMPS[k][2] + JUMPS[k][3]
    if t0 - 0.45 <= t < t0:
        return ease((t - (t0 - 0.45)) / 0.45)
    if tl <= t < tl + 0.3:
        return 1 - ease((t - tl) / 0.3)
    return 0.0


def pose_pulo(k, t, falar=True):
    t0, r, h, f, H = JUMPS[k]
    c = crouch(k, t); y = jy(k, t)
    if c > 0 and y == 0:
        p = dict(kneeL=1.1 * c, kneeR=1.1 * c, legL=0.55 * c, legR=0.55 * c, armL=-0.4 * c, armR=-0.4 * c, expr='feliz', lean=0.15 * c)
    elif y > 0:
        subindo = (t - t0) < r
        u = t - t0
        if subindo:
            p = dict(armL=2.8, armR=2.8, sideL=-0.45, sideR=-0.45, kneeL=0.3, kneeR=0.3, expr='surpreso')
        else:
            w = 0.5 * math.sin(u * 2.5)
            p = dict(armL=1.6 + w, armR=1.6 - w, sideL=-0.9, sideR=-0.9, elbowL=0.3, elbowR=0.3, kneeL=0.5, kneeR=0.35, legL=0.2 * w, legR=-0.2 * w,
                     expr='feliz', head_roll=0.1 * w)
    else:
        p = dict(expr='feliz', armL=0.1, armR=0.1)
    if falar:
        p['boca'] = boca_fala(PAL, t)
    return p, y - 0.14 * c


# ------------------------------------------------------------------ cenário
_oc = {}
def obj(nome, *a, **k):
    key = (nome, a, tuple(sorted(k.items())))
    if key not in _oc:
        _oc[key] = getattr(OB, nome)(*a, **k)
    return _oc[key]


rng = np.random.default_rng(11)
ROCHAS = [(float(rng.uniform(-22, 22)), float(rng.uniform(-30, -6)), int(rng.integers(1, 9)), float(rng.uniform(0.6, 1.8))) for _ in range(14)]
ROCHAS = [(x, z, s, a) for x, z, s, a in ROCHAS if abs(x) > 3.0]
ARVS = [(-5.0, -4.0, 2), (6.5, -6.0, 1), (-10, -9, 3), (11, -3, 4)]


def chao_cor(cor):
    return [Part(plane(900, 300, cor), T(0, 0, -60), layer=-1, shadow=False)]


def mundo(k, cam):
    if k == 'terra':
        ps = chao_cor('#6FA55A')
        for x, z, s in ARVS:
            ps += obj('ipe', s, '#F5C518').partes(x, 0, z, yaw=s)
        return ps
    if k == 'marte':
        ps = chao_cor('#B5532F')
        for x, z, s, a in ROCHAS:
            ps += obj('pedra', s, a).partes(x, 0, z, yaw=s)
        return ps
    if k == 'lua':
        return MF.estrelas(cam.pos) + MF.terra((-60, 50, -230), 22) + MF.chao_lua().partes()
    if k == 'plutao':
        ps = MF.estrelas(cam.pos) + MF.lua((-34, 22, -120), 16) + chao_cor('#D9CEC6')
        for x, z, s, a in ROCHAS:
            ps += obj('pedra', s, a * 1.2).partes(x, 0, z, yaw=s)
        return ps
    return chao_cor('#8EA0B5')


RX = 1.35
def regua(rh, cor1='#F2C230', cor2='#2A2A30'):
    ps = []
    for i in range(int(rh)):
        ps += [Part(E.box(0.14, 1.0, 0.14, cor1 if i % 2 == 0 else cor2), T(RX, i + 0.5, 0.0), shadow=False)]
    return ps


def texto(txt, pos, al, cam, t, t0, dur=1.6, cor='#F2C230', lado='#B8860B'):
    if not (t0 <= t < t0 + dur):
        return []
    uu = min(1.0, (t - t0) / 0.3); esc = ease(uu) * (1 + 0.25 * math.sin(math.pi * uu) * (1 - uu))
    yaw = math.atan2(cam.pos[0] - pos[0], cam.pos[2] - pos[2])
    pos = (pos[0] - 0.31 * al * len(txt) * math.cos(yaw), pos[1], pos[2] + 0.31 * al * len(txt) * math.sin(yaw))
    return TX.texto3d(txt, altura=al, cor=cor, lado=lado).partes(*pos, yaw=yaw, escala=max(esc, 0.01))


def tdir(txt, y, al, cam, t, t0, dur):
    w = 0.31 * al * len(txt)
    return texto(txt, (RX + 0.8 + w / 2, y, 0.0), al, cam, t, t0, dur=dur)


def marcador(H, t, t0):
    if t < t0:
        return []
    return [Part(E.box(0.9, 0.06, 0.06, '#FF4D4D'), T(RX - 0.4, H, 0.0), unlit=True, shadow=False)]


def ze_mundo(k, t, tj=None, x=0.0, z=0.0, pose_extra=None):
    tt = t if tj is None else tj
    p, y = pose_pulo(k, tt)
    if pose_extra:
        p.update(pose_extra)
    return ze(x, max(y, 0.0) if y > 0 else y, z, 0.35, p, t=t, shadow_y=0.0)


# ------------------------------------------------------------------ cenas (segmentos)
SEG = [  # (inicio, fim, mundo)
    (0.0, 1.2, 'lua'), (1.2, F(1), 'plutao'), (F(1), F(2), 'terra'), (F(2), F(4), 'marte'), (F(4), F(10), 'lua'),
    (F(10), F(16), 'plutao'), (F(16), F(20), 'barras'), (F(20), F(21), 'terra'), (F(21), 999, 'lua')]


def segmento(t):
    for a, b, k in SEG:
        if a <= t < b:
            return a, b, k
    return SEG[-1]


BARRAS = [('TERRA', 0.5, '#4CAF50', -1.95), ('MARTE', 1.3, '#D9573A', -0.65), ('LUA', 3.0, '#B9B5AC', 0.65), ('PLUTÃO', 8.0, '#9CC7E8', 1.95)]


def barras(t, cam):
    ps = chao_cor('#8EA0B5')
    topo = [0, 0, 0, 0]
    for i, (nome, H, cor, x) in enumerate(BARRAS):
        a = F(16 + i)
        h = H * ease((t - a) / 0.35) if t >= a else 0.0
        topo[i] = h
        if h > 0.02:
            ps.append(Part(E.box(1.0, h, 1.0, cor), T(x, h / 2, 0.0), shadow=True))
        ps += texto(nome, (x - 0.1, 0.0, 0.8), 0.32, cam, t, a, dur=4.0, cor='#FFFFFF', lado='#555555') if False else []
    return ps, topo


def ze_barras(t, topo):
    # Zé pula de barra em barra
    xs = [b[3] for b in BARRAS]; hs = [b[1] for b in BARRAS]
    idx = 0
    for i in range(4):
        if t >= F(16 + i) - 0.15:
            idx = i
    t0 = F(16 + idx) - 0.15
    x1, h1 = xs[idx], hs[idx] * min(1.0, max(0.0, ease((t - F(16 + idx)) / 0.35))) if t >= F(16 + idx) else (xs[idx - 1] if idx else xs[0], hs[idx - 1] if idx else 0)
    if idx == 0:
        x, y = xs[0], hs[0] * ease((t - F(16)) / 0.35) if t >= F(16) else 0.0
        p = dict(expr='feliz', armL=0.1, armR=0.1)
    else:
        u = min(1.0, (t - t0) / 0.4)
        xp, hp = xs[idx - 1], hs[idx - 1]
        hn = hs[idx] * ease((t - F(16 + idx)) / 0.35) if t >= F(16 + idx) else 0.0
        x = float(lerp(xp, xs[idx], ease(u)))
        y = float(lerp(hp, max(hn, hp), ease(u))) + 1.2 * 4 * u * (1 - u)
        p = dict(expr='feliz', armL=2.7 if u < 1 else 0.1, armR=2.7 if u < 1 else 0.1, sideL=-0.45, sideR=-0.45) if u < 1 else dict(expr='feliz', armR=2.7, sideR=-0.4)
    p['boca'] = boca_fala(PAL, t)
    return ze(x, y, 0.2, 0.0, p, t=t, shadow_y=y)


def partes(t, cam):
    a, b, k = segmento(t)
    ps = mundo(k, cam)
    if k == 'barras':
        bp, topo = barras(t, cam)
        ps = bp
        ps += ze_barras(t, topo)
        for i, (nome, H, cor, x) in enumerate(BARRAS):
            a_ = F(16 + i)
            ps += texto(f'{H:g} M'.replace('.', ',') if H != 0.5 else '0,5 M', (x, H + 0.5, 0.7), 0.55, cam, t, a_ + 0.3, dur=(F(20) - a_ - 0.3))
        return ps
    if k == 'lua' and t < 1.2:
        ps += ze_mundo('lua', t, tj=10.4 + t * 0.4)
        return ps
    if k == 'plutao' and t < F(1):
        ps += ze_mundo('plutao', t, tj=27.0 + (t - 1.2) * 0.3)
        return ps
    if k == 'terra':
        key = 'terra' if t < F(20) else 'terra2'
        if t >= F(20):
            ps += regua(2)
            if t >= JUMPS['terra2'][0] + 0.6:
                p = AC.ACOES['cansado'](t); p['boca'] = boca_fala(PAL, t)
                ps += ze(0.0, 0, 0, 0.35, p, t=t)
            else:
                ps += ze_mundo('terra2', t)
            return ps
        ps += regua(2) + ze_mundo('terra', t)
        ps += marcador(0.5, t, JUMPS['terra'][0] + 0.32)
        ps += tdir('0,5 M', 0.7, 0.28, cam, t, JUMPS['terra'][0] + 0.35, 1.4)
        ps += PT.poeira((0, 0.1, 0), t, t0=JUMPS['terra'][0] + 0.64, n=6, raio=0.5)
        return ps
    if k == 'marte':
        ps += regua(3) + ze_mundo('marte', t)
        pk = JUMPS['marte'][0] + 0.85
        ps += marcador(1.3, t, pk)
        ps += tdir('1,3 M', 1.5, 0.34, cam, t, pk + 0.05, 2.8)
        ps += PT.poeira((0, 0.1, 0), t, t0=JUMPS['marte'][0] + 1.7, n=8, raio=0.8, cor='#D08060')
        return ps
    if k == 'lua':
        pre = F(4)
        if t < JUMPS['lua'][0] - 0.45:
            p = AC.ACOES['apontar'](t) if 'apontar' in AC.ACOES else dict(expr='feliz')
            p = dict(p); p['boca'] = boca_fala(PAL, t)
            ps += ze(0.0, 0, 0, 0.35, p, t=t)
            return ps + regua(5)
        key = 'lua2' if t >= JUMPS['lua2'][0] - 0.5 else 'lua'
        ps += regua(5) + ze_mundo(key, t)
        pk = JUMPS['lua'][0] + 2.0
        ps += marcador(3.0, t, pk)
        ps += tdir('3 M', 3.2, 0.5, cam, t, F(5) + 0.4, 6.0)
        ps += PT.poeira((0, 0.1, 0), t, t0=JUMPS['lua'][0] + 6.4, n=10, raio=1.0, cor='#CFCAC0', dur=2.4)
        return ps
    if k == 'plutao':
        ps += regua(9)
        if t < JUMPS['plutao'][0] - 0.5:
            p = AC.ACOES['pensar'](t) if 'pensar' in AC.ACOES else dict(expr='arrogante')
            p = dict(p); p['boca'] = boca_fala(PAL, t)
            ps += ze(0.0, 0, 0, 0.35, p, t=t)
        else:
            ps += ze_mundo('plutao', t)
        if t >= F(13):
            u = min(1.0, (t - F(13)) / 0.35); esc = ease(u) * (1 + 0.15 * math.sin(math.pi * u) * (1 - u))
            ps += obj('predio', 2, '#E8D8B8', 3.0).partes(M=chain(T(-2.3, 0, -3.8), S(max(esc, 0.01))))
        pk = JUMPS['plutao'][0] + 2.8
        ps += marcador(8.0, t, pk)
        ps += tdir('8 M', 8.3, 0.8, cam, t, F(12) + 0.2, 7.0)
        ps += PT.poeira((0, 0.1, 0), t, t0=JUMPS['plutao'][0] + 8.6, n=12, raio=1.2, cor='#E5DCD4', dur=2.6)
        return ps
    if k == 'lua':
        return ps
    return ps


# ------------------------------------------------------------------ câmera
CAMP = {'terra': (4.2, 3.0), 'marte': (4.6, 1.9), 'lua': (5.2, 1.6), 'plutao': (5.6, 0.8)}
STYLES = [(0.0, 1.0, 1.0), (-2.6, 0.9, 1.0), (2.8, 0.9, 1.0), (0.4, 0.8, 0.5), (-1.2, 1.15, 1.0)]


def zy_atual(k, t, a):
    if k == 'terra':
        return jy('terra' if t < F(20) else 'terra2', t)
    if k == 'marte':
        return jy('marte', t)
    if k == 'lua':
        return max(jy('lua', t), jy('lua2', t))
    if k == 'plutao':
        return jy('plutao', t)
    return 0.0


def camera(t):
    a, b, k = segmento(t)
    if k == 'barras':
        u = ease((t - a) / (b - a))
        d = 13.0 + 1.5 * u
        return Camera((0.4 * math.sin(u * 2), 3.8, d), (0.0, 3.6, 0.0), fov=52)
    if t < 1.2:
        zy = jy('lua', 10.4 + t * 0.4)
        return Camera((1.0 - 0.3 * t, 1.6 + zy * 0.3, 5.2), (0.3, 1.4 + 0.5 * zy, 0.0), fov=52)
    if t < F(1):
        zy = jy('plutao', 27.0 + (t - 1.2) * 0.3)
        return Camera((1.0, 2.6 + zy * 0.25, 8.5), (0.35, 1.0 + 0.62 * zy, 0.0), fov=52)
    d0, kd = CAMP[k]
    zy = zy_atual(k, t, a)
    idx = int((t - a) / 2.1) % len(STYLES)
    dx, sc, _ = STYLES[idx]
    if k == 'terra' and t >= F(20):
        pass
    ly = 1.0 + 0.55 * zy
    d = (d0 + kd * zy) * sc
    py = ly * (0.5 if idx == 3 else 1.0) + (0.2 if idx != 3 else 0.1)
    p = np.array([0.35 + dx, py, d]); o = np.array([0.35, ly, 0.0])
    for tt in (JUMPS['marte'][0] + 1.7, JUMPS['lua'][0] + 6.4, JUMPS['plutao'][0] + 8.6):
        p = p + CM.tremor(t, tt, 0.06)
    return Camera(tuple(p), tuple(o), fov=52)


# ------------------------------------------------------------------ legendas
AMARELO, BRANCO, TINTA = (242, 194, 48), (255, 255, 255), (20, 20, 24)
LEG = [(0, 'E SE VOCÊ PULASSE NA *LUA* E EM *PLUTÃO?*'), (1, 'NA TERRA, O ZÉ PULA *MEIO METRO*'), (2, 'EM MARTE: *MAIS DE 1 METRO!*'),
       (3, 'MAIS QUE O *DOBRO!*'), (4, 'AGORA, A *LUA*'), (5, '*3 METROS* DE ALTURA!'), (6, '*6 VEZES* MAIS ALTO QUE NA TERRA'),
       (7, 'DESCE *DEVAGARZINHO*: GRAVIDADE FRACA'), (8, 'PARECE *CÂMERA LENTA!*'), (9, 'MAS CALMA, O ZÉ QUER *MAIS*'),
       (10, 'EM *PLUTÃO* TUDO PESA QUASE NADA'), (11, 'O ZÉ SE AGACHA E *PULA!*'), (12, '*8 METROS!*'), (13, 'MAIS ALTO QUE UM *PRÉDIO!*'),
       (14, 'E FICA LÁ *FLUTUANDO*'), (15, 'DESCER: *5 SEGUNDOS*'), (16, 'TERRA: *0,5 M*'), (17, 'MARTE: *1,3 M*'), (18, 'LUA: *3 M*'),
       (19, 'PLUTÃO: *8 M!*'), (20, 'NA TERRA: *MEIO SEGUNDO*'), (21, 'COMENTA: EM QUAL *MUNDO* VOCÊ PULARIA?')]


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
            legenda(im, txt, t - a, y=(260 if i == 21 else 1000), tam=(84 if i in (0, 21) else 64))
    d = ImageDraw.Draw(im)
    if segmento(t)[2] == 'barras':
        for i, (nome, H, cor, x) in enumerate(BARRAS):
            if t >= F(16 + i):
                f = font(34); w = d.textlength(nome, font=f)
                px = 360 + x * 720 / (13.0 * 0.55 * 1.0) * 0.98
                d.text((px - w / 2, 1120), nome, font=f, fill=BRANCO, stroke_width=5, stroke_fill=TINTA)
    return np.asarray(im)


def quadro(t):
    cam = camera(t)
    env = dict(ENVS[segmento(t)[2]])
    img = R.finish(R.render(partes(t, cam), cam, env))
    img = vinheta(bloom(img, limiar=225, forca=0.3), 0.2)
    return overlays(img, t)


# ------------------------------------------------------------------ som
def trilha():
    ev = []
    for k in ('terra', 'marte', 'lua', 'lua2', 'plutao', 'terra2'):
        t0, r, h, f, H = JUMPS[k]
        ev += [(t0, 'boing', -6), (t0 + r + h + f, 'tombo', -8 if H < 2 else -14)]
        ev += [(t0, 'whoosh', -10)]
    for tt in (F(5) + 0.4, F(12) + 0.2, F(13), F(16) + 0.3, F(17) + 0.3, F(18) + 0.3, F(19) + 0.3, F(1) + 1.2 + 0.3):
        ev.append((tt, 'pop', -8))
    ev += [(F(4), 'whoosh', -8), (F(10), 'whoosh', -8), (F(16), 'whoosh', -8), (F(21), 'whoosh', -8), (1.2, 'whoosh', -8), (F(19), 'kaching', -8)]
    for i, _ in LEG:
        ev.append((FR[i][1], 'whoosh', -26))
    x = SN.trilha(ev, DUR, ambientes=[], db_ambiente=-26, musica=-26)
    return SN.salvar_wav(x, os.path.join(OUT, 'som.wav'))


def mixar():
    import soundfile as sf
    import scipy.signal as sg
    v, sr = sf.read(os.path.join(HERE, 'voz_planetas.wav')); v = v.astype(np.float32)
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
    final = os.path.join(OUT, 'ze_planetas.mp4')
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
