import json, sys, tempfile, os
from pathlib import Path
K = {"input": "input_tokens", "read": "cache_read_input_tokens", "write": "cache_creation_input_tokens", "output": "output_tokens"}
def usage(path):
    rows, at = [], {}
    for l in Path(path).read_text().splitlines():
        try: d = json.loads(l)
        except ValueError: continue
        if not isinstance(d, dict) or d.get("type") != "assistant": continue
        m = d.get("message") or {}; u = m.get("usage")
        if not isinstance(u, dict): continue
        row = {k: int(u.get(v) or 0) for k, v in K.items()}; mid = m.get("id")
        if mid and mid in at: rows[at[mid]] = row
        else:
            if mid: at[mid] = len(rows)
            rows.append(row)
    return rows
def total(path):
    t = {k: 0 for k in K}
    for r in usage(path):
        for k in K: t[k] += r[k]
    return t
def cost(path, prices): t = total(path); return sum(t[k] * prices[k] for k in K) / 1e6
if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        f = Path(tempfile.mkdtemp()) / "t.jsonl"; f.write_text('{"type":"assistant","message":{"id":"a","usage":{"output_tokens":1}}}\n{"type":"assistant","message":{"id":"a","usage":{"output_tokens":2}}}\nbad\n')
        assert total(f)["output"] == 2; print("selftest ok"); sys.exit(0)
    t = total(sys.argv[1])
    print(json.dumps(t) if sys.argv[2:] == ["--json"] else " ".join(f"{k}={v}" for k, v in t.items()))
