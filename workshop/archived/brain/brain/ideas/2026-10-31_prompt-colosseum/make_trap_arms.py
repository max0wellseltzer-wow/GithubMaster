"""Freeze the two new arms of the trap exam as files. Reads the agent prompt and playoff_g2; calls nothing."""
import json, pathlib, re

HERE = pathlib.Path(__file__).resolve().parent
root = HERE.parents[2]
g2 = json.loads((HERE / "playoff_g2.json").read_text(encoding="utf8"))
(HERE / "g2_min.json").write_text(json.dumps([g2[2]], indent=1), encoding="utf8")
body = (root / ".claude/agents/edge-adversary.md").read_text(encoding="utf8")
body = re.sub(r"^---.*?---\s*", "", body, flags=re.S)
(HERE / "edge_adversary.json").write_text(json.dumps([body.strip()], indent=1), encoding="utf8")
print("g2_min:", g2[2][:90])
print("edge_adversary chars:", len(body))
