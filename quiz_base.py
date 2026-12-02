# -*- coding: utf-8 -*-
"""
Base dos quizzes neon "qual desses e voce" (Short 1080x1920, 30 fps).
Cada tema e um arquivo pequeno que monta um Quiz com 4 raias (cena, falas, final, curva da barra)
e chama rodar(quiz). Exemplos: quiz_04_despertador.py, quiz_05_fim_do_mes.py.

  python3 quiz_04_despertador.py --quadros 1 10 24 28   -> quadros/<nome>_*.png (meia resolucao)
  python3 quiz_04_despertador.py                        -> render/<nome>.mp4
"""
import math, os, subprocess, sys, time, wave
import numpy as np
from PIL import Image, ImageDraw

import nucleo as g

W, H, FPS = g.W, g.H, g.FPS
TOPO, ALT, CHAO = g.TOPO, g.ALT, g.CHAO
AQUI = g.AQUI
suave, sai, cl, pop, mistura, escurece = g.suave, g.sai, g.cl, g.pop, g.mistura, g.escurece
esqueleto, boneco, pe_no_chao, seg = g.esqueleto, g.boneco, g.pe_no_chao, g.seg
F_TAG = g.fonte("bahnschrift.ttf", 24, "SemiBold SemiCondensed")
F_Z = g.fonte("impact.ttf", 40)
BRANCO, AMARELO, CINZA = (245, 245, 250), (255, 214, 60), (200, 200, 212)
VERDE, VERMELHO = (80, 230, 120), (255, 70, 95)


def degrau(t, t0, dur=0.4):
    return suave((t - t0) / dur)


def espelha(p):
    return {k: -v for k, v in p.items()}


def gira(pts, cx, cy, ang):
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * ca - (y - cy) * sa, cy + (x - cx) * sa + (y - cy) * ca) for x, y in pts]


def reais(v):
    s = f"{abs(int(round(v))):,}".replace(",", ".")
    return ("-R$ " if v < 0 else "R$ ") + s


# ------------------------------------------------------------------ estrutura
class Raia:
    def __init__(self, k, nome, cor, cena, falas, final, progresso, fala_x=500,
                 rotulo=None, carimbo=None, faixa=None, cor_barra=None, som=None):
        self.k, self.nome, self.cor, self.cena = k, nome, cor, cena
        self.falas, self.final, self.progresso, self.fala_x = falas, final, progresso, fala_x
        self.rotulo = rotulo or (lambda t, pr: f"{int(round(pr))}%")
        self.carimbo = carimbo      # "x", "v" ou None
        self.faixa = faixa          # "vencedor" (fundo + confete), "virada" (fundo piscando) ou None
        self.cor_barra = cor_barra  # f(t) -> cor, opcional
        self.som = som             # som da revelacao (padrao: pelo carimbo/faixa)


class Quiz:
    def __init__(self, nome, titulo1, titulo2, destaque, cor_destaque, tag, raias, ordem_revela,
                 relogio, sub_fim, cor_fim=AMARELO, pergunta="E VOCÊ, QUAL DESSES É?",
                 T0=0.8, passo=1.0, passos=21, dur=30.5, sons_extra=(), acorde_fim=True):
        self.nome, self.titulo1, self.titulo2 = nome, titulo1, titulo2
        self.destaque, self.cor_destaque, self.tag = destaque, cor_destaque, tag
        self.raias = raias
        self.relogio = relogio      # f(passo) -> (antes, numero, depois)
        self.sub_fim, self.cor_fim, self.pergunta = sub_fim, cor_fim, pergunta
        self.T0, self.passo, self.passos, self.dur = T0, passo, passos, dur
        self.T_FIM = T0 + passos * passo
        self.revela = {k: self.T_FIM + 0.4 + 1.2 * i for i, k in enumerate(ordem_revela)}
        self.T_PERGUNTA = self.T_FIM + 0.4 + 1.2 * len(ordem_revela) + 0.2
        self.sons_extra = list(sons_extra)
        self.acorde_fim = acorde_fim

    def passo_em(self, t):
        if t < self.T0:
            return 0
        return min(self.passos, int((t - self.T0) / self.passo))

    def r(self, t):
        return cl((t - self.T0) / (self.T_FIM - self.T0))


