"""innocents.py: how often does a guard stop work that was fine? Past commits replayed as edits, past every guard.

An edit that landed on master and stayed is innocent until somebody says otherwise. Each hunk of a small past commit becomes
the Edit (or, for a new file, the Write) that would have made it, on the file as it stood before, with the commit's subject as
the person's prompt. Every guard and check that listens before an edit is installed alone and shown the same sample.

    python -B innocents.py [N]           N edits (default 150): how many each guard stopped, worst first
    python -B innocents.py --show WORD   what the guards whose name holds WORD said, to judge by eye
    python -B innocents.py --selftest

A stop is not always wrong: a commit may have been a mistake, or the person had said yes. So read a high count, do not obey it.
Only the edited file is there, not the repo around it, so a guard that reads the neighbours is judged too kindly or too harshly.
"""
from __future__ import annotations

import os
import random
import re
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import tank
from tank import ROOT

HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@.*$", re.M)
CODE = (".py", ".js", ".ts", ".sh", ".md", ".json", ".toml", ".yml", ".txt", ".html", ".css")


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout


def sample(count: int, seed: int = 1) -> list[dict]:
    """[{subject, path, before, event}] from small commits that are no merge, picked by a fixed seed."""
    commits = [c.split("\t", 1) for c in git("log", "--no-merges", "--format=%H\t%s", "-2500").splitlines()]
    random.Random(seed).shuffle(commits)
    out = []
    for sha, subject in commits:
        names = [n for n in git("show", "--format=", "--name-status", sha).splitlines() if n[:2] in ("M\t", "A\t") and n.endswith(CODE)]
        if not 0 < len(names) < 6:
            continue
        kind, path = random.Random(sha).choice(names).split("\t", 1)
        after, before = git("show", f"{sha}:{path}"), git("show", f"{sha}^:{path}") if kind == "M" else ""
        if kind == "A":
            given = ("Write", {"content": after})
        else:
            hunks = re.split(r"^(?=@@ )", git("diff", "-U3", f"{sha}^", sha, "--", path), flags=re.M)[1:]
            lines = random.Random(sha).choice(hunks).split("\n")[1:] if hunks else []
            old = "\n".join(line[1:] for line in lines if line[:1] in (" ", "-"))
            new = "\n".join(line[1:] for line in lines if line[:1] in (" ", "+"))
            if not old or before.count(old) != 1:
                continue
            given = ("Edit", {"old_string": old, "new_string": new})
        if len(after) > 200_000:
            continue
        out.append({"sha": sha[:9], "subject": subject, "path": path, "before": before, "tool": given[0], "given": given[1]})
        if len(out) == count:
            break
    return out


def judge(piece, edits: list[dict]) -> list[tuple[dict, str, str]] | None:
    """[(edit, what it did, its words)] for the edits this piece stopped; None when it does not listen before an edit."""
    with tank.filled([piece]) as t:
        if t is None or not any(tank.matches(g.get("matcher") or "", "Edit") for g in t.hooks.get("PreToolUse", [])):
            return None
        out = []
        for n, edit in enumerate(edits):
            t.fresh(f"i{n}")
            where = t.repo / edit["path"]
            if edit["tool"] == "Edit":
                t.put(edit["path"], edit["before"])
            t.tell({"hook_event_name": "UserPromptSubmit", "prompt": edit["subject"]})
            for _, did, words in t.tell({"hook_event_name": "PreToolUse", "tool_name": edit["tool"], "tool_input": {"file_path": str(where), **edit["given"]}}):
                if did in ("deny", "ask"):
                    out.append((edit, did, words))
                    break
            if edit["tool"] == "Edit":
                t.git("checkout", "-q", "--", ".")
                t.git("clean", "-fdq", "-e", ".claude")
        return out


def selftest() -> int:
    edits = [{"subject": "add a", "path": "a.py", "before": "", "tool": "Write", "given": {"content": "x = 1\n"}},
             {"subject": "drop the asserts", "path": "tests/test_z.py", "before": "def test_a():\n    assert 1\n    assert 2\n", "tool": "Edit",
              "given": {"old_string": "    assert 1\n    assert 2", "new_string": "    pass"}}]
    cut = next(p for p in tank.pieces(["cut.ask"]) if p.name == "cut.ask")
    got = judge(cut, edits)
    assert [e["path"] for e, _, _ in got] == ["tests/test_z.py"] and got[0][1] == "deny", got
    assert judge(next(p for p in tank.pieces(["claims.deeds"])), edits) is None
    print("INNOCENTS OK")
    return 0


def main(argv: list[str]) -> int:
    if argv == ["--selftest"]:
        return selftest()
    show = argv[argv.index("--show") + 1] if "--show" in argv[:-1] else ""
    edits = sample(next((int(a) for a in argv if a.isdigit()), 150))
    homes = [p for p in tank.pieces([show] if show else []) if show or "guards" in p.parts or "checks" in p.parts or "kits" in p.parts]
    with ThreadPoolExecutor(os.cpu_count() or 2) as pool:
        got = {p.name: r for p, r in zip(homes, pool.map(lambda p: judge(p, edits), homes)) if r is not None}
    print(f"{len(edits)} edits that landed, shown to {len(got)} pieces that listen before an edit")
    for name, stopped in sorted(got.items(), key=lambda kv: -len(kv[1])):
        if stopped:
            did = Counter(d for _, d, _ in stopped)
            print(f"{len(stopped):4} {100 * len(stopped) / len(edits):3.0f}%  {name:24} {', '.join(f'{d} {n}' for d, n in did.items())}")
            for edit, _, words in stopped if show else stopped[:1]:
                print(f"            {edit['sha']} {edit['path'][-60:]}: {' '.join(words.split())[:230]}")
    print(f"{sum(not s for s in got.values())} stopped none of them")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
