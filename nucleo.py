# -*- coding: utf-8 -*-
"""
Nucleo dos quizzes neon: texto com brilho, boneco palito, poses, carimbos, composicao e sons.
Roda no Windows (fontes Impact/Bahnschrift) e no Linux/nuvem (Anton/Barlow em ./fontes, ver setup.sh).
"""
import math, os, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
AQUI = os.path.dirname(os.path.abspath(__file__))
FONTES = os.environ.get("QUIZ_FONTES", r"C:\Windows\Fonts")
FONTES_LIVRES = {"impact.ttf": "anton-latin-400-normal.woff",
                 "bahnschrift.ttf": "barlow-semi-condensed-latin-700-normal.woff"}
RESERVA = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"]
TOPO, ALT, CHAO = 330, 340, 322          # raias: topo da 1a, altura de cada, piso dentro da raia


# ------------------------------------------------------------------ util
def cl(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def suave(x):
    x = cl(x)
    return x * x * (3 - 2 * x)


def sai(x):
    x = cl(x)
    return 1 - (1 - x) ** 3


def mistura(c, k):
    return tuple(int(v + (255 - v) * k) for v in c)


def escurece(c, k):
    return tuple(int(v * k) for v in c)


def pop(t, t0, dur=0.28):
    """escala de entrada: 0 -> passa um pouco de 1 -> 1"""
    x = (t - t0) / dur
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    return sai(x) * (1 + 0.14 * math.sin(math.pi * x))


# ------------------------------------------------------------------ texto
def fonte(nome, tam, variacao=None):
    caminho = os.path.join(FONTES, nome)
    livre = not os.path.exists(caminho)
    if livre:
        caminho = os.path.join(AQUI, "fontes", FONTES_LIVRES.get(nome, nome))
        if not os.path.exists(caminho):
            caminho = next((r for r in RESERVA if os.path.exists(r)), caminho)
            print("AVISO: fonte livre ausente, usando", caminho)
    f = ImageFont.truetype(caminho, tam)
    if variacao and not livre:
        try:
            f.set_variation_by_name(variacao)
        except Exception:
            pass
    return f


F_TIT = fonte("impact.ttf", 100)
F_SUB = fonte("bahnschrift.ttf", 46, "Bold SemiCondensed")
F_LAB = fonte("bahnschrift.ttf", 34, "Bold SemiCondensed")
F_PCT = fonte("bahnschrift.ttf", 36, "Bold")
F_FALA = fonte("impact.ttf", 54)

_cache = {}


def txt(s, f, cor):
    k = (s, id(f), cor)
    im = _cache.get(k)
    if im is None:
        x0, y0, x1, y1 = f.getbbox(s)
        im = Image.new("RGBA", (x1 - x0 + 12, y1 - y0 + 12), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((6 - x0, 6 - y0), s, font=f, fill=tuple(cor) + (255,))
        _cache[k] = im
    return im


def colar(dst, im, cx, cy, esc=1.0, alfa=1.0, ancora="c"):
    if esc <= 0.02 or alfa <= 0.02:
        return
    if abs(esc - 1) > 0.01:
        im = im.resize((max(1, round(im.width * esc)), max(1, round(im.height * esc))), Image.BILINEAR)
    if alfa < 0.99:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alfa)))
    if ancora == "c":
        x = cx - im.width / 2
    elif ancora == "e":
        x = cx
    else:
        x = cx - im.width
    dst.paste(im, (round(x), round(cy - im.height / 2)), im)


def brilho(base, neon, s, f, cor, cx, cy, esc=1.0, alfa=1.0, forca=0.5):
    """texto nitido na base + copia escura no neon so para dar o brilho"""
    colar(base, txt(s, f, cor), cx, cy, esc, alfa)
    colar(neon, txt(s, f, escurece(cor, forca)), cx, cy, esc, alfa)


# ------------------------------------------------------------------ boneco palito
S = 0.85
LT, LUA, LFA, LTH, LSH, HR = 62 * S, 35 * S, 32 * S, 42 * S, 42 * S, 17 * S


def ponta(o, ang, comp):
    r = math.radians(ang)
    return (o[0] + comp * math.sin(r), o[1] + comp * math.cos(r))


