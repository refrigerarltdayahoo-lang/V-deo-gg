import React from "react";
import { AbsoluteFill } from "remotion";
import { fontFamily } from "./fontes";
import { Boneco, DefsV3, DESENHOS3, Visual3 } from "./motor3/boneco";
import { Ambiente, Cam3, Cena3D, Luz, SombraDiagonal, visualFigurante } from "./motor3/cena3d";
import { Braco, Cena3, EstAtor3, Expr, simula3 } from "./motor3/fisica3";
import { criaTempo } from "./motor3/tempo";

// Folhas de fotos da Fabrica 2D v3. npx remotion still src/index.ts folha-personagens out/fotos/folha-personagens.png
const E = (x: Partial<EstAtor3> = {}): EstAtor3 => ({ x: 0, z: 0, y: 0, ang: 0, v: 0, passo: 0, ritmo: 0, pose: "em_pe", cara: "neutro", braco: "solto", bracoAntes: "solto", bracoK: 1, segura: null, pegaK: 0, olhar: "frente", amassa: 0, ...x });
const ESCOLA: Partial<Visual3> = { camisa: "#f5f5f2", calca: "#2c3552", manga: "curta", friso: "#2f5fb0", escudo: "#2f5fb0" };
export const ELENCO3: { nome: string; sub: string; v: Visual3 }[] = [
  { nome: "Téo", sub: "uniforme, boné", v: { pele: "#f0c08e", cabelo: "#e9c46a", bone: "#d9433a", ...ESCOLA } as Visual3 },
  { nome: "Lara", sub: "uniforme, cabelo longo", v: { pele: "#8a5636", cabelo: "#e9c46a", penteado: "longo", ...ESCOLA } as Visual3 },
  { nome: "Caio", sub: "uniforme, cacheado", v: { pele: "#b9784b", cabelo: "#1c1410", penteado: "cacheado", ...ESCOLA } as Visual3 },
  { nome: "Dona Marta", sub: "manga longa", v: { pele: "#8a5636", cabelo: "#2a1a14", camisa: "#26304f", calca: "#2f4a8f", penteado: "longo", manga: "longa" } },
  { nome: "Guarda", sub: "elmo, lança, capa", v: { pele: "#c9ced8", cabelo: "#c9ced8", camisa: "#a3abbd", calca: "#7d8597", sapato: "#5d6475", manga: "longa", elmo: "#c9ced8", lanca: "#7a5a2a", capa: "#9a2b25" } },
  { nome: "Rei", sub: "coroa, barba, capa", v: { pele: "#e2a877", cabelo: "#6b4a2f", barba: "#6b4a2f", camisa: "#b8322b", calca: "#7a1f1f", manga: "longa", coroa: "#f0c43a", capa: "#7a1f1f" } },
];
const Titulo: React.FC<{ t: string; s: string }> = ({ t, s }) => (
  <div style={{ position: "absolute", top: 70, width: "100%", textAlign: "center", fontFamily, color: "#fff7e3", textShadow: "0 4px 0 rgba(0,0,0,.35)" }}>
    <div style={{ fontWeight: 800, fontSize: 84, textTransform: "uppercase", WebkitTextStroke: "12px #1c1726", paintOrder: "stroke fill" }}>{t}</div>
    <div style={{ fontWeight: 500, fontSize: 34, opacity: 0.9 }}>{s}</div>
  </div>
);
const Fundo: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <AbsoluteFill style={{ background: "radial-gradient(ellipse 90% 70% at 50% 40%, #e9cf8e, #b98d4e 60%, #4a3360)" }}>{children}</AbsoluteFill>
);
const Rot: React.FC<{ x: number; y: number; t: string; s?: string }> = ({ x, y, t, s }) => (
  <div style={{ position: "absolute", left: x - 170, width: 340, top: y, textAlign: "center", fontFamily, color: "#fff", textShadow: "0 3px 0 rgba(0,0,0,.4)" }}>
    <div style={{ fontWeight: 800, fontSize: 40, WebkitTextStroke: "8px #1c1726", paintOrder: "stroke fill" }}>{t}</div>
    {s ? <div style={{ fontWeight: 500, fontSize: 26 }}>{s}</div> : null}
  </div>
);
const Pe: React.FC<{ x: number; y: number; s: number; children: React.ReactNode }> = ({ x, y, s, children }) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    <ellipse cx={0} cy={0} rx={42} ry={9} fill="#1c1726" opacity={0.3} />
    {children}
  </g>
);
const pos = (i: number, cols: number, x0: number, dx: number, y0: number, dy: number) => ({ x: x0 + (i % cols) * dx, y: y0 + Math.floor(i / cols) * dy });

