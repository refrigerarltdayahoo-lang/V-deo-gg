import React from "react";
import { AbsoluteFill } from "remotion";
import { fontFamily } from "../fontes";
import { FalaRoteiro, sorteio, suave } from "./tempo";
import { Sim3, Solido3 } from "./fisica3";
import { Boneco, CONTORNO, DefsV3, DESENHOS3, tom, Visual3 } from "./boneco";

// Camera em perspectiva (Fabrica 2D v3): fica num ponto e olha para outro, como uma camera de filmagem.
// x para a direita, y para cima, z para o fundo (metros). f = lente (pixels): 900 normal, 1300 fechada.
export type Cam3 = { x: number; y: number; z: number; ax: number; ay: number; az: number; f: number; foco?: number };
export type ChaveCam3 = { t: number; x?: number; y?: number; z?: number; ax?: number; ay?: number; az?: number; f?: number; foco?: number; dur?: number; segue?: string; corte?: boolean };
const PADRAO: Cam3 = { x: 0, y: 1.6, z: -3, ax: 0, ay: 1.2, az: 6, f: 950 };
const CX = 540;
const CY = 900;

type Base = { c: Cam3; r: number[]; u: number[]; w: number[] };
export const base = (c: Cam3): Base => {
  const fwd = [c.ax - c.x, c.ay - c.y, c.az - c.z];
  const n = Math.hypot(fwd[0], fwd[1], fwd[2]) || 1;
  const w = fwd.map((v) => v / n);
  const rr = [w[2], 0, -w[0]];
  const rn = Math.hypot(rr[0], rr[2]) || 1;
  const r = rr.map((v) => v / rn);
  const u = [w[1] * r[2] - w[2] * r[1], w[2] * r[0] - w[0] * r[2], w[0] * r[1] - w[1] * r[0]];
  return { c, r, u, w };
};
const local = (b: Base, p: number[]) => {
  const d = [p[0] - b.c.x, p[1] - b.c.y, p[2] - b.c.z];
  return [d[0] * b.r[0] + d[1] * b.r[1] + d[2] * b.r[2], d[0] * b.u[0] + d[1] * b.u[1] + d[2] * b.u[2], d[0] * b.w[0] + d[1] * b.w[1] + d[2] * b.w[2]];
};
export const projeta = (b: Base, p: number[]) => {
  const [X, Y, Z] = local(b, p);
  return { x: CX + (b.c.f * X) / Z, y: CY - (b.c.f * Y) / Z, z: Z };
};
// Poligono 3D recortado na frente da camera.
export const poligono = (b: Base, pts: number[][]) => {
  const L = pts.map((p) => local(b, p));
  const out: number[][] = [];
  const PERTO = 0.15;
  for (let i = 0; i < L.length; i++) {
    const a = L[i];
    const c = L[(i + 1) % L.length];
    if (a[2] >= PERTO) out.push(a);
    if ((a[2] >= PERTO) !== (c[2] >= PERTO)) {
      const k = (PERTO - a[2]) / (c[2] - a[2]);
      out.push([a[0] + (c[0] - a[0]) * k, a[1] + (c[1] - a[1]) * k, PERTO]);
    }
  }
  if (out.length < 3) return "";
  return "M" + out.map((q) => `${(CX + (b.c.f * q[0]) / q[2]).toFixed(1)} ${(CY - (b.c.f * q[1]) / q[2]).toFixed(1)}`).join("L") + "Z";
};

