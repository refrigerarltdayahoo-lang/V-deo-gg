"""E se o Sol sumisse de repente? Short 9:16 no motor v12.1.
Uso (de dentro de motor/): python3 ../cenas/ze_sol.py SAIDA [still t...]"""
import os, sys, math, json, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'motor'))
import numpy as np
import engine as E
from engine import Camera, Part, T, S, Ry, Rx, chain
import estadio as ES
from estadio import FX, FZ
import objetos as OB
import modelos_fog as MF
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
OUT = sys.argv[1] if len(sys.argv) > 1 else 'saida_sol'
os.makedirs(OUT, exist_ok=True)
FR = json.load(open(os.path.join(HERE, 'frases.json')))
VOZ = os.environ.get('VOZ_WAV', os.path.join(HERE, 'voz.wav'))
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

# marcos
T_POF, T_ESC, T_VOLTA = F(1) + 0.05, F(5), F(20)
ZP = (0.0, 0.0, 1.5)
T_FUGA = F(16) + 0.25


def cena(t):
    if F(9) <= t < F(12):
        return 'luz'
    if F(15) <= t < F(19):
        return 'orbita'
    return 'campo'


def escuro(t):
    return (T_ESC <= t < T_VOLTA) and cena(t) == 'campo'


# ================================================================ ambiente
def env(t):
    c = cena(t)
    if c in ('luz', 'orbita'):
        e = LZ.horario('noite'); e['sky_top'] = (1, 2, 8); e['sky_bot'] = (3, 4, 14); e['amb'] = 0.62; e['dif'] = 0.5
        e['sol'] = (0.0, 0.3, 1.0); e['clouds'] = False; e['tint'] = (255, 255, 255, 0.0)
        return e
    if t < T_ESC or t >= T_VOLTA:
        e = LZ.horario('tarde')
        if t >= T_VOLTA:
            k = ease((t - T_VOLTA) / 0.3); e['amb'] = 0.62 + 0.0 * k
        return e
    e = LZ.horario('noite'); e['sky_top'] = (2, 3, 12); e['sky_bot'] = (6, 8, 24); e['amb'] = 0.34; e['dif'] = 0.12; e['clouds'] = False
    fr = ease((t - F(12)) / 1.5)
    e['tint'] = (90, 130, 255, 0.14 + 0.16 * fr)
    luzes = [LZ.luz((ZP[0] + 1.5, 5.0, ZP[2] + 4.0), '#DCE6FF', 0.7, 14.0)]
    if t >= F(13):
        luzes.append(LZ.luz((ZP[0] + 0.5, 1.3, ZP[2] + 0.7), '#FFF4C8', 0.9, 7.0))
    e['luzes'] = luzes; e['luz_forca'] = 1.0
    return e


# ================================================================ Zé
def ze_pose(t):
    p = {}
    if t < F(2):
        p = dict(armL=1.25, elbowL=2.2, sideL=-0.25, armR=1.25, elbowR=2.2, sideR=-0.25, expr='arrogante')
    elif t < F(3):
        p = dict(AC.ACOES['susto'](t))
    elif t < F(4):
        p = dict(AC.ACOES['nao_sei'](t))
    elif t < T_ESC:
        p = dict(armL=0.2, armR=0.2, expr='curioso', head_pitch=-0.5)
    elif t < F(8):
        p = dict(AC.ACOES['susto'](t))
    elif t < F(9):
        p = dict(AC.ACOES['pensar'](t))
    elif t < F(13):
        s = math.sin(t * 40) * 0.05
        p = dict(armL=1.25, elbowL=2.2, sideL=-0.25, armR=1.25, elbowR=2.2, sideR=-0.25, expr='neutro', head_roll=s, lean=0.1, kneeL=0.2, kneeR=0.2)
    elif t < F(14):
        p = dict(armR=1.9, sideR=-0.15, elbowR=1.0, armL=1.25, elbowL=2.2, sideL=-0.25, expr='neutro', lean=0.08, head_roll=math.sin(t * 40) * 0.05)
    elif t < F(15):
        p = dict(AC.ACOES['susto'](t)); p['expr'] = 'panico'
    elif t < F(19):
        p = {}
    elif t < F(20):
        p = dict(AC.ACOES['pensar'](t))
    elif t < F(22):
        p = dict(AC.ACOES['comemorar'](t))
    else:
        p = dict(AC.ACOES['joinha'](t))
    p['boca'] = boca_fala(PAL, t)
    return p


