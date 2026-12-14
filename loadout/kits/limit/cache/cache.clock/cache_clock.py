"""cache.clock: which SessionStart hook prints time or random text (dates, clock times, pids, uuids, temp names).

    python cache_clock.py            runs each allowed SessionStart hook once with stdin {} and prints `hook: kind: match`
    python cache_clock.py --selftest

Card 147, bred from cache.lint (the start differs) x context-audit (what the start holds). A hook that prints a moving
value gives a different start every run, so the cache prefix after it is written again. It reads the repo's
.claude/settings.json and settings.local.json and runs a hook ONLY if it is on the allow list: a read-only command
(echo, printf, date, cat, pwd, uname, hostname, or a read-only git query, with no redirect, `;`, `&` or `$(`) or a
line of .claude/cache-clock.allow that the command contains. Every other hook is listed as skipped and never run.
Also holds hooks(), allowed() and run_hook(), which cache.rerun imports. Read only; 0 tokens at start. Core only: a
regex match is a candidate, not proof. Measured: not measured. Standard library only.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

SAFE = re.compile(r"^\s*(echo|printf|date|cat|pwd|uname|hostname|git (log|status|branch|rev-parse|describe|rev-list))\b")
BANNED = re.compile(r"[<>;&`]|\$\(")
KINDS = (("date", re.compile(r"\b(?:19|20)\d\d-\d\d-\d\d\b")),
         ("time", re.compile(r"\b\d{1,2}:\d\d(?::\d\d)?\b")),
         ("epoch", re.compile(r"\b1[5-9]\d{8}\b")),
         ("pid", re.compile(r"\bpid[ =:]*\d+", re.I)),
         ("uuid", re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I)),
         ("temp", re.compile(r"/tmp/\S+|\btmp[a-z0-9_]{6,}")))


def hooks(top: Path) -> list[str]:
    """Every SessionStart command in the repo's settings files, in file order."""
    found = []
    for name in ("settings.json", "settings.local.json"):
        try:
            data = json.loads((Path(top) / ".claude" / name).read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        for group in (data.get("hooks") or {}).get("SessionStart", []):
            found += [h["command"] for h in group.get("hooks", []) if h.get("type", "command") == "command" and h.get("command")]
    return found


def allowed(cmd: str, top: Path) -> bool:
    try:
        extra = [x.strip() for x in (Path(top) / ".claude" / "cache-clock.allow").read_text(encoding="utf-8").splitlines() if x.strip()]
    except OSError:
        extra = []
    return any(x in cmd for x in extra) or bool(SAFE.match(cmd) and not BANNED.search(cmd))


def run_hook(cmd: str, top: Path) -> str:
    """stdout of one hook run as a new session would (stdin {}, CLAUDE_PROJECT_DIR set); "" on failure or after 20 s."""
    try:
        return subprocess.run(cmd, shell=True, input="{}", capture_output=True, text=True, timeout=20, cwd=top,
                              env={**os.environ, "CLAUDE_PROJECT_DIR": str(top)}).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def matches(text: str) -> list[tuple[str, str]]:
    return [(kind, m.group(0)) for kind, rx in KINDS for m in rx.finditer(text)]


def main(argv: list[str]) -> int:
    top = Path.cwd()
    for cmd in hooks(top):
        if not allowed(cmd, top):
            print(f"skipped (not on the allow list): {cmd[:80]}")
            continue
        for kind, got in matches(run_hook(cmd, top)):
            print(f"{cmd[:60]}: {kind}: {got}")
    return 0


def selftest() -> int:
    top = kit.sandbox()
    (top / ".claude").mkdir()
    stamp, touch, steady = "echo today is 2026-11-30 at 12:34:56", f"echo secret > {top}/side.txt", "echo steady text"
    odd = "echo pid 4242 /tmp/abc.x"
    (top / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": [
        {"hooks": [{"type": "command", "command": c} for c in (stamp, touch, steady, odd)]}]}}))
    bad = ["hooks not read"] * (hooks(top) != [stamp, touch, steady, odd])
    bad += ["writer allowed"] * allowed(touch, top)
    bad += ["safe not allowed"] * (not allowed(stamp, top))
    bad += ["date or time missed"] * ({k for k, _ in matches(run_hook(stamp, top))} != {"date", "time"})
    bad += ["pid or temp missed"] * ({k for k, _ in matches(run_hook(odd, top))} != {"pid", "temp"})
    bad += ["steady flagged"] * bool(matches(run_hook(steady, top)))
    (top / ".claude" / "cache-clock.allow").write_text("my-hook.sh\n")
    bad += ["allow file ignored"] * (not allowed("bash my-hook.sh", top))
    bad += ["side effect ran"] * (top / "side.txt").exists()
    return kit.report("cache.clock", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(main(sys.argv[1:]))
