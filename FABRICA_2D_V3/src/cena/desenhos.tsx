import React from "react";
import { Bolota, Forma, Massa, Oclusao, tom } from "../motor/argila";
import { fontFamily } from "../fontes";

// Desenhos dos solidos e objetos. Cada desenho recebe a largura e a altura EM METROS (as mesmas da fisica)
// e desenha em centimetros, com a origem no meio da base e y para baixo (para cima e negativo).
// O tamanho do desenho e o tamanho da colisao: o que voce ve e o que bate.
export type PropsDesenho = { w: number; h: number; cor?: string; texto?: string; t?: number };
type D = React.FC<PropsDesenho>;

const MADEIRA = "#b9824f";
const PAPELAO = "#d6a66a";

const Texto: React.FC<{ x: number; y: number; s: number; cor: string; children: React.ReactNode; peso?: number }> = ({ x, y, s, cor, children, peso = 800 }) => (
  <text x={x} y={y} fontSize={s} fontWeight={peso} fill={cor} textAnchor="middle" fontFamily={fontFamily}>
    {children}
  </text>
);

// ---------- objetos soltos ----------
const caixa: D = ({ w, h, cor = PAPELAO, texto }) => {
  const W = w * 100;
  const H = h * 100;
  return (
    <g>
      <Massa x={-W / 2} y={-H} w={W} h={H} r={Math.min(W, H) * 0.1} cor={cor} lado />
      <rect x={-W * 0.09} y={-H} width={W * 0.18} height={H * 0.42} fill={tom(cor, 0.28)} opacity={0.9} />
      <rect x={-W / 2 + 2} y={-H * 0.58} width={W - 4} height={1.6} fill={tom(cor, -0.2)} opacity={0.5} />
      {texto ? <Texto x={0} y={-H * 0.22} s={Math.min(W * 0.2, H * 0.22)} cor={tom(cor, -0.55)}>{texto}</Texto> : null}
    </g>
  );
};
const presente: D = ({ w, h, cor = "#e8516b" }) => {
  const W = w * 100;
  const H = h * 100;
  return (
    <g>
      <Massa x={-W / 2} y={-H} w={W} h={H} r={W * 0.08} cor={cor} lado />
      <rect x={-W * 0.08} y={-H} width={W * 0.16} height={H} fill="#ffd45c" />
      <rect x={-W / 2} y={-H * 0.62} width={W} height={H * 0.14} fill="#ffd45c" />
      <Bolota cx={-W * 0.12} cy={-H - 6} rx={W * 0.14} ry={W * 0.08} cor="#ffd45c" />
      <Bolota cx={W * 0.12} cy={-H - 6} rx={W * 0.14} ry={W * 0.08} cor="#ffd45c" />
    </g>
  );
};
const bola: D = ({ w, cor = "#ef5a4c" }) => {
  const R = w * 50;
  return (
    <g>
      <Bolota cx={0} cy={-R} rx={R} cor={cor} />
      <path d={`M${-R} ${-R} Q0 ${-R * 0.55} ${R} ${-R}`} stroke="#ffffff" strokeWidth={R * 0.18} fill="none" opacity={0.85} />
      <circle cx={-R * 0.35} cy={-R * 1.4} r={R * 0.18} fill="#ffffff" opacity={0.45} />
    </g>
  );
};
const livro: D = ({ w, h, cor = "#4f7fd6" }) => {
  const W = w * 100;
  const H = h * 100;
  return (
    <g>
      <Massa x={-W / 2} y={-H} w={W} h={H} r={2} cor={cor} />
      <rect x={-W / 2 + 3} y={-H + 2} width={W - 6} height={H * 0.35} fill="#fff7e8" />
    </g>
  );
};
const mala: D = ({ w, h, cor = "#3d4f6e" }) => {
  const W = w * 100;
  const H = h * 100;
  return (
    <g>
      <path d={`M${-W * 0.18} ${-H} v-8 h${W * 0.36} v8`} stroke={tom(cor, -0.3)} strokeWidth={4} fill="none" />
      <Massa x={-W / 2} y={-H} w={W} h={H} r={8} cor={cor} lado />
      <rect x={-W / 2 + 6} y={-H * 0.55} width={W - 12} height={3} fill={tom(cor, 0.25)} />
    </g>
  );
};
const fruta: D = ({ w, cor = "#e5483d" }) => {
  const R = w * 50;
  return (
    <g>
      <Bolota cx={0} cy={-R} rx={R} cor={cor} />
      <rect x={-1} y={-R * 2 - 5} width={2.5} height={7} fill="#6b4a2b" />
      <ellipse cx={5} cy={-R * 2 - 2} rx={5} ry={2.5} fill="#5fae4f" />
    </g>
  );
};