def sol_pos(cam_pos, cam_target):
    f = np.asarray(cam_target, float) - np.asarray(cam_pos, float); f[1] = 0; f /= np.linalg.norm(f)
    return np.asarray(cam_pos, float) + f * 90 + np.array([0, 50.0, 0])


def sol_parts(pos, k=1.0, r=7.0):
    return [Part(E.icosphere(r * k, 3, '#FFD43B'), chain(T(*pos)), unlit=True, shadow=False, glow=0.5)]


def puff(pos, u, n=16, r0=1.0, vel=18.0, cor='#FFE066', tam=0.9):
    ps = []
    for k in range(n):
        a = k / n * 2 * math.pi; b = (k % 3) * 0.7
        d = np.array([math.cos(a) * math.cos(b), math.sin(b) * 0.9, math.sin(a) * math.cos(b)])
        ps.append(Part(E.icosphere(tam * (1 - u) + 0.05, 1, cor), chain(T(*(np.asarray(pos) + d * (r0 + vel * u)))), unlit=True, shadow=False))
    return ps


# ================================================================ planos
def PL(a, b, p0, o0, p1, o1): return (a, b, np.array(p0, float), np.array(o0, float), np.array(p1, float), np.array(o1, float))


PL_CAMPO = [
    PL(F(0), F(2) + 0.6, (0.3, 1.1, 9.5), (0.0, 3.4, 1.5), (0.1, 1.2, 8.3), (0.0, 3.2, 1.5)),
    PL(F(2) + 0.6, F(3), (1.2, 1.6, 5.0), (0.0, 1.5, 1.5), (0.9, 1.6, 4.4), (0.0, 1.5, 1.5)),
    PL(F(3), F(4), (-1.6, 1.0, 5.2), (0.0, 1.3, 1.5), (-1.2, 1.1, 4.4), (0.0, 1.3, 1.5)),
    PL(F(4), F(5), (3.0, 1.3, 8.0), (0.0, 1.3, 1.5), (2.5, 1.3, 7.0), (0.0, 1.3, 1.5)),
    PL(F(5), F(6), (0.0, 1.5, 7.5), (0.0, 1.4, 1.5), (0.0, 1.5, 6.0), (0.0, 1.4, 1.5)),
    PL(F(6), F(7), (1.0, 1.7, 3.6), (0.0, 1.6, 1.5), (0.7, 1.7, 3.0), (0.0, 1.6, 1.5)),
    PL(F(7), F(8), (0.0, 0.6, 7.5), (0.0, 3.4, 1.5), (0.0, 0.6, 6.8), (0.0, 4.4, 1.5)),
    PL(F(8), F(9), (-1.4, 1.5, 4.3), (0.0, 1.6, 1.5), (-1.0, 1.5, 3.8), (0.0, 1.6, 1.5)),
    PL(F(12), F(13), (3.2, 1.2, 6.5), (0.0, 1.0, 1.5), (2.4, 1.2, 5.2), (0.0, 1.0, 1.5)),
    PL(F(13), F(14), (1.0, 1.6, 3.2), (0.3, 1.5, 1.5), (0.8, 1.5, 2.8), (0.3, 1.5, 1.5)),
    PL(F(14), F(15), (0.0, 1.5, 4.4), (0.0, 1.6, 1.5), (0.0, 1.5, 3.4), (0.0, 1.6, 1.5)),
    PL(F(19), F(20), (-1.2, 1.5, 6.5), (0.0, 1.6, 1.5), (-0.8, 1.5, 5.5), (0.0, 1.6, 1.5)),
    PL(F(20), F(21), (0.3, 1.1, 9.5), (0.0, 3.4, 1.5), (0.1, 1.2, 8.3), (0.0, 3.2, 1.5)),
    PL(F(21), F(22), (2.0, 1.7, 5.6), (0.0, 1.5, 1.5), (1.6, 1.7, 5.0), (0.0, 1.5, 1.5)),
    PL(F(22), 999, (-0.5, 1.9, 6.2), (0.0, 2.4, 1.5), (-0.3, 1.9, 5.6), (0.0, 2.4, 1.5)),
]
TREM = [T_ESC, T_FUGA, F(15), T_VOLTA]

# espaço: Terra embaixo, Sol-fantasma em cima (cena 'luz')
SOL_Y, TERRA_Y = 30.0, -30.0
RING, W = 40.0, 0.45
A0 = math.pi / 2 - W * (T_FUGA - F(15))


def terra_pos(t):
    if t < T_FUGA:
        a = A0 + W * (t - F(15))
        return np.array([RING * math.cos(a), 0.0, RING * math.sin(a)])
    return np.array([-RING * W * (t - T_FUGA), 0.0, RING])