export const FolhaPersonagens: React.FC = () => (
  <Fundo>
    <Titulo t="Personagens" s="Fábrica 2D v3 · desenho animado 3D" />
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      <DefsV3 />
      {ELENCO3.map((p, i) => {
        const g = pos(i, 3, 190, 350, 860, 760);
        return <Pe key={i} x={g.x} y={g.y} s={2.45}><Boneco v={p.v} e={E({ cara: i === 4 ? "neutro" : "canta" })} rel={i % 2 ? -12 : 12} t={0.3 + i} semente={i / 7} /></Pe>;
      })}
    </svg>
    {ELENCO3.map((p, i) => {
      const g = pos(i, 3, 190, 350, 860, 760);
      return <Rot key={i} x={g.x} y={g.y + 24} t={p.nome} s={p.sub} />;
    })}
  </Fundo>
);

const CARAS: Expr[] = ["neutro", "canta", "sorriso", "risada", "susto", "grito", "serio", "triste", "dormindo"];
export const FolhaExpressoes: React.FC = () => (
  <Fundo>
    <Titulo t="Expressões" s='cara: "..." em qualquer ação' />
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      <DefsV3 />
      {CARAS.map((c, i) => {
        const g = pos(i, 3, 190, 350, 740, 540);
        return <Pe key={i} x={g.x} y={g.y} s={1.95}><Boneco v={ELENCO3[1].v} e={E({ cara: c })} rel={0} t={0.4} semente={0.5} /></Pe>;
      })}
    </svg>
    {CARAS.map((c, i) => {
      const g = pos(i, 3, 190, 350, 740, 540);
      return <Rot key={i} x={g.x} y={g.y + 20} t={c} />;
    })}
  </Fundo>
);

const POSES: [string, Partial<EstAtor3>, number][] = [
  ["acena", { braco: "acena" as Braco, cara: "sorriso" }, 10], ["aponta", { braco: "aponta" as Braco, cara: "serio" }, 30], ["bracos_cima", { braco: "bracos_cima" as Braco, cara: "risada" }, 0],
  ["cintura", { braco: "cintura" as Braco, cara: "serio" }, 0], ["cruza", { braco: "cruza" as Braco, cara: "triste" }, 0], ["coca", { braco: "coca" as Braco, cara: "susto" }, 15],
  ["andando", { ritmo: 1, passo: 1.2, cara: "neutro" }, 70], ["de costas", { cara: "neutro" }, 180], ["caído", { pose: "caido", cara: "susto" }, 0],
];
export const FolhaPoses: React.FC = () => (
  <Fundo>
    <Titulo t="Poses" s="braco, vira, anda, tomba" />
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      <DefsV3 />
      {POSES.map(([, e, rel], i) => {
        const g = pos(i, 3, 190, 350, 760, 540);
        return <Pe key={i} x={g.x} y={g.y} s={1.9}><Boneco v={ELENCO3[0].v} e={E(e)} rel={rel} t={0.6} semente={0.2} /></Pe>;
      })}
    </svg>
    {POSES.map(([n], i) => {
      const g = pos(i, 3, 190, 350, 760, 540);
      return <Rot key={i} x={g.x} y={g.y + 20} t={n} />;
    })}
  </Fundo>
);

