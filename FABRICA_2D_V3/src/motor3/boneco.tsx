import React from "react";
import { Braco, EstAtor3, Expr } from "./fisica3";

// Desenho da Fabrica 2D v3: estilo desenho animado 3D. Cada peca tem a cor cheia, a sombra chapada do lado
// direito (a luz vem da esquerda) e contorno escuro. Medidas em centimetros, origem no meio dos pes, y para baixo.

export const CONTORNO = "#1c1726";
const hex = (c: string) => {
  const h = c.replace("#", "");
  const n = h.length === 3 ? h.split("").map((x) => x + x).join("") : h;
  return [0, 2, 4].map((i) => parseInt(n.slice(i, i + 2), 16));
};
export const tom = (cor: string, k: number) => {
  const [r, g, b] = hex(cor);
  const f = (v: number) => Math.max(0, Math.min(255, Math.round(k >= 0 ? v + (255 - v) * k : v * (1 + k))));
  return "#" + [f(r), f(g), f(b)].map((v) => v.toString(16).padStart(2, "0")).join("");
};

// Gradientes de luz suave (inclua <DefsV3 /> uma vez em cada desenho).
export const DefsV3: React.FC = () => (
  <defs>
    <linearGradient id="v3-lado" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stopColor="#fff3d6" stopOpacity={0.2} />
      <stop offset="0.45" stopColor="#ffffff" stopOpacity={0} />
      <stop offset="1" stopColor="#1a1640" stopOpacity={0.3} />
    </linearGradient>
    <linearGradient id="v3-alto" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stopColor="#ffffff" stopOpacity={0.14} />
      <stop offset="0.5" stopColor="#ffffff" stopOpacity={0} />
      <stop offset="1" stopColor="#1a1640" stopOpacity={0.16} />
    </linearGradient>
    <filter id="v3-blur4" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation={4} /></filter>
    <filter id="v3-blur12" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation={12} /></filter>
  </defs>
);

// Peca com luz suave (claro na esquerda, escuro na direita) e contorno fino.
export const Peca: React.FC<{ x: number; y: number; w: number; h: number; r?: number; cor: string; sombra?: number; linha?: number }> = ({ x, y, w, h, r = 6, cor, linha = 1.3 }) => {
  const p = { x, y, width: Math.max(0.1, w), height: Math.max(0.1, h), rx: Math.max(0, Math.min(r, w / 2, h / 2)) };
  return (
    <g>
      <rect {...p} fill={cor} />
      <rect {...p} fill="url(#v3-lado)" />
      <rect {...p} fill="url(#v3-alto)" />
      {linha > 0 ? <rect {...p} fill="none" stroke={CONTORNO} strokeOpacity={0.55} strokeWidth={linha} /> : null}
    </g>
  );
};
export const Caminho: React.FC<{ d: string; cor: string; linha?: number }> = ({ d, cor, linha = 1.3 }) => (
  <g>
    <path d={d} fill={cor} />
    <path d={d} fill="url(#v3-lado)" />
    <path d={d} fill="none" stroke={CONTORNO} strokeOpacity={0.55} strokeWidth={linha} strokeLinejoin="round" />
  </g>
);

export type Visual3 = {
  pele: string;
  cabelo: string;
  camisa: string;
  calca: string;
  sapato?: string;
  penteado?: "curto" | "longo" | "careca" | "topete" | "coque" | "cacheado" | "rabo";
  manga?: "curta" | "longa";
  friso?: string; // cor do friso da gola e da manga
  escudo?: string; // cor do escudinho no peito
  bone?: string;
  oculos?: string;
  barba?: string;
  saia?: string;
  elmo?: string; // armadura: capacete
  lanca?: string;
  capa?: string;
  coroa?: string;
  olhosVermelhos?: boolean; // elmo com o visor brilhando
};

type Ang = { a1: number; a2: number };
const pose = (b: Braco | "segura", s: number, perto: boolean, t: number): Ang => {
  switch (b) {
    case "segura": return { a1: -s * 28, a2: -s * 70 };
    case "acena": return perto ? { a1: s * 150, a2: s * 25 + 16 * Math.sin(t * 11) } : { a1: s * 5, a2: 0 };
    case "aponta": return perto ? { a1: s * 85, a2: 0 } : { a1: s * 5, a2: 0 };
    case "bracos_cima": return { a1: s * 160, a2: s * 10 + 5 * Math.sin(t * 9 + s) };
    case "cintura": return { a1: s * 38, a2: -s * 100 };
    case "cruza": return { a1: -s * 14, a2: -s * 108 };
    case "coca": return perto ? { a1: s * 160, a2: -s * 125 + 8 * Math.sin(t * 14) } : { a1: s * 5, a2: 0 };
    default: return { a1: s * 4, a2: 0 };
  }
};
const mix = (a: Ang, b: Ang, k: number): Ang => ({ a1: a.a1 + (b.a1 - a.a1) * k, a2: a.a2 + (b.a2 - a.a2) * k });

