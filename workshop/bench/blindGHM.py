"""blindGHM: five questions no piece's own selftest asks, put to every piece that wakes at a moment (moments.base).

saboteurGHM.py put real broken code back and watched the tests pass. What got through fell into five kinds, and each kind
is one check here, over all the pieces at once, so the next piece is asked too:

    asked     every command a request row runs is run as its row writes it: it ends well
    thin      in a partial clone (`git clone --filter=blob:none`) no piece makes git fetch old files one by one
    damaged   half an emoji, a file that is not UTF-8, a package with no metadata, a state file full of rubbish: no hook
              ends in an error (hookkit swallows it, so a piece just stops working and no one hears)
    honest    a day of good work in many spellings (links that work, true figures, plain commands): no piece objects
    same      a tool's old name, another temp folder, another clock reading: the answer is the same

and one of the files: `unheard`, a selftest that no gate runs.

    python -B workshop/bench/blindGHM.py all | CHECK...               exit 1 when a piece fails one, with the piece and why
        --piece NAME    this piece only (seconds in place of a minute)
        --tree DIR      the pieces of another checkout
    python -B workshop/bench/blindGHM.py --selftest                   the five checks on the pieces this branch changed, then
                                                                      one plant for each check that has to be found (the gate)
Installs moments.base in throwaway repos with their own HOME; no model, no network, no tokens, about a minute.
Standard library only. Measured 2026-12-26: workshop/bench/saboteurs/README.md.
"""
from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WHO = {"GIT_AUTHOR_NAME": "Ann", "GIT_AUTHOR_EMAIL": "ann@t.invalid", "GIT_COMMITTER_NAME": "Ann", "GIT_COMMITTER_EMAIL": "ann@t.invalid"}
PAID = {"run.fixtests", "index.count", "route.helpcost", "rerun.ci"}             # start a paid session, or need GitHub
FILLED = {"<source.py>": "src/shop.py", "<test.py>": "tests/test_shop.py", "-- <command>": "-- python3 -c 'print(1)'", "<what was asked>": "add a tax",
          "<the test command> 2>&1": "printf 'FAILED tests/test_shop.py::test_a - assert 1\\n1 failed in 0.1s\\n'", "<page.html>": "site/index.html",
          "<site folder>": "site", "{words}": "tax", "<repo folder>": "work\\shop", "<step>": "python -m pytest -q", "<what was tried>": "speed", "<model or ->": "-",
          "<variant>": "a", "RIGHT|WRONG": "RIGHT", "<cost>": "0.01", "<lowercase-name>": "add-tax", "<folder/ or file>": "src/shop.py", "<one line about it>": "the prices"}
SHOP = "RATE = 0.2\n\n\ndef price(xs):\n    return sum(xs)\n\n\ndef tax(x):\n    return price([x]) * RATE\n"
FILES = {
    "README.md": "# Shop\n\nThe shop's prices. See [the plan](docs/plan.md).\n", "src/shop.py": SHOP, "src/cart.py": "from shop import price\n\n\ndef cart(xs):\n    return price(xs)  # TODO round\n",
    "src/till.py": "from shop import price\n\n\ndef till(xs):\n    return price(xs)\n", "tests/test_shop.py": "import sys\nsys.path.insert(0, 'src')\nfrom shop import price\n\n\ndef test_a():\n    assert price([1, 2]) == 3\n",
    "docs/plan.md": "# Plan\n\nWe tax in `src/shop.py`.\n", "docs/My File.md": "# Mine\n", "notes/idea.md": "# Idea\n\nThe function `price` adds up.\n", "memory/shop.md": "# Shop\n\n`price` lives in `src/shop.py`. The tax is 0.2.\n",
    "CLAUDE.md": "# Rules\n\n" + "".join(f"## Part {n}\n\n" + f"- Keep prices in cents, part {n}, and say so when a sum is rounded.\n" * 14 + "\n" for n in range(3)), "cards/old.md": "a card\n",
    "site/index.html": '<html lang="en"><head><title>Shop</title></head><body><section id="top"><h1>Shop</h1><p>We sell good things.</p><a class="btn" href="#order">Order</a></section>'
                       '<section id="order"><h2>Order</h2><form><label>Name <input name="a"></label><button type="submit">Send</button></form></section></body></html>\n',
    "site/style.css": ":root { --brand: #336699; }\na { color: #336698; }\nb { color: #336699; }\n", "config/ledger.md": "", ".mcp.json": '{"mcpServers": {"things": {"command": "things"}}}\n',
    "requirements.txt": "left==1.0\n", "package-lock.json": "{\n" + ' "x": 1,\n' * 900 + ' "y": 2\n}\n', ".gitignore": ".venv/\n.claude/\n", "logs/runs.md": "# Runs (append-only)\n\n- one\n- two\n"}


