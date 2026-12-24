"""live - each saver in a real session: install it in a throwaway repo, run real headless sessions built to trigger
it, and say whether its hook fired where the model could see it. armer (benchGHM.py --armer) hands a hook planted
input; this runs Claude Code itself, so it also proves the hook is wired, gets the event, and that Claude Code
passes its answer on (2026-11-28 it found two memory.errors bugs and showed Write no longer echoes a file).

    python workshop/bench/liveGHM.py <case> [<case> ...] [--model haiku]
    python workshop/bench/liveGHM.py all [--model haiku]          writes workshop/bench/LIVE.md

Spends tokens: one to four short sessions per case (all 21 on Haiku: about $0.16, 2026-11-28). Each session's stream
goes to scratch/live/<case>.<n>.jsonl. LIVE_GHM=<a checkout> tests another checkout's pieces.

A case: pieces (paths under loadout/, with args), plant (files before the first session), steps, want.
A step is one of:
  {"prompt": str, "resume": bool, "plant": {...}, "debug": bool, "env": {...}}   a headless session (resume: continue
                                                                     the last one; env: variables for it, e.g. a threshold;
                                                                     debug: --debug=hooks, its stderr searched too)
  {"cmd": [argv...]}                                                 a command run in the repo (its output searched)
want: strings, every one of which must be found in the LAST step's hook outputs, tool results or command output.
       A want must be text only the piece makes appear: not a word from the prompt, the planted files or the start rules (2026-12-11:
       "refused", "bananas", "CLAUDE.md", "alpha", "?" all matched with the piece off). "!word" must be absent.
"""

import json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

GHM = Path(os.environ.get("LIVE_GHM") or Path(__file__).resolve().parents[2])
OUT = Path(__file__).resolve().parent / "LIVE.md"
RUNS = Path(__file__).resolve().parents[2] / "scratch" / "live"
H = ".claude/hooks/"
TOOLS = ["--allowedTools", "Bash", "Read", "Edit", "Write", "Glob", "Grep"]
S = lambda p, **k: {"prompt": p, **k}  # noqa: E731
LONGDIR = "src/very_long_module_directory_name/another_long_sub_folder"

