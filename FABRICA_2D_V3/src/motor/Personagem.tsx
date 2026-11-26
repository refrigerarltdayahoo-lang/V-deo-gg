import React from "react";
import { Bolota, Forma, Massa, Oclusao, tom } from "./argila";
import { Braco, EstadoAtor, Expr } from "./fisica";
import { sorteio } from "./tempo";

// Personagem da Fabrica 2D v3: alto e magro, cabeca arredondada, olhos pequenos e juntos, boca em "o",
// bracos e pernas compridos, contorno fino e luz suave (estilo animacao 3D low poly). Medidas em centimetros, origem no meio dos pes, y para baixo.
// O corpo gira como um cilindro: "giro" 0 = de frente, 1 = de perfil para a direita, -1 = para a esquerda.

export type Visual = {
  pele: string;
  cabelo: string;
  camisa: string;
  calca: string;
  sapato?: string;
  penteado?: "curto" | "longo" | "careca" | "topete" | "coque" | "cacheado" | "rabo";
  manga?: "longa" | "curta";
  bone?: string; // cor do bone
  oculos?: string; // cor da armacao
  barba?: string; // cor da barba
  mochila?: string; // cor da mochila
  saia?: string; // cor da saia
  gola?: string; // cor da gola
  estampa?: string; // cor do escudinho no peito
  elmo?: string; // cor do capacete de cavaleiro (cobre a cabeca)
  coroa?: string; // cor da coroa
  lanca?: string; // cor da lanca na mao
  capa?: string; // cor da capa nas costas
};

export const Expressoes: Expr[] = ["sorriso", "neutro", "serio", "susto", "grito", "dormindo", "triste", "risada"];

type Angulos = { a1: number; a2: number }; // graus; positivo = mao vai para a direita da tela

const INK = "#2a1f22";
const BOCA = "#7a2630";
const LINGUA = "#e0727c";

const poseBraco = (b: Braco | "segura" | "empurra", s: number, o: number, perto: boolean, t: number): Angulos => {
  switch (b) {
    case "segura":
      return { a1: o * 52, a2: o * 38 };
    case "empurra":
      return { a1: o * 82, a2: o * 6 };
    case "acena":
      return perto ? { a1: s * 150, a2: s * 22 + 16 * Math.sin(t * 11) } : { a1: s * 6, a2: 0 };
    case "aponta":
      return perto ? { a1: o * 92, a2: 0 } : { a1: s * 6, a2: 0 };
    case "bracos_cima":
      return { a1: s * 158, a2: s * 12 + 5 * Math.sin(t * 9 + s) };
    case "cintura":
      return { a1: s * 42, a2: -s * 100 };
    case "cruza":
      return { a1: -s * 16, a2: -s * 104 };
    case "coca":
      return perto ? { a1: s * 158, a2: -s * 122 + 8 * Math.sin(t * 14) } : { a1: s * 6, a2: 0 };
    default:
      return { a1: s * 6, a2: 0 };
  }
};
const misturaAng = (x: Angulos, y: Angulos, k: number): Angulos => ({ a1: x.a1 + (y.a1 - x.a1) * k, a2: x.a2 + (y.a2 - x.a2) * k });

