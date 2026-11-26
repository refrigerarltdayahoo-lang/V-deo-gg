import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { CENA, FALAS, TEMPO, VOTO } from "./cristal01_dados";
import { Chao, Feixe, Salao } from "./cena/fundos";
import { Multidao } from "./cena/multidao";
import { Escolha } from "./Escolha";
import { Etiqueta, EtiquetaDireita, Legenda } from "./Legenda";
import { cameraEm, ChaveCam } from "./motor/camera";
import { simulacao } from "./motor/fisica";
import { Palco } from "./motor/Palco";
import { Visual } from "./motor/Personagem";
import { FPS } from "./motor/tempo";

// Exemplo da Fabrica 2D v3: "O Cristal". Desenho do episodio (os dados estao em cristal01_dados.ts).
export const DUR_CRISTAL01 = TEMPO.quadros;
const S = (s: number) => Math.round(s * FPS);

const ESCOLA: Partial<Visual> = { camisa: "#f4f4f2", calca: "#2d3550", manga: "curta", gola: "#2f5fb0", estampa: "#2f5fb0" };
const VISUAIS: Record<string, Visual> = {
  marta: { pele: "#a86c46", cabelo: "#2a1a14", camisa: "#8f6bd1", calca: "#3d3560", penteado: "coque", oculos: "#3a2a5a" },
  teo: { pele: "#e8b993", cabelo: "#e2c06a", penteado: "topete", bone: "#d9433a", ...ESCOLA } as Visual,
  guarda: { pele: "#c9ced8", cabelo: "#c9ced8", camisa: "#a3abbd", calca: "#7d8597", sapato: "#5d6475", elmo: "#c9ced8", lanca: "#7a5a2a", capa: "#9a2b25" },
};

const CAMERA: ChaveCam[] = [
  { t: 0, x: 0.3, y: 1.15, z: 255 },
  { t: 3.2, x: 0.9, z: 300, dur: 1.5 },
  { t: 6.0, x: 1.4, z: 250, dur: 0.4 },
  { t: 10.4, x: 2.6, y: 1.25, z: 330, dur: 0.6 },
  { t: 11.6, x: 1.2, y: 1.15, z: 245, dur: 0.8 },
  { t: 15.0, x: 2.8, y: 1.3, z: 330, dur: 0.5 },
  { t: 17.3, x: 0.2, y: 1.15, z: 255, dur: 0.6 },
  { t: 19.1, x: 0.4, z: 330, dur: 0.4 },
];

export const Cristal01: React.FC = () => {
  const frame = useCurrentFrame();
  const tr = frame / FPS;
  const T = TEMPO.roteiro(tr);
  const sim = simulacao(CENA, TEMPO);
  const cam = cameraEm(CAMERA, T, sim, frame, tr);
  const reacao = T >= 11.4;
  return (
    <AbsoluteFill style={{ backgroundColor: "#2a2340" }}>
      <Palco
        sim={sim}
        frame={frame}
        tr={tr}
        T={T}
        cam={cam}
        visuais={VISUAIS}
        falas={FALAS}
        fundo={
          <g>
            <Salao cam={cam} />
            <Chao cam={cam} tipo="pedra" deParede />
            <Multidao cam={cam} t={tr} de={-6} ate={7} p={0.5} passo={0.55} uniforme={ESCOLA} semente="a" cara={reacao ? "susto" : "neutro"} olha={reacao ? 3.6 : 1.4} />
            <rect x={0} y={0} width={1080} height={1920} fill="#e9dcc0" opacity={0.28} />
            <Multidao cam={cam} t={tr} de={-5} ate={6} p={0.66} passo={0.8} uniforme={ESCOLA} semente="b" cara={reacao ? "grito" : "sorriso"} olha={reacao ? 3.6 : 1.4} braco={T >= 17.4 ? "aponta" : "solto"} />
            <rect x={0} y={0} width={1080} height={1920} fill="#e9dcc0" opacity={0.2} />
          </g>
        }
        frente={<Feixe t={tr} x={820} largura={380} />}
      />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse 85% 70% at 50% 45%, rgba(0,0,0,0) 50%, rgba(20,14,40,0.55) 100%)" }} />
      <Etiqueta texto="EP. 1" cor="#2f5fb0" />
      <EtiquetaDireita texto="💎 O CRISTAL" cor="#7a2a3a" />
      <Legenda falas={FALAS} T={T} />
      <Escolha q={Math.round(frame - S(VOTO))} dur={S(5)} a="CORRER" b="ASSUMIR" sa="sair do castelo agora" sb="contar a verdade pro guarda" ia="🏃" ib="🙋" />
    </AbsoluteFill>
  );
};
