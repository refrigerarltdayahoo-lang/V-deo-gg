# Como fazer um episódio na Fábrica 2D v3

Manual para quem vai montar um episódio novo, seja você, seja o Claude trabalhando na pasta do kit. Leia inteiro antes de escrever código.

**Quem roda os comandos.** No uso normal do kit, quem roda todos os comandos deste manual é o Claude, na aba Code do app do Claude, com a pasta do kit aberta: você conversa e clica em Permitir. Os comandos estão aqui para consulta. Os de áudio estão escritos com `py` (Windows); no Mac, use `python3`.

## 1. O que é

Série animada vertical (1080x1920, 30 quadros por segundo) em **terceira pessoa**: a câmera olha a cena de lado, como um palco, e o público vê os personagens inteiros. Não existe primeira pessoa nesta versão.

- **Estilo animação 3D.** Personagens altos e magros, cabeça arredondada, olhos pequenos e juntos, boca em "o" quando falam, braços e pernas compridos, contorno fino e luz suave. Com `manga: "curta"` e `gola`, a camiseta ganha o friso na manga e na gola. Cenas com profundidade: multidão em fileiras ao fundo, névoa e feixes de luz.
- **Física de verdade.** Gravidade, peso, atrito e quique. Nada atravessa nada: personagem não entra em parede, mesa ou outro personagem; caixa cai e fica em cima da mesa; bola quica e rola; personagem atingido com força cai sozinho.
- **Sempre igual.** A física roda do começo ao fim e guarda a posição de tudo em cada quadro. Renderizar duas vezes dá o mesmo vídeo.
- Cada episódio termina com um voto de uma palavra.

## 2. Os arquivos de um episódio

Um episódio chamado `<ep>` (curto, sem espaço e sem acento, por exemplo `mercado01`) tem:

| Arquivo | O que tem |
|---|---|
| `src/<ep>_dados.ts` | Os dados: `BASE`, `VOTO`, `PAUSAS`, `FALAS`, a `CENA` física (sólidos, objetos, personagens e ações) e `TEMPO`. Sem desenho. |
| `src/<Ep>.tsx` | O desenho: aparência dos personagens (`VISUAIS`), câmera (`CAMERA`), fundo (parede, céu, chão), legenda, etiquetas e voto. Nome com a primeira letra maiúscula e diferente do arquivo de dados além da maiúscula: `Mercado01.tsx` e `mercado01_dados.ts`. |
| `src/<ep>_vozes.ts` | Começa com `export const EXTRAS: number[] = [];` e é reescrito pelo `prep`. |
| `episodios/<ep>.json` | Configuração de som (mesmo formato da seção 8). |
| `episodios/<ep>_falas.json` | Quem fala e o texto de cada voz (para o `gerar_vozes.py`). |
| `vozes/<ep>/` | Os MP3 das falas. |
| `src/Root.tsx` | Duas linhas por episódio: o `import` e a `<Composition>`. É o único arquivo existente que se edita. |

Leia o exemplo antes de começar: `src/cristal01_dados.ts` e `src/Cristal01.tsx` (O Cristal).

Não altere `src/motor/`, `src/cena/`, `src/Legenda.tsx`, `src/Escolha.tsx`, `ep_audio.py`, `gerar_vozes.py`, `sons_da_fisica.mjs` nem os arquivos do exemplo. Faltou um desenho? Crie no arquivo do episódio (seção 4.3).

## 3. A física (`CENA`)

Medidas em metros, quilos e segundos. x cresce para a direita, y para cima, o chão fica em 0. O personagem adulto tem 1,92 m de altura e 0,68 m de largura (escala 1).

```ts
export const CENA: Cena = {
  limites: [-5, 5],              // paredes invisíveis nas pontas (ninguém sai da cena sem querer)
  solidos: [ ... ],              // o que não se mexe
  objetos: [ ... ],              // o que cai, rola e é empurrado
  atores: [ ... ],               // os personagens
  acoes: [ ... ],                // o que acontece e quando (segundos do roteiro)
};
```

### 3.1 Sólidos (não se mexem)

`{ id, desenho, x, y?, w, h, cor?, texto?, atrito?, quique?, assento?, fundo? }`: `x` é o centro, `y` é a base (padrão: no chão), `w` e `h` são largura e altura. **O desenho tem o mesmo tamanho da colisão: o que você vê é o que bate.**

- `assento: true` (sofá, cadeira, banco): o personagem passa na frente dele, pode sentar, e quem cai por cima fica em cima. Objetos batem nele sempre.
- `fundo: true` (janela, quadro, porta, luminária encostada na parede): só enfeite, sem colisão, desenhado atrás de tudo.
- Mesa, estante, banco, sofá e cadeira têm colisão por partes (tampo e pés): uma bola passa por baixo da mesa.
- Sem `desenho`, o sólido é invisível (degrau escondido, parede invisível).