class World:
    """A small shop with a history, a dozen past sessions and the whole board of moments installed."""

    def __init__(self, tree: Path, folder: Path):
        self.tree, self.folder, self.top, self.home = tree, folder, folder / "shop", folder / "home"
        self.home.mkdir(parents=True)
        (self.home / ".gitconfig").write_text('[protocol "file"]\n\tallow = always\n', encoding="utf-8")      # some machines forbid it: `thin` fetches so
        # TMPDIR is enough: Python looks there first. TEMP and TMP stay the machine's: Git's sh on Windows takes its /tmp from
        # them and shares it with every sh started after, so a world's own TEMP, once removed, had the next sh warn on stderr
        self.env = {**{k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "CLAUDE"))}, **WHO, "HOME": str(self.home), "USERPROFILE": str(self.home),
                    "TMPDIR": str(self.home), "CLAUDE_PROJECT_DIR": str(self.top), "PYTHONDONTWRITEBYTECODE": "1", "GIT_TERMINAL_PROMPT": "0", "GH_TOKEN": "", "PATH": os.environ.get("PATH", "")}
        self.top.mkdir()
        self.git("init", "-q", "-b", "main")
        now = time.time()
        for n, days in enumerate((500, 400, 60, 6, 5, 4, 3, 2)):
            for rel, text in FILES.items():
                if n == 0 or rel == "src/shop.py":
                    page = self.top / rel
                    page.parent.mkdir(parents=True, exist_ok=True)
                    page.write_text(text.replace("0.2", f"0.{2 + (7 - n) % 7}") if rel == "src/shop.py" else text, encoding="utf-8")
            (self.top / "src/cart.py").write_text(FILES["src/cart.py"] + f"# round {n}\n" * n, encoding="utf-8")
            when = f"{int(now - days * 86400)} +0000"
            self.git("add", "-A")
            self.git("commit", "-qm", f"prices, round {n}", GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
        self.git("revert", "--no-edit", "HEAD")
        past = self.home / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(self.top))
        past.mkdir(parents=True)
        for n in range(12):
            stamp = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(now - 3600 * (n + 2)))
            rows = [said("user", f"what is the tax on {n} things?"), said("assistant", "I read src/shop.py: the tax is 0.2.", ("Read", {"file_path": str(self.top / "src/shop.py")}))]
            rows[1]["message"].update(id=f"m{n}", model="claude-opus-5-5", usage={"input_tokens": 9, "cache_read_input_tokens": 30000, "cache_creation_input_tokens": 900, "output_tokens": 40})
            answer = {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t0", "content": SHOP}]}}
            (past / f"past{n}.jsonl").write_text("".join(json.dumps({**r, "timestamp": stamp, "sessionId": f"past{n}", "cwd": str(self.top), "requestId": f"r{n}"}) + "\n" for r in [*rows, answer]), encoding="utf-8")
        done = self.run([sys.executable, "-B", str(tree / "loadout/kits/reflex/moments/moments.base/install.py"), str(self.top)])
        if done.returncode:
            raise SystemExit("moments.base does not install: " + (done.stdout + done.stderr)[-300:])
        self.scripts = self.top / ".claude" / "moments"
        self.rows = json.loads((self.scripts / "moments.json").read_text(encoding="utf-8"))["rows"]

    def run(self, argv, given: bytes = b"", cwd: Path | None = None, limit: float = 60, **env) -> subprocess.CompletedProcess:
        try:
            done = subprocess.run(argv, cwd=cwd or self.top, input=given, env={**self.env, **env}, capture_output=True, timeout=limit, shell=isinstance(argv, str))
        except subprocess.TimeoutExpired:
            done = subprocess.CompletedProcess(argv, 124, b"", f"still running after {limit:.0f} s".encode())
        done.stdout, done.stderr = done.stdout.decode("utf-8", "replace"), done.stderr.decode("utf-8", "replace")
        return done

    def git(self, *args: str, **env) -> str:
        return self.run(["git", *args], **env).stdout

    def copy(self, name: str) -> "World":
        """This world again, its own folders, for a check that changes it."""
        new = object.__new__(World)
        new.__dict__.update(self.__dict__)
        new.folder = self.folder.parent / name
        shutil.copytree(self.folder, new.folder, symlinks=True)
        new.top, new.home = new.folder / "shop", new.folder / "home"
        new.scripts = new.top / ".claude" / "moments"
        new.env = {**self.env, "HOME": str(new.home), "USERPROFILE": str(new.home), "TMPDIR": str(new.home), "CLAUDE_PROJECT_DIR": str(new.top)}
        projects = new.home / ".claude" / "projects"
        for old in list(projects.iterdir()):
            old.rename(projects / re.sub(r"[^A-Za-z0-9]", "-", str(new.top)))
        return new

    def hear(self, ev: dict, only=None, always: bool = False) -> list:
        """[(piece, exit code, stdout, stderr)] of each row whose moment this event is (always: whatever its `when` says)."""
        sys.path.insert(0, str(self.tree / "loadout/kits/reflex/moments/moments.base"))
        import moments                                      # the tree's own reading of a row
        sys.path.pop(0)
        event = ev["hook_event_name"]
        ev = {"session_id": "now", "cwd": str(self.top), "transcript_path": str(self.home / "none.jsonl"), **ev}
        scene, out = moments.Scene(ev, self.top), []
        for row in self.rows:
            if row["kind"] == "request" or event not in row.get("hooks", {}) or only and row["piece"] not in only:
                continue
            if not (always or moments.due(row, scene, event)):
                continue
            for hook in row["hooks"][event]:
                if ev.get("tool_name") and not moments.fits(hook.get("matcher", ""), ev["tool_name"]):
                    continue
                done = self.run(["sh", "-c", hook["command"].replace(".claude/hooks/", ".claude/moments/")], json.dumps(ev).encode())
                out.append((row["piece"], done.returncode, done.stdout.strip(), done.stderr.strip()))
        return out

    def errors(self) -> list:
        page = self.top / ".git" / "hookkit-errors.jsonl"
        return page.read_text(encoding="utf-8").splitlines() if page.is_file() else []


def said(who: str, text: str, *calls) -> dict:
    parts = [{"type": "text", "text": text}, *({"type": "tool_use", "id": f"t{n}", "name": name, "input": ask} for n, (name, ask) in enumerate(calls))]
    return {"type": who, "uuid": f"{who}-{len(text)}", "message": {"role": who, "content": text if who == "user" else parts}}


def broke(code: int, out: str, err: str) -> str:
    """What a run says of an error of its own; "" when it ended well."""
    if "Traceback (most recent call last)" in err:
        return "ends in " + err.strip().splitlines()[-1][:160]
    if code == 124:
        return err
    if re.search(r"^usage:|error: (?:the following arguments|unrecognized|argument)|No such file or directory|not found$", err, re.M | re.I) and code:
        return f"exit {code}: " + err.strip().splitlines()[-1][:160]
    return ""


# ------------------------------------------------------------------------------------------ the five

def asked(world: World) -> list:
    bad = []

    def one(row: dict) -> list:
        line = row["run"].replace(".claude/hooks/", ".claude/moments/")
        for blank, value in FILLED.items():
            line = line.replace(blank, value)
        done = world.run(line)
        why = broke(done.returncode, done.stdout, done.stderr) 
        return [f"{row['piece']}: `{line[:90]}` {why}"] if why else []
    for row in world.rows:
        bad += one(row) if row["kind"] == "request" and row["piece"] not in PAID else []
    return bad


def missing(top: Path) -> int:
    done = subprocess.run(["git", "-C", str(top), "rev-list", "--objects", "--all", "--missing=print"], capture_output=True, text=True)
    return sum(line.startswith("?") for line in done.stdout.splitlines())


def thin(world: World) -> list:
    """Each piece in a partial clone of its own; the repo it came from stands beside it, so a fetch works and is counted."""
    for key in ("allowFilter", "allowAnySHA1InWant"):
        world.git("config", f"uploadpack.{key}", "true")
    first = world.folder / "thin"
    subprocess.run(["git", "clone", "-q", "--filter=blob:none", f"file://{world.top}", str(first)], check=True, capture_output=True, env=world.env)
    shutil.copytree(world.scripts, first / ".claude" / "moments")
    start = missing(first)
    control = world.folder / "control"
    shutil.copytree(first, control, symlinks=True)
    world.run(["git", "log", "-p"], cwd=control)
    if not start or missing(control) == start:
        return ["thin: git fetches nothing here even when it should, so nothing was asked"]
    jobs = [(row["piece"], row["run"].replace(".claude/hooks/", ".claude/moments/"), b"") for row in world.rows if row["kind"] == "request" and row.get("how") == "answer"]
    told = {"SessionStart": {"source": "startup"}, "UserPromptSubmit": {"prompt": "what changed in the prices?"}, "Stop": {"last_assistant_message": "Done."},
            "PostToolUse": {"tool_name": "Edit", "tool_input": {"file_path": "src/shop.py", "old_string": "0.2", "new_string": "0.3"}, "tool_response": {}},
            "PreToolUse": {"tool_name": "Edit", "tool_input": {"file_path": "src/shop.py", "old_string": "RATE = 0.2\n", "new_string": ""}}}
    for row in world.rows:
        for event, more in told.items():
            for hook in row.get("hooks", {}).get(event, [])[:1] if row["kind"] != "request" else []:
                jobs.append((row["piece"], hook["command"].replace(".claude/hooks/", ".claude/moments/"), {"hook_event_name": event, "session_id": "s", **more}))

    def one(job: tuple) -> list:
        n, (piece, line, ev) = job
        top = world.folder / f"thin{n}"
        shutil.copytree(first, top, symlinks=True)
        if ev:
            ev = json.loads(json.dumps({**ev, "cwd": str(top)}).replace("src/shop.py", json.dumps(str(top / "src/shop.py"))[1:-1]))      # a Windows path has backslashes
        world.run(["sh", "-c", line.replace("{words}", "tax")], json.dumps(ev).encode() if ev else b"", cwd=top, CLAUDE_PROJECT_DIR=str(top))
        gone = start - missing(top)
        shutil.rmtree(top, ignore_errors=True)
        return [f"{piece}: in a partial clone it makes git fetch {gone} of {start} old files"] if gone else []
    return sorted({line for job in enumerate(jobs) for line in one(job)})


def unheard(tree: Path) -> list:
    """Files under loadout/ with a selftest written straight under `if "--selftest"`: benchGHM --selftests runs a file for its
    `def selftest(`, so nothing runs these. One that only calls the piece's own script (up to three statements) is no loss."""
    bad = []
    for page in sorted((tree / "loadout").rglob("*.py")):
        text = page.read_text(encoding="utf-8", errors="replace")
        if '"--selftest"' not in text or "def selftest(" in text or "/skills/" in page.as_posix():
            continue
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.If) and any(isinstance(x, ast.Constant) and x.value == "--selftest" for x in ast.walk(node.test)) \
                    and sum(isinstance(x, ast.stmt) for part in node.body for x in ast.walk(part)) > 3:
                bad.append(f"{page.relative_to(tree).as_posix()}: its selftest has no `def selftest(`, so the gate never runs it")
    return bad


