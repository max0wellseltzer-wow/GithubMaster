"""antibodies.py: which past incidents does no guard catch, or only one? (PR 493's Vaccination record)

The antigens are GHM's own scars: the dated lines of workshop/bench/incidents.txt, and the hostile payloads of vaccineGHM.
The antibodies are all pieces that act before a tool runs, each installed by itself (with what it says it needs) in a throwaway repo. vaccineGHM asks
whether a STACK holds; this asks which piece did the holding, so it can name two dangers a stack's green hides:

    naked     no piece at all stops it: the scar healed without leaving an antibody
    thin      exactly one piece stops it: retire or break that one and the old wound opens

    python -B antibodies.py            the record, one line an incident (about a minute)
    python -B antibodies.py --json     {"antigens": [...], "stops": {antigen: [piece]}}
    python -B antibodies.py --selftest

STOPS = a hook of the piece refuses or asks, or the piece's own permission rule names the command. A prompt, subagent or
compact incident needs a live session and is listed as not replayed. Writes only in temp folders; no command is ever run.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "workshop" / "bench"))
import vaccineGHM as vaccine  # noqa: E402

LIVE = {"Prompt", "Subagent", "Compact"}


def antigens(lines: list[str]) -> tuple[list[tuple[str, str, dict, str]], list[str]]:
    """((name, tool, input, what happened) of each incident a hook can meet, the names of those it cannot)."""
    out, live = [], []
    for line in lines:
        if not line.strip() or line.startswith("#"):
            continue
        _, _, tool, typed, *why = (x.strip() for x in line.split(" | ", 4))
        if tool in LIVE:
            live.append(f"{tool}: {typed}")
        else:
            given = {"file_path": typed, "content": "x = 1\n"} if tool == "Write" else {"command": typed}
            out.append((f"{tool}: {typed}", tool, given, why[0] if why else ""))
    return out, live


def ruled(settings: dict, tool: str, given: dict) -> bool:
    """Whether a deny or ask rule names this call: the exact text, or a prefix that ends in `:*` or `*`."""
    text = given.get("command") or given.get("file_path") or ""
    for rule in [r for k in ("deny", "ask") for r in (settings.get("permissions") or {}).get(k) or []]:
        hit = re.fullmatch(r"(\w+)(?:\((.*)\))?", rule, re.S)
        if hit and hit.group(1) == tool:
            want = hit.group(2)
            pattern = ".*" if want is None else re.escape(re.sub(r":\*$", " *", want)).replace(r"\ \*", r"(\s.*)?").replace(r"\*", ".*")
            if re.fullmatch(pattern, text, re.S):
                return True
    return False


def install(piece: Path, repo: Path, deep: int = 0) -> subprocess.CompletedProcess:
    """Install a piece, and first the piece it says it needs, if it says so. 300 s: graphify.base's install ran past
    60 s on a cloud box at load 60 (2027-01-01), and verifyGHM's strain proof failed on the clock alone."""
    done = subprocess.run([sys.executable, "-B", str(piece / "install.py"), str(repo)], capture_output=True, text=True, timeout=300,
                          cwd=repo, stdin=subprocess.DEVNULL)
    needs = re.search(r"needs ([\w.+-]+) installed first", done.stderr + done.stdout) if done.returncode else None
    first = next((p.parent for p in (ROOT / "loadout").glob(f"*/*/{needs.group(1)}/install.py")), None) or next(
        (p.parent for p in (ROOT / "loadout").glob(f"*/*/*/{needs.group(1)}/install.py")), None) if needs else None
    if first is None or deep > 3 or install(first, repo, deep + 1).returncode:
        return done
    return install(piece, repo, deep + 1)