export const cameraEm3 = (chaves: ChaveCam3[], T: number, sim: Sim3, frame: number, tr: number): Cam3 => {
  const ks = [...chaves].sort((a, b) => a.t - b.t);
  const media = (id: string) => {
    let sx = 0, sz = 0, n = 0;
    for (let f = frame - 10; f <= frame + 10; f++) {
      const q = sim.quadros[Math.max(0, Math.min(sim.quadros.length - 1, f))];
      const p = q.atores[id] ?? q.objetos[id];
      if (p) (sx += p.x), (sz += p.z), n++;
    }
    return n ? [sx / n, sz / n] : null;
  };
  const resolve = (i: number): Cam3 => {
    let c = { ...PADRAO };
    for (let j = 0; j <= i; j++) {
      const k = ks[j];
      c = { x: k.x ?? c.x, y: k.y ?? c.y, z: k.z ?? c.z, ax: k.ax ?? c.ax, ay: k.ay ?? c.ay, az: k.az ?? c.az, f: k.f ?? c.f, foco: k.foco };
      const m = k.segue ? media(k.segue) : null;
      if (m) (c.ax = m[0]), (c.az = m[1]);
    }
    return c;
  };
  let i = -1;
  for (let j = 0; j < ks.length; j++) if (ks[j].t <= T) i = j;
  let cam: Cam3;
  if (i < 0) cam = ks.length ? resolve(0) : { ...PADRAO };
  else if (i === 0 || ks[i].corte) cam = resolve(i);
  else {
    const a = resolve(i - 1);
    const b = resolve(i);
    const k = suave((T - ks[i].t) / (ks[i].dur ?? 1.2));
    const m = (p: number, q: number) => p + (q - p) * k;
    cam = { x: m(a.x, b.x), y: m(a.y, b.y), z: m(a.z, b.z), ax: m(a.ax, b.ax), ay: m(a.ay, b.ay), az: m(a.az, b.az), f: m(a.f, b.f), foco: b.foco };
  }
  let tremor = 0;
  for (const im of sim.impactos) if (im.t <= tr && tr - im.t < 0.5 && im.v > 2) tremor += Math.min(1, (im.v * Math.min(im.massa, 70)) / 200) * Math.exp(-(tr - im.t) * 8);
  return { ...cam, ax: cam.ax + 0.012 * tremor * Math.sin(tr * 70), ay: cam.ay + 0.01 * tremor * Math.cos(tr * 61) };
};

// ---------- ambiente: salao em perspectiva (castelo, escola, corredor, quarto) ----------
export type Ambiente = {
  largura: number; // x de -largura/2 a +largura/2
  fundo: number; // z da parede do fundo
  altura: number;
  parede?: string;
  chao?: string;
  padrao?: "pedra" | "azulejo" | "madeira" | "liso";
  faixas?: string; // cor das faixas no chao (tapete)
  teto?: string;
  aberto?: boolean; // lado de fora: ceu no lugar das paredes
  ceu?: [string, string];
};
export const Salao: React.FC<{ cam: Cam3; a: Ambiente }> = ({ cam, a }) => {
  const b = base(cam);
  const W = a.largura / 2;
  const D = a.fundo;
  const H = a.altura;
  const z0 = Math.min(cam.z, -2) - 1;
  const parede = a.parede ?? "#d8c49b";
  const chao = a.chao ?? "#cdb88c";
  const linhas: React.ReactNode[] = [];
  const L = (k: string, p: number[], q: number[], cor: string, lw = 2) => {
    const d = poligono(b, [p, q, q]);
    if (d) linhas.push(<path key={k} d={d} stroke={cor} strokeWidth={lw} fill="none" />);
  };
  const pad = a.padrao ?? "pedra";
  if (pad !== "liso") {
    const passo = pad === "madeira" ? 0.25 : pad === "azulejo" ? 0.6 : 0.9;
    for (let x = -W; x <= W + 0.01; x += passo) L(`cx${x}`, [x, 0.002, z0], [x, 0.002, D], tom(chao, -0.14));
    if (pad !== "madeira") for (let z = Math.ceil(z0); z <= D; z += passo) L(`cz${z}`, [-W, 0.002, z], [W, 0.002, z], tom(chao, -0.14));
    const bh = pad === "pedra" ? 0.45 : 0.3;
    for (let y = bh, r = 0; y < H; y += bh, r++) {
      L(`ph${y}`, [-W, y, D], [W, y, D], tom(parede, -0.16));
      L(`pe${y}`, [-W, y, z0], [-W, y, D], tom(parede, -0.2));
      L(`pd${y}`, [W, y, z0], [W, y, D], tom(parede, -0.3));
      if (pad === "pedra") for (let x = -W + (r % 2) * 0.45; x < W; x += 0.9) L(`pv${y}-${x}`, [x, y - bh, D], [x, y, D], tom(parede, -0.16));
    }
  }
  if (a.faixas) [-0.9, 0.9].forEach((x) => {
    const d = poligono(b, [[x - 0.06, 0.004, z0], [x + 0.06, 0.004, z0], [x + 0.06, 0.004, D], [x - 0.06, 0.004, D]]);
    if (d) linhas.push(<path key={`f${x}`} d={d} fill={a.faixas} />);
  });
  return (
    <g>
      {a.aberto ? (
        <g>
          <defs>
            <linearGradient id="v3-ceu" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor={(a.ceu ?? ["#f3a66b", "#ffe3b0"])[0]} />
              <stop offset="1" stopColor={(a.ceu ?? ["#f3a66b", "#ffe3b0"])[1]} />
            </linearGradient>
          </defs>
          <rect x={0} y={0} width={1080} height={1920} fill="url(#v3-ceu)" />
          <path d={poligono(b, [[-60, 0, D], [60, 0, D], [60, 3 + 0 * H, D], [-60, 3, D]])} fill={tom(parede, -0.15)} />
        </g>
      ) : (
        <g>
          <rect x={0} y={0} width={1080} height={1920} fill={a.teto ?? tom(parede, -0.5)} />
          <path d={poligono(b, [[-W, 0, z0], [W, 0, z0], [W, H, z0], [-W, H, z0]])} fill={tom(parede, -0.05)} />
          <path d={poligono(b, [[-W, 0, D], [W, 0, D], [W, H, D], [-W, H, D]])} fill={parede} />
          <path d={poligono(b, [[-W, 0, z0], [-W, 0, D], [-W, H, D], [-W, H, z0]])} fill={tom(parede, -0.1)} />
          <path d={poligono(b, [[W, 0, z0], [W, 0, D], [W, H, D], [W, H, z0]])} fill={tom(parede, -0.28)} />
        </g>
      )}
      <path d={poligono(b, [[-W, 0, z0], [W, 0, z0], [W, 0, D], [-W, 0, D]])} fill={chao} />
      {linhas}
    </g>
  );
};

