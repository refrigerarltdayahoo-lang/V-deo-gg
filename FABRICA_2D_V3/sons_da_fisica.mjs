// Sons da fisica: roda a simulacao do episodio e grava em out/NOME_fisica.json cada batida, quique, queda e passo,
// no instante real em que acontecem. Depois o "ep_audio.py ... som" junta esses sons com a cama e os efeitos.
// Uso: node sons_da_fisica.mjs episodios/NOME.json
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { build } from "esbuild";

const raiz = path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1"));
const arqCfg = process.argv[2];
if (!arqCfg) {
  console.log("Uso: node sons_da_fisica.mjs episodios/NOME.json");
  process.exit(1);
}
const cfg = JSON.parse(fs.readFileSync(path.resolve(arqCfg), "utf8").replace(/^﻿/, ""));
const nome = cfg.nome;
const dados = `./src/${nome}_dados`;
if (!fs.existsSync(path.join(raiz, "src", `${nome}_dados.ts`))) {
  console.log(`\nNÃO FOI POSSÍVEL CONTINUAR\nNão achei src/${nome}_dados.ts (o arquivo de dados do episódio).\n`);
  process.exit(1);
}
fs.mkdirSync(path.join(raiz, "out"), { recursive: true });
const tmp = path.join(raiz, "out", `${nome}_fisica_tmp.mjs`);
await build({
  stdin: {
    contents: `import * as ep from "${dados}"; import { simula } from "./src/motor/fisica"; export const res = simula(ep.CENA, ep.TEMPO);`,
    resolveDir: raiz,
    loader: "ts",
  },
  bundle: true,
  platform: "node",
  format: "esm",
  outfile: tmp,
  logLevel: "error",
});
const { res } = await import(pathToFileURL(tmp).href + `?v=${Date.now()}`);
fs.rmSync(tmp, { force: true });

const atores = new Set(res.cena.atores.map((a) => a.id));
const objs = Object.fromEntries((res.cena.objetos ?? []).map((o) => [o.id, o]));
const eventos = [];
const ultimo = new Map();
const lim = (x) => Math.round(Math.max(0.05, Math.min(1, x)) * 100) / 100;
for (const im of res.impactos) {
  const par = [im.a, im.b].sort().join("|");
  if (im.t - (ultimo.get(par) ?? -1) < 0.08) continue;
  ultimo.set(par, im.t);
  const ator = atores.has(im.a) ? im.a : atores.has(im.b) ? im.b : null;
  const obj = objs[im.a] ?? objs[im.b];
  let tipo = "batida";
  let vol = im.v / 5;
  if (obj && obj.forma === "bola") {
    tipo = "quique";
    vol = im.v / 5;
  } else if (obj) {
    vol = (im.v / 5) * (0.5 + 0.5 * Math.min(1, obj.massa / 10));
  } else if (ator) {
    const q = res.quadros[Math.min(res.quadros.length - 1, Math.round(im.t * 30) + 2)];
    if (q.atores[ator]?.pose === "caido") {
      tipo = "baque";
      vol = 0.5 + im.v / 8;
    } else vol = (im.v / 5) * 0.45;
  }
  if (im.v < 1) continue;
  eventos.push([tipo, Math.round(im.t * 1000) / 1000, lim(vol)]);
}
for (const p of res.passos) eventos.push(["passo", Math.round(p.t * 1000) / 1000, p.forte ? 0.5 : 0.32]);
eventos.sort((a, b) => a[1] - b[1]);
const saida = path.join(raiz, "out", `${nome}_fisica.json`);
fs.writeFileSync(saida, JSON.stringify({ eventos }, null, 0) + "\n");
const conta = eventos.reduce((m, e) => ((m[e[0]] = (m[e[0]] ?? 0) + 1), m), {});
console.log(`sons da física gravados em out/${nome}_fisica.json:`, Object.entries(conta).map(([k, v]) => `${v} ${k}`).join(", ") || "nenhum");
if (res.avisos.length) console.log("Avisos da física:\n  - " + res.avisos.join("\n  - "));
