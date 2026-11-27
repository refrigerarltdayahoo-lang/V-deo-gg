import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { CENA, CENA_FORA, FALAS, fim, ini, T_CARTAS, T_FORA, T_OLHOS, T_PARA, TEMPO, TURMA, VOTO } from "./relogio01_dados";
import { fontFamily } from "./fontes";
import { Etiqueta, EtiquetaDireita } from "./Legenda";
import { Visual3 } from "./motor3/boneco";
import { Ambiente, base, cameraEm3, Cena3D, ChaveCam3, Legenda3, Luz, projeta, SombraDiagonal, visualFigurante } from "./motor3/cena3d";
import { simulacao3 } from "./motor3/fisica3";
import { FPS } from "./motor3/tempo";

// A Turma do Relógio, parte 1 (Fábrica 2D v3). Desenho do episódio; os dados estão em relogio01_dados.ts.
export const DUR_RELOGIO01 = TEMPO.quadros;
const S = (s: number) => Math.round(s * FPS);

const ESCOLA: Partial<Visual3> = { camisa: "#f5f5f2", calca: "#2c3552", manga: "curta", friso: "#2f5fb0", escudo: "#2f5fb0" };
const ARMADURA: Visual3 = { pele: "#c9ced8", cabelo: "#c9ced8", camisa: "#a3abbd", calca: "#7d8597", sapato: "#5d6475", manga: "longa", elmo: "#c9ced8", lanca: "#7a5a2a", capa: "#9a2b25" };
const visuais = (T: number): Record<string, Visual3> => ({
  arthur: { pele: "#e2a877", cabelo: "#3a2618", penteado: "curto", ...ESCOLA } as Visual3,
  juca: { pele: "#b9784b", cabelo: "#1c1410", bone: "#d9433a", ...ESCOLA } as Visual3,
  mel: { pele: "#8a5636", cabelo: "#2a1a14", penteado: "rabo", ...ESCOLA } as Visual3,
  pedro: { pele: "#f0c08e", cabelo: "#5a3a22", penteado: "topete", oculos: "#2a2a35", ...ESCOLA } as Visual3,
  tom: { pele: "#f3cfa8", cabelo: "#e9c46a", penteado: "curto", ...ESCOLA } as Visual3,
  arlindo: { pele: "#c98d5f", cabelo: "#d9d4c9", penteado: "careca", barba: "#d9d4c9", camisa: "#6b4a2f", calca: "#3a3a44", manga: "longa" },
  celia: { pele: "#a86c46", cabelo: "#2a1a14", penteado: "coque", oculos: "#3a2a5a", camisa: "#8f6bd1", calca: "#2f3550", manga: "longa" },
  arm1: ARMADURA, arm2: ARMADURA, arm3: ARMADURA,
  estatua: { pele: "#9aa0ab", cabelo: "#9aa0ab", camisa: "#8e95a1", calca: "#7b818d", sapato: "#6b717d", manga: "longa", elmo: "#a3a9b4", coroa: "#c9a24a", capa: "#6f6280", olhosVermelhos: T >= T_OLHOS },
  motorista: { pele: "#e2a877", cabelo: "#2a1a14", bone: "#2f5fb0", barba: "#2a1a14", camisa: "#2f5fb0", calca: "#2c3552", manga: "curta" },
});
const MUSEU: Ambiente = { largura: 13, fundo: 16, altura: 10, parede: "#dcc69a", chao: "#d2b27c", teto: "#b9a275", padrao: "pedra", faixas: "#f0c43a" };
const FORA: Ambiente = { largura: 40, fundo: 30, altura: 3, parede: "#9aa36f", chao: "#6a6f7c", padrao: "liso", aberto: true, ceu: ["#f4a46a", "#ffe2a8"] };

