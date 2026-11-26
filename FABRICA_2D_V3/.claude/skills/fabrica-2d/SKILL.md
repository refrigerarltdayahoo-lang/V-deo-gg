---
name: fabrica-2d
description: Faz um episódio novo da Fábrica 2D v3 (série animada vertical em terceira pessoa, personagens com cara de 3D e física de verdade, em Remotion), do roteiro ao vídeo final com vozes do ElevenLabs. Começa por um modo guiado de no máximo 5 perguntas simples. Use quando a pessoa disser quero fazer um episódio, novo episódio, fazer um vídeo, ou pedir para ajustar, renderizar ou trocar a voz de um episódio.
---

# Fábrica 2D v3: fazer um episódio

Quem pede é, quase sempre, uma pessoa leiga. Ela responde perguntas simples, aprova o roteiro e assiste ao vídeo. Todo o resto é com você: roteiro, cena física, desenho, vozes, som, conferência, render e arquivo final. Ela nunca roda comando.

Antes de tudo:

1. Se não existe `.fabrica-instalada` na raiz, a fábrica não foi instalada: siga `.claude/skills/comecar/SKILL.md` primeiro.
2. `PY` nesta skill é o comando do Python anotado no `.fabrica-instalada` (no Windows, `py`; no Mac, `python3`). Windows: ferramenta PowerShell com a linha de PATH do `CLAUDE.md` na frente de todo comando. Mac: `export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH";` na frente.
3. Antes de cada comando que pede permissão, uma frase simples do que vai acontecer, terminando com "Clique em Permitir."

## Modo guiado

### 1. Avise o que vem

Uma mensagem curta: "Vou te fazer até 5 perguntas rápidas, uma de cada vez. Depois eu mostro o roteiro, você aprova e eu faço o resto. Montar o episódio leva um tempo (pode passar de uma hora, quase tudo comigo trabalhando). Se o limite de uso do seu plano do Claude acabar no meio, é só voltar depois e escrever continuar."

### 2. As perguntas (no máximo 5, uma por vez, sempre com exemplo)

1. "Quem são os personagens? Ex.: duas irmãs e o vizinho folgado."
2. "Onde acontece? Ex.: uma sala de casa, a rua de um bairro, uma padaria, um parque à tarde."
3. "O que dá errado? Ex.: o vizinho pega a bola emprestada e ela não volta nunca mais."
4. "Que duas escolhas o público vai votar no final? Ex.: DEVOLVER ou ESCONDER."
5. "Qual o tom: comédia, suspense ou drama?"

Regras das perguntas:

- Se a pessoa já respondeu alguma coisa antes, pule a pergunta.
- Se ela disser "não sei", "tanto faz" ou "você escolhe", proponha uma resposta boa e siga.
- Se ela mandar uma ideia inteira de uma vez, não faça pergunta nenhuma além das que faltarem de verdade.
- Não pergunte nome de arquivo, duração, cores nem detalhes técnicos: você decide.
- Se a pessoa quiser ver os personagens, as poses ou os cenários antes, tire as folhas de fotos (`npx remotion still src/index.ts folha-personagens out/fotos/folha-personagens.png`, e `folha-expressoes`, `folha-poses`, `folha-casa`, `folha-rua`, `folha-natureza`) e abra para ela.

### 3. Proponha o roteiro curto

Leia antes o `para_curiosos/MANUAL_COMO_FAZER_EPISODIO.md` inteiro (as regras dele valem mais do que qualquer resumo) e o exemplo (`src/cristal01_dados.ts` e `src/Cristal01.tsx`). Escreva o roteiro seguindo as regras da seção 6 do manual e mostre assim:

- Título e a ideia em duas linhas.
- Os personagens, com o jeito de cada um (roupa, cabelo, cor).
- As falas numeradas: quem fala e o que diz.
- As ações físicas que se veem (algo cai, pula, quebra, alguém tropeça), uma linha cada.
- A tela de voto: as duas palavras e a frase pequena de cada botão.
- Duração prevista (entre 30 e 120 segundos).

Pergunte: "Posso fazer assim? Se quiser mudar alguma coisa, é só falar." Ajuste até ela aprovar. Não programe antes do ok.

### 4. Faça o resto sozinho

Depois do ok, siga as fases técnicas abaixo sem pedir aprovação a cada passo. A pessoa só é chamada para:

- as vozes, na primeira vez: a chave do ElevenLabs e a escolha das vozes (`VOZES.md`, nesta pasta);
- dizer sim antes de gastar crédito do ElevenLabs (sempre, com o número de créditos);
- clicar em Permitir nos comandos;
- ver o vídeo final.

Dê notícias curtas entre as fases ("cena pronta, agora as vozes"). Ao fim de cada fase, anote em `episodios/<ep>_progresso.txt` o que já foi feito e o que falta: se a conversa cair, você retoma dali.

### 5. Entregue

