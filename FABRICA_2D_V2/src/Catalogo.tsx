import React from "react";
import { AbsoluteFill } from "remotion";
import { DESENHOS } from "./cena/desenhos";
import { ArvoresFundo, Ceu, Chao, Cidade, Colinas, Janela, Montanhas, Nuvens } from "./cena/fundos";
import { fontFamily } from "./fontes";
import { DefsArgila, SombraChao } from "./motor/argila";
import { Cam } from "./motor/camera";
import { Braco, EstadoAtor, Expr } from "./motor/fisica";
import { Personagem, Visual } from "./motor/Personagem";

// Folhas de fotos do kit: personagens, expressoes, poses, casa, rua e natureza. Nao entram nos episodios.
// npx remotion still src/index.ts folha-personagens out/fotos/folha-personagens.png

const parado = (x: Partial<EstadoAtor> = {}): EstadoAtor => ({
  x: 0, y: 0, a: 0, vx: 0, vy: 0, chao: true, olha: 1, giro: 0, passo: 0, ritmo: 0, pose: "em_pe", assentoY: 0,
  segura: null, amassa: 0, esforco: 0, cara: "neutro", braco: "solto", bracoAntes: "solto", bracoK: 1, pegaK: 0, olhar: "frente", ...x,
});

export const ELENCO: { id: string; nome: string; sub: string; v: Visual; esc?: number }[] = [
  { id: "bia", nome: "Bia", sub: "cabelo longo, gola", v: { pele: "#9a6444", cabelo: "#2a1a14", camisa: "#f4c04e", calca: "#3d5f9e", penteado: "longo", gola: "#ffffff" } },
  { id: "davi", nome: "Davi", sub: "o da imagem 1", v: { pele: "#e8b993", cabelo: "#2b2a33", camisa: "#3f6fb5", calca: "#2e4c88", penteado: "curto" } },
  { id: "jorge", nome: "Seu Jorge", sub: "boné, barba, escudo", v: { pele: "#c98d5f", cabelo: "#3a2a22", camisa: "#e2524a", calca: "#3b3f4f", bone: "#e2524a", barba: "#5a463c", estampa: "#ffd45c" } },
  { id: "lucia", nome: "Vó Lúcia", sub: "coque, óculos, saia", v: { pele: "#f0c7a8", cabelo: "#d9d9de", camisa: "#a77bd6", calca: "#6b4f9a", saia: "#6b4f9a", penteado: "coque", oculos: "#5a3d6e" } },
  { id: "leo", nome: "Léo", sub: "criança, mochila", v: { pele: "#d9a27a", cabelo: "#5a3a22", camisa: "#4fbf7a", calca: "#2f5f8f", penteado: "topete", mochila: "#ff7a45", manga: "curta" }, esc: 0.75 },
  { id: "ruy", nome: "Dr. Ruy", sub: "careca, barba", v: { pele: "#7a4b33", cabelo: "#1c1410", camisa: "#f2f2f2", calca: "#4a5068", penteado: "careca", barba: "#2a2a2a", gola: "#3a8fd6" } },
];
const V = (id: string) => ELENCO.find((e) => e.id === id)!.v;

