import React from "react";
import { AbsoluteFill } from "remotion";
import { Cam, proj } from "../src/engine";
import { fontFamily } from "../src/fontes";
import { Portaria } from "../src/Portaria";
import { Navio } from "../src/Navio";
import { Boneco, Expr } from "../src/Personagens";
import { Maos, TEMA_MARINHEIRO } from "../src/Maos";
import { Cftv } from "../src/Cftv";
import { Celular } from "../src/Celular";

// Catalogo de fotos do kit: personagens, expressoes, detalhes e cenarios limpos (sem legenda).
// Fica fora da pasta src para nao mexer no kit.

const INK = "#15130f";
const CREME = "#efe9dc";
const F = `"${fontFamily}", "Noto Color Emoji", sans-serif`;

// ---------- personagens (as mesmas cores dos episodios) ----------
const HOMEM = { camisa: "#5d6f86", calca: "#23262f", pele: "#c9a184", cabelo: "#2a2320" };
const ENTREGADOR = { camisa: "#d8362b", calca: "#2a2f3d", pele: "#8a5a36", cabelo: "#1a1a1a" };
const TUN = { calca: "#3a2a1a", cabelo: "#1d1714" };
const JONAS = { camisa: "#7c8a6a", ...TUN, pele: "#c69a72" };
const CAPITAO = { camisa: "#8c3b2c", ...TUN, pele: "#a9764a" };
const MARINHEIRO = { camisa: "#4f6f7a", ...TUN, pele: "#8a5a36" };

const Titulo: React.FC<{ t: string; sub: string }> = ({ t, sub }) => (
  <div style={{ position: "absolute", left: 0, right: 0, top: 70, textAlign: "center", fontFamily: F }}>
    <div style={{ fontWeight: 800, fontSize: 84, color: INK, letterSpacing: 1 }}>{t}</div>
    <div style={{ fontWeight: 500, fontSize: 36, color: "#6b6354", marginTop: 6 }}>{sub}</div>
  </div>
);

const Faixa: React.FC<{ y: number; txt: string; cor: string }> = ({ y, txt, cor }) => (
  <div style={{ position: "absolute", left: 0, right: 0, top: y, display: "flex", justifyContent: "center" }}>
    <div style={{ fontFamily: F, fontWeight: 800, fontSize: 38, color: "#fff", background: cor, border: `5px solid ${INK}`, borderRadius: 40, padding: "6px 30px 9px" }}>{txt}</div>
  </div>
);

const Nome: React.FC<{ x: number; y: number; nome: string; sub?: string; w?: number }> = ({ x, y, nome, sub, w = 340 }) => (
  <div style={{ position: "absolute", left: x - w / 2, width: w, top: y, textAlign: "center", fontFamily: F }}>
    <div style={{ fontWeight: 800, fontSize: 40, color: INK, lineHeight: 1.1 }}>{nome}</div>
    {sub ? <div style={{ fontWeight: 500, fontSize: 28, color: "#6b6354", marginTop: 4, lineHeight: 1.2 }}>{sub}</div> : null}
  </div>
);

// Boneco em pe, com sombra no chao. (x, y) = ponto dos pes na tela.
const Em: React.FC<{ x: number; y: number; s: number; children: React.ReactNode }> = ({ x, y, s, children }) => (
  <g transform={`translate(${x} ${y})`}>
    <ellipse cx={0} cy={0} rx={62 * s} ry={11 * s} fill="#000" opacity={0.13} />
    <g transform={`scale(${s})`}>{children}</g>
  </g>
);

