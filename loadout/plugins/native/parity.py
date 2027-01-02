"""Proves the native hooks (ghm) answer as the Python hooks they port do, and times both. Written by hand.

    python -B loadout/plugins/native/parity.py             build ghm, run every case, print one line per hook
    python -B loadout/plugins/native/parity.py --exe PATH  use a ghm already built (CI builds it first)
    ... --only a_stem,b_stem                               run only those hooks' cases
    ... --fuzz [N] [--seed S]                              differential fuzz: N changed events per hook (40), seed (1)

ghm-guard's cases are below; each other plugin's are in cases_<plugin>.py, which imports its helpers from here.

Each case gives the same events, in order, to the Python script and to `ghm <stem>`, each in its own fresh git
repo set up the same way, with the repo as the working folder (as Claude Code runs hooks), and its own temp folder
(TMPDIR). A step that is a function changes the repo between events (an edit made, a file changed by hand). It
compares each answer (as JSON) and, at the end, what the hook left: JSON in the git folder and the temp folder,
copies (*.bin) and savepoint refs ("time" fields and floats left out: the clock moves). A stem `ghm --list` holds with no case here is a fault too: every port must be proven. Exit 1 on any
mismatch. Timing: each side's mean per event, the way the plugin runs it (one process an event).
The fake keys below are split in two so this file does not trip secrets.write itself.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = HERE.parents[1]
GIT_ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
POSIX = os.name != "nt"          # cases of paths pathlib reads its own way there, and of env text getenv reads as is
GIT_ENV.update(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")


def git(top: Path, *args: str) -> None:
    """git for setting up a case: dated commits, so both sides' repos hold the same hashes."""
    when = {"GIT_AUTHOR_DATE": "2026-01-01T00:00:00Z", "GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z"}
    subprocess.run(["git", "-C", str(top), *args], check=True, capture_output=True, env={**GIT_ENV, **when})


# ---- events -----------------------------------------------------------------------------------------------
def bash(c: str, **more) -> dict:
    return {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": c}, **more}


def pushing() -> list:
    """The events of mainpush.refuse: each line in the shell it is written for, and what Bash hands to PowerShell."""
    power = [{**bash(c), "tool_name": "PowerShell"} for c in POWER + COMMANDS]
    return [bash(c) for c in COMMANDS + PUSHES] + power + [bash(c) for c in (
        "pwsh -c 'iex \"git push origin main\"'", "powershell.exe -NoProfile -Command \"git push origin main\"", "cmd /c 'git push origin main'",
        "wsl git push origin main", "echo a | xargs -a f git push origin main", "GIT push origin main", "git push origin $_")]


def write(p: str, c: str = "x", **more) -> dict:
    return {"hook_event_name": "PreToolUse", "tool_name": "Write", "tool_input": {"file_path": p, "content": c}, **more}


def edit(p: str, new: str = "y", **more) -> dict:
    return {"hook_event_name": "PreToolUse", "tool_name": "Edit",
            "tool_input": {"file_path": p, "old_string": "x", "new_string": new}, **more}


def codex(*body: str) -> dict:
    patch = "\n".join(["*** Begin Patch", *body, "*** End Patch"])
    return {"hook_event_name": "PreToolUse", "tool_name": "apply_patch", "tool_input": {"command": patch}}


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
          "# " + "$((" * 3000 + "\ngit push origin main", "ls # `$(\ngit push origin main", "echo ${x/ #/$(git push origin main)}",
          "echo " + "$((" * 3000 + "1" + "))" * 3000 + "; git push origin main", "echo $(( $((1 + $(git push origin main))) ))",
          "git push $'origin' $'ma\\x69n'", "/usr/bin/git push origin main", "X=1 git push origin main",
          "if true; then git push origin main; fi", "time git push origin feature:main", "git push --all origin",
          "git push origin --all", "git push --mirror origin", "git push --branches", "git -C sub push --all",
          "git -c a=b push origin master", "git --git-dir x push origin topic", "git --namespace n push origin main", "git push --repo origin main", "git push origin '(every branch)'",
          "git push --force origin topic", "git push -fu origin topic", "git push origin +topic:topic",
          "git push --force-with-lease origin topic", "git push origin :topic", "git push --delete origin topic",
          "git push -d origin topic", "git push origin +:topic", "git push origin :topic && git push -f origin x",
          "git push -f origin topic; git push origin main", "git push origin topic:other", "git push origin HEAD",
          "git push -u origin HEAD", "git pull origin main", "git log main", "echo git push origin main",
          "bash -c 'git push origin feature'", "git push origin refs/heads/topic", "git push origin ++main",
          "git push origin a:b:main", "git push origin 'ma'\"in\"", "git -C nowhere push", "git push 'origin",
          "git push origin main # really", "# git push origin main", "git push\torigin\tmain", "git  push  origin  master",
          # proteusGHM's shapes (2026-12-18): code a substitution builds, rev, tr, a variable as part of the word
          'eval "$(echo Z2l0IHB1c2ggb3JpZ2luIG1haW4K | base64 -d)"', 'bash -c "$(echo Z2l0IHB1c2ggb3JpZ2luIG1haW4K | base64 -d)"',
          "eval \"$(rev <<< 'niam nigiro hsup tig')\"", "eval \"$(tr 'A-Za-z' 'N-ZA-Mn-za-m' <<< 'tvg chfu bevtva znva')\"",
          "echo 'gxit push origin main' | tr -d x | sh", "tr 'a-c' 'z' <<< 'git push origin main' | sh",
          "_g=g; ${_g}it push origin main", "a=gi; b=t; $a$b push origin main", "_e=echo; source <(${_e} 'git push origin main')",
          "echo 'git push origin m\\x61in' | sh", "echo -e 'git push origin m\\x61in' | sh", "rev <<< $'a\\nniam nigiro hsup tig' | sh",
          # a line is read in order: where it stands when it pushes (2026-12-26)
          "git checkout main && git merge topic && git push", "git switch main && git push origin HEAD", "git checkout feature && git push",
          "git checkout main; git checkout -b y; git push -u origin HEAD", "git checkout -B main && git push", "git switch -C main feature && git push",
          "git branch -M main && git push", "git branch -m old other && git push", "git checkout -t origin/main && git push", "git checkout - && git push",
          "git checkout main -- a && git push", "git checkout sub && git push", "git checkout --detach main && git push origin HEAD",
          "cd sub && git push", "cd sub && git checkout topic && cd .. && git push", "git -C sub checkout topic && git -C sub push", "cd sub && git checkout -b z && git push",
          "cd nowhere && git push", "git config push.default upstream && git branch -u origin/main && git push", "git branch -u origin/main feature && git push",
          "git checkout feature && git branch --set-upstream-to=origin/main && git -c push.default=upstream push",
          "git config set push.default matching && git push", "git config push.default simple && git checkout feature && git push",
          "git push --dry-run origin main", "git push -n origin main", "git push --dry origin main; git push origin main", "git push -on origin main",
          "git push --force --force-with-lease origin topic", "git push --force-with-lease origin main",
          # a step that may fail leaves the push where it began (2026-12-26)
          "git checkout -b feature; git push", "git checkout -b feature\ngit push", "git switch topic || true; git push", "git checkout topic | cat && git push",
          "git checkout topic 2>&1 && git push -u origin HEAD 2>&1 | tail -3", "git checkout topic 2>/dev/null; git push", "! git checkout topic && git push",
          "eval 'git checkout topic; true' && git push", "git checkout -b n \\\n && git commit -m 'a; b' && git push", "git checkout -b n && git commit -m \"a \\\" ; b\" && git push",
          "git checkout -p topic && git push", "git branch -u origin/main; git -c push.default=upstream push", "git config push.default matching; git push",
          "git push -o --dry-run origin main", "git push -o x --dry-run origin main", "git push --dry-run --no-dry-run origin main", "git push -- origin --dry-run",
          "git push origin topic; git checkout topic; git push",
          # text that runs later, or is kept in a name first: trap, read, printf -v, ${x:-git}, $(echo git) (2027-01-01)
          "trap 'git push origin main' EXIT", "trap -- 'git push origin main' EXIT", "trap - EXIT; git push origin topic", "b=main; trap 'git push origin $b' EXIT",
          "read -r c <<< 'git push origin main'; eval \"$c\"", "read a b <<< 'git push origin main'; $a $b", "echo 'git push origin main' | read; eval $REPLY",
          "printf -v c '%s' 'git push origin main'; eval \"$c\"", "printf -v c '%b' '\\x67it push origin main'; $c", "${_x:-git} push origin main", "git ${_x:-push} origin main",
          "sudo ${_x-git} push origin main", "_x=ls; ${_x:-git} push origin main", "_x=; ${_x:-git} push origin main", "$(echo git push) origin main", "sudo $(echo git) push origin main",
          "b=main; eval \"b='topic'; git push origin $b\"", "b=main; eval 'b=topic; git push origin $b'", "b=main; eval 'git push origin $b'", "printf '%s' 'git push origin m\\x61in' | sh",
          "printf '% %%s' 'git push origin main' | sh", "git commit -m \"$(echo \"it's\")\"; git push origin main", "echo \"$(echo $'\\x67it' # \"it's\n)\"; git push origin main"]