type K = [number, number, number, number, number, number, number, number, number];
const k = (t: number, c: K, dur?: number): ChaveCam3 => ({ t, x: c[0], y: c[1], z: c[2], ax: c[3], ay: c[4], az: c[5], f: c[6], foco: c[7], corte: !dur, dur });
const CAMERA: ChaveCam3[] = [
  k(0, [0.15, 1.25, 0.4, 0.1, 1.6, 8, 900, 2.8, 0]),
  k(ini(2), [0, 1.45, 1.4, 0, 1.45, 3, 1250, 1.6, 0]),
  k(ini(3), [0.2, 1.5, -0.6, 0, 1.3, 4, 1000, 4.4, 0]),
  k(ini(4), [1.5, 1.55, 3.8, 1.9, 1.5, 6.3, 1150, 2.5, 0]),
  k(ini(5), [-1.0, 1.55, 4.2, -1.5, 1.5, 6.7, 1150, 2.5, 0]),
  k(ini(6), [0.2, 1.9, -1.2, 0.4, 1.3, 8.5, 900, 9, 0]),
  k(ini(7), [-0.9, 1.5, 8.3, 0.6, 1.6, 10.3, 1000, 2.5, 0]),
  k(ini(8), [-0.6, 1.5, 4.5, -1.5, 1.6, 6.7, 1200, 2.3, 0]),
  k(ini(9), [-1.2, 1.35, 2.4, -1.3, 1.45, 4.3, 1200, 1.9, 0]),
  k(T_PARA, [0, 1.7, 0.3, 0, 1.3, 8, 850, 5, 0]),
  k(ini(11), [1.8, 1.45, 2.3, 1.9, 1.5, 4, 1150, 1.7, 0]),
  k(ini(12), [-0.4, 1.5, 3.9, -1.2, 1.5, 6.2, 1050, 2.4, 0]),
  k(T_CARTAS, [0.4, 1.6, 5.6, 0.6, 2.0, 10.6, 950, 5, 0]),
  k(ini(14), [-0.1, 1.35, 3.9, -1.05, 1.3, 5.75, 1000, 2.1, 0]),
  k(ini(16), [-1.2, 1.4, 1.6, -2.4, 1.3, 3.7, 1050, 2.3, 0]),
  k(ini(18), [0.8, 1.5, 2.2, 0.9, 1.6, 4.6, 950, 2.4, 0]),
  k(ini(19), [-1.0, 1.4, 2.4, -1.4, 1.4, 4.3, 1100, 2, 0]),
  k(ini(21), [0, 1.45, 1.3, 0, 1.45, 3, 1250, 1.7, 0]),
  k(ini(22), [0.2, 1.5, 0.6, 0.2, 1.3, 4.5, 950, 3.5, 0]),
  k(ini(23), [0, 1.45, 1.3, 0, 1.45, 3, 1250, 1.7, 0]),
  k(ini(24), [1.6, 1.6, 6.0, 2.6, 1.7, 9.6, 1100, 3.7, 0]),
  k(ini(25), [-0.8, 1.5, 3.6, -1.0, 1.5, 5.7, 1150, 2.1, 0]),
  k(ini(26), [0.5, 1.9, -1.5, -0.5, 1.2, 6, 850, 6, 0]),
  k(ini(27), [0.8, 1.6, 1.8, -1.2, 1.4, 6.5, 900, 4, 0]),
  k(ini(28), [-3.6, 1.4, 2.8, -5.6, 1.4, 4.4, 1100, 2.2, 0]),
  k(ini(29), [0.5, 1.6, 3.6, -6, 1.3, 3.6, 850, 5, 0]),
  k(ini(30), [-2.8, 1.5, 3.0, -6.2, 1.3, 3.6, 950, 3.2, 0]),
  k(fim(30) + 3.1, [2.6, 1.5, -0.6, 3.2, 1.3, 2.4, 950, 2.8, 0]),
  k(ini(32), [3.6, 1.45, 0.6, 4.1, 1.5, 2.4, 1150, 1.8, 0]),
  k(fim(33) + 0.1, [3.2, 1.6, -0.8, 3.8, 1.0, 2.6, 850, 3.2, 0]),
  k(ini(34), [2.2, 1.45, 0.8, 2.6, 1.5, 2.5, 1150, 1.7, 0]),
  k(ini(35), [2.0, 1.45, 0.2, 2.2, 1.5, 1.6, 1250, 1.4, 0]),
  k(ini(36), [3.0, 2.6, 0.0, 3.1, 0.8, 2.3, 900, 2.8, 0]),
  k(ini(37), [3.6, 1.2, 0.2, 1.0, 3.5, 13.4, 800, 9, 0]),
  k(T_OLHOS, [1.0, 3.2, 8.0, 0, 5.2, 13.6, 1100, 5.6, 0]),
  k(ini(38), [4.0, 1.5, 5.6, 4.4, 1.45, 2.2, 1100, 3.4, 0]),
  k(ini(39), [3.9, 1.4, 4.4, 4.4, 1.4, 1.2, 1100, 3.2, 0]),
  k(ini(40), [2.2, 1.45, 0.3, 2.0, 1.5, 2.4, 1200, 2.1, 0]),
  k(T_FORA, [0, 1.6, -0.5, 0.2, 2.0, 8, 850, 3.7, 0]),
];

