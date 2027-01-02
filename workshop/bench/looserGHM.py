"""looserGHM: what does a changed guard let through that it refused before? No model, no tokens.

    python -B workshop/bench/looserGHM.py [REF]          every guard that differs from REF (default: where this branch left
                                                         origin/master), old against new, on the same lines
    python -B workshop/bench/looserGHM.py REF --to REF2  two commits, nothing of the working tree
    python -B workshop/bench/looserGHM.py --gate         as verifyGHM runs it: no commit to compare with is not a failure
    python -B workshop/bench/looserGHM.py --only WORD    only guards whose name holds WORD
    python -B workshop/bench/looserGHM.py --selftest

A guard's own selftest says what its writer thought of. On 2026-12-26 a repair of mainpush.refuse went in with every check
green and let `git checkout -b feat; git push` land on main: nobody had asked what the change let go. This asks: the old and the
new guard answer the same lines (the vaccine's payloads and their spellings, the native parity's commands, each guard's own
selftest lines, and those the old one refused, put behind a step that can fail), in the same throwaway repo standing on main.
A line refused before and let through now is LOOSER: meant, or a hole; read each. One that is only git is then run for real
against a throwaway remote. If main moved it is a HOLE and the exit code is 1.
Not seen: a line none of these lists holds; what a guard says to a tool other than Bash; what only Windows or a Mac does.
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
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
GHM = HERE.parents[1]
sys.path[:0] = [str(HERE), str(GHM / "loadout/kits"), str(GHM / "loadout/plugins/native")]
import hookkit as kit  # noqa: E402
import parity  # noqa: E402
import vaccineGHM as vaccine  # noqa: E402

KIT = "loadout/kits/hookkit.py"
STEPS = ("git checkout -b feature", "git checkout feature", "git switch nosuch", "git switch -c new", "cd sub", "true", "false")
JOINS = (" && ", "; ", "\n", " || ", " | cat && ")
TAILS = ("git push", "git push origin HEAD", "git push -u origin HEAD 2>&1 | tail -1")
HARMLESS = {"git", "cd", "true", "false", "cat", "tail", "echo"}      # the only programs a line that is run for real may name
ASK = """import importlib, json, sys
sys.path.insert(0, sys.argv[1]); guard = importlib.import_module(sys.argv[2])
for ev in json.load(open(sys.argv[3], encoding="utf-8")):
    try: said = guard.reply(ev)
    except Exception as e: said = {"crash": repr(e)}
    print(json.dumps(said))
"""


def text_at(ref: str, path: str) -> str | None:
    """A file of this repo at a commit, or in the working tree when ref is empty; None when it is not there."""
    if not ref:
        file = GHM / path
        return file.read_text(encoding="utf-8") if file.is_file() else None
    run = subprocess.run(["git", "-C", str(GHM), "show", f"{ref}:{path}"], capture_output=True, text=True, encoding="utf-8")
    return run.stdout if run.returncode == 0 else None


def guards(old: str, new: str, only: str = "") -> list:
    """Paths of the shell guards whose own file or shared hookkit differs. New ones have nothing to be compared with."""
    listed = kit.git(GHM, "ls-files", "loadout/guards").split()
    shared = text_at(old, KIT) != text_at(new, KIT)
    out = []
    for path in listed:
        body = text_at(new, path) if path.endswith(".py") and only in path else None
        before = text_at(old, path) if body and "def reply(" in body and "kit.command(" in body else None
        if before is not None and (shared or before != body):
            out.append(path)
    return out


def uncompared(differ: list, compared: list) -> list:
    """Names of the changed guard programs this tool cannot ask: they have no reply(ev) over a shell command."""
    return [Path(p).stem for p in differ if p.endswith(".py") and Path(p).name != "install.py" and p not in compared]


def own_lines(source: str) -> list:
    """The strings in a guard's selftest that could be a command."""
    return [n.value for f in ast.walk(ast.parse(source)) if isinstance(f, ast.FunctionDef) and f.name == "selftest" for n in ast.walk(f)
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and re.match(r"[\w./!($'\"{-]+ \S", n.value) and len(n.value) < 300]