// ---------- moveis e pecas paradas ----------
const mesa: D = ({ w, h, cor = MADEIRA }) => {
  const W = w * 100;
  const H = h * 100;
  return (
    <g>
      <Massa x={-W / 2 + 3} y={-H + 6} w={7} h={H - 6} r={3} cor={tom(cor, -0.12)} />
      <Massa x={W / 2 - 10} y={-H + 6} w={7} h={H - 6} r={3} cor={tom(cor, -0.12)} />
      <Massa x={-W / 2} y={-H} w={W} h={7} r={3} cor={cor} />
      <Oclusao cx={0} cy={-H + 9} rx={W * 0.42} ry={3} op={0.2} filtro="url(#ar-b2)" />
    </g>
  );
};
const cadeira: D = ({ w, h, cor = MADEIRA }) => {
  const W = w * 100;
  const H = h * 100;
  const a = H * 0.5;
  return (
    <g>
      <Massa x={-W / 2 + 1} y={-H} w={7} h={H - a} r={3} cor={tom(cor, -0.08)} />
      <Massa x={-W / 2 + 1} y={-H} w={W * 0.4} h={H * 0.18} r={4} cor={cor} />
      <Massa x={-W / 2 + 2} y={-a} w={5} h={a} r={2} cor={tom(cor, -0.15)} />
      <Massa x={W / 2 - 7} y={-a} w={5} h={a} r={2} cor={tom(cor, -0.15)} />
      <Massa x={-W / 2} y={-a - 3} w={W} h={6} r={3} cor={cor} />
    </g>
  );
};
const sofa: D = ({ w, h, cor = "#e2785a" }) => {
  const W = w * 100;
  const H = h * 100;
  return (
    <g>
      <Massa x={-W / 2 + 8} y={-H} w={W - 16} h={H * 0.6} r={16} cor={tom(cor, -0.06)} />
      <Massa x={-W / 2 + 12} y={-H * 0.9} w={W / 2 - 14} h={H * 0.4} r={12} cor={tom(cor, 0.06)} />
      <Massa x={2} y={-H * 0.9} w={W / 2 - 14} h={H * 0.4} r={12} cor={tom(cor, 0.06)} />
      <Massa x={-W / 2 + 6} y={-H * 0.5} w={W - 12} h={H * 0.42} r={10} cor={cor} />
      <Massa x={-W / 2} y={-H * 0.65} w={22} h={H * 0.6} r={11} cor={tom(cor, -0.03)} />
      <Massa x={W / 2 - 22} y={-H * 0.65} w={22} h={H * 0.6} r={11} cor={tom(cor, -0.03)} />
      <rect x={-W / 2 + 14} y={-7} width={6} height={7} rx={2} fill="#5b3b25" />
      <rect x={W / 2 - 20} y={-7} width={6} height={7} rx={2} fill="#5b3b25" />
    </g>
  );
};
const estante: D = ({ w, h, cor = MADEIRA }) => {
  const W = w * 100;
  const H = h * 100;
  return (
    <g>
      <Massa x={-W / 2} y={-H} w={W} h={H} r={4} cor={tom(cor, -0.35)} luz={0.5} />
      <Massa x={-W / 2} y={-H} w={5} h={H} r={2} cor={cor} />
      <Massa x={W / 2 - 5} y={-H} w={5} h={H} r={2} cor={cor} />
      {[0, 0.33, 0.66, 1].map((k, i) => (
        <Massa key={i} x={-W / 2} y={-H * k - (i === 3 ? 0 : 5)} w={W} h={i === 0 ? 5 : 4} r={2} cor={cor} />
      ))}
    </g>
  );
};
const balcao: D = ({ w, h, cor = "#7fa7d8" }) => {
  const W = w * 100;
  const H = h * 100;
  return (
    <g>
      <Massa x={-W / 2 + 4} y={-H + 6} w={W - 8} h={H - 6} r={6} cor={cor} lado />
      <Massa x={-W / 2} y={-H} w={W} h={8} r={4} cor="#f4efe6" />
      <rect x={-W / 2 + 12} y={-H * 0.55} width={W - 24} height={2.5} fill={tom(cor, -0.18)} />
    </g>
  );
};
const banco: D = ({ w, h, cor = "#3f8a5c" }) => {
  const W = w * 100;
  const H = h * 100;
  const a = H * 0.6;
  return (
    <g>
      <Massa x={-W / 2 + 6} y={-H} w={W - 12} h={7} r={3} cor={cor} />
      <Massa x={-W / 2 + 6} y={-H + 11} w={W - 12} h={7} r={3} cor={cor} />
      <rect x={-W / 2 + 8} y={-H} width={4} height={H - a} fill="#454b5c" />
      <rect x={W / 2 - 12} y={-H} width={4} height={H - a} fill="#454b5c" />
      <Massa x={-W / 2} y={-a - 4} w={W} h={8} r={3} cor={cor} />
      <Massa x={-W / 2 + 6} y={-a} w={6} h={a} r={2} cor="#454b5c" />
      <Massa x={W / 2 - 12} y={-a} w={6} h={a} r={2} cor="#454b5c" />
    </g>
  );
};
const bloco: D = ({ w, h, cor = "#c9b8a2" }) => <Massa x={-w * 50} y={-h * 100} w={w * 100} h={h * 100} r={6} cor={cor} lado />;
const parede: D = ({ w, h, cor = "#e9dccb" }) => <Massa x={-w * 50} y={-h * 100} w={w * 100} h={h * 100} r={3} cor={cor} lado luz={0.6} />;
const geladeira: D = ({ w, h, cor = "#eef2f6" }) => {
  const W = w * 100;
  const H = h * 100;
  return (
    <g>
      <Massa x={-W / 2} y={-H} w={W} h={H} r={10} cor={cor} lado />
      <rect x={-W / 2 + 4} y={-H * 0.62} width={W - 8} height={2} fill={tom(cor, -0.2)} />
      <Massa x={W / 2 - 14} y={-H * 0.9} w={5} h={H * 0.2} r={2.5} cor="#b9c2cf" />
      <Massa x={W / 2 - 14} y={-H * 0.5} w={5} h={H * 0.25} r={2.5} cor="#b9c2cf" />
    </g>
  );
};
const lixeira: D = ({ w, h, cor = "#5d8f64" }) => {
  const W = w * 100;
  const H = h * 100;
  return (
    <g>
      <Forma d={`M${-W / 2} ${-H * 0.92} L${W / 2} ${-H * 0.92} L${W * 0.42} 0 L${-W * 0.42} 0 Z`} cor={cor} lado />
      <Massa x={-W / 2 - 3} y={-H} w={W + 6} h={H * 0.12} r={4} cor={tom(cor, 0.1)} />
    </g>
  );
};
const vaso: D = ({ w, h, cor = "#d9825b" }) => {
  const W = w * 100;
  const H = h * 100;
  return (
    <g>
      {[-0.3, 0, 0.3].map((k, i) => (
        <Bolota key={i} cx={k * W} cy={-H * 0.62 - (i === 1 ? H * 0.18 : 0)} rx={W * 0.36} ry={H * 0.26} cor={i === 1 ? "#5fae5a" : "#4f9b4c"} />
      ))}
      <Forma d={`M${-W * 0.38} ${-H * 0.42} L${W * 0.38} ${-H * 0.42} L${W * 0.3} 0 L${-W * 0.3} 0 Z`} cor={cor} lado />
    </g>
  );
};
const porta: D = ({ w, h, cor = "#9b6a43" }) => {
  const W = w * 100;
  const H = h * 100;
  return (
    <g>
      <Massa x={-W / 2 - 6} y={-H - 6} w={W + 12} h={H + 6} r={4} cor="#f6f1ea" />
      <Massa x={-W / 2} y={-H} w={W} h={H} r={3} cor={cor} lado />
      <Massa x={-W / 2 + 10} y={-H + 12} w={W - 20} h={H * 0.36} r={4} cor={tom(cor, -0.08)} luz={0.6} />
      <Massa x={-W / 2 + 10} y={-H * 0.5} w={W - 20} h={H * 0.4} r={4} cor={tom(cor, -0.08)} luz={0.6} />
      <Bolota cx={W / 2 - 12} cy={-H * 0.5} rx={4.5} cor="#f1c94f" />
    </g>
  );
};
const quadro: D = ({ w, h, cor = "#7cc4d8" }) => {
  const W = w * 100;
  const H = h * 100;
  return (
    <g>
      <Massa x={-W / 2} y={-H} w={W} h={H} r={3} cor="#8a5b3a" />
      <rect x={-W / 2 + 6} y={-H + 6} width={W - 12} height={H - 12} fill={cor} />
      <path d={`M${-W / 2 + 6} ${-6} L${-W * 0.1} ${-H * 0.55} L${W * 0.1} ${-H * 0.3} L${W * 0.25} ${-H * 0.5} L${W / 2 - 6} ${-6} Z`} fill="#5fa96a" />
      <circle cx={W * 0.22} cy={-H * 0.72} r={Math.min(W, H) * 0.1} fill="#ffe27a" />
    </g>
  );
};
const tapete: D = ({ w, h, cor = "#d9a0c9" }) => (
  <g>
    <ellipse cx={0} cy={-h * 50} rx={w * 50} ry={Math.max(3, h * 50)} fill={cor} />
    <ellipse cx={0} cy={-h * 50} rx={w * 40} ry={Math.max(2, h * 36)} fill="none" stroke={tom(cor, 0.35)} strokeWidth={2} />
  </g>
);
const luminaria: D = ({ w, h, cor = "#f4d27a" }) => {
  const W = w * 100;
  const H = h * 100;
  return (
    <g>
      <rect x={-2} y={-H * 0.75} width={4} height={H * 0.75} fill="#5a5f70" />
      <Massa x={-W * 0.3} y={-4} w={W * 0.6} h={4} r={2} cor="#5a5f70" />
      <Forma d={`M${-W * 0.3} ${-H * 0.75} L${W * 0.3} ${-H * 0.75} L${W * 0.5} ${-H * 0.5} L${-W * 0.5} ${-H * 0.5} Z`} cor={cor} />
    </g>
  );
};