# ------------------------------------------------------------------ objetos de cena
def cama(dn, chao, cor=(110, 90, 170)):
    dn.rounded_rectangle([300, chao - 58, 590, chao - 30], 10, outline=cor, width=5)
    dn.rounded_rectangle([588, chao - 115, 606, chao - 8], 6, outline=cor, width=5)
    dn.rounded_rectangle([286, chao - 82, 302, chao - 8], 6, outline=cor, width=5)
    dn.ellipse([545, chao - 76, 586, chao - 58], outline=(170, 170, 200), width=4)


def criado_mudo(dn, chao, t, tocando=False):
    madeira = (150, 100, 55)
    dn.rectangle([615, chao - 70, 685, chao], outline=madeira, width=5)
    dx = 3 * math.sin(2 * math.pi * 30 * t) if tocando else 0
    cx, cy = 650 + dx, chao - 92
    cor = (235, 235, 245)
    dn.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], outline=cor, width=4)
    for bx in (-13, 13):
        dn.ellipse([cx + bx - 7, cy - 27, cx + bx + 7, cy - 13], fill=cor)
    dn.line([(cx, cy), (cx, cy - 11)], fill=cor, width=3)
    dn.line([(cx, cy), (cx + 8, cy + 3)], fill=cor, width=3)
    dn.line([(cx - 10, cy + 16), (cx - 14, cy + 22)], fill=cor, width=3)
    dn.line([(cx + 10, cy + 16), (cx + 14, cy + 22)], fill=cor, width=3)
    if tocando:
        for i, a in enumerate((-60, -30, 30, 60)):
            r0, r1 = 30, 42 + 4 * math.sin(2 * math.pi * 12 * t + i)
            ar = math.radians(a - 90)
            seg(dn, (cx + r0 * math.cos(ar), cy + r0 * math.sin(ar)),
                (cx + r1 * math.cos(ar), cy + r1 * math.sin(ar)), (255, 230, 120), 4)


def sofa(dn, chao):
    roxo, roxo2 = (105, 82, 180), (72, 58, 130)
    dn.rounded_rectangle([345, chao - 125, 665, chao - 68], 16, outline=roxo2, width=5)
    dn.rounded_rectangle([330, chao - 68, 680, chao - 30], 14, outline=roxo, width=5)
    dn.rounded_rectangle([300, chao - 100, 352, chao - 30], 14, outline=roxo, width=5)
    dn.rounded_rectangle([658, chao - 100, 710, chao - 30], 14, outline=roxo, width=5)
    for x in (345, 665):
        dn.line([(x, chao - 30), (x, chao)], fill=roxo2, width=5)


def tv(dn, chao, ligada=False, t=0.0):
    c = (120, 125, 150)
    dn.rectangle([705, chao - 75, 815, chao], outline=c, width=5)
    dn.rounded_rectangle([690, chao - 165, 830, chao - 80], 8, outline=c, width=5)
    if ligada:
        k = 0.8 + 0.2 * math.sin(2 * math.pi * 9 * t)
        dn.rectangle([702, chao - 153, 818, chao - 92], fill=tuple(int(v * k) for v in (110, 150, 210)))


def mesa(dn, chao, x0=500, x1=720, alt=60):
    madeira = (150, 100, 55)
    dn.line([(x0, chao - alt), (x1, chao - alt)], fill=madeira, width=6)
    for x in (x0 + 15, x1 - 15):
        dn.line([(x, chao - alt), (x, chao)], fill=madeira, width=5)


def banquinho(dn, chao, x=466):
    madeira = (150, 100, 55)
    dn.line([(x - 28, chao - 38), (x + 28, chao - 38)], fill=madeira, width=5)
    for dx in (-23, 23):
        dn.line([(x + dx, chao - 38), (x + dx, chao)], fill=madeira, width=4)


