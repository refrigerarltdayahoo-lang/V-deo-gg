// Fisica da Fabrica 2D v2: cena vista de lado, gravidade de verdade, nada atravessa nada.
// Usa o planck (o motor Box2D em JavaScript). Unidades: metros, quilos e segundos. x para a direita, y para cima.
// A simulacao roda uma vez do comeco ao fim e guarda a posicao de tudo em cada quadro: o resultado e sempre o mesmo.
import { Body, BoxShape, CircleShape, EdgeShape, PolygonShape, Vec2, WeldJoint, World } from "planck";
import { FPS, Tempo } from "./tempo";

export type Expr = "sorriso" | "neutro" | "serio" | "susto" | "grito" | "dormindo" | "triste" | "risada";
export type Braco = "solto" | "acena" | "aponta" | "bracos_cima" | "cintura" | "cruza" | "coca";
export type Olhar = "frente" | "esq" | "dir" | "cima" | "baixo";

// Peca parada (parede, mesa, balcao, degrau, sofa). x = centro, y = base (o chao e 0), w = largura, h = altura.
export type Solido = {
  id: string;
  desenho?: string; // nome do desenho em src/cena/desenhos.tsx (sem desenho, fica invisivel: parede invisivel)
  x: number;
  y?: number;
  w: number;
  h: number;
  cor?: string;
  texto?: string;
  atrito?: number;
  quique?: number;
  assento?: boolean; // da para sentar. Personagem passa na frente dele, mas se cair por cima fica em cima
  fundo?: boolean; // so enfeite, sem colisao (quadro na parede, janela)
};

// Objeto solto: cai, quica, rola, e empurrado, pode ser pego e jogado.
export type Objeto = {
  id: string;
  desenho?: string;
  forma?: "caixa" | "bola";
  x: number;
  y?: number; // base do objeto (padrao: no chao)
  w?: number;
  h?: number;
  r?: number; // raio, para bola
  massa: number; // quilos
  atrito?: number;
  quique?: number; // 0 nao quica, 0.8 quica muito
  ang?: number; // graus
  cor?: string;
  texto?: string;
};

export type Ator = {
  id: string;
  x: number;
  y?: number;
  olha?: 1 | -1; // 1 = para a direita
  escala?: number; // 1 = adulto; 0.75 = crianca
  massa?: number; // quilos (padrao 70 vezes a escala)
  forca?: number; // 1 = normal; 2 = forte
  sentado?: string; // id do assento onde comeca sentado
  deFrente?: boolean; // comeca de frente para a camera
  derruba?: number; // cai sozinho se um objeto bater nele mais rapido que isto (m/s). Padrao 4. Use 0 para nunca cair.
};

// Uma acao no tempo do roteiro. Escreva so os campos da acao que quer.
export type Acao = {
  t: number;
  quem?: string; // personagem
  objeto?: string; // objeto (para empurrao e gira)
  anda?: number; // anda ate este x
  corre?: number; // corre ate este x
  vel?: number; // velocidade de andar (m/s), padrao 1.3
  para?: boolean;
  pula?: number; // altura do pulo em metros (0.3 a 1.2)
  ate?: number; // com pula: x onde quer cair
  vira?: 1 | -1 | 0; // 1 direita, -1 esquerda, 0 de frente para a camera
  pega?: string; // id do objeto (anda ate ele se estiver longe)
  solta?: boolean;
  joga?: [number, number]; // velocidade do arremesso [para frente, para cima] em m/s
  senta?: string; // id do assento (anda ate ele se estiver longe)
  levanta?: boolean; // levanta do assento ou do chao
  tomba?: number; // cai no chao; o numero e a forca e o sinal e o lado (1 cai para a direita)
  empurrao?: [number, number]; // soma esta velocidade [x, y] em m/s (personagem ou objeto)
  gira?: number; // objeto: giro em voltas por segundo
  cara?: Expr;
  braco?: Braco;
  olhar?: Olhar | string; // direcao ou id de alguem/algo
};

export type Cena = {
  chao?: number; // altura do chao (padrao 0)
  limites?: [number, number]; // paredes invisiveis nas pontas
  solidos?: Solido[];
  objetos?: Objeto[];
  atores: Ator[];
  acoes: Acao[];
};

