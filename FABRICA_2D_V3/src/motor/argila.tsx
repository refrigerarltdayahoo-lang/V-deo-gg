import React from "react";

// Fabrica 2D v3: estilo bloco. Cor chapada, topo um pouco mais claro e lado mais escuro, como um boneco 3D
// de faces planas. As sombras no chao e os feixes de luz dao a profundidade.

export const DefsArgila: React.FC = () => (
  <defs>
    <linearGradient id="ar-vol" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stopColor="#ffffff" stopOpacity={0.3} />
      <stop offset="0.42" stopColor="#ffffff" stopOpacity={0} />
      <stop offset="0.68" stopColor="#000000" stopOpacity={0} />
      <stop offset="1" stopColor="#000000" stopOpacity={0.22} />
    </linearGradient>
    <radialGradient id="ar-borda" cx="0.5" cy="0.45" r="0.64">
      <stop offset="0.6" stopColor="#000000" stopOpacity={0} />
      <stop offset="1" stopColor="#000000" stopOpacity={0.2} />
    </radialGradient>
    <radialGradient id="ar-brilho" cx="0.33" cy="0.2" r="0.55">
      <stop offset="0" stopColor="#ffffff" stopOpacity={0.36} />
      <stop offset="1" stopColor="#ffffff" stopOpacity={0} />
    </radialGradient>
    <linearGradient id="ar-lado" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stopColor="#ffffff" stopOpacity={0.12} />
      <stop offset="0.5" stopColor="#ffffff" stopOpacity={0} />
      <stop offset="1" stopColor="#000000" stopOpacity={0.16} />
    </linearGradient>
    <filter id="ar-b2" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation={2} />
    </filter>
    <filter id="ar-b5" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation={5} />
    </filter>
    <filter id="ar-b12" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation={12} />
    </filter>
    <filter id="ar-b30" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation={30} />
    </filter>
  </defs>
);

// ---------- cores ----------
const hex = (c: string) => {
  const h = c.replace("#", "");
  const n = h.length === 3 ? h.split("").map((x) => x + x).join("") : h;
  return [parseInt(n.slice(0, 2), 16), parseInt(n.slice(2, 4), 16), parseInt(n.slice(4, 6), 16)];
};
const paraHex = (r: number, g: number, b: number) =>
  "#" + [r, g, b].map((v) => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, "0")).join("");
// k > 0 clareia, k < 0 escurece (de -1 a 1)
export const tom = (cor: string, k: number) => {
  const [r, g, b] = hex(cor);
  return k >= 0 ? paraHex(r + (255 - r) * k, g + (255 - g) * k, b + (255 - b) * k) : paraHex(r * (1 + k), g * (1 + k), b * (1 + k));
};
export const misturaCor = (a: string, b: string, k: number) => {
  const x = hex(a);
  const y = hex(b);
  return paraHex(x[0] + (y[0] - x[0]) * k, x[1] + (y[1] - x[1]) * k, x[2] + (y[2] - x[2]) * k);
};

// ---------- formas (estilo bloco: cor chapada, topo claro, lado escuro) ----------
type Luz = { luz?: number };

// Bloco: retangulo de cor chapada, faixa clara no topo e lado direito mais escuro (lado = true).
export const Massa: React.FC<{ x: number; y: number; w: number; h: number; r?: number; cor: string; lado?: boolean } & Luz> = ({ x, y, w, h, r = 3, cor, lado, luz = 1 }) => {
  const rr = Math.min(r, 3, w / 2, h / 2);
  const W = Math.max(0.01, w);
  const H = Math.max(0.01, h);
  return (
    <g>
      <rect x={x} y={y} width={W} height={H} rx={rr} fill={cor} />
      <rect x={x} y={y} width={W} height={Math.min(H * 0.16, 7)} rx={rr} fill={tom(cor, 0.16)} opacity={luz} />
      {lado ? <rect x={x + W * 0.8} y={y} width={W * 0.2} height={H} rx={rr} fill={tom(cor, -0.2)} opacity={luz} /> : null}
      <rect x={x} y={y + H - Math.min(H * 0.1, 4)} width={W} height={Math.min(H * 0.1, 4)} fill={tom(cor, -0.18)} opacity={luz} />
    </g>
  );
};

export const Bolota: React.FC<{ cx: number; cy: number; rx: number; ry?: number; cor: string } & Luz> = ({ cx, cy, rx, ry, cor, luz = 1 }) => {
  const r2 = Math.max(0.01, ry ?? rx);
  return (
    <g>
      <ellipse cx={cx} cy={cy} rx={Math.max(0.01, rx)} ry={r2} fill={cor} />
      <ellipse cx={cx - rx * 0.2} cy={cy - r2 * 0.35} rx={rx * 0.55} ry={r2 * 0.4} fill={tom(cor, 0.14)} opacity={luz * 0.8} />
    </g>
  );
};

export const Forma: React.FC<{ d: string; cor: string; lado?: boolean } & Luz> = ({ d, cor, lado, luz = 1 }) => (
  <g>
    <path d={d} fill={cor} />
    {lado ? <path d={d} fill="url(#ar-lado)" opacity={luz} /> : null}
  </g>
);

// Sombra macia no chao (elipse borrada).
export const SombraChao: React.FC<{ x: number; y: number; w: number; op?: number; h?: number }> = ({ x, y, w, op = 0.28, h }) => (
  <ellipse cx={x} cy={y} rx={w / 2} ry={h ?? w * 0.11} fill="#1a2240" opacity={op} filter="url(#ar-b5)" />
);

// Sombra de canto (oclusao): mancha escura borrada.
export const Oclusao: React.FC<{ cx: number; cy: number; rx: number; ry: number; op?: number; filtro?: string }> = ({ cx, cy, rx, ry, op = 0.25, filtro = "url(#ar-b5)" }) => (
  <ellipse cx={cx} cy={cy} rx={rx} ry={ry} fill="#10142a" opacity={op} filter={filtro} />
);