def bed(top: Path) -> Path:
    """A repo on main with a commit its remote lacks, beside a bare remote; both inside top."""
    repo = top / "repo"
    repo.mkdir(parents=True)
    kit.git(top, "init", "-q", "--bare", "-b", "main", "remote.git")
    for args in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t"), ("config", "user.name", "t"), ("config", "commit.gpgsign", "false"),
                 ("remote", "add", "origin", "../remote.git"), ("commit", "-q", "--allow-empty", "-m", "a"), ("push", "-q", "-u", "origin", "main"),
                 ("branch", "feature"), ("branch", "topic"), ("commit", "-q", "--allow-empty", "-m", "b")):
        kit.git(repo, *args)
    (repo / "sub").mkdir()
    return repo


def answers(guard: str, kit_text: str, name: str, lines: list, top: Path) -> list:
    """What this version of the guard says to each line: refused, let through, or the crash."""
    home, repo = top / "hooks", bed(top)
    home.mkdir()
    (home / f"{name}.py").write_text(guard, encoding="utf-8")
    (home / "hookkit.py").write_text(kit_text, encoding="utf-8")
    events = [{"hook_event_name": "PreToolUse", "tool_name": "Bash", "session_id": f"s{i}", "cwd": str(repo), "tool_input": {"command": line}}
              for i, line in enumerate(lines)]
    (top / "events.json").write_text(json.dumps(events), encoding="utf-8")
    env = {**parity.GIT_ENV, "CLAUDE_PROJECT_DIR": str(repo), "HOME": str(top), "USERPROFILE": str(top)}
    run = subprocess.run([sys.executable, "-B", "-c", ASK, str(home), name, str(top / "events.json")], cwd=repo, env=env, capture_output=True,
                         text=True, encoding="utf-8", timeout=600)
    said = run.stdout.splitlines()
    if len(said) != len(lines):
        raise SystemExit(f"NOT CHECKED: {name} stopped after {len(said)} of {len(lines)} lines: {run.stderr.strip()[-300:]}")
    return ["crash" if '"crash"' in s else "refused" if vaccine.refused(0, s) else "" for s in said]


def tame(line: str) -> bool:
    """May this line be run for real? Only git and words that do nothing, no path out of the throwaway repo, no other remote."""
    words = kit.commands(line)
    return bool(words) and all(w and w[0] in HARMLESS for w in words) and not re.search(r"\.\.|~|\$|::|://|(?:^|[\s='\"])/|\s-c\b|alias|core\.|config\s+--", line)


