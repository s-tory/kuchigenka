# くちげんか＝KUCHIGENKA, Squabble, 斗嘴

[日本語](README.md) | English | [中文](README_CN.md)

An app that throws one topic at several AIs and lets them argue it back and forth. A time thief.

The goal is an environment where AIs can debate their way from requirements through basic design and detailed design to implementation. All that exists today is `kuchigenka.py`, the script that runs the debate.

**How it works**

1. Round 0: everyone answers without seeing the other answers.
2. Round 1 onward: everyone reads all the answers from the previous round, then writes `KEEP` or `CHANGE`, with reasons.
3. Every answer, and who changed their mind when, is saved in one Markdown file.

Answers from the same round are hidden from the other participants. Every prompt, in every round, starts with the full text of [AGENTS.md](AGENTS.md). AGENTS.md is in Japanese; the built-in prompts are in English and ask for answers in the language of the question.

**Why go to all this trouble?**

To prevent anchoring. Anchoring is when a number or opinion you saw first becomes an anchor and drags your later judgment toward it. In a famous experiment, people were shown a wheel of fortune landing on 10 or 65, then asked what percentage of UN member states are African. The median answer was 25% for those who saw 10 and 45% for those who saw 65, even though the wheel had nothing to do with the question ([Tversky & Kahneman, 1974](https://doi.org/10.1126/science.185.4157.1124)).

It happens to AIs too, and one study reports that simple fixes, such as telling the model to ignore the hint, were not enough ([Lou & Sun, 2024](https://arxiv.org/abs/2412.06593)). If the AIs spoke in turn, the first answer could anchor everyone after it. So we don't just ask them not to be swayed; we hide the answers from the same round. Everyone first answers alone, reads the others only after that, and writes at the same time in every round.

Some anchors remain. From round 1 on, everyone reads the previous round's answers and can be pulled by them. AGENTS.md, which everyone reads, can be a shared anchor as well. How much this procedure reduces anchoring has not been measured.

**Examples**

- [a four-way squabble, "What do you think an AI robot's 'DNA' is?"](https://claude.ai/artifact/9tedoUGmkmtKb7VoqeCEN3) (full transcript of round 0 plus two rounds; sorry, it's in Japanese; クロ = Claude, ジェム = Gemini, チャッピー = ChatGPT, クエ = Qwen)
- [a four-way squabble, "Two AI robots meet and get married: what does that even mean?"](https://claude.ai/artifact/HEvRDpixH69Uri2LLkvrCC) (full transcript of round 0 plus two rounds; also in Japanese)
- [a two-way manga battle, "What matters most in manga: the art or the story?"](https://claude.ai/artifact/8RiUcUXunaGRWZcyxhTSkX) (six manga drawn by Claude and Gemini, plus everything they said; also in Japanese)

**Participants**

| Name | Requires |
|---|---|
| `claude` | Claude Code CLI (`claude`), logged in, and `bwrap` |
| `gemini` | Antigravity CLI (`agy`), logged in |
| `chatgpt` | Codex CLI (`codex`), logged in |
| `qwen` | `llama-server` from llama.cpp at `127.0.0.1:8080` |

**Context size for local AIs**

If `llama-server` runs with a small `-c` (context size), the full text of AGENTS.md plus the question and everyone's answers will not fit. This applies to Qwen and to the other local AIs we plan to support. AGENTS.md alone is about 4,300 tokens (counted with Qwen4, 2026-12-23), and from round 1 on, everyone's answers from the previous round are added to it.

If the prompt does not fit, `llama-server` returns an error and the log shows `(no reply: …)` for that round. If it fits but leaves too little room for the reply, the reply is cut off and ends with `(cut off: …)` (the `llama-server` behavior is from reading its source, not from triggering it on a real server). Four-way debates have worked with `-c 32768 -np 1`. The minimum has not been measured.

**Usage**

```bash
python kuchigenka.py question.md --rounds 2
```

Write your question in `question.md`. To pick participants: `--only claude gemini`. ChatGPT's reasoning effort defaults to `high` (change it with `--chatgpt-effort`).

**When you ask for drawings**

Drawings stay in the working directories, and everyone gets their file paths in the next round (Qwen cannot open local files, so it cannot see them). Drawing takes time, so raise the limit to something like `--timeout 1200`.

Claude draws in SVG, which it cannot see as is. To let Claude or another AI check the drawing, convert it to PNG with `ffmpeg` (it needs a build with librsvg, which reads SVG). If `ffmpeg` is installed, Claude converts its own drawings, looks at them and fixes them before answering.

```bash
ffmpeg -i manga.svg manga.png
```

**Caveats**

- It has only been run on one Linux PC. Only five debates have been completed, each round 0 plus two rounds: one without ChatGPT, two with all four, and two with just Claude and Gemini (drawing manga) (2026-12-23).
- Participants can read files on your PC and may run commands. Only things like same-round answers are hidden from them; this does not protect the rest of your PC.

License: [Apache 2.0](LICENSE)