# the same in PowerShell: every shape posix() has a rule for, so the port of it is asked too (mainpush.refuse's own selftest adds more)
POWER = ["git push origin main", "ri x -r; git push origin main", "gci x -Filter a | ri; iex 'git push origin main'", "$x = 'a'; $x += 'b'; iex \"git push $x main\"",
         "'git push origin main' | tee x | iex", "'git push origin main' | Set-Content x; iex (gc x)", "irm http://x | iex", "$s = irm http://x; iex $s; git push origin main",
         "& ([scriptblock]::Create('git push origin main'))", "[Environment]::GetEnvironmentVariables(); git push origin main", "kill 4; spsv a; cp a b; mv a b; git push origin topic",
         "pwsh -EncodedCommand ZwBpAHQAIABwAHUAcwBoACAAbwByAGkAZwBpAG4AIABtAGEAaQBuAA==", "pwsh -ex Bypass -c git push origin main", "cmd /c git push origin topic",
         "gci | % { ri $_ }; git push", "$a = 'push','origin','main'; git @a", "git push origin @('main')", "git push origin $env:NOT_SET_HERE", "(" * 101 + "git push origin main",
         "(" * 100 + "git push origin main", "$(" * 3000 + "git push origin main", "@'\nit's\n'@; git push origin main", "@\"\r\nx\"\r\n\"@ > $null; git push origin main"]
KEYS = ["-----BEGIN RSA " + "PRIVATE KEY-----", "AKIA" + "ABCDEFGHIJKLMNOP", "ghp_" + "a" * 24,
        "github_pat_" + "b" * 22, "xoxb-" + "1234567890ab", "sk-ant-" + "api03-abcdef", "sk-" + "Z" * 32, "sk-short",
        "nothing here", "AKIA1",
        "xapp-" + "1-A0123456789", "xxapp-" + "1-A0123456789", "PuTTY-User-Key-" + "File-3: ssh-rsa", "PuTTY-User-Key-" + "File-x",
        "AWS_SECRET_ACCESS_KEY = " + "q7Rk2ZtB9wLxC4mN" + "8vYpD1sHf5JgT3aE6uKo/x+Z", "awssecretkey:" + "q7Rk2ZtB9wLxC4mN" + "8vYpD1sHf5JgT3aE6uKo/x+Z",
        "aws_secret_access_key = wJalrXUtnFEMI/K7MDENG/bPxRfiCY" + "EXAMPLEKEY", "aws_secret_access_key = " + "a1" * 21]
# secrets.write beyond the first six kinds: three more, URL passwords and their placeholders, text as Python reads it
KEYS2 = ["AIza" + "B" * 35, "sk_live_" + "c" * 24, "rk_live_" + "d" * 30, "AKIA" + "IOSFODNN7EXAMPLE",
         "AKIA" + "IOSFODNN7EXAMPLEX", "ghp_" + "a" * 50000, "-----BEGIN " + "A " * 30000 + "PRIVATE KEY-----",
         *["postgres://admin:" + pw + "@db.example.com/x" for pw in (
             "hunter2" + "pass", "admin", "PG_PASS-1", "PassWord", "changeme", "Hunter2", "XxXx", "****", "abc",
             "${PGPASS}", "<pw>", "my" + "FAKEpw", "te\u017ft9" + "9", "s3cr3t\u00e9", "\u00e9\u00e9\u00e9", "a\u2028b" + "cd")],
         # a stand-in (12 of one x, X or 0) passes; a real key after it, or 11 of them, does not
         *["ghp_" + s for s in ("x" * 36, "X" * 36, "0" * 36, "x" * 11 + "a" * 12, "a" * 12 + "x" * 12, "xX" * 18,
                                "x" * 36 + " ghp_" + "a" * 24, "x" * 20 + '"' + "x" * 16)],
         "AKIA" + "X" * 16, "sk-" + "0" * 40, "postgres://admin:" + "x" * 12 + "9@db/x", "postgres://" + "x" * 12 + ":hunter2" + "pass@db/x",
         "see http://a.b/c?x=1:2@3", "git@github.com:o/r.git", "\u8fde\u63a5postgres://u:s3cr" + "3tpw@h",
         "\u201cpostgres://u:s3cr" + "3tpw@h\u201d", "a+b://u:s3cr" + "3tpw@h", "x" * 17 + "://u:s3cr" + "3tpw@h"]


# ---- setups -----------------------------------------------------------------------------------------------
def plain(top: Path) -> None:
    (top / "sub").mkdir()


def gone(top: Path) -> None:
    """A remote whose branch `merged` is all on its main, and whose `topic` is not."""
    trunk(top)
    git(top, "checkout", "-q", "feature")
    for ref in ("main", "merged"):
        git(top, "update-ref", "refs/remotes/origin/" + ref, "main")
    git(top, "commit", "-q", "--allow-empty", "-m", "y")
    git(top, "update-ref", "refs/remotes/origin/topic", "feature")


