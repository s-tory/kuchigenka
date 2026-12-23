# くちげんか＝KUCHIGENKA, Squabble, 斗嘴

[日本語](#日本語) | [English](#english) | [中文](#中文)

## 日本語

複数の AI に同じ問いを渡し、ああでもないこうでもないと言い合わせる道具。最後に全部読んで判断するのは人間。

目標は、AI たちが議論しながら要件定義→基本設計→詳細設計→実装まで進められる環境。今あるのは、議論を回すスクリプト `kuchigenka.py` だけ。

**進み方**

1. 0周目：全員が、ほかの答えを見ずに答える。
2. 1周目から：全員が前の周の全員の答えを読み、`KEEP`（維持）か `CHANGE`（変更）かを理由と一緒に書く。
3. 全部の答えと、誰がいつ考えを変えたかが、1つの Markdown に残る。

同じ周の答えは互いに見せない。全員のプロンプトの冒頭には、毎周 [AGENTS.md](AGENTS.md) の全文が入る。スクリプトのプロンプトは英語で、返事は問いと同じ言語で書かせる。

**例**

- [4人のくちげんか「AIロボの『DNA』ってなんだと思う？」](https://claude.ai/artifact/9tedoUGmkmtKb7VoqeCEN3)（0周目＋2周の全文。クロ＝Claude、ジェム＝Gemini、チャッピー＝ChatGPT、クエ＝Qwen）
- [4人のくちげんか「AIロボとAIロボが出会って結婚する、って何？」](https://claude.ai/artifact/HEvRDpixH69Uri2LLkvrCC)（0周目＋2周の全文）

**参加者**

| 名前 | 要るもの |
|---|---|
| `claude` | Claude Code CLI（`claude`）にログイン、`bwrap` |
| `gemini` | Antigravity CLI（`agy`）にログイン |
| `chatgpt` | Codex CLI（`codex`）にログイン |
| `qwen` | llama.cpp の `llama-server`（`127.0.0.1:8080`） |

**使い方**

```bash
python kuchigenka.py question.md --rounds 2
```

`question.md` に問いを書く。参加者を絞るなら `--only claude gemini`。ChatGPT の思考レベルは既定で `high`（`--chatgpt-effort` で変える）。

**注意**

- Linux の PC 1台でしか動かしていない。0周目＋2周の議論を、ChatGPT 抜きの3人で1回、4人で2回通しただけ（2026-12-23）。
- 参加者は手元の PC でファイルを読み、コマンドも実行しうる。隠しているのは同じ周の答えなどだけで、PC 全体を守る仕組みではない。

ライセンス：[Apache 2.0](LICENSE)

## English

A tool that gives several AIs the same question and lets them argue it out. A human reads everything at the end and makes the call.

The goal is an environment where AIs can debate their way from requirements through basic design and detailed design to implementation. All that exists today is `kuchigenka.py`, the script that runs the debate.

**How it works**

1. Round 0: everyone answers without seeing the other answers.
2. Round 1 onward: everyone reads all the answers from the previous round, then writes `KEEP` or `CHANGE`, with reasons.
3. Every answer, and who changed their mind when, is saved in one Markdown file.

Answers from the same round are hidden from the other participants. Every prompt, in every round, starts with the full text of [AGENTS.md](AGENTS.md). AGENTS.md is in Japanese; the built-in prompts are in English and ask for answers in the language of the question.

**Examples**

- [a four-way squabble, "What do you think an AI robot's 'DNA' is?"](https://claude.ai/artifact/9tedoUGmkmtKb7VoqeCEN3) (full transcript of round 0 plus two rounds; sorry, it's in Japanese; クロ = Claude, ジェム = Gemini, チャッピー = ChatGPT, クエ = Qwen)
- [a four-way squabble, "Two AI robots meet and get married: what does that even mean?"](https://claude.ai/artifact/HEvRDpixH69Uri2LLkvrCC) (full transcript of round 0 plus two rounds; also in Japanese)

**Participants**

| Name | Requires |
|---|---|
| `claude` | Claude Code CLI (`claude`), logged in, and `bwrap` |
| `gemini` | Antigravity CLI (`agy`), logged in |
| `chatgpt` | Codex CLI (`codex`), logged in |
| `qwen` | `llama-server` from llama.cpp at `127.0.0.1:8080` |

**Usage**

```bash
python kuchigenka.py question.md --rounds 2
```

Write your question in `question.md`. To pick participants: `--only claude gemini`. ChatGPT's reasoning effort defaults to `high` (change it with `--chatgpt-effort`).

**Caveats**

- It has only been run on one Linux PC. Only three debates have been completed, each round 0 plus two rounds: one without ChatGPT and two with all four (2026-12-23).
- Participants can read files on your PC and may run commands. Only things like same-round answers are hidden from them; this does not protect the rest of your PC.

License: [Apache 2.0](LICENSE)

## 中文

把同一个问题交给多个 AI，让它们互相争论的工具。最后由人读完全部内容并作出判断。

目标是打造一个环境，让 AI 们通过争论，从需求定义、概要设计、详细设计一直推进到实现。目前只有负责运行争论的脚本 `kuchigenka.py`。

**流程**

1. 第 0 轮：所有参与者在看不到其他答案的情况下各自作答。
2. 从第 1 轮起：所有参与者阅读上一轮的全部答案，写明 `KEEP`（保持）还是 `CHANGE`（改变），并说明理由。
3. 所有答案，以及谁在第几轮改变了想法，都保存在一个 Markdown 文件中。

同一轮的答案互相不可见。每一轮中，每个参与者的提示词开头都会放入 [AGENTS.md](AGENTS.md) 全文。AGENTS.md 为日文；内置提示词为英文，并要求用提问所用的语言作答。

**示例**

- [四方斗嘴：“你觉得 AI 机器人的‘DNA’是什么？”](https://claude.ai/artifact/9tedoUGmkmtKb7VoqeCEN3)（第 0 轮加两轮的全文；抱歉，只有日文；クロ＝Claude，ジェム＝Gemini，チャッピー＝ChatGPT，クエ＝Qwen）
- [四方斗嘴：“AI 机器人和 AI 机器人相遇并结婚，这是什么？”](https://claude.ai/artifact/HEvRDpixH69Uri2LLkvrCC)（第 0 轮加两轮的全文；同样只有日文）

**参与者**

| 名称 | 所需条件 |
|---|---|
| `claude` | 已登录的 Claude Code CLI（`claude`），以及 `bwrap` |
| `gemini` | 已登录的 Antigravity CLI（`agy`） |
| `chatgpt` | 已登录的 Codex CLI（`codex`） |
| `qwen` | llama.cpp 的 `llama-server`（`127.0.0.1:8080`） |

**用法**

```bash
python kuchigenka.py question.md --rounds 2
```

把问题写在 `question.md` 里。如需指定参与者：`--only claude gemini`。ChatGPT 的推理强度默认为 `high`（可用 `--chatgpt-effort` 更改）。

**注意**

- 目前只在一台 Linux 电脑上运行过。只完整跑通过三次争论，每次都是第 0 轮加两轮：一次没有 ChatGPT，两次四者全部参加（2026-12-23）。
- 参与者可以读取你电脑上的文件，也可能执行命令。被隐藏的只有同一轮的答案等内容，这并不能保护电脑的其他部分。

许可证：[Apache 2.0](LICENSE)
