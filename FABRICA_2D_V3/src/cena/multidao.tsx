import React from "react";
import { Cam, camada } from "../motor/camera";
import { EstadoAtor, Expr, Braco } from "../motor/fisica";
import { Personagem, Visual } from "../motor/Personagem";
import { sorteio } from "../motor/tempo";
import { SombraChao } from "../motor/argila";

// Multidao de fundo (Fabrica 2D v3): fileiras de personagens atras da acao, sem fisica, com respiracao,
// piscada e boca. Use no "fundo" do Palco, depois da parede e do chao.
const PELES = ["#f1c9a5", "#d9a27a", "#a86c46", "#7a4b33", "#e8b993", "#c98d5f"];
const CABELOS = ["#2a1a14", "#5a3a22", "#e2c06a", "#1c1410", "#8a4b2a", "#3a2a22"];
const PENTEADOS: Visual["penteado"][] = ["curto", "longo", "topete", "rabo", "curto", "cacheado", "longo", "coque"];

export const Multidao: React.FC<{
  cam: Cam;
  t: number; // segundos reais
  de: number; // x inicial (m)
  ate: number; // x final (m)
  p?: number; // profundidade (0,5 longe, 0,85 perto)
  passo?: number; // espaco entre pessoas (m)
  uniforme?: Partial<Visual>; // roupa igual para todos (ex.: escola)
  cara?: Expr;
  braco?: Braco;
  canta?: boolean; // todo mundo mexe a boca
  olha?: number; // x para onde olham (m)
  semente?: string;
}> = ({ cam, t, de, ate, p = 0.75, passo = 0.75, uniforme, cara = "neutro", braco = "solto", canta, olha, semente = "m" }) => {
  const gente: React.ReactNode[] = [];
  for (let i = 0, x = de; x <= ate; i++, x += passo) {
    const r = (k: number) => sorteio(semente, i * 7 + k);
    const v: Visual = {
      pele: PELES[Math.floor(r(1) * PELES.length)],
      cabelo: CABELOS[Math.floor(r(2) * CABELOS.length)],
      penteado: PENTEADOS[Math.floor(r(3) * PENTEADOS.length)],
      camisa: "#f4f4f2",
      calca: "#2d3550",
      manga: "curta",
      gola: "#2f5fb0",
      estampa: "#2f5fb0",
      ...uniforme,
      ...(r(4) > 0.85 ? { bone: "#d9433a" } : {}),
    };
    const giro = olha === undefined ? (r(5) - 0.5) * 0.4 : Math.max(-0.6, Math.min(0.6, (olha - x) * 0.25));
    const e: EstadoAtor = {
      x, y: 0, a: 0, vx: 0, vy: 0, chao: true, olha: giro >= 0 ? 1 : -1, giro, passo: 0, ritmo: 0, pose: "em_pe", assentoY: 0,
      segura: null, amassa: 0, esforco: 0, cara, braco: r(6) > 0.5 ? braco : "solto", bracoAntes: "solto", bracoK: 1, pegaK: 0, olhar: "frente",
    };
    const esc = 0.82 + r(8) * 0.2;
    const boca = canta ? 0.3 + 0.7 * Math.abs(Math.sin(t * 6 + i)) : -1;
    gente.push(
      <g key={i} transform={`translate(${(x + (r(9) - 0.5) * 0.2) * 100} 0) scale(${esc})`}>
        <SombraChao x={0} y={0} w={80} op={0.2} />
        <Personagem v={v} e={e} t={t + i * 0.7} id={`${semente}${i}`} boca={boca} esc={esc} />
      </g>,
    );
  }
  return <g transform={camada(cam, p)}>{gente}</g>;
};
