// Fisica da Fabrica 2D v3: o chao visto de cima (x para a direita, z para o fundo) e a altura (y) separada.
// Ninguem atravessa ninguem nem os moveis (planck no plano do chao); objetos caem, quicam e rolam com atrito.
import { Body, BoxShape, CircleShape, EdgeShape, Vec2, World } from "planck";
import { FPS, Tempo } from "./tempo";

export type Expr = "sorriso" | "neutro" | "serio" | "susto" | "grito" | "dormindo" | "triste" | "risada" | "canta";
export type Braco = "solto" | "acena" | "aponta" | "bracos_cima" | "cintura" | "cruza" | "coca";

// Peca parada no chao: caixa de largura w (x), fundura d (z) e altura h. fundo: so enfeite, sem colisao.
export type Solido3 = { id: string; desenho?: string; x: number; z: number; w: number; d: number; h: number; y?: number; cor?: string; texto?: string; fundo?: boolean };
// Objeto solto: base redonda de raio r, altura h. y = altura da base (padrao: no chao ou em cima de um solido).
export type Objeto3 = { id: string; desenho?: string; x: number; z: number; y?: number; r: number; h?: number; massa: number; quique?: number; cor?: string; texto?: string };
// Personagem. olha: angulo em graus (0 = de frente para a camera, 90 = para a direita, 180 = de costas).
export type Ator3 = { id: string; x: number; z: number; olha?: number; escala?: number; derruba?: number; massa?: number };
// Figurante: fica parado no lugar (turma, guardas, plateia). Ocupa espaco: ninguem passa por dentro dele.
export type Figurante = { x: number; z: number; olha?: number; escala?: number; visual?: string; semente?: number };

export type Acao3 = {
  t: number;
  quem?: string;
  objeto?: string;
  anda?: [number, number]; // vai ate [x, z]
  corre?: [number, number];
  vel?: number;
  para?: boolean;
  pula?: number; // altura (m)
  vira?: number | string; // angulo em graus, ou id de alguem/algo para encarar, ou "camera"
  pega?: string;
  solta?: boolean;
  joga?: [number, number]; // [para frente, para cima] m/s
  tomba?: boolean; // cai deitado
  levanta?: boolean;
  teleporta?: [number, number]; // aparece neste [x, z] na hora
  fixaY?: number | null; // fica parado no ar nesta altura (pendurado); null solta
  empurrao?: [number, number, number]; // objeto: soma velocidade [x, y, z]
  cara?: Expr;
  braco?: Braco;
  olhar?: string; // id, "camera" ou "frente"
};

export type Cena3 = { limites?: [number, number, number, number]; solidos?: Solido3[]; objetos?: Objeto3[]; atores: Ator3[]; figurantes?: Figurante[]; acoes: Acao3[] };

export type EstAtor3 = {
  x: number; z: number; y: number; ang: number; v: number; passo: number; ritmo: number; pose: "em_pe" | "no_ar" | "caido";
  cara: Expr; braco: Braco; bracoAntes: Braco; bracoK: number; segura: string | null; pegaK: number; olhar: string; amassa: number;
};
export type EstObj3 = { x: number; z: number; y: number; giro: number; preso: boolean };
export type Quadro3 = { atores: Record<string, EstAtor3>; objetos: Record<string, EstObj3> };
export type Impacto3 = { t: number; tipo: "chao" | "batida" | "corpo"; v: number; massa: number; id: string };
export type Sim3 = { quadros: Quadro3[]; impactos: Impacto3[]; passos: { t: number; quem: string; forte: boolean }[]; avisos: string[]; cena: Cena3 };

const G = 9.8;
const DT = 1 / 120;
const SUB = Math.round(1 / DT / FPS);
const RAIO = 0.27;
const rad = (g: number) => (g * Math.PI) / 180;

