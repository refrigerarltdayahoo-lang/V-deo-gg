"""E se o jogo tivesse CEM BOLAS? Short 9:16 no motor v12.1.
Uso (de dentro de motor/): python3 ../cenas/ze_bolas.py SAIDA [still t...]"""
import os, sys, math, json, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'motor'))
import numpy as np
import engine as E
from engine import Camera, Part, T, S, Ry, Rx, chain
import estadio as ES
from estadio import FX, FZ
from jogador import jogador, bola
from extras import tecnico, taca, goleiro
import objetos as OB
from objetos import B, RB, E as EL
from colisao import Objeto, Cena, Queda
import colisao as CO
from jogador import _bola_mesh
from fisica import Bola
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
FR = json.load(open(os.path.join(HERE, 'frases_bolas.json')))
DUR, FPS = FR[-1][2] + 0.15, 30
R = E.Renderer()
ENV = LZ.horario('tarde')
CACHE = '/tmp/bolas_cache'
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
XEND = FX + 0.9
ZX = GX - 13.0                 # onde os 10 batedores ficam
GKX = GX - 4.0                 # goleiro (adiantado)
ZX2 = GX - 28.0                # onde o Zé recebe as mil bolas
BALL_OBJ = Objeto('bola', [(_bola_mesh(), np.eye(4, dtype=np.float32))])
SZ = [-4.5 + k for k in range(10)]     # z dos 10 batedores (o Zé é o k=5)
ZK = 5
T_CHUTE1 = F(2) + 0.55
T_DEZ = F(5) + 0.1
rng = np.random.default_rng(11)


def keeper_xz(t):
    return GKX, 0.0


# ---- bola 1 e as 10 bolas (fisica.Bola)
def _tiro(sx, sz, zt, yt, v):
    d = (GX - 0.2) - (sx + 0.6); T_ = d / v
    return (v, (yt - 0.11 + 0.5 * 9.81 * T_ * T_) / T_, (zt - sz) / T_)


KEEPER_CORPO = [(GKX, 0.0, 0.7, 2.0)]
B1 = Bola((ZX + 0.6, 0.11, SZ[ZK]), _tiro(ZX, SZ[ZK], 0.2, 1.1, 21.0), t0=T_CHUTE1, t1=T_CHUTE1 + 3.0, corpos=KEEPER_CORPO)
ALVOS = [(-3.0, 1.9), (2.6, 0.5), (0.5, 1.2), (-1.6, 0.6), (3.3, 2.0), (-0.4, 1.0), (1.4, 1.7), (-2.4, 1.3), (2.0, 1.0), (0.0, 0.5)]
ALVOS_SAVES = (2, 5)
BALAS = []
for k in range(10):
    zt, yt = ALVOS[k]
    BALAS.append(Bola((ZX + 0.6, 0.11, SZ[k]), _tiro(ZX, SZ[k], zt, yt, 22.0 + 0.4 * k), t0=T_DEZ + 0.08 * k, t1=T_DEZ + 0.08 * k + 3.0,
                      corpos=KEEPER_CORPO if k in ALVOS_SAVES else []))
EV_BOLAS = []
for b in [B1] + BALAS:
    EV_BOLAS += [(e[0], e[1]) for e in b.eventos]


# ---- as chuvas de bolas (Queda, com cilindro no goleiro e no Zé)
def montar(nome, cena, corpos, dur):
    q = Queda(cena=cena, chao=0.0, dur=dur, dt=1 / 100)
    for (p0, v0, esc, t0) in corpos:
        q.add(BALL_OBJ, p0, v0=v0, forma='esfera', quique=0.45, atrito=0.7, t0=t0, escala=esc)
    arq = CACHE + nome + '.npz'
    if os.path.exists(arq):
        d = np.load(arq); q.P, q.Rs = d['P'], d['Rs']
    else:
        q.simular(); np.savez(arq, P=q.P, Rs=q.Rs)
    return q