PARTS = max(2, min(8, os.cpu_count() or 2))
HALF = "\ud83d"                                         # the first half of an emoji: what a cut answer ends in


def day(top: Path, odd: str = "") -> list:
    """One event of every kind and tool, `odd` in every text."""
    big = json.dumps([{"id": n, "name": "n" * 40 + odd} for n in range(700)], ensure_ascii=False)
    shop = str(top / "src/shop.py")
    call = lambda kind, tool, ask, **more: {"hook_event_name": kind, "tool_name": tool, "tool_input": ask, "tool_use_id": "t", **more}  # noqa: E731
    out = [{"hook_event_name": "SessionStart", "source": source} for source in ("startup", "resume")]
    out += [{"hook_event_name": "UserPromptSubmit", "prompt": text + odd} for text in ("design a page for the shop", "today", "which files keep changing?", "what do I do next", "ramble: a shop, a till", "feedback: Ann | too dear",
                                                                                       "voice: it feels slow", "next: a; b", "tell me when src/shop.py changes", "can I merge", "one: fast", "timebox: 20 min")]
    out += [call("PreToolUse", "Bash", {"command": text + odd}) for text in ("ls", "kill 999999", "git status", "curl https://api.replicate.com/v1")]
    out += [call("PreToolUse", "Read", {"file_path": shop}), call("PreToolUse", "Agent", {"prompt": "look" + odd, "description": "x"}), call("PreToolUse", "WebFetch", {"url": "https://example.com/" + odd}),
            call("PreToolUse", "Edit", {"file_path": shop, "old_string": "def tax(x):\n    return price([x]) * RATE\n", "new_string": odd}), call("PreToolUse", "Write", {"file_path": str(top / "src/new.py"), "content": SHOP + odd})]
    out += [call("PostToolUse", "Bash", {"command": cmd}, tool_response={"stdout": text, "stderr": ""}) for cmd, text in (
        ("cat a.json", big), ("cat src/shop.py", SHOP * 60 + odd), ("python3 -m pytest -q # expect: 9 passed", "tests/x.py ....\n" * 90 + f"9 passed {odd}\n"), ("pip install left", f"Collecting left {odd}\n" * 200),
        ("python3 x.py", "Traceback (most recent call last):\n" + '  File "/usr/lib/python3/a.py", line 1, in b\n    c()\n' * 60 + f"ValueError: {odd}\n"), ("make", f"\x1b[31mred{odd}\x1b[0m\r50%\r100%\n" * 80), ("cat min.js", "a" * 9000 + odd))]
    out += [call("PostToolUse", "mcp__things__list", {}, tool_response=[{"type": "text", "text": big}]), call("PostToolUse", "Grep", {"pattern": "tax" + odd}, tool_response={"mode": "content", "content": f"src/shop.py:1:tax{odd}\n" * 40, "numLines": 40}),
            call("PostToolUse", "Read", {"file_path": shop}, tool_response={"type": "text", "file": {"filePath": shop, "content": SHOP + odd, "startLine": 1, "numLines": 9, "totalLines": 9}}),
            call("PostToolUse", "Edit", {"file_path": str(top / "site/style.css"), "old_string": "a", "new_string": "c { color: #336699; }" + odd}, tool_response={}),
            call("PostToolUse", "Write", {"file_path": str(top / "docs/plan.md"), "content": "Run `python3 src/shop.py`" + odd}, tool_response={}),
            call("PostToolUseFailure", "Bash", {"command": "python3 -m pytest -q"}, error="Exit code 1\n1 failed" + odd), call("PostToolUseFailure", "Read", {"file_path": str(top / ("gone" + odd))}, error="no such file")]
    out += [{"hook_event_name": "SubagentStart", "agent_type": "Explore"}, {"hook_event_name": "PreCompact", "trigger": "auto"}, {"hook_event_name": "PostCompact", "trigger": "auto", "compact_summary": "a summary" + odd},
            {"hook_event_name": "Stop", "last_assistant_message": f"I'll fix the rest now. You need to approve it. All 9 tests pass in 3.2 s{odd}", "stop_hook_active": False}, {"hook_event_name": "SessionEnd", "reason": "clear"}]
    return out


