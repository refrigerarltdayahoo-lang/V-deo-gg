# Fábrica 2D v3: instalação e uso pelo terminal (para curiosos)

O jeito normal de usar o kit é o do `LEIA-ME.html`: você abre a pasta do kit na aba Code do app do Claude, escreve "começar" e o Claude instala e faz tudo. Este guia é para quem prefere fazer à mão, pelo terminal, ou quer entender o que o Claude está fazendo.

A Fábrica 2D v3 é um projeto em Remotion para produzir episódios animados verticais em primeira pessoa: câmera olho de peixe, mãos em primeiro plano, legenda com cor por personagem, celular, câmeras de segurança e tela de voto. Não usa gerador de vídeo por IA. Cada cena é desenhada por código, então o episódio sai igual a cada renderização. Funciona no Windows e no Mac.

## 1. O que vem na pasta

| Pasta ou arquivo | O que é |
|---|---|
| `src/motor/` | O motor: física (`fisica.ts`), tempo, câmera, personagem com cara de 3D e o palco que desenha tudo. |
| `src/cena/` | Os desenhos prontos (móveis, objetos, rua, natureza) e os fundos (céu, parede, chão, cidade). |
| `src/cristal01_dados.ts` e `src/Cristal01.tsx` | O exemplo O Cristal: os dados (falas, física, ações) e o desenho. |
| `src/Catalogo.tsx` | As folhas de fotos (personagens, expressões, poses, casa, rua, natureza). |
| `episodios/` | A configuração de áudio do exemplo (`cristal01.json`) e a lista de falas para as vozes (`cristal01_falas.json`). |
| `vozes/` | As receitas de voz (`receitas.json`) e a pasta das vozes do exemplo. |
| `ep_audio.py`, `gerar_vozes.py`, `sons_da_fisica.mjs` | Som e mixagem, vozes pelo ElevenLabs e sons da física (batidas, quiques, quedas, passos). |
| `para_curiosos/` | Este guia e o manual completo de como fazer um episódio. |
| `CLAUDE.md` e `.claude/` | As instruções que o Claude segue. |

O exemplo: O Cristal (comédia com suspense), composição `Cristal01`, 27 segundos.

## 2. O que o kit não traz

- Os arquivos de voz. Cada comprador gera as suas, com o roteiro e a receita do manual. Sem as vozes, os exemplos renderizam com a imagem e o tempo corretos e com o áudio de cama e efeitos, sem falas.
- A assinatura do Claude e o serviço de voz por IA. São contratados à parte.
- Promessa de alcance, visualizações, seguidores ou renda. O kit é uma ferramenta de produção.

## 3. Requisitos

- Computador com Windows 10 ou 11, ou macOS.
- 16 GB de memória recomendados e cerca de 3 GB livres em disco.
- Internet durante a instalação.
- Node, Python 3 e ffmpeg, todos gratuitos. A seção 4 mostra como instalar cada um no Windows e no Mac.
- Para criar episódios próprios: um plano pago do Claude (Pro, Max, Ultra, Team ou Enterprise) e um serviço de voz por IA que gere MP3. O kit já vem pronto para o ElevenLabs (seção 7).

Versões recomendadas: Node na versão LTS (é a que os comandos da seção 4 instalam), Python 3.9 ou mais novo e uma versão recente do ffmpeg.

## 4. Instalação

Siga a seção do seu sistema. Os dois caminhos chegam ao mesmo ponto: o kit instalado e pronto para renderizar o exemplo da seção 5.

O `ep_audio.py` usa apenas a biblioteca padrão do Python. Não há nada para instalar com o `pip` (veja o `requirements.txt`).

### 4.1 No Windows

Todos os comandos são digitados no PowerShell, que já vem no Windows.