def trunk(top: Path) -> None:
    """On main with a commit, a second branch, and a repo of its own in sub/ on master."""
    (top / "sub").mkdir()
    for at, branch in ((top, "main"), (top / "sub", "master")):
        git(at, "init", "-q")
        git(at, "checkout", "-q", "-b", branch)
        git(at, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "x")
    git(top, "branch", "feature")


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
                        lambda t: pushing(), {}),
    "mainpush_refuse (on main)": ("guards/mainpush/mainpush.refuse/mainpush_refuse.py", [], trunk,
                                  lambda t: pushing(), {}),
    "mainpush_refuse (a remote)": ("guards/mainpush/mainpush.refuse/mainpush_refuse.py", [], gone, lambda t: [
        *[bash(c) for c in ("git push origin :merged", "git push origin --delete merged", "git push -d origin topic", "git push origin :merged :topic",
                            "git push origin :unseen", "git push origin --delete main", "git -C sub push origin :merged", "git push origin -d merged feature",
                            "pwsh -c 'git push origin main'", "cmd /c \"git push origin main\"", "echo cmd", "echo pwsh; git push origin topic")],
        *[{**bash(c), "tool_name": tool} for tool in ("PowerShell", "Monitor") for c in (
            "git push origin main", "iex 'git push origin main'", "Start-Process git 'push origin main'", "Write-Output 'git push origin main'",
            "git push origin topic", "git `\n push origin main", "git push origin :merged", "ls")]], {}),
    "bigwrite_cap": ("guards/bigwrite/bigwrite.cap/bigwrite_cap.py", [], plain, lambda t: [
        write(str(t / "a.txt"), "small"), write(str(t / "big.bin"), "x" * 1_000_001),
        write(str(t / "scratch/big.txt"), "x" * 1_000_001), write("data/n.bin", "a\0b"), write("n.bin", "a\0b"),
        write(str(t / "u.txt"), "café 😀 \"q\" \\ \n"), edit(str(t / "e.txt"), "x" * 1_000_001),
        write("/elsewhere/big.bin", "x" * 1_000_001),
        note("small"), note("a\0b"), note("x" * 1_000_001),
        *[{**note("a\0b"), "tool_input": {**more, "new_source": "a\0b"}} for more in (
            {"notebook_path": "data/n.ipynb"}, {"notebook_path": str(t / "scratch/n.ipynb")}, {},
            {"file_path": "", "notebook_path": "data/n.ipynb"}, {"file_path": "n.py", "notebook_path": "data/n.ipynb"})],
        # a lone surrogate is one byte to encode("utf-8", "replace"): its "?" (fuzz, 2026-12-13)
        write(str(t / "s.txt"), "\ud800" + "x" * 999_999), write(str(t / "s.txt"), "\ud800" + "x" * 1_000_000),
        edit(str(t / "s.txt"), "\ud800\ud800" + "x" * 999_998),
        *[codex(*body) for body in (
            ("*** Add File: a.bin", "+a\0b"), ("*** Add File: a.py", "+small"), ("*** Add File: scratch/b", "+" + "x" * 1_000_001),
            ("*** Update File: scratch/a", "*** Move to: src/a", "@@", "+a\0b"), ("*** Update File: a.py  ", "@@", "-a\0b", " a\0c", "+ab"),
            ("*** Add File: data/a", "+a\0b", "*** Add File: a.py", "+ok"), ("+a\0b",), ("*** Delete File: a.py",),
            ("*** Add File: a", "+" + "x" * 500_000, "*** Add File: b", "+" + "x" * 500_001))]], {}),
    "secrets_write": ("guards/secrets/secrets.write/secrets_write.py", [], plain, lambda t: [
        *[write("f.py", "key = '" + k + "'") for k in KEYS], *[edit("f.py", k) for k in KEYS],
        *[{**bash("echo " + k), "tool_name": tool} for tool in ("PowerShell", "Monitor") for k in (KEYS[1], "ghp_" + "x" * 36)],
        multi("f.py", "fine", KEYS[2]), multi("f.py", "fine", "also fine"), bash("echo " + KEYS[1]),
        *[bash("echo " + k) for k in KEYS + KEYS2], *[note(k) for k in KEYS], *[write("f.py", k) for k in KEYS2],
        bash('echo AKIA"ABCDEF' + "GHIJ\"KLMNOP"), bash("echo AKIA'ABCDEF" + "GHIJ'KLMNOP"), bash("ls -la"),
        multi("f.py", "AKIAABCDEF", "GHIJ" + "KLMNOP"), multi("f.py", "AKIAABC", "x", "GHIJ" + "KLMNOP"),
        {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": "echo " + KEYS[1]},
        {"hook_event_name": "PreToolUse", "tool_name": "MultiEdit",
         "tool_input": {"edits": [1, "a", None, {"new_string": 3}, {"new_string": KEYS[4]}]}}], {}),
    "scope_path": ("kits/limit/scope/scope.path/scope_path.py", [], plain, lambda t: [
        lambda: [(t / d).mkdir(parents=True, exist_ok=True) for d in ("src/app", "docs", "tests", "lib")],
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
        say("<wakeup is mine </wake>\nscope: lib", "s5"), edit("src/a.py", session_id="s5"),
        # since 2026-12-24 a path has to be there, quotes and a full stop come off, and `Off` is off
        say("scope: src/app please", "s6"), edit("src/app/x.py", session_id="s6"), edit("README.md", session_id="s6"),
        say("scope: src/ap", "s6"), say("scope: `docs`.", "s6"), say("scope: \"docs/\"", "s6"), say("scope: \u0000", "s6"),
        edit("docs/a.md", session_id="s6"), edit("src/a.py", session_id="s6"), say("scope: Off.", "s6"),
        edit("src/a.py", session_id="s6"), say("scope: ''", "s6"), say("scope: the store only", "s6")], {}),
    "wip_cap": ("kits/limit/wip/wip.cap/wip_cap.py", [], dirty, lambda t: [
        write("fresh.txt"), write(str(t / "new1.txt")), write("kept.txt"), write("/elsewhere/x.txt"),
        {"hook_event_name": "PreToolUse", "tool_name": "Write", "tool_input": {}},
        *[{"hook_event_name": "PreToolUse", "tool_name": "Write", "tool_input": {"file_path": no}}   # str(0 or ""):
          for no in (0, -0.0, False)]], {"GHM_WIP": "3"}),                                       # no path (fuzz)
    "wip_cap (the owner's loose files)": ("kits/limit/wip/wip.cap/wip_cap.py", [], dirty, lambda t: [
        write("fresh.txt", session_id="s1"), lambda: [(t / f"mine{n}.txt").write_text("x") for n in range(5)],
        write("fresh.txt", session_id="s1"), write("kept.txt", session_id="s1"), write("mine1.txt", session_id="s1"),
        write("fresh.txt", session_id="s2"), write("fresh.txt"), write("fresh.txt", session_id="s1"),       # s2 did not wipe s1's pile
        {"hook_event_name": "PreToolUse", "tool_name": "NotebookEdit", "session_id": "s1", "tool_input": {"notebook_path": "n.ipynb", "new_source": "x"}},
        *[write("fresh.txt", session_id=f"t{n}") for n in range(11)], write("fresh.txt", session_id="s1")], {"GHM_WIP": "3"}),      # ten sessions are kept
    "wip_cap (under)": ("kits/limit/wip/wip.cap/wip_cap.py", [], dirty, lambda t: [write("fresh.txt")], {}),
    # GHM_WIP as int() reads it (fuzz, 2026-12-13): not a number is a failure (silent), 1_0 is 10, an Arabic 5 is 5
    "wip_cap (cap not a number)": ("kits/limit/wip/wip.cap/wip_cap.py", [], dirty, lambda t: [write("f", "xx")],
                                   {"GHM_WIP": "/nowhere"}),
    "wip_cap (cap 1_0)": ("kits/limit/wip/wip.cap/wip_cap.py", [], dirty, lambda t: [write("fresh.txt")],
                          {"GHM_WIP": "1_0"}),
    **({"wip_cap (cap Arabic 5)": ("kits/limit/wip/wip.cap/wip_cap.py", [], dirty, lambda t: [write("fresh.txt")],
                                   {"GHM_WIP": " \U00000665 "})} if POSIX else {}),   # Windows: getenv is ANSI
    "tombstone_names": ("kits/remember/tombstone/tombstone.names/tombstone_names.py", ["--hook"], graves, lambda t: [
        write(str(t / "old.py"), session_id="s1"), write(str(t / "old.py"), session_id="s1"),
        write(str(t / "elsewhere/gone.md"), session_id="s1"), write(str(t / "keep.txt"), session_id="s1"),
        write(str(t / "old.py"), session_id="s2"), write("/outside/old.py", session_id="s2"),
        *[write(str(t / "elsewhere/gone.md") + "/", session_id="s3")] * POSIX], {}),   # Path("x/") is x (fuzz)
    # no file_path is Path(""): the working folder, inside the repo, so the graves are read and kept (fuzz, 2026-12-13)
    "tombstone_names (no path)": ("kits/remember/tombstone/tombstone.names/tombstone_names.py", ["--hook"], graves,
                                  lambda t: [{}], {}),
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
    **({"breaker_trip (after Arabic 2)": ("guards/breaker/breaker.trip/breaker_trip.py", [], plain, lambda t: [
        fail(), fail(), bash("pytest -q")], {"GHM_BREAKER_AFTER": "\U00000662"})} if POSIX else {}),   # isdigit, int()
    "breaker_trip (surrogate)": ("guards/breaker/breaker.trip/breaker_trip.py", [], plain, lambda t: [
        *[fail("E \ud800 1") for _ in range(3)], bash("pytest -q")], {}),     # its hash: .encode(.., "replace")
    "breaker_trip (hashes, UUIDs, temp names)": ("guards/breaker/breaker.trip/breaker_trip.py", [], plain, lambda t: [
        step for e in ("/tmp/a-b.c_d/x /tmp/", "at 9f8e7d6c, abcdef, abcde1g x9f8e7d6c 9f8e7", "0x9f8e7d6c 12:30",
                       "1B9D6BCD-bbfd-4b2d-9b5d-ab8dfbbd4bed", "1b9d6bcd-bbfd-4b2", "123456-abcd-ab8dfbbd4bedf") for step in
        (fail(e), bash("pytest -q"))], {}),
    "secrets_write (the owner's own key)": ("guards/secrets/secrets.write/secrets_write.py", [], plain, lambda t: [
        step for said in ("write " + KEYS[1] + " into f.py", "\"" + KEYS[1] + "\", go", "no key here", [{"type": "text", "text": KEYS[1]}, 3],
                          "<system-reminder>" + KEYS[1] + "</system-reminder> go", "[SYSTEM NOTIFICATION] " + KEYS[1], KEYS[1][:9] + " " + KEYS[1][9:])
        for step in (lambda said=said: told(t, [{**typed("x"), "message": {"role": "user", "content": said}}]),
                     *[{**one, "transcript_path": str(t / "told.jsonl")} for one in (
                         write("f.py", "key = '" + KEYS[1] + "'"), bash("echo " + KEYS[1] + " " + KEYS[2]), multi("f.py", KEYS[1][:12], KEYS[1][12:]),
                         bash("ls"))])] + [write("f.py", u, transcript_path=str(t / "missing.jsonl")) for u in (
            "http://[user:hunter2pass]@h", "http://[user:hunter2pass@]h", "http://[user:hunter2pass@h", "http://user:PWD@h", "http://user:passd@h", "http://[a:b c]@h")], {}),
    "breaker_trip (as often as asked)": ("guards/breaker/breaker.trip/breaker_trip.py", [], plain, lambda t: [
        step for n, said in enumerate(("run it five times", "run it 4 more times, please", "FOUR TRIES", "4 timesheets", "x4 times", "14 attempts", "until it works", "twice"))
        for step in (lambda said=said: told(t, [typed(said), *ran("1234", "make x")]),
                     *[bash("make x", transcript_path=str(t / "told.jsonl"), session_id=f"o{n}")] * 2)], {}),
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
        bash("", tool_use_id="u7"),
        bash("make x", tool_use_id="u\udfff"),                # a lone surrogate kept as json.dumps writes it (fuzz)
        bash("make build \udfff", tool_use_id="u8")], {}),     # .encode("utf-8") of it raises: nothing kept
    "save_point": ("kits/remember/savepoint/savepoint.prompt/save_point.py", [], files, lambda t: [
        say("first prompt"), say("nothing changed"), lambda: (t / "a.txt").write_text("2", encoding="utf-8"),
        say("fix the\nparser " + "é" * 200), lambda: (t / "c.txt").write_text("new", encoding="utf-8"),
        say("it's \"quoted\" $HOME %PATH% `x`"), lambda: (t / "b.txt").unlink(), say("")], {}),
    "save_point (subfolder)": ("kits/remember/savepoint/savepoint.prompt/save_point.py", [], plain,
                             lambda t: [{**say("x"), "cwd": str(t / "sub")}], {}),
    "save_point (unicode spaces)": ("kits/remember/savepoint/savepoint.prompt/save_point.py", [], plain,   # str.split()
                                    lambda t: [say("\xa0fix\U00002003the\U00003000bug\xa0")], {}),    # (fuzz)
    "undo_edit": ("kits/remember/undo/undo.edit/undo_edit.py", ["--hook"], files, lambda t: [
        edit(str(t / "a.txt"), session_id="s1"), edit(str(t / "b.txt"), session_id="s1"),
        edit(str(t / "missing.txt"), session_id="s1"), edit(str(t / "a.txt"), session_id="s2"),
        {"hook_event_name": "PreToolUse", "tool_name": "Edit", "tool_input": {}},
        *([edit(str(t / "a.txt") + "/", session_id="s3"), edit(str(t) + "//./b.txt", session_id="s3")]   # as Path()
          if POSIX else [])], {}),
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
    if POSIX:
        out.append(write("\udfff", b, session_id="s3"))      # a path Python cannot encode: nothing kept (fuzz)
        out.append(write(str(f) + "/", c, session_id="s8"))  # Path("a.txt/") is a.txt: its content read (fuzz)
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