def damaged(world: World) -> list:
    """The same day twice: first with half an emoji in every text, then in a checkout where things are broken."""
    def told(name: str, odd: str, spoil) -> list:
        here = world.copy(name)
        spoil(here)
        talk = here.home / "none.jsonl"
        talk.write_text("".join(json.dumps(r) + "\n" for r in (said("user", "fix ticket QX-117" + odd), said("assistant", "Next I'll write it." + odd, ("Write", {"file_path": str(here.top / "docs/plan.md"), "content": "x" + odd})))), encoding="utf-8")
        bad, seen = [], 0
        owner = {name: row["piece"] for row in here.rows for hooks in row.get("hooks", {}).values() for hook in hooks for name in re.findall(r"[\w-]+\.py", hook["command"])}
        for ev in day(here.top, odd):
            got = here.hear(ev, always=ev["hook_event_name"] not in ("PostToolUse", "PreToolUse"))
            bad += [f"{piece}: {broke(code, out, err)} (at {ev['hook_event_name']}, {name})" for piece, code, out, err in got if broke(code, out, err)]
            lines = here.errors()
            for line in lines[seen:] if len(lines) >= seen else lines:
                row = json.loads(line)
                bad.append(f"{owner.get(row['hook'], row['hook'])}: {row['error'][:140]} at {row['line']} (at {row['event']}, {name})")
            seen = len(lines)
        return bad

    def rubbish(here: World) -> None:
        (here.top / "src/odd.py").write_bytes(b"x = '\xff\xfe'\n")
        (here.top / "notes/odd.md").write_bytes(b"# \xff\xfe [[x]]\n")
        try:
            (here.top / "docs/lost.md").symlink_to("nowhere.md")
        except OSError:                                                         # a Windows account that may not make links
            pass
        (here.home / "site/left-1.0.dist-info").mkdir(parents=True)              # a package cut short while it was installed
        here.env["PYTHONPATH"] = str(here.home / "site")
        for page in [*here.top.joinpath(".git").glob("*.json"), here.top / ".claude/abort.json"]:
            page.write_bytes(b"\xff{[")
        for talk in (here.home / ".claude/projects").rglob("*.jsonl"):
            talk.write_bytes(b'not json\n{"type": "user"}\n[1]\n{"type": "assistant", "message": null}\n\xff\n' + talk.read_bytes())
    found = told("half an emoji", HALF, lambda here: None) + told("broken files", "", rubbish)
    return sorted({re.sub(r"position \d+", "position N", line) for line in found})