const CARTAS: { t: number; nome: string; poder: string; cor: string; icone: string; gira?: boolean }[] = [
  { t: ini(14), nome: "MEL", poder: "FORÇA", cor: "#e2524a", icone: "💪" },
  { t: ini(16), nome: "PEDRO", poder: "VELOCIDADE", cor: "#2f8fd6", icone: "⚡" },
  { t: ini(18), nome: "JUCA", poder: "VOO", cor: "#3fae6f", icone: "🪶" },
  { t: ini(19), nome: "TOM", poder: "INVISÍVEL", cor: "#8f6bd1", icone: "👻" },
  { t: ini(21), nome: "ARTHUR", poder: "DESENHISTA", cor: "#e0a52a", icone: "✏️", gira: true },
];
const Carta: React.FC<{ T: number }> = ({ T }) => {
  const c = [...CARTAS].reverse().find((x) => T >= x.t && T < x.t + (x.gira ? 4.2 : 2.6));
  if (!c) return null;
  const k = Math.min(1, (T - c.t) / 0.25);
  const giro = c.gira ? Math.cos(Math.min(1, (T - c.t) / 1.4) * Math.PI * 4) : 1;
  const frente = !c.gira || T - c.t > 1.4 || giro > 0;
  return (
    <div style={{ position: "absolute", left: 690, top: 250, width: 300, height: 420, transformOrigin: "100% 0", transform: `scale(${(0.5 + 0.5 * k) * Math.max(0.06, Math.abs(giro))}, ${0.5 + 0.5 * k})`, opacity: k, borderRadius: 34, background: frente ? `linear-gradient(160deg, #fff8e1, ${c.cor})` : "linear-gradient(160deg, #3a2a6a, #1c1640)", border: "10px solid #f0c43a", boxShadow: "0 0 60px rgba(255,220,120,0.9), 0 18px 0 rgba(0,0,0,0.3)", display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", fontFamily }}>
      {frente ? (
        <>
          <div style={{ fontSize: 110 }}>{c.icone}</div>
          <div style={{ fontWeight: 800, fontSize: 36, color: "#1c1726", marginTop: 8 }}>{c.nome}</div>
          <div style={{ fontWeight: 800, fontSize: c.poder.length > 9 ? 38 : 48, color: "#fff", WebkitTextStroke: "10px #1c1726", paintOrder: "stroke fill" }}>{c.poder}</div>
        </>
      ) : (
        <div style={{ fontSize: 140, color: "#f0c43a" }}>⏰</div>
      )}
    </div>
  );
};

// Tela final: "CURTE PRA PARTE 2"
const Curte: React.FC<{ q: number }> = ({ q }) => {
  if (q < 0) return null;
  const p = (de: number) => Math.min(1, Math.max(0, (q - de) / 6));
  const bate = 1 + 0.08 * Math.max(0, Math.sin(q / 4.5));
  const txt: React.CSSProperties = { position: "absolute", left: 60, width: 960, textAlign: "center", fontFamily, fontWeight: 800, textTransform: "uppercase", WebkitTextStroke: "18px #0e0c14", paintOrder: "stroke fill" };
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{ background: "rgba(10,8,30,0.72)", opacity: Math.min(1, q / 6) }} />
      <div style={{ ...txt, top: 520, fontSize: 104, color: "#fff", opacity: p(0), transform: `scale(${0.6 + 0.4 * p(0)})` }}>CURTE</div>
      <div style={{ position: "absolute", left: 0, width: 1080, top: 680, textAlign: "center", fontSize: 260, opacity: p(5), transform: `scale(${(0.4 + 0.6 * p(5)) * bate})` }}>❤️</div>
      <div style={{ ...txt, top: 1010, fontSize: 92, color: "#ffd94a", opacity: p(10), transform: `scale(${0.6 + 0.4 * p(10)})` }}>PRA PARTE 2</div>
    </AbsoluteFill>
  );
};