export const FolhaPersonagens: React.FC = () => (
  <AbsoluteFill style={{ backgroundColor: CREME }}>
    <Titulo t="PERSONAGENS" sub="Fábrica POV · os bonecos dos dois exemplos" />
    <Faixa y={300} txt="🏢 A PORTARIA" cor="#274f8f" />
    <Faixa y={1050} txt="🌊 O BARCO DE JONAS" cor="#6b4a2e" />
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      <Em x={330} y={900} s={2.75}>
        <Boneco {...HOMEM} expr="sorriso" t={0.4} molhado />
      </Em>
      <Em x={790} y={900} s={2.75}>
        <Boneco {...ENTREGADOR} expr="neutro" t={0} bone="#d8362b" mochila />
      </Em>
      <Em x={190} y={1680} s={2.45}>
        <Boneco {...JONAS} expr="serio" t={0} tunica barba="#2a2019" />
      </Em>
      <Em x={540} y={1680} s={2.45}>
        <Boneco {...CAPITAO} expr="grito" t={0} tunica barba="#3a3a3a" faixa="#d9c27a" />
      </Em>
      <Em x={890} y={1680} s={2.45}>
        <Boneco {...MARINHEIRO} expr="susto" t={0.4} tunica molhado />
      </Em>
    </svg>
    <Nome x={330} y={925} nome="O homem da porta" sub="diz que é o seu Álvaro" w={440} />
    <Nome x={790} y={925} nome="O entregador" sub="boné e mochila" />
    <Nome x={190} y={1705} nome="Jonas" sub="túnica e barba" w={330} />
    <Nome x={540} y={1705} nome="O capitão" sub="faixa na testa" w={330} />
    <Nome x={890} y={1705} nome="O marinheiro" sub="molhado de chuva" w={330} />
  </AbsoluteFill>
);

const EXPRS: [Expr, string][] = [
  ["sorriso", "Sorriso"],
  ["neutro", "Neutro"],
  ["serio", "Sério"],
  ["susto", "Susto"],
  ["grito", "Grito"],
  ["dormindo", "Dormindo"],
];

export const FolhaExpressoes: React.FC = () => (
  <AbsoluteFill style={{ backgroundColor: CREME }}>
    <Titulo t="EXPRESSÕES" sub="as 6 caras que todo boneco pode fazer" />
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      {EXPRS.map(([e], i) => {
        const x = 190 + (i % 3) * 350;
        const y = 960 + Math.floor(i / 3) * 760;
        return (
          <Em key={e} x={x} y={y} s={2.5}>
            <Boneco {...HOMEM} expr={e} t={0} />
          </Em>
        );
      })}
    </svg>
    {EXPRS.map(([e, nome], i) => (
      <Nome key={e} x={190 + (i % 3) * 350} y={985 + Math.floor(i / 3) * 760} nome={nome} sub={`expr="${e}"`} w={330} />
    ))}
  </AbsoluteFill>
);

type Det = { nome: string; sub: string; b: React.ReactNode; banco?: boolean };
const DETALHES: Det[] = [
  { nome: "Boné", sub: "bone", b: <Boneco {...ENTREGADOR} expr="sorriso" t={0} bone="#2f8f4e" /> },
  { nome: "Mochila", sub: "mochila", b: <Boneco {...ENTREGADOR} expr="neutro" t={0} mochila /> },
  { nome: "Capuz", sub: "capuz", b: <Boneco camisa="#6a4f8f" calca="#23262f" pele="#c9a184" cabelo="#2a2320" expr="serio" t={0} capuz /> },
  { nome: "Túnica", sub: "tunica", b: <Boneco {...JONAS} expr="neutro" t={0} tunica /> },
  { nome: "Barba", sub: "barba", b: <Boneco {...HOMEM} expr="sorriso" t={0} barba="#5a3d25" /> },
  { nome: "Faixa", sub: "faixa", b: <Boneco {...CAPITAO} expr="serio" t={0} tunica faixa="#d9c27a" /> },
  { nome: "Molhado", sub: "molhado", b: <Boneco {...HOMEM} expr="susto" t={0.5} molhado /> },
  { nome: "Sentado", sub: "sentado", b: <Boneco {...ENTREGADOR} expr="sorriso" t={0} sentado />, banco: true },
  { nome: "Mão no vidro", sub: "mao={1}", b: <Boneco {...HOMEM} expr="sorriso" t={0} mao={1} /> },
];

