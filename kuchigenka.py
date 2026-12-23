#!/usr/bin/env python3
"""kuchigenka.py — クロ・ジェム・チャッピー・クエを一つの部屋で議論させる。

0周目（独立回答）は人が手でやる前提。round0/<名前>.md があればそれを使い、
無ければその場で独立に訊く（ほかの答えは見せない）。
1周目からは、全員が「前の周の全員の答え」を読んで、維持か変更かを書く。
同じ周の中ではお互いを見ない（同時に書く）。後から書く人ほど引っぱられる、を避けるため。

Python の依存は標準ライブラリだけ。クロの隔離に bubblewrap（`bwrap`）が要る。
  クロ: Claude Code CLI（`claude -p`）にログイン済み
  ジェム: Antigravity CLI（`agy -p`）にログイン済み。個人アカウントの Gemini CLI は
          2026-06-18 で終わり、こちらに移った（gemini-cli の README、2026-12-23 に確認）
  チャッピー: Codex CLI（`codex exec`）に ChatGPT でログイン済み（無料プランで動いた、2026-12-23）
  クエ: llama.cpp の server（OpenAI 互換 API）。AGENTS.md と全員の答えが入るよう -c を十分大きく

各自の作業場所はログの横に残る（kuchigenka-日時/周/名前/）。描いた絵もそこに残る。

使い方:
  python kuchigenka.py question.md --rounds 2

全員のプロンプトの冒頭に、毎周かならず AGENTS.md の全文を入れる（既定はこのスクリプトの隣のもの）。
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import urllib.request

TIMEOUT = 600  # 秒。1回の返事をこれ以上待たない


# ---- 参加者 ---------------------------------------------------------------

def run_cli(cmd, prompt, cwd):
    # 周ごと・人ごとの空の作業場所で走らせる。
    # 描いた絵や書いたファイルは消さずに残す（ジェムがかわいそうなので）
    r = subprocess.run(cmd + [prompt], cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True,
                       text=True, timeout=TIMEOUT)
    if r.returncode != 0:
        raise RuntimeError(f"exit {r.returncode}: {r.stderr.strip()[-500:]}")
    return r.stdout.strip()


# 同じ周のほかの人の作業場所、手で訊いた答え（0周目だけ）、相手の CLI が
# ホームに残す会話の記録を、読めなくする。前の周の分は読める。
# 隠すのはこれだけで、PC のほかの場所を守る仕組みではない
HOME = pathlib.Path.home()
HOMES = {"クロ": [HOME / ".claude", HOME / ".config/Claude"],
         "ジェム": [HOME / ".gemini"],
         "チャッピー": [HOME / ".codex"]}


def hidden(cwd, round0):
    dirs = [d for d in cwd.parent.iterdir() if d.name != cwd.name]
    dirs += [d for n, ds in HOMES.items() if n != cwd.name for d in ds]
    if cwd.parent.name == "0":
        dirs.append(pathlib.Path(round0))
    return [str(d.resolve()) for d in dirs if d.is_dir()]


def ask_kuro(prompt, cwd, round0):
    me = cwd.resolve()
    work = me.parent.parent
    box = ["bwrap", "--die-with-parent", "--dev-bind", "/", "/", "--ro-bind", str(work), str(work)]
    for d in hidden(cwd, round0):
        box += ["--tmpfs", d]  # 空のフォルダに見せる
    box += ["--bind", str(me), str(me), "--chdir", str(me)]  # 議論のフォルダの中で書けるのは自分の所だけ
    # claude -p は既定だと、自分の作業場所にも書けず、前の周の分も読めない
    cmd = ["claude", "--permission-mode", "acceptEdits"]
    for r in range(int(me.parent.name)):
        cmd += ["--add-dir", str(work / str(r))]
    return run_cli(box + cmd + ["-p"], prompt, cwd)


def ask_jemu(prompt, cwd, round0):
    # bwrap で包むと agy が自分のサンドボックスを作れず、コマンドが全部拒否されて
    # 返事が空になる（1.6.2、2026-12-23）。agy 自身の拒否ルールで隠す
    deny = [f"read_file({d})" for d in hidden(cwd, round0)]
    out = run_cli(["agy", "--mode", "auto", "--output-format", "json",
                   "--settings", json.dumps({"permissions": {"deny": deny}}, ensure_ascii=False),
                   "--add-dir", str(cwd.resolve()), "-p"], prompt, cwd)
    r = json.loads(out)
    text = r.get("response", "").strip()
    if r.get("status") != "SUCCESS" or not text:  # 空の返事を「答えた」に数えない
        raise RuntimeError(f"status {r.get('status')}: {r.get('error') or '返事が空'}")
    return text


def ask_chappy(prompt, cwd, round0):
    # Codex 自身のサンドボックスに、読めない場所と、書けない場所（議論のフォルダ）を渡す
    me = cwd.resolve()
    fs = {str(me.parent.parent): "read", str(me): "write"}
    fs.update({d: "deny" for d in hidden(cwd, round0)})
    table = ", ".join(f"{json.dumps(k, ensure_ascii=False)} = {json.dumps(v)}" for k, v in fs.items())
    text = run_cli(["codex", "exec", "--skip-git-repo-check", "--effort", "medium",
                    "-c", 'default_permissions="room"',
                    "-c", f'permissions.room={{extends = ":workspace", filesystem = {{{table}}}}}',
                    "--"], prompt, cwd)
    if not text:
        raise RuntimeError("返事が空")
    return text


def ask_kue(prompt, url, model):  # HTTP なのでファイルは作らない
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7,
    }).encode()
    req = urllib.request.Request(url, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        text = json.load(r)["choices"][0]["message"]["content"]
    # 考え中の部分が本文に混ざって返ってくる場合は落とす
    return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()


def make_agents(a):
    agents = {
        "クロ": lambda p, d: ask_kuro(p, d, a.round0),
        "ジェム": lambda p, d: ask_jemu(p, d, a.round0),
        "チャッピー": lambda p, d: ask_chappy(p, d, a.round0),
        "クエ": lambda p, d: ask_kue(p, a.kue_url, a.kue_model),
    }
    if a.only:
        agents = {k: v for k, v in agents.items() if k in a.only}
    return agents


# ---- プロンプト -----------------------------------------------------------

HEAD = """{agents_md}
あなたは「{me}」。この部屋の参加者は {names}。人間が最後に全部読んで審判する。
相手に合わせる必要はない。測っていないことは測っていないと書く。