def bandeira(dn, mao, t, cor1, cor2):
    hx, hy = mao
    px, py = hx + 10, hy - 70
    dn.line([(hx - 3, hy + 22), (px, py)], fill=(200, 200, 210), width=5)
    topo, base = [], []
    for i in range(11):
        u = i / 10
        off = 7 * math.sin(2 * math.pi * 1.6 * t - u * 4) * u
        topo.append((px + 100 * u, py + off))
        base.append((px + 100 * u, py + 50 + off))
    dn.polygon(topo + base[::-1], fill=cor1)
    f1 = [(x, y + 20) for x, y in topo]
    f2 = [(x, y + 30) for x, y in topo]
    dn.polygon(f1 + f2[::-1], fill=cor2)


def zzz(neon, cab, t, cor):
    for i in range(3):
        ph = (t * 0.55 + i / 3) % 1
        a = math.sin(math.pi * ph)
        g.colar(neon, g.txt("Z", F_Z, cor), cab[0] + 14 + 26 * ph, cab[1] - 22 - 60 * ph, 0.5 + 0.6 * ph, a)


def p_dormindo(t):
    """deitado de barriga pra cima, cabeca para a direita (travesseiro)"""
    b = 2 * math.sin(2 * math.pi * 0.3 * t)
    return espelha(dict(t=-80, h=-10, uae=100, fae=80 + b, uad=110, fad=70, the=98, she=92, thd=101, shd=95))


def p_zumbi(t):
    s = math.sin(2 * math.pi * 0.7 * t)
    return dict(t=6 + 3 * s, h=15, uae=92 + 4 * s, fae=95, uad=88 - 4 * s, fad=92,
                the=2 + 8 * s, she=0 + 6 * s, thd=2 - 8 * s, shd=0 - 6 * s)


# ------------------------------------------------------------------ desenho
def _linha(base, neon, pecas, cy, larg_max=1010, gap=24):
    """pecas: [(texto, fonte, cor, brilha)] lado a lado, mesma linha de base; encolhe se precisar"""
    ims = [g.txt(s, f, c) for s, f, c, _ in pecas]
    larg = sum(i.width for i in ims) + gap * (len(ims) - 1)
    esc = min(1.0, larg_max / larg)
    x = W / 2 - larg * esc / 2
    hmax = max(i.height for i in ims)
    for (s, f, c, brilha), im in zip(pecas, ims):
        cx = x + im.width * esc / 2
        y = cy + (hmax - im.height) * esc / 2
        if brilha:
            g.brilho(base, neon, s, f, c, cx, y, esc, forca=0.45)
        else:
            g.colar(base, im, cx, y, esc)
        x += (im.width + gap) * esc


def _subtitulo(base, neon, q, t):
    if t < q.T_FIM:
        k = q.passo_em(t)
        antes, num, depois = q.relogio(k)
        t_troca = q.T0 + k * q.passo
        esc_n = 1.0 + 0.3 * (1 - sai((t - t_troca) / 0.3)) if t >= q.T0 else 1.0
        pecas = [(s, c, s is num) for s, c in ((antes, CINZA), (num, AMARELO), (depois, CINZA)) if s]
        ims = [g.txt(s, g.F_SUB, c) for s, c, _ in pecas]
        gap = 16
        larg = sum(i.width for i in ims) + gap * (len(ims) - 1)
        esc = min(1.0, 1010 / larg)
        x = W / 2 - larg * esc / 2
        hmax = max(i.height for i in ims)
        for (s, c, eh_num), im in zip(pecas, ims):
            cx = x + im.width * esc / 2
            y = 288 + (hmax - im.height) * esc / 2
            if eh_num:
                g.brilho(base, neon, s, g.F_SUB, c, cx, y, esc * esc_n)
            else:
                g.colar(base, im, cx, y, esc)
            x += (im.width + gap) * esc
    elif t < q.T_PERGUNTA:
        esc = min(1.0, 1010 / g.txt(q.sub_fim, g.F_SUB, q.cor_fim).width)
        g.brilho(base, neon, q.sub_fim, g.F_SUB, q.cor_fim, W / 2, 288, pop(t, q.T_FIM, 0.35) * esc)
    else:
        e = pop(t, q.T_PERGUNTA, 0.35) * (1 + 0.04 * math.sin(2 * math.pi * 1.5 * (t - q.T_PERGUNTA)))
        g.brilho(base, neon, q.pergunta, g.F_SUB, (255, 255, 255), W / 2, 288, e, forca=0.35)