Abra o vídeo final para a pessoa ver (Windows `Invoke-Item "out\<ep>_final.mp4"`; Mac `open "out/<ep>_final.mp4"`) e diga, em poucas linhas:

> Pronto! O seu episódio [título] está na pasta out, no arquivo [ep]_final.mp4, e tem [duração] segundos. Se quiser mudar alguma coisa, é só falar (por exemplo: "a voz do [personagem] ficou estranha" ou "quero que a caixa caia mais devagar").

Não prometa visualizações, seguidores nem dinheiro.

## Fases técnicas

A ordem é a da seção 9 do manual. Regras de comando (Windows e Mac): um comando por vez, sem `&&`; caminhos com `/`. No Windows, se o PowerShell recusar `npm`, `npx` ou `node` por execução de scripts, use `npm.cmd` e `npx.cmd`. Espaço livre: `PY -c "import shutil; print(shutil.disk_usage('.').free // 2**30, 'GB livres')"`; com menos de 3 GB, peça para liberar antes de renderizar.

### Fase 1: plano (interno)

Decida e anote em `episodios/<ep>_progresso.txt`:

- Nome curto do episódio, sem espaço e sem acento (ex.: `vizinho01`); o componente leva maiúscula (`Vizinho01`).
- A linha da cena: onde fica cada móvel, cada objeto e cada personagem em x (metros), deixando espaço para ninguém precisar atravessar ninguém (seção 3.5 do manual).
- As ações físicas com tempo, massa e velocidade (calcule voos com a seção 3.5).
- As falas com início e fim; legenda nova a cada 2 a 3 segundos.
- A câmera: chaves com x, z e transição; plano mais fechado nos momentos de ação.
- Tela de voto: uma palavra por opção, a frase de cada botão, um emoji comum para cada botão (nada lançado de 2020 em diante) e o rodapé.

### Fase 2: dados, desenho e conferência da física

1. `src/<ep>_dados.ts`, `src/<Ep>.tsx`, `src/<ep>_vozes.ts`, duas linhas no `src/Root.tsx`, `episodios/<ep>.json` e a pasta `vozes/<ep>/` (seção 9 do manual).
2. `npx tsc --noEmit`, `PY ep_audio.py episodios/<ep>.json confere-tempos` e `node sons_da_fisica.mjs episodios/<ep>.json`. Corrija os avisos da física.
3. Tire quadros dos momentos de ação e de algumas falas: `npx remotion still src/index.ts <Id> out/<ep>_q<N>.png --frame=<N>`. Abra no máximo 8 por rodada (cada imagem pesa no limite de uso da pessoa). Se a sessão puder usar subagentes, mande um subagente olhar os quadros e devolver só o que está errado. Confira: ninguém fora da tela no momento em que fala, objeto caindo onde devia, legenda sem cobrir rosto, cores diferentes entre os personagens.
4. Corrija e repita no máximo mais uma rodada.

### Fase 3: vozes e prep

Siga `VOZES.md`: chave, elenco, `episodios/<ep>_falas.json`, geração pelo `gerar_vozes.py` com o sim da pessoa. Depois `PY ep_audio.py episodios/<ep>.json prep`. Se faltarem arquivos, gere os que faltam.

### Fase 4: som

1. `node sons_da_fisica.mjs episodios/<ep>.json` (de novo: o `prep` muda os tempos), depois `PY ep_audio.py episodios/<ep>.json som` e `PY ep_audio.py episodios/<ep>.json mix`.
2. `PY ep_audio.py episodios/<ep>.json confere` e corrija os efeitos de história com `CONTRASTE BAIXO` ou `ATAQUE EMBAIXO DA FALA` (seção 8.3 do manual).

### Fase 5: render e arquivo final

1. Confira o espaço e renderize em segundo plano, acompanhando até o fim: `npx remotion render src/index.ts <Id> out/<ep>_video.mp4 --concurrency=2` (se travar ou faltar memória, `--concurrency=1`).
2. `PY ep_audio.py episodios/<ep>.json final`. Se aparecer AVISO, siga a mensagem. Não junte o áudio por conta própria.
3. Tire 4 a 6 quadros do arquivo final e confira antes de entregar:
   `ffmpeg -loglevel error -y -i out/<ep>_final.mp4 -vf "select=eq(n\,N)" -frames:v 1 -update 1 out/<ep>_final_q<N>.png`

## Pedidos depois do episódio pronto

- Trocar uma fala ou a voz de um personagem: refaça só os arquivos afetados com `gerar_vozes.py falas ... --sim --refazer K03,K07` (com o sim da pessoa para os créditos), depois `prep`, `sons_da_fisica`, `som`, `mix`, `confere`, render e `final`.
- Mudar uma ação física (cair mais devagar, pular mais alto, quicar menos): mude o número na `CENA` (velocidade, massa, quique), rode `sons_da_fisica`, confira os quadros, renderize, `som`, `mix` e `final`.
- Mudar cores, roupas ou cenário: edite o `src/<Ep>.tsx`, tire os quadros afetados, renderize e rode `final`.
