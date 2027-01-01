"""The reproducers: for a saboteur the tests let through, one small thing that works on today's piece and fails on the broken one.

    python -B proofs.py --list                 {saboteur id: reproducer} as JSON
    python -B proofs.py NAME <GithubMaster>    run one on that checkout; its last line is WORKS <why> or BROKEN <why>

saboteurGHM.py prove runs each twice, with and without the saboteur, locked in. A piece is installed by its own installer
in a throwaway repo and its hook run as settings.json says, so a wire that is not there shows too. No repair is taken
at its word: a saboteur without a line here is only `not shown to do harm`.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from blindGHM import missing  # noqa: E402

GHM = Path(sys.argv[2] if len(sys.argv) > 2 else ".").resolve()
WHO = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t.invalid", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t.invalid"}
OF: dict = {}                                              # saboteur id -> function name


def stops(*ids):
    def keep(fn):
        OF.update({i: fn.__name__ for i in ids})
        return fn
    return keep


class Repo:
    """A throwaway repo with one commit; pieces installed as an owner would, hooks run as Claude Code runs them."""

    def __init__(self, files: dict | None = None):
        self.top = Path(tempfile.mkdtemp(prefix="proof-")).resolve() / "repo"
        self.top.mkdir()
        self.env = {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_DIR")}, **WHO, "CLAUDE_PROJECT_DIR": str(self.top)}
        self.git("init", "-q", "-b", "main")
        self.write({"README.md": "a project\n", **(files or {})})
        self.git("add", "-A")
        self.git("commit", "-qm", "start")

    def write(self, files: dict) -> None:
        for rel, text in files.items():
            (self.top / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.top / rel).write_text(text, encoding="utf-8")

    def run(self, argv: list, given: str = "", **env) -> subprocess.CompletedProcess:
        return subprocess.run(argv, cwd=self.top, input=given, env={**self.env, **env}, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)

    def git(self, *args: str) -> str:
        return self.run(["git", *args]).stdout

    def install(self, piece: str) -> "Repo":
        folder = next(p.parent for p in (GHM / "loadout").rglob("install.py") if p.parent.name == piece)
        done = self.run([sys.executable, "-B", str(folder / "install.py"), str(self.top)])
        if done.returncode:
            raise SystemExit(f"BROKEN {piece} does not install: {(done.stdout + done.stderr).strip()[-200:]}")
        return self

    def tell(self, event: str, tool: str = "", **more) -> str:
        """Everything the wired hooks answer to one event."""
        ev = {"hook_event_name": event, "session_id": "s", "cwd": str(self.top), **({"tool_name": tool} if tool else {}), **more}
        value = tool or str(more.get("source") or "")
        page = self.top / ".claude" / "settings.json"
        said = ""
        for group in json.loads(page.read_text(encoding="utf-8")).get("hooks", {}).get(event, []):
            if group.get("matcher") in (None, "", "*") or re.fullmatch(group["matcher"], value):
                for hook in group["hooks"]:
                    done = self.run(["sh", "-c", hook["command"]], json.dumps(ev))
                    said += done.stdout + done.stderr
        return said

    def talk(self, *rows) -> str:
        path = self.top.parent / "talk.jsonl"
        path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        return str(path)


def user(text) -> dict:
    return {"type": "user", "uuid": "u", "message": {"role": "user", "content": text}}


def claude(text: str, *calls) -> dict:
    return {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": text}, *(
        {"type": "tool_use", "id": f"t{n}", "name": name, "input": ask} for n, (name, ask) in enumerate(calls))]}}


def thin(top: Path) -> Path:
    """A partial clone of a repo: its older files are not here, and git would fetch them one by one when asked."""
    subprocess.run(["git", "-C", str(top), "config", "uploadpack.allowFilter", "true"], check=True)
    subprocess.run(["git", "-C", str(top), "config", "uploadpack.allowAnySHA1InWant", "true"], check=True)
    out = top.parent / "thin"
    subprocess.run(["git", "clone", "-q", "--filter=blob:none", f"file://{top}", str(out)], check=True, capture_output=True)
    return out


def fetches(piece: str, script: str, *args: str) -> tuple:
    repo = Repo()
    for n in range(6):
        repo.write({"a.py": "".join(f"x{i} = {n}  # TODO {n}\n" for i in range(20 + n))})
        repo.git("commit", "-qam", f"change {n}", "--allow-empty")
        repo.git("add", "-A")
        repo.git("commit", "-qm", f"change {n}")
    repo.top = thin(repo.top)
    repo.env["CLAUDE_PROJECT_DIR"] = str(repo.top)
    repo.install(piece)
    before = missing(repo.top)
    done = repo.run([sys.executable, "-B", f".claude/hooks/{script}", *args], "{}")
    gone = before - missing(repo.top)
    return before > 0 and gone == 0 and not done.returncode, f"in a partial clone it made git fetch {gone} of {before} old files one by one"


# --------------------------------------------------------------------------------------------- wires

@stops("f9c1991c6:install.py:0")
def firstlook_is_asked():
    repo = Repo({"references/a.png": "x", "references/b.png": "y"}).install("firstlook.refs")
    return "references" in repo.tell("UserPromptSubmit", prompt="design a landing page for the shop"), "the owner asks for a page and is not told of their references"


@stops("1ecefac17:install.py:1")
def drift_is_asked():
    repo = Repo({"src/store.py": "x = 1\n"}).install("ledger.drift")
    return "ledger_drift.py add" in repo.tell("UserPromptSubmit", prompt="tell me when src/store.py changes"), "'tell me when this file changes' gets no answer"


@stops("042634dae:install.py:1")
def tide_has_its_meter():
    repo = Repo().install("budget.tide")
    return "budget_meter.py" in (repo.top / ".claude/settings.json").read_text(encoding="utf-8"), "budget.meter, which writes the prices budget.tide reads, is not installed: it stays silent for ever"


@stops("194d9fe05:install.py:0")
def jsonkeys_leaves_the_shell():
    repo = Repo().install("trim.jsonkeys")
    raw = json.dumps([{"id": n, "name": "n" * 40} for n in range(900)])
    return not repo.tell("PostToolUse", "Bash", tool_input={"command": "cat a.json"}, tool_response={"stdout": raw, "stderr": ""}).strip(), "it answers shell output too, over json.skeleton's own answer"


@stops("fc0f748b1:install.py:1")
def lossdiff_is_heard():
    repo = Repo().install("compact.lossdiff")
    path = repo.talk(user("fix ticket QX-117 with limit 4096"), claude("Fixed."))
    said = "".join(repo.tell(event, transcript_path=path, **more) for event, more in (
        ("PreCompact", {"trigger": "auto"}), ("PostCompact", {"compact_summary": "Worked on it."}), ("UserPromptSubmit", {"prompt": "go on"})))
    return "QX-117" in said, "what the summary dropped is never said"


# --------------------------------------------------------------------------------------------- run as it is asked for

@stops("e48aa6828:page_cta.py:4")
def cta_counts_the_goal():
    repo = Repo({"p.html": '<html><body><section id="top"><h1>Shop</h1><p>Buy good things here now.</p><a class="btn" href="#order">Order</a></section>'
                           '<section id="order"><h2>Order</h2><p>Fill this in and we send it.</p><form><input name="a"></form></section></body></html>'}).install("page.cta")
    said = repo.run([sys.executable, "-B", ".claude/hooks/page_cta.py", "p.html"]).stdout
    return "2 of 2 section(s)" in said, "it calls the form 'is the goal' and then counts it as a section without the action: " + said.strip()[-90:].replace("\n", " ")


@stops("9380e0df7:nap_stale.py:1")
def stale_cards_are_listed():
    repo = Repo({"cards/a.md": "a card\n"}).install("nap.stale")
    repo.run(["git", "commit", "-q", "--amend", "--no-edit", "--date=2020-01-01T00:00:00"], GIT_COMMITTER_DATE="2020-01-01T00:00:00")
    done = repo.run([sys.executable, "-B", ".claude/hooks/nap_stale.py", "--days", "30"])
    return not done.returncode and "a.md" in done.stdout, "asked which cards are stale it ends in " + (done.stderr.strip().splitlines() or ["nothing"])[-1][:90]


# --------------------------------------------------------------------------------------------- a clone that holds only a part

@stops("fa9838488:watch_retro.py:0")
def retro_stays_here():
    return fetches("watch.retro", "watch_retro.py")


@stops("a13aed946:watch_todos.py:0", "a13aed946:whole")
def todos_stay_here():
    return fetches("watch.todos", "watch_todos.py", "--list")


@stops("fa9838488:watch_retro.py:1")
def retro_says_it_cannot_know():
    repo = Repo()
    for n in range(3):
        repo.write({"a.py": f"x = {n}\n" * 9})
        repo.git("add", "-A")
        repo.git("commit", "-qm", f"change {n}")
    repo.top = thin(repo.top)
    repo.install("watch.retro")
    said = repo.run([sys.executable, "-B", ".claude/hooks/watch_retro.py"]).stdout
    return "commit(s)" in said and "biggest commit: none" not in said, "a week of 4 commits has 'biggest commit: none'"


# --------------------------------------------------------------------------------------------- wrong alarms and wrong words

def links(note: str, files: dict) -> str:
    repo = Repo(files).install("nap.links")
    repo.write({"docs/note.md": note})
    path = repo.talk(user("write the note"), claude("", ("Write", {"file_path": "docs/note.md", "content": note})))
    return repo.tell("Stop", transcript_path=path)


@stops("06d46819b:nap_links.py:1")
def good_links_are_not_dead():
    said = links("[a](My%20File.md) [b](/top.md) [c](Mailto:a@b.c) [d](//cdn.example/x.js)\n", {"docs/My File.md": "x\n", "top.md": "x\n"})
    return "lead" not in said, "links that work are told as dead: " + said[:120]


@stops("06d46819b:nap_links.py:3")
def wiki_paths_are_not_dead():
    said = links("see [[notes/plan]] and [[plan.md]]\n", {"notes/plan.md": "x\n"})
    return "lead" not in said, "[[notes/plan]] is told as dead though notes/plan.md is there: " + said[:120]


@stops("937794af9:pharmacistGHM.py:3")
def the_needle_is_the_venvs():
    repo = Repo({"requirements.txt": "left==1.0\n", "app.py": "import left\n"})
    site = repo.top / ".venv/lib/python3/site-packages"
    repo.write({".venv/pyvenv.cfg": "home = /usr\n", ".venv/bin/pip": "", ".gitignore": ".venv/\n",
                str(site.relative_to(repo.top)) + "/left-2.0.dist-info/METADATA": "Metadata-Version: 2.1\nName: left\nVersion: 2.0\n",
                str(site.relative_to(repo.top)) + "/left-2.0.dist-info/top_level.txt": "left\n", str(site.relative_to(repo.top)) + "/left.py": ""})
    code = f"import sys; sys.path.insert(0, {str(GHM / 'loadout')!r}); import pharmacistGHM as p; print(chr(10).join(p.findings({str(repo.top)!r})))"
    said = repo.run([sys.executable, "-B", "-c", code]).stdout
    return ".venv/bin/pip install left==1.0" in said, "for a project with its own .venv it hands out `pip install`, which changes another Python: " + said.strip()[-60:]


@stops("937794af9:pharmacistGHM.py:2")
def a_damaged_package_is_no_crash():
    repo = Repo({"requirements.txt": "requests\n", "app.py": "import requests\n"})
    code = (f"import sys; sys.path.insert(0, {str(GHM / 'loadout')!r}); import pharmacistGHM as p\n"
            "def bad(name): raise KeyError('Version')\n"
            f"p.metadata.version = bad\nprint('lived', p.findings({str(repo.top)!r}))")
    done = repo.run([sys.executable, "-B", "-c", code])
    return "lived" in done.stdout, "one installed package with damaged metadata ends the whole check: " + (done.stderr.strip().splitlines() or [""])[-1][:80]


@stops("fc0f748b1:compact_lossdiff.py:1")
def a_number_is_read_whole():
    repo = Repo().install("compact.lossdiff")
    path = repo.talk(user("we have 1,234,567 rows and version 2.1.358"), claude("Noted."))
    said = "".join(repo.tell(event, transcript_path=path, **more) for event, more in (
        ("PreCompact", {"trigger": "auto"}), ("PostCompact", {"compact_summary": "Nothing kept."}), ("UserPromptSubmit", {"prompt": "go on"})))
    return "1,234,567" in said, "1,234,567 is told as lost in splinters: " + said[-190:-90]


@stops("194d9fe05:trim_jsonkeys.py:2")
def half_an_emoji_is_no_crash():
    repo = Repo().install("trim.jsonkeys")
    raw = json.dumps([{"id": n, "name": "n" * 40} for n in range(900)]).replace('"name": "n', '"name": "\ud83d', 1)
    ev = json.dumps({"hook_event_name": "PostToolUse", "session_id": "s", "cwd": str(repo.top), "tool_name": "mcp__a__b", "tool_response": [{"type": "text", "text": raw}]})
    said = repo.run([sys.executable, "-B", ".claude/hooks/trim_jsonkeys.py", "--hook"], ev).stdout
    return "keys and types" in said, "an answer cut inside an emoji ends the hook, so the whole of it is read"


@stops("327a05157:still_gate.py:0", "327a05157:whole")
def the_same_failure_is_the_same():
    repo = Repo().install("gate.still")
    said = "print('no such folder', __import__('os').path.basename(__import__('tempfile').mkdtemp()))"
    repo.write({"config/checks.txt": f'python3 -c "{said}; raise SystemExit(1)"\n'})
    repo.tell("Stop", stop_hook_active=False)
    again = [repo.tell("Stop", stop_hook_active=True) for _ in range(3)]
    return all("GATE STILL" in x for x in again), "a failure that names a fresh temp folder each time sends the session back for ever"


@stops("69f71caa4:spend_abort.py:1")
def a_helper_by_its_old_name_counts():
    repo = Repo().install("spend.abort")
    repo.write({".claude/abort.json": json.dumps({"Agent": 2})})
    got = [repo.tell("PreToolUse", "Task", tool_input={"prompt": "x"}) for _ in range(4)]
    return "deny" in got[-1], "on a Claude Code that calls the tool Task, the owner's limit of 2 helpers is never reached"


@stops("3391b2540:guard_running.py:3")
def a_dead_process_is_no_owner():
    code = (f"import sys, subprocess, time; sys.path[:0] = [{str(GHM / 'loadout/guards/guard/guard.running')!r}, {str(GHM / 'loadout/kits')!r}]\n"
            "import guard_running as g\nend = subprocess.Popen(['true']); time.sleep(.3)\nprint('listed' if end.pid in g.proc_table() else 'gone')")
    said = Repo().run([sys.executable, "-B", "-c", code]).stdout.strip()
    return said == "gone", "a process that has ended still counts as running, so stopping its group is refused"


def sessions(repo: Repo, count: int, *rows) -> None:
    """Past sessions of this checkout, where Claude Code keeps them."""
    folder = Path(repo.env.setdefault("HOME", str(Path.home()))) / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(repo.top))
    folder.mkdir(parents=True, exist_ok=True)
    for n in range(count):
        (folder / f"p{n}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


@stops("c8cc3723e:blindspot.py:1")
def blindspot_answers():
    repo = Repo({"memory/a.md": "# Notes\n\nthe till opens at nine\n"}).install("recall.blindspot")
    done = repo.run([sys.executable, "-B", ".claude/hooks/blindspot.py"])
    return "Traceback" not in done.stderr, "asked which questions no note answers it ends in " + (done.stderr.strip().splitlines() or [""])[-1][:80]


@stops("23733d0c8:tools_mcpgate.py:3")
def mcpgate_finds_the_sessions():
    repo = Repo({".mcp.json": '{"mcpServers": {"things": {"command": "x"}}}'}).install("tools.mcpgate")
    repo.env["HOME"] = str(repo.top.parent / "home")
    sessions(repo, 11, user("hello"), claude("hi"))
    said = repo.run([sys.executable, "-B", ".claude/hooks/tools_mcpgate.py", "--k", "10", "--config", ".mcp.json"]).stdout
    return "REFUSED" not in said and "things" in said, "asked as its row asks it, it looks for the sessions in a folder named --k: " + said.strip()[:80]


@stops("46f9d3333:price_tag.py:1")
def price_can_be_asked():
    repo = Repo().install("budget.price")
    code = (f"import sys, runpy; sys.path.insert(0, '.claude/hooks'); import price_tag as p\n"
            "sys.argv = ['price_tag.py', 'add a tax to the shop prices now']\n"
            "src = open(p.__file__, encoding='utf-8').read().replace('def matches(', 'def _was(')\n"
            "src = src.replace('if __name__ ==', 'def matches(*a):\\n    return [(\"add a tax to the shop\", 5e6, 3)]\\n\\n\\nif __name__ ==', 1)\n"
            "exec(compile(src, p.__file__, 'exec'), {'__name__': '__main__', '__file__': p.__file__})")
    done = repo.run([sys.executable, "-B", "-c", code])
    return "5.00M" in done.stdout, "asked by hand for the price of a job like an earlier one it ends in " + (done.stderr.strip().splitlines() or [""])[-1][:80]


@stops("380ddd478:budget_meter.py:1")
def the_meter_leaves_no_files():
    repo = Repo()
    path = repo.talk(user("x"), {**claude("y"), "message": {"id": "m", "role": "assistant", "model": "claude-opus-5-5", "content": [], "usage": {"input_tokens": 9, "output_tokens": 9}}})
    script = next((GHM / "loadout").rglob("budget_meter.py"))
    repo.run([sys.executable, "-B", str(script)], json.dumps({"hook_event_name": "UserPromptSubmit", "session_id": "s", "cwd": str(repo.top), "transcript_path": path, "prompt": "x"}))
    left = repo.git("status", "--short", "-uall")
    return (repo.top / ".claude/state/price.json").exists() and "price.json" not in left, "its own price files stand in git status as new work, ready to be committed: " + left.strip()[:80]


@stops("d7677a535:lift_numbers.py:2")
def an_answer_needs_no_tool():
    repo = Repo().install("lift.numbers")
    tool = {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t0", "content": "ok"}]}}
    path = repo.talk(user("look around"), claude("", ("Bash", {"command": "ls"})), tool, claude("Looked."), user("how long is a football match?"), claude("It lasts 90 minutes."))
    said = repo.tell("Stop", transcript_path=path, stop_hook_active=False, last_assistant_message="It lasts 90 minutes.")
    return "block" not in said, "a plain answer to a question is sent back because of a command run for an earlier message: " + said[:90]


@stops("46024f7d0:assay_order.py:2")
def an_error_is_a_failure():
    repo = Repo().install("assay.order")
    repo.write({"test_a.py": "def test_one():\n    pass\n\n\ndef test_two():\n    pass\n",
                "../fake/pytest.py": "import sys\nif '--collect-only' in sys.argv:\n    print('test_a.py::test_one\\ntest_a.py::test_two')\nelif sys.argv[-1].endswith('one'):\n"
                                     "    print('ERROR test_a.py::test_two - its setup needs test_one')\n"})
    said = repo.run(["sh", "-c", 'exec "$0" -B .claude/hooks/assay_order.py --hook', sys.executable], json.dumps(
        {"hook_event_name": "Stop", "session_id": "s", "cwd": str(repo.top)}), PYTHONPATH=str(repo.top.parent / "fake")).stdout
    return "test_two" in said, "a test whose setup breaks when the order is turned round is not named"


@stops("37c3bc8d8:watch_reverts.py:1")
def reverts_stays_here():
    return fetches("watch.reverts", "watch_reverts.py")


@stops("37c3bc8d8:watch_reverts.py:2")
def reverts_says_what_is_cut():
    repo = Repo()
    repo.git("commit", "-q", "--allow-empty", "-m", "two")
    out = repo.top.parent / "short"
    subprocess.run(["git", "clone", "-q", "--depth", "1", f"file://{repo.top}", str(out)], check=True, capture_output=True)
    repo.top = out
    repo.env["CLAUDE_PROJECT_DIR"] = str(out)
    repo.install("watch.reverts")
    said = repo.run([sys.executable, "-B", ".claude/hooks/watch_reverts.py"]).stdout
    return "shallow" in said, "with one commit of the history here it says 'nothing backed out' as if it had looked: " + said.strip()[:80]


def main(argv: list) -> int:
    if argv[:1] == ["--list"]:
        print(json.dumps(OF, indent=1))
        return 0
    if len(argv) != 2 or argv[0] not in OF.values():
        print(__doc__)
        return 2
    try:
        good, why = globals()[argv[0]]()
    except SystemExit as err:
        good, why = False, str(err)
    except Exception as err:                               # a reproducer that breaks proves nothing: neither word
        print(f"NO ANSWER {type(err).__name__}: {err}")
        return 1
    print(("WORKS " if good else "BROKEN ") + " ".join(why.split())[:300])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