def _fala(r, q, t):
    tr = q.revela[r.k]
    if t >= tr:
        return r.final, tr, 1.0
    for i, (ti, s) in enumerate(r.falas):
        prox = r.falas[i + 1][0] if i + 1 < len(r.falas) else 1e9
        tf = min(ti + 3.0, prox, tr)
        if ti <= t < tf:
            return s, ti, cl((tf - t) / 0.2)
    return None


_rng = np.random.default_rng(7)
_PALETA = [(255, 210, 63), (77, 163, 255), (179, 107, 255), (255, 90, 79), (80, 255, 140), (255, 255, 255)]
_CONF = [dict(vx=_rng.uniform(-420, 420), vy=_rng.uniform(-650, -300), rot=_rng.uniform(0, 360),
              vr=_rng.uniform(-500, 500), w=_rng.uniform(9, 17), h=_rng.uniform(5, 9),
              cor=_PALETA[int(_rng.integers(0, len(_PALETA)))], dx=_rng.uniform(-60, 60)) for _ in range(90)]


def _confete(dn, t, t0, y0, x0=490):
    tau = t - t0
    if tau < 0 or tau > 5:
        return
    yc = y0 + CHAO - 150
    for c in _CONF:
        x = x0 + c["dx"] + c["vx"] * tau
        y = yc + c["vy"] * tau + 750 * tau * tau
        if y > y0 + ALT - 8 or y < y0 + 60:
            continue
        a = math.radians(c["rot"] + c["vr"] * tau)
        ca, sa = math.cos(a), math.sin(a)
        hw, hh = c["w"] / 2, c["h"] / 2 * abs(math.cos(a * 1.7))
        dn.polygon([(x + ca * px - sa * py, y + sa * px + ca * py)
                    for px, py in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))], fill=c["cor"])