Tamanhos que funcionam: mesa 1,1 x 0,78; cadeira 0,5 x 0,95; sofá 1,9 x 0,9; estante 0,9 x 1,8; balcão 1,6 x 1,05; porta 1,0 x 2,15; janela 1,5 x 1,1 (com `y` de 1,0); geladeira 0,75 x 1,8; poste 0,4 x 3,2; árvore 1,6 x 3,2; carro 2,6 x 1,2; casa 4 x 3,6.

### 3.2 Objetos (caem, rolam, são pegos)

`{ id, desenho?, forma?, x, y?, w?, h?, r?, massa, atrito?, quique?, ang?, cor?, texto? }`: `forma: "bola"` usa `r` (raio); sem forma é caixa (`w` e `h`). `y` é a base. `massa` em quilos manda em tudo: uma caixa de 8 kg o personagem empurra e levanta; uma de 200 kg ele não move, tenta por 2 s e desiste (aparece um aviso).

Massas de referência: bola 0,4; livro 1; fruta 0,2; caixa de papelão 5 a 10; mala 15; caixa pesada 60 a 200. `quique`: 0 não quica, 0,6 é uma bola, 0,85 quica muito. Personagem só levanta até 35 kg (vezes `forca`).

### 3.3 Personagens (`atores`)

`{ id, x, y?, olha?, escala?, massa?, forca?, sentado?, deFrente?, derruba? }`. `olha`: 1 direita, -1 esquerda. `escala`: 1 adulto, 0,75 criança. `sentado: "sofa"` começa sentado. `derruba`: velocidade (m/s) de um objeto que derruba o personagem sozinho (padrão 4; 0 = nunca cai).

### 3.4 Ações (`acoes`)

Cada ação tem `t` (segundos do roteiro) e `quem` (personagem) ou `objeto`. Escreva só os campos da ação. Várias ações podem ter o mesmo `t`.

| Ação | O que faz |
|---|---|
| `anda: x` | Anda até x (1,3 m/s; `vel` troca). Para sozinho, sem escorregar. Se algo estiver no caminho, empurra (se for leve) ou para. |
| `corre: x` | Corre até x (3,6 m/s). |
| `para: true` | Para onde está. |
| `pula: altura, ate?: x` | Pula (0,3 a 1,2 m). Com `ate`, cai perto de x. Quem pula em cima de algo fica em cima. |
| `vira: 1, -1 ou 0` | Vira para a direita, a esquerda ou de frente para a câmera. |
| `pega: "id"` | Pega o objeto (anda até ele se estiver longe). Leva na frente do corpo; o objeto continua batendo nas coisas. |
| `solta: true` | Solta o que está segurando (cai). |
| `joga: [frente, cima]` | Arremessa com essa velocidade (m/s). Ex.: `[4, 3]`. |
| `senta: "id"` | Senta no assento (anda até ele se estiver longe). |
| `levanta: true` | Levanta do assento ou do chão. |
| `tomba: força` | Cai no chão. O sinal é o lado (1 cai para a direita). |
| `empurrao: [x, y]` | Soma essa velocidade (m/s). No objeto, faz a caixa pular, a bola sair rolando. |
| `gira: voltas/s` | Objeto: faz girar. |
| `cara` | `sorriso`, `neutro`, `serio`, `susto`, `grito`, `dormindo`, `triste`, `risada`. |
| `braco` | `solto`, `acena`, `aponta`, `bracos_cima`, `cintura`, `cruza`, `coca` (coça a cabeça). Ao segurar ou empurrar, os braços vão para a posição certa sozinhos. |
| `olhar` | `frente`, `esq`, `dir`, `cima`, `baixo` ou o id de alguém ou de algo (os olhos acompanham). |

Quem fala mexe a boca sozinho: o último valor de `fala(...)` diz quem é (seção 4.4).

### 3.5 Como pensar a cena de lado

- **Tudo está numa linha só.** Dois personagens não passam um pelo outro e ninguém atravessa a mesa. Monte a cena para ninguém precisar passar: quem entra vem pela ponta, móveis ficam nas pontas ou atrás (`fundo: true`).
- **Deixe espaço.** Entre personagens parados, pelo menos 0,2 m. Objeto entregue cai na frente de quem segura: deixe 0,7 m livres.
- **Calcule o voo.** Uma caixa com `empurrao: [vx, vy]` sobe `vy² / 19,6` metros e fica no ar `2 vy / 9,8` segundos. Para cair em cima da mesa (0,78 m), use `vy` de 4,5 ou mais.
- **Confira sempre.** `node sons_da_fisica.mjs episodios/<ep>.json` roda a física e mostra os avisos (alguém preso empurrando, objeto pesado demais). Depois tire quadros dos momentos de ação (seção 9).

## 4. O desenho

### 4.1 Personagens (`VISUAIS` no `src/<Ep>.tsx`)

`{ pele, cabelo, camisa, calca, sapato?, penteado?, manga?, bone?, oculos?, barba?, mochila?, saia?, gola?, estampa? }` (cores em `#rrggbb`).

