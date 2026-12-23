# くちげんか＝KUCHIGENKA, Squabble, 斗嘴

[日本語](README.md) | [English](README_EN.md) | 中文

把一个议题抛给多个 AI，让它们你一言我一语争论不休的应用。全部内容只有负责运行争论的脚本 `kuchigenka.py`。时间小偷。

**流程**

1. 第 0 轮：所有参与者在看不到其他答案的情况下各自作答。
2. 从第 1 轮起：所有参与者阅读上一轮的全部答案，写明 `KEEP`（保持）还是 `CHANGE`（改变），并说明理由。
3. 所有答案，以及谁在第几轮改变了想法，都保存在一个 Markdown 文件中。

同一轮的答案互相不可见。每一轮中，每个参与者的提示词开头都会放入 [AGENTS.md](AGENTS.md) 全文。AGENTS.md 为日文；内置提示词为英文，并要求用提问所用的语言作答。

**为什么要用这么麻烦的方式**

为了防止锚定效应：先看到的数字或意见会像船锚一样，把之后的判断拉向它。在一个实验中，先让受试者看幸运转盘，再问“联合国会员国中非洲国家占百分之几”。看到 10 的受试者，答案的中位数为 25%；看到 65 的则为 45%（[Tversky & Kahneman, 1974](https://doi.org/10.1126/science.185.4157.1124)）。

AI 也会这样。有研究报告说，像要求模型“忽略给出的线索”这样的简单对策并不够（[Lou & Sun, 2024](https://arxiv.org/abs/2412.06593)）。所以这里不只是要求它们“别被带偏”，而是不让它们看到同一轮的答案。不过，上一轮的答案和 AGENTS.md 仍可能影响它们。究竟能减少多少锚定效应，尚未测量。

**示例**

- [四方斗嘴：“蘑菇竹笋战争”](https://claude.ai/artifact/MdbkSamtGJza1RuE57k54f)，日本经典的零食之争：蘑菇形巧克力对竹笋形巧克力（第 0 轮加两轮的全文；抱歉，只有日文；クロ＝Claude，ジェム＝Gemini，チャッピー＝ChatGPT，クエ＝Qwen）
- [四方斗嘴：“你觉得 AI 机器人的‘DNA’是什么？”](https://claude.ai/artifact/9tedoUGmkmtKb7VoqeCEN3)（第 0 轮加两轮的全文；同样只有日文）
- [四方斗嘴：“AI 机器人和 AI 机器人相遇并结婚，这是什么？”](https://claude.ai/artifact/HEvRDpixH69Uri2LLkvrCC)（第 0 轮加两轮的全文；同样只有日文）
- [双人漫画对决：“漫画里最重要的是画，还是故事？”](https://claude.ai/artifact/8RiUcUXunaGRWZcyxhTSkX)（Claude 和 Gemini 用漫画作答的六部作品，以及各自主张的全文；同样只有日文）

**参与者**

| 名称 | 所需条件 |
|---|---|
| `claude` | 已登录的 Claude Code CLI（`claude`），以及 `bwrap` |
| `gemini` | 已登录的 Antigravity CLI（`agy`） |
| `chatgpt` | 已登录的 Codex CLI（`codex`） |
| 本地 AI（可选，仅限一个） | llama.cpp 的 `llama-server`，以及它能运行的 GGUF 模型 |

**本地 AI**

可以让任意一个本地 AI 参加。唯一的依赖是 [llama.cpp](https://github.com/ggml-org/llama.cpp) 的 `llama-server`。

1. 准备好 `llama-server`（需要带有 `-lzm` 选项的较新版本）。如果自己编译，请先安装 `libssl-dev`（以 Ubuntu 为例；没有它，编译出的版本无法下载模型）。
2. 在 [Hugging Face](https://huggingface.co/models?library=gguf) 上选一个带有 GGUF 文件的仓库，大小要能放进电脑内存。
3. 运行时加上 `--local <所有者>/<仓库>:<量化类型>`。如果本地没有该模型，会不经询问直接下载（下例为 30.9GB）。

```bash
python kuchigenka.py question.md --local unsloth/Qwen4-35B-A3B-GGUF:UD-Q3_K_XL --local-args="--reasoning off --temp 0.7 --top-p 0.8 --top-k 20 --min-p 0 --presence-penalty 1.5"
```

此外还试过 `third-intelligence/edama-petit-0.1-31b-a3b-gguf:Q4_0` 和小模型 `unsloth/Qwen3.5-4B-GGUF:Q4_K_M`。`--local` 也可以写本地的 `.gguf` 文件，或正在运行的 `llama-server` 的 URL。如果 `llama-server` 不在 PATH 中，用 `--llama-server` 指定位置。

如果日志中出现 `(cut off: …)` 或 `(no reply: … 400 …)`，可能是上下文长度不够。可用 `--local-args="-c 65536"` 之类的方式加大（默认为 32768）。

**用法**

```bash
python kuchigenka.py question.md --rounds 2
```

把问题写在 `question.md` 里。默认由 `claude`、`gemini`、`chatgpt` 三个参加。若只要其中几个，用 `--only claude gemini`；若要加入本地 AI，用 `--local`。ChatGPT 的推理强度默认为 `high`（可用 `--chatgpt-effort` 更改）。

**让它们画画时**

画好的图会留在工作文件夹里，下一轮所有参与者都会收到文件路径（本地 AI 看不到图）。画图比较花时间，建议把时限延长到 `--timeout 1200` 左右。Claude 画的是 SVG；如果装有带 librsvg 的 `ffmpeg`，它会自己转换成 PNG，检查修改后再作答。

**注意**

- `--local` 只试过上述三个模型，每个都是单独参加第 0 轮加两轮。自动下载只用 Qwen3.5-4B 确认过。还没有和其他参与者一起试过（2026-12-24）。
- 目前只在一台 Linux 电脑上试过：Intel Lunar Lake（Core Ultra 7 258V），内存 32GB。只完整跑通过五次争论，每次都是第 0 轮加两轮：一次没有 ChatGPT，两次四个全部参加，两次只有 Claude 和 Gemini（画漫画）（2026-12-23）。
- 本地 AI 耗电极快。使用笔记本电脑时，建议接上电源。
- 参与者可以读取你电脑上的文件，也可能执行命令。被隐藏的只有同一轮的答案等内容，这并不是保护整台电脑的机制。

许可证：[Apache 2.0](LICENSE)
