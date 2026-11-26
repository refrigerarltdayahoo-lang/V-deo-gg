import React from "react";
import { AbsoluteFill } from "remotion";
import { DESENHOS } from "../cena/desenhos";
import { Janela, Periodo } from "../cena/fundos";
import { DefsArgila, SombraChao } from "./argila";
import { Cam, CENTRO_X, CENTRO_Y } from "./camera";
import { ALTURA_ASSENTO, PARTES, Simulacao, Solido } from "./fisica";
import { Personagem, Visual } from "./Personagem";
import { FalaRoteiro, sorteio } from "./tempo";

// O palco desenha tudo o que a fisica calculou para este quadro: solidos, objetos e personagens,
// com a sombra de cada um no apoio que esta embaixo dele.

const apoios = (sol: Solido[], chao: number) => {
  const tops: { x0: number; x1: number; y: number }[] = [];
  for (const s of sol) {
    if (s.fundo || s.assento) continue;
    const by = s.y ?? chao;
    for (const p of PARTES[s.desenho ?? ""]?.(s.w, s.h) ?? [{ x: 0, y: 0, w: s.w, h: s.h }]) tops.push({ x0: s.x + p.x - p.w / 2, x1: s.x + p.x + p.w / 2, y: by + p.y + p.h });
  }
  for (const s of sol) if (s.assento) tops.push({ x0: s.x - s.w / 2, x1: s.x + s.w / 2, y: (s.y ?? chao) + s.h * (ALTURA_ASSENTO[s.desenho ?? ""] ?? 1) });
  return (x: number, yBase: number) => {
    let melhor = chao;
    for (const t of tops) if (x >= t.x0 && x <= t.x1 && t.y <= yBase + 0.03 && t.y > melhor) melhor = t.y;
    return melhor;
  };
};

export const Palco: React.FC<{
  sim: Simulacao;
  frame: number;
  tr: number; // segundos reais
  T: number; // segundos do roteiro
  cam: Cam;
  visuais: Record<string, Visual>;
  falas?: FalaRoteiro[];
  periodo?: Periodo; // para as janelas
  fundo?: React.ReactNode; // camadas de tras (ceu, parede, chao)
  frente?: React.ReactNode; // camadas da frente (arbustos, luz)
}> = ({ sim, frame, tr, T, cam, visuais, falas = [], periodo = "dia", fundo, frente }) => {
  const q = sim.quadros[Math.max(0, Math.min(sim.quadros.length - 1, frame))];
  const cena = sim.cena;
  const chao = cena.chao ?? 0;
  const solidos = cena.solidos ?? [];
  const apoio = apoios(solidos, chao);
  const k = cam.z / 100;
  const mundo = `translate(${CENTRO_X - cam.x * cam.z} ${CENTRO_Y + cam.y * cam.z}) scale(${k})`;
  const P = (x: number, y: number) => `translate(${x * 100} ${-y * 100})`;
  const falaAgora = falas.find((f) => T >= f.de && T < f.ate);

  const desenhaSolido = (s: Solido) => {
    if (!s.desenho) return null;
    const by = s.y ?? chao;
    if (s.desenho === "janela")
      return (
        <g key={s.id} transform={P(s.x, by)}>
          <Janela w={s.w} h={s.h} periodo={periodo} t={tr} />
        </g>
      );
    const C = DESENHOS[s.desenho];
    if (!C) return null;
    return (
      <g key={s.id} transform={P(s.x, by)}>
        {!s.fundo && by <= chao + 0.01 ? <SombraChao x={0} y={0} w={s.w * 100 * 1.05} op={0.22} /> : null}
        <C w={s.w} h={s.h} cor={s.cor} texto={s.texto} t={tr} />
      </g>
    );
  };

  const objetos = (cena.objetos ?? []).map((o) => {
    const e = q.objetos[o.id];
    const bola = o.forma === "bola";
    const w = bola ? 2 * (o.r ?? 0.2) : o.w ?? 0.5;
    const h = bola ? 2 * (o.r ?? 0.2) : o.h ?? 0.5;
    const base = e.y - h / 2;
    const ap = apoio(e.x, base);
    const alt = Math.max(0, base - ap);
    const C = DESENHOS[o.desenho ?? (bola ? "bola" : "caixa")] ?? DESENHOS.caixa;
    return {
      sombra: (
        <g key={`s-${o.id}`} transform={P(e.x, ap)}>
          <SombraChao x={0} y={0} w={w * 100 * (1.1 - Math.min(0.6, alt * 0.3))} op={0.3 * Math.max(0.15, 1 - alt * 0.5)} />
        </g>
      ),
      corpo: (
        <g key={o.id} transform={`${P(e.x, e.y)} rotate(${(-e.a * 180) / Math.PI}) translate(0 ${(h / 2) * 100})`}>
          <C w={w} h={h} cor={o.cor} texto={o.texto} t={tr} />
        </g>
      ),
    };
  });

  const atores = cena.atores.map((a) => {
    const e = q.atores[a.id];
    const esc = a.escala ?? 1;
    const ap = e.pose === "sentado" ? chao : apoio(e.x, e.y);
    const alt = Math.max(0, e.y - ap);
    let boca = -1;
    if (falaAgora?.por === a.id) {
      const sil = Math.floor(tr * 7.5);
      const abre = 0.35 + 0.65 * sorteio(a.id, sil);
      boca = abre * Math.abs(Math.sin(tr * Math.PI * 7.5));
    }
    let olhar: [number, number] = [0, 0];
    const alvo = q.atores[e.olhar] ?? q.objetos[e.olhar];
    if (alvo) olhar = [Math.max(-1, Math.min(1, (alvo.x - e.x) * 1.5)), Math.max(-1, Math.min(1, -(alvo.y - e.y) * 0.8))];
    else if (e.olhar === "esq") olhar = [-1, 0];
    else if (e.olhar === "dir") olhar = [1, 0];
    else if (e.olhar === "cima") olhar = [0, -1];
    else if (e.olhar === "baixo") olhar = [0, 1];
    return {
      sombra: e.pose === "caido" ? null : (
        <g key={`s-${a.id}`} transform={P(e.x, ap)}>
          <SombraChao x={0} y={0} w={80 * esc * (1 - Math.min(0.5, alt * 0.35))} op={0.32 * Math.max(0.2, 1 - alt * 0.6)} />
        </g>
      ),
      corpo: (
        <g key={a.id} transform={`${P(e.x, e.y)} rotate(${(-e.a * 180) / Math.PI}) scale(${esc})`}>
          <Personagem v={visuais[a.id]} e={e} t={tr} id={a.id} boca={boca} olhar={olhar} esc={esc} />
        </g>
      ),
    };
  });

  return (
    <AbsoluteFill>
      <svg width={1080} height={1920} viewBox="0 0 1080 1920" style={{ position: "absolute", inset: 0 }}>
        <DefsArgila />
        {fundo}
        <g transform={mundo}>
          {solidos.filter((s) => s.fundo).map(desenhaSolido)}
          {solidos.filter((s) => !s.fundo && !s.assento).map(desenhaSolido)}
          {solidos.filter((s) => s.assento).map(desenhaSolido)}
          {objetos.map((o) => o.sombra)}
          {atores.map((a) => a.sombra)}
          {atores.map((a) => a.corpo)}
          {objetos.map((o) => o.corpo)}
        </g>
        {frente}
      </svg>
    </AbsoluteFill>
  );
};