- `penteado`: `curto`, `longo`, `careca`, `topete`, `coque`, `cacheado`, `rabo`.
- `manga`: `longa` (padrão) ou `curta` (braço com pele).
- `bone`, `oculos`, `barba`, `mochila`, `saia`, `gola`, `estampa`: a cor de cada acessório.
- `elmo` (capacete de cavaleiro, cobre o rosto), `coroa`, `lanca` (lança na mão) e `capa`: a cor de cada um. Um guarda: `{ camisa: "#a3abbd", calca: "#7d8597", elmo: "#c9ced8", lanca: "#7a5a2a", capa: "#9a2b25" }`.
- O corpo gira sozinho: de lado quando anda, quase de frente quando está parado. Pisca, respira, balança os braços, amassa um pouco quando cai de um pulo.

Use cores bem diferentes entre os personagens e contra o fundo. As folhas `out/fotos/` (seção 9) mostram todas as opções.

### 4.2 Desenhos prontos (`src/cena/desenhos.tsx`)

Objetos: `caixa` (aceita `texto`), `presente`, `bola`, `livro`, `mala`, `fruta`.
Casa: `mesa`, `cadeira`, `sofa`, `estante`, `balcao`, `geladeira`, `lixeira`, `vaso`, `porta`, `janela`, `quadro`, `tapete`, `luminaria`, `bloco`, `parede`.
Castelo: `coluna`, `estandarte`, `tocha` (fogo que tremula), `pedestal`, `trono`, `cristal` (objeto que brilha).
Rua e natureza: `poste`, `arvore`, `pinheiro`, `arbusto`, `pedra`, `cerca`, `carro`, `placa` (aceita `texto`), `casa`, `predio`, `loja` (aceita `texto`).

### 4.3 Fundo (`src/cena/fundos.tsx`)

Passe as camadas no `fundo` do `<Palco>`, da mais longe para a mais perto:

- Interior: `<Parede cam={cam} cor faixa? />` e `<Chao cam={cam} tipo="madeira" deParede />`.
- Castelo: `<Salao cam={cam} />` (parede de pedra) e `<Chao cam={cam} tipo="pedra" deParede />`.
- Multidão (`src/cena/multidao.tsx`): `<Multidao cam={cam} t={tr} de={-6} ate={7} p={0.5} passo={0.55} uniforme={{ camisa, calca, gola, estampa }} cara olha={x} braco canta />`. Fileiras atrás da ação, sem física. Use duas fileiras (`p` 0,5 e 0,66) com um `<rect>` claro e meio transparente depois de cada uma (névoa), para os personagens principais se destacarem.
- Feixe de luz: `<Feixe t={tr} x={820} largura={380} />` no `frente` do `<Palco>` (vai por cima de tudo).
- Exterior: `<Ceu cam periodo="dia|tarde|noite" t={tr} />`, `<Nuvens cam t={tr} />`, `<Montanhas cam />`, `<Colinas cam />`, `<Cidade cam noite? />`, `<ArvoresFundo cam />` e `<Chao cam tipo="grama|calcada|rua|areia|terra|piso" />`.

As camadas de longe andam mais devagar que a ação quando a câmera se mexe (profundidade). Desenho novo: escreva uma função no arquivo do episódio que recebe `{ w, h }` em metros e desenha em centímetros com origem no meio da base e y para cima negativo, usando `Massa`, `Bolota` e `Forma` de `src/motor/argila.tsx` (dão o volume). Para usar como sólido, ponha no lugar com um `<g transform>` dentro do `fundo` ou peça um desenho novo no kit.

### 4.4 Câmera, legenda, etiquetas e voto

- **Câmera** (`CAMERA: ChaveCam[]`): `{ t, x?, y?, z?, dur?, segue?, corte? }`. `x` e `y` são o ponto do mundo no centro da tela, `z` é o zoom em pixels por metro (250 a 300 mostra dois ou três personagens; 330 a 400 é plano fechado). `dur` é o tempo da transição; `corte: true` troca sem transição; `segue: "id"` acompanha alguém. Impactos fortes tremem a câmera sozinhos.
- **Falas**: `fala(início, fim, cor, "texto", "id de quem fala")`. Cores: `branco`, `azul`, `laranja`, `verde`, `rosa`, `lilas`, `amarelo`, `vermelho`, uma por personagem.
- **Legenda**: `<Legenda falas={FALAS} T={T} />` (embaixo dos pés, no chão).
- **Etiquetas**: `<Etiqueta texto="EP. 1" />` e `<EtiquetaDireita texto="📦 A CAIXA" />`.
- **Voto**: `<Escolha q={Math.round(frame - S(VOTO))} dur={S(5)} a="ABRIR" b="DEVOLVER" sa="frase" sb="frase" ia="emoji" ib="emoji" />`. Emojis comuns (nada de 2020 em diante).

## 5. Regras de voz

O kit não traz arquivos de voz. Você gera as suas, uma por fala, em MP3.