def esqueleto(hip, p):
    """angulos absolutos em graus: 0 = para baixo, 90 = para a direita, 180 = para cima.
    chaves: t (tronco), h (cabeca), ua/fa (braco/antebraco), th/sh (coxa/canela), sufixo e/d"""
    a = math.radians(p.get("t", 0))
    pesc = (hip[0] + LT * math.sin(a), hip[1] - LT * math.cos(a))
    ah = a + math.radians(p.get("h", 0))
    cab = (pesc[0] + (HR + 4) * math.sin(ah), pesc[1] - (HR + 4) * math.cos(ah))
    j = {"hip": hip, "pesc": pesc, "cab": cab}
    for l in "ed":
        j["cot" + l] = ponta(pesc, p["ua" + l], LUA)
        j["mao" + l] = ponta(j["cot" + l], p["fa" + l], LFA)
        j["joe" + l] = ponta(hip, p["th" + l], LTH)
        j["pe" + l] = ponta(j["joe" + l], p["sh" + l], LSH)
    return j


def pe_no_chao(p, chao, x, pulo=0.0):
    dy = max(LTH * math.cos(math.radians(p["th" + l])) + LSH * math.cos(math.radians(p["sh" + l]))
             for l in "ed")
    return (x, chao - dy - pulo)


def seg(dn, a, b, cor, w):
    dn.line([a, b], fill=cor, width=int(round(w)))
    r = w / 2
    for x, y in (a, b):
        dn.ellipse([x - r, y - r, x + r, y + r], fill=cor)


def boneco(dn, j, cor):
    nucleo = mistura(cor, 0.78)
    for w, c in ((11, cor), (4.5, nucleo)):
        for l in "ed":
            seg(dn, j["pesc"], j["cot" + l], c, w)
            seg(dn, j["cot" + l], j["mao" + l], c, w)
            seg(dn, j["hip"], j["joe" + l], c, w)
            seg(dn, j["joe" + l], j["pe" + l], c, w)
        seg(dn, j["hip"], j["pesc"], c, w)
    x, y = j["cab"]
    dn.ellipse([x - HR, y - HR, x + HR, y + HR], fill=nucleo, outline=cor, width=5)


# ------------------------------------------------------------------ poses
def p_em_pe(t):
    b = 3 * math.sin(2 * math.pi * 0.5 * t)
    return dict(t=0, uae=-10 - b, fae=-5 - b, uad=10 + b, fad=5 + b, the=-6, she=-4, thd=6, shd=4)


def p_polichinelo(t, f=1.8):
    s = (1 - math.cos(2 * math.pi * f * t)) / 2
    p = dict(t=0, uae=-(12 + 150 * s), fae=-(6 + 162 * s), uad=12 + 150 * s, fad=6 + 162 * s,
             the=-(6 + 16 * s), she=-(4 + 18 * s), thd=6 + 16 * s, shd=4 + 18 * s)
    return p, 10 * s


def p_corrida(t, f=2.3, amp=1.0):
    s = math.sin(2 * math.pi * f * t)
    thd, the = 5 + 30 * s * amp, 5 - 30 * s * amp
    shd = thd - (20 + 50 * max(0, -s)) * amp
    she = the - (20 + 50 * max(0, s)) * amp
    uad, uae = -35 * s * amp, 35 * s * amp
    p = dict(t=8 * amp, uae=uae, fae=uae + 80, uad=uad, fad=uad + 80, the=the, she=she, thd=thd, shd=shd)
    return p, 5 * abs(math.cos(2 * math.pi * f * t)) * amp


def p_supino(t, f=2.2):
    s = (1 - math.cos(2 * math.pi * f * t)) / 2
    ua = 70 + 105 * s
    return dict(t=0, uae=ua - 10, fae=178, uad=ua, fad=180, the=-6, she=-4, thd=8, shd=6)


def p_mao_cabeca(t, tremor=1.0):
    """cotovelos abertos, maos dos lados da cabeca (susto, nervoso)"""
    w = 4 * math.sin(2 * math.pi * 7 * t) * tremor
    return dict(t=0, h=w * 0.6, uae=-90 - w, fae=-212 - w, uad=90 + w, fad=212 + w,
                the=-6, she=-4, thd=6, shd=4)


