# くちげんか＝KUCHIGENKA, Squabble, 斗嘴

日本語 | [English](README_EN.md) | [中文](README_CN.md)

複数の AI にひとつの議題を投げかけ、ああでもないこうでもないと議論させるアプリ。中身は、議論を回すスクリプト `kuchigenka.py` だけ。時間泥棒。

**進み方**

1. 0周目：全員が、ほかの答えを見ずに答える。
2. 1周目から：全員が前の周の全員の答えを読み、`KEEP`（維持）か `CHANGE`（変更）かを理由と一緒に書く。
3. 全部の答えと、誰がいつ考えを変えたかが、1つの Markdown に残る。

同じ周の答えは互いに見せない。全員のプロンプトの冒頭には、毎周 [AGENTS.md](AGENTS.md) の全文が入る。スクリプトのプロンプトは英語で、返事は問いと同じ言語で書かせる。

**なぜこんな面倒なやり方なのか**

アンカリングを防ぐため。先に見た数字や意見が錨（アンカー）になって、後の判断が引っぱられることをいう。「国連加盟国のうちアフリカの国は何％か」と訊く前にルーレットを見せた実験では、10 を見た人の答えは中央値で 25％、65 を見た人は 45％だった（[Tversky & Kahneman, 1974](https://doi.org/10.1126/science.185.4157.1124)）。

AI でも起きて、「ヒントは無視しろ」と指示するような簡単な対策では足りなかったという報告がある（[Lou & Sun, 2024](https://arxiv.org/abs/2412.06593)）。だから「釣られるな」と頼むだけにせず、同じ周の答えは見せない。それでも前の周の答えや AGENTS.md には引っぱられうる。どれだけ減るかは測っていない。

**例**

- [4人のくちげんか「きのこたけのこ戦争」](https://claude.ai/artifact/MdbkSamtGJza1RuE57k54f)（0周目＋2周の全文。クロ＝Claude、ジェム＝Gemini、チャッピー＝ChatGPT、クエ＝Qwen）
- [4人のくちげんか「AIロボの『DNA』ってなんだと思う？」](https://claude.ai/artifact/9tedoUGmkmtKb7VoqeCEN3)（0周目＋2周の全文）
- [4人のくちげんか「AIロボとAIロボが出会って結婚する、って何？」](https://claude.ai/artifact/HEvRDpixH69Uri2LLkvrCC)（0周目＋2周の全文）
- [2人の漫画対決「漫画でいちばん大事なのは絵か、話か」](https://claude.ai/artifact/8RiUcUXunaGRWZcyxhTSkX)（Claude と Gemini が漫画で答えた6本と、言い分の全文）

**参加者**

| 名前 | 要るもの |
|---|---|
| `claude` | Claude Code CLI（`claude`）にログイン、`bwrap` |
| `gemini` | Antigravity CLI（`agy`）にログイン |
| `chatgpt` | Codex CLI（`codex`）にログイン |
| ローカル AI（任意、1体だけ） | llama.cpp の `llama-server` と、それで動く GGUF モデル |

**ローカル AI**

任意のローカル AI を1体、参加させられる。依存は [llama.cpp](https://github.com/ggml-org/llama.cpp) の `llama-server` だけ。

1. `llama-server` を用意する（`-lzm` オプションのある新しい版）。自分でビルドするなら、先に `libssl-dev` を入れる（Ubuntu の場合。無いと、モデルを取りに行けないものができる）。
2. [Hugging Face](https://huggingface.co/models?library=gguf) で、GGUF のあるリポジトリを選ぶ。PC のメモリに収まる大きさのものにする。
3. `--local <持ち主>/<リポジトリ>:<量子化>` を付けて実行する。モデルが手元に無ければ、確認なしで取りに行く（下の例は 30.9GB）。

```bash
python kuchigenka.py question.md --local unsloth/Qwen4-35B-A3B-GGUF:UD-Q3_K_XL --local-args="--reasoning off --temp 0.7 --top-p 0.8 --top-k 20 --min-p 0 --presence-penalty 1.5"
```

ほかに `third-intelligence/edama-petit-0.1-31b-a3b-gguf:Q4_0` と、小さい `unsloth/Qwen3.5-4B-GGUF:Q4_K_M` でも試した。手元の `.gguf` ファイルや、動いている `llama-server` の URL も書ける。`llama-server` が PATH に無ければ `--llama-server` で場所を渡す。

ログに `(cut off: …)` や `(no reply: … 400 …)` と出たら、文脈の長さが足りていないかもしれない。`--local-args="-c 65536"` のように広げる（既定は 32768）。

**使い方**

```bash
python kuchigenka.py question.md --rounds 2
```

`question.md` に問いを書く。既定では `claude`・`gemini`・`chatgpt` の3人。絞るなら `--only claude gemini`、ローカル AI を足すなら `--local`。ChatGPT の思考レベルは既定で `high`（`--chatgpt-effort` で変える）。

**絵を描かせるとき**

描いた絵は作業フォルダに残り、次の周の全員に場所が渡る（ローカル AI は見られない）。時間がかかるので `--timeout 1200` くらいに延ばす。Claude が描くのは SVG で、librsvg 入りの `ffmpeg` があれば、自分で PNG にして見直してから答える。

**注意**

- `--local` は、上の3つのモデルをそれぞれ単独で、0周目＋2周を通しただけ。自動ダウンロードを確かめたのは Qwen3.5-4B だけ。ほかの参加者と一緒にはまだ試していない（2026-12-24）。
- Intel Lunar Lake（Core Ultra 7 258V）、メモリ 32GB の Linux 機1台でしか試していない。0周目＋2周の議論を、ChatGPT 抜きの3人で1回、4人で2回、Claude と Gemini の2人（漫画）で2回通しただけ（2026-12-23）。
- ローカル AI はバッテリーの消費が著しく激しい。ノート PC では電源につなぐことを推奨。
- 参加者は手元の PC でファイルを読み、コマンドも実行しうる。隠しているのは同じ周の答えなどだけで、PC 全体を守る仕組みではない。

ライセンス：[Apache 2.0](LICENSE)
