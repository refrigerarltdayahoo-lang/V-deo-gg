# -*- coding: utf-8 -*-
"""05/12 - QUEM CHEGA NO FIM DO MES COM DINHEIRO? (exemplo de tema com valores em R$)"""
import math
from quiz_base import *

VERM, ROXO, AMAR, AZUL = (255, 80, 80), (179, 107, 255), (255, 210, 63), (77, 163, 255)
SALARIO = 2000.0
CORES_SACOLA = [(255, 120, 160), (120, 200, 255), (255, 200, 90), (150, 255, 160), (220, 150, 255), (255, 150, 90)]


def sacola(dn, x, y, cor):
    dn.rectangle([x - 15, y - 18, x + 15, y + 18], fill=cor)
    dn.arc([x - 9, y - 30, x + 9, y - 10], 180, 360, fill=cor, width=4)


def saldo_gastador(t):
    return SALARIO * (1 - sai(Q.r(t) / 0.55))


def saldo_parcelador(t):
    v = SALARIO - 200 * Q.r(t)
    return v - 2340 * degrau(t, Q.revela["P"], 0.5)


def saldo_planilha(t):
    return SALARIO - (SALARIO - 340) * Q.r(t)


def n_pix(t):
    return max(0, int((t - Q.T0) / 0.45))


def saldo_pix(t):
    return max(12.0, SALARIO - 43 * n_pix(t))