def camera_pe(t):
    c = cena(t)
    if c == 'luz':
        u = (t - F(9)) / (F(12) - F(9))
        return np.array([0, 0, 112.0 - 8 * u]), np.array([0, 0, 0.0])
    if c == 'orbita':
        if t < F(17):
            return np.array([0.0, 50.0, 88.0]), np.array([0.0, 0.0, 14.0])
        tp = terra_pos(t)
        if t < F(18):
            u = ease((t - F(17)) / (F(18) - F(17)))
            return tp + lerp((16, 5, 34), (12, 4, 26), u), tp + np.array([0, 3.0, 0])
        return tp + np.array([4.2, 9.0, 11.0]), tp + np.array([0, 6.5, 0])
    for a, b, p0, o0, p1, o1 in PL_CAMPO:
        if a <= t < b:
            u = ease((t - a) / (b - a))
            return lerp(p0, p1, u), lerp(o0, o1, u)
    return np.array([-0.3, 1.9, 5.6]), np.array([0.0, 2.4, 1.5])


def camera(t):
    p, o = camera_pe(t)
    for tt in TREM:
        p = p + CM.tremor(t, tt, 0.07)
    return Camera(tuple(p), tuple(o), fov=52)


# ================================================================ partes
def partes(t, cam):
    c = cena(t)
    ps = []
    if c == 'campo':
        ps += list(ES.estadio(mandante='flamengo', visitante='cruzeiro', modo='dia', redes=False))
        ES.animar_torcida(t, 'pulando' if t >= F(21) else 'parada', 1.0)
        ps += ES.gol_rede(+1) + ES.gol_rede(-1)
        zx, zz = ZP[0], ZP[2]
        if F(12) <= t < F(15):
            zx += 0.012 * math.sin(t * 47)
        ps += ze(zx, 0.0, zz, 0.0, ze_pose(t), t=t)
        # sol
        p0, o0 = camera_pe(t)
        if t < T_POF:
            ps += sol_parts(sol_pos(PL_CAMPO[0][2], PL_CAMPO[0][3]))
        elif t < T_POF + 0.5:
            sp = sol_pos(PL_CAMPO[0][2], PL_CAMPO[0][3]); u = (t - T_POF) / 0.5
            ps += puff(sp, u, n=18, r0=2.0, vel=30.0, tam=3.2)
        if t >= T_VOLTA:
            sp = sol_pos(PL_CAMPO[12][2], PL_CAMPO[12][3]) if t < F(21) else sol_pos(p0, o0)
            k = 1.0 if t >= T_VOLTA + 0.3 else 0.2 + 3 * ease((t - T_VOLTA) / 0.3) * 0.0 + 0.8 * ease((t - T_VOLTA) / 0.3)
            if t < F(21):
                ps += sol_parts(sol_pos(PL_CAMPO[12][2], PL_CAMPO[12][3]), k)
                if t < T_VOLTA + 0.5:
                    ps += puff(sol_pos(PL_CAMPO[12][2], PL_CAMPO[12][3]), (t - T_VOLTA) / 0.5, n=18, r0=8.0, vel=22.0, tam=2.6)
            else:
                ps += sol_parts(sol_pos(p0, o0))
        if escuro(t):
            ps += MF.estrelas(tuple(cam.pos))
            if t >= F(13):                              # lanterna na mão
                ps.append(Part(E.icosphere(0.09, 1, '#FFFFFF'), chain(T(ZP[0] + 0.5, 1.28, ZP[2] + 0.55)), unlit=True, shadow=False, glow=0.8))
            if t >= F(12):                              # neve/gelo caindo
                rng = np.random.default_rng(5)
                for k in range(90):
                    x0, z0 = rng.uniform(-5, 5), rng.uniform(-1, 8); vy = rng.uniform(0.8, 1.6); y0 = rng.uniform(0, 7)
                    y = (y0 - vy * (t - F(12))) % 7.0
                    ps.append(Part(E.icosphere(0.05, 1, '#EAF6FF'), chain(T(x0 + 0.2 * math.sin(t * 2 + k), y, z0)), unlit=True, shadow=False))
    elif c == 'luz':
        ps += MF.estrelas(tuple(cam.pos))
        ps.append(Part(E.icosphere(11, 3, '#FFE680'), chain(T(0, SOL_Y, 0)), unlit=True, shadow=False, alpha=0.18))
        ps += MF.terra((0, TERRA_Y, 0), 6.0)
        # pulso de luz sol -> Terra durante a frase 9
        if t < F(10):
            u = (t - F(9)) / (F(10) - F(9))
            y = SOL_Y - 11 - (SOL_Y - 11 - (TERRA_Y + 7)) * ease(u)
            ps.append(Part(E.icosphere(2.0, 2, '#FFF3A8'), chain(T(0, y, 0)), unlit=True, shadow=False, glow=0.9))
        # linha pontilhada
        for k in range(34):
            y = TERRA_Y + 8 + (SOL_Y - 12 - TERRA_Y - 8) * k / 33
            ps.append(Part(E.icosphere(0.4, 1, '#FFFFFF'), chain(T(0, y, 0)), unlit=True, shadow=False))
        if t >= F(11):                                  # avião de papel/jatinho subindo
            u = (t - F(11)) / (F(12) - F(11))
            ya = TERRA_Y + 9 + (SOL_Y - 14 - TERRA_Y - 9) * u * 0.25
            ps += OB.jatinho().partes(M=chain(T(4.0, ya, 0), Ry(0), Rx(-math.pi / 2), S(1.6)))
    else:                                                   # órbita
        ps += MF.estrelas(tuple(cam.pos))
        tp = terra_pos(t)
        vis_sol = t < F(19)
        ps.append(Part(E.icosphere(10, 3, '#FFE680'), chain(T(0, 0, 0)), unlit=True, shadow=False, alpha=0.18))
        if t < T_FUGA + 0.3:
            ps += MF.anel_orbita((0, 0, 0), RING, cor='#F2C230', w=0.5, plano='xz')
        # barbante
        if t < T_FUGA:
            for k in range(26):
                q = tp * (k / 25.0) * (1 - 12.0 / RING * 0.6)
                ps.append(Part(E.icosphere(0.45, 1, '#FFFFFF'), chain(T(*q)), unlit=True, shadow=False))
        elif t < T_FUGA + 0.4:
            ps += puff(tp * 0.5, (t - T_FUGA) / 0.4, n=14, r0=2.0, vel=20.0, tam=1.0, cor='#FFFFFF')
        ps += MF.terra(tuple(tp), 6.0)
        if t >= F(15):
            ang = t * 2.2
            ps += MF.lua((tp[0] + 12 * math.cos(ang), 1.5, tp[2] + 12 * math.sin(ang)), 1.7)
        if t >= F(17):                                       # Zé e estádio em cima da Terra
            ps.append(Part(E.box(3.0, 0.2, 2.0, '#4CAF50'), chain(T(tp[0] - 1.6, 6.05, tp[2] + 0.6)), shadow=False))
            pz = ze_pose(t); pz = dict(AC.ACOES['acenar'](t)); pz['boca'] = boca_fala(PAL, t)
            ps += ze(tp[0] + 0.6, 6.0, tp[2] + 0.6, 0.35, pz, t=t, scale=1.6)
            rng = np.random.default_rng(9)
            for k in range(70):                              # pó de estrela pra dar velocidade
                q = np.array([rng.uniform(-110, 60), rng.uniform(-14, 22), rng.uniform(10, 70)])
                ps.append(Part(E.icosphere(0.18, 1, '#FFFFFF'), chain(T(*q)), unlit=True, shadow=False))
    return ps


