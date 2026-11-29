"""Tool output per tool. Usage: bill.py [DAYS] [DIR] | bill.py selftest"""
import collections as C, json, pathlib, sys, tempfile, time
def bill(files):
    names, chars, calls = {}, C.Counter(), C.Counter()
    for p in files:
        with p.open(encoding="utf8", errors="replace") as f:
            for line in f:
                if '"tool_' not in line:
                    continue
                try:
                    c = (json.loads(line).get("message") or {}).get("content")
                except ValueError:
                    continue
                for b in c if isinstance(c, list) else []:
                    if not isinstance(b, dict):
                        continue
                    if b.get("type") == "tool_use":
                        names[b.get("id")] = b.get("name")
                        calls[b.get("name")] += 1
                    elif b.get("type") == "tool_result":
                        chars[names.get(b.get("tool_use_id"), "?")] += len(json.dumps(b.get("content", "")))
    return chars, calls
a = sys.argv[1:]
if a == ["selftest"]:
    p = pathlib.Path(tempfile.mkdtemp()) / "t.jsonl"
    p.write_text(json.dumps(dict(message=dict(content=[dict(type="tool_use", id="1", name="Read")]))) + "\n" + json.dumps(dict(message=dict(content=[dict(type="tool_result", tool_use_id="1", content="abcd")]))) + "\n")
    ch, ca = bill([p])
    assert ca["Read"] == 1 and ch["Read"] == 6
    print("selftest passed")
else:
    days = float(a[0]) if a else 7
    root = pathlib.Path(a[1]) if len(a) > 1 else pathlib.Path.home() / ".claude/projects"
    fs = [p for p in root.glob("*/*.jsonl") if time.time() - p.stat().st_mtime < days * 86400]
    ch, ca = bill(fs)
    print(len(fs), "transcripts,", days, "days; rough tokens returned to the model, before caching")
    for k, v in ch.most_common(12):
        print(f"{v // 4:12,d} tok  {ca[k]:7,d} calls  {v // 4 // max(ca[k], 1):7,d} per call  {k}")