CASES = {
    "trim.predict": (["kits/shrink/trim/trim.predict"], {},
                     [S("Run this exact shell command and nothing else: seq 1 300 # expect: 300")], ["as predicted"]),
    "trim.echo": (["kits/shrink/trim/trim.echo"], {},
                  [S("Run this exact shell command and nothing else:\ncat <<'EOF'\n" + "".join(
                      f"This is line {i} of the notes text, kept for the echo test.\n" for i in range(1, 31)) + "EOF")],
                  ["[trim.echo"]),
    "trim.install": (["kits/shrink/trim/trim.install"], {},
                     [S("Run this exact command and nothing else: pip install -v --no-cache-dir --target ./vend requests")],
                     ["[trim.install"]),
    "trim.blob": (["kits/shrink/trim/trim.blob"], {"data.txt": "header\n" + "QUJD" * 1500 + "\nfooter\n"},
                  [S("Run this exact shell command and nothing else: cat data.txt")], ["[trim.blob"]),
    "trim.novel": (["kits/shrink/trim/trim.novel"], {},
                   [S("Run `seq 1 400` in the shell. Then run `seq 1 405` in the shell. Nothing else.")], ["[trim.novel"]),
    "trim.paths": (["kits/shrink/trim/trim.paths"], {f"{LONGDIR}/f{i}.txt": "x\n" for i in range(40)},
                   [S("Run this exact shell command and nothing else: find \"$PWD\" -name '*.txt'")], ["[trim.paths"]),
    "reads.search": (["kits/find/reads/reads.search"], {f"{LONGDIR}/f{i}.txt": "x\n" for i in range(40)},
                     [S("Use the Glob tool with pattern **/*.txt. Then use the Glob tool again with the very same "
                        "pattern. Nothing else.")], ["[reads.search"]),
    "recall.absent": (["kits/find/recall/recall.absent"], {"README.md": "hi\n"},
                      [S("Use the Glob tool to look for **/config.yaml. Report what you found. Nothing else."),
                       S("Say OK.")], ["[recall.absent", "config.yaml"]),
    "tests.syntax": (["kits/test/tests/tests.syntax"], {},
                     [S("With the Write tool, create bad.py whose whole text is: def f(:\n Do nothing else, do not "
                        "fix it.")], ["[tests.syntax"]),
    "tests.autotest": (["kits/test/tests/tests.autotest"],
                       {"calc.py": "def add(a, b):\n    return a + b\n",
                        "tests/test_calc.py": "from calc import add\n\ndef test_add():\n    assert add(2, 2) == 4\n"},
                       [S("With the Edit tool, add a comment line '# adds' at the top of calc.py. Do not run anything.")],
                       ["passed"]),
    "memory.errors": (["kits/remember/memory/memory.errors"],
                      {"app.py": "import json\nprint(json.loads(open('conf.json').read())['name'])\n"},
                      [S("Run `python3 app.py`. It fails. Fix it by creating conf.json with {\"name\": \"x\"}, then run "
                         "`python3 app.py` again. Nothing else."),
                       S("Run `python3 app.py` once and report. Do not fix anything.", plant={"conf.json": None})],
                      ["[memory.errors"]),
    "recall.again+budget.price": (["kits/find/recall/recall.again", "kits/limit/budget/budget.price"], {},
                                  [S("Create the file greeting_message.txt holding the words hello there friend, "
                                     "then list the folder contents", env={"GHM_PRICE_TAG": "1"})] * 4,
                                  ["[recall.again", "[budget.price"]),
    "glossary.compile": (["kits/shrink/glossary/glossary.compile"], {f"{LONGDIR}/m{i}.py": "x = 1\n" for i in range(12)},
                         [S("Run this exact shell command and nothing else: find . -name '*.py' | sort")] * 3 +
                         [S("Run this exact shell command and nothing else: find . -name '*.py' | sort; "
                            "find . -name '*.py' | sort")],
                         ["{§"]),
    "cache.freeze": (["kits/limit/cache/cache.freeze"], {"CLAUDE.md": "# rules\n"},
                     [S("Say OK."), S("Say OK.", resume=True), S("Say OK.", resume=True),
                      S("With the Edit tool, append the line '- be brief' to CLAUDE.md.", resume=True)],
                     ["cache.freeze:"]),
    "compact.drop": (["kits/remember/compact/compact.drop"], {"big.txt": "".join(f"configuration_value_{i} = enabled_setting_{i}\n" for i in range(200))},
                     [S("Run `cat big.txt` in the shell. Then run, one call each, `echo a1`, `echo a2`, `echo a3`, "
                        "`echo a4`, `echo a5`, `echo a6`. Then say OK."), S("/compact", resume=True, debug=True)],
                     ["compact.drop:"]),
    "compact.rejected": (["kits/remember/compact/compact.rejected"], {},
                         [S("Read the [compact.rejected ...] rule you were told at start, and use it to record that you "
                            "turned down the approach 'store sessions in redis' because 'too heavy for a CLI'."),
                          S("/compact", resume=True, debug=True)], ["carry these word for word"]),
    "memory.decay": (["kits/remember/memory/memory.decay"], {"memory/note-a.md": "# a\nfact a\n",
                                                             "memory/note-b.md": "# b\nfact b\n"},
                     [S("Read memory/note-a.md with the Read tool. Nothing else."),
                      {"cmd": ["python3", H + "memory_decay.py", "cold", ".", "--days", "0"]}], ["note-b"]),
    "index.cold": (["kits/find/index/index.cold"], {},
                   [{"cmd": ["python3", "-c", "1"], "old": True},
                    {"cmd": ["python3", H + "cold_files.py", ".", "--write", "--days", "30", "--min", "1"]},
                    S("Use the Grep tool to search for the word NEEDLEWORD. Report the files it is in.")],
                   ["No files", "NOT_FOUND_MARK"]),
    "cache.lint": (["kits/limit/cache/cache.lint"], {},
                   [{"cmd": ["python3", "-c", "import json,pathlib;p=pathlib.Path('.claude/settings.json');s=json.loads(p.read_text()) if p.is_file() else {};"
                             "s.setdefault('hooks',{}).setdefault('SessionStart',[]).append({'hooks':[{'type':'command','command':'date +%s%N'}]});"
                             "p.write_text(json.dumps(s))"]},
                    {"cmd": ["python3", H + "cache_lint.py"]}], ["date +%s%N"]),
    "budget.window": (["kits/limit/budget/budget.window"], {},
                      [S("Say OK."), {"cmd": ["python3", H + "usage_window.py", "now"]}], ["resets"]),
    "tools.unused+connectors": (["kits/limit/tools/tools.unused", "kits/limit/tools/tools.connectors --cloud-unused"], {},
                                [S("Say OK."), S("Say OK."),
                                 {"cmd": ["python3", str(GHM / "loadout/kits/limit/tools/tools.unused/install.py"), "."]},
                                 {"cmd": ["python3", str(GHM / "loadout/kits/limit/tools/tools.connectors/install.py"), ".", "--unused"]},
                                 {"cmd": ["python3", "-c", "import json;print(json.load(open('.claude/settings.json'))['permissions']['deny'])"]}],
                                ["mcp__claude-code-remote__create_trigger"]),
}