export const FolhaDetalhes: React.FC = () => (
  <AbsoluteFill style={{ backgroundColor: CREME }}>
    <Titulo t="ROUPAS E DETALHES" sub="o que dá para colocar em qualquer boneco" />
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      {DETALHES.map((d, i) => {
        const x = 190 + (i % 3) * 350;
        const y = 720 + Math.floor(i / 3) * 520;
        return (
          <g key={d.nome}>
            {d.banco ? <rect x={x - 70} y={y - 42 * 1.75} width={140} height={42 * 1.75} rx={8} fill="#8a6b45" stroke={INK} strokeWidth={5} /> : null}
            <Em x={x} y={y} s={1.75}>
              {d.b}
            </Em>
          </g>
        );
      })}
    </svg>
    {DETALHES.map((d, i) => (
      <Nome key={d.nome} x={190 + (i % 3) * 350} y={738 + Math.floor(i / 3) * 520} nome={d.nome} sub={d.sub} w={330} />
    ))}
  </AbsoluteFill>
);

// ---------- cenarios limpos (sem legenda, sem etiqueta) ----------
const VINHETA = (
  <>
    <AbsoluteFill style={{ background: "linear-gradient(to bottom, rgba(3,5,16,0.62) 0%, rgba(3,5,16,0.18) 30%, rgba(3,5,16,0) 46%)" }} />
    <AbsoluteFill style={{ background: "radial-gradient(ellipse 75% 62% at 50% 45%, rgba(0,0,0,0) 42%, rgba(3,5,14,0.82) 100%)" }} />
  </>
);
const VINHETA_MAR = <AbsoluteFill style={{ background: "radial-gradient(ellipse 75% 62% at 50% 45%, rgba(0,0,0,0) 40%, rgba(3,5,14,0.85) 100%)" }} />;

const PST = { ledOn: false, poste: 1, luz: 1, chamando: 0, t: 1.2 };
const BANC: Cam = { pos: [0, 1.25, 0], yaw: 0.52, pitch: -0.48, roll: 0, f: 640 };
const PORTA: Cam = { pos: [0, 1.25, 0.2], yaw: 0.16, pitch: -0.06, roll: 0, f: 860 };
const RUA: Cam = { pos: [0, 1.25, 0.3], yaw: -0.02, pitch: 0.13, roll: 0, f: 1350 };
const MESA: Cam = { pos: [0, 1.25, 0], yaw: 0.05, pitch: -0.78, roll: 0, f: 640 };

const MAR_POS: [number, number, number] = [1.25, 0, 2.1];
const GERAL: Cam = { pos: [0, 1.55, 0], yaw: 0.06, pitch: -0.02, roll: 0.03, f: 650 };
const CEU: Cam = { pos: [0, 1.55, 0], yaw: 0, pitch: 0.16, roll: -0.04, f: 620 };
const MAR_CAM: Cam = { pos: [0, 1.55, 0], yaw: Math.atan2(MAR_POS[0], MAR_POS[2]), pitch: 0.02, roll: 0.05, f: 860 };
const PORAO: Cam = { pos: [0, 1.5, 0], yaw: -0.25, pitch: -0.4, roll: 0.02, f: 760 };

const Chuva: React.FC<{ t: number }> = ({ t }) => {
  const gotas: React.ReactNode[] = [];
  for (let i = 0; i < 70; i++) {
    const x0 = ((i * 173.3) % 1300) - 110;
    const v = 2300 + (i % 7) * 260;
    const y = ((t * v + i * 311.7) % 2200) - 140;
    gotas.push(<line key={i} x1={x0 + y * 0.22} y1={y} x2={x0 + y * 0.22 + 20} y2={y + 92} stroke="#cfe4ff" strokeWidth={3} opacity={0.22 + (i % 3) * 0.08} />);
  }
  return (
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      {gotas}
    </svg>
  );
};

const NEIDE = { nome: "Dona Neide 302", cor: "#f7a8d8" };
const SIND = { nome: "Síndico", cor: "#7be08a" };

