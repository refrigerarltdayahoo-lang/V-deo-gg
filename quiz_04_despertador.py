# -*- coding: utf-8 -*-
"""04/12 - QUEM ACORDA NO 1o DESPERTADOR? (exemplo de tema)"""
import math
from quiz_base import *

AZUL, AMAR, ROXO, VERM = (77, 163, 255), (255, 210, 63), (179, 107, 255), (255, 90, 79)
T_ALARME = 0.8 + 9 * 1.0                     # 06:00
SONECAS = [T_ALARME + 3.0 * i for i in range(4)]   # 06:00 e as sonecas de 15 em 15 min


def tocando_soneca(t):
    return any(s <= t < s + 0.5 for s in SONECAS)


def cena_soneca(dn, neon, t, chao, cor, q):
    cama(dn, chao)
    criado_mudo(dn, chao, t, tocando_soneca(t))
    p = p_dormindo(t)
    for s in SONECAS:
        if s <= t < s + 0.6:
            k = math.sin(math.pi * (t - s) / 0.6)
            p["uae"] = -100 + (75 + 100) * k
            p["fae"] = -80 + (100 + 80) * k
    j = esqueleto((500, chao - 66), p)
    boneco(dn, j, cor)
    if not tocando_soneca(t):
        zzz(neon, j["cab"], t, cor)


def cena_robo(dn, neon, t, chao, cor, q):
    cama(dn, chao)
    criado_mudo(dn, chao, t, T_ALARME <= t < T_ALARME + 0.2)
    if t < T_ALARME:
        j = esqueleto((500, chao - 66), p_dormindo(t))
        boneco(dn, j, cor)
        zzz(neon, j["cab"], t, cor)
        return
    if t < q.T_FIM:
        p, pulo = g.p_polichinelo(t, f=2.0)
    elif t < q.revela["R"]:
        p, pulo = g.p_em_pe(t), 0
    else:
        p, pulo = g.p_vitoria(t - q.revela["R"])
    boneco(dn, esqueleto(pe_no_chao(p, chao, 440, pulo), p), cor)


def cena_zumbi(dn, neon, t, chao, cor, q):
    cama(dn, chao)
    criado_mudo(dn, chao, t, T_ALARME <= t < T_ALARME + 1.2)
    dn.line([(820, chao - 230), (820, chao)], fill=(80, 80, 100), width=5)
    if t < T_ALARME + 0.5:
        j = esqueleto((500, chao - 66), p_dormindo(t))
        boneco(dn, j, cor)
        zzz(neon, j["cab"], t, cor)
        return
    x = 735 + 30 * math.sin(2 * math.pi * 0.25 * (t - T_ALARME))
    p = p_zumbi(t)
    j = esqueleto(pe_no_chao(p, chao, x), p)
    boneco(dn, j, cor)


T_DORME = 0.8 + 7.6


def cena_ansioso(dn, neon, t, chao, cor, q):
    cama(dn, chao)
    criado_mudo(dn, chao, t, T_ALARME <= t < T_ALARME + 3.0)
    tr = q.revela["A"]
    if t >= tr:
        p = g.p_mao_cabeca(t, tremor=2.0)
        boneco(dn, esqueleto(pe_no_chao(p, chao, 440), p), cor)
        return
    if t < T_DORME:
        olha = 20 + 15 * math.sin(2 * math.pi * 0.8 * t)
        p = espelha(dict(t=-8, h=-olha, uae=40, fae=110, uad=30, fad=100, the=90, she=92, thd=93, shd=95))
        j = esqueleto((545, chao - 64), p)
        boneco(dn, j, cor)
        return
    j = esqueleto((500, chao - 66), p_dormindo(t))
    boneco(dn, j, cor)
    zzz(neon, j["cab"], t, cor)


def relogio(k):
    m = 5 * 60 + 15 + 5 * k
    return "", f"{m // 60:02d}:{m % 60:02d}", "· DESPERTADOR ÀS 6:00"


def acordado_soneca(t):
    v = 0.0
    for s in SONECAS:
        if s <= t < s + 0.8:
            v = max(v, 15 * math.sin(math.pi * (t - s) / 0.8))
    return max(v, 10 * degrau(t, Q.revela["S"]))


raias = [
    Raia("S", "SONECA INFINITA", AZUL, cena_soneca,
         [(0.35, "AMANHÃ EU ACORDO CEDO."), (T_ALARME + 0.3, "SÓ MAIS 5 MINUTOS."),
          (T_ALARME + 3.3, "MAIS 5..."), (T_ALARME + 6.3, "ÚLTIMOS 5. JURO.")],
         "ACORDEI ÀS 7:40.", acordado_soneca, fala_x=470, carimbo="x"),
    Raia("R", "ROBÔ", AMAR, cena_robo,
         [(3.0, "MODO DESCANSO ATIVADO."), (T_ALARME + 0.6, "BOM DIA, MUNDO!"),
          (T_ALARME + 4.4, "JÁ FIZ 100 POLICHINELOS."), (T_ALARME + 8.2, "CAFÉ? NÃO PRECISO.")],
         "PRONTO ÀS 6:01.", lambda t: 100 * degrau(t, T_ALARME, 0.25), fala_x=470,
         carimbo="v", faixa="vencedor"),
    Raia("Z", "ZUMBI", ROXO, cena_zumbi,
         [(5.6, "ZZZ... CINCO MINUTINHOS..."), (T_ALARME + 1.4, "CAFÉ... CAFÉ..."),
          (T_ALARME + 5.7, "QUE DIA É HOJE?"), (T_ALARME + 9.4, "ESCOVEI O DENTE COM POMADA.")],
         "ACORDADO? DEFINE ACORDADO.", lambda t: 50 * sai((t - T_ALARME - 0.5) / 8) if t > T_ALARME + 0.5 else 0,
         fala_x=470),
    Raia("A", "ANSIOSO", VERM, cena_ansioso,
         [(1.6, "E SE O DESPERTADOR NÃO TOCAR?"), (4.4, "VOU CONFERIR DE NOVO."),
          (7.0, "SÓ VOU FECHAR O OLHO 1 MINUTINHO...")],
         "SÃO 8 HORAS?!", lambda t: 100 * (1 - degrau(t, T_DORME, 0.6)), fala_x=470, faixa="virada"),
]

Q = Quiz("quiz-04-despertador", "QUEM ACORDA NO", "1º", "DESPERTADOR?", AMAR, "ACORDADO",
         raias, ["S", "Z", "R", "A"], relogio, "07:00 · HORA DE SAIR!", passo=1.0, passos=21,
         sons_extra=[(T_ALARME, "alarme")] + [(s, "soneca") for s in SONECAS[1:]])

if __name__ == "__main__":
    rodar(Q)
