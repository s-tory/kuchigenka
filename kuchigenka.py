#!/usr/bin/env python3
"""kuchigenka.py — make Claude, Gemini, ChatGPT and Qwen argue in one room.

Round 0 (independent answers) is meant to be done by hand. If round0/<name>.md exists it is used;
otherwise the participant is asked on the spot, independently (other answers are not shown).
From round 1 on, everyone reads all the answers from the previous round and writes KEEP or CHANGE.
Within a round nobody sees the others (all write at once), because later writers get pulled
toward earlier ones.

Python dependencies: standard library only. Isolating Claude needs bubblewrap (`bwrap`).
  claude: Claude Code CLI (`claude -p`), logged in
  gemini: Antigravity CLI (`agy -p`), logged in. Gemini CLI for personal accounts ended on
        2026-06-18 and moved here (gemini-cli README, checked 2026-12-23)
  chatgpt: Codex CLI (`codex exec`), logged in with ChatGPT (worked on the free plan, 2026-12-23)
  qwen: llama.cpp server (OpenAI-compatible API). Make -c large enough for AGENTS.md plus all answers

Each participant's working directory stays next to the log (kuchigenka-<timestamp>/<round>/<name>/),
along with anything they drew there. Claude draws SVG; to let Claude or another AI look at it, convert it
to PNG with ffmpeg (`ffmpeg -i name.svg name.png`, needs a build with librsvg).

Usage:
  python kuchigenka.py question.md --rounds 2

Every prompt, in every round, starts with the full text of AGENTS.md (default: the one next to
this script).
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

TIMEOUT = 600  # seconds; never wait longer than this for one reply (--timeout changes it)
NAMES = ["claude", "gemini", "chatgpt", "qwen"]


# ---- Participants ---------------------------------------------------------

def run_cli(cmd, prompt, cwd):
    # Run in an empty working directory per round and per participant.
    # Drawings and files they make are kept, not deleted (poor Gemini otherwise)
    r = subprocess.run(cmd + [prompt], cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True,
                       text=True, timeout=TIMEOUT)
    if r.returncode != 0:
        raise RuntimeError(f"exit {r.returncode}: {r.stderr.strip()[-500:]}")
    return r.stdout.strip()


# Make these unreadable: the others' working directories in the same round, answers collected by
# hand (round 0 only), and conversation records the others' CLIs leave in the home directory.
# Previous rounds stay readable.
# This is all that is hidden; it does not protect the rest of the PC
HOME = pathlib.Path.home()
HOMES = {"claude": [HOME / ".claude", HOME / ".config/Claude"],
         "gemini": [HOME / ".gemini"],
         "chatgpt": [HOME / ".codex"]}


def hidden(cwd, round0):
    dirs = [d for d in cwd.parent.iterdir() if d.name != cwd.name]
    dirs += [d for n, ds in HOMES.items() if n != cwd.name for d in ds]
    if cwd.parent.name == "0":
        dirs.append(pathlib.Path(round0))
    return [str(d.resolve()) for d in dirs if d.is_dir()]


def ask_claude(prompt, cwd, round0):
    me = cwd.resolve()
    work = me.parent.parent
    box = ["bwrap", "--die-with-parent", "--dev-bind", "/", "/", "--ro-bind", str(work), str(work)]
    for d in hidden(cwd, round0):
        box += ["--tmpfs", d]  # appears as an empty directory
    box += ["--bind", str(me), str(me), "--chdir", str(me)]  # in the debate directory, only its own part is writable
    # By default claude -p can neither write to its own working directory nor read previous rounds
    cmd = ["claude", "--permission-mode", "acceptEdits"]
    for r in range(int(me.parent.name)):
        cmd += ["--add-dir", str(work / str(r))]
    if shutil.which("ffmpeg"):
        # Claude can only draw SVG and cannot see it without converting it. Allow that one command
        cmd += ["--allowedTools", "Bash(ffmpeg -i *.svg *.png)", "--append-system-prompt",
                "To look at an SVG, run exactly `ffmpeg -i name.svg name.png` (nothing else is allowed, "
                "no other options; use a new PNG name each time), then open the PNG with Read. "
                "If you draw something, look at it this way and fix what is broken before you answer."]
    return run_cli(box + cmd + ["-p"], prompt, cwd)


def ask_gemini(prompt, cwd, round0):
    # Wrapped in bwrap, agy cannot create its own sandbox, so every command is denied and the
    # reply comes back empty (1.6.2, 2026-12-23). Hide things with agy's own deny rules instead
    deny = [f"read_file({d})" for d in hidden(cwd, round0)]
    out = run_cli(["agy", "--mode", "auto", "--output-format", "json",
                   "--settings", json.dumps({"permissions": {"deny": deny}}, ensure_ascii=False),
                   "--add-dir", str(cwd.resolve()), "-p"], prompt, cwd)
    r = json.loads(out)
    text = r.get("response", "").strip()
    if r.get("status") != "SUCCESS" or not text:  # do not count an empty reply as an answer
        raise RuntimeError(f"status {r.get('status')}: {r.get('error') or 'empty reply'}")
    return text


def ask_chatgpt(prompt, cwd, round0, effort):
    # Tell Codex's own sandbox what is unreadable and what is read-only (the debate directory)
    me = cwd.resolve()
    fs = {str(me.parent.parent): "read", str(me): "write"}
    fs.update({d: "deny" for d in hidden(cwd, round0)})
    table = ", ".join(f"{json.dumps(k, ensure_ascii=False)} = {json.dumps(v)}" for k, v in fs.items())
    text = run_cli(["codex", "exec", "--skip-git-repo-check", "--effort", effort,
                    "-c", 'default_permissions="room"',
                    "-c", f'permissions.room={{extends = ":workspace", filesystem = {{{table}}}}}',
                    "--"], prompt, cwd)
    if not text:
        raise RuntimeError("empty reply")
    return text


def ask_qwen(prompt, url, model):  # over HTTP, so it creates no files
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7,
    }).encode()
    req = urllib.request.Request(url, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        choice = json.load(r)["choices"][0]
    text = choice["message"]["content"] or ""
    # Drop the thinking part if it comes back mixed into the text
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
    if choice.get("finish_reason") == "length":  # ran out of context; do not pass it off as a whole answer
        text += "\n\n(cut off: the server ran out of room for the reply; try a larger -c)"
    return text.strip()


def make_agents(a):
    agents = {
        "claude": lambda p, d: ask_claude(p, d, a.round0),
        "gemini": lambda p, d: ask_gemini(p, d, a.round0),
        "chatgpt": lambda p, d: ask_chatgpt(p, d, a.round0, a.chatgpt_effort),
        "qwen": lambda p, d: ask_qwen(p, a.qwen_url, a.qwen_model),
    }
    if a.only:
        agents = {k: v for k, v in agents.items() if k in a.only}
    return agents


# ---- Prompts --------------------------------------------------------------

HEAD = """{agents_md}
You are "{me}". The participants in this room are {names}. A human reads everything at the end and is the judge.
You do not have to go along with the others. If you have not measured something, say so.
Write your answer in the language of the question.

