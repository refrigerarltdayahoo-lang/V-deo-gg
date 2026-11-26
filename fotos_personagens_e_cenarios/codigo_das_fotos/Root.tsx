import React from "react";
import { Composition } from "remotion";
import { CENAS, CenaSo, FOLHAS_CENARIOS, FolhaCenarios, FolhaDetalhes, FolhaExpressoes, FolhaPersonagens } from "./Catalogo";

const P = { durationInFrames: 1, fps: 30, width: 1080, height: 1920 } as const;

export const CatalogoRoot: React.FC = () => (
  <>
    <Composition id="folha-personagens" component={FolhaPersonagens} {...P} />
    <Composition id="folha-expressoes" component={FolhaExpressoes} {...P} />
    <Composition id="folha-detalhes" component={FolhaDetalhes} {...P} />
    {Object.entries(FOLHAS_CENARIOS).map(([id, f]) => (
      <Composition key={id} id={id.replace("_", "-")} component={FolhaCenarios} {...P} defaultProps={f} />
    ))}
    {Object.keys(CENAS).map((id) => (
      <Composition key={id} id={`cena-${id.replace(/_/g, "-")}`} component={CenaSo} {...P} defaultProps={{ id }} />
    ))}
  </>
);