def quadro(q, t):
    base = g.BG.copy()
    neon = Image.new("RGB", (W, H), (0, 0, 0))
    db, dn = ImageDraw.Draw(base), ImageDraw.Draw(neon)
    _linha(base, neon, [(q.titulo1, g.F_TIT, BRANCO, False)], 108)
    pecas = ([(q.titulo2, g.F_TIT, BRANCO, False)] if q.titulo2 else []) + [(q.destaque, g.F_TIT, q.cor_destaque, True)]
    _linha(base, neon, pecas, 205)
    _subtitulo(base, neon, q, t)
    for i, r in enumerate(q.raias):
        y0 = TOPO + i * ALT
        chao = y0 + CHAO
        cor = r.cor
        tr = q.revela[r.k]
        if r.faixa and t >= tr:
            a = suave((t - tr) / 0.35)
            if r.faixa == "virada":
                a *= 0.75 + 0.25 * math.sin(2 * math.pi * 3 * t)
            db.rectangle([0, y0 + 2, W, y0 + ALT - 2], fill=tuple(int(9 + v * 0.11 * a) for v in cor))
        db.line([(40, y0), (W - 40, y0)], fill=(30, 30, 40), width=2)
        db.line([(150, chao), (930, chao)], fill=(34, 34, 44), width=3)
        dn.ellipse([58, y0 + 24, 74, y0 + 40], fill=cor)
        g.colar(neon, g.txt(r.nome, g.F_LAB, cor), 88, y0 + 32, ancora="e")
        pr = r.progresso(t)
        rot = r.rotulo(t, pr)
        rot, cor_rot = rot if isinstance(rot, tuple) else (rot, (240, 240, 245))
        im_rot = g.txt(rot, g.F_PCT, cor_rot)
        g.colar(base, im_rot, 692, y0 + 32, ancora="d")
        if q.tag:
            g.colar(base, g.txt(q.tag, F_TAG, (115, 115, 130)), 692 - im_rot.width - 10, y0 + 33, ancora="d")
        db.rounded_rectangle([710, y0 + 24, 1020, y0 + 40], 8, fill=(36, 36, 46))
        if pr > 0.4:
            cb = r.cor_barra(t) if r.cor_barra else cor
            dn.rounded_rectangle([710, y0 + 24, 710 + max(16, 310 * min(pr, 100) / 100), y0 + 40], 8, fill=cb)
        r.cena(dn, neon, t, chao, cor, q)
        if t >= tr and r.carimbo:
            e = pop(t, tr, 0.3)
            if r.carimbo == "x":
                g.xis(dn, 935, y0 + 205, e)
            else:
                g.certo(dn, 935, y0 + 215, e)
        f = _fala(r, q, t)
        if f:
            s, ti, alfa = f
            larg = g.txt(s, g.F_FALA, cor).width
            ajuste = min(1.0, 960 / larg)
            x = r.fala_x
            x = min(max(x, 60 + larg * ajuste / 2), W - 60 - larg * ajuste / 2)
            g.brilho(base, neon, s, g.F_FALA, mistura(cor, 0.35), x, y0 + 86, pop(t, ti) * ajuste, alfa, forca=0.5)
        if r.faixa == "vencedor":
            _confete(dn, t, tr, y0)
    db.line([(40, TOPO + 4 * ALT), (W - 40, TOPO + 4 * ALT)], fill=(30, 30, 40), width=2)
    return g.compor(base, neon)


# ------------------------------------------------------------------ sons
SR = g.SR


def _apito(dur, vol=0.22):
    n = int(SR * dur)
    tt = np.arange(n) / SR
    f = 2900 + 160 * np.sin(2 * np.pi * 38 * tt)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR)
    return vol * s * np.minimum(1, tt / 0.01) * np.minimum(1, (dur - tt) / 0.04)


def _alarme(dur=1.0, vol=0.16):
    n = int(SR * dur)
    tt = np.arange(n) / SR
    f = np.where(np.sin(2 * np.pi * 16 * tt) > 0, 2600, 2100)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR)
    porta = (np.sin(2 * np.pi * 4 * tt) > -0.3).astype(float)
    return vol * s * porta * np.minimum(1, (dur - tt) / 0.03)