// ---------- luz ----------
// Sombra azul na diagonal, so na parede (use no "atras" da cena, antes das pessoas).
export const SombraDiagonal: React.FC = () => (
  <g>
    <defs>
      <linearGradient id="v3-sombra2" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor="#262c7a" stopOpacity={0.88} />
        <stop offset="0.75" stopColor="#262c7a" stopOpacity={0.78} />
        <stop offset="1" stopColor="#262c7a" stopOpacity={0.15} />
      </linearGradient>
    </defs>
    <path d="M-40 -40 L140 -40 L1120 880 L1120 1060 L-40 1060 Z" fill="url(#v3-sombra2)" />
  </g>
);

// Feixe de luz com poeira e brilho laranja embaixo (use no "frente" da cena).
export const Luz: React.FC<{ t: number; x?: number; largura?: number; cor?: string }> = ({ t, x = 700, largura = 460, cor = "#fff0c4" }) => (
  <g>
    <defs>
      <linearGradient id="v3-feixe" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor={cor} stopOpacity={0.28} />
        <stop offset="0.45" stopColor={cor} stopOpacity={0} />
      </linearGradient>
      <linearGradient id="v3-sombra" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor="#262c7a" stopOpacity={0.86} />
        <stop offset="0.7" stopColor="#262c7a" stopOpacity={0.72} />
        <stop offset="1" stopColor="#1f2263" stopOpacity={0} />
      </linearGradient>
      <radialGradient id="v3-quente" cx="0.5" cy="0.95" r="0.7">
        <stop offset="0" stopColor="#ff9a1f" stopOpacity={0.55} />
        <stop offset="1" stopColor="#ffb13b" stopOpacity={0} />
      </radialGradient>
    </defs>
    <path d={`M${x} -40 L${x + largura} -40 L${x + largura * 0.3 - 600} 1920 L${x - 900} 1920 Z`} fill="url(#v3-feixe)" style={{ mixBlendMode: "screen" }} />
    <rect x={0} y={0} width={1080} height={1920} fill="url(#v3-quente)" style={{ mixBlendMode: "screen" }} />
    {Array.from({ length: 22 }, (_, i) => {
      const k = (i * 0.137 + t * 0.03 * (1 + (i % 3))) % 1;
      return <circle key={i} cx={x + largura * ((i * 0.61) % 1) - k * 1000} cy={k * 1800} r={2 + (i % 3)} fill="#ffffff" opacity={0.4 * (1 - k)} />;
    })}
  </g>
);