O caminho automático é o `gerar_vozes.py`, que usa a API do ElevenLabs: a lista de falas do episódio fica em `episodios/<ep>_falas.json` (quem fala e o texto de cada arquivo, como em `episodios/cristal01_falas.json`), as vozes ficam no elenco (`vozes/elenco.json`) e o comando `py gerar_vozes.py falas episodios/<ep>.json --sim` salva os MP3 com os nomes que o `prep` procura. As vozes prontas do kit são receitas do Voice Design do ElevenLabs (`vozes/receitas.json`), criadas na sua própria conta. No plano grátis do ElevenLabs a API não usa vozes da biblioteca (Voice Library), por isso o kit cria as vozes na sua conta. O passo a passo que o Claude segue está em `.claude/skills/fabrica-pov/VOZES.md`.

O caminho manual continua valendo: gere no serviço de voz por IA que preferir e salve com os nomes do roteiro.

A receita abaixo foi desenvolvida com o modelo ElevenLabs v4 (nos nossos episódios, acessado pelo Higgsfield), com estabilidade 0,3 e um pedido por fala. Ela evita os erros mais comuns: palavra repetida, número lido errado e sotaque trocado.

- Direção de emoção em inglês, entre colchetes, SOMENTE no começo da fala. Exemplo: `[whispering, tense] Não abre pra ele.` Direção no meio da fala já duplicou palavra e trocou o timbre.
- Número sempre por extenso ("oitocentos e quatro", não "804"). A legenda pode continuar com algarismos.
- Não comece a fala com palavra escrita igual ao inglês (decide, final, real, total, normal). O modelo tende a ler com pronúncia inglesa.
- Se uma palavra insiste em sair com sotaque errado, reescreva a fala sem ela em vez de gerar várias vezes.
- Uma voz por personagem, bem diferentes entre si. O protagonista tem sempre a mesma voz em toda a série.
- Gere as vozes limpas. Os efeitos (interfone, vidro, porão) são aplicados pelo `ep_audio.py`.

Vozes que usamos, como exemplo: Leo, Andre, Kevin, Marcus e Julian. São predefinições do serviço que usamos e não são requisito. Os identificadores delas nesse serviço, apenas para referência de quem usa o mesmo: Leo `73a45c18-0c56-4642-a61e-f6b303f8ded1`, Andre `f1e8226e-2248-4d5f-b43c-0a79e9949dbf`, Kevin `f1373f24-3b96-433f-9a68-e595810ef608`, Marcus `6f98d3dd-324f-4845-8c28-c1d1647a06cd`, Julian `95429266-c0ac-4137-a209-63b8812b0f23`. Em outro serviço, escolha vozes brasileiras equivalentes.

### Conferência das vozes

Toda fala gerada é conferida antes de entrar no episódio.

**Padrão: escuta.** Ouça cada arquivo com o roteiro na mão. Fala com palavra repetida, trocada ou faltando é gerada de novo uma vez. Se o erro persistir, reescreva a fala.

**Opcional: transcrição automática.** Ajuda quando são muitas falas. O kit não inclui transcritor: é um programa à parte, de código aberto, e o modelo, com cerca de 1,6 GB, é baixado no primeiro uso. Carregue o modelo uma vez para todos os arquivos.

No Windows, um exemplo é o `faster-whisper` (instalação por `py -m pip install faster-whisper`):

```
import glob
from faster_whisper import WhisperModel
modelo = WhisperModel("turbo", device="cpu", compute_type="int8")
for arquivo in sorted(glob.glob("vozes/meuep01/*.mp3")):
    trechos, info = modelo.transcribe(arquivo, language="pt", condition_on_previous_text=False)
    print(arquivo, "|", " ".join(t.text.strip() for t in trechos))
```

No Mac com processador Apple (M1 em diante), um exemplo é o `mlx-whisper` (instalação por `pip install mlx-whisper`):

```
import glob, mlx_whisper
for arquivo in sorted(glob.glob("vozes/meuep01/*.mp3")):
    r = mlx_whisper.transcribe(arquivo, path_or_hf_repo="mlx-community/whisper-large-v3-turbo", language="pt", condition_on_previous_text=False, verbose=None)
    print(arquivo, "|", r["text"].strip())
```

Compare cada linha com o texto do roteiro. A transcrição também erra: na dúvida, ouça o arquivo.



## 6. Regras de roteiro

Orientação de formato, não garantia de resultado.

1. Abra na rotina, com uma fala banal no primeiro segundo. Não mostre antes o que vem depois.
2. A quebra da rotina vem entre 2 e 10 segundos, de preferência com uma ação física que se vê (algo cai, pula, quebra, alguém tropeça).
3. Uma regra ou um mistério, alguém faz o contrário, e há prova contra os dois lados.
4. Legenda nova a cada 2 a 3 segundos; virada na história a cada 10 a 15 segundos.
5. Use a física como piada e como prova: o público acredita no que vê cair, quicar e bater.
6. Final: tela de voto com UMA palavra para cada opção e a frase que diz o que o voto decide.
7. Duração final entre 30 e 120 segundos.
8. Uma piada escondida no cenário por episódio (placa, texto da caixa, nome da loja).
9. Sem sangue e sem violência explícita. Tombo e trapalhada, sim; machucado, não.