// ---------- rua e natureza (como solido de primeiro plano ou enfeite) ----------
const poste: D = ({ w, h, cor = "#4a5266" }) => {
  const H = h * 100;
  return (
    <g>
      <Massa x={-5} y={-H} w={10} h={H} r={5} cor={cor} />
      <Massa x={-5} y={-H} w={45} h={7} r={3.5} cor={cor} />
      <Bolota cx={36} cy={-H + 10} rx={12} ry={7} cor="#fff3c4" />
      <ellipse cx={36} cy={-H + 14} rx={40} ry={40} fill="#ffe9a3" opacity={0.18} filter="url(#ar-b12)" />
      <rect x={-w * 50} y={-6} width={w * 100} height={6} rx={3} fill={tom(cor, -0.2)} />
    </g>
  );
};
const arvore: D = ({ w, h, cor = "#5fb15a" }) => {
  const W = w * 100;
  const H = h * 100;
  return (
    <g>
      <Massa x={-W * 0.07} y={-H * 0.48} w={W * 0.14} h={H * 0.48} r={W * 0.05} cor="#8a5a38" lado />
      <Bolota cx={-W * 0.22} cy={-H * 0.55} rx={W * 0.3} ry={H * 0.2} cor={tom(cor, -0.08)} />
      <Bolota cx={W * 0.22} cy={-H * 0.58} rx={W * 0.3} ry={H * 0.2} cor={tom(cor, -0.04)} />
      <Bolota cx={0} cy={-H * 0.76} rx={W * 0.38} ry={H * 0.24} cor={cor} />
    </g>
  );
};
const pinheiro: D = ({ w, h, cor = "#3f9a63" }) => {
  const W = w * 100;
  const H = h * 100;
  return (
    <g>
      <Massa x={-W * 0.06} y={-H * 0.2} w={W * 0.12} h={H * 0.2} r={3} cor="#7a4f33" />
      {[0, 1, 2].map((i) => (
        <Forma key={i} d={`M0 ${-H + i * H * 0.24} L${W * (0.28 + i * 0.11)} ${-H * (0.5 - i * 0.16) - H * 0.05} Q0 ${-H * (0.46 - i * 0.16)} ${-W * (0.28 + i * 0.11)} ${-H * (0.5 - i * 0.16) - H * 0.05} Z`} cor={tom(cor, i * 0.05)} />
      ))}
    </g>
  );
};
const arbusto: D = ({ w, h, cor = "#62b05a" }) => {
  const W = w * 100;
  const H = h * 100;
  return (
    <g>
      <Bolota cx={-W * 0.25} cy={-H * 0.42} rx={W * 0.3} ry={H * 0.42} cor={tom(cor, -0.06)} />
      <Bolota cx={W * 0.25} cy={-H * 0.42} rx={W * 0.3} ry={H * 0.42} cor={tom(cor, -0.03)} />
      <Bolota cx={0} cy={-H * 0.58} rx={W * 0.32} ry={H * 0.42} cor={cor} />
      {[-0.3, 0.05, 0.28].map((k, i) => <circle key={i} cx={k * W} cy={-H * (0.5 + 0.15 * (i % 2))} r={3.2} fill={["#ff8fb0", "#ffd45c", "#ffffff"][i]} />)}
    </g>
  );
};
const pedra: D = ({ w, h, cor = "#a9adb8" }) => (
  <Forma d={`M${-w * 50} 0 Q${-w * 52} ${-h * 70} ${-w * 15} ${-h * 100} Q${w * 30} ${-h * 105} ${w * 50} ${-h * 35} L${w * 50} 0 Z`} cor={cor} lado />
);
const cerca: D = ({ w, h, cor = "#f2efe8" }) => {
  const W = w * 100;
  const H = h * 100;
  const n = Math.max(2, Math.round(W / 22));
  return (
    <g>
      <Massa x={-W / 2} y={-H * 0.72} w={W} h={8} r={3} cor={tom(cor, -0.06)} />
      <Massa x={-W / 2} y={-H * 0.32} w={W} h={8} r={3} cor={tom(cor, -0.06)} />
      {Array.from({ length: n }, (_, i) => (
        <Forma key={i} d={`M${-W / 2 + i * (W / (n - 1)) - 6} 0 v${-H + 8} l6 -8 l6 8 v${H - 8} Z`} cor={cor} />
      ))}
    </g>
  );
};
const carro: D = ({ w, h, cor = "#e9524a" }) => {
  const W = w * 100;
  const H = h * 100;
  const rr = H * 0.22;
  return (
    <g>
      <Forma d={`M${-W * 0.3} ${-H * 0.55} Q${-W * 0.22} ${-H} ${-W * 0.02} ${-H} L${W * 0.16} ${-H} Q${W * 0.3} ${-H} ${W * 0.36} ${-H * 0.55} Z`} cor={tom(cor, -0.04)} />
      <path d={`M${-W * 0.24} ${-H * 0.58} Q${-W * 0.18} ${-H * 0.92} ${-W * 0.03} ${-H * 0.92} L${-W * 0.03} ${-H * 0.58} Z`} fill="#bfe1f7" />
      <path d={`M${W * 0.02} ${-H * 0.58} L${W * 0.02} ${-H * 0.92} L${W * 0.15} ${-H * 0.92} Q${W * 0.26} ${-H * 0.92} ${W * 0.3} ${-H * 0.58} Z`} fill="#bfe1f7" />
      <Massa x={-W / 2} y={-H * 0.6} w={W} h={H * 0.42} r={H * 0.16} cor={cor} lado />
      <Bolota cx={W / 2 - 6} cy={-H * 0.42} rx={5} ry={4} cor="#fff4c2" />
      {[-W * 0.3, W * 0.3].map((x, i) => (
        <g key={i}>
          <Bolota cx={x} cy={-rr} rx={rr} cor="#2c2f3a" />
          <circle cx={x} cy={-rr} r={rr * 0.45} fill="#c8ccd6" />
        </g>
      ))}
    </g>
  );
};
const placa: D = ({ w, h, cor = "#2f7fd0", texto = "" }) => {
  const W = w * 100;
  const H = h * 100;
  return (
    <g>
      <Massa x={-3} y={-H} w={6} h={H} r={3} cor="#6c7386" />
      <Massa x={-W / 2} y={-H} w={W} h={H * 0.32} r={6} cor={cor} />
      <Texto x={0} y={-H + H * 0.21} s={H * 0.14} cor="#ffffff">{texto}</Texto>
    </g>
  );
};
const casa: D = ({ w, h, cor = "#f2c9a0" }) => {
  const W = w * 100;
  const H = h * 100;
  const tel = H * 0.38;
  return (
    <g>
      <Massa x={-W / 2} y={-H + tel * 0.6} w={W} h={H - tel * 0.6} r={4} cor={cor} lado />
      <Forma d={`M${-W / 2 - 12} ${-H + tel} L0 ${-H} L${W / 2 + 12} ${-H + tel} Z`} cor="#c95c4a" />
      <Massa x={-W * 0.1} y={-H * 0.42} w={W * 0.2} h={H * 0.42} r={4} cor="#8d5d3c" />
      {[-0.32, 0.32].map((k, i) => (
        <g key={i}>
          <Massa x={k * W - W * 0.1} y={-H * 0.5} w={W * 0.2} h={H * 0.2} r={4} cor="#9fd3f2" />
          <rect x={k * W - 1} y={-H * 0.5} width={2} height={H * 0.2} fill="#ffffff" opacity={0.8} />
        </g>
      ))}
    </g>
  );
};
const predio: D = ({ w, h, cor = "#9fb4d8", t = 0 }) => {
  const W = w * 100;
  const H = h * 100;
  const cols = Math.max(2, Math.round(W / 55));
  const rows = Math.max(2, Math.round(H / 70));
  return (
    <g>
      <Massa x={-W / 2} y={-H} w={W} h={H} r={6} cor={cor} lado />
      {Array.from({ length: rows * cols }, (_, i) => {
        const c = i % cols;
        const r = Math.floor(i / cols);
        const acesa = (Math.sin(i * 12.9898 + t * 0.1) * 43758.5453) % 1 > 0.35;
        return (
          <rect key={i} x={-W / 2 + (c + 0.25) * (W / cols)} y={-H + (r + 0.3) * (H / rows)} width={(W / cols) * 0.5} height={(H / rows) * 0.45} rx={3}
            fill={acesa ? "#ffe6a6" : tom(cor, -0.25)} opacity={0.95} />
        );
      })}
    </g>
  );
};
const loja: D = ({ w, h, cor = "#f3e2c8", texto = "LOJA" }) => {
  const W = w * 100;
  const H = h * 100;
  return (
    <g>
      <Massa x={-W / 2} y={-H} w={W} h={H} r={4} cor={cor} lado />
      <Massa x={-W / 2 + 10} y={-H * 0.6} w={W * 0.55} h={H * 0.42} r={4} cor="#a9daf5" />
      <Massa x={W * 0.12} y={-H * 0.62} w={W * 0.3} h={H * 0.62} r={3} cor="#7a5236" />
      {Array.from({ length: 8 }, (_, i) => (
        <path key={i} d={`M${-W / 2 + (i * W) / 8} ${-H * 0.74} h${W / 8} v14 q${-W / 16} 10 ${-W / 8} 0 Z`} fill={i % 2 ? "#ffffff" : "#e9524a"} />
      ))}
      <Massa x={-W * 0.3} y={-H * 0.98} w={W * 0.6} h={H * 0.18} r={6} cor="#2f7fd0" />
      <Texto x={0} y={-H * 0.85} s={H * 0.1} cor="#ffffff">{texto}</Texto>
    </g>
  );
};