// rel: angulo do personagem em relacao a camera (graus). 0 = de frente, 90 = virado para a direita da tela.
export const Boneco: React.FC<{ v: Visual3; e: EstAtor3; rel: number; t: number; boca?: number; semente?: number }> = ({ v, e, rel, t, boca = -1, semente = 0 }) => {
  const r = (rel * Math.PI) / 180;
  const g = Math.max(-0.95, Math.min(0.95, Math.sin(r)));
  const c = Math.cos(r);
  const costas = c < -0.15;
  const cf = Math.max(0.3, Math.abs(c));
  const amp = Math.min(1.2, e.ritmo);
  const sw = Math.sin(e.passo);
  const noAr = e.pose === "no_ar";
  const bob = -Math.abs(Math.cos(e.passo)) * 3 * Math.min(1, amp);
  const sapato = v.sapato ?? "#f2f0ea";
  const curto = (v.manga ?? "curta") === "curta";
  const larg = 60 * (0.72 + 0.28 * cf);
  // pernas: de frente o passo aparece como pe subindo; de lado, como passada
  const pernas = [-1, 1].map((s) => {
    const fase = s === -1 ? sw : -sw;
    const lev = Math.max(0, s === -1 ? Math.cos(e.passo) : -Math.cos(e.passo)) * 9 * Math.min(1, amp) + (noAr ? 12 : 0);
    const xq = s * 11 * cf;
    const xp = xq + fase * 13 * amp * Math.abs(g);
    const yp = -5 - lev;
    const ang = (Math.atan2(xp - xq, yp + 84) * 180) / Math.PI;
    const comp = Math.hypot(xp - xq, yp + 84);
    return (
      <g key={s}>
        <g transform={`translate(${xq} -84) rotate(${-ang})`}>
          <Peca x={-9} y={-3} w={18} h={comp + 3} r={4} cor={v.calca} />
        </g>
        <Peca x={xp - 11 + g * 5} y={yp - 5} w={22} h={8} r={4} cor={sapato} />
      </g>
    );
  });
  const bracos = [-1, 1].map((s) => {
    const prof = costas ? s * Math.sin(r) : -s * Math.sin(r);
    const perto = Math.abs(g) < 0.15 ? s === 1 : prof > 0;
    const xo = s * (larg / 2 + 3) * (0.55 + 0.45 * cf);
    let a = pose(e.braco, s, perto, t);
    if (e.bracoK < 1) a = mix(pose(e.bracoAntes, s, perto, t), a, e.bracoK);
    if (e.braco === "solto") a = { a1: a.a1 + (s === -1 ? -sw : sw) * 16 * Math.min(1, amp) * Math.abs(g) + (noAr ? s * 25 : 0), a2: a.a2 };
    if (e.pegaK > 0.01) a = mix(a, pose("segura", s, perto, t), e.pegaK);
    const corBraco = curto ? v.pele : v.camisa;
    return {
      prof,
      el: (
        <g key={s} transform={`translate(${xo} -132) rotate(${-a.a1})`}>
          <Peca x={-5} y={-4} w={10} h={46} r={5} cor={corBraco} />
          <g transform={`translate(0 40) rotate(${-a.a2})`}>
            <Peca x={-5} y={-4} w={10} h={38} r={5} cor={corBraco} />
            <Peca x={-6} y={30} w={12} h={13} r={6} cor={v.pele} />
          </g>
          {curto ? (
            <g>
              <Caminho d="M-9 -9 H9 L13 13 H-13 Z" cor={v.camisa} />
              {v.friso ? <path d="M-13 13 H13 L12.4 10 H-12.4 Z" fill={v.friso} /> : null}
            </g>
          ) : null}
        </g>
      ),
    };
  });
  const fx = g * 13;
  const tronco = (
    <g>
      {v.capa ? <Peca x={-30 - g * 14} y={-140} w={60} h={112} r={6} cor={v.capa} /> : null}
      {v.saia ? <Caminho d={`M${-larg / 2 + 2} -92 L${larg / 2 - 2} -92 L${larg / 2 + 8} -55 Q0 -50 ${-larg / 2 - 8} -55 Z`} cor={v.saia} /> : null}
      <Peca x={-larg / 2} y={-142} w={larg} h={60} r={9} cor={v.camisa} />
      {!costas && v.friso ? <path d={`M${fx - 12 * cf} -142 q${12 * cf} 9 ${24 * cf} 0`} fill="none" stroke={v.friso} strokeWidth={3} /> : null}
      {!costas && v.escudo && Math.cos(r + 0.5) > 0.2 ? (
        <g transform={`translate(${fx + 15 * cf} -122) scale(${0.45 + 0.55 * cf} 1)`}>
          <path d="M-5 -5 h10 v6 q0 5 -5 7 q-5 -2 -5 -7 Z" fill={v.escudo} stroke={CONTORNO} strokeWidth={1.2} />
          <rect x={-2} y={-2} width={4} height={4} fill="#f6d34a" />
        </g>
      ) : null}
    </g>
  );
  const cab = <Cabeca v={v} g={g} cf={cf} costas={costas} cara={e.cara} boca={boca} t={t} semente={semente} olhar={e.olhar} />;
  const lanca = v.lanca ? (
    <g>
      <rect x={-34 - 2.5} y={-252} width={5} height={250} rx={2.5} fill={v.lanca} stroke={CONTORNO} strokeWidth={1.5} />
      <path d="M-41 -250 l7 -26 l7 26 Z" fill="#dfe3ea" stroke={CONTORNO} strokeWidth={1.5} />
      <path d="M-34 -244 h16 l-4 6 l4 6 h-16 Z" fill="#c0392b" stroke={CONTORNO} strokeWidth={1.2} />
    </g>
  ) : null;
  const atras = bracos.filter((b) => b.prof < -0.05).map((b) => b.el);
  const frente = bracos.filter((b) => b.prof >= -0.05).map((b) => b.el);
  const sy = 1 - 0.12 * e.amassa;
  if (e.pose === "caido") {
    return (
      <g transform="rotate(-84) translate(0 -26)">
        {pernas}
        {tronco}
        {bracos.map((b) => b.el)}
        <g transform="translate(0 0)">{cab}</g>
      </g>
    );
  }
  return (
    <g transform={`scale(${1 + 0.08 * e.amassa} ${sy})`} strokeLinecap="round" strokeLinejoin="round">
      {pernas}
      <g transform={`translate(0 ${bob - (noAr ? 4 : 0)})`}>
        {costas ? frente : atras}
        {tronco}
                {costas ? atras : frente}
        {cab}
        {lanca}
      </g>
    </g>
  );
};