## 7. Tempo elástico

O roteiro é escrito em segundos do roteiro. Quando uma voz fica mais longa que o espaço da fala, o `prep` grava o tempo extra em `src/<ep>_vozes.ts`, e o roteiro espera a voz acabar: a legenda fica, as ações seguintes atrasam o mesmo tanto. A física e as animações continuam no tempo real (ninguém congela no ar). Por isso:

- Escreva todos os tempos (falas, ações, câmera, voto) em segundos do roteiro.
- Depois de cada `prep`, rode `node sons_da_fisica.mjs episodios/<ep>.json` de novo: os sons da física mudam de lugar junto com as esperas.
- `PAUSAS` (`{ b: segundos, extra: segundos }`) seguram o roteiro parado por um tempo, por exemplo para uma placa ser lida. Escreva cada pausa nos dois arquivos: em `PAUSAS` e em `pausas` do json.

## 8. Áudio

Os comandos, sempre a partir da pasta do kit.

No Windows (PowerShell):

```
py ep_audio.py episodios/NOME.json prep
py ep_audio.py episodios/NOME.json som
py ep_audio.py episodios/NOME.json mix
py ep_audio.py episodios/NOME.json confere
py ep_audio.py episodios/NOME.json confere-tempos
py ep_audio.py episodios/NOME.json final
```

No Mac (Terminal):

```
python3 ep_audio.py episodios/NOME.json prep
python3 ep_audio.py episodios/NOME.json som
python3 ep_audio.py episodios/NOME.json mix
python3 ep_audio.py episodios/NOME.json confere
python3 ep_audio.py episodios/NOME.json confere-tempos
python3 ep_audio.py episodios/NOME.json final
```

Nos outros trechos deste manual os comandos aparecem só com `py`; no Mac, troque por `python3`. As mensagens do próprio `ep_audio.py` já mostram o comando certo para o seu sistema.

- `prep`: trata as vozes (corta silêncio, ajusta velocidade, aplica efeito e, com `nivelar_falas`, leva cada fala ao mesmo volume), mede cada uma, grava os tempos extras no arquivo TS do episódio e mostra o quadro de cada fala. Precisa dos MP3 na pasta `voz_dir`.
- `som`: sintetiza a cama sonora e os efeitos e grava `out/NOME_som.wav`. Funciona sem as vozes.
- `mix`: junta vozes e som em `out/NOME_audio.wav`. Precisa do `prep` e do `som`.
- `confere`: mede cada efeito (seção 8.3).
- `final`: junta o vídeo renderizado com o mix e ajusta o volume (seção 7.4).
- `confere-tempos`: compara os tempos do arquivo de dados do episódio (`src/<ep>_dados.ts`) com os do arquivo de configuração (seção 8.5).
- `quadros`: mostra o quadro de cada fala e de cada pausa (seção 6).

Sempre que regravar uma voz, rode `prep`, `som` e `mix` de novo e renderize outra vez: a duração do episódio muda com a duração das vozes.

O `som` usa os tempos gravados pelo último `prep` (`out/NOME_warp.json`). Se esse arquivo não existe, usa os tempos do arquivo TS. Se você mudar `slots`, `pausas` ou `saltos` depois do `prep`, os comandos mostram um AVISO de tempos velhos: rode o `prep` de novo.

### 8.1 Campos do arquivo de configuração

