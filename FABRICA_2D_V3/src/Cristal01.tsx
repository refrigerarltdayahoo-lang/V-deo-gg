import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { CENA, FALAS, TEMPO, TURMA, VOTO } from "./cristal01_dados";
import { Escolha } from "./Escolha";
import { Etiqueta, EtiquetaDireita } from "./Legenda";
import { Visual3 } from "./motor3/boneco";
import { Ambiente, cameraEm3, Cena3D, ChaveCam3, Legenda3, Luz, SombraDiagonal, visualFigurante } from "./motor3/cena3d";
import { simulacao3 } from "./motor3/fisica3";
import { FPS } from "./motor3/tempo";

// Exemplo da Fabrica 2D v3: "O Cristal". Desenho do episodio (os dados estao em cristal01_dados.ts).
export const DUR_CRISTAL01 = TEMPO.quadros;
const S = (s: number) => Math.round(s * FPS);

const ESCOLA: Partial<Visual3> = { camisa: "#f5f5f2", calca: "#2c3552", manga: "curta", friso: "#2f5fb0", escudo: "#2f5fb0" };
const GUARDA: Visual3 = { pele: "#c9ced8", cabelo: "#c9ced8", camisa: "#a3abbd", calca: "#7d8597", sapato: "#5d6475", manga: "longa", elmo: "#c9ced8", lanca: "#7a5a2a", capa: "#9a2b25" };
const VISUAIS: Record<string, Visual3> = {
  marta: { pele: "#8a5636", cabelo: "#2a1a14", camisa: "#26304f", calca: "#2f4a8f", penteado: "longo", manga: "longa" },
  teo: { pele: "#f0c08e", cabelo: "#e9c46a", penteado: "curto", bone: "#d9433a", ...ESCOLA } as Visual3,
  guarda: GUARDA,
};
const SALAO: Ambiente = { largura: 12, fundo: 14, altura: 10, parede: "#dcc69a", chao: "#d2b27c", teto: "#b9a275", padrao: "pedra", faixas: "#f0c43a" };

const CAMERA: ChaveCam3[] = [
  { t: 0, x: 0.15, y: 1.25, z: 1.15, ax: 0.3, ay: 1.95, az: 8, f: 900, foco: 1.9 },
  { t: 3.0, x: 0.3, y: 1.5, z: 1.3, ax: 0.8, ay: 1.1, az: 6.2, f: 1000, dur: 1.6 },
  { t: 6.0, x: -1.0, y: 1.6, z: 4.4, ax: -1.6, ay: 1.5, az: 8.3, f: 1150, corte: true },
  { t: 6.7, x: 0.6, y: 1.9, z: -1.6, ax: 2.0, ay: 0.8, az: 7.0, f: 950, corte: true },
  { t: 10.4, x: 2.4, y: 1.7, z: 7.2, ax: 2.7, ay: 1.6, az: 10.6, f: 1250, corte: true },
  { t: 11.6, x: -0.2, y: 1.7, z: 1.4, ax: -0.4, ay: 1.3, az: 6.8, f: 1000, corte: true },
  { t: 15.0, x: 2.6, y: 1.6, z: 3.6, ax: 3.9, ay: 1.5, az: 7.3, f: 1150, corte: true },
  { t: 17.3, x: -1.0, y: 1.6, z: 4.6, ax: -1.6, ay: 1.5, az: 8.3, f: 1100, corte: true },
  { t: 19.1, x: 0.6, y: 1.25, z: 3.4, ax: 0.7, ay: 1.05, az: 6.0, f: 1200, corte: true },
];

export const Cristal01: React.FC = () => {
  const frame = useCurrentFrame();
  const tr = frame / FPS;
  const T = TEMPO.roteiro(tr);
  const sim = simulacao3(CENA, TEMPO);
  const cam = cameraEm3(CAMERA, T, sim, frame, tr);
  const reacao = T >= 11.4;
  return (
    <AbsoluteFill style={{ backgroundColor: "#1b1640" }}>
      <Cena3D
        sim={sim}
        frame={frame}
        tr={tr}
        T={T}
        cam={cam}
        visuais={VISUAIS}
        falas={FALAS}
        ambiente={SALAO}
        figurantes={{
          visual: (i) => (i < TURMA.length ? visualFigurante(i, ESCOLA) : GUARDA),
          cara: (i) => (i >= TURMA.length ? "neutro" : reacao ? (i % 2 ? "grito" : "susto") : T < 2.6 ? "canta" : "neutro"),
          braco: (i) => (i < TURMA.length && T >= 17.4 && i % 3 === 0 ? "aponta" : "solto"),
          olhaPara: reacao ? [2.7, 10.6] : undefined,
        }}
        atras={<SombraDiagonal />}
        frente={<Luz t={tr} x={640} largura={480} />}
      />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse 80% 65% at 50% 45%, rgba(0,0,0,0) 55%, rgba(16,10,40,0.6) 100%)" }} />
      <Etiqueta texto="EP. 1" cor="#2f5fb0" />
      <EtiquetaDireita texto="💎 O CRISTAL" cor="#7a2a3a" />
      <Legenda3 falas={FALAS} T={T} />
      <Escolha q={Math.round(frame - S(VOTO))} dur={S(5)} a="CORRER" b="ASSUMIR" sa="sair do castelo agora" sb="contar a verdade pro guarda" ia="🏃" ib="🙋" />
    </AbsoluteFill>
  );
};