const cristal: D = ({ w, h, cor = "#bfe9ff", t = 0 }) => {
  const W = w * 100;
  const H = h * 100;
  return (
    <g>
      <ellipse cx={0} cy={-H / 2} rx={W * 1.4} ry={H * 1.1} fill={cor} opacity={0.18 + 0.08 * Math.sin(t * 3)} filter="url(#ar-b12)" />
      <path d={`M0 ${-H} L${W / 2} ${-H / 2} L0 0 L${-W / 2} ${-H / 2} Z`} fill={cor} />
      <path d={`M0 ${-H} L${W / 2} ${-H / 2} L0 ${-H / 2} Z`} fill="#ffffff" opacity={0.75} />
      <path d={`M0 0 L${W / 2} ${-H / 2} L0 ${-H / 2} Z`} fill="#6fb6e6" opacity={0.6} />
    </g>
  );
};
const pedestal: D = ({ w, h, cor = "#cdbf9f" }) => {
  const W = w * 100;
  const H = h * 100;
  return (
    <g>
      <Massa x={-W / 2} y={-12} w={W} h={12} cor={tom(cor, -0.08)} />
      <Massa x={-W * 0.36} y={-H + 10} w={W * 0.72} h={H - 22} cor={cor} lado />
      <Massa x={-W / 2} y={-H} w={W} h={12} cor={tom(cor, 0.05)} />
      <rect x={-W / 2} y={-H} width={W} height={3} fill="#e2b93b" />
    </g>
  );
};
const estandarte: D = ({ w, h, cor = "#b8322b" }) => {
  const W = w * 100;
  const H = h * 100;
  return (
    <g>
      <rect x={-W / 2 - 6} y={-H - 6} width={W + 12} height={6} rx={3} fill="#7a5a2a" />
      <path d={`M${-W / 2} ${-H} H${W / 2} V-12 L0 0 L${-W / 2} -12 Z`} fill={cor} />
      <rect x={W / 2 - W * 0.12} y={-H} width={W * 0.12} height={H - 8} fill={tom(cor, -0.2)} />
      <path d={`M0 ${-H * 0.7} l${W * 0.16} ${H * 0.1} l${-W * 0.06} ${H * 0.16} l${-W * 0.2} 0 l${-W * 0.06} ${-H * 0.16} Z`} fill="#e9c449" />
    </g>
  );
};
const tocha: D = ({ w, h, t = 0 }) => {
  const W = w * 100;
  const H = h * 100;
  const f = 1 + 0.12 * Math.sin(t * 13) + 0.08 * Math.sin(t * 7.3);
  return (
    <g>
      <circle cx={0} cy={-H} r={W * 2.2 * f} fill="#ffb347" opacity={0.22} filter="url(#ar-b12)" />
      <rect x={-W * 0.18} y={-H * 0.85} width={W * 0.36} height={H * 0.85} fill="#5a3e24" />
      <path d={`M${-W * 0.45} ${-H * 0.85} h${W * 0.9} l${-W * 0.15} ${H * 0.12} h${-W * 0.6} Z`} fill="#3d3a40" />
      <path d={`M0 ${-H * 0.85 - H * 0.45 * f} q${W * 0.5} ${H * 0.3} 0 ${H * 0.45 * f} q${-W * 0.5} ${-H * 0.15} 0 ${-H * 0.45 * f} Z`} fill="#ffb347" />
      <path d={`M0 ${-H * 0.85 - H * 0.25 * f} q${W * 0.25} ${H * 0.15} 0 ${H * 0.25 * f} q${-W * 0.25} ${-H * 0.1} 0 ${-H * 0.25 * f} Z`} fill="#fff1b0" />
    </g>
  );
};
const coluna: D = ({ w, h, cor = "#d6c6a2" }) => {
  const W = w * 100;
  const H = h * 100;
  return (
    <g>
      <Massa x={-W / 2} y={-14} w={W} h={14} cor={tom(cor, -0.1)} />
      <Massa x={-W * 0.38} y={-H + 14} w={W * 0.76} h={H - 28} cor={cor} lado />
      <Massa x={-W / 2} y={-H} w={W} h={14} cor={tom(cor, -0.04)} />
    </g>
  );
};
const trono: D = ({ w, h, cor = "#b8322b" }) => {
  const W = w * 100;
  const H = h * 100;
  return (
    <g>
      <Massa x={-W / 2} y={-H} w={W} h={H} cor="#d9a93b" lado />
      <Massa x={-W / 2 + 8} y={-H + 10} w={W - 16} h={H * 0.5} cor={cor} />
      <Massa x={-W / 2} y={-H * 0.5} w={W} h={H * 0.12} cor={cor} />
    </g>
  );
};

export const DESENHOS: Record<string, D> = {
  cristal, pedestal, estandarte, tocha, coluna, trono,
  caixa, presente, bola, livro, mala, fruta,
  mesa, cadeira, sofa, estante, balcao, banco, bloco, parede, geladeira, lixeira, vaso, porta, quadro, tapete, luminaria,
  poste, arvore, pinheiro, arbusto, pedra, cerca, carro, placa, casa, predio, loja,
};