export const Personagem: React.FC<{
  v: Visual;
  e: EstadoAtor;
  t: number; // segundos reais
  id: string;
  boca?: number; // -1 calado; 0 a 1 = abertura da boca falando
  olhar?: [number, number]; // direcao do olhar em tela (-1 a 1)
  esc?: number;
}> = ({ v, e, t, id, boca = -1, olhar = [0, 0], esc = 1 }) => {
  const sem = sorteio(id, 7);
  const g = Math.max(-0.97, Math.min(0.97, e.giro));
  const phi = Math.asin(g);
  const c = Math.cos(phi);
  const o = e.olha;
  const amp = Math.min(1.25, e.ritmo);
  const sw = Math.sin(e.passo);
  const sentado = e.pose === "sentado";
  const noAr = e.pose === "no_ar";
  const hs = sentado ? ((e.assentoY - e.y) * 100) / esc : 90;
  const desce = sentado ? 90 - hs : 0;
  const bob = sentado ? 0 : -Math.abs(Math.cos(e.passo)) * 3.2 * Math.min(1, amp) + (noAr ? -4 : 0);
  const resp = Math.sin(t * 2.1 + sem * 6);
  const sx = 1 + 0.1 * e.amassa;
  const sy = 1 - 0.14 * e.amassa;
  const pele = v.pele;
  const sapato = v.sapato ?? "#f1efe9";
  const curto = v.manga === "curta";

  // ---------- pernas ----------
  const pernas = [-1, 1].map((s) => {
    const prof = -s * Math.sin(phi); // > 0 = mais perto da camera
    const xq = s * 8.5 * c + g * 2;
    const fase = s === -1 ? sw : -sw;
    const lev = Math.max(0, s === -1 ? Math.cos(e.passo) : -Math.cos(e.passo)) * 8 * Math.min(1, amp);
    let el: React.ReactNode;
    if (sentado) {
      const joelhoX = xq + o * (10 + 34 * Math.abs(g));
      const coxa = Math.abs(joelhoX - xq);
      el = (
        <g key={s}>
          <Massa x={o > 0 ? xq - 9 : joelhoX - 9} y={-hs - 9} w={coxa + 18} h={20} r={9} cor={v.saia ?? v.calca} />
          <Massa x={joelhoX - 9} y={-hs - 2} w={18} h={hs - 6} r={8} cor={v.calca} />
          <Massa x={joelhoX - 12 + g * 5} y={-11} w={24} h={11} r={5} cor={sapato} />
        </g>
      );
    } else {
      const xp = xq + fase * 14 * amp * o * Math.max(0.35, Math.abs(g)) + (noAr ? s * 3 + o * 5 : 0);
      const yp = -6 - lev - (noAr ? 16 : 0);
      const ang = (Math.atan2(xp - xq, yp + 90) * 180) / Math.PI;
      const comp = Math.hypot(xp - xq, yp + 90);
      el = (
        <g key={s}>
          <g transform={`translate(${xq} ${-90}) rotate(${-ang})`}>
            <Massa x={-7.5} y={-4} w={15} h={comp + 4} r={6} cor={tom(v.calca, prof < -0.2 ? -0.12 : 0)} />
          </g>
          <Massa x={xp - 10 + g * 4} y={yp - 4} w={20} h={7} r={3.5} cor={sapato} />
        </g>
      );
    }
    return { prof, el };
  });

  // ---------- bracos ----------
  const larg = 50 * (0.66 + 0.34 * c);
  const bracos = [-1, 1].map((s) => {
    const prof = -s * Math.sin(phi);
    const perto = Math.abs(g) < 0.12 ? s === 1 : prof > 0;
    const xo = s * 26 * c + g * 2;
    const balanco = (s === -1 ? -sw : sw) * o * 22 * Math.min(1, amp);
    let ang = poseBraco(e.braco, s, o, perto, t);
    if (e.bracoK < 1) ang = misturaAng(poseBraco(e.bracoAntes, s, o, perto, t), ang, e.bracoK);
    if (e.braco === "solto") ang = { a1: ang.a1 + balanco + (noAr ? s * 25 : 0), a2: ang.a2 + (amp > 1.2 ? o * 35 : 0) };
    if (e.esforco > 0.01) ang = misturaAng(ang, poseBraco("empurra", s, o, perto, t), e.esforco);
    if (e.pegaK > 0.01) ang = misturaAng(ang, poseBraco("segura", s, o, perto, t), e.pegaK);
    const mangaCor = tom(v.camisa, prof < -0.2 ? -0.1 : 0);
    const el = (
      <g key={s} transform={`translate(${xo} ${-132}) rotate(${-ang.a1})`}>
        <Massa x={-5.5} y={-4} w={11} h={46} r={5.5} cor={curto ? tom(pele, prof < -0.2 ? -0.08 : 0) : mangaCor} />
        <g transform={`translate(0 40) rotate(${-ang.a2})`}>
          <Massa x={-5} y={-4} w={10} h={38} r={5} cor={curto ? tom(pele, prof < -0.2 ? -0.08 : 0) : mangaCor} />
          <Massa x={-6.5} y={31} w={13} h={13} r={6} cor={tom(pele, prof < -0.2 ? -0.08 : 0)} />
        </g>
        {curto ? (
          <g>
            <Massa x={-9} y={-8} w={18} h={22} r={7} cor={mangaCor} />
            {v.gola ? <rect x={-9} y={11} width={18} height={3.2} rx={1.5} fill={v.gola} /> : null}
          </g>
        ) : null}
      </g>
    );
    return { prof, el };
  });

  // ---------- tronco ----------
  const tronco = (
    <g>
      {v.mochila && Math.abs(g) > 0.15 ? <Massa x={-g * 22 - 19} y={-136} w={38} h={46} r={10} cor={v.mochila} /> : null}
      {v.saia ? <Forma d={`M${-larg / 2 + 2} -92 L${larg / 2 - 2} -92 L${larg / 2 + 8} -54 Q0 -48 ${-larg / 2 - 8} -54 Z`} cor={v.saia} /> : null}
      {v.capa ? <Massa x={-g * 20 - 28} y={-138} w={56} h={112} r={6} cor={tom(v.capa, -0.1)} /> : null}
      <Massa x={-larg / 2} y={-139} w={larg} h={53} r={11} cor={v.camisa} lado />
      {v.gola ? <path d={`M${g * 20 - 9 * (0.4 + 0.6 * c)} -139 q${9 * (0.4 + 0.6 * c)} 9 ${18 * (0.4 + 0.6 * c)} 0`} fill="none" stroke={v.gola} strokeWidth={3} /> : null}
      {v.mochila
        ? [-0.55, 0.55].map((th, i) =>
            Math.cos(th + phi) > 0.1 ? <rect key={i} x={29 * Math.sin(th + phi) - 3} y={-136} width={6 * Math.cos(th + phi)} height={40} rx={3} fill={tom(v.mochila!, -0.25)} /> : null,
          )
        : null}
      {v.estampa && Math.cos(-0.5 + phi) > 0.2 ? (
        <g transform={`translate(${21 * Math.sin(-0.5 + phi)} ${-122}) scale(${0.8 * Math.cos(-0.5 + phi)} 0.8)`}>
          <path d="M-6 -6 h12 v7 q0 6 -6 8 q-6 -2 -6 -8 Z" fill={v.estampa} />
          <path d="M-3 -3 h6 v3.5 q0 3 -3 4 q-3 -1 -3 -4 Z" fill={tom(v.estampa, 0.45)} />
        </g>
      ) : null}
    </g>
  );

  // ---------- cabeca ----------
  const hw = 27.5 * (0.86 + 0.14 * c);
  const cab = (
    <g transform={`translate(${g * 3} ${-165})`}>
      <Cabelo v={v} hw={hw} g={g} o={o} atras />
      {v.elmo ? null : <Massa x={-hw} y={-30} w={2 * hw} h={59} r={20} cor={pele} lado />}
      {v.barba ? <path d={`M${-hw + 3 + g * 6} 2 Q${-hw + 4 + g * 6} 31 ${g * 10} 31 Q${hw - 4 + g * 6} 31 ${hw - 3 + g * 6} 2 Q${hw * 0.5 + g * 8} 19 ${g * 10} 21 Q${-hw * 0.5 + g * 8} 19 ${-hw + 3 + g * 6} 2 Z`} fill={v.barba} /> : null}
      <Cabelo v={v} hw={hw} g={g} o={o} />
      <Rosto v={v} phi={phi} cara={e.cara} boca={boca} olhar={olhar} t={t} sem={sem} />
      {v.oculos ? <Oculos phi={phi} cor={v.oculos} /> : null}
      {v.elmo ? (
        <g>
          <Massa x={-hw - 4} y={-31} w={2 * hw + 8} h={62} r={18} cor={v.elmo} lado />
          <rect x={g * 14 - 16} y={-6} width={32} height={4.5} rx={2} fill="#1d2230" />
          <rect x={g * 14 - 2} y={-6} width={4} height={22} fill="#1d2230" opacity={0.75} />
          <path d={`M${-g * 10 - 3} -31 q5 -26 20 -30 q-4 18 -10 30 Z`} fill="#d9433a" />
        </g>
      ) : null}
      {v.coroa ? <path d={`M${-17 + g * 4} -26 l0 -14 l8 7 l9 -12 l9 12 l8 -7 l0 14 Z`} fill={v.coroa} stroke={tom(v.coroa, -0.4)} strokeWidth={1.2} /> : null}
    </g>
  );
  const lanca = v.lanca ? (
    <g>
      <rect x={-o * 30 - 2.5} y={-250} width={5} height={248} rx={2.5} fill={v.lanca} />
      <path d={`M${-o * 30 - 7} -248 l7 -24 l7 24 Z`} fill="#d9dee8" />
      <rect x={-o * 30 - 8} y={-240} width={16} height={12} fill="#c0392b" />
    </g>
  ) : null;

  const atrasB = bracos.filter((b) => b.prof < -0.05);
  const frenteB = bracos.filter((b) => b.prof >= -0.05);
  const pOrd = [...pernas].sort((a, b) => a.prof - b.prof);

  return (
    <g transform={`scale(${sx} ${sy})`} strokeLinecap="round" strokeLinejoin="round">
      {pOrd.map((p) => p.el)}
      <g transform={`translate(0 ${desce + bob})`}>
        {atrasB.map((b) => b.el)}
        <g transform={`translate(0 ${-136}) scale(1 ${1 + 0.008 * resp}) translate(0 136)`}>{tronco}</g>
        <Oclusao cx={g * 4} cy={-139} rx={17} ry={5} op={0.28} />
        {frenteB.map((b) => b.el)}
        {cab}
        {lanca}
      </g>
    </g>
  );
};