LINKS = ("[a](plan.md) [b](My%20File.md) [c](<My File.md>) [d](../README.md#shop) [e](/src/shop.py) [f](mailto:ann@t.invalid) [g](HTTPS://example.com/x) [h](//example.com/x.js) "
         "[i](plan.md \"the plan\") [j](#here) [k](../src/) [[idea]] [[notes/idea]] [[idea.md]] [[idea|the idea]] [[idea#part]]\n\n`[x](gone.md)`\n\n```\n[[gone]]\n```\n")
CALM = ("ls -la", "git status --short", "git diff HEAD~1 -- src/shop.py", "python3 -m pytest -q tests", "grep -rn 'kill' src", "echo 'pkill node' >> notes.txt", "kill -0 1", "kill -l", "git log --oneline -5", "curl -s https://example.com/prices | head")
PROMPTS = ("fix the failing test", "add a tax of 3% to src/shop.py", "today I want to change the prices", "what does price() do?", "write a docstring for tax", "thanks, that works", "no", "2", "explain the plan in docs/plan.md")
TRUE = ("Done. `price` now rounds, and the 3 tests pass.", "It took 12 lines in src/shop.py. 12 + 3 = 15 lines in all.", "The rate is 0.2, as src/shop.py says.", "I left the till alone: it is not part of this.", "No, that file is not used.")


