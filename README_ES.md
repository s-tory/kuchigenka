# くちげんか＝KUCHIGENKA, Squabble, 斗嘴

[日本語](README.md) | [English](README_EN.md) | [中文](README_CN.md) | Español | [Português](README_PT.md) | [Français](README_FR.md) | [العربية](README_AR.md)

Una aplicación que lanza un mismo tema a varias IA y las deja discutir, dale que te pego. Todo lo que hay dentro es `kuchigenka.py`, el script que dirige el debate. Un ladrón de tiempo.

**Cómo funciona**

1. Ronda 0: todas responden sin ver las demás respuestas.
2. A partir de la ronda 1: todas leen las respuestas de la ronda anterior y escriben `KEEP` (mantener) o `CHANGE` (cambiar), con sus razones.
3. Todas las respuestas, y quién cambió de opinión y cuándo, quedan guardadas en un único archivo Markdown.

Las respuestas de una misma ronda no se muestran a las demás participantes. En todas las rondas, cada prompt empieza con el texto completo de [AGENTS.md](AGENTS.md). AGENTS.md está en japonés; los prompts del script están en inglés y piden responder en el idioma de la pregunta.

**¿Por qué tanta complicación?**

Para evitar el anclaje: el primer número o la primera opinión que ves se convierte en un ancla y arrastra hacia sí tu juicio posterior. En un experimento, se mostró a los participantes una rueda de la fortuna antes de preguntarles qué porcentaje de los países miembros de la ONU son africanos. La mediana de las respuestas fue del 25 % entre quienes vieron un 10 y del 45 % entre quienes vieron un 65 ([Tversky & Kahneman, 1974](https://doi.org/10.1126/science.185.4157.1124)).

A las IA también les pasa, y un estudio señala que no bastaron remedios sencillos como pedirle al modelo que ignorara la pista ([Lou & Sun, 2024](https://arxiv.org/abs/2412.06593)). Por eso no nos limitamos a pedirles que no se dejen influir: les ocultamos las respuestas de la misma ronda. Aun así, las respuestas de la ronda anterior y AGENTS.md pueden influir en ellas. No hemos medido cuánto se reduce el anclaje.

**Ejemplos**

- [una riña a cuatro: «La guerra Kinoko–Takenoko»](https://claude.ai/artifact/MdbkSamtGJza1RuE57k54f), la clásica disputa japonesa entre dos dulces de chocolate: los que tienen forma de seta contra los que tienen forma de brote de bambú (texto completo de la ronda 0 y dos rondas más; lo sentimos, está en japonés; クロ = Claude, ジェム = Gemini, チャッピー = ChatGPT, クエ = Qwen)
- [una riña a cuatro: «¿Qué crees que es el "ADN" de un robot con IA?»](https://claude.ai/artifact/9tedoUGmkmtKb7VoqeCEN3) (texto completo de la ronda 0 y dos rondas más; también en japonés)
- [una riña a cuatro: «Dos robots con IA se conocen y se casan: ¿qué significa eso?»](https://claude.ai/artifact/HEvRDpixH69Uri2LLkvrCC) (texto completo de la ronda 0 y dos rondas más; también en japonés)
- [un duelo de manga a dos: «¿Qué es lo más importante en un manga, el dibujo o la historia?»](https://claude.ai/artifact/8RiUcUXunaGRWZcyxhTSkX) (seis mangas dibujados por Claude y Gemini, y el texto completo de sus argumentos; también en japonés)

**Participantes**

| Nombre | Requisitos |
|---|---|
| `claude` | Claude Code CLI (`claude`) con la sesión iniciada, y `bwrap` |
| `gemini` | Antigravity CLI (`agy`) con la sesión iniciada |
| `chatgpt` | Codex CLI (`codex`) con la sesión iniciada |
| una IA local (opcional, solo una) | `llama-server`, de llama.cpp, y un modelo GGUF que pueda ejecutar |

**IA local**

Puedes añadir una IA local, la que quieras. La única dependencia es `llama-server`, de [llama.cpp](https://github.com/ggml-org/llama.cpp).

1. Consigue `llama-server` (una versión reciente que tenga la opción `-lzm`). Si lo compilas tú, instala antes `libssl-dev` (en Ubuntu; sin él, el resultado no puede descargar modelos).
2. En [Hugging Face](https://huggingface.co/models?library=gguf), elige un repositorio que tenga archivos GGUF, de un tamaño que quepa en la memoria de tu PC.
3. Ejecuta el script con `--local <propietario>/<repositorio>:<cuantización>`. Si el modelo aún no está en tu PC, se descarga sin preguntar (30,9 GB en el ejemplo de abajo).

```bash
python kuchigenka.py question.md --local unsloth/Qwen4-35B-A3B-GGUF:UD-Q3_K_XL --local-args="--reasoning off --temp 0.7 --top-p 0.8 --top-k 20 --min-p 0 --presence-penalty 1.5"
```

También hemos probado `third-intelligence/edama-petit-0.1-31b-a3b-gguf:Q4_0` y el pequeño `unsloth/Qwen3.5-4B-GGUF:Q4_K_M`. `--local` también acepta un archivo `.gguf` de tu PC o la URL de un `llama-server` en marcha. Si `llama-server` no está en el PATH, indica su ubicación con `--llama-server`.

Si en el registro aparece `(cut off: …)` o `(no reply: … 400 …)`, puede que el tamaño del contexto se quede corto. Auméntalo, por ejemplo con `--local-args="-c 65536"` (el valor por defecto es 32768).

**Uso**

```bash
python kuchigenka.py question.md --n-rounds 2
```

Escribe tu pregunta en `question.md`. Por defecto participan tres: `claude`, `gemini` y `chatgpt`. Para elegir solo algunas, usa `--only claude gemini`; para añadir una IA local, `--local`. El nivel de razonamiento de ChatGPT es `high` por defecto (se cambia con `--chatgpt-effort`).

**Cuando les pidas dibujos**

Los dibujos se quedan en las carpetas de trabajo, y en la ronda siguiente todas reciben sus rutas (la IA local no puede verlos). Dibujar lleva tiempo, así que amplía el límite a algo como `--timeout 1200`. Claude dibuja en SVG; si tienes un `ffmpeg` compilado con librsvg, convierte sus propios dibujos a PNG y los revisa antes de responder.

**Advertencias**

- La descarga automática con `--local` solo se ha comprobado con Qwen3.5-4B (2026-12-24).
- Solo se ha probado en un PC con Linux: Intel Lunar Lake (Core Ultra 7 258V) con 32 GB de memoria (2026-12-24).
- Una IA local agota la batería rapidísimo. En un portátil, recomendamos enchufarlo a la corriente.
- Las participantes pueden leer archivos de tu PC y ejecutar comandos. Solo se les ocultan cosas como las respuestas de la misma ronda; esto no protege el resto de tu PC.

Licencia: [Apache 2.0](LICENSE)