export const simula3 = (cena: Cena3, tempo: Tempo): Sim3 => {
  const world = new World({ gravity: Vec2(0, 0) });
  const avisos: string[] = [];
  const impactos: Impacto3[] = [];
  const passos: Sim3["passos"] = [];
  const fixo = world.createBody({ type: "static" });
  const [x0, x1, z0, z1] = cena.limites ?? [-20, 20, -20, 40];
  [[x0, z0, x1, z0], [x1, z0, x1, z1], [x1, z1, x0, z1], [x0, z1, x0, z0]].forEach(([a, b, c, d]) => fixo.createFixture({ shape: new EdgeShape(Vec2(a, b), Vec2(c, d)), userData: "parede" }));
  const topos: { s: Solido3; top: number }[] = [];
  const fixSolido = new Map<unknown, Solido3>();
  for (const s of cena.solidos ?? []) {
    const top = (s.y ?? 0) + s.h;
    topos.push({ s, top });
    if (s.fundo) continue;
    const f = fixo.createFixture({ shape: new BoxShape(s.w / 2, s.d / 2, Vec2(s.x, s.z)), friction: 0.4, userData: s.id });
    fixSolido.set(f, s);
  }
  const apoio = (x: number, z: number, y: number) => {
    let m = 0;
    for (const { s, top } of topos) if (!s.fundo && Math.abs(x - s.x) <= s.w / 2 && Math.abs(z - s.z) <= s.d / 2 && top <= y + 0.05 && top > m) m = top;
    return m;
  };
  for (const [i, f] of (cena.figurantes ?? []).entries()) fixo.createFixture({ shape: new CircleShape(Vec2(f.x, f.z), RAIO * (f.escala ?? 1)), userData: `fig${i}` });

  type Ob = { o: Objeto3; b: Body; y: number; vy: number; giro: number; preso: string | null };
  const objs = new Map<string, Ob>();
  for (const o of cena.objetos ?? []) {
    const b = world.createBody({ type: "dynamic", position: Vec2(o.x, o.z), bullet: true });
    b.createFixture({ shape: new CircleShape(o.r), density: o.massa / (Math.PI * o.r * o.r), friction: 0.3, restitution: 0.3, userData: o.id });
    const y = o.y ?? apoio(o.x, o.z, 50);
    objs.set(o.id, { o, b, y, vy: 0, giro: 0, preso: null });
  }

  type Ct = {
    a: Ator3; b: Body; esc: number; massa: number; alvo: [number, number] | null; vel: number; ang: number; vira: number | string | null;
    y: number; vy: number; caido: boolean; passo: number; ritmo: number; cara: Expr; braco: Braco; bracoAntes: Braco; bracoT: number;
    segura: string | null; pegaK: number; depois: string | null; olhar: string; amassa: number; fixoY: number | null;
  };
  const atores = new Map<string, Ct>();
  for (const a of cena.atores) {
    const esc = a.escala ?? 1;
    const massa = a.massa ?? 70 * esc;
    const b = world.createBody({ type: "dynamic", position: Vec2(a.x, a.z), fixedRotation: true });
    b.createFixture({ shape: new CircleShape(RAIO * esc), density: massa / (Math.PI * RAIO * RAIO * esc * esc), friction: 0, userData: a.id });
    atores.set(a.id, { a, b, esc, massa, alvo: null, vel: 1.3, ang: a.olha ?? 0, vira: null, y: 0, vy: 0, caido: false, passo: 0, ritmo: 0,
      cara: "neutro", braco: "solto", bracoAntes: "solto", bracoT: -9, segura: null, pegaK: 0, depois: null, olhar: "frente", amassa: 0, fixoY: null });
  }

  // objeto em cima de um solido nao bate nele de lado; objeto na mao nao bate em nada
  world.on("pre-solve", (ct) => {
    const fa = ct.getFixtureA();
    const fb = ct.getFixtureB();
    for (const [f, outra] of [[fa, fb], [fb, fa]] as const) {
      const ob = objs.get(String(f.getUserData()));
      if (!ob) continue;
      if (ob.preso) return ct.setEnabled(false);
      const s = fixSolido.get(outra);
      if (s && ob.y >= (s.y ?? 0) + s.h - 0.06) return ct.setEnabled(false);
      const c = atores.get(String(outra.getUserData()));
      if (c && ob.y > 1.9 * c.esc) return ct.setEnabled(false);
    }
  });
  let agora = 0;
  world.on("begin-contact", (ct) => {
    const fa = ct.getFixtureA();
    const fb = ct.getFixtureB();
    const va = fa.getBody().getLinearVelocity();
    const vb = fb.getBody().getLinearVelocity();
    const v = Math.hypot(va.x - vb.x, va.y - vb.y);
    const ia = String(fa.getUserData());
    const ib = String(fb.getUserData());
    const ob = objs.get(ia) ?? objs.get(ib);
    if (v > 0.8 && ob && !ob.preso) impactos.push({ t: agora, tipo: "batida", v, massa: ob.o.massa, id: ob.o.id });
    // personagem atingido por objeto rapido cai sozinho
    for (const [ida, outro] of [[ia, ib], [ib, ia]]) {
      const c = atores.get(ida);
      const o2 = objs.get(outro);
      if (c && o2 && !o2.preso && v >= (c.a.derruba ?? 4) && (c.a.derruba ?? 4) > 0 && !c.caido) (c.caido = true), (c.cara = "susto");
    }
  });

  const pos = (id: string) => {
    const c = atores.get(id);
    if (c) return c.b.getPosition();
    const o = objs.get(id);
    return o ? o.b.getPosition() : null;
  };
  const pega = (c: Ct, id: string) => {
    const ob = objs.get(id);
    if (!ob) throw new Error(`O objeto "${id}" não existe.`);
    const p = c.b.getPosition();
    const q = ob.b.getPosition();
    const dist = Math.hypot(q.x - p.x, q.y - p.y);
    if (ob.o.massa > 35) return avisos.push(`${c.a.id} não consegue levantar "${id}" (${ob.o.massa} kg).`);
    if (dist > RAIO * c.esc + ob.o.r + 0.55) {
      const k = (dist - (RAIO * c.esc + ob.o.r + 0.3)) / dist;
      c.alvo = [p.x + (q.x - p.x) * k, p.y + (q.y - p.y) * k];
      c.depois = id;
      return;
    }
    c.vira = id;
    c.segura = id;
    ob.preso = c.a.id;
  };
  const solta = (c: Ct, vf = 0, vc = 0) => {
    if (!c.segura) return;
    const ob = objs.get(c.segura)!;
    ob.preso = null;
    const v = c.b.getLinearVelocity();
    const dx = Math.sin(rad(c.ang));
    const dz = -Math.cos(rad(c.ang));
    ob.b.setLinearVelocity(Vec2(v.x + dx * vf, v.y + dz * vf));
    ob.vy = vc;
    c.segura = null;
  };

  for (const ac of cena.acoes) {
    if (ac.quem && !atores.has(ac.quem)) throw new Error(`Ação em ${ac.t} s: o personagem "${ac.quem}" não existe.`);
    if (ac.objeto && !objs.has(ac.objeto)) throw new Error(`Ação em ${ac.t} s: o objeto "${ac.objeto}" não existe.`);
  }
  const fila = cena.acoes.map((a, i) => ({ a, i, tr: tempo.real(a.t) })).sort((p, q) => p.tr - q.tr || p.i - q.i);
  let prox = 0;
  const aplica = (ac: Acao3, t: number) => {
    if (ac.objeto) {
      const ob = objs.get(ac.objeto)!;
      if (ac.empurrao) {
        const v = ob.b.getLinearVelocity();
        ob.b.setLinearVelocity(Vec2(v.x + ac.empurrao[0], v.y + ac.empurrao[2]));
        ob.vy += ac.empurrao[1];
      }
      return;
    }
    const c = atores.get(ac.quem ?? "");
    if (!c) return;
    if (ac.cara) c.cara = ac.cara;
    if (ac.braco && ac.braco !== c.braco) (c.bracoAntes = c.braco), (c.braco = ac.braco), (c.bracoT = t);
    if (ac.olhar) c.olhar = ac.olhar;
    if (ac.vira !== undefined) c.vira = ac.vira;
    if (ac.anda || ac.corre) (c.alvo = (ac.anda ?? ac.corre)!), (c.vel = ac.vel ?? (ac.corre ? 3.4 : 1.3)), (c.vira = null), (c.depois = null);
    if (ac.para) c.alvo = null;
    if (ac.pula && c.y <= 0.001) c.vy = Math.sqrt(2 * G * ac.pula);
    if (ac.pega) pega(c, ac.pega);
    if (ac.solta) solta(c);
    if (ac.joga) solta(c, ac.joga[0], ac.joga[1]);
    if (ac.tomba) (c.caido = true), solta(c);
    if (ac.levanta) c.caido = false;
    if (ac.teleporta) c.b.setTransform(Vec2(ac.teleporta[0], ac.teleporta[1]), 0), c.b.setLinearVelocity(Vec2(0, 0)), (c.alvo = null);
    if (ac.fixaY !== undefined) (c.fixoY = ac.fixaY), (c.vy = 0);
  };

  const quadros: Quadro3[] = [];
  for (let f = 0; f < tempo.quadros; f++) {
    const q: Quadro3 = { atores: {}, objetos: {} };
    for (const [id, c] of atores) {
      const p = c.b.getPosition();
      q.atores[id] = {
        x: p.x, z: p.y, y: c.y, ang: c.ang, v: c.b.getLinearVelocity().length(), passo: c.passo, ritmo: c.ritmo,
        pose: c.caido ? "caido" : c.y > 0.01 ? "no_ar" : "em_pe", cara: c.cara, braco: c.braco, bracoAntes: c.bracoAntes,
        bracoK: Math.min(1, (agora - c.bracoT) / 0.3), segura: c.segura, pegaK: c.pegaK, olhar: c.olhar, amassa: c.amassa,
      };
    }
    for (const [id, o] of objs) {
      const p = o.b.getPosition();
      q.objetos[id] = { x: p.x, z: p.y, y: o.y, giro: o.giro, preso: !!o.preso };
    }
    quadros.push(q);
    for (let s = 0; s < SUB; s++) {
      agora = (f * SUB + s) * DT;
      while (prox < fila.length && fila[prox].tr <= agora + 1e-9) aplica(fila[prox++].a, agora);
      for (const c of atores.values()) {
        const p = c.b.getPosition();
        const v = c.b.getLinearVelocity();
        let dx = 0;
        let dz = 0;
        if (c.alvo && !c.caido) {
          dx = c.alvo[0] - p.x;
          dz = c.alvo[1] - p.y;
          const d = Math.hypot(dx, dz);
          if (d < 0.04) {
            dx = dz = 0;
            if (v.length() < 0.15) {
              c.alvo = null;
              const dp = c.depois;
              c.depois = null;
              if (dp) pega(c, dp);
            }
          } else {
            const vv = Math.min(c.vel, Math.sqrt(2 * 2.5 * d));
            dx = (dx / d) * vv;
            dz = (dz / d) * vv;
          }
        }
        const lim = c.massa * 9;
        const fx = Math.max(-lim, Math.min(lim, (c.massa * (dx - v.x)) / DT));
        const fz = Math.max(-lim, Math.min(lim, (c.massa * (dz - v.y)) / DT));
        c.b.applyForceToCenter(Vec2(fx, fz), true);
        // para onde o corpo vira: para onde anda, ou para quem mandaram encarar
        let alvoAng = c.ang;
        if (v.length() > 0.2 && c.alvo) alvoAng = (Math.atan2(v.x, -v.y) * 180) / Math.PI;
        else if (c.vira === "camera") alvoAng = 0;
        else if (typeof c.vira === "number") alvoAng = c.vira;
        else if (typeof c.vira === "string") {
          const o = pos(c.vira);
          if (o) alvoAng = (Math.atan2(o.x - p.x, -(o.y - p.y)) * 180) / Math.PI;
        }
        let da = ((alvoAng - c.ang + 540) % 360) - 180;
        c.ang += da * (1 - Math.exp(-DT * 7));
        // altura (pulo); pendurado fica parado no ar
        if (c.fixoY !== null) (c.y = c.fixoY), (c.vy = 0);
        else if (c.y > 0 || c.vy > 0) {
          c.vy -= G * DT;
          c.y += c.vy * DT;
          if (c.y <= 0) {
            if (c.vy < -1.5) c.amassa = Math.min(1, -c.vy / 6), impactos.push({ t: agora, tipo: "corpo", v: -c.vy, massa: c.massa, id: c.a.id });
            c.y = 0;
            c.vy = 0;
          }
        }
        c.amassa *= Math.exp(-DT * 9);
        c.pegaK += ((c.segura ? 1 : 0) - c.pegaK) * (1 - Math.exp(-DT * 12));
        const sp = v.length();
        c.ritmo += (Math.min(2.2, sp / 1.3) - c.ritmo) * (1 - Math.exp(-DT * 10));
        const antes = Math.floor(c.passo / Math.PI);
        c.passo += (sp * DT * Math.PI) / (0.55 * c.esc);
        if (Math.floor(c.passo / Math.PI) > antes && sp > 0.3) passos.push({ t: agora, quem: c.a.id, forte: sp > 2.4 });
        da = 0;
        // objeto na mao: vai junto, na frente do peito
        if (c.segura) {
          const ob = objs.get(c.segura)!;
          const fr = RAIO * c.esc + ob.o.r + 0.05;
          ob.b.setTransform(Vec2(p.x + Math.sin(rad(c.ang)) * fr, p.y - Math.cos(rad(c.ang)) * fr), 0);
          ob.b.setLinearVelocity(v);
          ob.y += (c.y + 1.0 * c.esc - ob.y) * (1 - Math.exp(-DT * 14));
          ob.vy = 0;
        }
        if (c.caido && v.length() > 0.01) c.b.setLinearVelocity(Vec2(v.x * 0.9, v.y * 0.9));
      }
      for (const o of objs.values()) {
        if (o.preso) continue;
        const p = o.b.getPosition();
        const base = apoio(p.x, p.y, o.y);
        if (o.y > base + 0.001 || o.vy > 0) {
          o.vy -= G * DT;
          o.y += o.vy * DT;
          o.b.setLinearDamping(0.05);
          if (o.y <= base) {
            if (o.vy < -0.9) impactos.push({ t: agora, tipo: "chao", v: -o.vy, massa: o.o.massa, id: o.o.id });
            o.y = base;
            o.vy = -o.vy * (o.o.quique ?? 0.35);
            if (o.vy < 0.4) o.vy = 0;
          }
        } else o.b.setLinearDamping(2.2);
        o.giro += (o.b.getLinearVelocity().length() * DT) / Math.max(0.05, o.o.r);
      }
      world.step(DT, 8, 4);
    }
  }
  return { quadros, impactos, passos, avisos, cena };
};

const guardadas = new WeakMap<Cena3, Sim3>();
export const simulacao3 = (cena: Cena3, tempo: Tempo) => {
  let s = guardadas.get(cena);
  if (!s || s.quadros.length !== tempo.quadros) (s = simula3(cena, tempo)), guardadas.set(cena, s);
  return s;
};