// ---------- legenda (branca, maiuscula, contorno preto) ----------
export const Legenda3: React.FC<{ falas: FalaRoteiro[]; T: number; y?: number }> = ({ falas, T, y = 1270 }) => {
  const f = falas.find((x) => T >= x.de && T < x.ate);
  if (!f) return null;
  const k = Math.min(1, (T - f.de) / 0.12);
  return (
    <div style={{ position: "absolute", left: 70, width: 940, top: y, transform: `translateY(-50%) scale(${0.85 + 0.15 * k})`, textAlign: "center", fontFamily, fontWeight: 800, fontSize: 84, lineHeight: 1.05, letterSpacing: -1.5, textTransform: "uppercase", textWrap: "balance", color: f.quem.startsWith("#") ? f.quem : "#ffffff", WebkitTextStroke: "16px #0e0c14", paintOrder: "stroke fill", textShadow: "0 6px 0 rgba(0,0,0,0.35)" }}>
      {f.texto}
    </div>
  );
};

// ---------- a cena: tudo o que tem profundidade, do mais longe para o mais perto ----------
const PELES = ["#f3cfa8", "#e2a877", "#b9784b", "#8a5636", "#f0c08e", "#6e4430"];
const CABELOS = ["#2a1a14", "#5a3a22", "#e9c46a", "#1c1410", "#a0522d", "#d9d4c9"];
const PENTEADOS: Visual3["penteado"][] = ["curto", "longo", "topete", "rabo", "curto", "cacheado", "longo", "coque"];
export const visualFigurante = (sem: number, uniforme?: Partial<Visual3>): Visual3 => {
  const r = (k: number) => sorteio("fig", sem * 7 + k);
  return {
    pele: PELES[Math.floor(r(1) * PELES.length)], cabelo: CABELOS[Math.floor(r(2) * CABELOS.length)], penteado: PENTEADOS[Math.floor(r(3) * PENTEADOS.length)],
    camisa: "#f5f5f2", calca: "#2c3552", friso: "#2f5fb0", escudo: "#2f5fb0", manga: "curta", ...uniforme, ...(r(4) > 0.86 ? { bone: "#d9433a" } : {}),
  };
};