def p_vitoria(t, f=1.6):
    s = abs(math.sin(2 * math.pi * f * t))
    p = dict(t=0, uae=-140, fae=-160, uad=140, fad=160, the=-10 - 6 * s, she=-6, thd=10 + 6 * s, shd=6)
    return p, 10 * s


def p_deitado(t):
    """deitado de barriga pra cima, cabeca para a esquerda"""
    b = 3 * math.sin(2 * math.pi * 0.6 * t)
    return dict(t=-80, h=-10, uae=150, fae=205 + b, uad=120, fad=70, the=98, she=92, thd=101, shd=95)


# ------------------------------------------------------------------ carimbos
def xis(dn, cx, cy, e, cor=(255, 70, 95)):
    r = 24 * e
    seg(dn, (cx - r, cy - r), (cx + r, cy + r), cor, 11 * e)
    seg(dn, (cx - r, cy + r), (cx + r, cy - r), cor, 11 * e)


def certo(dn, cx, cy, e, cor=(80, 255, 140)):
    a = (cx - 26 * e, cy)
    b = (cx - 6 * e, cy + 20 * e)
    c = (cx + 28 * e, cy - 22 * e)
    seg(dn, a, b, cor, 12 * e)
    seg(dn, b, c, cor, 12 * e)


# ------------------------------------------------------------------ composicao
def _fundo():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - H * 0.45) / H) ** 2)
    k = np.clip(1 - d * 1.3, 0, 1)[..., None]
    arr = np.array([9, 9, 13], np.float32) + k * np.array([9, 9, 14], np.float32)
    return Image.fromarray(arr.astype(np.uint8), "RGB")


BG = _fundo()


def compor(base, neon):
    b = np.asarray(base, dtype=np.float32)
    n = np.asarray(neon, dtype=np.float32)
    g1 = neon.resize((W // 2, H // 2), Image.BILINEAR).filter(ImageFilter.GaussianBlur(7)).resize((W, H), Image.BILINEAR)
    g2 = neon.resize((W // 6, H // 6), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BILINEAR)
    out = b + n + 1.25 * np.asarray(g1, dtype=np.float32) + 0.9 * np.asarray(g2, dtype=np.float32)
    return np.clip(out, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ som
SR = 44100


def s_tom(f0, f1, dur, vol, forma="sen", dec=8.0, ataque=0.004):
    n = int(SR * dur)
    tt = np.arange(n) / SR
    fase = 2 * np.pi * np.cumsum(np.linspace(f0, f1, n)) / SR
    s = np.sin(fase)
    if forma == "tri":
        s = 2 / np.pi * np.arcsin(s)
    elif forma == "qua":
        s = np.tanh(4 * s) * 0.7
    return vol * s * np.exp(-dec * tt) * np.minimum(1, tt / ataque)


def s_ruido(dur, vol, dec, seed=1, passa_alta=False, suaviza=0):
    rng = np.random.default_rng(seed)
    s = rng.standard_normal(int(SR * dur))
    if passa_alta:
        s = np.diff(s, prepend=0.0)
    if suaviza:
        s = np.convolve(s, np.ones(suaviza) / suaviza, mode="same")
    s /= np.abs(s).max() + 1e-9
    return vol * s * np.exp(-dec * np.arange(len(s)) / SR)


def s_whoosh(dur=0.55, vol=0.3):
    s = s_ruido(dur, 1.0, 0.0, seed=3, suaviza=14)
    return vol * s * np.sin(np.pi * np.linspace(0, 1, len(s))) ** 2


# ------------------------------------------------------------------ ffmpeg
def achar_ffmpeg():
    f = shutil.which("ffmpeg")
    if f:
        return f
    raiz = os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages")
    if os.path.isdir(raiz):
        for d, _, arqs in os.walk(raiz):
            if "ffmpeg.exe" in arqs:
                return os.path.join(d, "ffmpeg.exe")
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        raise SystemExit("ffmpeg nao encontrado (rode: pip install imageio-ffmpeg)")
