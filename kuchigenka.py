#!/usr/bin/env python3
"""kuchigenka.py — make Claude, Gemini, ChatGPT and one local AI argue in one room.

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
  local (one, optional): any GGUF model that llama.cpp's `llama-server` can run. Name its Hugging Face
        repository with --local; llama-server downloads it if it is not on this PC yet

Each participant's working directory stays next to the log (kuchigenka-<timestamp>/<round>/<name>/),
along with anything they drew there. Claude draws SVG; to let Claude or another AI look at it, convert it
to PNG with ffmpeg (`ffmpeg -i name.svg name.png`, needs a build with librsvg).

Usage:
  python kuchigenka.py question.md --n-rounds 2
  python kuchigenka.py question.md --local <owner>/<repo>:<quant>

Every prompt, in every round, starts with the full text of AGENTS.md (default: the one next to
this script).
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.request

TIMEOUT = 600  # seconds; never wait longer than this for one reply (--timeout changes it)
NAMES = ["claude", "gemini", "chatgpt"]  # plus at most one local AI (--local)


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


def parse_local(spec):
    """--local takes a Hugging Face repository, a GGUF file, or the URL of a running llama-server.
    Returns (kind, value, participant name)."""
    if pathlib.Path(spec).expanduser().is_file():
        path = pathlib.Path(spec).expanduser().resolve()
        return "file", str(path), short_name(path.name)
    if spec.endswith(".gguf"):  # otherwise models/x.gguf would pass for a repository name
        raise ValueError("no such file")
    m = re.fullmatch(r"(?:(?:https?://)?(?:www\.)?(?:huggingface\.co|hf\.co)/)?([\w.-]+/[\w.-]+(?::[\w.-]+)?)/?", spec)
    if m:
        return "repo", m[1], short_name(m[1].split("/")[1])
    if re.match(r"https?://(?!(www\.)?(huggingface\.co|hf\.co)(/|$))", spec):
        url = spec.rstrip("/")
        with urllib.request.urlopen(url + "/v1/models", timeout=10) as r:
            return "url", url, short_name(json.load(r)["data"][0]["id"].rsplit("/", 1)[-1])
    raise ValueError("expected a Hugging Face repository (<owner>/<repo>[:<quant>]), a .gguf file, or a server URL")


def short_name(model):  # edama-petit-0.1-31b-a3b-gguf -> edama
    return re.split(r"[^a-z0-9.]", model.lower().removesuffix(".gguf"))[0].strip(".") or "local"


def start_llama(kind, value, a, log):
    """Start llama-server on a free port and wait until the model is loaded. Returns (process, url)."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    cmd = [a.llama_server, "-hf" if kind == "repo" else "-m", value, "--host", "127.0.0.1", "--port", str(port),
           "-c", "32768", "-np", "1", "--jinja", "--no-mmproj",
           # Save memory: read big embedding tables from disk as needed (Qwen4-35B-A3B has 11 GB of them and
           # did not fit in 30 GB of RAM otherwise, 2026-12-24), and keep no extra prompt cache
           "-lm", "mmap", "-lzm", "on", "-cram", "0"] + shlex.split(a.local_args)  # later options win
    print(f"Starting {value} (downloads it first if it is not here yet). Progress: {log}", flush=True)
    with log.open("w") as f:
        # Its own process group, so that stopping it also stops whatever a wrapper script started
        proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=f, stderr=f, start_new_session=True)
    url = f"http://127.0.0.1:{port}"
    try:
        while True:  # no time limit: a download can take hours. Ctrl-C stops it
            if proc.poll() is not None:
                lines = log.read_text(errors="replace").splitlines()
                # The first errors name the cause; the last ones only say that loading failed
                why = "\n".join([x for x in lines if re.search(r" E |error", x)][:5] or lines[-5:])
                raise RuntimeError(f"llama-server stopped (exit {proc.returncode}). From {log}:\n{why}")
            try:
                with urllib.request.urlopen(url + "/health", timeout=2):
                    return proc, url
            except OSError:  # not listening yet, or 503 while loading
                time.sleep(0.5)
    except BaseException:
        stop_llama(proc)
        raise


def stop_llama(proc):
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(proc.pid, sig)
            proc.wait(20)
            return
        except ProcessLookupError:
            return
        except subprocess.TimeoutExpired:
            pass