const Cabeca: React.FC<{ v: Visual3; g: number; cf: number; costas: boolean; cara: Expr; boca: number; t: number; semente: number; olhar: string }> = ({ v, g, cf, costas, cara, boca, t, semente }) => {
  const hw = 32 * (0.86 + 0.14 * cf);
  const fx = g * 14;
  const p = v.penteado ?? "curto";
  if (v.elmo) {
    return (
      <g transform="translate(0 -165)">
        <Peca x={-hw - 3} y={-32} w={2 * hw + 6} h={64} r={20} cor={v.elmo} />
        {!costas ? <rect x={fx - 17 * cf} y={-6} width={34 * cf} height={5} rx={2} fill={v.olhosVermelhos ? "#ff3b2f" : CONTORNO} /> : null}
        {!costas && v.olhosVermelhos ? <rect x={fx - 22 * cf} y={-10} width={44 * cf} height={13} rx={6} fill="#ff3b2f" opacity={0.45} filter="url(#v3-blur4)" /> : null}
        {!costas ? <rect x={fx - 2.5} y={-6} width={5} height={22} fill={CONTORNO} opacity={0.8} /> : null}
        <Caminho d={`M${-g * 8 - 3} -32 q5 -26 20 -30 q-4 18 -10 30 Z`} cor="#d9433a" linha={1.8} />
      </g>
    );
  }
  const cabelo = v.cabelo;
  const atras =
    p === "longo" ? <Peca x={-hw - 6} y={-38} w={2 * hw + 12} h={84} r={24} cor={tom(cabelo, -0.08)} /> :
    p === "rabo" ? <Peca x={-g * 30 - 7} y={-14} w={14} h={42} r={7} cor={tom(cabelo, -0.08)} /> : null;
  const capuz = v.bone ? (
    <g>
      <Caminho d={`M${-hw - 2} -12 C${-hw - 3} -44 ${hw + 3} -44 ${hw + 2} -12 Z`} cor={v.bone} />
      {!costas ? <Caminho d={`M${fx - 22 * cf} -14 Q${fx} -20 ${fx + 22 * cf + g * 18} -13 L${fx + 20 * cf + g * 16} -8 Q${fx} -13 ${fx - 22 * cf} -9 Z`} cor={tom(v.bone, -0.12)} linha={1.6} /> : null}
    </g>
  ) : p === "careca" ? null : costas ? (
    <Peca x={-hw - 3} y={-38} w={2 * hw + 6} h={p === "longo" ? 84 : 54} r={24} cor={cabelo} />
  ) : (
    <g>
      <Caminho d={`M${-hw - 3} 0 C${-hw - 4} -50 ${hw + 4} -50 ${hw + 3} 0 L${hw + 1} -10 Q${fx + hw * 0.4} -22 ${fx} -22 Q${fx - hw * 0.4} -22 ${-hw - 1} -10 Z`} cor={cabelo} />
      {p === "topete" ? <Caminho d={`M${fx - 12} -30 q14 -18 26 -4 q-12 -2 -26 4 Z`} cor={cabelo} linha={1.8} /> : null}
      {p === "coque" ? <Peca x={-g * 12 - 10} y={-48} w={20} h={18} r={9} cor={cabelo} /> : null}
      {p === "cacheado" ? <Peca x={-hw - 7} y={-40} w={2 * hw + 14} h={26} r={13} cor={cabelo} /> : null}
      {p === "longo" ? <>
        <Peca x={-hw - 6} y={-14} w={13} h={58} r={5} cor={cabelo} />
        <Peca x={hw - 7} y={-14} w={13} h={58} r={5} cor={cabelo} />
      </> : null}
    </g>
  );
  return (
    <g transform="translate(0 -165)">
      {atras}
      <Peca x={-hw} y={-34} w={2 * hw} h={66} r={24} cor={v.pele} />
      {v.barba && !costas ? <Caminho d={`M${fx - hw * 0.85 * cf} 4 Q${fx - hw * 0.8 * cf} 30 ${fx} 30 Q${fx + hw * 0.8 * cf} 30 ${fx + hw * 0.85 * cf} 4 Q${fx} 16 ${fx - hw * 0.85 * cf} 4 Z`} cor={v.barba} linha={1.6} /> : null}
      {capuz}
      {!costas ? <Rosto cara={cara} fx={fx} cf={cf} boca={boca} t={t} semente={semente} /> : null}
      {v.oculos && !costas ? (
        <g fill="#ffffff" fillOpacity={0.15} stroke={v.oculos} strokeWidth={2.4}>
          <rect x={fx - 19 * cf} y={-9} width={15 * cf} height={13} rx={4} />
          <rect x={fx + 4 * cf} y={-9} width={15 * cf} height={13} rx={4} />
        </g>
      ) : null}
      {v.coroa ? <Caminho d={`M${-17} -28 l0 -15 l8 7 l9 -13 l9 13 l8 -7 l0 15 Z`} cor={v.coroa} linha={1.6} /> : null}
    </g>
  );
};