1. Descompacte o kit. Clique com o botão direito no arquivo ZIP, escolha **Extrair Tudo**, troque o destino sugerido por `C:\fabrica-2d-v3` e clique em **Extrair**. O kit fica na pasta `C:\fabrica-2d-v3` (se o Windows pedir permissão de administrador, clique em Continuar). Prefira esse lugar: um caminho curto e sem espaço evita erro, e pastas sincronizadas com o OneDrive (em muitos computadores, Documentos e Área de Trabalho) atrapalham a instalação.
2. Abra o PowerShell na pasta do kit. Abra a pasta `C:\fabrica-2d-v3` no Explorador de Arquivos, clique na barra de endereço, digite `powershell` e pressione Enter. A janela que abrir já está dentro da pasta do kit: a linha começa com `PS C:\fabrica-2d-v3>`.
3. Instale o Node, o Python e o ffmpeg, um comando por vez:

```
winget install OpenJS.NodeJS.LTS
winget install Python.Python.3.12
winget install Gyan.FFmpeg
```

Se o winget pedir para aceitar os termos, digite `Y` e pressione Enter. Se o Windows pedir permissão para o instalador fazer alterações, clique em Sim. Se o PowerShell disser que `winget` não é reconhecido, instale o Instalador de Aplicativo (App Installer) pela Microsoft Store e repita este passo.

4. Feche o PowerShell e abra de novo na pasta do kit, como no passo 2. Os programas recém-instalados só aparecem em uma janela nova.
5. Confira. Cada comando deve responder com um número de versão:

```
node -v
py --version
ffmpeg -version
```

6. Libere o PowerShell para rodar o npm. Isso é feito uma vez só e vale apenas para o seu usuário:

```
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force
```

7. Instale as dependências do projeto:

```
npm install
```

Na primeira instalação o tempo depende da internet e pode chegar a alguns minutos. A pasta `node_modules` fica com cerca de 250 MB. Ao final, o npm pode mostrar avisos como `10 high severity vulnerabilities` e uma nota sobre scripts de instalação. Esses avisos não impedem a instalação nem a renderização: eles se referem a uma biblioteca usada internamente pelo Remotion. Não rode `npm audit fix --force`, que troca versões das dependências e pode quebrar o projeto.

8. Baixe o navegador que o Remotion usa para renderizar (cerca de 100 MB, só uma vez):

```
npx remotion browser ensure
```

Pronto. Siga para a seção 5 e use os comandos marcados "No Windows".

### 4.2 No Mac

Todos os comandos são digitados no aplicativo Terminal (Applications > Utilities > Terminal).

1. Instale o Homebrew, um instalador de programas para o Mac, se ainda não tiver: acesse brew.sh, copie o comando de instalação que aparece na página, cole no Terminal e siga as instruções. Ao terminar, feche e abra o Terminal.
2. Instale o Node, o Python e o ffmpeg:

```
brew install node python ffmpeg
```

3. Confira. Cada comando deve responder com um número de versão:

```
node -v
python3 --version
ffmpeg -version
```

Se algum responder `command not found`, feche e abra o Terminal e tente de novo.

4. Descompacte o arquivo ZIP com dois cliques, de preferência no disco interno do computador (HD externo e pendrive costumam quebrar a instalação). Ele cria a pasta `FABRICA_2D_V3`, que é a pasta do kit.
5. No Terminal, entre na pasta do kit: digite `cd` seguido de um espaço, arraste a pasta `FABRICA_2D_V3` para a janela do Terminal e pressione Return.
6. Instale as dependências do projeto:

```
npm install
```

Na primeira instalação o tempo depende da internet e pode chegar a alguns minutos. A pasta `node_modules` fica com cerca de 250 MB. Os avisos de `vulnerabilities` que o npm pode mostrar no final não impedem a instalação nem a renderização. Não rode `npm audit fix --force`.

7. Baixe o navegador que o Remotion usa para renderizar (cerca de 100 MB, só uma vez):

```
npx remotion browser ensure
```

Pronto. Siga para a seção 5 e use os comandos marcados "No Mac".

### 4.3 Se der erro