| Campo | Significado |
|---|---|
| `nome` | Nome curto do episódio. Dá nome aos arquivos em `out/`. |
| `voz_dir` | Pasta das vozes, relativa à pasta do kit. Exemplo: `vozes/meuep01`. |
| `prefixo` e `arq` | Nome dos MP3: prefixo mais número com dois dígitos. Com prefixo `L` e `arq` igual a `[1, 2, 3]`, os arquivos são `L01.mp3`, `L02.mp3` e `L03.mp3`, na ordem das falas. |
| `slots` | Início e fim de cada fala no tempo do roteiro, em segundos. Tem de bater com a lista `FALAS` do componente. |
| `fx` | Efeito de voz por fala: `interfone`, `vidro` ou `porao`. Cada lista traz a POSIÇÃO da fala em `slots`, começando em 1 (a terceira fala é 3), e não o número do arquivo em `arq`. |
| `pausas` e `saltos` | Os mesmos valores de `PAUSAS` e `SALTOS` do componente. Têm de bater. |
| `base` | Duração do roteiro, em segundos. Igual ao `BASE` do componente. |
| `pre` | Segundos antes do início do roteiro. Normalmente 0. |
| `atempo` | Velocidade aplicada às vozes (1,06 a 1,08 nos exemplos). |
| `folga` | Respiro depois de cada fala, em segundos. |
| `nivelar_falas` | Opcional. Volume, em LUFS, a que o `prep` leva cada fala depois de tratada. Os exemplos usam -16; `true` também vale -16. Evita que uma fala curta, sussurrada ou com efeito fique mais baixa que as outras. Sem este campo, o `prep` não faz esse ajuste. |
| `nivel_por_fala` | Opcional. Exceções ao `nivelar_falas`: a posição da fala em `slots`, começando em 1, e o volume em LUFS. Exemplo: `{"13": -17}` deixa a fala 13 um pouco mais baixa de propósito, e `{"4": -14}` deixa um grito mais alto. `false` no lugar do número deixa a fala sem ajuste. |
| `ts_out` | Arquivo TS que recebe os tempos extras. Exemplo: `src/meuep01_vozes.ts`. |
| `volume_cama` | Volume do arquivo de som (cama mais efeitos) na mixagem com as vozes. |
| `cama.tipo` | `tempestade`, `sala` ou `arquivo`. Com `arquivo`, a cama é um som seu: informe o caminho em `cama.arquivo` (por exemplo, `"arquivo": "sons/rua.mp3"`, relativo à pasta do kit). O som repete até cobrir o episódio; prefira um arquivo mais longo que o episódio ou que repita sem emenda. |
| `cama.final` | Instante do roteiro em que a tela de voto começa. A cama cai para menos da metade a partir daí. |
| `cama.coracao` | Batimento de coração durante a tela de voto, de `cama.final` até o fim. Ligado por padrão; use `false` para desligar. |
| `cama.abafada` | Só na tempestade: trechos `[início, fim]` em ambiente fechado. |
| `cama.segunda_camada`, `cama.subida` | Só na sala: instante em que entra uma segunda nota grave, e trecho `[início, fim]` de um tom que sobe, para tensão. |
| `cama.ganho_db` | Opcional. Sobe ou desce a cama inteira em relação aos efeitos, em dB. Valor negativo abaixa. |
| `ducking` | Opcional. `true` abaixa a cama 4 dB em volta de cada efeito de história (seção 8.3). Um número troca a quantidade de dB. Ligado nos dois exemplos. |
| `eventos` | Lista de efeitos: `[tipo, instante no tempo do roteiro, volume]`. No fim de cada um pode vir `"historia"` ou `"ambiente"` (seção 8.3). Sem a marca, o efeito conta como história. O tipo `arquivo` usa um som seu (seção 8.2). |

### 8.2 Efeitos disponíveis

| Tipo | Som | Duração |
|---|---|---|
| `toque` | Dois toques de interfone ou telefone | 0,45 s |
| `clique` | Clique seco (gancho, botão) | 0,05 s |
| `plim` | Notificação de mensagem, duas notas | 0,32 s |
| `chiado` | Chiado curto de troca de câmera | 0,16 s |
| `zumbido` | Lâmpada falhando | quarto valor do evento (padrão 0,8 s) |
| `sino` | Sino de elevador | 0,9 s |
| `batida` | Uma batida grave (porta, casco) | 0,2 s |
| `batidas` | Batidas seguidas, a cada 0,21 s | até o instante do quarto valor |
| `tique` | Estalo curto | 0,05 s |
| `impacto` | Pancada grave com cauda | 1,6 s |
| `trovao` | Estalo e ronco longo | 3 s |
| `onda` | Onda que cresce e quebra | 2,6 s |
| `splash` | Água espirrando | 0,7 s |
| `arquivo` | Um som seu (WAV, MP3 ou outro formato que o ffmpeg leia) | a do arquivo |

Tipo que não está na tabela é ignorado, com aviso.

**Som próprio.** Para um som que a tabela não tem (motor, freio, porta, sirene), use o tipo `arquivo`, com o caminho do som como quarto valor, relativo à pasta do kit: `["arquivo", 19.6, 1.0, "sons/freio.wav", "historia"]`. Com volume 1, o pico do arquivo fica no nível de um `impacto` de volume 1. O `ducking` e o `confere` tratam esse evento como os outros. Guarde os seus sons em uma pasta sua dentro do kit (por exemplo, `sons/`).

**Onde pôr um efeito de história.** Não basta o efeito caber no intervalo entre duas falas. Ele precisa de pelo menos 0,7 s de silêncio ANTES dele (melhor 1 s), contado do fim real da voz anterior, e não do fim do espaço da fala no roteiro. O motivo: o `confere` compara o efeito com os 0,7 s anteriores, e é assim que o ouvido percebe também. Se o fim da fala ainda está nesse trecho, o efeito não se destaca, por mais forte que seja. Uma `batida` de 0,2 s colocada em um intervalo de 0,4 s cabe, mas sai com contraste baixo. Planeje o roteiro já com essa folga antes de cada efeito de história; o `prep` mostra onde cada voz termina de verdade. Efeito de ambiente pode ficar em intervalo curto.

O `plim` é um som fraco: como efeito de história ele mal alcança a meta e costuma pedir a cama bem mais baixa (`ganho_db` de -9, por exemplo). Se a mensagem do celular é a virada da cena, acompanhe o `plim` com um `impacto` no mesmo instante, como o exemplo da portaria faz.