# ================================================================ legendas
AMARELO, BRANCO, TINTA = (242, 194, 48), (255, 255, 255), (20, 20, 24)
LEG = [(0, 'E SE O *SOL* SUMISSE DE REPENTE?'), (1, '*POF!*'), (2, 'SUMIU!'), (3, 'E *NADA* ACONTECE!'),
       (4, 'POR *OITO MINUTOS* O CÉU CONTINUA AZUL'), (5, '*AGORA!*'), (6, '*ESCURO* TOTAL!'), (7, 'SÓ SOBRAM AS *ESTRELAS*'),
       (8, 'SABE POR QUÊ?'), (9, 'A LUZ DEMORA *8 MINUTOS* PRA CHEGAR'), (10, 'O SOL FICA A *150 MILHÕES DE KM*'),
       (11, 'UM AVIÃO LEVARIA *19 ANOS*'), (12, 'EM UMA SEMANA: FRIO DE *FREEZER*'), (13, 'O ZÉ LIGA A *LANTERNA* E TREME'),
       (14, 'MAS CALMA: *FICA PIOR*!'), (15, 'A TERRA É COMO UMA *PEDRA NUM BARBANTE*'), (16, 'SEM SOL, O BARBANTE *SOME*!'),
       (17, 'A TERRA SAI *VOANDO RETA*!'), (18, 'COM O ESTÁDIO, A LUA E O *ZÉ*'), (19, 'AINDA BEM QUE O SOL *FICA NO LUGAR*'),
       (20, '*POF!*'), (21, 'ELE *VOLTOU*!'), (22, 'COMENTA: O QUE VOCÊ FARIA NOS *8 MINUTOS*?')]