1. **`node`, `py`, `ffmpeg` ou `npm` "não é reconhecido"** logo depois do winget: feche o PowerShell e abra de novo na pasta do kit (passo 4 da seção 4.1). O Windows só enxerga um programa recém-instalado em uma janela nova. Se continuar, reinicie o computador e confira de novo.
2. **O PowerShell bloqueia o npm** com uma mensagem como "o arquivo npm.ps1 não pode ser carregado porque a execução de scripts foi desabilitada neste sistema": rode o comando abaixo, que libera os scripts só para o seu usuário, e repita o comando que falhou.

```
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force
```

3. **Caminho com espaço.** Se a pasta do kit está em um caminho com espaço (por exemplo, `C:\Users\Maria Silva\Downloads\FABRICA_2D_V3`) e um comando diz que não encontra o arquivo ou a pasta, ponha o caminho entre aspas duplas: `cd "C:\Users\Maria Silva\Downloads\FABRICA_2D_V3"`. O jeito mais simples é usar a pasta `C:\fabrica-2d-v3` do passo 1.

No Mac, se um comando responder `command not found`, feche e abra o Terminal.

Se o erro continuar, fale com o suporte pelo contato que veio na sua compra e mande o texto inteiro da mensagem de erro ou um print da tela.

## 5. Renderizar o exemplo

Na pasta do kit:

```
npx remotion render src/index.ts Cristal01 out/cristal01_video.mp4 --concurrency=2
```

São 810 quadros (27 segundos). Em um notebook comum leva de 2 a 6 minutos. Depois, os sons da física, o som e a junção:

No Windows:

```
node sons_da_fisica.mjs episodios/cristal01.json
py ep_audio.py episodios/cristal01.json som
ffmpeg -y -i out/cristal01_video.mp4 -i out/cristal01_som.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k out/cristal01_exemplo.mp4
```

No Mac, troque `py` por `python3`.

### Ver um quadro isolado

```
npx remotion still src/index.ts Cristal01 out/quadro.png --frame=420
```

O número do quadro é o segundo vezes 30. As folhas de fotos saem do mesmo jeito: `npx remotion still src/index.ts folha-personagens out/fotos/folha-personagens.png` (e `folha-expressoes`, `folha-poses`, `folha-casa`, `folha-rua`, `folha-natureza`).

### Pré-visualizar no navegador

```
npm run studio
```

## 6. Fazer um episódio próprio com o Claude

Abra a pasta do kit no Claude (aba Code) e escreva `quero fazer um episódio`. O Claude faz até 5 perguntas, mostra o roteiro e faz o resto. Para fazer sem o Claude, siga o `para_curiosos/MANUAL_COMO_FAZER_EPISODIO.md` (seção 9).

## 7. Vozes

### 7.1 Automático, pelo ElevenLabs

Crie o arquivo `.env` na pasta do kit com a linha `ELEVENLABS_API_KEY=sua_chave` e rode `py gerar_vozes.py falas episodios/cristal01.json` (mostra quanto vai gastar) e depois o mesmo comando com `--sim`. O exemplo usa as vozes `mulher_madura`, `rapaz` e `homem_maduro` (3 vozes, o limite do plano grátis).

### 7.2 Manual, em qualquer serviço de voz

1. Abra `ROTEIROS/ROTEIRO_CRISTAL.md`. Cada linha da tabela é um arquivo de voz.
2. Gere cada fala com a voz do personagem, sem efeito.
3. Salve os MP3 como `vozes/cristal01/C01.mp3` a `C09.mp3`.
4. Rode, nesta ordem: `py ep_audio.py episodios/cristal01.json prep`, `node sons_da_fisica.mjs episodios/cristal01.json`, `py ep_audio.py episodios/cristal01.json som`, `mix`, `confere`, renderize de novo e rode `final`.

## 8. Erros comuns e o que fazer

Nos comandos desta tabela, use `py` no Windows e `python3` no Mac.