O volume de cada evento é relativo. No fim, o `som` normaliza o arquivo inteiro pelo pico mais alto. Na prática, o evento mais forte define a escala: subir o volume de um único evento muito acima dos outros abaixa todo o resto, inclusive a cama.

### 8.3 Conferir os efeitos (`confere`)

```
py ep_audio.py episodios/NOME.json confere
```

**História e ambiente.** Cada efeito tem um papel, e você marca esse papel no fim do evento:

- `"historia"`: o som é a própria informação da cena. Alguém bate na porta, o interfone toca, o impacto marca a virada, o elevador chega. Precisa ser ouvido com clareza.
- `"ambiente"`: som de interface e de clima. O clique do gancho, o aviso de mensagem, o chiado da troca de câmera, o zumbido da lâmpada, a onda, o trovão de fundo. Acompanha a imagem sem disputar atenção.

Exemplo: `["batida", 57.2, 1.0, "historia"]` e `["plim", 27.3, 1.0, "ambiente"]`.

O `confere` mede o mix (`out/NOME_audio.wav`) ou, se ele ainda não existe, o arquivo de som, e mostra os dois grupos separados. Para cada evento aparecem o instante real, o quadro, o contraste e a situação:

- Contraste: nível médio do ataque do efeito (até 0,4 s) menos o nível médio dos 0,7 s anteriores. Em repetição do mesmo efeito em menos de 0,75 s (toque e toque, batida e batida), a referência são os 0,7 s antes do primeiro.
- Meta, só para os efeitos de história: 12 dB para `impacto` e `trovao` e 9 dB para os demais.
- `ATAQUE EMBAIXO DA FALA n`: o efeito começa enquanto a fala n está tocando.
- `cauda sobre a fala n`: o efeito começa em um intervalo livre, mas o final dele entra na fala n. É aceitável em efeito longo.

Efeito de ambiente não tem meta: o contraste dele aparece só para você conferir que não está alto demais.

Para subir o contraste de um efeito de história, nesta ordem:

1. Se ele não está preso a nada que se vê na imagem, mude o instante para um intervalo entre falas. Se está preso à imagem (a mão que bate, o clarão do raio), não mude: a sincronia com o vídeo vale mais que a meta.
2. Ligue `"ducking": true`. A cama desce 4 dB de 0,8 s antes de cada efeito de história até o fim do ataque dele.
3. Baixe a cama inteira com `"ganho_db"` dentro de `cama` (por exemplo, -5).
4. Suba o volume do evento. Faça isso por último e com parcimônia: o `som` normaliza pelo evento mais forte.
5. Baixe o volume de um efeito de ambiente que esteja logo antes.

Depois rode `som`, `mix` e `confere` de novo. Confira nas duas situações: só o arquivo de som (`confere out/NOME_som.wav`) e o mix com as vozes.

Quando o ataque de um efeito de história coincide com o começo de uma fala, por estar preso à imagem, a medida no mix mistura o efeito com a voz e deixa de valer como contraste. Nesse caso confira o efeito no arquivo de som e ouça o trecho: a fala tem de continuar clara.

**O exemplo como referência de mixagem.** O `episodios/cristal01.json` já vem mixado por estas regras: cada evento marcado como história ou ambiente, `ducking` ligado e a cama da sala baixada em 4 dB. Os sons da física (batidas, quiques, quedas e passos) entram sozinhos pelo arquivo `out/cristal01_fisica.json` e contam como ambiente.

### 8.4 Volume final (`final`)

```
py ep_audio.py episodios/NOME.json final
```

Junta `out/NOME_video.mp4` (a renderização, sem som) com `out/NOME_audio.wav` (o mix) e grava `out/NOME_final.mp4`. O comando mede o mix, aplica ganho e limitador até o volume ficar em -14 LUFS (faixa aceita de -14,5 a -13,5) com pico real de no máximo -1,5 dBTP, e imprime o que mediu no arquivo pronto: LUFS, pico real, quadros do vídeo e duração do áudio. Não usa compressor e não corta o vídeo.

Para outros nomes de arquivo, informe os três caminhos: `final VIDEO.mp4 AUDIO.wav SAIDA.mp4`.

Se aparecer o aviso de que o limitador está segurando muitos dB, a mixagem tem efeitos muito mais fortes que as vozes: baixe o volume dos eventos mais fortes e repita `som`, `mix` e `final`. Se aparecer o aviso de que vídeo e áudio têm durações diferentes, as vozes mudaram depois da renderização: rode `prep`, `som` e `mix`, renderize de novo e repita o `final`.

### 8.5 Tempos em dois lugares (`confere-tempos`)

Os mesmos tempos vivem em dois arquivos: no arquivo de dados do episódio, `src/<ep>_dados.ts` (`FALAS`, `PAUSAS`, `BASE`, `VOTO`) e no arquivo de configuração (`slots`, `pausas`, `saltos`, `base`, `cama.final`). Se eles divergirem, nada quebra: a legenda apenas sai fora da voz. **Toda vez que mexer em um tempo, mexa nos dois arquivos** e confira:

