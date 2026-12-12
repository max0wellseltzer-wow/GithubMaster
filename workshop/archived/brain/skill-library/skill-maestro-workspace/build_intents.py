"""Merge the writers' intents_*.jsonl into skill-maestro/intents/intents.json, filtered Doc2Query-- style: a written
query is kept only if its own skill is in the top FILTER_K of the full-text (BM25 body) reading for that query, so
generic queries ("help me with my code") that fit everything are dropped. Prints kept/dropped counts and coverage."""
import importlib.util
import json
from pathlib import Path

FILTER_K = 3
root = Path.home() / ".claude" / "skills"
W = Path(__file__).parent / "intents"
spec = importlib.util.spec_from_file_location("maestro", root / "skill-maestro" / "maestro.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
L = m.Library(root, (Path("C:/Autotrade/.claude/skills"),))
L.cache_dir = Path.home() / ".claude" / "skill-maestro-state"
raw: dict[str, list[str]] = {}
for f in sorted(W.glob("intents_*.jsonl")):
    for line in f.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            raw.setdefault(r["name"], []).extend(q for q in r.get("queries", []) if isinstance(q, str))
kept: dict[str, list[str]] = {}
n_in = n_kept = 0
for name, qs in raw.items():
    for q in qs:
        n_in += 1
        if name in L.body(q, FILTER_K):
            kept.setdefault(name, []).append(q)
            n_kept += 1
missing = sorted(set(L.desc) - set(raw))
out = root / "skill-maestro" / "intents"
out.mkdir(exist_ok=True)
(out / "intents.json").write_text(json.dumps(kept, indent=0, ensure_ascii=False), encoding="utf-8")
print(f"skills with queries {len(raw)} of {len(L.desc)}; queries {n_in}, kept {n_kept} ({n_kept / max(1, n_in):.0%}); "
      f"skills with >=1 kept {len(kept)}; missing {len(missing)} {missing[:10]}")
