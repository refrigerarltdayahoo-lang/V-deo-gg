import React from "react";
import { Composition } from "remotion";
import { Cristal01, DUR_CRISTAL01 } from "./Cristal01";
import { DUR_RELOGIO01, Relogio01 } from "./Relogio01";
import { FolhaAmbientes, FolhaExpressoes, FolhaPersonagens, FolhaPoses } from "./Catalogo";

// Registro dos episodios. Episodio novo = duas linhas: o import (aqui em cima) e a <Composition> (aqui embaixo).
const FOTO = { durationInFrames: 1, fps: 30, width: 1080, height: 1920 } as const;
export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Cristal01" component={Cristal01} durationInFrames={DUR_CRISTAL01} fps={30} width={1080} height={1920} />
    <Composition id="Relogio01" component={Relogio01} durationInFrames={DUR_RELOGIO01} fps={30} width={1080} height={1920} />
    {/* folhas de fotos do kit */}
    <Composition id="folha-personagens" component={FolhaPersonagens} {...FOTO} />
    <Composition id="folha-expressoes" component={FolhaExpressoes} {...FOTO} />
    <Composition id="folha-poses" component={FolhaPoses} {...FOTO} />
    <Composition id="folha-ambientes" component={FolhaAmbientes} {...FOTO} />
  </>
);