# 問い
{question}
"""

ROUND0 = HEAD + """
ほかの参加者の答えはまだ見せない。自分の考えだけで答えて。
"""

ROUND_N = HEAD + """
# 前の周の全員の答え
{previous}

# 書き方
- 1行目には「維持」か「変更」のどちらか一語だけを書く。
- 変更なら、誰のどの指摘を読んで変えたかを書く。理由のない変更はしない。
- 維持なら、ほかの答えのどこに同意できないかを具体的に書く。
- 最後に「## まだ一致していない点」を箇条書きで書く。無ければ「なし」。
"""


def stance_of(text):
    if text.startswith("（返事なし"):
        return "返事なし"
    for line in text.splitlines():
        s = line.strip().lstrip("#*").strip()
        if s:
            return s[:2] if s[:2] in ("維持", "変更") else "不明"
    return "不明"


# ---- 進行 -----------------------------------------------------------------

def ask_all(agents, prompts, workdir):
    """同じ周の全員に同時に訊く。返事が無かった人も、無かったこととして記録する。"""
    out = {}
    for n in prompts:
        (workdir / n).mkdir(parents=True, exist_ok=True)
    with cf.ThreadPoolExecutor(len(prompts)) as ex:
        futs = {ex.submit(agents[n], p, workdir / n): n for n, p in prompts.items()}
        for f in cf.as_completed(futs):
            n = futs[f]
            try:
                out[n] = f.result()
            except Exception as e:  # 返ってこないことは、無いことではない
                out[n] = f"（返事なし: {type(e).__name__}: {e}）"
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("question", help="問いを書いたテキストファイル")
    p.add_argument("--agents-md", default=pathlib.Path(__file__).resolve().parent / "AGENTS.md",
                   help="全員に最初に渡す AGENTS.md（既定: このスクリプトの隣）")
    p.add_argument("--round0", default="round0", help="0周目の答えの置き場（<名前>.md）")
    p.add_argument("--rounds", type=int, default=2, help="1周目から何周まわすか")
    p.add_argument("--kue-url", default="http://127.0.0.1:8080/v1/chat/completions")
    p.add_argument("--kue-model", default="qwen")
    p.add_argument("--only", nargs="*", help="参加者を絞る（例: --only クロ クエ）")
    p.add_argument("--out", help="ログの書き出し先（既定: kuchigenka-日時.md）")
    a = p.parse_args()
    if (not a.only or "クロ" in a.only) and not shutil.which("bwrap"):  # 黙って隔離なしで走らない
        p.error("bwrap が無い。sudo apt install bubblewrap で入れる")

    agents = make_agents(a)
    names = "・".join(agents)
    question = pathlib.Path(a.question).read_text()
    raw = pathlib.Path(a.agents_md).read_bytes()  # 無ければここで止まる
    if not raw.strip():
        p.error(f"{a.agents_md} が空")
    agents_md = raw.decode() + "\n---\n"
    md_note = f"{a.agents_md}（sha256 {hashlib.sha256(raw).hexdigest()[:12]}）"

    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    out = pathlib.Path(a.out or f"kuchigenka-{stamp}.md")
    work = out.with_suffix("")  # 例: kuchigenka-20261218-164500/0/ジェム/

    def attachments(rdir, n):
        files = sorted(f for f in (rdir / n).rglob("*") if f.is_file())
        return "".join(f"\n添付: {f}\n" for f in files)
    log = out.open("w")
    log.write(f"# 議論ログ {stamp}\n\n参加者: {names}\nAGENTS.md: {md_note}\n\n"
              f"## 問い\n\n{question}\n")

    def fill(tpl, me, **kw):
        return tpl.format(agents_md=agents_md, me=me, names=names,
                          question=question, **kw)

    # 0周目: 置いてあれば使う。無い人だけ独立に訊く
    r0dir = pathlib.Path(a.round0)
    answers, source = {}, {}
    for n in agents:
        f = r0dir / f"{n}.md"
        if f.exists():
            answers[n], source[n] = f.read_text().strip(), "手で訊いた"
    missing = {n: fill(ROUND0, n) for n in agents if n not in answers}
    if missing:
        for n, t in ask_all(agents, missing, work / "0").items():
            answers[n], source[n] = t, "その場で訊いた"
    log.write("\n# 0周目（独立）\n")
    for n in agents:
        log.write(f"\n## {n}（{source[n]}）\n\n{answers[n]}\n"
                  + (attachments(work / "0", n) if n in missing else ""))
    log.flush()

    stances = {n: [] for n in agents}
    for r in range(1, a.rounds + 1):
        previous = "\n".join(f"## {n}\n\n{answers[n]}\n" for n in agents)
        answers = ask_all(agents, {n: fill(ROUND_N, n, previous=previous) for n in agents},
                          work / str(r))
        log.write(f"\n# {r}周目\n")
        for n in agents:
            s = stance_of(answers[n])
            stances[n].append(s)
            log.write(f"\n## {n}（{s}）\n\n{answers[n]}\n" + attachments(work / str(r), n))
        log.flush()  # 途中で落ちても、そこまでは残る
        print(f"{r}周目: " + "、".join(f"{n}={stances[n][-1]}" for n in agents))

    # 誰が何周目に考えを変えたか。寄せ合いの量はここで数える
    log.write("\n# 維持と変更\n\n| 参加者 | " +
              " | ".join(f"{r}周目" for r in range(1, a.rounds + 1)) + " |\n|---|" +
              "---|" * a.rounds + "\n")
    for n in agents:
        log.write(f"| {n} | " + " | ".join(stances[n]) + " |\n")
    log.close()
    print(f"ログ: {out}")


if __name__ == "__main__":
    main()