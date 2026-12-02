# -*- coding: utf-8 -*-
"""06/12 (ensaio) - QUEM TERMINA A FAXINA ANTES DA VISITA?"""
import math
from quiz_base import *

AZUL, AMAR, ROXO, VERM = (77, 163, 255), (255, 210, 63), (179, 107, 255), (255, 90, 79)


def cena_quarto(dn, neon, t, chao, cor, q):
    # caixas empilhando
    n = int(4 * cl(q.r(t)))
    for i in range(n):
        dn.rectangle([700, chao - 32 * (i + 1), 780, chao - 32 * i], outline=(150, 100, 55), width=4)
    tr = q.revela["J"]
    if t >= tr:
        p = g.p_mao_cabeca(t, 2.0)
    else:
        c = math.sin(2 * math.pi * 1.2 * t)
        p = dict(t=15, uae=50 + 20 * c, fae=40, uad=50 - 20 * c, fad=40, the=-6, she=-4, thd=6, shd=4)
    boneco(dn, esqueleto(pe_no_chao(p, chao, 520), p), cor)


def cena_perf(dn, neon, t, chao, cor, q):
    tr = q.revela["P"]
    dn.line([(620, chao - 60), (700, chao - 60)], fill=(150, 155, 175), width=5)
    c = math.sin(2 * math.pi * 0.8 * t)
    p = dict(t=6, uae=30 + 30 * c, fae=60 + 20 * c, uad=20, fad=30, the=-4, she=-2, thd=4, shd=2)
    if t >= tr:
        p = g.p_mao_cabeca(t, 1.0)
    boneco(dn, esqueleto(pe_no_chao(p, chao, 480), p), cor)
    dn.ellipse([740, chao - 40, 800, chao - 5], outline=(150, 155, 175), width=4)


def cena_musica(dn, neon, t, chao, cor, q):
    dn.rounded_rectangle([650, chao - 90, 760, chao], 8, outline=(150, 155, 175), width=5)
    dn.ellipse([680, chao - 70, 730, chao - 20], outline=AMAR, width=4)
    for i in range(3):
        ph = (t * 0.8 + i / 3) % 1
        dn.ellipse([770 + 30 * ph, chao - 110 - 50 * ph, 786 + 30 * ph, chao - 94 - 50 * ph],
                   fill=tuple(int(v * (1 - ph)) for v in AMAR))
    d = math.sin(2 * math.pi * 1.6 * t)
    p = dict(t=4 * d, uae=-30 + 25 * d, fae=-20, uad=40 - 25 * d, fad=30, the=-10 * d, she=-4, thd=10 * d, shd=4)
    if t >= q.revela["M"]:
        p = g.p_vitoria(t - q.revela["M"])[0]
    boneco(dn, esqueleto(pe_no_chao(p, chao, 480), p), cor)


def cena_deleg(dn, neon, t, chao, cor, q):
    banquinho(dn, chao, 480)
    if t >= q.revela["D"]:
        p = g.p_vitoria(t - q.revela["D"])[0]
    else:
        p = dict(t=0, uae=-10, fae=-5, uad=80, fad=20, the=-4, she=-2, thd=4, shd=2)
    boneco(dn, esqueleto(pe_no_chao(p, chao, 560), p), cor)


raias = [
    Raia("J", "JOGA NO QUARTO", VERM, cena_quarto,
         [(0.35, "ESCONDE TUDO NO QUARTO."), (7.0, "ESSA PORTA NINGUÉM ABRE."), (14.0, "LIMPINHO! NA APARÊNCIA.")],
         "A VISITA ABRIU A PORTA.", lambda t: 100 if t >= Q.revela["J"] else 100 * Q.r(t), fala_x=470,
         faixa="virada", rotulo=lambda t, pr: f"{int(pr)}%"),
    Raia("P", "PERFEICIONISTA", ROXO, cena_perf,
         [(1.6, "FALTA ALINHAR OS COPOS."), (8.4, "O RODAPÉ TÁ SUJO."), (15.5, "A VISITA CHEGOU?! AGORA?")],
         "AINDA NO RODAPÉ.", lambda t: 35 * Q.r(t), fala_x=470, carimbo="x"),
    Raia("M", "SÓ PÕE MÚSICA", AMAR, cena_musica,
         [(3.0, "SÓ CLIMA DE FAXINA."), (10.0, "ESSA MÚSICA É BOA!"), (17.0, "FALTA SÓ COMEÇAR.")],
         "DANÇOU A TARDE TODA.", lambda t: 8 * Q.r(t), fala_x=470, carimbo="x"),
    Raia("D", "DELEGADOR", AZUL, cena_deleg,
         [(4.6, "FILHO, PASSA O PANO."), (12.0, "EU SUPERVISIONO."), (18.5, "TÁ QUASE, EM ESPÍRITO.")],
         "CASA LIMPA. SEM SUAR.", lambda t: 100 * Q.r(t), fala_x=470, carimbo="v", faixa="vencedor"),
]


def relogio(k):
    m = 20 - k
    return ("FALTA", "1", "MINUTO PRA VISITA") if m == 1 else ("FALTAM", str(m), "MINUTOS PRA VISITA")


Q = Quiz("quiz-teste", "QUEM TERMINA A", "FAXINA ANTES", "DA VISITA?", AMAR, "LIMPO",
         raias, ["P", "M", "D", "J"], relogio, "TOC TOC! CHEGOU!", passo=1.0, passos=21,
         sons_extra=[(0.35, "pop")])

if __name__ == "__main__":
    rodar(Q)