// ---------- ambientes: tres salas montadas com o mesmo motor ----------
const AMB: { nome: string; a: Ambiente; cena: Cena3; cam: Cam3 }[] = [
  {
    nome: "Castelo", a: { largura: 9, fundo: 12, altura: 5.5, parede: "#dcc69a", chao: "#cbb48a", padrao: "pedra", faixas: "#f0c43a" },
    cam: { x: 0, y: 1.7, z: -1, ax: 0, ay: 1.4, az: 8, f: 820 },
    cena: { atores: [], solidos: [{ id: "c1", desenho: "coluna", x: -3.6, z: 4, w: 0.8, d: 0.8, h: 5.5 }, { id: "c2", desenho: "coluna", x: 3.6, z: 4, w: 0.8, d: 0.8, h: 5.5 }, { id: "t", desenho: "trono", x: 0, z: 11.2, w: 1.2, d: 0.8, h: 1.9 }, { id: "b", desenho: "estandarte", x: -1.6, y: 2.2, z: 11.95, w: 0.9, d: 0.05, h: 1.7, fundo: true }, { id: "b2", desenho: "estandarte", x: 1.6, y: 2.2, z: 11.95, w: 0.9, d: 0.05, h: 1.7, fundo: true }, { id: "p", desenho: "pedestal", x: 0.8, z: 6, w: 0.6, d: 0.6, h: 1.05 }], objetos: [{ id: "k", desenho: "cristal", x: 0.8, z: 6, r: 0.13, h: 0.36, massa: 2 }], figurantes: [[-1.8, 4.2], [-1, 5.5], [1.8, 4.6], [-2.4, 7.5], [2.2, 8], [0, 9]].map(([x, z], i) => ({ x, z, semente: i })), acoes: [] },
  },
  {
    nome: "Corredor da escola", a: { largura: 6, fundo: 16, altura: 3.4, parede: "#e9e2cf", chao: "#b9c3cc", padrao: "azulejo" },
    cam: { x: 0, y: 1.6, z: -1, ax: 0, ay: 1.3, az: 10, f: 820 },
    cena: { atores: [], solidos: [{ id: "a1", desenho: "armario", x: -2.7, z: 5, w: 0.5, d: 2.4, h: 2 }, { id: "a2", desenho: "armario", x: 2.7, z: 7, w: 0.5, d: 2.4, h: 2 }, { id: "q", desenho: "quadro", x: 0, y: 1.2, z: 15.95, w: 1.6, d: 0.05, h: 1, fundo: true }, { id: "pl", desenho: "planta", x: -2.4, z: 11, w: 0.6, d: 0.6, h: 1.1 }], objetos: [{ id: "bola", desenho: "bola", x: 0.6, z: 4, r: 0.12, massa: 0.4 }], figurantes: [[-1.2, 4.5], [1, 6], [-0.5, 9], [1.4, 11]].map(([x, z], i) => ({ x, z, semente: 10 + i })), acoes: [] },
  },
  {
    nome: "Sala de aula", a: { largura: 8, fundo: 9, altura: 3.2, parede: "#cfe1ea", chao: "#c79a6a", padrao: "madeira" },
    cam: { x: 0, y: 1.8, z: -1, ax: 0, ay: 1.1, az: 6, f: 820 },
    cena: { atores: [], solidos: [{ id: "j", desenho: "janela", x: -2.2, y: 1, z: 8.95, w: 1.6, d: 0.05, h: 1.2, fundo: true }, { id: "pt", desenho: "porta", x: 2.4, z: 8.95, w: 1, d: 0.05, h: 2.1, fundo: true }, ...[-2, 0, 2].flatMap((x, i) => [{ id: `m${i}`, desenho: "mesa", x, z: 4.5, w: 1, d: 0.6, h: 0.75 }, { id: `d${i}`, desenho: "cadeira", x, z: 5.3, w: 0.45, d: 0.45, h: 0.9 }])], objetos: [], figurantes: [[-1, 3], [1, 3.2]].map(([x, z], i) => ({ x, z, semente: 20 + i })), acoes: [] },
  },
];
const TEMPO1 = criaTempo([], [], 1 / 30);
export const FolhaAmbientes: React.FC = () => (
  <Fundo>
    <Titulo t="Ambientes" s="salas em perspectiva, figurantes e luz" />
    {AMB.map((m, i) => {
      const sim = simula3(m.cena, TEMPO1);
      return (
        <div key={i} style={{ position: "absolute", left: 40, top: 270 + i * 545, width: 1000, height: 510, borderRadius: 36, overflow: "hidden", boxShadow: "0 18px 40px rgba(20,10,40,.35)" }}>
          <div style={{ position: "absolute", left: -40, top: -650, width: 1080, height: 1920 }}>
            <Cena3D sim={sim} frame={0} tr={0} T={0} cam={m.cam} visuais={{}} ambiente={m.a} figurantes={{ visual: (k) => visualFigurante(m.cena.figurantes![k].semente ?? k, ESCOLA), cara: () => "neutro" }} foco={6} atras={i === 0 ? <SombraDiagonal /> : null} frente={i === 0 ? <Luz t={0} /> : null} />
          </div>
          <div style={{ position: "absolute", left: 26, top: 20, fontFamily, fontWeight: 800, fontSize: 40, color: "#fff", background: "rgba(28,23,38,.55)", padding: "4px 20px 8px", borderRadius: 22 }}>{m.nome}</div>
        </div>
      );
    })}
  </Fundo>
);
export const _usa = DESENHOS3;