export const CENAS: Record<string, { nome: string; el: () => React.ReactNode }> = {
  porta: {
    nome: "Portaria: a porta de vidro",
    el: () => (
      <AbsoluteFill style={{ backgroundColor: "#060a18" }}>
        <Portaria cam={PORTA} st={PST} />
        {VINHETA}
      </AbsoluteFill>
    ),
  },
  rua: {
    nome: "Rua: prédio, lua e poste",
    el: () => (
      <AbsoluteFill style={{ backgroundColor: "#060a18" }}>
        <Portaria cam={RUA} st={PST} />
        {VINHETA}
      </AbsoluteFill>
    ),
  },
  bancada: {
    nome: "Bancada do porteiro",
    el: () => (
      <AbsoluteFill style={{ backgroundColor: "#060a18" }}>
        <Portaria cam={BANC} st={{ ...PST, ledOn: true }} />
        {VINHETA}
      </AbsoluteFill>
    ),
  },
  cam_entrada: {
    nome: "Câmera: entrada e calçada",
    el: () => <Cftv entra={1} cam="entrada" frame={90} />,
  },
  cam_corredor: {
    nome: "Câmera: corredor do 8º",
    el: () => <Cftv entra={1} cam="corredor" frame={60} />,
  },
  cam_elevador: {
    nome: "Câmera: elevador",
    el: () => <Cftv entra={1} cam="elevador" frame={150} andar="8" />,
  },
  celular: {
    nome: "Celular: grupo do prédio",
    el: () => (
      <AbsoluteFill style={{ backgroundColor: "#060a18" }}>
        <Portaria cam={MESA} st={PST} />
        {VINHETA}
        <Celular
          entra={1}
          titulo="Cond. Jardim das Acácias"
          sub="Dona Neide, Síndico, você e mais 61"
          avatar="🏢"
          msgs={[
            { ...NEIDE, texto: "quem tá arrastando móvel uma hora dessas???", ap: 1 },
            { ...SIND, texto: "Pessoal, respeitem o horário de silêncio.", ap: 1 },
          ]}
        />
      </AbsoluteFill>
    ),
  },
  pov_porteiro: {
    nome: "Você: mãos do porteiro",
    el: () => {
      const base = proj([0.86, 0.87, 0.5], BANC);
      return (
        <AbsoluteFill style={{ backgroundColor: "#060a18" }}>
          <Portaria cam={BANC} st={{ ...PST, ledOn: true }} />
          <Maos esq={{ x: 250, y: 1850, rot: 9, s: 1.5, sy: 0.5 }} dir={{ x: 900, y: 1590, rot: -24, s: 1.24 }} objetoDir="fone" fioPara={[base.x, base.y]} sombra />
          {VINHETA}
        </AbsoluteFill>
      );
    },
  },
  conves: {
    nome: "Convés na tempestade",
    el: () => (
      <AbsoluteFill style={{ backgroundColor: "#0a0f1c" }}>
        <Navio cam={GERAL} st={{ t: 1.3, raio: 0, onda: 0, carga: true, local: "conves" }} />
        <Chuva t={1.3} />
        {VINHETA_MAR}
      </AbsoluteFill>
    ),
  },
  relampago: {
    nome: "Céu com relâmpago",
    el: () => (
      <AbsoluteFill style={{ backgroundColor: "#0a0f1c" }}>
        <Navio cam={CEU} st={{ t: 2.1, raio: 0.55, onda: 0, carga: true, local: "conves" }} />
        <Chuva t={2.1} />
        {VINHETA_MAR}
      </AbsoluteFill>
    ),
  },
  onda: {
    nome: "Onda gigante",
    el: () => (
      <AbsoluteFill style={{ backgroundColor: "#0a0f1c" }}>
        <Navio cam={{ pos: [0, 1.55, 0], yaw: 0.04, pitch: 0.12, roll: 0.06, f: 600 }} st={{ t: 5.2, raio: 0, onda: 1, carga: false, local: "conves" }} />
        <Chuva t={5.2} />
        {VINHETA_MAR}
      </AbsoluteFill>
    ),
  },
  porao: {
    nome: "Porão do barco",
    el: () => (
      <AbsoluteFill style={{ backgroundColor: "#0a0f1c" }}>
        <Navio cam={PORAO} st={{ t: 18, raio: 0, onda: 0, carga: false, local: "porao" }} />
        {VINHETA_MAR}
      </AbsoluteFill>
    ),
  },
  pov_marinheiro: {
    nome: "Você: mãos na corda",
    el: () => (
      <AbsoluteFill style={{ backgroundColor: "#0a0f1c" }}>
        <Navio cam={MAR_CAM} st={{ t: 9.5, raio: 0, onda: 0, carga: false, local: "conves" }} />
        <Maos esq={{ x: 250, y: 1640, rot: 14, s: 1.2 }} dir={{ x: 840, y: 1600, rot: -14, s: 1.2 }} tema={TEMA_MARINHEIRO} esqPunho objetoDir="punho" corda />
        <Chuva t={9.5} />
        {VINHETA_MAR}
      </AbsoluteFill>
    ),
  },
  pov_gravetos: {
    nome: "Você: o sorteio dos gravetos",
    el: () => (
      <AbsoluteFill style={{ backgroundColor: "#0a0f1c" }}>
        <Navio cam={{ pos: [0, 1.55, 0], yaw: 0.05, pitch: -0.5, roll: 0.03, f: 640 }} st={{ t: 28, raio: 0, onda: 0, carga: false, local: "conves" }} />
        <Maos esq={{ x: 250, y: 1640, rot: 14, s: 1.2 }} dir={{ x: 700, y: 1500, rot: -6, s: 1.3 }} tema={TEMA_MARINHEIRO} esqPunho objetoDir="gravetos" />
        <Chuva t={28} />
        {VINHETA_MAR}
      </AbsoluteFill>
    ),
  },
};