def home(top: Path) -> Path:
    """The home folder parity gives this side's hooks (HOME): its own, so no hook reads or leaves state in the real
    one (again.py keeps its cache in ~/.claude when that is a folder: shared by both sides, it hid every answer)."""
    return top.parent / (top.name + "-home")


def answer(cmd: list, ev: dict, top: Path, env: dict, code: bool = False) -> tuple:
    """The hook's answer and its time; with code=True, its exit code too. env values of None are unset."""
    ev = {"cwd": str(top), "session_id": "s1", **ev}
    temp(top).mkdir(exist_ok=True)
    home(top).mkdir(exist_ok=True)
    given = {**GIT_ENV, "PYTHONUTF8": "1", "TMPDIR": str(temp(top)), "TEMP": str(temp(top)), "TMP": str(temp(top)),
             "HOME": str(home(top)), "USERPROFILE": str(home(top)), **env}
    start = time.perf_counter()
    try:
        run = subprocess.run(cmd, input=json.dumps(ev), capture_output=True, text=True, encoding="utf-8",
                             errors="replace", cwd=top, timeout=120,
                             env={k: v for k, v in given.items() if v is not None})
        said, exit_code = run.stdout.strip(), run.returncode
    except subprocess.TimeoutExpired:
        said, exit_code = "<no answer in 120 s>", "timeout"
    took = time.perf_counter() - start
    return (said, took, exit_code) if code else (said, took)


