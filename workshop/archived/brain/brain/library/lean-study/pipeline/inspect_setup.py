"""inspect_setup.py: everything that runs per turn: hooks with timeouts, env, top-level settings; mod and status line sizes; which hooks failed in transcripts."""
import json, os, re, sys, time
from collections import Counter
from pathlib import Path
H = Path.home()
for label, p in (("USER", H / ".claude/settings.json"), ("PROJECT", Path(r"C:\Autotrade\.claude\settings.json")), ("LOCAL", Path(r"C:\Autotrade\.claude\settings.local.json"))):
    if not p.exists():
        continue
    d = json.loads(p.read_text(encoding="utf-8"))
    print(f"== {label} keys:", [k for k in d if k not in ("hooks", "permissions", "env", "skillOverrides")])
    print("   scalars:", {k: v for k, v in d.items() if isinstance(v, (str, int, float, bool))})
    print("   env:", {k: (v if len(str(v)) < 40 else str(v)[:40]) for k, v in (d.get("env") or {}).items()})
    for ev, arr in (d.get("hooks") or {}).items():
        for a in arr:
            for h in a.get("hooks", []):
                print(f"   {ev:18} {str(a.get('matcher','')):22} t={h.get('timeout','-')!s:4} {h.get('onFailure','')} {str(h.get('command') or h.get('type'))[:95]}")
print("== MOD")
m = H / ".claude/mods/max-buttons"
for f in sorted(m.rglob("*")):
    if f.is_file() and "node_modules" not in str(f) and f.suffix in (".py", ".ts", ".js", ".json", ".md", ".mjs", ".tsx", ".ps1") and "types" not in str(f):
        print(f"   {f.stat().st_size:8} {f.relative_to(m)}")
print("== STATUS LINE", (H / ".claude/statusline.py").stat().st_size)
print("== hook-related hook files")
for f in sorted((H / ".claude/hooks").glob("*.py")):
    print(f"   {f.stat().st_size:7} {f.name}")
print("== FAILURES seen in transcripts since 10-24: hook timeouts")
since = time.time() - 8 * 86400
c = Counter()
for f in (H / ".claude/projects").rglob("*.jsonl"):
    if f.stat().st_mtime < since:
        continue
    with f.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if "timed out" in line and "hook" in line and len(line) < 4000:
                m2 = re.search(r"hook error: \[(?:python )?\S*?([\w.-]+\.py)", line)
                if m2:
                    c[m2.group(1)] += 1
print("  ", c.most_common(8))