export type EstadoCorpo = { x: number; y: number; a: number };
export type Pose = "em_pe" | "sentado" | "caido" | "no_ar";
export type EstadoAtor = {
  x: number;
  y: number;
  a: number; // angulo (radianos), so muda quando o personagem tomba
  vx: number;
  vy: number;
  chao: boolean;
  olha: 1 | -1;
  giro: number; // -1 a 1: quanto o corpo esta virado (0 = de frente)
  passo: number; // fase da caminhada (radianos)
  ritmo: number; // 0 parado, 1 andando, 2 correndo
  pose: Pose;
  assentoY: number; // altura do assento quando sentado
  segura: string | null;
  amassa: number; // 0 a 1: amassado da queda
  esforco: number; // 0 a 1: empurrando algo
  cara: Expr;
  braco: Braco;
  bracoAntes: Braco;
  bracoK: number; // 0 a 1: transicao do braco anterior para o atual
  pegaK: number; // 0 a 1: bracos indo para a posicao de segurar
  olhar: string;
};
export type Quadro = { objetos: Record<string, EstadoCorpo>; atores: Record<string, EstadoAtor> };
export type Impacto = { t: number; a: string; b: string; v: number; massa: number; x: number; y: number };
export type Passo = { t: number; quem: string; x: number; forte: boolean };
export type Simulacao = { quadros: Quadro[]; impactos: Impacto[]; passos: Passo[]; avisos: string[]; cena: Cena };

const G = 9.8;
const DT = 1 / 120;
const SUB = Math.round(1 / DT / FPS);
const CENARIO = 1;
const OBJETO = 2;
const ATOR = 4;
const ASSENTO = 8;
const MEIA_LARG = 0.34; // meia largura do corpo do personagem (m), escala 1
const ALTURA = 1.92; // altura do personagem (m), escala 1
const PERNA = 0.82; // altura do quadril
const ALCANCE = 0.45; // distancia maxima entre o corpo e o objeto para pegar

type Pendente = { tipo: "pega" | "senta"; id: string };
type Ctrl = {
  ator: Ator;
  body: Body;
  esc: number;
  hw: number;
  h: number;
  massa: number;
  forca: number;
  alvo: number | null;
  vel: number;
  travado: number;
  depois: Pendente | null;
  pulo: { h: number; ate?: number } | null;
  arVx: number | null;
  olha: 1 | -1;
  deFrente: boolean;
  segura: { id: string; junta: WeldJoint | null; alt: number } | null;
  sentado: Solido | null;
  caido: boolean;
  levantando: { t0: number; a0: number; x0: number; y0: number } | null;
  queda: number;
  giro: number;
  passo: number;
  ritmo: number;
  amassa: number;
  esforco: number;
  noChao: boolean;
  vyAntes: number;
  cara: Expr;
  braco: Braco;
  bracoAntes: Braco;
  bracoT: number;
  pegaK: number;
  olhar: string;
};