const Fundo: React.FC<{ a?: string; b?: string; children: React.ReactNode }> = ({ a = "#bcd6fb", b = "#9cbcf2", children }) => (
  <AbsoluteFill style={{ background: `linear-gradient(${a}, ${b})` }}>{children}</AbsoluteFill>
);
const Titulo: React.FC<{ t: string; s?: string; cor?: string }> = ({ t, s, cor = "#24407a" }) => (
  <div style={{ position: "absolute", top: 70, width: "100%", textAlign: "center", fontFamily, color: cor }}>
    <div style={{ fontWeight: 800, fontSize: 80, letterSpacing: 1 }}>{t}</div>
    {s ? <div style={{ fontWeight: 500, fontSize: 34, opacity: 0.8, marginTop: 4 }}>{s}</div> : null}
  </div>
);
const Rotulo: React.FC<{ x: number; y: number; t: string; s?: string; cor?: string; w?: number }> = ({ x, y, t, s, cor = "#2c4a86", w = 340 }) => (
  <div style={{ position: "absolute", left: x - w / 2, width: w, top: y, textAlign: "center", fontFamily, color: cor }}>
    <div style={{ fontWeight: 800, fontSize: 40, lineHeight: 1.1 }}>{t}</div>
    {s ? <div style={{ fontWeight: 500, fontSize: 26, opacity: 0.8, marginTop: 2 }}>{s}</div> : null}
  </div>
);
const Boneco: React.FC<{ x: number; y: number; s: number; v: Visual; e?: Partial<EstadoAtor>; t?: number; id?: string; esc?: number; boca?: number }> = ({ x, y, s, v, e, t = 0.5, id = "x", esc = 1, boca }) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    <SombraChao x={0} y={0} w={110 * esc} op={0.22} />
    <g transform={`scale(${esc})`}>
      <Personagem v={v} e={parado(e)} t={t} id={id} esc={esc} boca={boca} />
    </g>
  </g>
);
const grade = (i: number, cols: number, x0: number, dx: number, y0: number, dy: number) => ({ x: x0 + (i % cols) * dx, y: y0 + Math.floor(i / cols) * dy });

// ---------- personagens ----------
export const FolhaPersonagens: React.FC = () => (
  <Fundo>
    <Titulo t="PERSONAGENS" s="Fábrica 2D v2 · cada um é só uma lista de cores" />
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      <DefsArgila />
      {ELENCO.map((p, i) => {
        const g = grade(i, 3, 200, 340, 820, 700);
        return <Boneco key={p.id} x={g.x} y={g.y} s={2.05} v={p.v} esc={p.esc} id={p.id} e={{ cara: (["sorriso", "neutro", "risada", "sorriso", "sorriso", "serio"] as Expr[])[i], braco: i === 4 ? "acena" : "solto" }} />;
      })}
    </svg>
    {ELENCO.map((p, i) => {
      const g = grade(i, 3, 200, 340, 820, 700);
      return <Rotulo key={p.id} x={g.x} y={g.y + 24} t={p.nome} s={p.sub} />;
    })}
  </Fundo>
);

// ---------- expressoes ----------
const NOMES: [Expr, string][] = [
  ["sorriso", "Sorriso"], ["neutro", "Neutro"], ["serio", "Sério"], ["susto", "Susto"],
  ["grito", "Grito"], ["dormindo", "Dormindo"], ["triste", "Triste"], ["risada", "Risada"], ["neutro", "Falando"],
];
export const FolhaExpressoes: React.FC = () => (
  <Fundo>
    <Titulo t="EXPRESSÕES" s='cara: "..." em qualquer ação' />
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      <DefsArgila />
      {NOMES.map(([e], i) => {
        const g = grade(i, 3, 200, 340, 720, 540);
        return <Boneco key={i} x={g.x} y={g.y} s={1.85} v={V("davi")} e={{ cara: e }} boca={i === 8 ? 0.8 : -1} />;
      })}
    </svg>
    {NOMES.map(([e, n], i) => {
      const g = grade(i, 3, 200, 340, 720, 540);
      return <Rotulo key={i} x={g.x} y={g.y + 18} t={n} s={i === 8 ? "a boca mexe sozinha" : `"${e}"`} />;
    })}
  </Fundo>
);

