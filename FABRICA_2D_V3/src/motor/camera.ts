// Camera de lado (terceira pessoa). Nada de primeira pessoa: a camera olha a cena de fora, como um palco.
import { Simulacao } from "./fisica";
import { FPS, suave } from "./tempo";

export type Cam = { x: number; y: number; z: number }; // ponto do mundo no centro da tela (m) e zoom (pixels por metro)
export const CENTRO_X = 540;
export const CENTRO_Y = 1080;
export const CAM_PADRAO: Cam = { x: 0, y: 1.0, z: 230 };

// Uma chave de camera: a partir do instante t (roteiro), vai para x, y, z em "dur" segundos.
// segue: id de um personagem ou objeto que a camera acompanha de lado (o x vira o x dele, mais "x" se houver).
export type ChaveCam = { t: number; x?: number; y?: number; z?: number; segue?: string; dur?: number; corte?: boolean };

const media = (sim: Simulacao, id: string, frame: number) => {
  let s = 0;
  let n = 0;
  for (let f = frame - 12; f <= frame + 12; f++) {
    const q = sim.quadros[Math.max(0, Math.min(sim.quadros.length - 1, f))];
    const p = q.atores[id] ?? q.objetos[id];
    if (!p) continue;
    s += p.x;
    n++;
  }
  return n ? s / n : 0;
};

export const cameraEm = (chaves: ChaveCam[], T: number, sim: Simulacao, frame: number, tr: number): Cam => {
  const ks = [...chaves].sort((a, b) => a.t - b.t);
  const resolve = (i: number): Cam => {
    let c: Cam = { ...CAM_PADRAO };
    for (let j = 0; j <= i; j++) {
      const k = ks[j];
      c = { x: k.segue ? media(sim, k.segue, frame) + (k.x ?? 0) : k.x ?? c.x, y: k.y ?? c.y, z: k.z ?? c.z };
    }
    return c;
  };
  let i = -1;
  for (let j = 0; j < ks.length; j++) if (ks[j].t <= T) i = j;
  let cam: Cam;
  if (i < 0) cam = ks.length ? resolve(0) : { ...CAM_PADRAO };
  else if (i === 0 || ks[i].corte) cam = resolve(i);
  else {
    const a = resolve(i - 1);
    const b = resolve(i);
    const k = suave((T - ks[i].t) / (ks[i].dur ?? 1.2));
    cam = { x: a.x + (b.x - a.x) * k, y: a.y + (b.y - a.y) * k, z: a.z * Math.pow(b.z / a.z, k) };
  }
  // tremor dos impactos fortes (a fisica diz quando e quanto)
  let dx = 0;
  let dy = 0;
  for (const im of sim.impactos) {
    if (im.t > tr) break;
    const dt = tr - im.t;
    if (dt > 0.6 || im.v < 2.2) continue;
    const forca = Math.min(1, (im.v * Math.min(im.massa, 80)) / 260) * Math.exp(-dt * 8);
    dx += forca * 10 * Math.sin(tr * 71 + im.x);
    dy += forca * 8 * Math.cos(tr * 63 + im.y);
  }
  return { x: cam.x + dx / cam.z, y: cam.y + dy / cam.z, z: cam.z };
};

// Posicao na tela de um ponto do mundo.
export const tela = (cam: Cam, x: number, y: number) => ({ x: CENTRO_X + (x - cam.x) * cam.z, y: CENTRO_Y - (y - cam.y) * cam.z });
export const chaoTela = (cam: Cam, chao = 0) => CENTRO_Y - (chao - cam.y) * cam.z;
export const horizonte = (cam: Cam, chao = 0) => chaoTela(cam, chao) - 0.9 * cam.z;

// Transform de uma camada de fundo com profundidade p (1 = mesma da acao; 0,2 = bem longe).
// Dentro dela, desenhe em centimetros com a base no 0 e x em centimetros do mundo da camada.
export const camada = (cam: Cam, p: number, chao = 0) => {
  const base = horizonte(cam, chao) + (chaoTela(cam, chao) - horizonte(cam, chao)) * p;
  return `translate(${CENTRO_X - cam.x * cam.z * p} ${base}) scale(${(cam.z * p) / 100})`;
};

export const segundos = (frame: number) => frame / FPS;