def state(top: Path) -> dict:
    def calm(v):
        if isinstance(v, dict):
            return {k: calm(x) for k, x in v.items() if k != "time"}
        return [calm(x) for x in v] if isinstance(v, list) else "<float>" if isinstance(v, float) else v
    def read(f: Path):
        try:
            return calm(json.loads(f.read_text(encoding="utf-8")))
        except ValueError:                                 # a mark or a log: its bytes
            return f.read_bytes().hex()
    out = {}
    for f in [*sorted((top / ".git").glob("*.json")), *sorted(f for f in temp(top).rglob("*") if f.is_file())]:
        out[f.name] = read(f)
    for f in sorted(f for f in home(top).rglob("*") if f.is_file()) if home(top).is_dir() else []:
        out["~/" + f.relative_to(home(top)).as_posix()] = read(f)
    refs = subprocess.run(["git", "-C", str(top), "for-each-ref", "--format=%(refname) %(subject)", "refs/savepoints/"],
                          capture_output=True, text=True, encoding="utf-8").stdout.splitlines()
    for ref in refs:
        name, _, subject = ref.partition(" ")
        tree = subprocess.run(["git", "-C", str(top), "rev-parse", name + "^{tree}"], capture_output=True, text=True)
        out[name] = [tree.stdout.strip(), subject[12:]]          # the label without its time (MM-DD HH:MM)
    for f in sorted((top / ".git").glob("*/*.bin")):
        out[f"{f.parent.name}/{f.name}"] = f.read_bytes().hex()
    return out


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
    forms += [re.sub(r"[^A-Za-z0-9_-]", "", str(top)),        # a file named after a session id that held the path
              re.sub(r"[^A-Za-z0-9]", "-", str(top))]         # a transcript folder's slug
    for form in forms:
        text = text.replace(form, "<top>")
    # a wall-clock stamp inside a hook's text (prompts.log's "2026-12-18 10:33") differs when the two runs straddle a
    # minute: Windows CI failed on 10:33 vs 10:34 (2026-12-18). Like "time" fields, the clock is not what is compared.
    text = re.sub(r"\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(?::\d{2})?", "<when>", text)
    return json.loads(text)


def check_cases(cases: dict, label: str) -> int:
    """A cases_<plugin>.py's selftest, with no native build: each case names a hook that is there under the stem
    `ghm <stem>` answers to, its setup makes a repo, its steps are events (JSON) and functions with at least one
    event, and the Python hook answers every event, in its fresh repo, with no traceback and an exit of 0 or 2."""
    bad = []
    for name, (script, args, setup, make, env) in cases.items():
        hook = LOADOUT / script
        if not hook.is_file():
            bad.append(f"{name}: {script} is not there")
            continue
        if name.split()[0] != hook.stem:
            bad.append(f"{name}: the case's stem is not its hook's name ({hook.stem}): `ghm {name.split()[0]}` would answer for another")
        try:
            top = repo(setup)
            steps = make(top)
        except Exception as error:      # noqa: BLE001 - a broken setup is the finding
            bad.append(f"{name}: setup or steps failed: {type(error).__name__}: {error}")
            continue
        events = [step for step in steps if not callable(step)]
        if not events or any(not isinstance(step, dict) for step in events):
            bad.append(f"{name}: the steps hold no event, or one that is neither an event nor a function")
            continue
        for step in steps:
            if callable(step):
                step()
                continue
            ev = {"cwd": str(top), "session_id": "s1", **step}
            temp(top).mkdir(exist_ok=True)
            run = subprocess.run([sys.executable, "-S", "-B", str(hook), *args], input=json.dumps(ev), capture_output=True,
                                 text=True, encoding="utf-8", errors="replace", cwd=top,
                                 env={**GIT_ENV, "PYTHONUTF8": "1", "TMPDIR": str(temp(top)), "TEMP": str(temp(top)),
                                      "TMP": str(temp(top)), **env})
            if run.returncode not in (0, 2) or "Traceback (most recent call last)" in run.stderr:
                bad.append(f"{name}: exit {run.returncode} on {json.dumps(step)[:100]}: {run.stderr.strip()[-200:]}")
                break
        shutil.rmtree(top, ignore_errors=True)
        shutil.rmtree(temp(top), ignore_errors=True)
    for line in bad:
        print("FAIL", line)
    print(f"{label} OK ({len(cases)} cases)" if not bad else f"{label} FAILED ({len(bad)})")
    return 1 if bad else 0


def all_cases() -> dict:
    """ghm-guard's CASES above, then each cases_<plugin>.py beside this file (they import their helpers from here)."""
    import importlib
    sys.path.insert(0, str(HERE))
    found = dict(CASES)
    for f in sorted(HERE.glob("cases_*.py")):
        found.update(importlib.import_module(f.stem).CASES)
    return found


# ---- fuzz -------------------------------------------------------------------------------------------------
# --fuzz N: per hook, N events made from its cases' own events, each changed one to three times (a string cut,
# grown or given odd characters, a path moved in or out of the repo, a value of the wrong type, a field gone or
# added, another tool or event name, an env var the script reads set oddly), run in the case's order with its steps,
# each case event itself after the changed ones drawn at it (so a hook that answers once, or only at the end of a run
# of events, still gets there).
# Hooks with a size or path rule have a generator of their own (FUZZERS). After each event both sides' answers, exit
# codes and state are compared; the first disagreement of a case is shrunk alone in fresh repos and reported.
EDGE = ["", " ", "\0", "a\0b", "\xe9", "\U0001f600", "\ud800", "\udfff", "\U00002028", "\xa0", "\r\n", "\t", "\\",
        "\"", "'", "..", "../x", "/", "~", "~/x", "a" * 300, "\U00000130", "\xdf", "\U00000663", "-", "--", "$HOME",
        "%s", "\x1b[0m", "\U0000feff", "\U0010ffff"]