T1 = F(8) - 0.2
T2 = F(15) + 0.35
ESC1, ESC2 = 2.4, 2.4
cena1 = Cena(); cena1.personagem('goleiro', GKX, 0.0, raio=0.4, altura=2.1)
cena2 = Cena(); cena2.personagem('ze', ZX2, 0.0, raio=0.4, altura=1.9)
c1, c2 = [], []
for i in range(100):
    a = rng.uniform(0, 6.283); r = rng.uniform(0.75, 1.6)
    c1.append(((GKX + r * math.cos(a), 3.5 + rng.uniform(0, 3) + i * 0.22, r * math.sin(a)), (0, 0, 0), ESC1, i * (F(10) - T1 + 0.2) / 100))
for i in range(170):
    a = rng.uniform(0, 6.283); r = rng.uniform(0.75, 1.9)
    c2.append(((ZX2 + r * math.cos(a), 3.5 + rng.uniform(0, 3) + i * 0.2, r * math.sin(a)), (0, 0, 0), ESC2, i * (F(18) - T2 + 0.3) / 170))
for i in range(60):                          # rolam pelo campo (depois do F(18))
    a = rng.uniform(0, 6.283)
    c2.append(((ZX2 + 2.2 * math.cos(a), 1.2 + rng.uniform(0, 1.5), 2.2 * math.sin(a)), (7 * math.cos(a), 1.5, 7 * math.sin(a)), ESC2 * rng.uniform(0.5, 1.0), F(18) - T2 + 0.1 + i * 0.03))
Q1 = montar('1', cena1, c1, 9.5)
Q2 = montar('2', cena2, c2, DUR - T2 + 0.3)


def bolas_chuva(t):
    ps = []
    if t >= T1: ps += Q1.partes(t - T1)
    if t >= T2: ps += Q2.partes(t - T2)
    return ps


def evs_chuva():
    ev = []
    for q, T0 in ((Q1, T1), (Q2, T2)):
        for e in q.eventos[:400:6]:
            ev.append((T0 + e[0], 'pop' if False else 'tombo', -22))
    return ev


# ---- elenco
def zeu(t):
    def fala(p):
        p['boca'] = boca_fala(PAL, t); return p
    if t < F(1):
        return (ZX + 2.0, 0.0, SZ[ZK]), 0.9, fala(dict(armL=1.25, elbowL=2.2, sideL=-0.25, armR=1.25, elbowR=2.2, sideR=-0.25, expr='arrogante'))
    if t < F(4):
        k = ease((t - (T_CHUTE1 - 0.35)) / 0.3); k2 = ease((t - (T_CHUTE1 + 0.05)) / 0.3)
        p = dict(legR=-0.95 * k * (1 - k2) + 0.0, armL=0.5, expr='feliz' if t > T_CHUTE1 + 0.8 else 'arrogante')
        return (ZX, 0.0, SZ[ZK]), math.pi / 2, fala(p)
    if t < F(11):
        kk = ease((t - (T_DEZ - 0.3)) / 0.3) * (1 - ease((t - (T_DEZ + 0.1)) / 0.3))
        return (ZX, 0.0, SZ[ZK]), math.pi / 2, fala(dict(legR=-0.9 * kk, armL=2.7 if t > F(6) else 0.5, sideL=-0.4, expr='surpreso' if t > F(5) + 0.9 else 'feliz'))
    if t < F(14):
        return None
    if t < T2:
        return (ZX2, 0.0, 0.0), math.pi / 2 + 0.0, fala(dict(armL=1.1, armR=1.1, sideL=-0.3, sideR=-0.3, expr='arrogante'))
    u = ease((t - T2 - 0.6) / 2.2)
    p = dict(armL=2.9 * u + 1.1 * (1 - u), armR=2.9 * u + 1.1 * (1 - u), sideL=-0.5, sideR=-0.5, expr='surpreso')
    return (ZX2, -0.95 * u, 0.0), math.pi / 2, fala(p)