export const CenaSo: React.FC<{ id: string }> = ({ id }) => <AbsoluteFill>{CENAS[id].el()}</AbsoluteFill>;

// Folha 2x2 com quatro cenarios em miniatura.
const ESC = 0.4;
export const FolhaCenarios: React.FC<{ titulo: string; sub: string; ids: string[] }> = ({ titulo, sub, ids }) => (
  <AbsoluteFill style={{ backgroundColor: "#11141c" }}>
    <div style={{ position: "absolute", left: 0, right: 0, top: 46, textAlign: "center", fontFamily: F }}>
      <div style={{ fontWeight: 800, fontSize: 66, color: "#fff" }}>{titulo}</div>
      <div style={{ fontWeight: 500, fontSize: 32, color: "#a9b0c2", marginTop: 4 }}>{sub}</div>
    </div>
    {ids.map((id, i) => {
      const w = 1080 * ESC;
      const h = 1920 * ESC;
      const x = 540 - w - 18 + (i % 2) * (w + 36);
      const y = 196 + Math.floor(i / 2) * (h + 74);
      return (
        <React.Fragment key={id}>
          <div style={{ position: "absolute", left: x - 5, top: y - 5, width: w + 10, height: h + 10, borderRadius: 22, background: "#000", overflow: "hidden", border: "5px solid #2b3142" }}>
            <div style={{ position: "absolute", left: 0, top: 0, width: 1080, height: 1920, transform: `scale(${ESC})`, transformOrigin: "0 0", overflow: "hidden" }}>
              {CENAS[id].el()}
            </div>
          </div>
          <div style={{ position: "absolute", left: x, width: w, top: y + h + 12, textAlign: "center", fontFamily: F, fontWeight: 800, fontSize: 30, color: "#fff" }}>{CENAS[id].nome}</div>
        </React.Fragment>
      );
    })}
  </AbsoluteFill>
);

export const FOLHAS_CENARIOS: Record<string, { titulo: string; sub: string; ids: string[] }> = {
  folha_portaria: { titulo: "A PORTARIA E A RUA", sub: "prédio à noite, lua, estrelas, poste e calçada", ids: ["porta", "rua", "bancada", "cam_entrada"] },
  folha_barco: { titulo: "O BARCO E O MAR", sub: "nuvens, chuva, relâmpago, ondas e o porão", ids: ["conves", "relampago", "onda", "porao"] },
  folha_voce: { titulo: "VOCÊ E AS TELAS", sub: "as mãos de quem assiste, o celular e as câmeras", ids: ["pov_porteiro", "pov_marinheiro", "celular", "cam_corredor"] },
};
