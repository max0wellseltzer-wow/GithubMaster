"""Proves the native hooks (ghm) answer as the Python hooks they port do, and times both. Written by hand.

    python -B loadout/plugins/native/parity.py             build ghm, run every case, print one line per hook
    python -B loadout/plugins/native/parity.py --exe PATH  use a ghm already built (CI builds it first)
    ... --only a_stem,b_stem                               run only those hooks' cases
    ... --fuzz [N] [--seed S]                              N random events a hook (40), from fuzz.py, instead of
                                                           the cases: each mismatch shrunk to a small reproduction,
                                                           and a hook none of whose events answered (or kept
                                                           state), or none passed unanswered, fails

ghm-guard's cases are below; each other plugin's are in cases_<plugin>.py, which imports its helpers from here.

Each case gives the same events, in order, to the Python script and to `ghm <stem>`, each in its own fresh git
repo set up the same way, with the repo as the working folder (as Claude Code runs hooks), and its own temp folder
(TMPDIR) and home (HOME, USERPROFILE: the account's ~/.claude reaches neither side). A step that is a function changes the repo between events (an edit made, a file changed by hand). It
compares each answer (as JSON) and, at the end, what the hook left: JSON in the git folder and the temp folder,
copies (*.bin) and savepoint refs ("time" fields and floats left out: the clock moves). A stem `ghm --list` holds with no case here is a fault too: every port must be proven. Exit 1 on any
mismatch. --fuzz runs both sides at one path by turns (Stage), so a path a hook hashes is the same on both. Timing: each side's mean per event, the way the plugin runs it (one process an event).
The fake keys below are split in two so this file does not trip secrets.write itself.
"""

from __future__ import annotations

import contextlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = HERE.parents[1]
GIT_ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
GIT_ENV.update(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")


def git(top: Path, *args: str) -> None:
    """git for setting up a case: dated commits, so both sides' repos hold the same hashes."""
    when = {"GIT_AUTHOR_DATE": "2026-01-01T00:00:00Z", "GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z"}
    subprocess.run(["git", "-C", str(top), *args], check=True, capture_output=True, env={**GIT_ENV, **when})


# ---- events -----------------------------------------------------------------------------------------------
def bash(c: str, **more) -> dict:
    return {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": c}, **more}


def write(p: str, c: str = "x", **more) -> dict:
    return {"hook_event_name": "PreToolUse", "tool_name": "Write", "tool_input": {"file_path": p, "content": c}, **more}


def edit(p: str, new: str = "y", **more) -> dict:
    return {"hook_event_name": "PreToolUse", "tool_name": "Edit",
            "tool_input": {"file_path": p, "old_string": "x", "new_string": new}, **more}


def note(new: str) -> dict:
    return {"hook_event_name": "PreToolUse", "tool_name": "NotebookEdit",
            "tool_input": {"notebook_path": "n.ipynb", "new_source": new}}


def multi(p: str, *news: str) -> dict:
    return {"hook_event_name": "PreToolUse", "tool_name": "MultiEdit",
            "tool_input": {"file_path": p, "edits": [{"old_string": "a", "new_string": n} for n in news]}}


def say(text: str, sid: str = "s1") -> dict:
    return {"hook_event_name": "UserPromptSubmit", "prompt": text, "session_id": sid}


COMMANDS = ["git push origin main", "git push", "git push origin feature", "git push origin HEAD:master",
            "git push origin +refs/heads/main", "git -C sub push origin main", "git push -u origin topic",
            "ls && git push origin master", "echo 'git push origin main'", "git push origin 'main", "env",
            "env FOO=1 make", "printenv", "printenv HOME", "printenv GITHUB_TOKEN", "set", "export -p", "cat .env",
            "cat .env.example", "cat config/.env.local", "tail -n 5 .env.production", "echo $HOME", "echo $API_KEY",
            "echo ${DB_PASSWORD}", "printf '%s' $SECRET_X", "ls -la | grep x", "", "git status; echo done",
            "cat README.md", "git commit -m x", "rm a", "rm-rf-ish", "./rm", "x.tee", "cat a > b", "ls 2>/dev/null",
            "ls >/dev/null 2>&1", "sed -i s/a/b/ f", "pip install x", "npm install", "git -C sub reset --hard",
            "mkdir -p d", "touch f", "cp a b", "mv a b", "grep -r mkdir .", "echo a | tee f", "python x.py"]
# pushes as mainpush.refuse reads them with hookkit.commands: through shells, wrappers and pipes, forced, deleting
PUSHES = ["bash -c 'git -C sub push origin main'", "(git push origin main)", "nice git push origin main",
          "echo 'git push origin main' | sh", "sudo -u x git push origin master", "eval 'git push origin HEAD:main'",
          "bash <<E\ngit push origin main\nE", "cat <<'E'\ngit push origin main\nE", "echo $(git push origin main)",
          "printf 'git push origin %s\\n' main | bash", "echo Z2l0IHB1c2ggb3JpZ2luIG1haW4K | base64 -d | sh",
          "git push $'origin' $'ma\\x69n'", "/usr/bin/git push origin main", "X=1 git push origin main",
          "if true; then git push origin main; fi", "time git push origin feature:main", "git push --all origin",
          "git push origin --all", "git push --mirror origin", "git push --branches", "git -C sub push --all",
          "git -c a=b push origin master", "git --git-dir x push origin topic", "git push origin '(every branch)'",
          "git push --force origin topic", "git push -fu origin topic", "git push origin +topic:topic",
          "git push --force-with-lease origin topic", "git push origin :topic", "git push --delete origin topic",
          "git push -d origin topic", "git push origin +:topic", "git push origin :topic && git push -f origin x",
          "git push -f origin topic; git push origin main", "git push origin topic:other", "git push origin HEAD",
          "git push -u origin HEAD", "git pull origin main", "git log main", "echo git push origin main",
          "bash -c 'git push origin feature'", "git push origin refs/heads/topic", "git push origin ++main",
          "git push origin a:b:main", "git push origin 'ma'\"in\"", "git -C nowhere push", "git push 'origin",
          "git push origin main # really", "# git push origin main", "git push\torigin\tmain", "git  push  origin  master"]
KEYS = ["-----BEGIN RSA " + "PRIVATE KEY-----", "AKIA" + "ABCDEFGHIJKLMNOP", "ghp_" + "a" * 24,
        "github_pat_" + "b" * 22, "xoxb-" + "1234567890ab", "sk-ant-" + "api03-abcdef", "sk-" + "Z" * 32, "sk-short",
        "nothing here", "AKIA1"]
# secrets.write beyond the first six kinds: three more, URL passwords and their placeholders, text as Python reads it
KEYS2 = ["AIza" + "B" * 35, "sk_live_" + "c" * 24, "rk_live_" + "d" * 30, "AKIA" + "IOSFODNN7EXAMPLE",
         "AKIA" + "IOSFODNN7EXAMPLEX", "ghp_" + "a" * 50000, "-----BEGIN " + "A " * 30000 + "PRIVATE KEY-----",
         *["postgres://admin:" + pw + "@db.example.com/x" for pw in (
             "hunter2" + "pass", "admin", "PG_PASS-1", "PassWord", "changeme", "Hunter2", "XxXx", "****", "abc",
             "${PGPASS}", "<pw>", "my" + "FAKEpw", "te\u017ft9" + "9", "s3cr3t\u00e9", "\u00e9\u00e9\u00e9", "a\u2028b" + "cd")],
         "see http://a.b/c?x=1:2@3", "git@github.com:o/r.git", "\u8fde\u63a5postgres://u:s3cr" + "3tpw@h",
         "\u201cpostgres://u:s3cr" + "3tpw@h\u201d", "a+b://u:s3cr" + "3tpw@h", "x" * 17 + "://u:s3cr" + "3tpw@h"]


# ---- setups -----------------------------------------------------------------------------------------------
def plain(top: Path) -> None:
    (top / "sub").mkdir()


def trunk(top: Path) -> None:
    """On main with a commit, a second branch, and a repo of its own in sub/ on master."""
    (top / "sub").mkdir()
    for at, branch in ((top, "main"), (top / "sub", "master")):
        git(at, "init", "-q")
        git(at, "checkout", "-q", "-b", branch)
        git(at, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "x")
    git(top, "branch", "feature")


def dry_on(top: Path) -> None:
    (top / ".claude").mkdir()
    (top / ".claude" / "dry").write_text("", encoding="utf-8")


def dirty(top: Path) -> None:
    (top / "kept.txt").write_text("k", encoding="utf-8")
    git(top, "add", "kept.txt")
    git(top, "commit", "-qm", "kept")
    for n in range(3):
        (top / f"new{n}.txt").write_text("n", encoding="utf-8")
    (top / "kept.txt").write_text("changed", encoding="utf-8")


def graves(top: Path) -> None:
    (top / "docs").mkdir()
    for name in ("old.py", "docs/gone.md", "keep.txt"):
        (top / name).write_text("x", encoding="utf-8")
    git(top, "add", "old.py", "docs/gone.md", "keep.txt")
    git(top, "commit", "-qm", "add three")
    git(top, "rm", "-q", "old.py", "docs/gone.md")
    git(top, "commit", "-qm", "remove the old ones")


def timed(top: Path) -> None:
    (top / ".git" / "slow-background.json").write_text(json.dumps(
        {"took": {"pytest": 150.0, "make build": 40.0}, "started": {}, "refused": []}), encoding="utf-8")


def files(top: Path) -> None:
    for name in ("a.txt", "b.txt"):
        (top / name).write_text(name, encoding="utf-8")


# name ("<stem>" or "<stem> (variant)"): (script under loadout/, args, setup, events (top -> list), extra env)
CASES = {
    "mainpush_refuse": ("guards/mainpush/mainpush.refuse/mainpush_refuse.py", [], plain,
                        lambda t: [bash(c) for c in COMMANDS + PUSHES], {}),
    "mainpush_refuse (on main)": ("guards/mainpush/mainpush.refuse/mainpush_refuse.py", [], trunk,
                                  lambda t: [bash(c) for c in COMMANDS + PUSHES], {}),
    "bigwrite_cap": ("guards/bigwrite/bigwrite.cap/bigwrite_cap.py", [], plain, lambda t: [
        write(str(t / "a.txt"), "small"), write(str(t / "big.bin"), "x" * 1_000_001),
        write(str(t / "scratch/big.txt"), "x" * 1_000_001), write("data/n.bin", "a\0b"), write("n.bin", "a\0b"),
        write(str(t / "u.txt"), "café 😀 \"q\" \\ \n"), edit(str(t / "e.txt"), "x" * 1_000_001),
        write("/elsewhere/big.bin", "x" * 1_000_001)], {}),
    "secrets_write": ("guards/secrets/secrets.write/secrets_write.py", [], plain, lambda t: [
        *[write("f.py", "key = '" + k + "'") for k in KEYS], *[edit("f.py", k) for k in KEYS],
        multi("f.py", "fine", KEYS[2]), multi("f.py", "fine", "also fine"), bash("echo " + KEYS[1]),
        *[bash("echo " + k) for k in KEYS + KEYS2], *[note(k) for k in KEYS], *[write("f.py", k) for k in KEYS2],
        bash('echo AKIA"ABCDEF' + "GHIJ\"KLMNOP"), bash("echo AKIA'ABCDEF" + "GHIJ'KLMNOP"), bash("ls -la"),
        multi("f.py", "AKIAABCDEF", "GHIJ" + "KLMNOP"), multi("f.py", "AKIAABC", "x", "GHIJ" + "KLMNOP"),
        {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": "echo " + KEYS[1]},
        {"hook_event_name": "PreToolUse", "tool_name": "MultiEdit",
         "tool_input": {"edits": [1, "a", None, {"new_string": 3}, {"new_string": KEYS[4]}]}}], {}),
    "dry_switch": ("kits/limit/dry/dry.switch/dry_switch.py", [], dry_on, lambda t: [
        *[bash(c) for c in COMMANDS], write("a.txt"), edit("a.txt")], {}),
    "dry_switch (off)": ("kits/limit/dry/dry.switch/dry_switch.py", [], plain, lambda t: [
        bash("rm a"), write("a.txt")], {}),
    "scope_path": ("kits/limit/scope/scope.path/scope_path.py", [], plain, lambda t: [
        edit("a.py", session_id="s1"), say("fix the bug"), say("scope: src/app please"),
        edit("src/app/x.py", session_id="s1"), edit(str(t / "src/app/y.py"), session_id="s1"),
        edit("src/other.py", session_id="s1"), edit("src/app2/x.py", session_id="s1"),
        edit("README.md", session_id="s2"), say("SCOPE: docs", "s2"), edit("docs/a.md", session_id="s2"),
        edit("src/app/x.py", session_id="s2"), say("scope: off"), edit("README.md", session_id="s1"),
        say("[SYSTEM NOTIFICATION - NOT USER INPUT]\nscope: tests", "s3"), edit("src/a.py", session_id="s3"),
        say("  <wake r=\"1\">scope: tests</wake>", "s3"), edit("src/a.py", session_id="s3"),
        say("go on\n<system-reminder>scope: tests</system-reminder>", "s3"), edit("src/a.py", session_id="s3"),
        say("<system-reminder>x</system-reminder>\nscope: lib", "s3"), edit("src/a.py", session_id="s3"),
        say("\u00a0[SYSTEM NOTIFICATION\nscope: docs", "s4"), edit("src/a.py", session_id="s4"),
        say("<wakeup is mine </wake>\nscope: lib", "s5"), edit("src/a.py", session_id="s5")], {}),
    "wip_cap": ("kits/limit/wip/wip.cap/wip_cap.py", [], dirty, lambda t: [
        write("fresh.txt"), write(str(t / "new1.txt")), write("kept.txt"), write("/elsewhere/x.txt"),
        {"hook_event_name": "PreToolUse", "tool_name": "Write", "tool_input": {}}], {"GHM_WIP": "3"}),
    "wip_cap (under)": ("kits/limit/wip/wip.cap/wip_cap.py", [], dirty, lambda t: [write("fresh.txt")], {}),
    "tombstone_names": ("kits/remember/tombstone/tombstone.names/tombstone_names.py", ["--hook"], graves, lambda t: [
        write(str(t / "old.py"), session_id="s1"), write(str(t / "old.py"), session_id="s1"),
        write(str(t / "elsewhere/gone.md"), session_id="s1"), write(str(t / "keep.txt"), session_id="s1"),
        write(str(t / "old.py"), session_id="s2"), write("/outside/old.py", session_id="s2")], {}),
    "loop_cycle": ("guards/loop/loop.cycle/loop_cycle.py", [], files, lambda t: loop_steps(t), {}),
    "breaker_trip": ("guards/breaker/breaker.trip/breaker_trip.py", [], plain, lambda t: [
        *[fail("1 failed in 0.%d2s" % n) for n in range(3)], bash("pytest   -q"), bash("pytest -q"),
        fail("1 failed"), bash("pytest -q"), bash("pytest -q tests/a.py"), bash("pytest -q", agent_id="sub1"),
        bash("pytest -q", session_id="s2"), post("Write"), bash("pytest -q"), fail("ModuleNotFoundError: a"),
        fail("ModuleNotFoundError: a"), fail("SyntaxError: b 0xff"), bash("pytest -q"), post("Edit"), fail(), fail(),
        fail(is_interrupt=True), bash("pytest -q"), fail(), bash("pytest -q"), post("Bash"), bash("pytest -q"),
        {**bash("x"), "tool_name": "Read"}], {}),
    "breaker_trip (after 2)": ("guards/breaker/breaker.trip/breaker_trip.py", [], plain, lambda t: [
        fail(), fail(), bash("pytest -q")], {"GHM_BREAKER_AFTER": "2"}),
    "breaker_trip (transcript)": ("guards/breaker/breaker.trip/breaker_trip.py", [], plain, lambda t: [
        lambda: told(t, [typed("fix it"), *ran("123", "make  x")]),
        bash("make x", transcript_path=str(t / "told.jsonl")), bash("make x", transcript_path=str(t / "told.jsonl")),
        bash("make x", transcript_path=str(t / "told.jsonl"), session_id="s2", agent_id="sub1"),
        bash("make x", transcript_path=str(t / "missing.jsonl"), session_id="s3"),
        lambda: told(t, [typed("fix it"), *ran("12", "make x")]),
        bash("make x", transcript_path=str(t / "told.jsonl"), session_id="s4"),
        lambda: told(t, [*ran("123", "make x")[:5], used("e", "Edit", {}), *ran("123", "make x")[5:]]),
        bash("make x", transcript_path=str(t / "told.jsonl"), session_id="s5"),
        lambda: told(t, [*ran("123", "make x"), typed("again")]),
        bash("make x", transcript_path=str(t / "told.jsonl"), session_id="s6"),
        lambda: told(t, [*ran("123", "make x"), {**typed("[SYSTEM NOTIFICATION - NOT USER INPUT] job done"), "isMeta": True,
                                                 "origin": {"kind": "task-notification"}},
                         typed("\u00a0<task-notification>done"), typed([{"type": "text", "text": "hi"}])][:-1]),
        bash("make x", transcript_path=str(t / "told.jsonl"), session_id="s7"),
        lambda: told(t, [*ran("123", "make x"), used("9", "Bash", {"command": "make x"}), result("9", "ok", False)]),
        bash("make x", transcript_path=str(t / "told.jsonl"), session_id="s8"),
        lambda: told(t, [*ran("1234", "make\u00a0x", "\u00c9CHEC \u0663 0xFF at 12:30"), "not json", "[1]", "{\"type\": \"user\"}"],
                     ends="\r\n"),
        bash("make x", transcript_path=str(t / "told.jsonl"), session_id="s9"),
        lambda: told(t, [used("a", "Bash", {"command": "make x"}), result("a", [{"type": "text", "text": "E 1"}, {"type": "image"}]),
                         used("b", "Bash", {"command": "make x"}), result("b", "E 2\u2028E"),
                         used("c", "Bash", {"command": "make x"}), result("c", "e 33"), result("c", "other"), result("c", "OTHER")]),
        bash("make x", transcript_path=str(t / "told.jsonl"), session_id="s10"),
        {**bash("make x", transcript_path=str(t / "told.jsonl"), session_id="s10"), "hook_event_name": "PostToolUse"},
        bash("make x", transcript_path=str(t / "told.jsonl"), session_id="s10")], {}),
    "slow_background": ("kits/limit/slow/slow.background/slow_background.py", [], timed, lambda t: [
        bash("pytest -q", tool_use_id="u1"), bash("pytest -q", tool_use_id="u2"),
        bash("cd sub && pytest -x tests", tool_use_id="u3"), bash("pytest", tool_use_id="u4", timeout=300000),
        bash("pytest -k a", tool_use_id="u5", run_in_background=True), bash("make build", tool_use_id="u6"),
        post("Bash", "make build", tool_use_id="u6"), post("Bash", "ls", tool_use_id="nope"), bash("ls"),
        bash("", tool_use_id="u7")], {}),
    "save_point": ("kits/remember/savepoint/savepoint.prompt/save_point.py", [], files, lambda t: [
        say("first prompt"), say("nothing changed"), lambda: (t / "a.txt").write_text("2", encoding="utf-8"),
        say("fix the\nparser " + "é" * 200), lambda: (t / "c.txt").write_text("new", encoding="utf-8"),
        say("it's \"quoted\" $HOME %PATH% `x`"), lambda: (t / "b.txt").unlink(), say("")], {}),
    "save_point (subfolder)": ("kits/remember/savepoint/savepoint.prompt/save_point.py", [], plain,
                             lambda t: [{**say("x"), "cwd": str(t / "sub")}], {}),
    "undo_edit": ("kits/remember/undo/undo.edit/undo_edit.py", ["--hook"], files, lambda t: [
        edit(str(t / "a.txt"), session_id="s1"), edit(str(t / "b.txt"), session_id="s1"),
        edit(str(t / "missing.txt"), session_id="s1"), edit(str(t / "a.txt"), session_id="s2"),
        {"hook_event_name": "PreToolUse", "tool_name": "Edit", "tool_input": {}}], {}),
}


def fail(error: str = "1 failed in 0.52s", **more) -> dict:
    return {**bash("pytest -q", **more), "hook_event_name": "PostToolUseFailure", "error": error}


def typed(text) -> dict:
    return {"type": "user", "message": {"content": text}}


def used(i: str, name: str, ask: dict) -> dict:
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": i, "name": name, "input": ask}]}}


def result(i: str, text, bad: bool = True) -> dict:
    return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": i, "is_error": bad, "content": text}]}}


def ran(ids: str, command: str, error: str = "E boom") -> list:
    """The transcript rows of one command failing once per id, with one error but for its digits."""
    return [row for i in ids for row in (used(i, "Bash", {"command": command}), result(i, f"{error} {i}"))]


def told(top: Path, rows: list, ends: str = "\n") -> None:
    """Writes the transcript breaker.trip reads when no event has counted a failure: told.jsonl in the repo."""
    text = "".join((r if isinstance(r, str) else json.dumps(r, ensure_ascii=False)) + ends for r in rows)
    (top / "told.jsonl").write_bytes(text.encode("utf-8"))


def post(tool: str, command: str = "pytest -q", **more) -> dict:
    ev = bash(command, **more) if tool == "Bash" else edit("a.txt", **more)
    return {**ev, "hook_event_name": "PostToolUse", "tool_name": tool}


def loop_steps(t: Path) -> list:
    """Edits made as Claude Code makes them: the PreToolUse event, the file written (by the step after), PostToolUse."""
    f, g = t / "a.txt", t / "b.txt"
    a, b, c = "def f():\n    return 1\n", "def f():\n    return 2\n", "def f():\n    return 3\n"
    out = [lambda: f.write_text(a, encoding="utf-8")]
    def put(content, path=f, sid="s1"):
        ev = write(str(path), content, session_id=sid)
        out.extend([ev, lambda: path.write_bytes(content.encode()), {**ev, "hook_event_name": "PostToolUse"}])
    for content in (b, a, b, a, a, b, b, c):                 # the 4th a is refused; sent again it goes through
        put(content)
    out.append(write(str(f), b, session_id="s9"))
    out.append(lambda: f.write_bytes(a.replace("\n", "\r\n").encode()))
    out.append({"hook_event_name": "PreToolUse", "tool_name": "Edit", "session_id": "s2",
                "tool_input": {"file_path": str(f), "old_string": "return 1", "new_string": "return 2"}})
    out.append({"hook_event_name": "PreToolUse", "tool_name": "MultiEdit", "session_id": "s2", "tool_input": {
        "file_path": str(f), "edits": [{"old_string": "f()", "new_string": "g()", "replace_all": True},
                                       {"old_string": "missing", "new_string": "x"}]}})
    for content in (b, a, b, a):
        put(content, g, "s3")
    out.append({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "x"}})
    return out


# ---- running ----------------------------------------------------------------------------------------------
def build() -> Path:
    cxx = os.environ.get("CXX") or shutil.which("g++") or shutil.which("clang++")
    if not cxx:
        sys.exit("parity: no C++ compiler (g++ or clang++) on PATH")
    exe = Path(tempfile.mkdtemp(prefix="ghm-native-")) / ("ghm.exe" if os.name == "nt" else "ghm")
    subprocess.run([cxx, "-O2", "-std=c++17", "-o", str(exe), *map(str, sorted(HERE.glob("*.cpp")))], check=True)
    return exe


def repo(setup) -> Path:
    top = Path(tempfile.mkdtemp(prefix="ghm-parity-")).resolve()
    git(top, "init", "-q", "-b", "topic")
    setup(top)
    return top


def temp(top: Path) -> Path:
    return top.parent / (top.name + "-tmp")


def home_of(top: Path) -> Path:
    """Each side's own home folder (HOME, USERPROFILE), so the account's ~/.claude reaches neither side."""
    return top.parent / (top.name + "-home")


def answer(cmd: list, ev: dict, top: Path, env: dict) -> tuple:
    """One hook's answer to one event, and the seconds it took. An env value of None unsets that variable."""
    ev = {"cwd": str(top), "session_id": "s1", **ev}
    temp(top).mkdir(exist_ok=True)
    home_of(top).mkdir(exist_ok=True)
    full = {**GIT_ENV, "PYTHONUTF8": "1", "TMPDIR": str(temp(top)), "TEMP": str(temp(top)), "TMP": str(temp(top)),
            "HOME": str(home_of(top)), "USERPROFILE": str(home_of(top)), **env}
    start = time.perf_counter()
    run = subprocess.run(cmd, input=json.dumps(ev), capture_output=True, text=True, encoding="utf-8",
                         errors="backslashreplace", cwd=top, env={k: v for k, v in full.items() if v is not None})
    return run.stdout.strip(), time.perf_counter() - start


def state(top: Path) -> dict:
    def calm(v):
        if isinstance(v, dict):
            return {k: calm(x) for k, x in v.items() if k != "time"}
        return [calm(x) for x in v] if isinstance(v, list) else "<float>" if isinstance(v, float) else v
    out = {}
    for f in sorted((top / ".git").glob("*.json")):
        out[f.name] = read_state(f, calm)
    for label, where in (("tmp", temp(top)), ("home", home_of(top))):
        for f in sorted(f for f in where.rglob("*") if f.is_file()):
            out[f.name if label == "tmp" else f"home:{f.relative_to(where).as_posix()}"] = read_state(f, calm)
    refs = subprocess.run(["git", "-C", str(top), "for-each-ref", "--format=%(refname) %(subject)", "refs/savepoints/"],
                          capture_output=True, text=True, encoding="utf-8").stdout.splitlines()
    for ref in refs:
        name, _, subject = ref.partition(" ")
        tree = subprocess.run(["git", "-C", str(top), "rev-parse", name + "^{tree}"], capture_output=True, text=True)
        out[name] = [tree.stdout.strip(), subject[12:]]          # the label without its time (MM-DD HH:MM)
    for f in sorted((top / ".git").glob("*/*.bin")):
        out[f"{f.parent.name}/{f.name}"] = f.read_bytes().hex()
    return out


def read_state(f: Path, calm):
    """A state file as JSON (times and floats left out), or, when it is not JSON, its bytes."""
    data = f.read_bytes()
    try:
        return calm(json.loads(data.decode("utf-8")))
    except ValueError:
        return ("bytes", data.hex())


def as_json(text: str):
    try:
        return json.loads(text or "null")
    except ValueError:
        return ("not JSON", text)


def same_place(value, top: Path):
    """The value with its repo's path written <top>, so twin repos compare equal: as JSON writes it (C:\\\\), as a hook
    that normalises case writes it on Windows (c:\\users\\...), and inside a key that is itself JSON (escaped twice)."""
    text = json.dumps(value)
    paths = sorted({str(top), top.as_posix(), os.path.normcase(str(top))}, key=len, reverse=True)
    forms = [json.dumps(json.dumps(p)[1:-1])[1:-1] for p in paths] + [json.dumps(p)[1:-1] for p in paths]
    for form in forms:
        text = text.replace(form, "<top>")
    return json.loads(text)


def all_cases() -> dict:
    """ghm-guard's CASES above, then each cases_<plugin>.py beside this file (they import their helpers from here)."""
    import importlib
    sys.path.insert(0, str(HERE))
    found = dict(CASES)
    for f in sorted(HERE.glob("cases_*.py")):
        found.update(importlib.import_module(f.stem).CASES)
    return found


# ---- fuzz -------------------------------------------------------------------------------------------------
def account_again():
    """Where both sides keep again's cache when HOME is unset: the account's own ~/.claude/ghm-again (not on Windows)."""
    if os.name == "nt":
        return None
    import pwd
    return Path(pwd.getpwuid(os.getuid()).pw_dir) / ".claude" / "ghm-again"


def snapshot(where) -> dict:
    if where is None or not where.is_dir():
        return {}
    return {f.relative_to(where).as_posix(): f.read_bytes() for f in where.rglob("*") if f.is_file()}


def put_back(where, before: dict, existed: bool) -> dict:
    """What a hook changed in a folder outside both repos, as JSON or bytes; the folder is then as it was."""
    if where is None:
        return {}
    now = snapshot(where)
    changed = {}
    for rel, data in now.items():
        if before.get(rel) != data:
            changed[rel] = read_state(where / rel, lambda v: v)
            if rel in before:
                (where / rel).write_bytes(before[rel])
            else:
                (where / rel).unlink()
    if not existed:
        shutil.rmtree(where, ignore_errors=True)
    return changed


def filled(value, top: Path):
    import fuzz
    if isinstance(value, dict):
        return {fuzz.fill(k, top): filled(v, top) for k, v in value.items()}
    if isinstance(value, list):
        return [filled(v, top) for v in value]
    return fuzz.fill(value, top) if isinstance(value, str) else value


class Stage:
    """Both sides at one path, by turns: a side's repo, temp and home folders are moved to <base>/live while it runs,
    so a path a hook keeps or hashes (an error's fingerprint, a file's key) is the same on both sides."""

    def __init__(self, setup):
        self.base = Path(tempfile.mkdtemp(prefix="ghm-fuzz-")).resolve()
        self.top = self.base / "live" / "repo"
        for side in ("python", "native"):
            (self.base / side).mkdir()
            with self.on(side):
                self.top.mkdir()
                git(self.top, "init", "-q", "-b", "topic")
                setup(self.top)

    @staticmethod
    def move(a: Path, b: Path) -> None:
        for wait in (0, 0.1, 0.5, 2):                   # Windows: a folder just used can be held for a moment
            time.sleep(wait)
            try:
                return a.rename(b)
            except PermissionError:
                if wait == 2:
                    raise

    @contextlib.contextmanager
    def on(self, side: str):
        self.move(self.base / side, self.base / "live")
        try:
            yield self.top
        finally:
            self.move(self.base / "live", self.base / side)

    def close(self) -> None:
        shutil.rmtree(self.base, ignore_errors=True)


def run_steps(exe: Path, stem: str, spec: tuple, steps: list) -> dict:
    """The steps given to both sides, each in a fresh repo; stops at the first answer or state that differs."""
    script, args, setup, _, env0 = spec
    stage = Stage(setup)
    cmds = {"python": [sys.executable, "-S", "-B", str(LOADOUT / script), *args], "native": [str(exe), stem, *args]}
    shared = account_again()
    out = {"miss": None, "effects": 0, "passes": 0, "events": 0}
    try:
        with stage.on("native") as top:
            seen = state(top)
        for i, step in enumerate(steps):
            if "do" in step:
                for side in cmds:
                    with stage.on(side) as top:
                        step["do"](top)
                        seen = state(top)
                continue
            got = {}
            for side in cmds:
                with stage.on(side) as top:
                    env = {**env0, **filled(step.get("env") or {}, top)}
                    outside = shared if "HOME" in env and env["HOME"] is None else None
                    existed = bool(outside and outside.is_dir())
                    before = snapshot(outside)
                    said, _ = answer(cmds[side], filled(step["ev"], top), top, env)
                    got[side] = (as_json(said), state(top), put_back(outside, before, existed), said)
            out["events"] += 1
            py, cc = got["python"], got["native"]
            if py[:3] != cc[:3]:
                part = "answer" if py[0] != cc[0] else "state" if py[1] != cc[1] else "files outside the repo"
                out["miss"] = (i, part, py, cc)
                return out
            out["effects"] += bool(cc[3]) or cc[1] != seen or bool(cc[2])    # answered, or kept something
            out["passes"] += not cc[3]                                          # no answer: the tool goes on
            seen = cc[1]
        return out
    finally:
        stage.close()


def smaller(value):
    """Simpler forms of a value, simplest first: a key or item dropped, a string halved or emptied."""
    if isinstance(value, dict):
        for k in value:
            yield {x: v for x, v in value.items() if x != k}
        for k in value:
            for v in smaller(value[k]):
                yield {**value, k: v}
    elif isinstance(value, list):
        for i in range(len(value)):
            yield value[:i] + value[i + 1:]
        for i in range(len(value)):
            for v in smaller(value[i]):
                yield value[:i] + [v] + value[i + 1:]
    elif isinstance(value, str) and value:
        yield ""
        if len(value) > 1:
            yield value[:len(value) // 2]
            yield value[len(value) // 2:]
            yield value[:-1]
            yield value[1:]


def shrink(exe: Path, stem: str, spec: tuple, steps: list, budget: int = 120) -> tuple:
    """The fewest steps, and the smallest last event, that still show a mismatch (greedy, within a budget of runs)."""
    tries = [budget]

    def fails(trial: list):
        if tries[0] <= 0:
            return None
        tries[0] -= 1
        got = run_steps(exe, stem, spec, trial)["miss"]
        return trial[:got[0] + 1] if got else None

    cur = steps
    chunk = max(len(cur) // 2, 1)
    while chunk >= 1 and tries[0] > 0:
        at, progressed = 0, False
        while at < len(cur) - 1 and tries[0] > 0:
            trial = cur[:at] + cur[min(at + chunk, len(cur) - 1):]
            kept = fails(trial) if len(trial) < len(cur) else None
            if kept:
                cur, progressed = kept, True
            else:
                at += chunk
        chunk = chunk // 2 if not progressed or chunk > 1 else chunk
        if not progressed and chunk == 0:
            break
        if chunk == 1 and not progressed:
            break
    changed = True
    while changed and tries[0] > 0:
        changed = False
        last = cur[-1]
        for env_key in list(last.get("env") or {}):
            trial = cur[:-1] + [{**last, "env": {k: v for k, v in last["env"].items() if k != env_key}}]
            kept = fails(trial)
            if kept:
                cur, changed = kept, True
                break
        if changed:
            continue
        for ev in smaller(last["ev"]):
            if tries[0] <= 0:
                break
            kept = fails(cur[:-1] + [{**last, "ev": ev}])
            if kept:
                cur, changed = kept, True
                break
    return cur, budget - tries[0]


def seeds_of(stem: str, cases: dict) -> list:
    """Every event of the hook's fixed cases, its paths written as placeholders."""
    import fuzz
    out = []
    for name, (_, _, setup, make, _) in cases.items():
        if name.split()[0] != stem:
            continue
        top = repo(setup)
        try:
            out += [fuzz.placeholders(e, top, temp(top)) for e in make(top) if isinstance(e, dict)]
        finally:
            for gone in (top, temp(top), home_of(top)):
                shutil.rmtree(gone, ignore_errors=True)
    return out


def fuzz_main(exe: Path, only, n: int, seed: str) -> int:
    """parity.py --fuzz [N] [--seed S]: N random events per ported hook, compared as the fixed cases are."""
    import random
    import fuzz
    listed = subprocess.run([str(exe), "--list"], capture_output=True, text=True).stdout.split()
    cases, bad = all_cases(), []
    print(f"fuzz: {n} events a hook, seed {seed}")
    for stem in listed:
        if only and stem not in only:
            continue
        variants = {name: c for name, c in cases.items() if name.split()[0] == stem and "(fuzz" not in name}
        if not variants or not (LOADOUT / next(iter(variants.values()))[0]).is_file():
            continue
        seeds, tally = seeds_of(stem, cases), {"effects": 0, "passes": 0, "events": 0, "misses": 0}
        for name, spec in variants.items():                  # each setup the fixed cases use: a repo with and without
            count = -(-n // len(variants))                   # commits, a state file broken, an env set
            steps = fuzz.steps(stem, seeds, random.Random(f"{seed}:{name}"), count)
            try:
                got = run_steps(exe, stem, spec, steps)
            finally:
                fuzz.cleanup(stem)
            for k in ("effects", "passes", "events"):
                tally[k] += got[k]
            if got["miss"] is None:
                continue
            tally["misses"] += 1
            i, part, py, cc = got["miss"]
            small, runs = shrink(exe, stem, spec, steps[:i + 1])
            fuzz.cleanup(stem)
            _, part, py, cc = run_steps(exe, stem, spec, small)["miss"] or got["miss"]
            fuzz.cleanup(stem)
            which = {"answer": 0, "state": 1}.get(part, 2)
            bad.append(f"{name}: the {part} differs; smallest reproduction found ({len(small)} steps, {runs} runs):\n"
                       + "".join(f"    {fuzz.shown(s)}\n" for s in small)
                       + f"    python: {json.dumps(py[which])[:400]}\n    native: {json.dumps(cc[which])[:400]}")
        ok = not tally["misses"] and tally["effects"] and tally["passes"]
        print(f"{'ok ' if ok else 'BAD'} {stem:18} {tally['events']:3} events, {tally['effects']:3} answered or changed "
              f"state, {tally['passes']:3} with no answer, {tally['misses']} mismatches ({len(variants)} setups)")
        if not tally["effects"] or not tally["passes"]:
            bad.append(f"{stem}: vacuous fuzz: {tally['effects']} events answered or changed state, {tally['passes']} "
                       "with no answer (each needs at least one)")
    print("\n".join(["", "FUZZ MISMATCHES:", *bad]) if bad else "\nFUZZ OK")
    return 1 if bad else 0


def main() -> int:
    exe = Path(sys.argv[sys.argv.index("--exe") + 1]) if "--exe" in sys.argv else build()
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
    if "--fuzz" in sys.argv:
        at = sys.argv.index("--fuzz") + 1
        n = int(sys.argv[at]) if at < len(sys.argv) and sys.argv[at].isdigit() else 40
        seed = sys.argv[sys.argv.index("--seed") + 1] if "--seed" in sys.argv else "0"
        sys.path.insert(0, str(HERE))
        return fuzz_main(exe, only, n, seed)
    listed = subprocess.run([str(exe), "--list"], capture_output=True, text=True).stdout.split()
    bad, total = [], {"python": 0.0, "native": 0.0, "events": 0}
    cases = all_cases()
    for name, (script, args, setup, make, env) in cases.items():
        stem = name.split()[0]
        if only and stem not in only:
            continue
        if not (LOADOUT / script).is_file():                 # a plugin's public copy holds only its own hooks
            continue
        py_top, cc_top = repo(setup), repo(setup)
        py_evs, cc_evs, misses, spoke = make(py_top), make(cc_top), 0, 0
        for py_ev, cc_ev in zip(py_evs, cc_evs):
            if callable(py_ev):
                py_ev(), cc_ev()
                continue
            py, py_t = answer([sys.executable, "-S", "-B", str(LOADOUT / script), *args], py_ev, py_top, env)
            cc, cc_t = answer([str(exe), stem, *args], cc_ev, cc_top, env)
            total["python"] += py_t
            total["native"] += cc_t
            total["events"] += 1
            spoke += bool(cc)
            if same_place(as_json(py), py_top) != same_place(as_json(cc), cc_top):
                misses += 1
                bad.append(f"{name}: {json.dumps(cc_ev)[:140]}\n    python: {py[:200]}\n    native: {cc[:200]}")
        if same_place(state(py_top), py_top) != same_place(state(cc_top), cc_top):
            misses += 1
            bad.append(f"{name}: state differs\n    python: {str(state(py_top))[:300]}\n"
                       f"    native: {str(state(cc_top))[:300]}")
        said = sum(1 for e in cc_evs if not callable(e))
        print(f"{'ok ' if not misses else 'BAD'} {name:24} {said:3} events, {spoke:2} answered, "
              f"{len(state(cc_top)):2} state items, {misses} mismatches")
        for top in (py_top, cc_top):
            shutil.rmtree(top, ignore_errors=True)
            shutil.rmtree(temp(top), ignore_errors=True)
            shutil.rmtree(home_of(top), ignore_errors=True)
    bad += [f"{s}: ported with no parity case" for s in sorted(set(listed) - {n.split()[0] for n in cases})]
    n = max(total["events"], 1)
    print(f"\n{total['events']} events. Mean per event: python {1000 * total['python'] / n:.1f} ms, "
          f"native {1000 * total['native'] / n:.1f} ms")
    print("\n".join(["", "MISMATCHES:", *bad]) if bad else "PARITY OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