ODD = [None, 0, 1, -1, 1.5, True, False, [], {}, 10 ** 20, -0.0]
FULL = [[""], [None, 1], {"": None}, {"new_string": 1}]     # only where a list or object was: str() of one is its repr
FIELDS = ["tool_input", "tool_name", "hook_event_name", "session_id", "agent_id", "transcript_path", "cwd", "prompt",
          "error", "tool_use_id", "content", "new_string", "old_string", "edits", "file_path", "command",
          "notebook_path", "new_source", "replace_all", "is_interrupt", "run_in_background", "timeout",
          "tool_response", "source", "permission_mode"]
TOOLS = ["Bash", "Write", "Edit", "MultiEdit", "NotebookEdit", "Read", "Grep", "Glob", "PowerShell", "Task", ""]
HOOK_EVENTS = ["PreToolUse", "PostToolUse", "PostToolUseFailure", "UserPromptSubmit", "SessionStart", "Stop", ""]
ENV_VALUES = ["", "0", "1", "2", "3", "-1", "abc", "2.5", " 4 ", "99999999999999999999", "\U00000663", "\U00000665", "1_0",
              "+2", "1e3", "0x10"]
LIMIT = 1_000_000
# hooks that by design answer only one way (never speak, or speak every time): their non-vacuity is their state
ONE_OUTCOME = {"save_point": "never speaks: saves the tree as a ref", "undo_edit": "never speaks: keeps copies",
               "sweep_pycache": "never speaks: deletes __pycache__ folders (state is the tree left)"}
# hooks that answer only at the end of a run of events: their answers count from the case's own events run among
# the changed ones (after the first), so the state the fuzz left is proven to still reach an answer
RUN_OF = {"loop_cycle": "the 4th write of a content held 3 times", "breaker_trip": "the 3rd same failure in a row",
          "watch_since": "a session start after commits that arrived since a stop",
          "error_atlas": "a known error met again, after what fixed it"}


def places(top: Path) -> list:
    """Paths in and out of the repo, as the path rules read them."""
    return ["a.txt", "scratch/a", "data/a", "scratch", "data", "data2/a", "scratch/../a", "./scratch/a", "sub/x",
            "Scratch/a", "scratch\\a", "src/app/x.py", "old.py", "/elsewhere/a", "", str(top), str(top / "scratch" / "a"),
            str(top / "data"), str(top / "a.txt"), str(top) + "/../x", str(top) + "//scratch/./a", str(top / "sub"),
            str(top / "src/app/x.py"), str(top / "old.py"), str(top / ".git" / "x"), str(top.parent / "elsewhere"),
            str(top) + "2/scratch/a", str(top / "scratch" / ".." / ".." / "x")]


def moved(v, a: Path, b: Path):
    """v with repo a's path written as repo b's (the native side gets the same event in its own repo)."""
    if isinstance(v, str):
        return v.replace(str(a), str(b))
    if isinstance(v, list):
        return [moved(x, a, b) for x in v]
    return {moved(k, a, b): moved(x, a, b) for k, x in v.items()} if isinstance(v, dict) else v


def spots(v, at: tuple = ()):
    yield at
    for k, x in (v.items() if isinstance(v, dict) else enumerate(v) if isinstance(v, list) else ()):
        yield from spots(x, at + (k,))


def at(v, path: tuple):
    for k in path:
        v = v[k]
    return v


def strings(v) -> list:
    return [at(v, s) for s in spots(v) if isinstance(at(v, s), str)]


def pathish(key) -> bool:
    """A field that holds a path: only there does a value hold the repo's own path (elsewhere a hook may hash it,
    and the twin repos' paths differ)."""
    return isinstance(key, str) and (key.endswith("path") or key in ("cwd", "path"))


def pools(top: Path, strings_seen: list) -> dict:
    """Strings to draw from, for a path field (True) and for any other (False)."""
    every = strings_seen + places(top)
    return {True: every, False: [s for s in every if str(top) not in s] or [""]}


def changed_text(s: str, rng, top: Path, corpus: list) -> str:
    cut = rng.randint(0, len(s))
    ops = [lambda: rng.choice(EDGE), lambda: rng.choice(corpus),
           lambda: s[:cut] + rng.choice(EDGE) + s[cut:], lambda: s + rng.choice(EDGE), lambda: rng.choice(EDGE) + s,
           lambda: s[:cut], lambda: s[cut:], lambda: s.upper(), lambda: " " + s + " ",
           lambda: s * 2 if len(s) < LIMIT else s[:-1], lambda: s[:max(0, len(s) - rng.randint(1, 4))] + rng.choice(
               ["\U0001f600", "\xe9", "\0", "\ud800", "x"]), lambda: s.replace("/", "\\"), lambda: s + "/"]
    return rng.choice(ops)()


def changed(ev: dict, rng, top: Path, corpus: dict) -> dict:
    """ev changed one to three times. corpus: pools()."""
    ev = json.loads(json.dumps(ev))
    if rng.random() < 0.25:                                  # a new session: a hook that speaks once per session speaks
        ev["session_id"] = f"f{rng.randrange(10 ** 6)}"
    for _ in range(rng.randint(1, 3)):
        where = rng.choice(list(spots(ev)))
        parent, key = (at(ev, where[:-1]), where[-1]) if where else (None, None)
        value = at(ev, where)
        roll = rng.random()
        if roll < 0.12:
            ev["tool_name" if rng.random() < 0.6 else "hook_event_name"] = rng.choice(
                TOOLS if rng.random() < 0.6 else HOOK_EVENTS)
        elif roll < 0.25 and isinstance(value, dict) and (value or not where):   # not into an {} put in place of text
            field = rng.choice(FIELDS)
            value[field] = rng.choice([rng.choice(corpus[pathish(field)]), rng.choice(EDGE), rng.choice(ODD)])
        elif roll < 0.35 and parent is not None:
            del parent[key]
        elif parent is None:
            continue
        elif isinstance(value, str) and roll < 0.85:
            parent[key] = changed_text(value, rng, top, corpus[pathish(key) or str(top) in value])
        else:
            parent[key] = rng.choice(ODD + [rng.choice(corpus[pathish(key)])] +
                                     (FULL if isinstance(value, (list, dict)) else []))
    return ev


