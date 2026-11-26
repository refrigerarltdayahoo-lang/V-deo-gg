// Tira as fotos do catalogo: node catalogo/fotografar.mjs [saida] [filtro]
import path from "node:path";
import { bundle } from "@remotion/bundler";
import { getCompositions, renderStill } from "@remotion/renderer";

const raiz = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const saida = path.resolve(process.argv[2] ?? path.join(raiz, "out", "catalogo"));
const filtro = process.argv[3] ?? "";
const serveUrl = await bundle({ entryPoint: path.join(raiz, "catalogo", "index.ts"), publicDir: path.join(raiz, "public"), rspack: true });
const browserExecutable = process.env.REMOTION_BROWSER ?? null;
const comps = (await getCompositions(serveUrl, { browserExecutable })).filter((c) => c.id.includes(filtro));
for (const c of comps) {
  const output = path.join(saida, `${c.id}.png`);
  await renderStill({ serveUrl, composition: c, output, imageFormat: "png", overwrite: true, browserExecutable });
  console.log("ok", output);
}