| O que aparece | O que fazer |
|---|---|
| `node`, `npm`, `py`, `python3` ou `ffmpeg` "não é reconhecido" (Windows) ou `command not found` (Mac) | O programa não está instalado ou o terminal não foi reaberto. Refaça a instalação da seção 4 e feche e abra o terminal. Veja também a seção 4.3. |
| O PowerShell diz que a execução de scripts foi desabilitada | Rode o comando do item 2 da seção 4.3. |
| `npm install` para com erro de rede | Confira a internet e rode `npm install` de novo. Não rode como administrador e não use `sudo`. |
| Erro ao baixar o navegador na primeira renderização | Rode `npx remotion browser ensure` com a internet funcionando. |
| `NÃO FOI POSSÍVEL CONTINUAR` com a lista de arquivos de voz que faltam | O comando `prep` ou `mix` não encontrou as vozes. Gere os MP3, salve na pasta indicada na mensagem, com os nomes indicados, e rode de novo. Sem as vozes, use apenas o comando `som`. |
| `Falta o arquivo out/..._som.wav` | Rode o comando `som` antes do `mix`. |
| `Não consegui gravar ...` | O arquivo está aberto em outro programa, como um player de vídeo ou de áudio. Feche e rode de novo. |
| `AVISO: os tempos em out/..._warp.json ... NÃO batem mais` | O arquivo de configuração mudou depois do último `prep`. Rode `prep` de novo e depois `som` e `mix`. |
| `AVISO: vídeo e áudio diferem` no comando `final` | As vozes mudaram depois da renderização. Rode `prep`, `som` e `mix`, renderize de novo e repita o `final`. |
| O vídeo final está baixo ou alto demais | Use o comando `final` da seção 7 em vez da junção simples da seção 5. |
| O vídeo renderizado não tem som | É o esperado: a renderização gera só a imagem. Junte o áudio com o comando `ffmpeg` da seção 5 (exemplo sem vozes) ou com o comando `final` da seção 7. |
| A legenda não acompanha a voz | As vozes foram trocadas depois do último `prep`, ou os tempos do episódio e do arquivo de configuração não batem. Rode `py ep_audio.py episodios/NOME.json confere-tempos` (no Mac, `python3` no lugar de `py`), corrija o que ele apontar, rode `prep`, `som` e `mix` de novo e renderize outra vez. |
| A renderização fica muito lenta ou o computador trava | Feche outros programas e confira o espaço em disco. Se persistir, renderize com um núcleo: `npx remotion render src/index.ts Cristal01 out/cristal01_video.mp4 --concurrency=1`. |
| Tela vermelha no Studio ou erro de TypeScript em um episódio novo | Copie a mensagem inteira para o Claude e peça a correção. Os exemplos do kit não devem apresentar esse erro. |
| As letras aparecem com outra fonte | A pasta `public/fontes/` precisa estar dentro da pasta do kit, com os dois arquivos `.woff2`. Descompacte o ZIP de novo. |
| Um emoji aparece como um quadrado vazio | O emoji é mais novo que a fonte de emoji do sistema. Troque por um emoji comum (seção 2.5 do manual). |
| `No space left on device` ou disco cheio | Libere espaço. A pasta `out/` pode ser apagada: ela guarda apenas arquivos gerados. |

## 9. Bom saber

- O tempo de renderização depende do computador e do tamanho do episódio.
- A fonte das legendas vem dentro do kit, então as letras são as mesmas no Windows e no Mac. Os emojis (tela de voto e celular) usam a fonte de emoji do sistema, por isso o desenho deles muda um pouco de um sistema para o outro.
- Com as suas vozes, a duração do episódio e o resultado do som dependem dos arquivos que você gerar. Os comandos `prep`, `confere` e `final` mostram os números para você conferir.
- Os dois exemplos já vêm mixados pelas regras de som do manual e servem de referência de mixagem. A seção 7.3 do manual lista os poucos efeitos que ficam abaixo da meta por estarem presos à imagem, e explica por quê.
- A qualidade do episódio novo depende do roteiro e da sua direção. O manual reúne as lições que aprendemos, mas não substitui a revisão de cada quadro.

## 10. Licença

O uso do kit segue o arquivo `LICENCA.md`. Em resumo: o kit é para uso próprio do comprador, os vídeos que você produzir são seus, e não é permitido revender nem redistribuir o kit. O Remotion tem licença própria: é gratuito para pessoa física e para empresa de até 3 pessoas.