def ask_local(prompt, url):  # over HTTP, so it creates no files
    # No temperature here: the right value differs per model, so the server's setting decides
    body = json.dumps({"messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request(url + "/v1/chat/completions", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        choice = json.load(r)["choices"][0]
    text = choice["message"]["content"] or ""
    # Drop the thinking part if it comes back mixed into the text
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
    if choice.get("finish_reason") == "length":  # ran out of context; do not pass it off as a whole answer
        text += "\n\n(cut off: the server ran out of room for the reply; try a larger -c)"
    return text.strip()


def make_agents(a, local_name, local_url):
    agents = {
        "claude": lambda p, d: ask_claude(p, d, a.round0),
        "gemini": lambda p, d: ask_gemini(p, d, a.round0),
        "chatgpt": lambda p, d: ask_chatgpt(p, d, a.round0, a.chatgpt_effort),
    }
    if a.only is not None:
        agents = {k: v for k, v in agents.items() if k in a.only}
    if local_url:
        agents[local_name] = lambda p, d: ask_local(p, local_url)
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
    p.add_argument("--n-rounds", type=int, default=2, help="number of rounds after round 0")
    p.add_argument("--chatgpt-effort", default="high", help="ChatGPT's reasoning effort (default: high)")
    p.add_argument("--local", metavar="MODEL", help="add one local AI: its Hugging Face repository, <owner>/<repo>[:<quant>] "
                   "(downloaded if missing), a .gguf file, or the URL of a llama-server that is already running")
    p.add_argument("--local-name", help="its name in the debate (default: first word of the model name)")
    p.add_argument("--local-args", default="", metavar="ARGS",
                   help='more llama-server options, written as --local-args="--temp 1.0"')
    p.add_argument("--llama-server", default="llama-server", metavar="PATH", help="llama-server to start")
    p.add_argument("--only", nargs="*", choices=NAMES,
                   help="limit the others (e.g. --only claude gemini); the --local AI always takes part")
    p.add_argument("--timeout", type=int, default=TIMEOUT, help="seconds to wait for one reply (default: 600)")
    p.add_argument("--out", help="log file (default: kuchigenka-<timestamp>.md)")
    a = p.parse_args()
    globals()["TIMEOUT"] = a.timeout
    if (a.only is None or "claude" in a.only) and not shutil.which("bwrap"):  # never run unisolated silently
        p.error("bwrap not found. Install it with: sudo apt install bubblewrap")

    kind = value = local_name = None
    if a.local:
        try:
            kind, value, local_name = parse_local(a.local)
        except (ValueError, OSError, LookupError) as e:
            p.error(f"--local {a.local}: {e}")
        local_name = a.local_name or local_name
        if not re.fullmatch(r"\w[\w.-]*", local_name) or local_name in NAMES:
            p.error(f"cannot use {local_name!r} as the local AI's name; choose one with --local-name")
        if kind != "url" and not shutil.which(a.llama_server):
            p.error(f"{a.llama_server} not found. Install llama.cpp (https://github.com/ggml-org/llama.cpp) "
                    "or point to it with --llama-server")
    elif a.only == []:
        p.error("nobody to ask")
    question = pathlib.Path(a.question).read_text()
    raw = pathlib.Path(a.agents_md).read_bytes()  # stops here if missing
    if not raw.strip():
        p.error(f"{a.agents_md} is empty")
    agents_md = raw.decode() + "\n---\n"
    md_note = f"{a.agents_md} (sha256 {hashlib.sha256(raw).hexdigest()[:12]})"

    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    out = pathlib.Path(a.out or f"kuchigenka-{stamp}.md")
    work = out.with_suffix("")  # e.g. kuchigenka-20261218-164500/0/gemini/

    proc, url = None, value
    if kind in ("repo", "file"):
        work.mkdir(parents=True, exist_ok=True)
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))  # so that llama-server is stopped too
        try:
            proc, url = start_llama(kind, value, a, work / "llama-server.log")
        except RuntimeError as e:
            sys.exit(str(e))

        def quit_now(sig, _):
            # Stop llama-server first: Python waits for replies in progress before it exits
            stop_llama(proc)
            sys.exit(128 + sig)
        signal.signal(signal.SIGTERM, quit_now)
        signal.signal(signal.SIGINT, quit_now)
    try:
        debate(a, make_agents(a, local_name, url), question, agents_md, md_note, stamp, out, work,
               f"{local_name} = {value}" if value else None)
    finally:
        if proc:
            stop_llama(proc)


def debate(a, agents, question, agents_md, md_note, stamp, out, work, local_note):
    names = ", ".join(agents)

    def attachments(rdir, n):
        files = sorted(f for f in (rdir / n).rglob("*") if f.is_file())
        return "".join(f"\nAttachment: {f}\n" for f in files)
    log = out.open("w")
    log.write(f"# Debate log {stamp}\n\nParticipants: {names}\nAGENTS.md: {md_note}\n"
              + (f"Local AI: {local_note}\n" if local_note else "") + "\n"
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
    for r in range(1, a.n_rounds + 1):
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
              " | ".join(f"Round {r}" for r in range(1, a.n_rounds + 1)) + " |\n|---|" +
              "---|" * a.n_rounds + "\n")
    for n in agents:
        log.write(f"| {n} | " + " | ".join(stances[n]) + " |\n")
    log.close()
    print(f"Log: {out}")


if __name__ == "__main__":
    main()