# Question
{question}
"""

ROUND0 = HEAD + """
The other participants' answers are not shown yet. Answer from your own thinking only.
"""

ROUND_N = HEAD + """
# Everyone's answers from the previous round
{previous}

# How to write
- On the first line write exactly one word, KEEP or CHANGE, in English whatever the language of the question.
- If CHANGE, say whose point, and which one, changed your mind. Do not change without a reason.
- If KEEP, say specifically where you disagree with the other answers.
- If an answer lists attachments, open the files and look at them before you judge that answer.
- End with a section "## Still disagreed" as a bullet list. If there is nothing, write "None".
"""

NO_REPLY = "(no reply"


def stance_of(text):
    if text.startswith(NO_REPLY):
        return "no reply"
    lines = [s for s in (l.strip().strip("#*").strip().upper() for l in text.splitlines()) if s]
    for w in ("KEEP", "CHANGE"):
        if lines and lines[0].startswith(w):
            return w
    # Gemini sometimes narrates its progress first (2026-12-23); then take the first bare KEEP or CHANGE
    return next((s for s in lines if s in ("KEEP", "CHANGE")), "unknown")


# ---- Running the debate ---------------------------------------------------

def ask_all(agents, prompts, workdir):
    """Ask everyone in a round at once. A missing reply is recorded as missing."""
    out = {}
    for n in prompts:
        (workdir / n).mkdir(parents=True, exist_ok=True)
    with cf.ThreadPoolExecutor(len(prompts)) as ex:
        futs = {ex.submit(agents[n], p, workdir / n): n for n, p in prompts.items()}
        for f in cf.as_completed(futs):
            n = futs[f]
            try:
                out[n] = f.result()
            except Exception as e:  # nothing coming back is not the same as nothing being there
                out[n] = f"{NO_REPLY}: {type(e).__name__}: {e})"
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("question", help="text file containing the question")
    p.add_argument("--agents-md", default=pathlib.Path(__file__).resolve().parent / "AGENTS.md",
                   help="AGENTS.md given to everyone first (default: next to this script)")
    p.add_argument("--round0", default="round0", help="directory of round 0 answers (<name>.md)")
    p.add_argument("--rounds", type=int, default=2, help="number of rounds after round 0")
    p.add_argument("--chatgpt-effort", default="high", help="ChatGPT's reasoning effort (default: high)")
    p.add_argument("--qwen-url", default="http://127.0.0.1:8080/v1/chat/completions")
    p.add_argument("--qwen-model", default="qwen")
    p.add_argument("--only", nargs="+", choices=NAMES, help="limit participants (e.g. --only claude qwen)")
    p.add_argument("--timeout", type=int, default=TIMEOUT, help="seconds to wait for one reply (default: 600)")
    p.add_argument("--out", help="log file (default: kuchigenka-<timestamp>.md)")
    a = p.parse_args()
    globals()["TIMEOUT"] = a.timeout
    if (not a.only or "claude" in a.only) and not shutil.which("bwrap"):  # never run unisolated silently
        p.error("bwrap not found. Install it with: sudo apt install bubblewrap")

    agents = make_agents(a)
    names = ", ".join(agents)
    question = pathlib.Path(a.question).read_text()
    raw = pathlib.Path(a.agents_md).read_bytes()  # stops here if missing
    if not raw.strip():
        p.error(f"{a.agents_md} is empty")
    agents_md = raw.decode() + "\n---\n"
    md_note = f"{a.agents_md} (sha256 {hashlib.sha256(raw).hexdigest()[:12]})"

    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    out = pathlib.Path(a.out or f"kuchigenka-{stamp}.md")
    work = out.with_suffix("")  # e.g. kuchigenka-20261218-164500/0/gemini/

    def attachments(rdir, n):
        files = sorted(f for f in (rdir / n).rglob("*") if f.is_file())
        return "".join(f"\nAttachment: {f}\n" for f in files)
    log = out.open("w")
    log.write(f"# Debate log {stamp}\n\nParticipants: {names}\nAGENTS.md: {md_note}\n\n"
              f"## Question\n\n{question}\n")

    def fill(tpl, me, **kw):
        return tpl.format(agents_md=agents_md, me=me, names=names,
                          question=question, **kw)

    # Round 0: use the files that exist; ask only the missing participants, independently
    r0dir = pathlib.Path(a.round0)
    answers, source = {}, {}
    for n in agents:
        f = r0dir / f"{n}.md"
        if f.exists():
            answers[n], source[n] = f.read_text().strip(), "asked by hand"
    missing = {n: fill(ROUND0, n) for n in agents if n not in answers}
    if missing:
        for n, t in ask_all(agents, missing, work / "0").items():
            answers[n], source[n] = t, "asked on the spot"
    log.write("\n# Round 0 (independent)\n")
    for n in agents:
        log.write(f"\n## {n} ({source[n]})\n\n{answers[n]}\n"
                  + (attachments(work / "0", n) if n in missing else ""))
    log.flush()

    stances = {n: [] for n in agents}
    for r in range(1, a.rounds + 1):
        # absolute paths, because everyone runs in their own working directory
        previous = "\n".join(f"## {n}\n\n{answers[n]}\n" + attachments((work / str(r - 1)).resolve(), n)
                             for n in agents)
        answers = ask_all(agents, {n: fill(ROUND_N, n, previous=previous) for n in agents},
                          work / str(r))
        log.write(f"\n# Round {r}\n")
        for n in agents:
            s = stance_of(answers[n])
            stances[n].append(s)
            log.write(f"\n## {n} ({s})\n\n{answers[n]}\n" + attachments(work / str(r), n))
        log.flush()  # if it dies midway, everything so far is kept
        print(f"Round {r}: " + ", ".join(f"{n}={stances[n][-1]}" for n in agents))

    # Who changed their mind in which round: this is where drift toward agreement is counted
    log.write("\n# KEEP and CHANGE\n\n| Participant | " +
              " | ".join(f"Round {r}" for r in range(1, a.rounds + 1)) + " |\n|---|" +
              "---|" * a.rounds + "\n")
    for n in agents:
        log.write(f"| {n} | " + " | ".join(stances[n]) + " |\n")
    log.close()
    print(f"Log: {out}")


if __name__ == "__main__":
    main()
