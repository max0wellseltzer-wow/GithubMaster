"""Apply E30's three input-kind corrections to skill-maestro/cards/cards.jsonl (second reader's verdicts)."""
import json
from pathlib import Path

f = Path.home() / ".claude" / "skills" / "skill-maestro" / "cards" / "cards.jsonl"
fix = {"quorum-sense": "TABLE", "half-life": "SERIES", "scratch-clean": "CODE"}
out, n = [], 0
for ln in f.read_text(encoding="utf-8").splitlines():
    c = json.loads(ln)
    if c["name"] in fix and c["input"]["kind"] == "NONE":
        c["input"]["kind"] = fix[c["name"]]
        n += 1
    out.append(json.dumps(c, ensure_ascii=False, sort_keys=True))
f.write_text("\n".join(out) + "\n", encoding="utf-8")
print("fixed", n)