def batedores(t):
    out = []
    for k in range(10):
        if k == ZK: continue
        tk = T_DEZ + 0.08 * k
        kk = ease((t - (tk - 0.3)) / 0.3) * (1 - ease((t - (tk + 0.1)) / 0.3)) if t < F(11) else 0
        pose = dict(legR=-0.9 * kk) if kk > 0 else (dict(expr='surpreso', armL=0.5, armR=0.5, sideL=-0.3, sideR=-0.3) if t > F(6) else None)
        if F(11) <= t < F(14):
            pose = dict(expr='surpreso', armL=2.9, armR=2.9)
        out += jogador(ZX, 0.0, SZ[k], math.pi / 2, 'flamengo', pose=pose, t=t, shadow_y=0.04)
    return out


def goleiro_p(t):
    sal = 0.0
    tsv = BALAS[ALVOS_SAVES[1]].t0 + 0.4
    if tsv - 0.3 <= t < tsv + 0.9:
        sal = (t - (tsv - 0.3)) / 1.2
    if t < T1 + 2.0:
        pose = 'pronto'
        return goleiro(GKX, 0.0, 0.0, -math.pi / 2, cor='verde', pose=pose, t=t, salto=sal, lado=1, shadow_y=0.04)
    u = ease((t - (F(9))) / 1.6)
    u2 = ease((t - F(10)) / 0.6)
    pose = dict(armL=2.9 * u2, armR=2.9 * u2, sideL=-0.4, sideR=-0.4, expr='surpreso')
    return jogador(GKX, -1.0 * u, 0.0, -math.pi / 2, 'goleiro_verde', pose=pose, t=t, shadow_y=0.04)


def juiz(t):
    ap = F(19) + 0.4 <= t < F(19) + 1.0 or F(1) + 0.3 <= t < F(1) + 0.7
    if F(14) <= t < F(18):
        return []
    return jogador(ZX2 + 3.0, 0.0, 4.0, 0.3, 'arbitro', pose=dict(armR=2.4 if ap else 0.1, sideR=-0.2, elbowR=1.6 if ap else 0.3), t=t) if t >= F(18) else \
        jogador(ZX + 4.0, 0.0, -3.5, -2.5, 'arbitro', pose=dict(armR=2.4 if ap else 0.1, sideR=-0.2, elbowR=1.6 if ap else 0.3), t=t)


def bolas_chutadas(t):
    ps = []
    if t < F(1):
        ps += bola((ZX + 2.7, 0.11, SZ[ZK] + 0.4))
    elif t < T_CHUTE1:
        ps += bola((ZX + 0.6, 0.11, SZ[ZK]))
    else:
        ps += bola(tuple(B1.pos(t)), giro=t * 10)
    for k, b in enumerate(BALAS):
        if t < b.t0:
            if t >= F(4):
                ps += bola((ZX + 0.6, 0.11, SZ[k]))
        else:
            ps += bola(tuple(b.pos(t)), giro=t * 10)
    return ps


def partes(t, cam):
    ps = list(ES.estadio(mandante='flamengo', visitante='cruzeiro', modo='dia', redes=False))
    festa = F(11) <= t < F(14) or t >= F(19)
    ES.animar_torcida(t, 'pulando' if festa else 'parada', 1.0)
    ps += ES.gol_rede(-1)
    est = [b.estufa(+1, t) for b in [B1] + BALAS]
    est = [e for e in est if e and e[2] > 0.15]
    ps += ES.gol_rede(+1, estufa=max(est, key=lambda e: e[2])) if est else ES.gol_rede(+1)
    if t < F(11):
        ps += batedores(t)
    ps += bolas_chutadas(t) if t < F(11) else []
    ps += goleiro_p(t) + juiz(t) + bolas_chuva(t)
    z = zeu(t)
    if z:
        (x, y, zz), yaw, pose = z
        ps += ze(x, y, zz, yaw, pose, t=t)
    for tg, txt, pos, al, dur in ((F(7), '100 BOLAS', (GKX - 2.0, 4.2, 0.0), 0.8, 1.6), (F(15) + 0.2, '1.000 BOLAS', (ZX2 + 0.5, 3.4, 0.0), 0.5, 1.8)):
        if tg <= t < tg + dur:
            u = min(1.0, (t - tg) / 0.4); esc = ease(u) * (1 + 0.25 * math.sin(math.pi * u) * (1 - u))
            yaw = math.atan2(cam.pos[0] - pos[0], cam.pos[2] - pos[2])
            ps += TX.texto3d(txt, altura=al).partes(*pos, yaw=yaw, escala=max(esc, 0.01))
    return ps