// ---------- poses ----------
const POSES: { n: string; s: string; e: Partial<EstadoAtor>; cadeira?: boolean; caixa?: boolean }[] = [
  { n: "Acena", s: 'braco: "acena"', e: { braco: "acena" as Braco, cara: "sorriso", giro: 0.25 } },
  { n: "Aponta", s: 'braco: "aponta"', e: { braco: "aponta" as Braco, giro: 0.45, cara: "serio" } },
  { n: "Comemora", s: 'braco: "bracos_cima"', e: { braco: "bracos_cima" as Braco, cara: "risada" } },
  { n: "Na cintura", s: 'braco: "cintura"', e: { braco: "cintura" as Braco, cara: "serio" } },
  { n: "Braços cruzados", s: 'braco: "cruza"', e: { braco: "cruza" as Braco, cara: "triste" } },
  { n: "Coça a cabeça", s: 'braco: "coca"', e: { braco: "coca" as Braco, giro: 0.3, cara: "susto" } },
  { n: "Andando", s: "anda: x", e: { giro: 0.8, ritmo: 1, passo: 1.1, cara: "neutro" } },
  { n: "Sentado", s: 'senta: "cadeira"', e: { pose: "sentado", assentoY: 0.5, giro: 0.35, cara: "sorriso" }, cadeira: true },
  { n: "Segurando", s: 'pega: "caixa"', e: { giro: 0.55, pegaK: 1, cara: "neutro" }, caixa: true },
];
export const FolhaPoses: React.FC = () => (
  <Fundo a="#c7e6d2" b="#9fd2b4">
    <Titulo t="POSES E AÇÕES" s="a física mexe o corpo; você só diz o que fazer" cor="#1f5b3a" />
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      <DefsArgila />
      {POSES.map((p, i) => {
        const g = grade(i, 3, 200, 340, 720, 540);
        const Cad = DESENHOS.cadeira;
        const Cx = DESENHOS.caixa;
        return (
          <g key={i}>
            {p.cadeira ? <g transform={`translate(${g.x} ${g.y}) scale(1.85)`}><Cad w={0.5} h={0.95} /></g> : null}
            <Boneco x={g.x} y={g.y} s={1.85} v={V("bia")} e={p.e} />
            {p.caixa ? <g transform={`translate(${g.x + 1.85 * 63} ${g.y - 1.85 * 77}) scale(1.85)`}><Cx w={0.5} h={0.5} texto="FRÁGIL" /></g> : null}
          </g>
        );
      })}
    </svg>
    {POSES.map((p, i) => {
      const g = grade(i, 3, 200, 340, 720, 540);
      return <Rotulo key={i} x={g.x} y={g.y + 18} t={p.n} s={p.s} cor="#1f5b3a" />;
    })}
  </Fundo>
);