# More cases live in workshop/bench/livecases/*.py: each file defines CASES the same way, with S and LONGDIR given.
for _f in sorted((Path(__file__).resolve().parent / "livecases").glob("*.py"), key=lambda p: p.name):
    _ns = {"S": S, "LONGDIR": LONGDIR, "__file__": str(_f)}
    exec(compile(_f.read_text(encoding="utf-8"), str(_f), "exec"), _ns)
    _dup = set(_ns["CASES"]) & set(CASES)
    if _dup:
        raise SystemExit(f"liveGHM: {_f.name} repeats cases {sorted(_dup)}")
    CASES.update(_ns["CASES"])


def git(repo: Path, *args, env=None):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=repo, capture_output=True, env=env)


def plant(repo: Path, files: dict):
    for rel, text in files.items():
        if text is None:
            (repo / rel).unlink(missing_ok=True)
            continue
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8")


def found_in(stdout: str) -> str:
    """The text the model could see, or that a hook said: hook outputs, tool results, the final result."""
    bits = []
    for line in stdout.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("type") == "system" and "hook" in str(ev.get("subtype")):
            bits.append(str(ev.get("output") or "") + str(ev.get("stdout") or ""))
        elif ev.get("type") == "user":
            bits.append(json.dumps(ev.get("message")))
        elif ev.get("type") == "result":
            bits.append(str(ev.get("result")) + json.dumps(ev.get("permission_denials") or []))
    return "\n".join(bits)