# ================================================================ câmera
def PL(i, p0, o0, p1, o1): return (F(i), F(i + 1) if i + 1 < len(FR) else 999, np.array(p0, float), np.array(o0, float), np.array(p1, float), np.array(o1, float))


PLANOS = [
    PL(0, (ZX + 7.0, 1.5, 6.0), (ZX + 2.0, 1.2, SZ[ZK]), (ZX + 6.0, 1.5, 5.2), (ZX + 2.0, 1.2, SZ[ZK])),
    PL(1, (ZX + 2.6, 0.6, SZ[ZK] + 2.4), (ZX + 0.6, 0.3, SZ[ZK]), (ZX + 2.2, 0.5, SZ[ZK] + 2.0), (ZX + 0.6, 0.3, SZ[ZK])),
    PL(2, (GX - 9, 1.8, 8.5), (GKX, 1.2, 0), (GX - 8, 1.8, 7.5), (GKX, 1.2, 0)),
    PL(3, (GKX - 4, 1.6, 4.0), (GKX, 1.4, 0), (GKX - 3.5, 1.6, 3.5), (GKX, 1.4, 0)),
    PL(4, (ZX - 7, 2.0, SZ[ZK] + 1), (ZX + 3, 1.0, 0.5), (ZX - 6, 2.0, SZ[ZK] + 1), (ZX + 3, 1.0, 0.5)),
    PL(5, (GX - 15, 2.4, 11), (GX - 3, 1.4, 0), (GX - 11, 2.4, 10), (GX - 2, 1.4, 0)),
    PL(6, (GX - 6, 1.6, 9), (GX, 1.2, 0), (GX - 5, 1.6, 8), (GX, 1.2, 0)),
    PL(7, (GKX - 3.0, 1.0, 4.5), (GKX, 4.0, 0), (GKX - 3.0, 1.0, 4.5), (GKX, 3.0, 0)),
    PL(8, (GKX - 6, 2.2, 7), (GKX, 1.6, 0), (GKX - 5.5, 2.0, 6.5), (GKX, 1.4, 0)),
    PL(9, (GKX - 3.8, 1.2, 3.8), (GKX, 1.2, 0), (GKX - 3.4, 1.0, 3.4), (GKX, 1.0, 0)),
    PL(10, (GKX - 3.2, 0.9, 2.4), (GKX, 1.8, 0), (GKX - 2.8, 0.9, 2.2), (GKX, 2.0, 0)),
    PL(11, (GX - 26, 2.0, 12), (GX - 30, 3.5, 40), (GX - 26, 2.0, 11), (GX - 30, 4.5, 40)),
    PL(12, (GX - 24, 2.5, -10), (GX - 28, 3.5, -40), (GX - 24, 2.5, -9), (GX - 28, 4.5, -40)),
    PL(13, (GX - 26, 2.0, 12), (GX - 30, 3.5, 40), (GX - 26, 2.0, 11), (GX - 30, 4.5, 40)),
    PL(14, (ZX2 + 3.8, 1.7, 4.2), (ZX2, 1.4, 0), (ZX2 + 3.2, 1.7, 3.6), (ZX2, 1.4, 0)),
    PL(15, (ZX2 + 7, 2.2, 8.5), (ZX2, 2.4, 0), (ZX2 + 6, 2.2, 7.5), (ZX2, 2.4, 0)),
    PL(16, (ZX2 - 5.5, 3.0, 9), (ZX2, 1.8, 0), (ZX2 - 5.0, 2.6, 8.5), (ZX2, 1.6, 0)),
    PL(17, (ZX2 + 2.6, 1.3, 4.2), (ZX2, 1.3, 0), (ZX2 + 2.3, 1.2, 3.8), (ZX2, 1.2, 0)),
    PL(18, (ZX2 - 14, 8.0, 22), (ZX2 + 2, 0.5, 0), (ZX2 - 11, 9.0, 24), (ZX2 + 2, 0.5, 0)),
    PL(19, (ZX2 + 6.5, 1.6, 9.0), (ZX2 + 3, 1.5, 3.5), (ZX2 + 6.0, 1.6, 8.0), (ZX2 + 3, 1.5, 3.5)),
    PL(20, (ZX2 - 9, 6.0, 15), (ZX2 + 1, 0.8, 0), (ZX2 - 8, 5.0, 14), (ZX2 + 1, 0.8, 0)),
]
TREM = [T_CHUTE1 + 0.8, T_DEZ + 0.9, T1 + 0.8, T1 + 1.6, T2 + 0.8, T2 + 1.8]