const Cabelo: React.FC<{ v: Visual; hw: number; g: number; o: number; atras?: boolean }> = ({ v, hw, g, o, atras }) => {
  const p = v.penteado ?? "curto";
  const cor = v.cabelo;
  const fx = g * 10;
  if (atras) {
    if (p === "longo") return <Massa x={-hw - 4 - g * 5} y={-22} w={2 * hw + 8} h={58} r={14} cor={tom(cor, -0.08)} />;
    if (p === "rabo") return <g transform={`translate(${-o * (hw * Math.abs(g)) - g * 4} -10) rotate(${o * 18})`}><Massa x={-8} y={0} w={16} h={44} r={8} cor={tom(cor, -0.06)} /></g>;
    if (p === "coque") return <Bolota cx={-g * 13} cy={-32} rx={10} cor={cor} />;
    if (p === "cacheado") return <Bolota cx={-g * 5} cy={-12} rx={hw + 9} ry={25} cor={tom(cor, -0.06)} />;
    return null;
  }
  if (v.bone) {
    const aba = (
      <ellipse cx={fx * 1.6 + g * 12} cy={-13} rx={hw * (0.55 + 0.5 * Math.abs(g))} ry={5.5} fill={tom(v.bone, -0.15)} />
    );
    return (
      <g>
        <Forma d={`M${-hw - 2} -12 C${-hw - 3} -40 ${hw + 3} -40 ${hw + 2} -12 Z`} cor={v.bone} />
        {aba}
      </g>
    );
  }
  if (p === "careca") return <ellipse cx={-hw * 0.3} cy={-22} rx={9} ry={4} fill="#ffffff" opacity={0.18} />;
  const franja = `M${-hw - 1.5} -5 C${-hw - 3} -42 ${hw + 3} -42 ${hw + 1.5} -5 Q${hw * 0.15 + fx} -26 ${-hw - 1.5} -5 Z`;
  return (
    <g>
      {p === "cacheado"
        ? [-1, -0.6, -0.2, 0.2, 0.6, 1].map((k, i) => <Bolota key={i} cx={k * hw * 0.95} cy={-21 - Math.cos(k * 1.2) * 6} rx={10} cor={cor} />)
        : <Forma d={franja} cor={cor} />}
      {p === "topete" ? <Bolota cx={fx * 0.6 + o * 4} cy={-27} rx={13} ry={8} cor={cor} /> : null}
      {p === "longo" ? <>
        <Massa x={-hw - 3} y={-10} w={9} h={44} r={4} cor={cor} />
        <Massa x={hw - 6} y={-10} w={9} h={44} r={4} cor={cor} />
      </> : null}
    </g>
  );
};