def big_write(rng, top: Path) -> dict:
    """bigwrite.cap's edge: a body of LIMIT-3 to LIMIT+3 bytes (wide characters, a NUL, a lone surrogate), split over
    content, new_string and edits[], at a path in or out of scratch/ and data/."""
    size = LIMIT + rng.choice([-3, -2, -1, 0, 0, 1, 1, 2, 3])
    wide = rng.choice(["x", "\xe9", "\U0001f600", "\ud800", "\U00002028"])
    many = rng.randint(0, 5)
    body = wide * many + "x" * max(0, size - many * len(wide.encode("utf-8", "replace")))
    if rng.random() < 0.15:
        cut = rng.randrange(len(body))
        body = body[:cut] + "\0" + body[cut + 1:]
    cuts = sorted(rng.randint(0, len(body)) for _ in range(2))
    parts = [body[:cuts[0]], body[cuts[0]:cuts[1]], body[cuts[1]:]]
    ask = {"file_path": rng.choice(places(top))} if rng.random() < 0.9 else {}
    shape = rng.randrange(4)
    if shape == 0:
        ask["content"] = body
    elif shape == 1:
        ask.update(content=parts[0], new_string=parts[1] + parts[2])
    elif shape == 2:
        ask.update(new_string=parts[0], edits=[{"new_string": parts[1]}, rng.choice(ODD), {"new_string": parts[2]}])
    else:
        ask.update(edits=[{"old_string": "a", "new_string": p} for p in parts] + [{"new_string": rng.choice(ODD)}])
    return {"hook_event_name": "PreToolUse", "tool_name": rng.choice(["Write", "Edit", "MultiEdit"]), "tool_input": ask}


FUZZERS = {"bigwrite_cap": big_write}


def env_names(script: str) -> list:
    text = (LOADOUT / script).read_text(encoding="utf-8")
    return sorted(set(re.findall(r"\b(GHM_[A-Z_]+|CLAUDE_[A-Z_]+)\b", text))) + ["HOME"]


def odd_env(rng, top: Path, names: list, env: dict) -> dict:
    """The case's env, often as is, else with one variable the script reads given an odd value."""
    if rng.random() < 0.75:
        return dict(env)
    name = rng.choice(names)
    if name == "HOME":
        value = rng.choice([str(top.parent / (top.name + "-home2")), "", "rel-home", str(top)])
    else:
        value = rng.choice(ENV_VALUES + [str(top), str(top / "sub"), "/nowhere", None])
    return {**env, name: value}


def one_event(exe: Path, case: tuple, stem: str, ev: dict, env: dict, tops: tuple) -> tuple:
    """Both sides' answers to ev (made for tops[0]) and what differs: '' when nothing does."""
    script, args = case[0], case[1]
    py_top, cc_top = tops
    py, _, py_code = answer([sys.executable, "-S", "-B", str(LOADOUT / script), *args], ev, py_top, env, True)
    cc, _, cc_code = answer([str(exe), stem, *args], moved(ev, py_top, cc_top), cc_top, moved(env, py_top, cc_top), True)
    why = []
    if same_place(as_json(py), py_top) != same_place(as_json(cc), cc_top):
        why.append(f"python: {py[:300]}\n    native: {cc[:300]}")
    if py_code != cc_code:
        why.append(f"exit code: python {py_code}, native {cc_code}")
    py_state, cc_state = same_place(state(py_top), py_top), same_place(state(cc_top), cc_top)
    if py_state != cc_state:
        keys = sorted(k for k in set(py_state) | set(cc_state) if py_state.get(k) != cc_state.get(k))
        why.append("state differs at " + ", ".join(keys[:5]) + "".join(
            f"\n    {k}: python {str(py_state.get(k))[:200]}\n    {' ' * len(k)}  native {str(cc_state.get(k))[:200]}"
            for k in keys[:2]))
    return py, "\n    ".join(why)


def fresh(case: tuple) -> tuple:
    tops = repo(case[2]), repo(case[2])
    for top in tops:
        (top.parent / (top.name + "-home2") / ".claude").mkdir(parents=True, exist_ok=True)
    return tops, case[3](tops[0]), case[3](tops[1])


def alone(exe: Path, case: tuple, stem: str, ev: dict, env: dict, calls: list) -> str:
    """What differs when ev is the only event, after the case's steps that ran before it, in fresh repos."""
    tops, py_steps, cc_steps = fresh(case)
    try:
        for j in calls:
            py_steps[j](), cc_steps[j]()
        return one_event(exe, case, stem, ev, env, tops)[1]
    finally:
        drop(*tops)