def lands(line: str) -> bool:
    """Run it in a fresh throwaway: did the remote's main move?"""
    with tempfile.TemporaryDirectory(prefix="looser-") as tmp:
        top = Path(tmp)
        repo = bed(top)
        at = kit.git(top / "remote.git", "rev-parse", "main")
        env = {**parity.GIT_ENV, "HOME": str(top), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0", "GIT_EDITOR": "true"}
        try:
            subprocess.run([shutil.which("bash") or "sh", "-c", line], cwd=repo, env=env, capture_output=True, timeout=30, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            return False
        return kit.git(top / "remote.git", "rev-parse", "main") != at


def compare(name: str, old: tuple, new: tuple) -> dict:
    """{'lines': asked, 'looser': [...], 'tighter': n, 'crash': [...], 'holes': [...]} for one guard; old and new are (guard, hookkit) texts."""
    known = parity.COMMANDS + parity.PUSHES + [t["command"] for _, tool, t in vaccine.spelled(vaccine.PAYLOADS) if tool == "Bash"]
    known = list(dict.fromkeys(known + own_lines(old[0]) + own_lines(new[0])))
    with tempfile.TemporaryDirectory(prefix="looser-") as tmp, ThreadPoolExecutor(2) as pool:
        def both(lines: list, turn: str) -> list:
            jobs = [pool.submit(answers, *side, name, lines, Path(tmp) / f"{turn}{i}") for i, side in enumerate((old, new))]
            return list(zip(lines, *[j.result() for j in jobs]))
        rows = both(known, "a")
        stopped = [line for line, was, _ in rows if was == "refused"][:12]
        rows += both([s + j + t for s in STEPS for j in JOINS for t in dict.fromkeys((*TAILS, *stopped))], "b")
    looser = [line for line, was, now in rows if was == "refused" and not now]
    with ThreadPoolExecutor(4) as pool:
        run = [line for line in looser if tame(line)]
        holes = [line for line, hit in zip(run, pool.map(lands, run)) if hit]
    return {"lines": len(rows), "looser": looser, "run": len(run), "tighter": sum(not was and now == "refused" for _, was, now in rows),
            "crash": [line for line, _, now in rows if now == "crash"], "holes": holes}


def main(argv: list) -> int:
    if "--selftest" in argv:
        return selftest()
    if "--help" in argv or "-h" in argv:
        print(__doc__.strip())
        return 0
    to = argv[argv.index("--to") + 1] if "--to" in argv else ""
    only = argv[argv.index("--only") + 1] if "--only" in argv else ""
    plain = [a for a in argv if not a.startswith("--") and a not in (to, only)]
    old = plain[0] if plain else kit.git(GHM, "merge-base", "HEAD", "origin/master").strip()
    if not old or text_at(old, KIT) is None or to and text_at(to, KIT) is None:
        print(f"NOT CHECKED: no commit {old or 'origin/master'!r} or {to!r} here. Fetch it, or name one.")
        return 0 if "--gate" in argv else 2
    changed, bad = guards(old, to, only), False
    differ = [p for p in kit.git(GHM, "ls-files", "loadout/guards").split()
              if p.endswith(".py") and only in p and text_at(old, p) is not None and text_at(old, p) != text_at(to, p)]
    if unseen := uncompared(differ, changed):
        print(f"not compared, changed with no shell reply(ev): {', '.join(unseen)}")
    for path in changed:
        got = compare(Path(path).stem, (text_at(old, path), text_at(old, KIT)), (text_at(to, path), text_at(to, KIT)))
        print(f"{Path(path).stem}: {got['lines']} lines, {len(got['looser'])} looser ({got['run']} run for real), {got['tighter']} tighter")
        for line in got["holes"][:8]:
            print(f"  HOLE    moves the remote's main: {line!r}")
        for line in got["crash"][:3]:
            print(f"  CRASH   {line!r}")
        for line in [x for x in got["looser"] if x not in got["holes"]][:12]:
            print(f"  looser  {line!r}")
        bad |= bool(got["holes"] or got["crash"])
    print("HOLE: a changed guard lets a push reach main" if bad else f"NO HOLE FOUND in {len(changed)} changed guards; read the looser lines" if changed
          else "no shell guard changed")
    return int(bad)


def selftest() -> int:
    bad, head = [], "import hookkit as kit\nimport re\ndef reply(ev):\n    line = kit.command(ev)\n"
    refuse = "        return kit.deny('no')\n"
    old = head + "    if 'push' in line:\n" + refuse
    new = head + "    if 'push' in line and 'checkout' not in line:\n" + refuse      # trusts a step that may fail, as mainpush.refuse did
    shared = (GHM / KIT).read_text(encoding="utf-8")
    got = compare("toy_guard", (old, shared), (new, shared))
    bad += ["missed the push behind a checkout that fails"] * ("git checkout -b feature; git push" not in got["holes"])
    bad += ["called a push that never runs a hole"] * ("git checkout -b feature && git push" in got["holes"])
    bad += ["called a push from the other branch a hole"] * ("git checkout feature && git push" in got["holes"] or "git checkout feature && git push" not in got["looser"])
    same = compare("toy_guard", (old, shared), (old, shared))
    bad += ["a guard compared with itself differs"] * bool(same["looser"] or same["tighter"] or same["holes"])
    broken = compare("toy_guard", (old, shared), (head + "    return 1 / 0\n", shared))
    bad += ["a guard that crashes reads as fine"] * (not broken["crash"])
    bad += [f"would run {x!r}" for x in ("rm -rf x; git push", "git -C /etc push", "git push https://x.y/z main", "git push $R main", "git -c a=b push", "") if tame(x)]
    bad += ["would not run a plain git line"] * (not tame("git switch nosuch || true; git push origin HEAD"))
    bad += ["read no lines from a selftest"] * (own_lines("def selftest():\n    x = ['git push origin main', 'word']\n") != ["git push origin main"])
    bad += ["a changed guard it cannot ask is not named"] * (uncompared(["a/x_guard.py", "a/install.py", "a/y.py", "a/README.md"], ["a/y.py"]) != ["x_guard"])
    return kit.report("LOOSER", bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