const Oculos: React.FC<{ phi: number; cor: string }> = ({ phi, cor }) => {
  const olhos = [-0.48, 0.48].map((th) => ({ x: 30 * Math.sin(th + phi), k: Math.cos(th + phi) }));
  return (
    <g fill="#ffffff" fillOpacity={0.15} stroke={cor} strokeWidth={3}>
      {olhos.map((e, i) => (e.k > 0.1 ? <rect key={i} x={e.x * 0.62 - 8 * e.k} y={-9} width={16 * e.k} height={13} rx={4} /> : null))}
      {olhos[0].k > 0.1 && olhos[1].k > 0.1 ? <line x1={olhos[0].x * 0.62 + 8 * olhos[0].k} y1={-3} x2={olhos[1].x * 0.62 - 8 * olhos[1].k} y2={-3} /> : null}
    </g>
  );
};

const Rosto: React.FC<{ v: Visual; phi: number; cara: Expr; boca: number; olhar: [number, number]; t: number; sem: number }> = ({ v, phi, cara, boca, olhar, t, sem }) => {
  const periodo = 3.1 + sem * 1.8;
  const pisca = cara !== "dormindo" && cara !== "risada" && (t + sem * 10) % periodo < 0.11;
  const fechado = cara === "dormindo" || cara === "risada";
  const px = Math.max(-1, Math.min(1, olhar[0] + Math.sin(phi) * 0.6)) * 3.4;
  const py = olhar[1] * 2.8;
  const olhos = [-0.48, 0.48].map((th, i) => {
    const k = Math.cos(th + phi);
    if (k < 0.12) return null;
    const x = 30 * Math.sin(th + phi);
    const s = (th < 0 ? -1 : 1);
    return (
      <g key={i} transform={`translate(${x * 0.62} -2) scale(${0.6 * (0.35 + 0.65 * k)} 0.62)`}>
        {fechado || pisca ? (
          cara === "risada" ? (
            <path d="M-7 3 Q0 -7 7 3" fill="none" stroke={INK} strokeWidth={2.8} />
          ) : (
            <path d="M-7 -1 Q0 5 7 -1" fill="none" stroke={INK} strokeWidth={2.6} />
          )
        ) : (
          <g>
            <circle r={cara === "susto" || cara === "grito" ? 11.5 : 10.5} fill="#fbfbfd" />
            <circle cx={px} cy={py} r={cara === "susto" || cara === "grito" ? 3.8 : 4.9} fill="#16161c" />
            <circle cx={px - 1.4} cy={py - 1.6} r={1.2} fill="#ffffff" opacity={0.85} />
          </g>
        )}
        {cara === "serio" ? <path d={`M${-10 * s} -18 L${10 * s} -11`} stroke={INK} strokeWidth={3.4} /> : null}
        {cara === "grito" ? <path d="M-8 -20 L8 -20" stroke={INK} strokeWidth={2.4} /> : null}
        {cara === "susto" ? <path d={`M${-8 * s} -16 Q0 -21 ${8 * s} -19`} fill="none" stroke={INK} strokeWidth={2.4} /> : null}
        {cara === "triste" ? <path d={`M${-8 * s} -15 L${8 * s} -20`} stroke={INK} strokeWidth={2.6} /> : null}
      </g>
    );
  });
  const mk = Math.cos(phi);
  const mx = 29 * Math.sin(phi);
  const falando = boca >= 0;
  const ab = Math.max(0, boca);
  let b: React.ReactNode;
  if (falando && cara !== "grito" && cara !== "dormindo") {
    const larg = cara === "sorriso" || cara === "risada" ? 11 : 8;
    b = (
      <g>
        <ellipse cx={0} cy={0} rx={larg} ry={1.6 + 7 * ab} fill={BOCA} />
        {ab > 0.4 ? <ellipse cx={0} cy={2.5 + 3 * ab} rx={larg * 0.55} ry={2.2 * ab} fill={LINGUA} /> : null}
      </g>
    );
  } else if (cara === "sorriso") {
    b = (
      <g>
        <path d="M-17 -4 Q0 17 17 -4 Q0 2 -17 -4 Z" fill="#ffffff" stroke={INK} strokeWidth={2.2} />
        <path d="M-10 -1 v6 M-3.5 0 v7.5 M3.5 0 v7.5 M10 -1 v6" stroke={INK} strokeWidth={1.3} />
      </g>
    );
  } else if (cara === "risada") {
    b = (
      <g>
        <path d="M-15 -4 Q0 22 15 -4 Z" fill={BOCA} />
        <path d="M-12 -4 h24 v3 q-12 3 -24 0 Z" fill="#ffffff" />
        <ellipse cx={0} cy={7} rx={7} ry={3.5} fill={LINGUA} />
      </g>
    );
  } else if (cara === "neutro") b = <path d="M-9 -1 Q0 5 9 -1" fill="none" stroke={INK} strokeWidth={2.6} />;
  else if (cara === "serio") b = <path d="M-9 3 Q0 -3 9 3" fill="none" stroke={INK} strokeWidth={2.8} />;
  else if (cara === "triste") b = <path d="M-10 5 Q0 -4 10 5" fill="none" stroke={INK} strokeWidth={2.8} />;
  else if (cara === "susto") b = <path d="M-13 0 q3.25 -4 6.5 0 t6.5 0 t6.5 0 t6.5 0" fill="none" stroke={INK} strokeWidth={2.6} />;
  else if (cara === "grito") {
    const r = 1 + 0.25 * ab;
    b = (
      <g transform={`scale(${r})`}>
        <ellipse cx={0} cy={1} rx={10} ry={8.5} fill={BOCA} />
        <path d="M-7 -5 h14 v2.4 q-7 2 -14 0 Z" fill="#ffffff" />
        <ellipse cx={0} cy={5} rx={5.5} ry={2.8} fill={LINGUA} />
      </g>
    );
  } else b = <ellipse cx={0} cy={1} rx={3.2} ry={3.8} fill={BOCA} />;
  return (
    <g>
      {olhos}
      {mk > 0.15 ? <g transform={`translate(${mx * 0.75} 13) scale(${0.55 * (0.3 + 0.7 * mk)} 0.6)`}>{b}</g> : null}
      {cara === "susto" ? <path d={`M${18 - mx * 0.2} -22 q5 7 0 10 q-5 -3 0 -10 z`} fill="#7fc3ff" opacity={0.95} /> : null}
      {cara === "triste" && Math.sin(t * 2) > 0 ? <ellipse cx={mx - 14} cy={4} rx={2.4} ry={3.6} fill="#7fc3ff" /> : null}
      {cara === "dormindo" ? <text x={36} y={-30} fontSize={16} fontWeight={800} fill={tom(v.cabelo, 0.5)} opacity={0.6 + 0.4 * Math.sin(t * 2)}>z</text> : null}
    </g>
  );
};
