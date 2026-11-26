import React from "react";
import { Bolota, Forma, Massa, tom } from "../motor/argila";
import { Cam, camada, chaoTela, horizonte } from "../motor/camera";
import { DESENHOS } from "./desenhos";

// Camadas de fundo (ceu, montanhas, cidade, parede, chao). Ficam atras da acao e andam mais devagar
// que ela quando a camera se mexe (profundidade "p": 1 = junto da acao, 0,1 = muito longe).

export type Periodo = "dia" | "tarde" | "noite";
const CEUS: Record<Periodo, [string, string]> = {
  dia: ["#8fc1f4", "#dcefff"],
  tarde: ["#f3a27f", "#ffe0b0"],
  noite: ["#16244a", "#3d5490"],
};

export const Ceu: React.FC<{ cam: Cam; periodo?: Periodo; t?: number }> = ({ cam, periodo = "dia", t = 0 }) => {
  const [a, b] = CEUS[periodo];
  const hz = horizonte(cam);
  const astroX = 780 - cam.x * cam.z * 0.03;
  const astroY = Math.min(hz - 320, 520);
  return (
    <g>
      <defs>
        <linearGradient id={`ceu-${periodo}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor={a} />
          <stop offset="1" stopColor={b} />
        </linearGradient>
      </defs>
      <rect x={0} y={0} width={1080} height={1920} fill={`url(#ceu-${periodo})`} />
      {periodo === "noite"
        ? Array.from({ length: 40 }, (_, i) => {
            const x = ((i * 263.7) % 1180) - 50 - cam.x * cam.z * 0.02;
            const y = (i * 137.3) % Math.max(200, hz - 120);
            return <circle key={i} cx={((x % 1180) + 1180) % 1180} cy={y} r={1.5 + (i % 3)} fill="#ffffff" opacity={0.45 + 0.4 * Math.sin(t * 2 + i)} />;
          })
        : null}
      {periodo === "noite" ? (
        <g transform={`translate(${astroX} ${astroY})`}>
          <circle r={130} fill="#dfe8ff" opacity={0.12} filter="url(#ar-b30)" />
          <Bolota cx={0} cy={0} rx={58} cor="#f4f1dc" />
          <circle cx={-16} cy={-12} r={10} fill="#dcd6b8" />
          <circle cx={18} cy={14} r={7} fill="#dcd6b8" />
        </g>
      ) : (
        <g transform={`translate(${astroX} ${astroY + (periodo === "tarde" ? 260 : 0)})`}>
          <circle r={170} fill={periodo === "tarde" ? "#ffcf8a" : "#fff6c8"} opacity={0.35} filter="url(#ar-b30)" />
          <Bolota cx={0} cy={0} rx={70} cor={periodo === "tarde" ? "#ffb35c" : "#ffe27a"} />
        </g>
      )}
    </g>
  );
};

export const Nuvens: React.FC<{ cam: Cam; t: number; n?: number; cor?: string; noite?: boolean }> = ({ cam, t, n = 5, cor, noite }) => {
  const c = cor ?? (noite ? "#5b6c9e" : "#ffffff");
  const hz = horizonte(cam);
  return (
    <g opacity={noite ? 0.6 : 0.95}>
      {Array.from({ length: n }, (_, i) => {
        const largura = 1500;
        const x = ((((i * 397 + t * (8 + i * 3) - cam.x * cam.z * 0.08) % largura) + largura) % largura) - 210;
        const y = 180 + ((i * 211) % Math.max(160, hz - 520));
        const s = 0.7 + ((i * 37) % 10) / 14;
        return (
          <g key={i} transform={`translate(${x} ${y}) scale(${s})`}>
            <Bolota cx={-60} cy={10} rx={70} ry={42} cor={tom(c, -0.04)} luz={0.6} />
            <Bolota cx={50} cy={8} rx={80} ry={46} cor={tom(c, -0.02)} luz={0.6} />
            <Bolota cx={0} cy={-20} rx={80} ry={58} cor={c} luz={0.6} />
          </g>
        );
      })}
    </g>
  );
};

export const Montanhas: React.FC<{ cam: Cam; cor?: string; p?: number }> = ({ cam, cor = "#8fb3d9", p = 0.12 }) => (
  <g transform={camada(cam, p)}>
    {Array.from({ length: 9 }, (_, i) => {
      const x = (i - 4) * 2600;
      const h = 1500 + ((i * 731) % 900);
      return <Forma key={i} d={`M${x - 1900} 40 Q${x - 500} ${-h} ${x} ${-h} Q${x + 500} ${-h} ${x + 1900} 40 Z`} cor={i % 2 ? cor : tom(cor, -0.06)} luz={0.5} />;
    })}
  </g>
);

export const Colinas: React.FC<{ cam: Cam; cor?: string; p?: number }> = ({ cam, cor = "#86c77a", p = 0.28 }) => (
  <g transform={camada(cam, p)}>
    {Array.from({ length: 11 }, (_, i) => {
      const x = (i - 5) * 1500;
      const h = 420 + ((i * 377) % 300);
      return <Forma key={i} d={`M${x - 1100} 60 Q${x} ${-h * 1.6} ${x + 1100} 60 Z`} cor={i % 2 ? cor : tom(cor, -0.07)} luz={0.6} />;
    })}
  </g>
);

export const Cidade: React.FC<{ cam: Cam; p?: number; noite?: boolean; cor?: string }> = ({ cam, p = 0.36, noite, cor }) => {
  const base = cor ?? (noite ? "#33457a" : "#a9bddf");
  return (
    <g transform={camada(cam, p)}>
      {Array.from({ length: 16 }, (_, i) => {
        const w = 2.2 + ((i * 53) % 18) / 10;
        const h = 3.5 + ((i * 97) % 55) / 10;
        const x = (i - 8) * 4.2 + ((i * 31) % 10) / 10;
        const C = DESENHOS.predio;
        return (
          <g key={i} transform={`translate(${x * 100} 0)`}>
            <C w={w} h={h} cor={tom(base, ((i * 7) % 5) / 30 - 0.06)} t={i} />
          </g>
        );
      })}
    </g>
  );
};

export const ArvoresFundo: React.FC<{ cam: Cam; p?: number; cor?: string; n?: number }> = ({ cam, p = 0.6, cor = "#5aa85a", n = 14 }) => (
  <g transform={camada(cam, p)}>
    {Array.from({ length: n }, (_, i) => {
      const x = (i - n / 2) * 380 + ((i * 71) % 120);
      const A = i % 3 === 0 ? DESENHOS.pinheiro : DESENHOS.arvore;
      const h = 2.6 + ((i * 13) % 10) / 8;
      return (
        <g key={i} transform={`translate(${x} 0)`}>
          <A w={h * 0.62} h={h} cor={tom(cor, ((i * 5) % 4) / 25 - 0.05)} />
        </g>
      );
    })}
  </g>
);

export type TipoChao = "grama" | "calcada" | "rua" | "madeira" | "piso" | "areia" | "terra" | "pedra";
const CHAOS: Record<TipoChao, [string, string]> = {
  grama: ["#7cc46a", "#64ad57"],
  calcada: ["#cfd2dc", "#b7bbc8"],
  rua: ["#5c6273", "#4c5161"],
  madeira: ["#cf9d6c", "#b9875a"],
  piso: ["#e7e1d8", "#d2cabe"],
  areia: ["#f2d9a2", "#e3c584"],
  terra: ["#b8875c", "#9f7149"],
  pedra: ["#c9b994", "#b09f7a"],
};

// Chao da cena: faixa do horizonte (ou do pe da parede) ate o fim da tela.
export const Chao: React.FC<{ cam: Cam; tipo?: TipoChao; deParede?: boolean }> = ({ cam, tipo = "grama", deParede }) => {
  const [a, b] = CHAOS[tipo];
  const topo = deParede ? chaoTela(cam) - 0.38 * cam.z : horizonte(cam);
  const pe = chaoTela(cam);
  const linhas: React.ReactNode[] = [];
  if (tipo === "madeira" || tipo === "piso" || tipo === "pedra") {
    const passo = (tipo === "madeira" ? 0.22 : 0.6) * cam.z;
    for (let y = topo + passo * 0.5; y < 1920; y += passo * (0.6 + (y - topo) / 900)) linhas.push(<line key={y} x1={0} y1={y} x2={1080} y2={y} stroke={b} strokeWidth={2} opacity={0.6} />);
    if (tipo === "piso" || tipo === "pedra") {
      const off = (-cam.x * cam.z) % (0.6 * cam.z);
      for (let x = off - 1200; x < 2300; x += 0.6 * cam.z)
        linhas.push(<line key={`v${x}`} x1={540 + (x - 540) * 0.75} y1={topo} x2={540 + (x - 540) * 1.6} y2={1920} stroke={b} strokeWidth={2} opacity={0.5} />);
    }
  }
  if (tipo === "rua") {
    const off = (((-cam.x * cam.z) % 260) + 260) % 260;
    for (let x = off - 260; x < 1300; x += 260) linhas.push(<rect key={x} x={x} y={(topo + pe) / 2 - 5} width={130} height={10} rx={5} fill="#f2e6a2" opacity={0.85} />);
  }
  if (tipo === "grama") {
    const off = (((-cam.x * cam.z) % 90) + 90) % 90;
    for (let x = off - 90; x < 1170; x += 90)
      for (let k = 0; k < 3; k++) {
        const y = pe + 40 + k * 150 + ((x * 7) % 40);
        linhas.push(<path key={`${x}-${k}`} d={`M${x + k * 30} ${y} l6 -16 l6 16 l6 -12 l6 12`} fill="none" stroke={b} strokeWidth={3} opacity={0.7} />);
      }
  }
  return (
    <g>
      <defs>
        <linearGradient id={`chao-${tipo}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor={tom(a, -0.08)} />
          <stop offset="0.3" stopColor={a} />
          <stop offset="1" stopColor={tom(a, -0.12)} />
        </linearGradient>
      </defs>
      <rect x={0} y={topo} width={1080} height={1920 - topo} fill={`url(#chao-${tipo})`} />
      {linhas}
      <rect x={0} y={topo} width={1080} height={10} fill="#000" opacity={0.08} />
    </g>
  );
};

// Parede de interior, do alto da tela ate o pe da parede (um pouco atras dos personagens).
export const Parede: React.FC<{ cam: Cam; cor?: string; rodape?: string; faixa?: string }> = ({ cam, cor = "#f3e3cf", rodape = "#ffffff", faixa }) => {
  const pe = chaoTela(cam) - 0.38 * cam.z;
  return (
    <g>
      <defs>
        <linearGradient id="parede" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor={tom(cor, -0.12)} />
          <stop offset="0.75" stopColor={cor} />
          <stop offset="1" stopColor={tom(cor, -0.05)} />
        </linearGradient>
      </defs>
      <rect x={0} y={0} width={1080} height={pe} fill="url(#parede)" />
      {faixa ? <rect x={0} y={pe - 1.1 * cam.z} width={1080} height={0.06 * cam.z} fill={faixa} /> : null}
      <rect x={0} y={pe - 0.12 * cam.z} width={1080} height={0.12 * cam.z} fill={rodape} />
      <rect x={0} y={pe - 3} width={1080} height={6} fill="#000" opacity={0.1} />
    </g>
  );
};

// Janela com o lado de fora (ceu, nuvem e predios), como enfeite de parede.
export const Janela: React.FC<{ w: number; h: number; periodo?: Periodo; t?: number }> = ({ w, h, periodo = "dia", t = 0 }) => {
  const W = w * 100;
  const H = h * 100;
  const [a, b] = CEUS[periodo];
  const id = `jan-${Math.round(W)}-${Math.round(H)}-${periodo}`;
  return (
    <g>
      <defs>
        <linearGradient id={id} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor={a} />
          <stop offset="1" stopColor={b} />
        </linearGradient>
        <clipPath id={`${id}-c`}>
          <rect x={-W / 2 + 8} y={-H + 8} width={W - 16} height={H - 16} rx={6} />
        </clipPath>
      </defs>
      <Massa x={-W / 2 - 4} y={-H - 4} w={W + 8} h={H + 8} r={8} cor="#ffffff" />
      <rect x={-W / 2 + 8} y={-H + 8} width={W - 16} height={H - 16} rx={6} fill={`url(#${id})`} />
      <g clipPath={`url(#${id}-c)`}>
        <g transform={`translate(${((t * 6) % (W + 160)) - W / 2 - 80} ${-H * 0.7})`}>
          <ellipse rx={38} ry={16} fill="#ffffff" opacity={periodo === "noite" ? 0.25 : 0.9} />
          <ellipse cx={22} cy={-8} rx={24} ry={14} fill="#ffffff" opacity={periodo === "noite" ? 0.25 : 0.9} />
        </g>
        {[-0.38, -0.12, 0.16, 0.4].map((k, i) => (
          <rect key={i} x={k * W - 18} y={-H * (0.2 + (i % 2) * 0.16) - 30} width={36} height={H} fill={periodo === "noite" ? "#2d3d6b" : "#b8c9e6"} />
        ))}
      </g>
      <rect x={-3} y={-H + 8} width={6} height={H - 16} fill="#ffffff" />
      <rect x={-W / 2 + 8} y={-H / 2 - 3} width={W - 16} height={6} fill="#ffffff" />
      <rect x={-W / 2 + 8} y={-H + 8} width={W - 16} height={H - 16} rx={6} fill="#ffffff" opacity={0.08} />
      <Massa x={-W / 2 - 10} y={-8} w={W + 20} h={10} r={4} cor="#ffffff" />
    </g>
  );
};

// Salao de castelo: parede de pedra em blocos, faixa escura embaixo. (Fabrica 2D v3)
export const Salao: React.FC<{ cam: Cam; cor?: string }> = ({ cam, cor = "#d8c49b" }) => {
  const pe = chaoTela(cam) - 0.38 * cam.z;
  const bw = 0.9 * cam.z;
  const bh = 0.45 * cam.z;
  const off = (((-cam.x * cam.z) % bw) + bw) % bw;
  const linhas: React.ReactNode[] = [];
  for (let r = 0, y = pe; y > -bh; r++, y -= bh) {
    linhas.push(<line key={`h${r}`} x1={0} y1={y} x2={1080} y2={y} stroke={tom(cor, -0.18)} strokeWidth={3} />);
    for (let x = off - bw + (r % 2) * (bw / 2); x < 1100; x += bw) linhas.push(<line key={`v${r}-${Math.round(x)}`} x1={x} y1={y} x2={x} y2={y - bh} stroke={tom(cor, -0.18)} strokeWidth={3} />);
  }
  return (
    <g>
      <rect x={0} y={0} width={1080} height={pe} fill={cor} />
      {linhas}
      <rect x={0} y={0} width={1080} height={pe} fill="url(#ar-sombra-salao)" />
      <defs>
        <linearGradient id="ar-sombra-salao" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#2a2340" stopOpacity={0.55} />
          <stop offset="0.6" stopColor="#2a2340" stopOpacity={0.1} />
          <stop offset="1" stopColor="#2a2340" stopOpacity={0.25} />
        </linearGradient>
      </defs>
    </g>
  );
};

// Feixe de luz entrando na diagonal, com poeira. Vai por cima de tudo (prop "frente" do Palco).
export const Feixe: React.FC<{ t: number; x?: number; largura?: number; cor?: string; forca?: number }> = ({ t, x = 760, largura = 420, cor = "#fff1c9", forca = 0.55 }) => (
  <g style={{ mixBlendMode: "screen" }}>
    <defs>
      <linearGradient id="feixe" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor={cor} stopOpacity={forca} />
        <stop offset="1" stopColor={cor} stopOpacity={0} />
      </linearGradient>
    </defs>
    <path d={`M${x} -40 L${x + largura} -40 L${x + largura * 0.2 - 520} 1920 L${x - 820} 1920 Z`} fill="url(#feixe)" />
    {Array.from({ length: 26 }, (_, i) => {
      const k = (i * 0.137 + t * 0.03 * (1 + (i % 3))) % 1;
      const px = x + largura * ((i * 0.61) % 1) - k * 900;
      return <circle key={i} cx={px} cy={k * 1700} r={2 + (i % 3)} fill="#ffffff" opacity={0.35 * (1 - k)} />;
    })}
  </g>
);
