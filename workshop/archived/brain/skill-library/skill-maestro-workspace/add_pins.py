"""Add skill-maestro's core triggers to skill-finder's core_triggers.json (argv[1]) without touching other entries."""
import json
import sys
from pathlib import Path

p = Path(sys.argv[1])
d = json.loads(p.read_text(encoding="utf-8"))
d["skill-maestro"] = ["consider our skills", "full array of skills",
                      "best skills for", "custom skills"]
p.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
print("pins:", d["skill-maestro"])