```
py ep_audio.py episodios/NOME.json confere-tempos
```

O comando lê o arquivo de dados que importa os tempos de voz do episódio e diz, linha por linha, o que não bate. Também compara a duração com a do último `prep` e com a do vídeo já renderizado, se ele existir. Ele lê o formato dos exemplos: `fala(início, fim, ...)` com números escritos, `{ b: ..., extra: ... }`, `const BASE = número;` e o voto como `q={Math.round(frame - S(VOTO))}`. Se o seu TSX escrever um tempo como conta ou variável, o comando avisa que não conseguiu ler aquele item e não o confere: nesse caso, confira à mão.

Depois de mudar `slots`, `pausas` ou `saltos`, rode o `prep` de novo: os números de quadro mudam.

### 8.6 Sons da física

`node sons_da_fisica.mjs episodios/<ep>.json` roda a física do episódio e grava `out/<ep>_fisica.json`: uma `batida` para cada caixa ou objeto que bate (mais forte quanto mais rápido e mais pesado), um `quique` para cada bola, um `baque` para cada personagem que cai no chão e um `passo` para cada passo de quem anda ou corre. O `som` junta esses sons no instante real em que acontecem. No json do episódio, `"sons_da_fisica": false` desliga e `"volume_fisica"` (padrão 1) sobe ou desce todos juntos. Os tipos `quique`, `baque` e `passo` também podem ser usados à mão em `eventos`.

## 9. Passo a passo de um episódio novo

1. **Dados**: `src/<ep>_dados.ts` (copie a estrutura de `src/cristal01_dados.ts`): `BASE`, `VOTO`, `PAUSAS`, `FALAS` e `CENA`, e no fim `export const TEMPO = criaTempo(FALAS, EXTRAS, BASE, PAUSAS);`.
2. **Desenho**: `src/<Ep>.tsx` (copie a estrutura de `src/Cristal01.tsx`): `VISUAIS`, `CAMERA`, fundo, etiquetas, legenda e voto. Exporte o componente e `DUR_<EP> = TEMPO.quadros`.
3. **Registro**: `src/<ep>_vozes.ts` com `export const EXTRAS: number[] = [];` e duas linhas no `src/Root.tsx`.
4. **Som**: `episodios/<ep>.json` (copie `episodios/cristal01.json`: `slots` iguais às falas, `base`, `cama.final` igual a `VOTO`) e a pasta `vozes/<ep>/`.
5. **Conferir**: `npx tsc --noEmit`, `py ep_audio.py episodios/<ep>.json confere-tempos` e `node sons_da_fisica.mjs episodios/<ep>.json` (leia os avisos da física).
6. **Quadros**: tire quadros dos momentos de ação e de cada fala: `npx remotion still src/index.ts <Id> out/<ep>_q<N>.png --frame=<N>` (quadro = segundos x 30). Confira: ninguém fora da tela, ninguém escondido atrás de móvel, legenda sem cobrir rosto, objeto voando para o lado certo.
7. **Vozes**: `episodios/<ep>_falas.json` e `gerar_vozes.py` (com o sim da pessoa para os créditos), depois `py ep_audio.py episodios/<ep>.json prep`.
8. **Som**: `node sons_da_fisica.mjs episodios/<ep>.json`, depois `som`, `mix` e `confere`.
9. **Render**: `npx remotion render src/index.ts <Id> out/<ep>_video.mp4 --concurrency=2` e `py ep_audio.py episodios/<ep>.json final`.

As folhas de fotos (personagens, expressões, roupas e cenários) saem com `npx remotion still src/index.ts folha-personagens out/fotos/folha-personagens.png` (troque o nome: `folha-expressoes`, `folha-poses`, `folha-casa`, `folha-rua`, `folha-natureza`).

## 10. Cuidados com o computador

- Renderização e transcrição são tarefas pesadas. Rode uma de cada vez.
- Mantenha pelo menos 3 GB livres em disco. Confira antes de renderizar: com o disco quase cheio, a renderização falha ou o computador fica instável.
- Em computador com 16 GB de memória, renderize com `--concurrency=2`.
- A pasta `out/` guarda arquivos intermediários e pode ser apagada quando o episódio estiver pronto. Guarde os vídeos finais e as vozes em outro lugar.

## 11. Lições de qualidade

- **Plano**: dois ou três personagens no quadro com zoom 250 a 300; o momento da ação física em plano um pouco mais fechado (300 a 360), com a câmera parada antes de a coisa acontecer.
- **Leitura**: a ação que vira a história precisa de 1 segundo inteiro de tela, sem legenda nova ao mesmo tempo.
- **Reação**: depois de cada coisa que cai ou bate, uma reação de cara (`susto`, `risada`) em até meio segundo.
- **Física crível**: nada de empurrão fraco para coisa pesada nem objeto que some. Se algo precisa sair de cena, ele sai andando, rolando ou é levado.
- **Cores**: personagem contra fundo claro com roupa saturada; dois personagens nunca com a mesma cor de camisa.
