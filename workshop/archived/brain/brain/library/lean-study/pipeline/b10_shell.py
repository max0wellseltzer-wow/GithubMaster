"""b10_shell.py: what a Bash call costs in wall time on this PC: shell start variants, which profile file is slow, and the fastest real tool calls (the overhead floor)."""
import json, os, re, statistics as st, subprocess, time
from datetime import datetime
from pathlib import Path
H = Path.home()
B = r"C:\Program Files\Git\bin\bash.exe"
def ms(args, n=5, env=None):
    v = []
    for _ in range(n):
        t = time.perf_counter()
        subprocess.run([B] + args, capture_output=True, timeout=120, env=env or dict(os.environ))
        v.append((time.perf_counter() - t) * 1000)
    return int(st.median(v)), int(min(v))
print("A. SHELL START, ms (median, min of 5)")
for name, args in (("no profile, no rc", ["--noprofile", "--norc", "-c", "true"]), ("-c true", ["-c", "true"]), ("-lc true (login)", ["-lc", "true"]), ("-lc with PS1 block off", ["-lc", "true"])):
    env = dict(os.environ)
    env.pop("WINELOADERNOEXEC", None)
    if "off" in name:
        env["WINELOADERNOEXEC"] = "1"
    print(f"  {name:26}", ms(args, 5, env))
print("B. PROFILE PIECES, ms to source each alone (median of 3)")
files = ["/etc/profile.d/" + f.name for f in Path(r"C:\Program Files\Git\etc\profile.d").glob("*.sh")] + ["~/.bash_profile", "~/.bashrc", "~/.profile"]
for f in files:
    p = os.path.expanduser(f) if f.startswith("~") else None
    if p and not os.path.exists(p):
        continue
    print(f"  {f:34}", ms(["--noprofile", "--norc", "-c", f". {f} >/dev/null 2>&1; true"], 3)[0])
print("C. SNAPSHOT: what Claude Code sources")
snaps = sorted((H / ".claude/shell-snapshots").glob("*"), key=lambda p: -p.stat().st_mtime)
if snaps:
    print("  newest", snaps[0].name[:40], snaps[0].stat().st_size, "bytes; lines", sum(1 for _ in open(snaps[0], encoding="utf-8", errors="replace")))
    print("  source it, ms:", ms(["--noprofile", "--norc", "-c", f". '{str(snaps[0]).replace(chr(92), '/')}' >/dev/null 2>&1; true"], 3))
print("D. REAL OVERHEAD FLOOR: seconds from tool_use to tool_result, 10th and 50th percentile, last 12 hours, main sessions")
TS = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
since = time.time() - 12 * 3600
gaps = {}
for f in (H / ".claude/projects").rglob("*.jsonl"):
    if f.stat().st_mtime < since or "subagents" in str(f):
        continue
    calls = {}
    with f.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if "tool_use" not in line and "tool_result" not in line:
                continue
            try:
                row = json.loads(line)
                t = TS(row.get("timestamp", ""))
            except (ValueError, TypeError):
                continue
            if t < since:
                continue
            for b in (row.get("message") or {}).get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    calls[b.get("id")] = (b.get("name"), t)
                elif isinstance(b, dict) and b.get("type") == "tool_result" and b.get("tool_use_id") in calls:
                    n, t0 = calls.pop(b["tool_use_id"])
                    gaps.setdefault(n, []).append(t - t0)
for n, v in sorted(gaps.items(), key=lambda kv: -len(kv[1]))[:6]:
    v.sort()
    print(f"  {n:10} n {len(v):5}  p10 {v[len(v)//10]:5.1f}s  p50 {v[len(v)//2]:5.1f}s")
print("E. DOC LINES on the shell")
doc = Path(os.environ["DOCS2"])
for line in doc.read_text(encoding="utf-8").splitlines():
    if re.search(r"NO_LOGIN|SHELL_PREFIX|CLAUDE_CODE_SHELL\b|CLAUDE_ENV_FILE|login shell|shell snapshot|CLAUDE_CODE_GIT_BASH_PATH|CLAUDE_BASH", line):
        print("  ", line[:240])
