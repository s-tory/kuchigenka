# くちげんか＝KUCHIGENKA, Squabble, 斗嘴

[日本語](README.md) | [English](README_EN.md) | 中文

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
