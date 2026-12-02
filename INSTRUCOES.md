# Rotina diária: quiz neon do canal Zé Milionário (@zemilux)

Todo dia às 14h (Brasília): pegar a ideia do dia em `ideias.json`, criar o Short de quiz neon,
renderizar e postar **público** no YouTube do canal pelo conector **Zapier** (app YouTube).
O código vive no branch `claude/quiz-neon` do repositório `refrigerarltdayahoo-lang/V-deo-gg`.

## Passo a passo

1. **Preparar:** `git fetch origin claude/quiz-neon && git checkout claude/quiz-neon && git pull` e depois `bash setup.sh`
   (instala pillow, numpy e imageio-ffmpeg e baixa as fontes Anton e Barlow do registro do npm para `fontes/`).
2. **Ideia do dia:** `TZ=America/Sao_Paulo date +%F`. Procure em `ideias.json` a entrada com essa `data`.
   Se não existir, ou se tiver `"feito": true`, PARE sem postar e responda "Nenhum quiz para hoje".
3. **Não repetir:** pelo Zapier (app YouTube, ação "Make API GET Request") faça GET em
   `https://www.googleapis.com/youtube/v3/playlistItems` com `part=snippet`,
   `playlistId=UU7q0cJq2JB_JmU2OEcKpI3A` e `maxResults=15`. Se algum título já contém o `titulo` da ideia,
   marque `feito` no `ideias.json`, faça commit e push e PARE sem postar.
4. **Criar o tema:** leia inteiros `quiz_base.py`, `quiz_04_despertador.py` e `quiz_05_fim_do_mes.py` e siga o mesmo padrão
   num arquivo novo `quiz_AAAAMMDD.py` (data de hoje):
   - `Quiz(nome="quiz-AAAAMMDD", ...)`. Título em 2 linhas curtas (até uns 18 caracteres cada) e a palavra-chave no `destaque`.
   - 4 raias, uma para cada item de `tipos`, na mesma ordem. Nome da raia em MAIÚSCULAS e curto (até uns 16 caracteres,
     senão encosta na etiqueta da barra).
   - Uma cena por raia: boneco palito (`esqueleto` + `boneco`, poses do `nucleo.py`) e 1 ou 2 objetos simples
     (`dn.line`, `dn.rounded_rectangle`, `dn.ellipse`, `dn.polygon`) ou os prontos do `quiz_base.py`
     (cama, criado_mudo, sofa, tv, mesa, banquinho, bandeira, zzz). Tudo entre x=300 e x=860: à direita fica o carimbo ✓/✗.
     Use `pe_no_chao` para o pé encostar no chão.
   - 3 falas por raia, curtas (até uns 28 caracteres), em MAIÚSCULAS, entre 0,35 s e 20 s, sem duas raias falando
     no mesmo segundo. Humor do dia a dia: sem palavrão, sem marca, sem pessoa real, sem notícia ou placar inventado.
   - `final` de cada raia = a frase do resultado. A raia da `virada` ganha `faixa="virada"` e é a ÚLTIMA em `ordem_revela`.
     A raia que se dá bem ganha `carimbo="v", faixa="vencedor"`; as que se dão mal, `carimbo="x"`.
   - Barra: `tag` = o que ela mede (ACORDADO, SALDO, FELICIDADE, CHANCE...) e uma curva `progresso(t)` de 0 a 100 por raia
     que conta a história; a da virada muda de repente na revelação (`degrau`).
   - `relogio(k)` = uma contagem que combina com o tema (dias, horas do dia...), 21 passos de 1 s; `sub_fim` = a frase do fim.
   - `sons_extra` opcionais: "caixa", "moeda", "alarme", "soneca", "apito", "fracasso", "festa".
5. **Conferir:** `python3 quiz_AAAAMMDD.py --quadros 1 8 15 22.5 27.5` e OLHE cada PNG em `quadros/`.
   Corrija texto saindo da tela, fala em cima do boneco, nome encostando na etiqueta, objeto em cima do carimbo,
   boneco flutuando ou atravessando objeto. Repita até ficar limpo.
6. **Renderizar:** `python3 quiz_AAAAMMDD.py` → `render/quiz-AAAAMMDD.mp4` (alguns minutos). Confira com
   `$(python3 -c "import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())") -i render/quiz-AAAAMMDD.mp4`:
   uns 30,5 s, 1080x1920 e com áudio.
7. **Publicar o arquivo para o Zapier baixar:** copie o vídeo para `videos/quiz-AAAAMMDD.mp4`, faça commit
   (junto com o `quiz_AAAAMMDD.py`) e `git push origin claude/quiz-neon`. O link direto do vídeo é
   `https://raw.githubusercontent.com/refrigerarltdayahoo-lang/V-deo-gg/refs/heads/claude/quiz-neon/videos/quiz-AAAAMMDD.mp4`
   (o repositório é público). Espere uns 30 segundos depois do push.
8. **Postar** pelo Zapier, app YouTube, ação "Upload Video" (`youtube_upload_video`; confira os campos com `inspect_zapier_actions`):
   - `title`: se o `titulo` começa com "Qual", use `<titulo> #shorts`; senão `QUAL DESSES É VOCÊ? <titulo> #shorts`.
   - `description`: `<tipo1>, <tipo2>, <tipo3> ou <tipo4>? Comenta qual desses é você 👇` + linha em branco + `#shorts #humor #quiz`.
   - `video`: o link do passo 7. `privacy_status`: `public`. `made_for_kids`: `false`. `notify_subscribers`: `true`.
     `default_language` e `default_audio_language`: `pt`. `tags`: `["qual desses é você", "quiz", "humor", "shorts"]`.
   Se o Zapier disser que não conseguiu baixar o vídeo, espere 1 minuto e tente de novo uma única vez.
9. **Registrar:** no `ideias.json`, marque a ideia com `"feito": true` e `"video_id"`. Commit com a mensagem
   `quiz AAAA-MM-DD: <titulo>` e `git push origin claude/quiz-neon`.
10. **Resposta final:** o título, o link `https://www.youtube.com/shorts/<id>` e uma linha sobre o que foi feito.

## Regras

- Se qualquer passo falhar (setup, render, publicação do arquivo, Zapier), NÃO poste nada e explique o erro na resposta final.
- Poste só o vídeo do dia, uma vez. Nunca apague, edite ou mude outro vídeo do canal.
- Não invente notícias, placares ou fatos sobre pessoas ou times reais.
