"""attach_rows.py: attachment kinds in main transcripts, 14 days: count, characters, a short sample of the bulky ones; and root Grep/Glob outcomes.
usage: python -B attach_rows.py > ../evidence/attach_rows.txt"""
import collections, glob, json, os, time

CUT = time.time() - 14 * 86400
kinds = collections.defaultdict(lambda: [0, 0, ""])
root = collections.Counter()
pending = {}
for path in glob.glob(os.path.expanduser("~/.claude/projects/*/*.jsonl")):
    if os.path.getmtime(path) < CUT or "Temp" in path:
        continue
    for line in open(path, encoding="utf-8", errors="replace"):
        if '"attachment"' not in line and '"Grep"' not in line and '"Glob"' not in line and "tool_result" not in line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        a = r.get("attachment")
        if isinstance(a, dict):
            k = kinds[a.get("type", "?")]
            s = json.dumps(a)
            k[0] += 1
            k[1] += len(s)
            if not k[2]:
                k[2] = s[:500]
        m = r.get("message")
        if not isinstance(m, dict) or not isinstance(m.get("content"), list):
            continue
        for b in m["content"]:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "tool_use" and b.get("name") in ("Grep", "Glob"):
                i = b.get("input") or {}
                scoped = bool(i.get("path")) or "/" in str(i.get("pattern", "")) and b["name"] == "Glob"
                at_root = str(r.get("cwd", "")).replace("\\", "/").rstrip("/").lower() == "c:/autotrade"
                pending[b["id"]] = (b["name"], "scoped" if scoped else "unscoped", "root" if at_root else "elsewhere")
            if b.get("type") == "tool_result" and b.get("tool_use_id") in pending:
                text = json.dumps(b.get("content"))
                root[pending.pop(b["tool_use_id"]) + ("timeout" if "timed out" in text else "ok",)] += 1
for t, (n, c, s) in sorted(kinds.items(), key=lambda x: -x[1][1]):
    print(f"{c:>12,} chars {n:>6} rows {t}")
print()
for t, (n, c, s) in sorted(kinds.items(), key=lambda x: -x[1][1])[:10]:
    print("---", t, "\n", s)
print()
for k, v in sorted(root.items()):
    print(k, v)