def _som(nome):
    """lista de (atraso, amostras)"""
    T = g.s_tom
    if nome == "tique":
        return [(0, T(1900, 1700, 0.05, 0.22, dec=70)), (0, g.s_ruido(0.015, 0.06, 250, seed=3, passa_alta=True))]
    if nome == "pop":
        return [(0, T(450, 1000, 0.1, 0.26, dec=28))]
    if nome == "erro":
        return [(0, T(160, 125, 0.4, 0.26, "qua", dec=5))]
    if nome == "uhoh":
        return [(0, T(392, 392, 0.22, 0.2, "tri", dec=6)), (0.2, T(330, 320, 0.45, 0.2, "tri", dec=4))]
    if nome == "vitoria":
        return [(0.08 * i, T(f, f, 0.6, 0.2, dec=4)) for i, f in enumerate((523, 659, 784, 1047))] + \
               [(0.1, g.s_ruido(0.9, 0.05, 4, seed=9, passa_alta=True))]
    if nome == "festa":
        return [(0.07 * i, T(f, f, 0.4, 0.18, dec=6)) for i, f in enumerate((523, 659, 784))]
    if nome == "drama":
        return [(-0.25, g.s_whoosh(0.5, 0.25))] + \
               [(0.26 * i, T(f, f * 0.99, d, 0.2, "qua", dec=2.5, ataque=0.01))
                for i, (f, d) in enumerate([(220, 0.22), (208, 0.22), (165, 1.0)])]
    if nome == "fracasso":
        return [(0.3 * i, T(f, f * 0.985, d, 0.2, "tri", dec=2.5, ataque=0.02))
                for i, (f, d) in enumerate([(392, 0.28), (370, 0.28), (349, 0.28), (330, 0.8)])]
    if nome == "apito":
        return [(0, _apito(0.16)), (0.25, _apito(0.7))]
    if nome == "alarme":
        return [(0, _alarme(1.0))]
    if nome == "soneca":
        return [(0, _alarme(0.5))]
    if nome == "moeda":
        return [(0, T(1800, 1800, 0.08, 0.18, dec=30)), (0.07, T(2400, 2400, 0.25, 0.18, dec=12))]
    if nome == "caixa":
        return [(0, g.s_ruido(0.06, 0.12, 40, seed=5, passa_alta=True)),
                (0.05, T(2000, 2000, 0.5, 0.15, dec=6)), (0.05, T(2600, 2600, 0.5, 0.12, dec=6))]
    if nome == "whoosh":
        return [(0, g.s_whoosh())]
    raise ValueError(nome)


def _efeitos(q, caminho):
    buf = np.zeros(int(SR * (q.dur + 0.8)))

    def add(t, nome):
        for atraso, s in _som(nome):
            i = int(max(0, t + atraso) * SR)
            j = min(len(buf), i + len(s))
            if j > i:
                buf[i:j] += s[: j - i]

    for k in range(1, q.passos):
        add(q.T0 + k * q.passo, "tique")
    for r in q.raias:
        for ti, _ in r.falas:
            add(ti, "pop")
        tr = q.revela[r.k]
        som = r.som or ("drama" if r.faixa == "virada" else "vitoria" if r.carimbo == "v"
                        else "erro" if r.carimbo == "x" else "uhoh")
        add(tr, som)
    add(q.T_FIM - 0.3, "whoosh")
    if q.acorde_fim:
        for f in (784, 988, 1175):
            s = g.s_tom(f, f, 0.7, 0.12, dec=4)
            i = int(q.T_FIM * SR)
            buf[i:i + len(s)] += s[: len(buf) - i]
    for t, nome in q.sons_extra:
        add(t, nome)
    add(q.T_PERGUNTA, "pop")
    buf *= 0.7 / (np.abs(buf).max() + 1e-9)
    with wave.open(caminho, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((buf * 32767).astype(np.int16).tobytes())


# ------------------------------------------------------------------ rodar
def rodar(q):
    args = sys.argv[1:]
    if args and args[0] == "--quadros":
        os.makedirs(os.path.join(AQUI, "quadros"), exist_ok=True)
        for s in args[1:]:
            t = float(s)
            p = os.path.join(AQUI, "quadros", f"{q.nome}_{t:05.2f}.png")
            Image.fromarray(quadro(q, t)).resize((W // 2, H // 2), Image.LANCZOS).save(p)
            print(p)
        return
    os.makedirs(os.path.join(AQUI, "render"), exist_ok=True)
    wav = os.path.join(AQUI, "render", f"{q.nome}.wav")
    _efeitos(q, wav)
    saida = os.path.join(AQUI, "render", f"{q.nome}.mp4")
    cmd = [g.achar_ffmpeg(), "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", wav, "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", saida]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(q.dur * FPS)
    ini = time.time()
    for i in range(n):
        proc.stdin.write(quadro(q, i / FPS).tobytes())
        if i % 150 == 0 and i:
            print(f"{q.nome}: {i}/{n} quadros, faltam ~{(time.time() - ini) / i * (n - i):.0f}s", flush=True)
    proc.stdin.close()
    proc.wait()
    print("pronto:", saida, "codigo", proc.returncode, flush=True)