const Rosto: React.FC<{ cara: Expr; fx: number; cf: number; boca: number; t: number; semente: number }> = ({ cara, fx, cf, boca, t, semente }) => {
  const pisca = t > 2.5 && cara !== "dormindo" && (t + semente * 7.3) % (3.2 + semente) < 0.1;
  const olhoFechado = cara === "dormindo" || cara === "risada" || pisca;
  const grande = cara === "susto" || cara === "grito";
  const olhos = [-1, 1].map((s) => (
    <g key={s} transform={`translate(${fx + s * 8.6 * cf} -4)`}>
      {olhoFechado ? (
        <path d={cara === "risada" ? "M-5 2 Q0 -5 5 2" : "M-5 0 Q0 4 5 0"} fill="none" stroke={CONTORNO} strokeWidth={2.4} />
      ) : (
        <g>
          <ellipse rx={(grande ? 6.4 : 5.6) * (0.6 + 0.4 * cf)} ry={grande ? 6.6 : 5.8} fill="#ffffff" />
          <circle cx={(fx / 14) * 1.2} cy={0.4} r={grande ? 2.1 : 2.5} fill="#141018" />
        </g>
      )}
      {cara === "serio" ? <path d={`M${-6 * s} -11 L${6 * s} -7`} stroke={CONTORNO} strokeWidth={2.6} /> : null}
      {cara === "susto" || cara === "grito" ? <path d="M-5 -13 Q0 -16 5 -13" fill="none" stroke={CONTORNO} strokeWidth={2} /> : null}
      {cara === "triste" ? <path d={`M${-6 * s} -8 L${6 * s} -12`} stroke={CONTORNO} strokeWidth={2.4} /> : null}
    </g>
  ));
  const ab = boca >= 0 ? boca : cara === "canta" ? 0.55 + 0.45 * Math.abs(Math.sin(t * 5 + semente * 3)) : -1;
  let b: React.ReactNode;
  if (ab >= 0 || cara === "grito" || cara === "susto") {
    const k = ab >= 0 ? ab : cara === "grito" ? 1 : 0.6;
    b = (
      <g>
        <ellipse rx={3.6 + 1.6 * k} ry={2 + 4.5 * k} fill="#4a1824" stroke={CONTORNO} strokeWidth={1.2} />
        {k > 0.35 ? <ellipse cy={2 + 2 * k} rx={2.6} ry={1.6 * k} fill="#e46f84" /> : null}
      </g>
    );
  } else if (cara === "sorriso") b = <path d="M-7 -1 Q0 7 7 -1 Q0 2 -7 -1 Z" fill="#ffffff" stroke={CONTORNO} strokeWidth={1.6} />;
  else if (cara === "risada") b = <path d="M-8 -2 Q0 11 8 -2 Z" fill="#4a1824" stroke={CONTORNO} strokeWidth={1.6} />;
  else if (cara === "serio" || cara === "triste") b = <path d="M-5 2 Q0 -2 5 2" fill="none" stroke={CONTORNO} strokeWidth={2.2} />;
  else if (cara === "dormindo") b = <ellipse rx={2.4} ry={3} fill="#4a1824" />;
  else b = <g><ellipse rx={4.2} ry={5.6} fill="#4a1824" /><ellipse cy={2.6} rx={2.8} ry={1.8} fill="#e46f84" /></g>;
  return (
    <g>
      {olhos}
      <g transform={`translate(${fx} 13) scale(${0.45 * (0.5 + 0.5 * cf)} 0.55)`}>{b}</g>
    </g>
  );
};