ALTA = (0, 22)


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


def selo(im, txt, y, tam=110, cor=AMARELO, idade=1.0):
    d = ImageDraw.Draw(im); s = 1 + 0.2 * math.sin(math.pi * min(1, idade / 0.25)) * (1 - min(1, idade / 0.25)) if idade < 0.25 else 1.0
    f = font(int(tam * s)); w = d.textlength(txt, font=f)
    d.text(((720 - w) / 2, y), txt, font=f, fill=cor, stroke_width=9, stroke_fill=TINTA)


def overlays(img, t):
    im = Image.fromarray(img)
    for i, txt in LEG:
        a = FR[i][1]; b = FR[i + 1][1] if i + 1 < len(FR) else DUR
        if a <= t < b:
            legenda(im, txt, t - a, y=(270 if i in ALTA else (140 if cena(t) != 'campo' else 960)), tam=(84 if i in ALTA else 64))
    if F(4) <= t < F(5):                                  # contagem de 8:20 até 0:00 no relógio
        u = (t - F(4)) / (F(5) - F(4)); seg = int(500 * (1 - u)); selo(im, f'{seg // 60:02d}:{seg % 60:02d}', 120, 150, BRANCO)
    if F(10) <= t < F(11):
        selo(im, '150.000.000 km', 540, 78, idade=t - F(10))
    if F(11) <= t < F(12):
        selo(im, '19 ANOS', 540, 120, idade=t - F(11))
    if F(9) <= t < F(10):
        selo(im, '8 MIN', 540, 120, idade=t - F(9))
    if F(12) <= t < F(13):
        selo(im, 'BRRR!', 410, 110, (130, 215, 255), idade=t - F(12))
    if F(1) <= t < F(1) + 0.9:
        selo(im, 'POF!', 400, 140, (255, 82, 82), idade=t - F(1))
    return np.asarray(im)


def quadro(t):
    cam = camera(t)
    img = R.finish(R.render(partes(t, cam), cam, env(t)))
    img = vinheta(bloom(img, limiar=225, forca=0.35), 0.2)
    return overlays(img, t)


# ================================================================ som
def trilha():
    ev = [(T_POF, 'pop', -4), (T_POF, 'whoosh', -10), (T_ESC, 'susto', -8), (T_ESC, 'tombo', -6), (F(9), 'whoosh', -10),
          (F(11), 'whoosh', -14), (F(14), 'susto', -10), (T_FUGA, 'pop', -6), (T_FUGA + 0.05, 'whoosh', -6),
          (T_VOLTA, 'pop', -4), (T_VOLTA + 0.05, 'boing', -8), (F(21), 'gol', -16), (F(12), 'whoosh', -16)]
    ev += [(F(4) + 0.5 * k, 'ding', -22) for k in range(5)]
    ev += [(F(13) + 0.1 * k, 'passo', -26) for k in range(10)]
    for i, _ in LEG:
        ev.append((FR[i][1], 'whoosh', -28))
    x = SN.trilha(ev, DUR, ambientes=['estadio'], db_ambiente=-28, musica=-26)
    return SN.salvar_wav(x, os.path.join(OUT, 'som.wav'))


def mixar():
    import soundfile as sf, scipy.signal as sg
    v, sr = sf.read(VOZ); v = v.astype(np.float32)
    s, ssr = sf.read(os.path.join(OUT, 'som.wav'))
    if ssr != sr:
        s = sg.resample_poly(s, sr, ssr)
    n = int(DUR * sr)
    V = np.zeros(n, np.float32); V[:min(n, len(v))] = v[:n] / (np.max(np.abs(v)) + 1e-6) * 0.85
    S_ = np.zeros(n, np.float32); S_[:min(n, len(s))] = s[:n]
    env_ = np.abs(V); k = int(sr * 0.15); env_ = np.convolve(env_, np.ones(k) / k, 'same'); duck = 1 - 0.55 * np.clip(env_ * 4, 0, 1)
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
    trilha()
    for p in ps:
        assert p.wait() == 0
    lst = os.path.join(tmp, 'lista.txt')
    open(lst, 'w').write(''.join(f"file '{os.path.abspath(os.path.join(tmp, f'p{i}.mp4'))}'\n" for i in range(N)))
    sem = os.path.join(tmp, 'video.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', sem], check=True)
    mx = mixar()
    final = os.path.join(OUT, 'ze_sol.mp4')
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