export const Cena3D: React.FC<{
  sim: Sim3;
  frame: number;
  tr: number;
  T: number;
  cam: Cam3;
  visuais: Record<string, Visual3>;
  falas?: FalaRoteiro[];
  ambiente: Ambiente;
  figurantes?: { visual: (i: number) => Visual3; cara?: (i: number) => import("./fisica3").Expr; braco?: (i: number) => import("./fisica3").Braco; olhaPara?: [number, number] };
  foco?: number; // distancia (m) que fica nitida; o resto desfoca
  atras?: React.ReactNode; // na parede, antes das pessoas (SombraDiagonal)
  opacidade?: (id: string) => number; // 0 = invisivel
  frente?: React.ReactNode; // luz e efeitos por cima
}> = ({ sim, frame, tr, T, cam, visuais, falas = [], ambiente, figurantes, foco: focoDado, atras, opacidade, frente }) => {
  const foco = cam.foco ?? focoDado ?? Math.hypot(cam.ax - cam.x, cam.az - cam.z);
  const q = sim.quadros[Math.max(0, Math.min(sim.quadros.length - 1, frame))];
  const b = base(cam);
  const camAng = (Math.atan2(b.w[0], b.w[2]) * 180) / Math.PI;
  const falaAgora = falas.find((f) => T >= f.de && T < f.ate);
  const itens: { z: number; el: React.ReactNode; sombra?: React.ReactNode }[] = [];
  const blur = (z: number) => Math.min(5, Math.round(Math.abs(z - foco) * 0.45));
  const coloca = (key: string, x: number, y: number, z: number, conteudo: React.ReactNode, largura: number, chao = true) => {
    const p = projeta(b, [x, y, z]);
    if (p.z < 0.3) return;
    const k = cam.f / p.z / 100;
    const pc = projeta(b, [x, 0, z]);
    const ry = Math.max(2, Math.abs(projeta(b, [x, 0, z + largura * 0.5]).y - projeta(b, [x, 0, z - largura * 0.5]).y) / 2);
    const bl = blur(p.z);
    itens.push({
      z: p.z,
      sombra: chao ? <ellipse key={`s${key}`} cx={pc.x} cy={pc.y} rx={largura * 50 * k} ry={ry} fill="#140f2a" opacity={0.3 * Math.max(0.2, 1 - y * 0.5)} filter="url(#v3-blur4)" /> : null,
      el: (
        <g key={key} filter={bl ? `url(#v3-dof${bl})` : undefined}>
          <g transform={`translate(${p.x.toFixed(1)} ${p.y.toFixed(1)}) scale(${k.toFixed(4)})`}>{conteudo}</g>
        </g>
      ),
    });
  };
  const solido = (s: Solido3) => {
    const C = s.desenho ? DESENHOS3[s.desenho] : null;
    if (C) coloca(s.id, s.x, s.y ?? 0, s.z, <C w={s.w} h={s.h} cor={s.cor} texto={s.texto} t={tr} />, s.w, !s.fundo && !s.y);
  };
  (sim.cena.solidos ?? []).forEach(solido);
  for (const o of sim.cena.objetos ?? []) {
    const e = q.objetos[o.id];
    const C = DESENHOS3[o.desenho ?? "caixa"] ?? DESENHOS3.caixa;
    const h = o.h ?? o.r * 2;
    coloca(o.id, e.x, e.y, e.z, <g transform={`rotate(${((e.giro * 180) / Math.PI) % 360} 0 ${-h * 50})`}><C w={o.r * 2} h={h} cor={o.cor} texto={o.texto} t={tr} /></g>, o.r * 2);
  }
  for (const a of sim.cena.atores) {
    const e = q.atores[a.id];
    let boca = -1;
    if (falaAgora?.por === a.id) boca = (0.35 + 0.65 * sorteio(a.id, Math.floor(tr * 7.5))) * Math.abs(Math.sin(tr * Math.PI * 7.5));
    const esc = a.escala ?? 1;
    const op = opacidade?.(a.id) ?? 1;
    if (op <= 0.01) continue;
    coloca(a.id, e.x, e.y, e.z, <g opacity={op} transform={`scale(${esc})`}><Boneco v={visuais[a.id]} e={e} rel={e.ang - camAng} t={tr} boca={boca} semente={sorteio(a.id, 1)} /></g>, 0.6 * esc);
  }
  (sim.cena.figurantes ?? []).forEach((f, i) => {
    const v = figurantes?.visual(i) ?? visualFigurante(f.semente ?? i);
    // figurante vira a cabeca para o ponto de interesse, mas sem dar as costas para a camera
    const alvo = figurantes?.olhaPara;
    const bruto = alvo ? (Math.atan2(alvo[0] - f.x, -(alvo[1] - f.z)) * 180) / Math.PI : f.olha ?? 0;
    const olha = alvo ? Math.max(-65, Math.min(65, ((bruto + 540) % 360) - 180)) : bruto;
    const e = { x: f.x, z: f.z, y: 0, ang: olha, v: 0, passo: 0, ritmo: 0, pose: "em_pe" as const, cara: figurantes?.cara?.(i) ?? "neutro", braco: figurantes?.braco?.(i) ?? "solto", bracoAntes: "solto" as const, bracoK: 1, segura: null, pegaK: 0, olhar: "frente", amassa: 0 };
    coloca(`f${i}`, f.x, 0, f.z, <g transform={`scale(${f.escala ?? 1})`}><Boneco v={v} e={e} rel={olha - camAng} t={tr + (i % 5) * 0.3} semente={(i * 0.37) % 1} /></g>, 0.6);
  });
  itens.sort((p, q2) => q2.z - p.z);
  return (
    <AbsoluteFill>
      <svg width={1080} height={1920} viewBox="0 0 1080 1920" style={{ position: "absolute", inset: 0 }}>
        <defs>
          {[1, 2, 3, 4, 5].map((n) => (
            <filter key={n} id={`v3-dof${n}`} x="-20%" y="-20%" width="140%" height="140%">
              <feGaussianBlur stdDeviation={n * 1.1} />
            </filter>
          ))}
        </defs>
        <DefsV3 />
        <Salao cam={cam} a={ambiente} />
        {atras}
        {itens.map((it) => it.sombra)}
        {itens.map((it) => it.el)}
        {frente}
      </svg>
    </AbsoluteFill>
  );
};
export { CONTORNO };
