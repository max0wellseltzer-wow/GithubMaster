"""Split the skill library into 6 batches for synthetic-query writers: each batch file lists skill name, SKILL.md path
and description. The writers never see the probe files (no leakage into the test)."""
import importlib.util
import json
from pathlib import Path

root = Path.home() / ".claude" / "skills"
spec = importlib.util.spec_from_file_location("maestro", root / "skill-maestro" / "maestro.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
L = m.Library(root, (Path("C:/Autotrade/.claude/skills"),))
skills = sorted(L.skills, key=lambda s: s["name"])
out = Path(__file__).parent / "intents"
out.mkdir(exist_ok=True)
k = 6
for i in range(k):
    batch = [{"name": s["name"], "skill_md": str(L.skill_md(s["name"])), "desc": s["desc"][:400]} for s in skills[i::k]]
    (out / f"batch_{i + 1}.json").write_text(json.dumps(batch, indent=0), encoding="utf-8")
    print(f"batch_{i + 1}: {len(batch)} skills")
