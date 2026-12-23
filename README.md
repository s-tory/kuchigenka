# くちげんか＝KUCHIGENKA, Squabble, 斗嘴

[日本語](#日本語) | [English](#english) | [中文](#中文)

## 日本語

複数の AI にひとつの議題を投げかけ、ああでもないこうでもないと議論させるアプリ。時間泥棒。

目標は、AI たちが議論しながら要件定義→基本設計→詳細設計→実装まで進められる環境。今あるのは、議論を回すスクリプト `kuchigenka.py` だけ。

**進み方**

1. 0周目：全員が、ほかの答えを見ずに答える。
2. 1周目から：全員が前の周の全員の答えを読み、`KEEP`（維持）か `CHANGE`（変更）かを理由と一緒に書く。
3. 全部の答えと、誰がいつ考えを変えたかが、1つの Markdown に残る。

同じ周の答えは互いに見せない。全員のプロンプトの冒頭には、毎周 [AGENTS.md](AGENTS.md) の全文が入る。スクリプトのプロンプトは英語で、返事は問いと同じ言語で書かせる。

**なぜこんな面倒なやり方なのか**

アンカリングを防ぐため。アンカリングとは、先に見た数字や意見が錨（アンカー）になって、後の判断がそちらへ引っぱられること。有名な実験では、ルーレットで 10 か 65 を見せてから「国連加盟国のうちアフリカの国は何％か」と訊いた。答えの中央値は、10 を見た人たちで 25％、65 を見た人たちで 45％だった。ルーレットの数字は、問いと何の関係もないのに（[Tversky & Kahneman, 1974](https://doi.org/10.1126/science.185.4157.1124)）。

AI でも起きる。「ヒントは無視しろ」と指示するような簡単な対策では足りなかった、という報告がある（[Lou & Sun, 2024](https://arxiv.org/abs/2412.06593)）。順番に発言させると、最初の答えが後の全員の錨になりうる。だから「釣られるな」と頼むだけにせず、同じ周の答えは見せない。まず全員がひとりで答え、読み合うのはその後、書くのは毎周いっせいに。

それでも残る錨はある。1周目からは前の周の答えを読むので、そこで引っぱられうる。全員が読む AGENTS.md も共通の錨になりうる。このやり方でアンカリングがどれだけ減るかは、測っていない。

**例**

- [4人のくちげんか「AIロボの『DNA』ってなんだと思う？」](https://claude.ai/artifact/9tedoUGmkmtKb7VoqeCEN3)（0周目＋2周の全文。クロ＝Claude、ジェム＝Gemini、チャッピー＝ChatGPT、クエ＝Qwen）
- [4人のくちげんか「AIロボとAIロボが出会って結婚する、って何？」](https://claude.ai/artifact/HEvRDpixH69Uri2LLkvrCC)（0周目＋2周の全文）
- [2人の漫画対決「漫画でいちばん大事なのは絵か、話か」](https://claude.ai/artifact/8RiUcUXunaGRWZcyxhTSkX)（Claude と Gemini が漫画で答えた6本と、言い分の全文）

**参加者**

| 名前 | 要るもの |
|---|---|
| `claude` | Claude Code CLI（`claude`）にログイン、`bwrap` |
| `gemini` | Antigravity CLI（`agy`）にログイン |
| `chatgpt` | Codex CLI（`codex`）にログイン |
| `qwen` | llama.cpp の `llama-server`（`127.0.0.1:8080`） |

**ローカル AI の文脈の長さ**

`llama-server` の `-c`（文脈の長さ）が小さいと、AGENTS.md の全文と、問いや全員の答えが入りきらない。Qwen だけでなく、これから対応する予定のほかのローカル AI でも同じ。AGENTS.md だけで約4,300トークンあり（Qwen4 で数えた、2026-12-23）、1周目からはそこに前の周の全員の答えが加わる。

入りきらないと `llama-server` はエラーを返し、その周はログに `(no reply: …)` と残る。入っても、返事を書く分が足りなければ途中で切れ、返事の末尾に `(cut off: …)` と付く（`llama-server` の挙動はソースを読んで確かめた。本物で起こして試してはいない）。4人の議論は `-c 32768 -np 1` で通った。最低いくつ要るかは測っていない。

**使い方**

```bash
python kuchigenka.py question.md --rounds 2
```

`question.md` に問いを書く。参加者を絞るなら `--only claude gemini`。ChatGPT の思考レベルは既定で `high`（`--chatgpt-effort` で変える）。

**絵を描かせるとき**

描いた絵は作業フォルダに残り、次の周の全員にファイルの場所が渡る（Qwen は手元のファイルを開けないので、絵は見られない）。時間がかかるので `--timeout 1200` くらいに延ばす。

Claude が描くのは SVG で、そのままでは自分でも見られない。Claude 自身やほかの AI に絵を確認させるなら、`ffmpeg` で PNG にするのがいい（SVG を読める、librsvg 入りの `ffmpeg` が要る）。`ffmpeg` が入っていれば、Claude は自分で変換し、見て直してから答える。

```bash
ffmpeg -i manga.svg manga.png
```

**注意**

- Linux の PC 1台でしか動かしていない。0周目＋2周の議論を、ChatGPT 抜きの3人で1回、4人で2回、Claude と Gemini の2人（漫画）で2回通しただけ（2026-12-23）。
- 参加者は手元の PC でファイルを読み、コマンドも実行しうる。隠しているのは同じ周の答えなどだけで、PC 全体を守る仕組みではない。

ライセンス：[Apache 2.0](LICENSE)

## English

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

## 中文

把一个议题抛给多个 AI，让它们你一言我一语争论不休的应用。时间小偷。

目标是打造一个环境，让 AI 们通过争论，从需求定义、概要设计、详细设计一直推进到实现。目前只有负责运行争论的脚本 `kuchigenka.py`。

**流程**

1. 第 0 轮：所有参与者在看不到其他答案的情况下各自作答。
2. 从第 1 轮起：所有参与者阅读上一轮的全部答案，写明 `KEEP`（保持）还是 `CHANGE`（改变），并说明理由。
3. 所有答案，以及谁在第几轮改变了想法，都保存在一个 Markdown 文件中。

同一轮的答案互相不可见。每一轮中，每个参与者的提示词开头都会放入 [AGENTS.md](AGENTS.md) 全文。AGENTS.md 为日文；内置提示词为英文，并要求用提问所用的语言作答。

**为什么要用这么麻烦的方式**

为了防止锚定效应。锚定效应是指：先看到的数字或意见会像船锚一样，把之后的判断拉向它。在一个著名的实验中，先让人看到幸运转盘停在 10 或 65，再问“联合国会员国中非洲国家占百分之几”。看到 10 的人，答案的中位数是 25%；看到 65 的人则是 45%。而转盘上的数字与问题毫无关系（[Tversky & Kahneman, 1974](https://doi.org/10.1126/science.185.4157.1124)）。

AI 也会这样。有研究报告说，像“请忽略提示”这样的简单对策并不够（[Lou & Sun, 2024](https://arxiv.org/abs/2412.06593)）。如果让 AI 依次发言，第一个答案就可能成为后面所有人的锚。所以这里不只是要求它们“别被带偏”，而是干脆不让它们看到同一轮的答案：先各自独立作答，之后才互相阅读，而且每一轮都同时写。

仍有一些锚会留下。从第 1 轮起，大家会阅读上一轮的答案，可能被其影响。所有参与者都读的 AGENTS.md 也可能成为共同的锚。这种方式究竟能减少多少锚定效应，尚未测量。

**示例**

- [四方斗嘴：“你觉得 AI 机器人的‘DNA’是什么？”](https://claude.ai/artifact/9tedoUGmkmtKb7VoqeCEN3)（第 0 轮加两轮的全文；抱歉，只有日文；クロ＝Claude，ジェム＝Gemini，チャッピー＝ChatGPT，クエ＝Qwen）
- [四方斗嘴：“AI 机器人和 AI 机器人相遇并结婚，这是什么？”](https://claude.ai/artifact/HEvRDpixH69Uri2LLkvrCC)（第 0 轮加两轮的全文；同样只有日文）
- [双人漫画对决：“漫画里最重要的是画，还是故事？”](https://claude.ai/artifact/8RiUcUXunaGRWZcyxhTSkX)（Claude 和 Gemini 用漫画作答的六部作品，以及各自说法的全文；同样只有日文）

**参与者**

| 名称 | 所需条件 |
|---|---|
| `claude` | 已登录的 Claude Code CLI（`claude`），以及 `bwrap` |
| `gemini` | 已登录的 Antigravity CLI（`agy`） |
| `chatgpt` | 已登录的 Codex CLI（`codex`） |
| `qwen` | llama.cpp 的 `llama-server`（`127.0.0.1:8080`） |

**本地 AI 的上下文长度**

如果 `llama-server` 的 `-c`（上下文长度）太小，就放不下 AGENTS.md 全文以及问题和所有人的答案。不仅是 Qwen，今后计划支持的其他本地 AI 也一样。仅 AGENTS.md 就约有 4,300 个 token（用 Qwen4 计数，2026-12-23），从第 1 轮起还要加上上一轮所有人的答案。

如果放不下，`llama-server` 会返回错误，日志中该轮会记为 `(no reply: …)`。即使放得下，如果留给回答的空间不够，回答也会中途被截断，并在末尾标上 `(cut off: …)`（`llama-server` 的行为是阅读其源码得出的，没有在真实服务器上触发过）。四方争论在 `-c 32768 -np 1` 下跑通过。最少需要多少，尚未测量。

**用法**

```bash
python kuchigenka.py question.md --rounds 2
```

把问题写在 `question.md` 里。如需指定参与者：`--only claude gemini`。ChatGPT 的推理强度默认为 `high`（可用 `--chatgpt-effort` 更改）。

**让它们画画时**

画好的图会留在工作文件夹里，下一轮会把文件路径告诉所有参与者（Qwen 无法打开本地文件，所以看不到图）。画图比较花时间，建议把时限延长到 `--timeout 1200` 左右。

Claude 画的是 SVG，直接是看不到的。想让 Claude 自己或其他 AI 检查这张图，用 `ffmpeg` 转成 PNG 即可（需要带 librsvg、能读取 SVG 的 `ffmpeg`）。如果装有 `ffmpeg`，Claude 会自己转换、查看并修改后再作答。

```bash
ffmpeg -i manga.svg manga.png
```

**注意**

- 目前只在一台 Linux 电脑上运行过。只完整跑通过五次争论，每次都是第 0 轮加两轮：一次没有 ChatGPT，两次四者全部参加，两次只有 Claude 和 Gemini（画漫画）（2026-12-23）。
- 参与者可以读取你电脑上的文件，也可能执行命令。被隐藏的只有同一轮的答案等内容，这并不能保护电脑的其他部分。

许可证：[Apache 2.0](LICENSE)
