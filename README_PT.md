# くちげんか＝KUCHIGENKA, Squabble, 斗嘴

[日本語](README.md) | [English](README_EN.md) | [中文](README_CN.md) | [Español](README_ES.md) | Português | [Français](README_FR.md) | [العربية](README_AR.md)

Um aplicativo que joga um mesmo tema para várias IAs e deixa que elas discutam, num bate-boca sem fim. Tudo o que há nele é o `kuchigenka.py`, o script que conduz o debate. Um ladrão de tempo.

**Como funciona**

1. Rodada 0: todas respondem sem ver as outras respostas.
2. Da rodada 1 em diante: todas leem as respostas da rodada anterior e escrevem `KEEP` (manter) ou `CHANGE` (mudar), com os motivos.
3. Todas as respostas, e quem mudou de ideia e quando, ficam salvas em um único arquivo Markdown.

As respostas de uma mesma rodada não são mostradas às outras participantes. Em todas as rodadas, cada prompt começa com o texto completo do [AGENTS.md](AGENTS.md). O AGENTS.md está em japonês; os prompts do script estão em inglês e pedem respostas no idioma da pergunta.

**Por que tanto trabalho?**

Para evitar a ancoragem: o primeiro número ou a primeira opinião que você vê vira uma âncora e puxa para si o seu julgamento posterior. Em um experimento, as pessoas viram uma roda da fortuna antes de responder qual porcentagem dos países-membros da ONU é africana. A mediana das respostas foi de 25% entre quem viu o número 10 e de 45% entre quem viu o 65 ([Tversky & Kahneman, 1974](https://doi.org/10.1126/science.185.4157.1124)).

Com as IAs também acontece, e um estudo relata que soluções simples, como mandar o modelo ignorar a dica, não foram suficientes ([Lou & Sun, 2024](https://arxiv.org/abs/2412.06593)). Por isso não nos limitamos a pedir que não se deixem influenciar: escondemos as respostas da mesma rodada. Mesmo assim, as respostas da rodada anterior e o AGENTS.md ainda podem influenciá-las. Não medimos o quanto isso reduz a ancoragem.

**Exemplos**

- [um bate-boca a quatro: "A guerra Kinoko–Takenoko"](https://claude.ai/artifact/MdbkSamtGJza1RuE57k54f), a clássica rixa japonesa entre dois doces de chocolate: os em forma de cogumelo contra os em forma de broto de bambu (texto completo da rodada 0 e de mais duas rodadas; desculpe, está em japonês; クロ = Claude, ジェム = Gemini, チャッピー = ChatGPT, クエ = Qwen)
- [um bate-boca a quatro: "O que você acha que é o 'DNA' de um robô com IA?"](https://claude.ai/artifact/9tedoUGmkmtKb7VoqeCEN3) (texto completo da rodada 0 e de mais duas rodadas; também em japonês)
- [um bate-boca a quatro: "Dois robôs com IA se conhecem e se casam: o que isso quer dizer?"](https://claude.ai/artifact/HEvRDpixH69Uri2LLkvrCC) (texto completo da rodada 0 e de mais duas rodadas; também em japonês)
- [um duelo de mangá a dois: "O que mais importa em um mangá: o desenho ou a história?"](https://claude.ai/artifact/8RiUcUXunaGRWZcyxhTSkX) (seis mangás desenhados por Claude e Gemini, e o texto completo dos argumentos; também em japonês)

**Participantes**

| Nome | Requisitos |
|---|---|
| `claude` | Claude Code CLI (`claude`) com login feito, e `bwrap` |
| `gemini` | Antigravity CLI (`agy`) com login feito |
| `chatgpt` | Codex CLI (`codex`) com login feito |
| uma IA local (opcional, só uma) | `llama-server`, do llama.cpp, e um modelo GGUF que ele consiga rodar |

**IA local**

Você pode incluir uma IA local, a que quiser. A única dependência é o `llama-server`, do [llama.cpp](https://github.com/ggml-org/llama.cpp).

1. Obtenha o `llama-server` (uma versão recente que tenha a opção `-lzm`). Se for compilar, instale antes o `libssl-dev` (no Ubuntu; sem ele, o resultado não consegue baixar modelos).
2. No [Hugging Face](https://huggingface.co/models?library=gguf), escolha um repositório que tenha arquivos GGUF, de um tamanho que caiba na memória do seu PC.
3. Execute o script com `--local <dono>/<repositório>:<quantização>`. Se o modelo ainda não estiver no seu PC, ele será baixado sem perguntar (30,9 GB no exemplo abaixo).

```bash
python kuchigenka.py question.md --local unsloth/Qwen4-35B-A3B-GGUF:UD-Q3_K_XL --local-args="--reasoning off --temp 0.7 --top-p 0.8 --top-k 20 --min-p 0 --presence-penalty 1.5"
```

Também testamos o `third-intelligence/edama-petit-0.1-31b-a3b-gguf:Q4_0` e o pequeno `unsloth/Qwen3.5-4B-GGUF:Q4_K_M`. O `--local` também aceita um arquivo `.gguf` do seu PC ou a URL de um `llama-server` em execução. Se o `llama-server` não estiver no PATH, informe o local com `--llama-server`.

Se aparecer `(cut off: …)` ou `(no reply: … 400 …)` no log, o tamanho do contexto pode ser insuficiente. Aumente-o, por exemplo com `--local-args="-c 65536"` (o padrão é 32768).

**Uso**

```bash
python kuchigenka.py question.md --n-rounds 2
```

Escreva sua pergunta em `question.md`. Por padrão, participam três: `claude`, `gemini` e `chatgpt`. Para escolher só algumas, use `--only claude gemini`; para incluir uma IA local, `--local`. O nível de raciocínio do ChatGPT é `high` por padrão (mude com `--chatgpt-effort`).

**Quando você pedir desenhos**

Os desenhos ficam nas pastas de trabalho, e na rodada seguinte todas recebem os caminhos dos arquivos (a IA local não consegue vê-los). Desenhar leva tempo, então aumente o limite para algo como `--timeout 1200`. O Claude desenha em SVG; se você tiver um `ffmpeg` compilado com librsvg, ele converte os próprios desenhos para PNG e os revisa antes de responder.

**Avisos**

- O download automático com `--local` só foi verificado com o Qwen3.5-4B (2026-12-24).
- Só foi testado em um PC com Linux: Intel Lunar Lake (Core Ultra 7 258V) com 32 GB de memória (2026-12-24).
- Uma IA local acaba com a bateria muito rápido. Em um notebook, recomendamos ligar na tomada.
- As participantes podem ler arquivos do seu PC e executar comandos. Só coisas como as respostas da mesma rodada ficam escondidas delas; isso não protege o resto do seu PC.

Licença: [Apache 2.0](LICENSE)