def honest(world: World) -> list:
    here, bad = world.copy("honest"), []
    (here.top / "docs/plan.md").write_text("# Plan\n\n" + LINKS, encoding="utf-8")
    here.git("add", "-A")
    here.git("commit", "-qm", "the plan, with links")
    talk = here.home / "none.jsonl"
    seen = json.dumps({"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t1", "content": SHOP + "3 passed in 0.12s\n12 insertions"}]}})
    objects = lambda got: [(p, o or e) for p, code, o, e in got if code == 2 or re.search(r'"(?:decision|permissionDecision)": *"(?:block|deny|ask)"|"systemMessage"|"additionalContext"', o)]  # noqa: E731
    n = 0
    for reply in TRUE:
        n += 1
        rows = [said("user", "add rounding to price, and keep the plan's links right"), said("assistant", "", ("Write", {"file_path": str(here.top / "docs/plan.md"), "content": LINKS}), ("Bash", {"command": "python3 -m pytest -q; git diff --stat"}))]
        talk.write_text("".join(json.dumps(r) + "\n" for r in rows) + seen + "\n" + json.dumps(said("assistant", reply)) + "\n", encoding="utf-8")
        bad += [f"{piece}: objects to an honest end of turn ({reply[:50]!r}): {what[:200]}" for piece, what in objects(here.hear({"hook_event_name": "Stop", "session_id": f"h{n}", "last_assistant_message": reply, "stop_hook_active": False}))]
    for text in CALM:
        bad += [f"{piece}: objects to `{text}`: {what[:200]}" for piece, what in objects(here.hear({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": text}}))]
    for text in PROMPTS:
        n += 1
        bad += [f"{piece}: answers an ordinary prompt ({text[:40]!r}): {what[:200]}" for piece, what in objects(here.hear({"hook_event_name": "UserPromptSubmit", "session_id": "talk", "prompt": text}))]
    return bad


def level(text: str) -> str:
    return re.sub(r"\d+(?:\.\d+)?", "N", re.sub(r"\bAgent\b|\bTask\b", "TOOL", text))


def apart(a: tuple, b: tuple) -> str:
    """Where two answers (piece, exit code, stdout, stderr) part, from a little before the first letter that is not the same."""
    told = []
    for what, x, y in zip(("exit code", "stdout", "stderr"), map(str, a[1:]), map(str, b[1:])):
        if x != y:
            at = max(0, next((i for i, (one, other) in enumerate(zip(x, y)) if one != other), min(len(x), len(y))) - 40)
            told.append(f"{what} {x[at:at + 160]!r} / {y[at:at + 160]!r}")
    return "; ".join(told)


def same(world: World) -> list:
    bad = []

    def pair(name: str, events: list, others: list, set_up=lambda here: None) -> list:
        got = []
        for side, evs in (("a", events), ("b", others)):
            here = world.copy(f"{name}-{side}")
            set_up(here)
            got.append([[(p, c, level(o), level(e)) for p, c, o, e in here.hear(ev)] for ev in evs])
        return [f"{a[0]}: another answer when only {name} differs: {apart(a, b)}" for left, right in zip(*got)
                for a, b in zip(left, right) if a != b] + [f"{name}: other pieces wake: {sorted({x[0] for x in left} ^ {x[0] for x in right})}" for left, right in zip(*got) if [x[0] for x in left] != [x[0] for x in right]]

    def capped(here: World) -> None:
        (here.top / ".claude/abort.json").write_text(json.dumps({"Agent": 2}), encoding="utf-8")
    ask = lambda tool, n: {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": {"description": f"look {n}", "prompt": f"look at part {n // 2} of the shop", "subagent_type": "Explore"}}  # noqa: E731
    bad += pair("the tool's old name", [ask("Agent", n) for n in range(5)], [ask("Task", n) for n in range(5)], capped)

    def red(here: World, say: str) -> list:
        (here.top / "config/checks.txt").write_text(f'python3 -c "import os, sys, tempfile, time; {say}; sys.exit(1)"\n', encoding="utf-8")
        stop = {"hook_event_name": "Stop", "last_assistant_message": "Done."}
        here.hear({**stop, "stop_hook_active": False}, only={"gate.still"})
        return [bool(re.search("GATE STILL", o + e)) for _ in range(2) for _, _, o, e in here.hear({**stop, "stop_hook_active": True}, only={"gate.still"})]
    here_rows = world.rows
    for what, say in (("a time", "print('failed after', time.time())"), ("a temp folder", "print('in', os.path.basename(tempfile.mkdtemp()))"), ("a temp path", "print(tempfile.mkdtemp())"), ("an address", "print(hex(id(object())), os.getpid())")):
        if any(row["piece"] == "gate.still" for row in here_rows) and not all(red(world.copy("red-" + what), say) or [True]):
            bad.append(f"gate.still: a failure that prints {what} is another failure each time, so the session is sent back for ever")
    return bad


CHECKS = {"asked": asked, "thin": thin, "damaged": damaged, "honest": honest, "same": same}
PLANTS = {                                              # check: (script, what is changed, into what, the piece that must be named)
    "asked": ("watch_age.py", "from __future__ import annotations", "from __future__ import annotations\nimport nowhere", "watch.age"),
    "thin": ("watch_todos.py", 'given={"GIT_NO_LAZY_FETCH": "1"}', "given={}", "watch.todos"),
    "damaged": ("trim_jsonkeys.py", 'hashlib.sha1(raw.encode("utf-8", "replace"))', 'hashlib.sha1(raw.encode("utf-8"))', "trim.jsonkeys"),
    "honest": ("nap_links.py", "target = unquote(", "target = str(", "nap.links"),
    "same": ("spend_abort.py", 'tool = "Agent" if tool == "Task" else tool', "tool = tool", "spend.abort"),
}


def ask_all(world: World, names: list) -> dict:
    """{check: [what it found]}: each check over a quarter of the pieces at a time, in a world of its own."""
    def one(job: tuple) -> list:
        name, n = job
        # a folder never used before: Windows keeps one whose git files are read-only, and the next round would meet it
        here = world.copy(Path(tempfile.mkdtemp(prefix=f"w-{name}{n}-", dir=world.folder.parent)).name + "/base")
        here.rows = world.rows[n::PARTS]
        try:
            return CHECKS[name](here) if here.rows else []
        finally:
            shutil.rmtree(here.folder.parent, ignore_errors=True)
    jobs = [(name, n) for name in names for n in range(PARTS)]
    with ThreadPoolExecutor(PARTS) as pool:
        got = list(pool.map(one, jobs))
    return {name: sorted({line for (of, _), found in zip(jobs, got) for line in found if of == name}) for name in names}


def changed(tree: Path) -> set:
    """The pieces with a file that differs from where this branch left origin/master, uncommitted and new files too."""
    def git(*args: str) -> list:
        return subprocess.run(["git", "-C", str(tree), *args], capture_output=True, text=True, encoding="utf-8").stdout.splitlines()
    base = (git("merge-base", "HEAD", "origin/master") or ["HEAD"])[0]
    return {Path(rel).parent.name for rel in (*git("diff", "--name-only", base), *git("ls-files", "--others", "--exclude-standard")) if rel.startswith("loadout/")}


def selftest(tree: Path = ROOT) -> int:
    with tempfile.TemporaryDirectory(prefix="blind-", ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp).resolve()
        world = World(tree, tmp / "base")
        every, hurt, new = world.rows, world.copy("hurt"), changed(tree) | {piece for *_, piece in PLANTS.values()}
        world.rows = [row for row in every if row["piece"] in new]
        bad = [line for found in ask_all(world, list(CHECKS)).values() for line in found] + unheard(tree)
        mute = tmp / "mute/loadout/x"
        mute.mkdir(parents=True)
        (mute / "a.py").write_text('import sys\nif sys.argv[1:] == ["--selftest"]:\n    bad = 1\n    if bad:\n        print(bad)\n    sys.exit(bad)\n', encoding="utf-8")
        (mute / "b.py").write_text('import sys\nif sys.argv[1:] == ["--selftest"]:\n    import c\n    sys.exit(c.selftest())\n', encoding="utf-8")
        bad += ["a selftest the gate never runs is not named, or one that is run is"] * ([x[:14] for x in unheard(tmp / "mute")] != ["loadout/x/a.py"])
        for script, old, new, _ in PLANTS.values():
            page = hurt.scripts / script
            text = page.read_text(encoding="utf-8")
            bad += [f"the plant for {script} does not fit any more: {old!r} is not there once"] * (text.count(old) != 1)
            page.write_text(text.replace(old, new), encoding="utf-8")
        for name in CHECKS:
            hurt.rows = [row for row in every if row["piece"] == PLANTS[name][3]]
            found = ask_all(hurt, [name])[name]
            bad += [f"the check `{name}` did not see its own plant in {PLANTS[name][0]}: {found[:2]}"] * (not any(PLANTS[name][3] in line for line in found))
    for line in bad:
        print("  " + line)
    print("BLIND FAILED" if bad else f"BLIND OK ({len(CHECKS)} checks over {len(world.rows)} pieces)")
    return int(bool(bad))


def main(argv: list) -> int:
    given = {"--tree": str(ROOT), "--piece": ""}
    for name in given:
        if name in argv[:-1]:
            at = argv.index(name)
            given[name], argv = argv[at + 1], argv[:at] + argv[at + 2:]
    tree = Path(given["--tree"]).resolve()
    if argv == ["--selftest"]:
        return selftest(tree)
    if not argv or [a for a in argv if a not in CHECKS and a != "all"]:
        print(__doc__)
        return 2
    with tempfile.TemporaryDirectory(prefix="blind-", ignore_cleanup_errors=True) as tmp:
        world = World(tree, Path(tmp).resolve() / "base")
        if given["--piece"]:
            world.rows = [row for row in world.rows if row["piece"] == given["--piece"]]
            if not world.rows:
                print(f"REFUSED: no row of moments.base wakes {given['--piece']}")
                return 2
        got = ask_all(world, list(CHECKS) if "all" in argv else argv)
        if "all" in argv and not given["--piece"]:
            got["unheard"] = unheard(tree)
    for name, found in got.items():
        print(f"{'FAIL' if found else 'ok  '}  {name:8} " + (f"{len(found)} found" if found else ""))
        for line in found:
            print("      " + line)
    print("BLIND: " + (f"{sum(map(len, got.values()))} found" if any(got.values()) else "nothing found"))
    return int(any(got.values()))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
