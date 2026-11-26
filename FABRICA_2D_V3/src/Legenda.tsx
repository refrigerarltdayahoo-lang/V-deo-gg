import React from "react";
import { fontFamily } from "./fontes";
import { FalaRoteiro, falaEm } from "./motor3/tempo";

// Legenda grande, com contorno, uma cor por personagem. A palavra entra com um pulinho.
export const CORES: Record<string, string> = {
  branco: "#ffffff",
  azul: "#5fd3ff",
  laranja: "#ffa04a",
  verde: "#7be08a",
  rosa: "#ff9ccc",
  lilas: "#cdb0ff",
  amarelo: "#ffd94a",
  vermelho: "#ff6b5e",
};

export const Legenda: React.FC<{ falas: FalaRoteiro[]; T: number; y?: number }> = ({ falas, T, y = 1610 }) => {
  const f = falaEm(falas, T);
  if (!f) return null;
  const k = Math.min(1, (T - f.de) / 0.13);
  const s = 0.84 + 0.16 * (1 - Math.pow(1 - k, 3));
  return (
    <div
      style={{
        position: "absolute",
        left: 100,
        width: 880,
        top: y,
        transform: `translateY(-50%) scale(${s})`,
        textAlign: "center",
        fontFamily,
        fontWeight: 800,
        fontSize: 78,
        lineHeight: 1.1,
        letterSpacing: -0.5,
        textWrap: "balance",
        color: CORES[f.quem] ?? "#ffffff",
        WebkitTextStroke: "18px #141320",
        paintOrder: "stroke fill",
        textShadow: "0 7px 0 rgba(0,0,0,0.45)",
      }}
    >
      {f.texto}
    </div>
  );
};

// Etiqueta do alto a esquerda (nome da serie ou parte).
export const Etiqueta: React.FC<{ texto: string; cor?: string }> = ({ texto, cor = "#ff5a5f" }) => (
  <div
    style={{
      position: "absolute",
      left: 84,
      top: 150,
      transform: "rotate(-3deg)",
      background: cor,
      color: "#fff",
      fontFamily,
      fontWeight: 800,
      fontSize: 50,
      padding: "8px 26px 12px",
      borderRadius: 26,
      boxShadow: "0 8px 0 rgba(0,0,0,0.25), inset 0 -6px 0 rgba(0,0,0,0.15), inset 0 5px 0 rgba(255,255,255,0.25)",
    }}
  >
    {texto}
  </div>
);

// Etiqueta do alto a direita (lugar, hora, capitulo).
export const EtiquetaDireita: React.FC<{ texto: string; cor?: string }> = ({ texto, cor = "#2d3150" }) => (
  <div
    style={{
      position: "absolute",
      right: 84,
      top: 156,
      background: cor,
      color: "#fff",
      fontFamily,
      fontWeight: 800,
      fontSize: 42,
      padding: "8px 24px 11px",
      borderRadius: 24,
      boxShadow: "0 7px 0 rgba(0,0,0,0.22), inset 0 -5px 0 rgba(0,0,0,0.15), inset 0 4px 0 rgba(255,255,255,0.2)",
    }}
  >
    {texto}
  </div>
);
