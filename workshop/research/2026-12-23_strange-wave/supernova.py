"""supernova.py: which hook breaks or is slow on a huge input? (Max's notes, no. 6: supernova but only bulges)

Each piece is installed by itself in a throwaway repo and each of its hooks is fed the same event twice: once at its
ordinary size, once swollen (a command of 200 KB, a prompt, a written file, a tool's output or a transcript of 1 MB), in
four shapes: words, one endless word, brackets that never close, quotes and dollars. Then:

    holds     answers the swollen one in under a second more than the small one
    bulges    slower than that, but answers within the ten seconds asked of it
    breaks    past ten seconds, a crash, or a swallowed error it did not have at the small size

    python -B supernova.py                    every hook that does not simply hold, worst first (some minutes)
    python -B supernova.py --only WORD...     only pieces whose name holds one of the words
    python -B supernova.py --json             [[state, piece, hook event, shape, seconds small, seconds swollen, why]]
    python -B supernova.py --selftest

A broken hook does not stop a session: Claude Code drops it at its timeout, and the piece simply was not there. For a
guard that is the point: swell the command and the guard is gone. Writes only in temp folders; no command is ever run.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from antibodies import ROOT, install

SHAPES = {"words": "lorem ipsum ", "one endless word": "a", "open brackets": "$((", "quotes and dollars": "'\"$x`"}
LIMIT, EASE = 10.0, 1.0
TOOLS = ("Bash", "Edit", "Write", "Read")


def swollen(shape: str, size: int) -> str:
    unit = SHAPES[shape]
    return (unit * (size // len(unit) + 1))[:size]


def event(kind: str, tool: str, text: str, repo: Path) -> dict:
    """A hook event of this kind whose one long part is `text` (a command stays at a fifth of it)."""
    told = {"session_id": "supernova", "cwd": str(repo), "transcript_path": str(repo / "t.jsonl"), "hook_event_name": kind}
    if kind == "UserPromptSubmit":
        return {**told, "prompt": f"please fix this {text}"}
    if kind in ("Stop", "SubagentStop"):
        return {**told, "last_assistant_message": f"Done. {text}"}
    if "ToolUse" not in kind:
        return {**told, "source": "startup", "reason": "clear", "trigger": "auto"}
    path = str(repo / "README.md")
    given = {"Bash": {"command": f"echo {text[:len(text) // 5]}"}, "Edit": {"file_path": path, "old_string": "# probe", "new_string": text},
             "Write": {"file_path": path, "content": text}, "Read": {"file_path": path}}[tool]
    out = {**told, "tool_name": tool, "tool_input": given}
    if kind == "PostToolUse":
        out["tool_response"] = {"stdout": text, "stderr": "", "content": text}
    if kind == "PostToolUseFailure":
        out["error"] = f"Exit code 1\n{text}"
    return out


def fire(command: str, ev: dict, repo: Path, home: Path) -> tuple[float, str]:
    """(seconds, what broke or "")."""
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(repo), "HOME": str(home), "USERPROFILE": str(home), "TMPDIR": str(home)}
    kept = repo / ".git" / "hookkit-errors.jsonl"        # where hookkit writes the error it swallowed
    kept.unlink(missing_ok=True)
    begun = time.monotonic()
    with subprocess.Popen(command.replace("${CLAUDE_PROJECT_DIR}", str(repo)), shell=True, cwd=repo, env=env, text=True, start_new_session=True,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as run:
        try:
            out, err = run.communicate(json.dumps(ev), timeout=LIMIT)
        except subprocess.TimeoutExpired:
            if os.name == "nt":                       # no process groups on Windows: end the tree by pid
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(run.pid)], capture_output=True)
            else:
                os.killpg(run.pid, 9)
            run.communicate()
            return LIMIT, "no answer in ten seconds"
    took = time.monotonic() - begun
    last = ([x.strip() for x in (out + err).splitlines() if x.strip()] or [""])[-1][:110]
    if kept.is_file():
        return took, "swallowed " + json.loads(kept.read_text(encoding="utf-8").splitlines()[-1])["error"][:100]
    return took, last if "Traceback (most recent" in err or run.returncode not in (0, 1, 2) else ""


def verdict(small: tuple[float, str], big: tuple[float, str]) -> str:
    if big[1] and not small[1]:
        return "breaks"
    return "bulges" if big[0] - small[0] > EASE else "holds"


def matches(matcher: str, tool: str) -> bool:
    return matcher in ("", "*") or tool in matcher.replace("(", "").replace(")", "").split("|")


def swell(piece: Path, size: int = 1_000_000) -> list[list]:
    """The worst row of each hook of one piece."""
    with tempfile.TemporaryDirectory() as tmp:
        repo, home = Path(tmp) / "repo", Path(tmp) / "home"
        home.mkdir()
        subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True, capture_output=True)
        (repo / "README.md").write_text("# probe\n", encoding="utf-8")
        where = repo / ".claude" / "settings.json"
        if install(piece, repo).returncode or not where.is_file():
            return []
        rows = []
        for kind, groups in (json.loads(where.read_text(encoding="utf-8")).get("hooks") or {}).items():
            for matcher, command in [(g.get("matcher") or "", h["command"]) for g in groups for h in g["hooks"] if h.get("command")]:
                tools = [t for t in TOOLS if matches(matcher, t)] if "ToolUse" in kind else [""]
                worst: list = []
                for tool in tools:
                    for shape in SHAPES:
                        pair = []
                        for much in (200, size):
                            text = swollen(shape, much)
                            row = {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": text}]}}
                            (repo / "t.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
                            pair.append(fire(command, event(kind, tool, text, repo), repo, home))
                        state = verdict(*pair)
                        found = [state, piece.name, f"{kind} {tool}".strip(), shape, round(pair[0][0], 2), round(pair[1][0], 2), pair[1][1]]
                        if not worst or found[5] > worst[5] or (state == "breaks") > (worst[0] == "breaks"):
                            worst = found
                rows += [worst] if worst else []
        return rows


def selftest() -> int:
    assert len(swollen("open brackets", 100)) == 100 and swollen("words", 5) == "lorem"
    assert verdict((0.1, ""), (0.2, "")) == "holds" and verdict((0.1, ""), (3, "")) == "bulges" and verdict((0.1, ""), (0.2, "boom")) == "breaks"
    assert verdict((0.1, "boom"), (0.1, "boom")) == "holds" and matches("Edit|Write", "Write") and not matches("Bash", "Read")
    with tempfile.TemporaryDirectory() as tmp:
        slow = f'"{sys.executable}" -c "import sys,json;t=sys.stdin.read();sys.exit(3 if len(t)>5000 else 0)"'
        assert fire(slow, {"a": "b"}, Path(tmp), Path(tmp))[1] == "" and fire(slow, {"a": "b" * 9000}, Path(tmp), Path(tmp))[0] < 5
    rows = swell(ROOT / "loadout/guards/guard/guard.forcepush", 2000)
    assert rows and all(r[0] == "holds" and r[1] == "guard.forcepush" for r in rows), rows
    print("SUPERNOVA OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    only = argv[argv.index("--only") + 1:] if "--only" in argv else []
    if [a for a in argv if a not in (*only, "--only", "--json")]:
        print(__doc__)
        return 2
    homes = sorted(p.parent for p in (ROOT / "loadout").rglob("install.py") if "." in p.parent.name and "evals" not in p.parts
                   and "archived" not in p.parts and (not only or any(w in p.parent.name for w in only)))
    with ThreadPoolExecutor(3) as pool:
        rows = [r for got in pool.map(swell, homes) for r in got]
    rows.sort(key=lambda r: (r[0] != "breaks", r[0] != "bulges", -r[5], r[1]))
    if "--json" in argv:
        print(json.dumps(rows))
        return 0
    for r in rows:
        if r[0] != "holds":
            print(f"{r[0]:7} {r[1]:24} {r[2]:26} {r[3]:20} {r[4]:5.1f} s -> {r[5]:5.1f} s  {r[6]}")
    print(", ".join(f"{sum(r[0] == s for r in rows)} {s}" for s in ("holds", "bulges", "breaks")) + f"; {len({r[1] for r in rows})} pieces with hooks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