// ---------- moveis e objetos no mesmo estilo (frente, em centimetros, origem no meio da base) ----------
type D = React.FC<{ w: number; h: number; cor?: string; texto?: string; t?: number }>;
const coluna: D = ({ w, h, cor = "#d8c49b" }) => (
  <g>
    <Peca x={-w * 50} y={-16} w={w * 100} h={16} r={3} cor={tom(cor, -0.08)} />
    <Peca x={-w * 38} y={-h * 100 + 16} w={w * 76} h={h * 100 - 32} r={3} cor={cor} />
    <Peca x={-w * 50} y={-h * 100} w={w * 100} h={16} r={3} cor={tom(cor, -0.04)} />
  </g>
);
const pedestal: D = ({ w, h, cor = "#cdbb93" }) => (
  <g>
    <Peca x={-w * 50} y={-12} w={w * 100} h={12} r={3} cor={tom(cor, -0.1)} />
    <Peca x={-w * 36} y={-h * 100 + 12} w={w * 72} h={h * 100 - 24} r={3} cor={cor} />
    <Peca x={-w * 50} y={-h * 100} w={w * 100} h={12} r={3} cor={cor} />
    <rect x={-w * 50} y={-h * 100} width={w * 100} height={3} fill="#f0c43a" />
  </g>
);
const estandarte: D = ({ w, h, cor = "#b8322b" }) => (
  <g>
    <rect x={-w * 50 - 6} y={-h * 100 - 6} width={w * 100 + 12} height={6} rx={3} fill="#7a5a2a" stroke={CONTORNO} strokeWidth={1.5} />
    <Caminho d={`M${-w * 50} ${-h * 100} H${w * 50} V-14 L0 0 L${-w * 50} -14 Z`} cor={cor} />
    <path d={`M${w * 22} ${-h * 100} H${w * 50} V-14 L${w * 22} -6 Z`} fill={tom(cor, -0.22)} />
    <Caminho d={`M0 ${-h * 70} l${w * 16} ${h * 10} l${-w * 6} ${h * 16} l${-w * 20} 0 l${-w * 6} ${-h * 16} Z`} cor="#f0c43a" linha={1.4} />
  </g>
);
const tocha: D = ({ w, h, t = 0 }) => {
  const f = 1 + 0.12 * Math.sin(t * 13) + 0.08 * Math.sin(t * 7.3);
  const H = h * 100;
  const W = w * 100;
  return (
    <g>
      <circle cx={0} cy={-H} r={W * 2.6 * f} fill="#ffb347" opacity={0.25} filter="url(#v3-blur12)" />
      <Peca x={-W * 0.18} y={-H * 0.85} w={W * 0.36} h={H * 0.85} r={2} cor="#5a3e24" />
      <path d={`M0 ${-H * 0.85 - H * 0.45 * f} q${W * 0.5} ${H * 0.3} 0 ${H * 0.45 * f} q${-W * 0.5} ${-H * 0.15} 0 ${-H * 0.45 * f} Z`} fill="#ffb347" />
      <path d={`M0 ${-H * 0.85 - H * 0.25 * f} q${W * 0.25} ${H * 0.15} 0 ${H * 0.25 * f} q${-W * 0.25} ${-H * 0.1} 0 ${-H * 0.25 * f} Z`} fill="#fff1b0" />
    </g>
  );
};
const trono: D = ({ w, h, cor = "#b8322b" }) => (
  <g>
    <Peca x={-w * 50} y={-h * 100} w={w * 100} h={h * 100} r={6} cor="#e0ae3a" />
    <Peca x={-w * 50 + 9} y={-h * 100 + 10} w={w * 100 - 18} h={h * 50} r={4} cor={cor} />
    <Peca x={-w * 50} y={-h * 52} w={w * 100} h={h * 14} r={3} cor={cor} />
  </g>
);
const porta: D = ({ w, h, cor = "#8a5a38" }) => (
  <g>
    <Peca x={-w * 50 - 8} y={-h * 100 - 8} w={w * 100 + 16} h={h * 100 + 8} r={4} cor="#bfa77a" />
    <Peca x={-w * 50} y={-h * 100} w={w * 100} h={h * 100} r={3} cor={cor} />
    <circle cx={w * 34} cy={-h * 48} r={4} fill="#f0c43a" stroke={CONTORNO} strokeWidth={1.2} />
  </g>
);
const janela: D = ({ w, h }) => (
  <g>
    <Peca x={-w * 50 - 6} y={-h * 100 - 6} w={w * 100 + 12} h={h * 100 + 12} r={4} cor="#efe6d2" />
    <rect x={-w * 50} y={-h * 100} width={w * 100} height={h * 100} fill="#bfe3ff" stroke={CONTORNO} strokeWidth={2} />
    <rect x={-w * 50} y={-h * 100} width={w * 100} height={h * 100} fill="#fffbe6" opacity={0.5} />
    <rect x={-2.5} y={-h * 100} width={5} height={h * 100} fill="#efe6d2" />
    <rect x={-w * 50} y={-h * 52} width={w * 100} height={5} fill="#efe6d2" />
  </g>
);
const mesa: D = ({ w, h, cor = "#b9824f" }) => (
  <g>
    <Peca x={-w * 50 + 4} y={-h * 100 + 6} w={8} h={h * 100 - 6} r={2} cor={tom(cor, -0.12)} />
    <Peca x={w * 50 - 12} y={-h * 100 + 6} w={8} h={h * 100 - 6} r={2} cor={tom(cor, -0.12)} />
    <Peca x={-w * 50} y={-h * 100} w={w * 100} h={9} r={3} cor={cor} />
  </g>
);
const cadeira: D = ({ w, h, cor = "#3f6fb5" }) => (
  <g>
    <Peca x={-w * 50 + 4} y={-h * 100} w={w * 100 - 8} h={h * 45} r={4} cor={cor} />
    <rect x={-w * 50 + 4} y={-h * 48} width={5} height={h * 48} fill="#555b6e" />
    <rect x={w * 50 - 9} y={-h * 48} width={5} height={h * 48} fill="#555b6e" />
    <Peca x={-w * 50} y={-h * 52} w={w * 100} h={7} r={3} cor={tom(cor, 0.1)} />
  </g>
);
const armario: D = ({ w, h, cor = "#4f86c6" }) => {
  const n = Math.max(1, Math.round(w / 0.4));
  return (
    <g>
      {Array.from({ length: n }, (_, i) => (
        <g key={i}>
          <Peca x={-w * 50 + (i * w * 100) / n} y={-h * 100} w={(w * 100) / n} h={h * 100} r={2} cor={cor} />
          {[0.12, 0.17, 0.22].map((k, j) => <rect key={j} x={-w * 50 + (i * w * 100) / n + 6} y={-h * 100 * (1 - k)} width={(w * 100) / n - 12} height={2} fill={tom(cor, -0.3)} />)}
        </g>
      ))}
    </g>
  );
};
const caixa: D = ({ w, h, cor = "#d6a66a", texto }) => (
  <g>
    <Peca x={-w * 50} y={-h * 100} w={w * 100} h={h * 100} r={3} cor={cor} />
    <rect x={-w * 8} y={-h * 100} width={w * 16} height={h * 40} fill={tom(cor, 0.3)} />
    {texto ? <text x={0} y={-h * 25} fontSize={Math.min(w * 18, h * 22)} fontWeight={800} textAnchor="middle" fill={tom(cor, -0.55)} fontFamily="Inter POV, sans-serif">{texto}</text> : null}
  </g>
);
const cristal: D = ({ w, h, cor = "#cfeeff", t = 0 }) => {
  const W = w * 100;
  const H = h * 100;
  return (
    <g>
      <ellipse cx={0} cy={-H / 2} rx={W * 1.8} ry={H * 1.3} fill="#e8f7ff" opacity={0.35 + 0.1 * Math.sin(t * 3)} filter="url(#v3-blur12)" />
      <path d={`M0 ${-H} L${W / 2} ${-H / 2} L0 0 L${-W / 2} ${-H / 2} Z`} fill={cor} stroke={CONTORNO} strokeWidth={1.6} />
      <path d={`M0 ${-H} L${W / 2} ${-H / 2} L0 ${-H / 2} Z`} fill="#ffffff" />
      <path d={`M0 0 L${W / 2} ${-H / 2} L0 ${-H / 2} Z`} fill="#8cc9ee" />
    </g>
  );
};
const bola: D = ({ w, cor = "#e94f43" }) => (
  <g>
    <circle cx={0} cy={-w * 50} r={w * 50} fill={cor} stroke={CONTORNO} strokeWidth={2} />
    <path d={`M${w * 10} ${-w * 95} A${w * 50} ${w * 50} 0 0 1 ${w * 10} ${-w * 5}`} fill={tom(cor, -0.22)} />
    <circle cx={0} cy={-w * 50} r={w * 50} fill="none" stroke={CONTORNO} strokeWidth={2} />
  </g>
);
const planta: D = ({ w, h, cor = "#4fa35a" }) => (
  <g>
    {[-0.28, 0.28, 0].map((k, i) => <ellipse key={i} cx={k * w * 100} cy={-h * (i === 2 ? 78 : 62)} rx={w * 34} ry={h * 24} fill={tom(cor, i * 0.06)} stroke={CONTORNO} strokeWidth={2} />)}
    <Caminho d={`M${-w * 36} ${-h * 42} L${w * 36} ${-h * 42} L${w * 28} 0 L${-w * 28} 0 Z`} cor="#c9734f" />
  </g>
);
const quadro: D = ({ w, h, cor = "#7cc4d8" }) => (
  <g>
    <Peca x={-w * 50} y={-h * 100} w={w * 100} h={h * 100} r={2} cor="#8a5b3a" />
    <rect x={-w * 50 + 6} y={-h * 100 + 6} width={w * 100 - 12} height={h * 100 - 12} fill={cor} />
  </g>
);
const relogio: D = ({ w, h, t = 0, texto }) => {
  const W = w * 100;
  const H = h * 100;
  const bate = texto ? Math.max(0, 1 - Math.abs(((t - Number(texto)) % 1.1) - 0.1) * 4) * (t >= Number(texto) && t < Number(texto) + 14 ? 1 : 0) : 0;
  return (
    <g>
      {bate > 0 ? <circle cx={0} cy={-H * 0.78} r={W * 1.2} fill="#ffd76a" opacity={0.5 * bate} filter="url(#v3-blur12)" /> : null}
      <Peca x={-W / 2} y={-H} w={W} h={H} r={W * 0.3} cor="#6e4326" />
      <Peca x={-W * 0.38} y={-H * 0.42} w={W * 0.76} h={H * 0.36} r={6} cor="#4f2f1a" />
      <circle cx={0} cy={-H * 0.78} r={W * 0.36} fill="#f6ead0" stroke={CONTORNO} strokeWidth={2} />
      <line x1={0} y1={-H * 0.78} x2={0} y2={-H * 0.78 - W * 0.26} stroke={CONTORNO} strokeWidth={3} />
      <line x1={0} y1={-H * 0.78} x2={W * 0.18} y2={-H * 0.78 + W * 0.06} stroke={CONTORNO} strokeWidth={3} />
      <path d={`M0 ${-H * 0.38} l${W * 0.12 * Math.sin(t * 3)} ${H * 0.22}`} stroke="#f0c43a" strokeWidth={3} />
      <circle cx={W * 0.12 * Math.sin(t * 3)} cy={-H * 0.16} r={W * 0.08} fill="#f0c43a" />
    </g>
  );
};
const banco: D = ({ w, h, cor = "#bfae8c" }) => (
  <g>
    <Peca x={-w * 50} y={-h * 100} w={w * 100} h={h * 35} r={4} cor={cor} />
    <Peca x={-w * 42} y={-h * 65} w={w * 18} h={h * 65} r={3} cor={tom(cor, -0.1)} />
    <Peca x={w * 24} y={-h * 65} w={w * 18} h={h * 65} r={3} cor={tom(cor, -0.1)} />
  </g>
);
// porta desenhada por magia: texto = "inicio,fim" (segundos). Desenha o traco, vira porta de verdade, some no fim.
const porta_magica: D = ({ w, h, t = 0, texto = "0,999" }) => {
  const [a, b] = texto.split(",").map(Number);
  if (t < a || t > b + 0.4) return null;
  const W = w * 100;
  const H = h * 100;
  const k = Math.min(1, (t - a) / 1.2);
  const cheia = Math.min(1, Math.max(0, (t - a - 1.2) / 0.35));
  const some = t > b ? 1 - (t - b) / 0.4 : 1;
  const per = 2 * (W + H);
  return (
    <g opacity={some}>
      <rect x={-W / 2 - 10} y={-H - 10} width={W + 20} height={H + 20} fill="#ffe9a8" opacity={0.25 * k} filter="url(#v3-blur12)" />
      {cheia > 0 ? <g opacity={cheia}><Peca x={-W / 2} y={-H} w={W} h={H} r={4} cor="#8a5a38" /><circle cx={W * 0.32} cy={-H * 0.48} r={5} fill="#f0c43a" /></g> : null}
      <rect x={-W / 2} y={-H} width={W} height={H} rx={4} fill="none" stroke="#fff6c8" strokeWidth={6} strokeDasharray={per} strokeDashoffset={per * (1 - k)} />
    </g>
  );
};
// coisas que surgem desenhadas: texto = segundo em que aparecem
const surge = (t: number, texto: string | undefined, el: React.ReactNode, h: number) => {
  const a = Number(texto ?? 0);
  if (t < a) return null;
  const k = Math.min(1, (t - a) / 0.35);
  const s = k < 1 ? 0.3 + 0.9 * k - 0.2 * Math.sin(k * Math.PI) : 1;
  return (
    <g>
      {t - a < 0.8 ? <circle cx={0} cy={-h / 2} r={h * 0.8} fill="#fff6c8" opacity={0.6 * (1 - (t - a) / 0.8)} filter="url(#v3-blur12)" /> : null}
      <g transform={`translate(0 ${-h / 2}) scale(${s}) translate(0 ${h / 2})`}>{el}</g>
    </g>
  );
};
const escada: D = ({ w, h, t = 0, texto }) => surge(t, texto, (
  <g>
    <Peca x={-w * 50} y={-h * 100} w={8} h={h * 100} r={3} cor="#c98b4a" />
    <Peca x={w * 50 - 8} y={-h * 100} w={8} h={h * 100} r={3} cor="#c98b4a" />
    {Array.from({ length: 6 }, (_, i) => <rect key={i} x={-w * 50 + 4} y={-h * 100 * (0.12 + i * 0.16)} width={w * 100 - 8} height={6} fill="#b5793d" stroke={CONTORNO} strokeWidth={1} />)}
  </g>
), h * 100);
const sanduiche: D = ({ w, h, t = 0, texto }) => surge(t, texto, (
  <g>
    <Peca x={-w * 50} y={-h * 100} w={w * 100} h={h * 35} r={10} cor="#e0a95a" />
    <rect x={-w * 52} y={-h * 65} width={w * 104} height={h * 14} rx={4} fill="#5fb04f" />
    <rect x={-w * 48} y={-h * 52} width={w * 96} height={h * 14} rx={3} fill="#d9534a" />
    <Peca x={-w * 50} y={-h * 38} w={w * 100} h={h * 38} r={8} cor="#e0a95a" />
  </g>
), h * 100);
const skate: D = ({ w, h, t = 0, texto }) => surge(t, texto, (
  <g>
    <Peca x={-w * 50} y={-h * 100} w={w * 100} h={h * 45} r={8} cor="#2f7fd0" />
    <circle cx={-w * 30} cy={-h * 22} r={h * 22} fill="#f2f0ea" stroke={CONTORNO} strokeWidth={1.5} />
    <circle cx={w * 30} cy={-h * 22} r={h * 22} fill="#f2f0ea" stroke={CONTORNO} strokeWidth={1.5} />
  </g>
), h * 100);
const lustre: D = ({ w, h }) => (
  <g>
    <rect x={-2} y={-h * 100 - 300} width={4} height={300} fill="#5a4a32" />
    <Peca x={-w * 50} y={-h * 100} w={w * 100} h={h * 30} r={10} cor="#c9a24a" />
    {[-0.35, 0, 0.35].map((k, i) => <g key={i}><rect x={k * w * 100 - 3} y={-h * 100 - 18} width={6} height={18} fill="#f6ead0" /><circle cx={k * w * 100} cy={-h * 100 - 24} r={5} fill="#ffcf5a" /></g>)}
  </g>
);
const bolinha: D = ({ w }) => <circle cx={0} cy={-w * 50} r={w * 50} fill="#f4f1e8" stroke={CONTORNO} strokeWidth={1.5} />;
const poste_relogio: D = ({ w, h }) => (
  <g>
    <Peca x={-w * 12} y={-h * 100} w={w * 24} h={h * 100} r={3} cor="#3e4a5c" />
    <circle cx={0} cy={-h * 100} r={w * 50} fill="#f6ead0" stroke={CONTORNO} strokeWidth={3} />
    <line x1={0} y1={-h * 100} x2={0} y2={-h * 100 - w * 34} stroke={CONTORNO} strokeWidth={3} />
    <line x1={0} y1={-h * 100} x2={w * 24} y2={-h * 100 + w * 8} stroke={CONTORNO} strokeWidth={3} />
  </g>
);
const onibus: D = ({ w, h, cor = "#f2c230" }) => (
  <g>
    <Peca x={-w * 50} y={-h * 100} w={w * 100} h={h * 86} r={14} cor={cor} />
    {Array.from({ length: 5 }, (_, i) => <rect key={i} x={-w * 46 + i * w * 18.6} y={-h * 92} width={w * 16} height={h * 30} rx={4} fill="#a9d6f2" stroke={CONTORNO} strokeWidth={1.5} />)}
    <rect x={-w * 50} y={-h * 52} width={w * 100} height={h * 6} fill="#2c3552" />
    {[-0.32, 0.32].map((k, i) => <circle key={i} cx={k * w * 100} cy={-h * 12} r={h * 14} fill="#2a2a30" stroke={CONTORNO} strokeWidth={2} />)}
  </g>
);
const passaros: D = ({ w }) => (
  <g stroke="#2a2340" strokeWidth={4} fill="none">
    {[[-0.4, 0], [0, -0.2], [0.35, 0.1], [0.15, 0.3]].map(([x, y], i) => <path key={i} d={`M${x * w * 100 - 14} ${y * w * 100} q7 -9 14 0 q7 -9 14 0`} />)}
  </g>
);
export const DESENHOS3: Record<string, D> = { relogio, banco, porta_magica, escada, sanduiche, skate, lustre, bolinha, poste_relogio, onibus, passaros, coluna, pedestal, estandarte, tocha, trono, porta, janela, mesa, cadeira, armario, caixa, cristal, bola, planta, quadro };