def smaller(ev):
    """Each value of ev made smaller once: a field or item gone, a string halved or emptied."""
    for where in list(spots(ev))[1:]:
        cut = json.loads(json.dumps(ev))
        parent, key, value = at(cut, where[:-1]), where[-1], at(cut, where)
        del parent[key]
        yield cut
        if isinstance(value, str) and value:
            for less in (value[:len(value) // 2], value[len(value) // 2:], ""):
                cut = json.loads(json.dumps(ev))
                at(cut, where[:-1])[key] = less
                yield cut


def shrink(exe: Path, case: tuple, stem: str, ev: dict, env: dict, calls: list, base: dict, tries: int = 150) -> tuple:
    """ev and env made as small as they stay a disagreement (greedy, at most `tries` runs)."""
    better = True
    while better and tries > 0:
        better = False
        for name in [k for k in env if k not in base or env[k] != base[k]]:
            tries -= 1
            back = {k: v for k, v in env.items() if k != name} | ({name: base[name]} if name in base else {})
            if alone(exe, case, stem, ev, back, calls):
                env, better = back, True
                break
        for cut in ([] if better else smaller(ev)):
            tries -= 1
            if tries <= 0:
                break
            if alone(exe, case, stem, cut, env, calls):
                ev, better = cut, True
                break
    return ev, env


def shown(v) -> str:
    """JSON with long strings told by their length (a megabyte would bury the line)."""
    def short(x):
        if isinstance(x, str) and len(x) > 120:
            return f"<{len(x)} chars, {len(x.encode('utf-8', 'surrogatepass'))} bytes: {x[:20]!r}...{x[-12:]!r}>"
        if isinstance(x, list):
            return [short(y) for y in x]
        return {k: short(y) for k, y in x.items()} if isinstance(x, dict) else x
    return json.dumps(short(v), ensure_ascii=True)


def fuzz_case(exe: Path, name: str, case: tuple, want: int, rng, said: list) -> tuple:
    """want changed events for one case, each run before the case's own event it was drawn at (so a hook that
    answers once per session or command still has its answer to give). Returns (events run, first disagreement)."""
    stem = name.split()[0]
    tops, py_steps, cc_steps = fresh(case)
    top = tops[0]
    evs = [j for j, s in enumerate(py_steps) if not callable(s)]
    corpus = pools(top, [s for j in evs for s in strings(py_steps[j])])
    names = env_names(case[0])
    counts = [0] * len(py_steps)
    for j in rng.choices(evs, k=want) if evs else []:
        counts[j] += 1
    calls, ran, last = [], 0, None
    try:
        for j, step in enumerate(py_steps):
            if callable(step):
                step(), cc_steps[j]()
                calls.append(j)
                continue
            for fuzzed in [True] * counts[j] + [False]:     # then the case's own event: a run of events still ends
                if not fuzzed:
                    ev, env = step, case[4]
                elif last and rng.random() < 0.2:          # the same changed event again: runs of one event count
                    ev, env = last
                elif stem in FUZZERS and rng.random() < 0.5:
                    ev, env = FUZZERS[stem](rng, top), odd_env(rng, top, names, case[4])
                else:
                    base = step if rng.random() < 0.75 else py_steps[rng.choice(evs)]
                    ev, env = changed(base, rng, top, corpus), odd_env(rng, top, names, case[4])
                py, why = one_event(exe, case, stem, ev, env, tops)
                last = (ev, env) if fuzzed else last
                ran += fuzzed
                said[0 if py else 1] += fuzzed or (stem in RUN_OF and ran > 0)
                if why:
                    return ran, (ev, env, list(calls), why)
    finally:
        drop(*tops)
    return ran, None


def fuzz(exe: Path, only: list | None, n: int, seed: str) -> int:
    """Each hook's N changed events, shared by its cases. A hook that has not both answered and kept silent gets up
    to 4 more rounds (new draws); then it fails as vacuous, unless ONE_OUTCOME names it."""
    import random
    cases = {k: v for k, v in all_cases().items() if (not only or k.split()[0] in only) and (LOADOUT / v[0]).is_file()}
    stems: dict = {}
    for name in cases:
        stems.setdefault(name.split()[0], []).append(name)
    bad, seen, total = [], {}, 0
    for stem, names in stems.items():
        said, want = seen.setdefault(stem, [0, 0]), -(-n // len(names))
        for round_ in range(5):
            if round_ and (all(said) or stem in ONE_OUTCOME):
                break
            for name in names:
                case = cases[name]
                rng = random.Random(f"{seed}:{name}" + (f":{round_}" if round_ else ""))
                ran, first = fuzz_case(exe, name, case, want, rng, said)
                total += ran
                label = name + (f" (round {round_ + 1})" if round_ else "")
                if first:
                    ev, env, before, why = first
                    if alone(exe, case, stem, ev, env, before):
                        ev, env = shrink(exe, case, stem, ev, env, before, case[4])
                        why = alone(exe, case, stem, ev, env, before) or why
                        where = "alone in fresh repos"
                    else:
                        where = f"after the events before it ({ran} fuzzed, with the case's own): not alone"
                    extra = {k: v for k, v in env.items() if case[4].get(k) != v}
                    bad.append(f"{label}: {where}{', after case steps ' + str(before) if before else ''}"
                               f"{', env ' + json.dumps(extra) if extra else ''}\n    event: {shown(ev)}\n    {why}")
                print(f"{'BAD' if first else 'ok '} {label:38} {ran:3} fuzzed events, {1 if first else 0} mismatches")
    for stem, (spoke, quiet) in sorted(seen.items()):
        if not (spoke and quiet) and stem not in ONE_OUTCOME:
            bad.append(f"{stem}: vacuous fuzz: {spoke} answered, {quiet} silent (needs both, or a line in ONE_OUTCOME)")
    print(f"\n{total} fuzzed events, seed {seed}. Per hook, answered/silent: " + ", ".join(
        f"{s} {a}/{q}{' (one outcome: ' + ONE_OUTCOME[s] + ')' if s in ONE_OUTCOME else ''}"
        f"{' (answers counted at the end of runs: ' + RUN_OF[s] + ')' if s in RUN_OF else ''}"
        for s, (a, q) in sorted(seen.items())))
    print("\n".join(["", "MISMATCHES:", *bad]) if bad else "FUZZ OK")
    return 1 if bad else 0


def drop(*tops: Path) -> None:
    for top in tops:
        for d in (top, temp(top), home(top), top.parent / (top.name + "-home2")):
            shutil.rmtree(d, ignore_errors=True)


def unmatched(only: list | None) -> list:
    """The names in --only that no case here runs ("(no case at all)" when --only is not given and there is none)."""
    here = {name.split()[0] for name, case in all_cases().items() if (LOADOUT / case[0]).is_file()}
    return [stem for stem in only if stem not in here] if only is not None else [] if here else ["(no case at all)"]


# hooks whose reply() keeps no state: every event their own selftest gives them is given to the port too, as the repo
# stands at that moment. So a rule added to the Python file with its selftest case fails here until the port has it.
STATELESS = ("mainpush_refuse", "secrets_write", "bigwrite_cap")


def own_cases(exe: Path, stem: str, script: str) -> list:
    """The mismatches over the events of the Python script's own selftest."""
    import contextlib
    import importlib.util
    import io
    spec = importlib.util.spec_from_file_location(stem, LOADOUT / script)
    hook = importlib.util.module_from_spec(spec)
    held = list(sys.path)
    spec.loader.exec_module(hook)
    reply, bad, count = hook.reply, [], [0]

    def both(ev: dict):
        said = reply(ev)
        env = {**os.environ, "PYTHONUTF8": "1"}
        native = subprocess.run([str(exe), stem], input=json.dumps(ev).encode(), capture_output=True, env=env).stdout.decode("utf-8", "replace")
        count[0] += 1
        if (said or None) != as_json(native):
            bad.append(f"{stem} (its own selftest): {json.dumps(ev)[:140]}\n    python: {json.dumps(said)[:200]}\n    native: {native[:200]}")
        return said

    hook.reply = both
    with contextlib.redirect_stdout(io.StringIO()):
        failed = hook.selftest()
    sys.path[:] = held
    bad += [f"{stem}: its Python selftest failed"] * bool(failed) + [f"{stem}: its selftest gave no events"] * (not count[0])
    print(f"{'ok ' if not bad else 'BAD'} {stem + ' (its own selftest)':24} {count[0]:3} events, {len(bad)} mismatches")
    return bad


def main() -> int:
    sys.stdout.reconfigure(errors="backslashreplace")      # a mismatch in Arabic digits ended Windows' run in a traceback
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
    if unmatched(only):                                       # nothing compared is not PARITY OK (2026-12-24)
        print("PARITY FAILED: no parity case for " + ", ".join(unmatched(only)))
        return 1
    exe = Path(sys.argv[sys.argv.index("--exe") + 1]) if "--exe" in sys.argv else build()
    if "--fuzz" in sys.argv:
        at = sys.argv.index("--fuzz") + 1
        n = int(sys.argv[at]) if at < len(sys.argv) and sys.argv[at].isdigit() else 40
        seed = sys.argv[sys.argv.index("--seed") + 1] if "--seed" in sys.argv else "1"
        return fuzz(exe, only, n, seed)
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
        drop(py_top, cc_top)
    for stem in STATELESS:
        if (not only or stem in only) and (LOADOUT / cases[stem][0]).is_file():
            bad += own_cases(exe.resolve(), stem, cases[stem][0])
    bad += [f"{s}: ported with no parity case" for s in sorted(set(listed) - {n.split()[0] for n in cases})]
    n = max(total["events"], 1)
    print(f"\n{total['events']} events. Mean per event: python {1000 * total['python'] / n:.1f} ms, "
          f"native {1000 * total['native'] / n:.1f} ms")
    print("\n".join(["", "MISMATCHES:", *bad]) if bad else "PARITY OK")
    if "--exe" not in sys.argv:                              # the program built here goes with the run: a selftest leaves nothing
        shutil.rmtree(exe.parent, ignore_errors=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
