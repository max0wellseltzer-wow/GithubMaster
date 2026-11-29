"""Failed tool calls by kind. Usage: fails.py [DAYS] [DIR] | fails.py selftest"""
import collections as C, json, pathlib, re, sys, tempfile, time
KINDS = [("timeout", r"timed? ?out|did not complete"), ("edit before read", r"has not been read|must read|read it first"), ("string not found", r"string to replace|not found in file|old_string"),
         ("hook blocked", r"hook"), ("permission denied", r"denied|permission"), ("no such file", r"no such file|does not exist|cannot find"),
         ("schema", r"InputValidationError|tool_use_error.*param|invalid"), ("exit code", r"exit code")]
def kind(t):
    return next((k for k, p in KINDS if re.search(p, t, re.I)), "other")
def fails(files):
    names, out = {}, C.Counter()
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
                    if isinstance(b, dict) and b.get("type") == "tool_use":
                        names[b.get("id")] = b.get("name")
                    elif isinstance(b, dict) and b.get("type") == "tool_result" and b.get("is_error"):
                        out[(names.get(b.get("tool_use_id"), "?"), kind(json.dumps(b.get("content", ""))[:600]))] += 1
    return out
a = sys.argv[1:]
if a == ["selftest"]:
    assert kind("File has not been read yet") == "edit before read" and kind("xyz") == "other"
    p = pathlib.Path(tempfile.mkdtemp()) / "t.jsonl"
    p.write_text(json.dumps(dict(message=dict(content=[dict(type="tool_use", id="1", name="Edit"), dict(type="tool_result", tool_use_id="1", is_error=True, content="has not been read")]))) + "\n")
    assert fails([p])[("Edit", "edit before read")] == 1
    print("selftest passed")
else:
    days = float(a[0]) if a else 7
    root = pathlib.Path(a[1]) if len(a) > 1 else pathlib.Path.home() / ".claude/projects"
    r = fails([p for p in root.glob("*/*.jsonl") if time.time() - p.stat().st_mtime < days * 86400])
    print(sum(r.values()), "failed calls")
    for (t, k), v in r.most_common(15):
        print(f"{v:6d}  {t:10s} {k}")