// ---------- desenhos (casa e objetos) ----------
const ITENS_CASA: [string, number, number, string][] = [
  ["sofa", 1.9, 0.9, "sofa"], ["mesa", 1.1, 0.78, "mesa"], ["cadeira", 0.5, 0.95, "cadeira"],
  ["estante", 0.9, 1.8, "estante"], ["balcao", 1.4, 1.05, "balcao"], ["geladeira", 0.75, 1.8, "geladeira"],
  ["porta", 1.0, 2.15, "porta"], ["janela", 1.3, 1.0, "janela"], ["vaso", 0.55, 1.0, "vaso"],
  ["luminaria", 0.45, 1.6, "luminaria"], ["quadro", 0.7, 0.55, "quadro"], ["lixeira", 0.45, 0.6, "lixeira"],
];
const ITENS_OBJ: [string, number, number, string][] = [
  ["caixa", 0.5, 0.5, "caixa"], ["presente", 0.45, 0.4, "presente"], ["bola", 0.3, 0.3, "bola"],
  ["mala", 0.6, 0.45, "mala"], ["livro", 0.35, 0.08, "livro"], ["fruta", 0.12, 0.12, "fruta"],
];
const Item: React.FC<{ nome: string; w: number; h: number; x: number; y: number; s: number; texto?: string }> = ({ nome, w, h, x, y, s, texto }) => {
  const C = DESENHOS[nome];
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`}>
      <SombraChao x={0} y={0} w={w * 100 * 1.05} op={0.22} />
      {nome === "janela" ? <Janela w={w} h={h} /> : C ? <C w={w} h={h} texto={texto} /> : null}
    </g>
  );
};
export const FolhaCasa: React.FC = () => (
  <Fundo a="#fbe9d2" b="#f3d2ae">
    <Titulo t="CASA E OBJETOS" s="o tamanho do desenho é o tamanho da colisão" cor="#7a4a22" />
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      <DefsArgila />
      {ITENS_CASA.map(([n, w, h], i) => {
        const g = grade(i, 4, 150, 260, 600, 390);
        const s = Math.min(1.2, 190 / (h * 100), 210 / (w * 100));
        return <Item key={n} nome={n} w={w} h={h} x={g.x} y={g.y} s={s} />;
      })}
      {ITENS_OBJ.map(([n, w, h], i) => {
        const g = grade(i, 6, 105, 174, 1790, 0);
        return <Item key={n} nome={n} w={w} h={h} x={g.x} y={g.y} s={Math.min(1.4, 110 / (Math.max(w, h) * 100))} texto={n === "caixa" ? "FRÁGIL" : undefined} />;
      })}
    </svg>
    {ITENS_CASA.map(([n, , , r], i) => {
      const g = grade(i, 4, 150, 260, 600, 390);
      return <Rotulo key={n} x={g.x} y={g.y + 12} t={r} w={250} cor="#7a4a22" />;
    })}
    <div style={{ position: "absolute", top: 1612, width: "100%", textAlign: "center", fontFamily, fontWeight: 800, fontSize: 44, color: "#7a4a22" }}>OBJETOS SOLTOS (caem, quicam, são pegos)</div>
    {ITENS_OBJ.map(([n], i) => <Rotulo key={n} x={105 + i * 174} y={1800} t={n} w={170} cor="#7a4a22" />)}
  </Fundo>
);

// ---------- cenas de fora ----------
const Painel: React.FC<{ y: number; h: number; titulo: string; children: (cam: Cam) => React.ReactNode; cam: Cam }> = ({ y, h, titulo, children, cam }) => (
  <div style={{ position: "absolute", left: 40, top: y, width: 1000, height: h, borderRadius: 40, overflow: "hidden", boxShadow: "0 18px 40px rgba(20,30,60,0.25)" }}>
    <svg width={1080} height={1920} viewBox="0 0 1080 1920" style={{ position: "absolute", left: -40, top: -(1030 - h / 2) }}>
      <DefsArgila />
      {children(cam)}
    </svg>
    <div style={{ position: "absolute", left: 28, top: 22, fontFamily, fontWeight: 800, fontSize: 40, color: "#fff", background: "rgba(20,30,60,0.45)", padding: "4px 20px 8px", borderRadius: 22 }}>{titulo}</div>
  </div>
);
const Coloca: React.FC<{ cam: Cam; x: number; nome: string; w: number; h: number; texto?: string; cor?: string }> = ({ cam, x, nome, w, h, texto, cor }) => {
  const C = DESENHOS[nome];
  const k = cam.z / 100;
  return (
    <g transform={`translate(${540 + (x - cam.x) * cam.z} ${1080 + cam.y * cam.z}) scale(${k})`}>
      <SombraChao x={0} y={0} w={w * 105} op={0.25} />
      <C w={w} h={h} texto={texto} cor={cor} />
    </g>
  );
};
const CAM_PAINEL: Cam = { x: 0, y: 1.0, z: 120 };
export const FolhaRua: React.FC = () => (
  <Fundo a="#dfe9f7" b="#c3d4ee">
    <Titulo t="RUA E CIDADE" s="fundo com profundidade + peças com colisão" />
    <Painel y={270} h={500} titulo="Dia" cam={CAM_PAINEL}>
      {(cam) => (
        <g>
          <Ceu cam={cam} periodo="dia" />
          <Nuvens cam={cam} t={20} n={4} />
          <Cidade cam={cam} />
          <Chao cam={cam} tipo="calcada" />
          <Coloca cam={cam} x={-3.0} nome="loja" w={3.0} h={3.1} texto="PADARIA" />
          <Coloca cam={cam} x={0.6} nome="casa" w={3.2} h={3.0} />
          <Coloca cam={cam} x={2.6} nome="poste" w={0.4} h={3.4} />
          <Coloca cam={cam} x={3.6} nome="arvore" w={1.6} h={3.0} />
        </g>
      )}
    </Painel>
    <Painel y={810} h={500} titulo="Rua" cam={CAM_PAINEL}>
      {(cam) => (
        <g>
          <Ceu cam={cam} periodo="tarde" />
          <Cidade cam={cam} cor="#e7a98f" />
          <Chao cam={cam} tipo="rua" />
          <Coloca cam={cam} x={-2.6} nome="carro" w={2.6} h={1.2} />
          <Coloca cam={cam} x={0.4} nome="carro" w={2.4} h={1.15} cor="#3f8fd6" />
          <Coloca cam={cam} x={2.4} nome="placa" w={1.1} h={2.3} texto="PARE" cor="#e2524a" />
          <Coloca cam={cam} x={3.6} nome="lixeira" w={0.5} h={0.7} />
        </g>
      )}
    </Painel>
    <Painel y={1350} h={500} titulo="Noite" cam={CAM_PAINEL}>
      {(cam) => (
        <g>
          <Ceu cam={cam} periodo="noite" t={3} />
          <Cidade cam={cam} noite />
          <Chao cam={cam} tipo="calcada" />
          <Coloca cam={cam} x={-2.8} nome="banco" w={1.6} h={0.9} />
          <Coloca cam={cam} x={-0.6} nome="poste" w={0.4} h={3.4} />
          <Coloca cam={cam} x={1.6} nome="cerca" w={2.6} h={1.0} />
          <Coloca cam={cam} x={3.7} nome="arbusto" w={1.2} h={0.9} />
        </g>
      )}
    </Painel>
  </Fundo>
);
export const FolhaNatureza: React.FC = () => (
  <Fundo a="#dff2e4" b="#bfe3c9">
    <Titulo t="NATUREZA" s="céu, nuvens, montanhas, colinas, árvores" cor="#1f5b3a" />
    <Painel y={270} h={500} titulo="Campo" cam={CAM_PAINEL}>
      {(cam) => (
        <g>
          <Ceu cam={cam} periodo="dia" />
          <Nuvens cam={cam} t={5} n={5} />
          <Montanhas cam={cam} />
          <Colinas cam={cam} />
          <ArvoresFundo cam={cam} />
          <Chao cam={cam} tipo="grama" />
          <Coloca cam={cam} x={-3.2} nome="arvore" w={1.7} h={3.2} />
          <Coloca cam={cam} x={-1.0} nome="pedra" w={0.9} h={0.55} />
          <Coloca cam={cam} x={1.0} nome="arbusto" w={1.3} h={0.95} />
          <Coloca cam={cam} x={3.2} nome="pinheiro" w={1.5} h={3.4} />
        </g>
      )}
    </Painel>
    <Painel y={810} h={500} titulo="Fim de tarde" cam={CAM_PAINEL}>
      {(cam) => (
        <g>
          <Ceu cam={cam} periodo="tarde" />
          <Nuvens cam={cam} t={40} n={3} cor="#ffe1c4" />
          <Montanhas cam={cam} cor="#c98fa8" />
          <Colinas cam={cam} cor="#d6a06a" />
          <Chao cam={cam} tipo="areia" />
          <Coloca cam={cam} x={-2.4} nome="pedra" w={1.2} h={0.7} cor="#c9a27a" />
          <Coloca cam={cam} x={2.6} nome="arvore" w={1.5} h={2.8} cor="#7fae4f" />
        </g>
      )}
    </Painel>
    <Painel y={1350} h={500} titulo="Floresta à noite" cam={CAM_PAINEL}>
      {(cam) => (
        <g>
          <Ceu cam={cam} periodo="noite" t={1} />
          <Montanhas cam={cam} cor="#3a4f80" />
          <ArvoresFundo cam={cam} cor="#2f6b55" p={0.5} />
          <ArvoresFundo cam={cam} cor="#3a7a5a" p={0.75} n={10} />
          <Chao cam={cam} tipo="terra" />
          <Coloca cam={cam} x={-2.0} nome="pinheiro" w={1.6} h={3.6} cor="#2f7a52" />
          <Coloca cam={cam} x={1.8} nome="pedra" w={1.0} h={0.6} cor="#7c8396" />
        </g>
      )}
    </Painel>
  </Fundo>
);