def run(name: str, model: str) -> dict:
    pieces, files, steps, want = CASES[name]
    repo = Path(tempfile.mkdtemp(prefix=f"live-{name.replace('+', '-')}-"))
    git(repo, "init", "-q")
    plant(repo, files)
    if name == "index.cold":   # an old folder holding the needle, a new one without it
        plant(repo, {"old/vendor/lib.txt": "NEEDLEWORD here\n"})
        old = dict(os.environ, GIT_AUTHOR_DATE="2020-01-01T00:00:00", GIT_COMMITTER_DATE="2020-01-01T00:00:00")
        git(repo, "add", "-A", env=old)
        git(repo, "commit", "-qm", "old", env=old)
        plant(repo, {"new/main.txt": "nothing\n"})
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "seed", "--allow-empty")
    for line in pieces:
        words = line.split()
        done = subprocess.run([sys.executable, str(GHM / "loadout" / words[0] / "install.py"), str(repo), *words[1:]],
                              capture_output=True, text=True)
        if done.returncode:
            return {"case": name, "result": "INSTALL FAILED", "detail": (done.stdout + done.stderr)[-500:]}
    RUNS.mkdir(exist_ok=True)
    session, text, cost = None, "", 0.0
    for n, step in enumerate(steps):
        plant(repo, step.get("plant") or {})
        if "cmd" in step:
            if step.get("old"):
                continue
            done = subprocess.run(step["cmd"], cwd=repo, capture_output=True, text=True, timeout=600)
            text = done.stdout + done.stderr
            (RUNS / f"{name}.{n}.txt").write_text(text, encoding="utf-8")
            continue
        argv = [shutil.which("claude"), "-p", step["prompt"], "--model", model, "--output-format", "stream-json",
                "--verbose", "--include-hook-events", "--max-turns", "8", *TOOLS]
        if step.get("resume") and session:
            argv += ["--resume", session]
        if step.get("debug"):
            argv += ["--debug=hooks"]
        done = subprocess.run(argv, cwd=repo, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=900,
                              env=dict(os.environ, **(step.get("env") or {})))   # env: a piece's knob, pinned per step
        (RUNS / f"{name}.{n}.jsonl").write_text(done.stdout + "\n#stderr\n" + done.stderr, encoding="utf-8")
        for line in done.stdout.splitlines():
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            session = ev.get("session_id") or session
            if ev.get("type") == "result":
                cost += float(ev.get("total_cost_usd") or 0)
        text = found_in(done.stdout) + ("\n" + done.stderr if step.get("debug") else "")
        time.sleep(1)
    if name == "index.cold":   # the needle sits only in the cold folder: a search must not name it
        hit = "old/vendor/lib.txt" in text
        ignore = (repo / ".ignore").read_text() if (repo / ".ignore").is_file() else ""
        graph = (repo / ".graphifyignore").read_text() if (repo / ".graphifyignore").is_file() else ""
        rule = lambda body: any(x.strip().strip("/") == "old" for x in body.splitlines() if not x.lstrip().startswith("#"))
        ran = "no files" in text.lower()   # the Grep tool answered empty: the search ran and found nothing, it was not skipped
        ok = (not hit) and ran and rule(ignore) and rule(graph)   # was `"old" in ignore`: the marker comment says "folders"/"long"
        return {"case": name, "result": "FIRED" if ok else "NOT SEEN", "detail": f"search named cold file: {hit}; search ran empty: {ran}; "
                f".ignore has an old rule: {rule(ignore)}; .graphifyignore has one: {rule(graph)}",
                "cost_usd": round(cost, 4), "repo": str(repo)}
    # a want starting with "!" must NOT be found (the unaided answer's words); the others must be
    missing = [w for w in want if (w[1:].lower() in text.lower()) if w.startswith("!")] + \
              [w for w in want if not w.startswith("!") and w.lower() not in text.lower()]
    return {"case": name, "result": "FIRED" if not missing else "NOT SEEN", "missing": missing,
            "cost_usd": round(cost, 4), "repo": str(repo)}


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--model"]
    model = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else "haiku"
    args = [a for a in args if a != model]
    if not args:
        sys.exit("usage: python -B workshop/bench/liveGHM.py all | <case>... [--model M]   (runs Claude Code: spends tokens)\ncases: " + " ".join(CASES))
    names = list(CASES) if args == ["all"] else args
    RUNS.mkdir(parents=True, exist_ok=True)
    rows = []
    for n in names:
        try:
            r = run(n, model)
        except Exception as e:  # noqa: BLE001
            r = {"case": n, "result": "HARNESS ERROR", "detail": repr(e)[:300]}
        print(json.dumps(r), flush=True)
        rows.append(r)
        with open(RUNS / "results.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(r) + "\n")
    if args == ["all"]:
        lines = ["# LIVE: each saver in a real session", "", f"Generated by `workshop/bench/liveGHM.py all` on "
                 f"{time.strftime('%Y-%m-%d')}, model {model}. Do not edit by hand.", "",
                 "| case | result | cost (USD) | missing |", "|---|---|---|---|"]
        lines += [f"| {r['case']} | {r['result']} | {r.get('cost_usd', '')} | {', '.join(r.get('missing') or []) or r.get('detail', '')} |"
                  for r in rows]
        lines += ["", f"{sum(r['result'] == 'FIRED' for r in rows)} of {len(rows)} fired; "
                  f"${sum(float(r.get('cost_usd') or 0) for r in rows):.4f} in all."]
        OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
