import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { BASE, CENA, FALAS, TEMPO, VOTO } from "./caixa01_dados";
import { Chao, Parede } from "./cena/fundos";
import { Escolha } from "./Escolha";
import { Etiqueta, EtiquetaDireita, Legenda } from "./Legenda";
import { Cam, cameraEm, ChaveCam } from "./motor/camera";
import { simulacao } from "./motor/fisica";
import { Palco } from "./motor/Palco";
import { Visual } from "./motor/Personagem";
import { FPS } from "./motor/tempo";

// Exemplo da Fabrica 2D v2: "A Caixa que Pula". Desenho do episodio (os dados estao em caixa01.ts).
export const DUR_CAIXA01 = TEMPO.quadros;
const S = (s: number) => Math.round(s * FPS);
void BASE;

const VISUAIS: Record<string, Visual> = {
  bia: { pele: "#9a6444", cabelo: "#2a1a14", camisa: "#f4c04e", calca: "#3d5f9e", penteado: "longo", gola: "#ffffff" },
  davi: { pele: "#e8b993", cabelo: "#2b2a33", camisa: "#3f6fb5", calca: "#2e4c88", penteado: "curto" },
  jorge: { pele: "#c98d5f", cabelo: "#3a2a22", camisa: "#e2524a", calca: "#3b3f4f", bone: "#e2524a", barba: "#5a463c", estampa: "#ffd45c" },
};

// Camera: do roteiro (segundos) para a posicao. x e y em metros, z = zoom (pixels por metro).
const CAMERA: ChaveCam[] = [
  { t: 0, x: 0.1, y: 1.05, z: 265 },
  { t: 2.6, x: 1.95, z: 270, dur: 1.6 },
  { t: 7.2, x: 1.95, z: 310, dur: 0.8 },
  { t: 11.6, x: 1.7, z: 290, dur: 0.6 },
  { t: 12.9, x: 0.25, z: 250, dur: 0.8 },
  { t: 17.2, x: 1.2, z: 285, dur: 0.5 },
  { t: 19.4, x: -0.25, z: 255, dur: 0.9 },
  { t: 22.0, x: 0.2, z: 270, dur: 1.0 },
  { t: 25.8, x: 1.55, y: 0.9, z: 360, dur: 0.5 },
];

export const Caixa01: React.FC = () => {
  const frame = useCurrentFrame();
  const tr = frame / FPS;
  const T = TEMPO.roteiro(tr);
  const sim = simulacao(CENA, TEMPO);
  const cam: Cam = cameraEm(CAMERA, T, sim, frame, tr);
  return (
    <AbsoluteFill style={{ backgroundColor: "#f3e3cf" }}>
      <Palco
        sim={sim}
        frame={frame}
        tr={tr}
        T={T}
        cam={cam}
        visuais={VISUAIS}
        falas={FALAS}
        periodo="dia"
        fundo={
          <g>
            <Parede cam={cam} cor="#f6e3c8" faixa="#e9cfae" />
            <Chao cam={cam} tipo="madeira" deParede />
          </g>
        }
      />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse 80% 60% at 30% 25%, rgba(255,240,200,0.28), rgba(255,240,200,0) 60%)" }} />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse 80% 70% at 50% 48%, rgba(0,0,0,0) 55%, rgba(30,20,40,0.35) 100%)" }} />
      <Etiqueta texto="EP. 1" />
      <EtiquetaDireita texto="📦 A CAIXA" />
      <Legenda falas={FALAS} T={T} />
      <Escolha q={Math.round(frame - S(VOTO))} dur={S(5)} a="ABRIR" b="DEVOLVER" sa="ver o que tem dentro" sb="chamar o entregador" ia="📦" ib="🚚" />
    </AbsoluteFill>
  );
};