def cena_gastador(dn, neon, t, chao, cor, q):
    n = int(7 * cl(q.r(t) / 0.6))
    for i in range(n):
        sacola(dn, 570 + 42 * (i % 5), chao - 20 - 40 * (i // 5), CORES_SACOLA[i % len(CORES_SACOLA)])
    pulo = 8 * abs(math.sin(2 * math.pi * 1.3 * t)) if t < q.revela["G"] else 0
    p = dict(t=0, uae=-35, fae=-30, uad=35, fad=30, the=-8, she=-5, thd=8, shd=5)
    if t >= q.revela["G"]:
        p = g.p_mao_cabeca(t, 1.2)
    j = esqueleto(pe_no_chao(p, chao, 470, pulo), p)
    boneco(dn, j, cor)
    if t < q.revela["G"]:
        sacola(dn, j["maoe"][0], j["maoe"][1] + 20, CORES_SACOLA[1])
        sacola(dn, j["maod"][0], j["maod"][1] + 20, CORES_SACOLA[0])


def cena_parcelador(dn, neon, t, chao, cor, q):
    madeira, cinza = (150, 100, 55), (150, 155, 175)
    dn.line([(560, chao - 85), (760, chao - 85)], fill=madeira, width=6)
    dn.line([(575, chao - 85), (575, chao)], fill=madeira, width=5)
    dn.line([(745, chao - 85), (745, chao)], fill=madeira, width=5)
    dn.rounded_rectangle([630, chao - 125, 668, chao - 87], 5, outline=cinza, width=4)
    dn.rectangle([637, chao - 119, 661, chao - 107], fill=(120, 255, 150))
    tr = q.revela["P"]
    if t >= tr:
        comp = min(260, 520 * (t - tr))
        dn.rectangle([636, chao - 87, 662, chao - 87 + comp * 0.33], fill=(235, 235, 240))
        if comp > 90:
            dn.rectangle([662, chao - 6, 662 + comp - 90, chao - 1], fill=(235, 235, 240))
        p = g.p_mao_cabeca(t, 2.0)
        boneco(dn, esqueleto(pe_no_chao(p, chao, 500), p), cor)
        return
    c = (t % 0.9) / 0.9
    k = math.sin(math.pi * c)
    p = dict(t=4, uae=-10, fae=-5, uad=60 + 25 * k, fad=80 + 15 * k, the=-6, she=-4, thd=6, shd=4)
    j = esqueleto(pe_no_chao(p, chao, 545), p)
    boneco(dn, j, cor)
    x, y = j["maod"]
    dn.rectangle([x - 2, y - 10, x + 24, y + 6], fill=(255, 200, 80))


def cena_planilha(dn, neon, t, chao, cor, q):
    mesa(dn, chao, 500, 720, 60)
    banquinho(dn, chao, 466)
    verde = (120, 255, 150)
    dn.line([(540, chao - 62), (650, chao - 62)], fill=(150, 155, 175), width=5)
    dn.polygon([(560, chao - 64), (640, chao - 64), (648, chao - 118), (568, chao - 118)], outline=(150, 155, 175))
    for i in range(1, 4):
        y = chao - 64 - 13.5 * i
        dn.line([(562 + 2 * i, y), (642 + 2 * i, y)], fill=verde, width=2)
    for x in (585, 610):
        dn.line([(x, chao - 64), (x + 8, chao - 118)], fill=verde, width=2)
    tr = q.revela["L"]
    if t < tr:
        w = math.sin(2 * math.pi * 5 * t)
        p = dict(t=10, h=8, uae=62, fae=52 + 8 * w, uad=70 - 5 * w, fad=60 + 10 * w, the=80, she=10, thd=84, shd=12)
        j = esqueleto((466, chao - 41), p)
    else:
        p, pulo = g.p_vitoria(t - tr)
        j = esqueleto(pe_no_chao(p, chao, 430, pulo), p)
    boneco(dn, j, cor)


def cena_pix(dn, neon, t, chao, cor, q):
    tr = q.revela["X"]
    if t >= tr:
        p = g.p_mao_cabeca(t, 1.5)
        boneco(dn, esqueleto(pe_no_chao(p, chao, 480), p), cor)
        return
    p = dict(t=0, h=12, uae=-10, fae=-5, uad=75, fad=150, the=-6, she=-4, thd=6, shd=4)
    j = esqueleto(pe_no_chao(p, chao, 480), p)
    boneco(dn, j, cor)
    x, y = j["maod"]
    dn.rounded_rectangle([x - 6, y - 20, x + 14, y + 14], 4, fill=(170, 215, 255))
    if q.T0 <= t < q.T_FIM:
        fase = ((t - q.T0) % 0.45) / 0.45
        for i in range(3):
            ph = (fase + i / 3) % 1
            cx, cy = x + 30 + 220 * ph, y - 10 - 40 * math.sin(math.pi * ph)
            a = 1 - ph
            r = 9
            dn.ellipse([cx - r, cy - r, cx + r, cy + r], fill=tuple(int(v * a) for v in (255, 210, 63)))


def rot_reais(saldo_fn):
    def f(t, pr):
        v = saldo_fn(t)
        return (reais(v), (255, 90, 90)) if v < 0 else reais(v)
    return f


def barra_parcelador(t):
    if t >= Q.revela["P"]:
        return (255, 60, 60) if int(t * 8) % 2 else (255, 255, 255)
    return ROXO


raias = [
    Raia("G", "GASTADOR", VERM, cena_gastador,
         [(0.35, "TAVA NA PROMOÇÃO!"), (5.4, "É SÓ UM LANCHINHO."), (11.6, "QUANTO EU TENHO? MELHOR NÃO VER.")],
         "R$ 0. EMPRESTA 20?", lambda t: 100 * saldo_gastador(t) / SALARIO, fala_x=470,
         rotulo=rot_reais(saldo_gastador), carimbo="x"),
    Raia("P", "PARCELADOR", ROXO, cena_parcelador,
         [(1.7, "EM 12X SEM JUROS!"), (8.2, "É SÓ 89 POR MÊS."), (15.2, "TÔ RICO, OLHA O SALDO!")],
         "CHEGOU A FATURA: R$ 2.340.",
         lambda t: 100 if t >= Q.revela["P"] else 100 * saldo_parcelador(t) / SALARIO, fala_x=470,
         rotulo=rot_reais(saldo_parcelador), faixa="virada", cor_barra=barra_parcelador),
    Raia("L", "PLANILHA", AMAR, cena_planilha,
         [(3.0, "ANOTEI ATÉ O CAFEZINHO."), (9.8, "MARMITA DE NOVO. TÁ ÓTIMO."), (17.0, "CONFERI A PLANILHA 3 VEZES.")],
         "SOBROU R$ 340.", lambda t: 100 * saldo_planilha(t) / SALARIO, fala_x=480,
         rotulo=rot_reais(saldo_planilha), carimbo="v", faixa="vencedor"),
    Raia("X", "PIX PRA TUDO", AZUL, cena_pix,
         [(4.6, "PIX DE 5 PRO PIPOQUEIRO."), (12.4, "RACHA A CONTA? MANDA PIX."), (19.2, "SÓ MAIS UM PIX DE 3.")],
         "47 PIX? QUEM FOI?", lambda t: 100 * saldo_pix(t) / SALARIO, fala_x=470,
         rotulo=rot_reais(saldo_pix), carimbo="x"),
]


def relogio(k):
    d = 20 - k
    return ("FALTA", "1", "DIA PRO SALÁRIO") if d == 1 else ("FALTAM", str(d), "DIAS PRO SALÁRIO")


Q = Quiz("quiz-05-fim-do-mes", "QUEM CHEGA NO FIM", "DO MÊS COM", "DINHEIRO?", VERDE, "SALDO",
         raias, ["G", "X", "L", "P"], relogio, "DIA DO PAGAMENTO!", cor_fim=VERDE,
         passo=1.05, passos=20,
         sons_extra=[(0.35, "caixa"), (5.4, "caixa"), (4.6, "moeda"), (12.4, "moeda"), (19.2, "moeda")])

if __name__ == "__main__":
    rodar(Q)