export const Relogio01: React.FC = () => {
  const frame = useCurrentFrame();
  const tr = frame / FPS;
  const T = TEMPO.roteiro(tr);
  const fora = T >= T_FORA;
  const cena = fora ? CENA_FORA : CENA;
  const sim = simulacao3(cena, TEMPO);
  const cam = cameraEm3(CAMERA, T, sim, frame, tr);
  const parado = T >= T_PARA;
  const est = sim.quadros[Math.min(frame, sim.quadros.length - 1)].atores.estatua;
  const tremor = !fora && est && est.v > 0.05 ? 9 * Math.sin(tr * 31) * Math.abs(Math.sin(est.passo)) : 0;
  const tomVis = T >= ini(19) + 0.4 && T < ini(28) - 0.3 ? (T < ini(19) + 1.0 ? 1 - (T - ini(19) - 0.4) / 0.6 : 0) : 1;
  const flash = Math.max(0, 1 - Math.abs(T - T_PARA) / (T < T_PARA ? 0.35 : 0.9));
  // cartas voando do relogio
  const voo = T >= T_CARTAS && T < T_CARTAS + 1.6 && !fora ? (T - T_CARTAS) / 1.6 : -1;
  const origem = projeta(base(cam), [0.6, 2.3, 10.6]);
  return (
    <AbsoluteFill style={{ backgroundColor: "#1b1640" }}>
      <AbsoluteFill style={{ transform: `translate(${tremor}px, ${tremor * 0.6}px)` }}>
        <Cena3D
          sim={sim}
          frame={frame}
          tr={tr}
          T={T}
          cam={cam}
          visuais={visuais(T)}
          falas={FALAS}
          ambiente={fora ? FORA : MUSEU}
          opacidade={(id) => (id === "tom" ? tomVis : 1)}
          figurantes={{
            visual: (i) => visualFigurante(40 + i, ESCOLA),
            cara: (i) => (parado ? (["risada", "sorriso", "susto", "canta"] as const)[i % 4] : T > ini(6) ? (i % 2 ? "risada" : "sorriso") : "neutro"),
            braco: (i) => (parado || T > ini(6) ? (["acena", "solto", "bracos_cima", "aponta"] as const)[i % 4] : "solto"),
          }}
          atras={fora ? null : <SombraDiagonal />}
          frente={<Luz t={parado ? T_PARA : tr} x={640} largura={480} />}
        />
      </AbsoluteFill>
      {parado && T < VOTO ? <AbsoluteFill style={{ background: "radial-gradient(ellipse 80% 70% at 50% 45%, rgba(120,170,255,0) 45%, rgba(60,90,200,0.35) 100%)", mixBlendMode: "multiply" }} /> : null}
      {voo >= 0
        ? [-2, -1, 0, 1, 2].map((i) => (
            <div key={i} style={{ position: "absolute", left: origem.x - 40 + i * 190 * voo, top: origem.y - 60 - 260 * Math.sin(voo * Math.PI) + 200 * voo, width: 80, height: 112, borderRadius: 12, background: "linear-gradient(160deg,#fff8e1,#f0c43a)", border: "5px solid #fff", boxShadow: "0 0 40px #ffd76a", transform: `rotate(${i * 20 * voo + voo * 360}deg)`, opacity: 1 - Math.max(0, voo - 0.85) * 6 }} />
          ))
        : null}
      <Carta T={T} />
      <AbsoluteFill style={{ background: "#fffbe8", opacity: flash }} />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse 80% 65% at 50% 45%, rgba(0,0,0,0) 55%, rgba(16,10,40,0.55) 100%)" }} />
      {T < VOTO ? <Etiqueta texto="PARTE 1" cor="#e2524a" /> : null}
      {T < VOTO ? <EtiquetaDireita texto="⏰ A TURMA DO RELÓGIO" cor="#2f3a7a" /> : null}
      <Legenda3 falas={FALAS} T={T} />
      <Curte q={frame - S(VOTO)} />
    </AbsoluteFill>
  );
};
export const _turma = TURMA;