export const simula = (cena: Cena, tempo: Tempo): Simulacao => {
  const chao = cena.chao ?? 0;
  const avisos: string[] = [];
  const impactos: Impacto[] = [];
  const passos: Passo[] = [];
  const world = new World({ gravity: Vec2(0, -G) });

  // ---------- chao, limites e solidos ----------
  const fixo = world.createBody({ type: "static" });
  fixo.createFixture({ shape: new EdgeShape(Vec2(-200, chao), Vec2(200, chao)), friction: 0.8, filterCategoryBits: CENARIO, userData: "chao" });
  if (cena.limites) {
    for (const lx of cena.limites)
      fixo.createFixture({ shape: new EdgeShape(Vec2(lx, chao - 1), Vec2(lx, chao + 60)), friction: 0.3, filterCategoryBits: CENARIO, userData: "parede" });
  }
  const solidos = new Map<string, Solido>();
  const topoAssento = new Map<unknown, number>();
  for (const s of cena.solidos ?? []) {
    solidos.set(s.id, s);
    if (s.fundo) continue;
    const by = s.y ?? chao;
    for (const p of PARTES[s.desenho ?? ""]?.(s.w, s.h) ?? [{ x: 0, y: 0, w: s.w, h: s.h }]) {
      const fx = fixo.createFixture({
        shape: new BoxShape(p.w / 2, p.h / 2, Vec2(s.x + p.x, by + p.y + p.h / 2)),
        friction: s.atrito ?? 0.6,
        restitution: s.quique ?? 0.1,
        filterCategoryBits: s.assento ? ASSENTO : CENARIO,
        userData: s.id,
      });
      if (s.assento) topoAssento.set(fx, by + p.y + p.h);
    }
  }

  // ---------- objetos ----------
  const objetos = new Map<string, { o: Objeto; body: Body }>();
  for (const o of cena.objetos ?? []) {
    const bola = o.forma === "bola";
    const w = o.w ?? 0.5;
    const h = o.h ?? 0.5;
    const r = o.r ?? 0.2;
    const meio = bola ? r : h / 2;
    const body = world.createBody({ type: "dynamic", position: Vec2(o.x, (o.y ?? chao) + meio), angle: ((o.ang ?? 0) * Math.PI) / 180, bullet: true });
    const area = bola ? Math.PI * r * r : w * h;
    body.createFixture({
      shape: bola ? new CircleShape(r) : new BoxShape(w / 2, h / 2),
      density: o.massa / area,
      friction: o.atrito ?? (bola ? 0.5 : 0.55),
      restitution: o.quique ?? (bola ? 0.6 : 0.12),
      filterCategoryBits: OBJETO,
      userData: o.id,
    });
    if (bola) body.setAngularDamping(0.6);
    objetos.set(o.id, { o, body });
  }

  // ---------- personagens ----------
  const corpoEmPe = (esc: number) => {
    const hw = MEIA_LARG * esc;
    const h = ALTURA * esc;
    return new PolygonShape([Vec2(-hw, 0.08), Vec2(-hw + 0.08, 0), Vec2(hw - 0.08, 0), Vec2(hw, 0.08), Vec2(hw, h), Vec2(-hw, h)]);
  };
  const corpoSentado = (esc: number, assentoY: number) => {
    const hw = MEIA_LARG * esc;
    return new BoxShape(hw, (ALTURA - PERNA) * esc * 0.5, Vec2(0, assentoY + (ALTURA - PERNA) * esc * 0.5));
  };
  const troca = (c: Ctrl, shape: PolygonShape | BoxShape) => {
    const f = c.body.getFixtureList();
    if (f) c.body.destroyFixture(f);
    c.body.createFixture({ shape, density: c.massa / (2 * c.hw * c.h), friction: 0, restitution: 0, filterCategoryBits: ATOR, filterMaskBits: CENARIO | OBJETO | ATOR | ASSENTO, userData: c.ator.id });
  };
  const atores = new Map<string, Ctrl>();
  for (const a of cena.atores) {
    const esc = a.escala ?? 1;
    const massa = a.massa ?? 70 * esc;
    const body = world.createBody({ type: "dynamic", position: Vec2(a.x, a.y ?? chao), fixedRotation: true });
    const c: Ctrl = {
      ator: a, body, esc, hw: MEIA_LARG * esc, h: ALTURA * esc, massa, forca: a.forca ?? 1,
      alvo: null, vel: 1.3, travado: 0, depois: null, pulo: null, arVx: null,
      olha: a.olha ?? 1, deFrente: a.deFrente ?? false, segura: null, sentado: null, caido: false, levantando: null, queda: 0,
      giro: a.deFrente ? 0 : (a.olha ?? 1) * 0.3, passo: 0, ritmo: 0, amassa: 0, esforco: 0, noChao: true, vyAntes: 0,
      cara: "neutro", braco: "solto", bracoAntes: "solto", bracoT: -9, pegaK: 0, olhar: "frente",
    };
    troca(c, corpoEmPe(esc));
    atores.set(a.id, c);
    if (a.sentado) senta(c, a.sentado, true);
  }

  function assentoTopo(s: Solido) {
    return (s.y ?? chao) + s.h * (ALTURA_ASSENTO[s.desenho ?? ""] ?? 1);
  }
  function senta(c: Ctrl, id: string, ja = false) {
    const s = solidos.get(id);
    if (!s) throw new Error(`O assento "${id}" não existe na lista de sólidos.`);
    if (!s.assento) avisos.push(`"${id}" não está marcado como assento (assento: true).`);
    if (!ja && Math.abs(c.body.getPosition().x - s.x) > 0.15) {
      c.alvo = s.x;
      c.depois = { tipo: "senta", id };
      return;
    }
    if (c.segura) solta(c);
    c.sentado = s;
    c.alvo = null;
    c.body.setType("static");
    c.body.setTransform(Vec2(s.x, chao), 0);
    troca(c, corpoSentado(c.esc, assentoTopo(s) - chao));
  }
  function levanta(c: Ctrl, t: number) {
    if (c.sentado) {
      c.sentado = null;
      c.body.setType("dynamic");
      troca(c, corpoEmPe(c.esc));
      c.body.setLinearVelocity(Vec2(0, 0));
    } else if (c.caido) {
      const p = c.body.getPosition();
      c.levantando = { t0: t, a0: c.body.getAngle(), x0: p.x, y0: p.y };
      c.body.setType("kinematic");
    }
  }
  function soltaJunta(c: Ctrl) {
    if (c.segura?.junta) world.destroyJoint(c.segura.junta);
  }
  function solta(c: Ctrl) {
    if (!c.segura) return;
    soltaJunta(c);
    const ob = objetos.get(c.segura.id)!;
    ob.body.setGravityScale(1);
    c.segura = null;
  }
  function maoAlvo(c: Ctrl, ob: { o: Objeto; body: Body }) {
    const w = ob.o.forma === "bola" ? 2 * (ob.o.r ?? 0.2) : ob.o.w ?? 0.5;
    return { dx: c.olha * (c.hw + w / 2 + 0.04), dy: c.segura?.alt ?? 1.02 * c.esc };
  }
  function pega(c: Ctrl, id: string) {
    const ob = objetos.get(id);
    if (!ob) throw new Error(`O objeto "${id}" não existe na lista de objetos.`);
    if (c.segura) solta(c);
    if (ob.o.massa > 35 * c.forca) {
      avisos.push(`${c.ator.id} não consegue levantar "${id}" (${ob.o.massa} kg). Use forca maior ou um objeto mais leve.`);
      c.esforco = 1;
      return;
    }
    const p = c.body.getPosition();
    const q = ob.body.getPosition();
    const w = ob.o.forma === "bola" ? 2 * (ob.o.r ?? 0.2) : ob.o.w ?? 0.5;
    const gap = Math.abs(q.x - p.x) - c.hw - w / 2;
    if (gap > ALCANCE) {
      const lado = q.x > p.x ? 1 : -1;
      c.alvo = q.x - lado * (c.hw + w / 2 + 0.08);
      c.depois = { tipo: "pega", id };
      return;
    }
    c.olha = q.x >= p.x ? 1 : -1;
    // segura na altura do peito; se o objeto estiver mais alto, estica o braco ate onde alcanca
    c.segura = { id, junta: null, alt: Math.min(1.55 * c.esc, Math.max(1.02 * c.esc, q.y - p.y)) };
    ob.body.setGravityScale(0);
  }

  // ---------- acoes ----------
  for (const ac of cena.acoes) {
    if (ac.quem && !atores.has(ac.quem)) throw new Error(`Ação em ${ac.t} s: o personagem "${ac.quem}" não existe.`);
    if (ac.objeto && !objetos.has(ac.objeto)) throw new Error(`Ação em ${ac.t} s: o objeto "${ac.objeto}" não existe.`);
  }
  const fila = cena.acoes.map((a, i) => ({ a, i, tr: tempo.real(a.t) })).sort((x, y) => x.tr - y.tr || x.i - y.i);
  let proxima = 0;

  const aplica = (ac: Acao, t: number) => {
    if (ac.objeto) {
      const ob = objetos.get(ac.objeto)!;
      const v = ob.body.getLinearVelocity();
      if (ac.empurrao) ob.body.setLinearVelocity(Vec2(v.x + ac.empurrao[0], v.y + ac.empurrao[1]));
      if (ac.gira !== undefined) ob.body.setAngularVelocity(ac.gira * 2 * Math.PI);
      ob.body.setAwake(true);
      return;
    }
    if (!ac.quem) return;
    const c = atores.get(ac.quem)!;
    if (ac.cara) c.cara = ac.cara;
    if (ac.braco && ac.braco !== c.braco) (c.bracoAntes = c.braco), (c.braco = ac.braco), (c.bracoT = t);
    if (ac.olhar) c.olhar = ac.olhar;
    if (ac.levanta) levanta(c, t);
    if (ac.vira !== undefined) {
      if (ac.vira === 0) c.deFrente = true;
      else {
        c.deFrente = false;
        if (ac.vira !== c.olha && c.segura) soltaJunta(c), (c.segura = { id: c.segura.id, junta: null, alt: c.segura.alt });
        c.olha = ac.vira;
      }
    }
    if (ac.anda !== undefined || ac.corre !== undefined) {
      if (c.sentado) levanta(c, t);
      c.alvo = ac.anda ?? ac.corre!;
      c.vel = ac.vel ?? (ac.corre !== undefined ? 3.6 : 1.3);
      c.depois = null;
      c.travado = 0;
      c.deFrente = false;
    }
    if (ac.para) (c.alvo = null), (c.depois = null);
    if (ac.pula !== undefined) c.pulo = { h: ac.pula, ate: ac.ate };
    if (ac.pega) pega(c, ac.pega);
    if (ac.solta) solta(c);
    if (ac.joga && c.segura) {
      const ob = objetos.get(c.segura.id)!;
      const v = c.body.getLinearVelocity();
      soltaJunta(c);
      ob.body.setGravityScale(1);
      ob.body.setLinearVelocity(Vec2(v.x + c.olha * ac.joga[0], v.y + ac.joga[1]));
      ob.body.setAngularVelocity(-c.olha * 2.5);
      c.segura = null;
    }
    if (ac.senta) senta(c, ac.senta);
    if (ac.tomba !== undefined && !c.sentado) {
      c.caido = true;
      c.alvo = null;
      if (c.segura) solta(c);
      c.body.setFixedRotation(false);
      c.body.getFixtureList()?.setFriction(0.9);
      for (let ce = c.body.getContactList(); ce; ce = ce.next) ce.contact.resetFriction();
      const p = c.body.getPosition();
      c.queda = Math.sign(ac.tomba) || 1;
      c.body.applyLinearImpulse(Vec2(c.massa * 0.9 * ac.tomba, 0), Vec2(p.x, p.y + c.h * 0.85), true);
    }
    if (ac.empurrao) {
      const v = c.body.getLinearVelocity();
      c.body.setLinearVelocity(Vec2(v.x + ac.empurrao[0], v.y + ac.empurrao[1]));
    }
  };

  // ---------- impactos (para som e tremor) ----------
  // A velocidade do impacto e a velocidade de aproximacao dos dois corpos no instante em que se tocam.
  let agora = 0;
  const pancadas: { id: string; lado: number }[] = [];
  world.on("begin-contact", (ct) => {
    const fa = ct.getFixtureA();
    const fb = ct.getFixtureB();
    const ba = fa.getBody();
    const bb = fb.getBody();
    if (!ba.isDynamic() && !bb.isDynamic()) return;
    const wm = ct.getWorldManifold(null);
    if (!wm || !wm.points.length) return;
    const pt = wm.points[0];
    const va = ba.getLinearVelocityFromWorldPoint(pt);
    const vb = bb.getLinearVelocityFromWorldPoint(pt);
    const v = -((vb.x - va.x) * wm.normal.x + (vb.y - va.y) * wm.normal.y); // positivo = se aproximando
    if (v < 0.7) return;
    const ma = ba.isDynamic() ? ba.getMass() : Infinity;
    const mb = bb.isDynamic() ? bb.getMass() : Infinity;
    impactos.push({ t: agora, a: String(fa.getUserData()), b: String(fb.getUserData()), v, massa: Math.min(ma, mb), x: pt.x, y: pt.y });
    // personagem atingido por objeto rapido: perde o equilibrio
    for (const [fx, outra, vo] of [[fa, fb, vb], [fb, fa, va]] as const) {
      const c = atores.get(String(fx.getUserData()));
      if (!c || !objetos.has(String(outra.getUserData()))) continue;
      const lim = c.ator.derruba ?? 4;
      if (lim > 0 && v >= lim && !c.caido && !c.sentado) pancadas.push({ id: c.ator.id, lado: Math.sign(vo.x) || 1 });
    }
  });

  // assento (sofa, cadeira, banco): o personagem passa na frente, mas quem cai por cima fica em cima
  world.on("pre-solve", (ct) => {
    const fa = ct.getFixtureA();
    const fb = ct.getFixtureB();
    const ta = topoAssento.get(fa);
    const tb = topoAssento.get(fb);
    if (ta === undefined && tb === undefined) return;
    const outra = ta !== undefined ? fb : fa;
    if (outra.getFilterCategoryBits() !== ATOR) return;
    const topo = (ta ?? tb)!;
    const wm = ct.getWorldManifold(null);
    const n = ct.getManifold().pointCount;
    const ny = wm ? (ta !== undefined ? wm.normal.y : -wm.normal.y) : 0;
    const baixo = wm && n ? Math.min(...wm.points.slice(0, n).map((p) => p.y)) : -1;
    const v = outra.getBody().getLinearVelocity();
    if (!(ny > 0.5 && v.y <= 0.4 && baixo >= topo - 0.07)) ct.setEnabled(false);
  });

  // ---------- controle de cada personagem, a cada passo ----------
  const contatos = (c: Ctrl) => {
    let pe = false;
    let lado = 0;
    for (let ce = c.body.getContactList(); ce; ce = ce.next) {
      const ct = ce.contact;
      if (!ct.isTouching()) continue;
      const wm = ct.getWorldManifold(null);
      if (!wm) continue;
      const souA = ct.getFixtureA().getBody() === c.body;
      const nx = souA ? wm.normal.x : -wm.normal.x; // de mim para o outro
      const ny = souA ? wm.normal.y : -wm.normal.y;
      if (ny < -0.6) pe = true;
      if (Math.abs(nx) > 0.6) lado = Math.sign(nx);
    }
    return { pe, lado };
  };

  const controla = (c: Ctrl, t: number) => {
    const b = c.body;
    if (c.levantando) {
      const k = Math.min(1, (t - c.levantando.t0) / 0.7);
      const e = k * k * (3 - 2 * k);
      b.setTransform(Vec2(c.levantando.x0, c.levantando.y0 + (chao - c.levantando.y0) * e), c.levantando.a0 * (1 - e));
      if (k >= 1) {
        c.levantando = null;
        c.caido = false;
        b.setType("dynamic");
        b.setFixedRotation(true);
        b.getFixtureList()?.setFriction(0);
        for (let ce = b.getContactList(); ce; ce = ce.next) ce.contact.resetFriction();
        b.setTransform(Vec2(b.getPosition().x, chao), 0);
        b.setLinearVelocity(Vec2(0, 0));
      }
      return;
    }
    if (c.sentado || !b.isDynamic()) {
      c.giro += ((c.deFrente ? 0 : c.olha * 0.22) - c.giro) * (1 - Math.exp(-DT * 6));
      c.ritmo *= Math.exp(-DT * 8);
      return;
    }
    const { pe, lado } = contatos(c);
    const v = b.getLinearVelocity();
    const p = b.getPosition();
    if (pe && !c.noChao && c.vyAntes < -1.2) c.amassa = Math.min(1, -c.vyAntes / 6);
    c.noChao = pe;
    c.vyAntes = v.y;
    if (c.caido) {
      // perdeu o equilibrio: o corpo vai ate o chao (ninguem fica parado inclinado)
      if (Math.abs(b.getAngle()) < 1.35) b.applyTorque(-c.queda * c.massa * G * 0.35 * c.esc, true);
      return;
    }

    let vdes = 0;
    if (c.alvo !== null) {
      const d = c.alvo - p.x;
      if (Math.abs(d) < 0.03) {
        if (Math.abs(v.x) < 0.15) {
          c.alvo = null;
          const dp = c.depois;
          c.depois = null;
          if (dp?.tipo === "pega") pega(c, dp.id);
          if (dp?.tipo === "senta") senta(c, dp.id);
          if (c.sentado) return;
        }
      } else {
        vdes = Math.sign(d) * Math.min(c.vel, Math.sqrt(2 * 2.5 * Math.abs(d)));
        const novoOlha = d > 0 ? 1 : -1;
        if (novoOlha !== c.olha) {
          if (c.segura) soltaJunta(c), (c.segura = { id: c.segura.id, junta: null, alt: c.segura.alt });
          c.olha = novoOlha;
        }
      }
    }
    if (!pe && c.arVx !== null) vdes = c.arVx;
    if (pe && c.arVx !== null && v.y <= 0.01) c.arVx = null;

    // preso empurrando algo que nao sai do lugar: desiste depois de 2 s
    const empurrando = c.alvo !== null && lado === Math.sign(vdes) && Math.abs(v.x) < 0.25 * Math.abs(vdes) + 0.05;
    c.esforco += ((empurrando ? 1 : 0) - c.esforco) * (1 - Math.exp(-DT * 6));
    c.travado = empurrando ? c.travado + DT : 0;
    if (c.travado > 2) {
      avisos.push(`${c.ator.id} ficou preso empurrando algo em x=${p.x.toFixed(2)} e desistiu em ${t.toFixed(1)} s.`);
      c.alvo = null;
      c.travado = 0;
    }

    const amax = (pe ? 9 : 2.5) * c.forca;
    const fx = Math.max(-c.massa * amax, Math.min(c.massa * amax, (c.massa * (vdes - v.x)) / DT));
    b.applyForceToCenter(Vec2(fx, 0), true);

    if (c.pulo) {
      if (pe) {
        const vy = Math.sqrt(2 * G * c.pulo.h);
        const tv = (2 * vy) / G;
        if (c.pulo.ate !== undefined) {
          c.arVx = (c.pulo.ate - p.x) / tv;
          if (c.arVx !== 0) c.olha = c.arVx > 0 ? 1 : -1;
        }
        b.setLinearVelocity(Vec2(c.arVx ?? v.x, vy));
      }
      c.pulo = null;
    }

    // objeto na mao: puxa ate a mao e prende
    if (c.segura) {
      const ob = objetos.get(c.segura.id)!;
      const m = maoAlvo(c, ob);
      if (!c.segura.junta) {
        const q = ob.body.getPosition();
        const tx = p.x + m.dx;
        const ty = p.y + m.dy;
        const dx = tx - q.x;
        const dy = ty - q.y;
        const dist = Math.hypot(dx, dy);
        if (dist < 0.04 && Math.abs(ob.body.getAngle()) < 0.08) {
          ob.body.setLinearVelocity(b.getLinearVelocity());
          ob.body.setAngularVelocity(0);
          ob.body.setTransform(Vec2(tx, ty), 0);
          c.segura.junta = world.createJoint(
            new WeldJoint({ bodyA: b, bodyB: ob.body, localAnchorA: Vec2(m.dx, m.dy), localAnchorB: Vec2(0, 0), referenceAngle: 0 }),
          );
        } else {
          const vel = Math.min(3.5, dist / 0.07);
          ob.body.setLinearVelocity(Vec2(v.x + (dx / (dist || 1)) * vel, v.y + (dy / (dist || 1)) * vel));
          ob.body.setAngularVelocity(-ob.body.getAngle() / 0.06);
        }
      }
    }

    // animacao: giro do corpo, ritmo e fase da caminhada
    const andando = pe && Math.abs(v.x) > 0.08;
    const alvoGiro = c.deFrente ? 0 : c.olha * (andando ? 0.8 : 0.3);
    c.giro += (alvoGiro - c.giro) * (1 - Math.exp(-DT * 7));
    const r = pe ? Math.min(2.2, Math.abs(v.x) / 1.3) : c.ritmo;
    c.ritmo += (r - c.ritmo) * (1 - Math.exp(-DT * 10));
    if (pe) {
      const antes = Math.floor(c.passo / Math.PI);
      c.passo += (Math.abs(v.x) * DT * Math.PI) / (0.55 * c.esc);
      if (Math.floor(c.passo / Math.PI) > antes && Math.abs(v.x) > 0.3) passos.push({ t, quem: c.ator.id, x: p.x, forte: Math.abs(v.x) > 2.5 });
    }
  };

  // ---------- simulacao ----------
  const quadros: Quadro[] = [];
  const grava = () => {
    const q: Quadro = { objetos: {}, atores: {} };
    for (const [id, ob] of objetos) {
      const p = ob.body.getPosition();
      q.objetos[id] = { x: p.x, y: p.y, a: ob.body.getAngle() };
    }
    for (const [id, c] of atores) {
      const p = c.body.getPosition();
      const v = c.body.getLinearVelocity();
      q.atores[id] = {
        x: p.x, y: p.y, a: c.body.getAngle(), vx: v.x, vy: v.y, chao: c.noChao, olha: c.olha, giro: c.giro, passo: c.passo, ritmo: c.ritmo,
        pose: c.sentado ? "sentado" : c.caido ? "caido" : c.noChao ? "em_pe" : "no_ar",
        assentoY: c.sentado ? assentoTopo(c.sentado) : chao,
        segura: c.segura?.id ?? null, amassa: c.amassa, esforco: c.esforco, cara: c.cara, braco: c.braco, bracoAntes: c.bracoAntes,
        bracoK: Math.min(1, (agora - c.bracoT) / 0.3), pegaK: c.pegaK, olhar: c.olhar,
      };
    }
    quadros.push(q);
  };

  for (let f = 0; f < tempo.quadros; f++) {
    grava();
    for (let s = 0; s < SUB; s++) {
      agora = (f * SUB + s) * DT;
      while (proxima < fila.length && fila[proxima].tr <= agora + 1e-9) aplica(fila[proxima++].a, agora);
      for (const c of atores.values()) {
        controla(c, agora);
        c.amassa *= Math.exp(-DT * 9);
        c.pegaK += ((c.segura ? 1 : 0) - c.pegaK) * (1 - Math.exp(-DT * 12));
      }
      world.step(DT, 10, 6);
      while (pancadas.length) {
        const pc = pancadas.shift()!;
        const c = atores.get(pc.id)!;
        if (c.caido) continue;
        aplica({ t: 0, quem: pc.id, tomba: 0.6 * pc.lado, cara: "susto" }, agora);
      }
    }
  }
  return { quadros, impactos, passos, avisos, cena };
};

