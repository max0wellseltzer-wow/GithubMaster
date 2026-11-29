"""Print the survey (cards/tested.jsonl) records for a few skills, field by field. Read-only."""
import json
import sys
from pathlib import Path

path = Path(sys.argv[1])
names = set(sys.argv[2:])
for line in path.read_text(encoding="utf-8").splitlines():
    line = line.strip()
    if not line:
        continue
    try:
        row = json.loads(line)
    except ValueError:
        continue
    if row.get("skill", row.get("name")) in names:
        print("=" * 70)
        for k, v in row.items():
            text = json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v
            print(f"{k}: {text[:700]}")