def camera(t):
    for a, b, p0, o0, p1, o1 in PLANOS:
        if a <= t < b:
            u = ease((t - a) / (b - a)); p, o = lerp(p0, p1, u), lerp(o0, o1, u)
            p[1] = max(p[1], 0.6)
            for tt in TREM:
                p = p + CM.tremor(t, tt, 0.06)
            return Camera(tuple(p), tuple(o), fov=52)
    return Camera((ZX2 - 9, 6.0, 15), (ZX2 + 1, 0.8, 0), fov=52)


# ================================================================ legendas
AMARELO, BRANCO, TINTA = (242, 194, 48), (255, 255, 255), (20, 20, 24)
LEG = [(0, 'E SE O JOGO TIVESSE *100 BOLAS*?'), (1, 'UMA BOLA *NORMAL*'), (2, 'O ZÉ CHUTA, O GOLEIRO *PEGA*'), (3, '*FÁCIL* DEMAIS'),
       (4, 'AGORA, *10* BOLAS!'), (5, '10 BOLAS *AO MESMO TEMPO*'), (6, 'O GOLEIRO PEGA *2*'), (7, 'AGORA, *100* BOLAS!'),
       (8, 'CHOVE *BOLA*'), (9, 'ELE SOME *DEBAIXO*'), (10, 'SÓ SOBRAM AS *LUVAS*'), (11, 'A TORCIDA TENTA *CONTAR*'),
       (12, '*1... 2... 3...*'), (13, 'E *DESISTE*'), (14, 'MAS *CALMA*...'), (15, 'O ZÉ E *1.000* BOLAS'),
       (16, 'CAEM EM CIMA *DELE*'), (17, 'SÓ A *CABEÇA* APARECE'), (18, 'BOLA PRA *TODO LADO*'), (19, 'NINGUÉM ACHA A *CERTA*'),
       (20, 'COMENTA: QUANTAS *BOLAS* VOCÊ CHUTARIA?')]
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
            legenda(im, txt, t - a, y=(270 if i in (0, 20) else 940), tam=(84 if i in (0, 20) else 64))
    d = ImageDraw.Draw(im)
    if F(19) + 0.4 <= t < F(19) + 1.0:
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
    ev = [(F(1) + 0.3, 'apito', -6), (T_CHUTE1, 'chute', -2), (T_CHUTE1 + 0.75, 'tombo', -4), (F(3) + 0.3, 'pop', -8)]
    for k in range(10):
        ev.append((T_DEZ + 0.08 * k, 'chute', -8))
    for tt, nome in EV_BOLAS:
        if nome in ('rede', 'gol'):
            ev.append((tt, 'pop', -14))
        elif nome == 'corpo':
            ev.append((tt, 'tombo', -10))
    ev += [(F(7), 'susto', -8), (F(14), 'susto', -10), (F(15) + 0.2, 'kaching', -8), (F(19) + 0.4, 'apito', -6)]
    ev += evs_chuva()
    for i, _ in LEG:
        ev.append((FR[i][1], 'whoosh', -26))
    x = SN.trilha(ev, DUR, ambientes=['estadio'], db_ambiente=-26, musica=-26)
    return SN.salvar_wav(x, os.path.join(OUT, 'som.wav'))


def mixar():
    import soundfile as sf
    v, sr = sf.read(os.path.join(HERE, 'voz_bolas.wav')); v = v.astype(np.float32)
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
    final = os.path.join(OUT, 'ze_bolas.mp4')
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