// Partes de colisao de cada desenho (relativas ao centro da base). Sem entrada aqui, o solido inteiro e uma caixa.
export const PARTES: Record<string, (w: number, h: number) => { x: number; y: number; w: number; h: number }[]> = {
  mesa: (w, h) => [
    { x: 0, y: h - 0.06, w, h: 0.06 },
    { x: -w / 2 + 0.07, y: 0, w: 0.07, h: h - 0.06 },
    { x: w / 2 - 0.07, y: 0, w: 0.07, h: h - 0.06 },
  ],
  estante: (w, h) => [
    { x: 0, y: 0, w, h: 0.05 },
    { x: 0, y: h * 0.33, w, h: 0.04 },
    { x: 0, y: h * 0.66, w, h: 0.04 },
    { x: 0, y: h - 0.05, w, h: 0.05 },
    { x: -w / 2 + 0.025, y: 0, w: 0.05, h },
    { x: w / 2 - 0.025, y: 0, w: 0.05, h },
  ],
  banco: (w, h) => [
    { x: 0, y: h * 0.55, w, h: 0.08 },
    { x: -w / 2 + 0.1, y: 0, w: 0.08, h: h * 0.55 },
    { x: w / 2 - 0.1, y: 0, w: 0.08, h: h * 0.55 },
  ],
  sofa: (w, h) => [
    { x: 0, y: 0, w, h: h * 0.5 },
    { x: -w / 2 + 0.11, y: h * 0.5, w: 0.22, h: h * 0.15 },
    { x: w / 2 - 0.11, y: h * 0.5, w: 0.22, h: h * 0.15 },
  ],
  cadeira: (w, h) => [
    { x: 0, y: h * 0.5, w, h: 0.06 },
    { x: -w / 2 + 0.04, y: 0, w: 0.05, h: h * 0.5 },
    { x: w / 2 - 0.04, y: 0, w: 0.05, h: h * 0.5 },
  ],
};

// Altura do assento como fracao da altura do solido (o resto e encosto).
export const ALTURA_ASSENTO: Record<string, number> = { sofa: 0.5, cadeira: 0.53, banco: 0.6 };

// Simulacao guardada: roda uma vez por cena e tempo.
const guardadas = new WeakMap<Cena, Simulacao>();
export const simulacao = (cena: Cena, tempo: Tempo) => {
  let s = guardadas.get(cena);
  if (!s || s.quadros.length !== tempo.quadros) {
    s = simula(cena, tempo);
    guardadas.set(cena, s);
  }
  return s;
};
