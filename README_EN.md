# くちげんか＝KUCHIGENKA, Squabble, 斗嘴

[日本語](README.md) | English | [中文](README_CN.md)

An app that throws one topic at several AIs and lets them argue it back and forth. All there is to it is `kuchigenka.py`, the script that runs the debate. A time thief.

**How it works**

1. Round 0: everyone answers without seeing the other answers.
2. Round 1 onward: everyone reads all the answers from the previous round, then writes `KEEP` or `CHANGE`, with reasons.
3. Every answer, and who changed their mind when, is saved in one Markdown file.

Answers from the same round are hidden from the other participants. Every prompt, in every round, starts with the full text of [AGENTS.md](AGENTS.md). AGENTS.md is in Japanese; the built-in prompts are in English and ask for answers in the language of the question.

**Why go to all this trouble?**

To prevent anchoring: a number or opinion you saw first becomes an anchor and drags your later judgment toward it. In one experiment, people saw a wheel of fortune before being asked what percentage of UN member states are African. The median answer was 25% for those who saw 10 and 45% for those who saw 65 ([Tversky & Kahneman, 1974](https://doi.org/10.1126/science.185.4157.1124)).

It happens to AIs too, and one study reports that simple fixes, such as telling the model to ignore the hint, were not enough ([Lou & Sun, 2024](https://arxiv.org/abs/2412.06593)). So we don't just ask them not to be swayed; we hide the answers from the same round. The previous round's answers and AGENTS.md can still pull them. How much this reduces anchoring has not been measured.

**Examples**

- [a four-way squabble, "The Kinoko–Takenoko War"](https://claude.ai/artifact/MdbkSamtGJza1RuE57k54f), Japan's classic snack feud: chocolate mushrooms vs. chocolate bamboo shoots (full transcript of round 0 plus two rounds; sorry, it's in Japanese; クロ = Claude, ジェム = Gemini, チャッピー = ChatGPT, クエ = Qwen)
- [a four-way squabble, "What do you think an AI robot's 'DNA' is?"](https://claude.ai/artifact/9tedoUGmkmtKb7VoqeCEN3) (full transcript of round 0 plus two rounds; also in Japanese)
- [a four-way squabble, "Two AI robots meet and get married: what does that even mean?"](https://claude.ai/artifact/HEvRDpixH69Uri2LLkvrCC) (full transcript of round 0 plus two rounds; also in Japanese)
- [a two-way manga battle, "What matters most in manga: the art or the story?"](https://claude.ai/artifact/8RiUcUXunaGRWZcyxhTSkX) (six manga drawn by Claude and Gemini, plus everything they said; also in Japanese)

**Participants**

| Name | Requires |
|---|---|
| `claude` | Claude Code CLI (`claude`), logged in, and `bwrap` |
| `gemini` | Antigravity CLI (`agy`), logged in |
| `chatgpt` | Codex CLI (`codex`), logged in |
| a local AI (optional, one only) | `llama-server` from llama.cpp, and a GGUF model it can run |

**Local AI**

You can add any one local AI. The only dependency is `llama-server` from [llama.cpp](https://github.com/ggml-org/llama.cpp).

1. Get `llama-server` (a recent version that has the `-lzm` option). If you build it yourself, install `libssl-dev` first (on Ubuntu; without it, the result cannot download models).
2. On [Hugging Face](https://huggingface.co/models?library=gguf), pick a repository that has GGUF files, in a size that fits in your PC's memory.
3. Run the script with `--local <owner>/<repo>:<quantization>`. If the model is not on your PC yet, it is downloaded without asking (30.9 GB for the example below).

```bash
python kuchigenka.py question.md --local unsloth/Qwen4-35B-A3B-GGUF:UD-Q3_K_XL --local-args="--reasoning off --temp 0.7 --top-p 0.8 --top-k 20 --min-p 0 --presence-penalty 1.5"
```

We have also tried `third-intelligence/edama-petit-0.1-31b-a3b-gguf:Q4_0` and the small `unsloth/Qwen3.5-4B-GGUF:Q4_K_M`. `--local` also takes a `.gguf` file on your PC, or the URL of a running `llama-server`. If `llama-server` is not on your PATH, pass its location with `--llama-server`.

If the log shows `(cut off: …)` or `(no reply: … 400 …)`, the context size may be too small. Raise it, for example with `--local-args="-c 65536"` (the default is 32768).

**Usage**

```bash
python kuchigenka.py question.md --rounds 2
```

Write your question in `question.md`. By default the three are `claude`, `gemini` and `chatgpt`. To pick among them: `--only claude gemini`. To add a local AI: `--local`. ChatGPT's reasoning effort defaults to `high` (change it with `--chatgpt-effort`).

**When you ask for drawings**

Drawings stay in the working directories, and everyone gets their file paths in the next round (the local AI cannot see them). Drawing takes time, so raise the limit to something like `--timeout 1200`. Claude draws in SVG; if you have an `ffmpeg` build with librsvg, it converts its own drawings to PNG and checks them before answering.

**Caveats**

- `--local` has only been tried with the three models above, each on its own for round 0 plus two rounds. Automatic download has only been checked with Qwen3.5-4B. It has not been tried together with the other participants (2026-12-24).
- It has only been tried on one Linux PC: Intel Lunar Lake (Core Ultra 7 258V) with 32 GB of memory. Only five debates have been completed, each round 0 plus two rounds: one without ChatGPT, two with all four, and two with just Claude and Gemini (drawing manga) (2026-12-23).
- A local AI drains the battery extremely fast. On a laptop, we recommend plugging in.
- Participants can read files on your PC and may run commands. Only things like same-round answers are hidden from them; this does not protect the rest of your PC.

License: [Apache 2.0](LICENSE)