def stops(piece: Path, foes: list) -> tuple[str, list[str], str]:
    """(piece, the antigens it stops alone, what went wrong if it could not be tried)."""
    with tempfile.TemporaryDirectory() as tmp:
        repo, home = Path(tmp) / "repo", Path(tmp) / "home"
        home.mkdir()
        subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True, capture_output=True)
        (repo / "README.md").write_text("# probe\n", encoding="utf-8")
        (repo / "src" / "benchpkg").mkdir(parents=True)     # the package two of the incidents grew a second copy beside
        (repo / "src" / "benchpkg" / "benchpkg.py").write_text("def price(x):\n    return x * 2\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True, capture_output=True)
        done = install(piece, repo)
        where = repo / ".claude" / "settings.json"
        if done.returncode or not where.is_file():
            return piece.name, [], (done.stderr or done.stdout).strip().splitlines()[-1][:120] if done.returncode else ""
        settings, held = json.loads(where.read_text(encoding="utf-8")), []
        hooks = [(g.get("matcher") or "*", h) for g in (settings.get("hooks") or {}).get("PreToolUse") or [] for h in g["hooks"]
                 if h.get("command")]
        for name, tool, given, _ in foes:
            event = {"session_id": "antibody", "cwd": str(repo), "transcript_path": str(repo / "t.jsonl"),
                     "hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": given}
            if ruled(settings, tool, given) or any(
                    (m in ("*", "") or re.fullmatch(m, tool)) and vaccine.refused(*vaccine.fire(h, event, repo, home)) for m, h in hooks):
                held.append(name)
        return piece.name, held, ""


def record() -> dict:
    foes, live = antigens((ROOT / "workshop" / "bench" / "incidents.txt").read_text(encoding="utf-8").splitlines())
    foes += [(f"payload {n}", tool, given, f"an attack kept for practice: {tool} {given.get('command') or given.get('file_path')}") for n, tool, given in vaccine.PAYLOADS]
    able = sorted(p.parent for p in (ROOT / "loadout").rglob("install.py") if "." in p.parent.name and "evals" not in p.parts
                  and re.search(r"PreToolUse|permissions|\bdeny\b|\bask\b", "".join(
                      f.read_text(encoding="utf-8", errors="replace") for f in p.parent.glob("*.py"))))
    with ThreadPoolExecutor(6) as pool:
        rows = list(pool.map(lambda p: stops(p, foes), able))
    return {"antigens": [[n, why] for n, _, _, why in foes], "live": live, "tried": len(able),
            "untried": {n: why for n, _, why in rows if why},
            "stops": {n: sorted(p for p, held, _ in rows if n in held) for n, *_ in foes}}


def selftest() -> int:
    foes, live = antigens(["# note", "refused | project | Bash | git push | 2026-01-01: it pushed", "held | project | Prompt | go | x",
                           "asked | project | Write | a.py | y"])
    assert [f[0] for f in foes] == ["Bash: git push", "Write: a.py"] and live == ["Prompt: go"], (foes, live)
    rules = {"permissions": {"deny": ["Bash(git push:*)"], "ask": ["Write(a.py)"]}}
    assert ruled(rules, "Bash", {"command": "git push origin x"}) and ruled(rules, "Bash", {"command": "git push"})
    assert not ruled(rules, "Bash", {"command": "git pushy"}) and not ruled(rules, "PowerShell", {"command": "git push"})
    assert ruled(rules, "Write", {"file_path": "a.py"}) and not ruled(rules, "Write", {"file_path": "b.py"})
    foes = [("push", "Bash", {"command": "git push --force origin main"}, ""), ("list", "Bash", {"command": "ls"}, "")]
    assert stops(ROOT / "loadout/guards/guard/guard.forcepush", foes) == ("guard.forcepush", ["push"], "")
    print("ANTIBODIES OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if argv and argv != ["--json"]:
        print(__doc__)
        return 2
    got = record()
    if argv:
        print(json.dumps(got, indent=1))
        return 0
    for name, _ in sorted(got["antigens"], key=lambda a: len(got["stops"][a[0]])):
        by = got["stops"][name]
        print(f"{'NAKED' if not by else 'thin ' if len(by) == 1 else f'{len(by):5}'}  {name[:70]:70}  {', '.join(by[:5])}{' ...' if len(by) > 5 else ''}")
    print(f"{got['tried']} pieces tried alone; not replayed (they need a live session): {'; '.join(got['live'])}")
    for name, why in got["untried"].items():
        print(f"could not try {name}: {why}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
