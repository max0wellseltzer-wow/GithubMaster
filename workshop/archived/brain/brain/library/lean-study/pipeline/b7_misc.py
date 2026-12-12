"""b7_misc.py: small facts for decisions: read-size distribution, root search success, git grep speed, non-stdlib imports in hooks, whether a repeat read is deduplicated."""
import ast, json, os, re, subprocess, sys, time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
H = Path.home()
TS = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
since = time.time() - 8 * 86400
sizes = defaultdict(list)
root_stat = defaultdict(lambda: [0, 0, 0.0])
ROOTS = {r"c:\autotrade", "c:/autotrade", "/c/autotrade", "."}
for f in (H / ".claude/projects").rglob("*.jsonl"):
    if f.stat().st_mtime < since:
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
            for b in (row.get("message") or {}).get("content") or []:
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "tool_use":
                    calls[b.get("id")] = (b.get("name"), b.get("input") or {}, t)
                elif b.get("type") == "tool_result" and b.get("tool_use_id") in calls:
                    n, inp, t0 = calls.pop(b["tool_use_id"])
                    body = b.get("content")
                    txt = body if isinstance(body, str) else json.dumps(body)
                    sizes[n].append(len(txt) // 4)
                    if n in ("Grep", "Glob"):
                        p = str(inp.get("path") or "").rstrip("\\/").lower()
                        key = n + (" at root" if (p in ROOTS or not p) else " in a folder")
                        s = root_stat[key]
                        s[0] += 1
                        s[1] += 1 if "timed out" in txt else 0
                        s[2] += t - t0
print("A. RESULT SIZES, estimated tokens: count, total M, share of that tool's tokens above each size")
for n in ("Read", "Bash", "Grep", "WebFetch"):
    v = sorted(sizes[n])
    tot = sum(v) or 1
    print(f"  {n:9} n {len(v):6} total {tot/1e6:5.2f}M median {v[len(v)//2]:5}  " + "  ".join(f">{k//1000}k: {sum(x for x in v if x > k)/tot*100:4.0f}% (n {sum(1 for x in v if x > k)})" for k in (2000, 4000, 8000, 15000)))
print("B. SEARCHES: calls, timeouts, mean seconds")
for k, (n, t, s) in sorted(root_stat.items()):
    print(f"  {k:20} n {n:5}  timed out {t:4}  mean {s/max(n,1):5.1f}s")
print("C. git grep across the whole tree, three runs (seconds)")
for _ in range(3):
    t = time.perf_counter()
    p = subprocess.run(["git", "grep", "-l", "--recurse-submodules", "zzqqxxyy_probe_four"], cwd=r"C:\Autotrade", capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    print(f"  {time.perf_counter()-t:6.1f}s  exit {p.returncode}  hits {len(p.stdout.splitlines())}")
print("D. HOOK IMPORTS outside the standard library (all, including lazy)")
S, T = "C:/Autotrade/skill-library", "C:/Autotrade/tools/hooks"
for script in [S + "/escape-proof/scripts/escape_check.py", S + "/token-thrift/usage_hooks.py", S + "/code-types/type_guard.py", T + "/no_test_weakening.py", T + "/rule_gate.py", T + "/judge_bash_guard.py", T + "/after_compact.py", T + "/required_context_pointer.py",
               str(H / ".claude/hooks/compact_warn.py"), str(H / ".claude/hooks/topic_switch.py"), str(H / ".claude/hooks/turn_log.py"), str(H / ".claude/hooks/handoff_watch.py"), "C:/Autotrade/brain/pulse_brief.py", str(H / ".claude/statusline.py")]:
    try:
        tree = ast.parse(open(script, encoding="utf-8").read())
    except Exception as e:
        print(" ", os.path.basename(script), "UNREADABLE", e)
        continue
    mods = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module and not n.level:
            mods.add(n.module.split(".")[0])
    print(" ", os.path.basename(script), sorted(m for m in mods if m not in sys.stdlib_module_names) or "stdlib only")
print("E. turn_log prompt, plain then fast, twice each, same temp transcript with a fresh timestamp")
import tempfile
tmp = tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False)
tmp.write(json.dumps({"type": "user", "message": {"role": "user", "content": "hi"}, "timestamp": datetime.utcnow().isoformat() + "Z"}) + "\n")
tmp.close()
inp = json.dumps({"session_id": "flag2", "transcript_path": tmp.name, "cwd": r"C:\Autotrade", "hook_event_name": "UserPromptSubmit", "prompt": "hi"})
for fl in ([], ["-S", "-B"], [], ["-S", "-B"]):
    p = subprocess.run(["python"] + fl + [str(H / ".claude/hooks/turn_log.py"), "prompt"], input=inp, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    print("  ", fl, p.returncode, repr(p.stdout[:50]))
os.unlink(tmp.name)
