# Build the shareable Claude Code plugin for the SKILL Maestro from the global skill folder (nothing is published).
#   python package_plugin.py OUT_DIR VERSION
# Layout (the same as typesafe-ai/skills, which installs with `claude plugin marketplace add` + `claude plugin install`):
#   OUT/.claude-plugin/marketplace.json   OUT/.claude-plugin/plugin.json   OUT/skills/skill-maestro/...   OUT/README.md
import json, shutil, sys
from pathlib import Path

SRC = Path.home() / ".claude" / "skills" / "skill-maestro"
OUT, VERSION = Path(sys.argv[1]), sys.argv[2]
KEEP = ["SKILL.md", "WELCOME.md", "SHARING.md", "maestro.py", "fairness.py", "maestro_dials.md", "builtins.json",
        "probes_creative.tsv", "probes_odd.tsv", "cards/vocab.json", "cards/mechanisms.jsonl", "cards/cards.jsonl",
        "cards/lexical.json", "references/PROTOCOL.md", "references/FAIRNESS.md", "selfcheck/tour.py"]
# not shipped: state/ (ledgers stay on each machine), mechanisms_auto.jsonl (built per library by `cards --auto`),
# intents/ and evals/ (written for one library's skills), the HISTORY files (one person's research log)
if OUT.exists():
    sys.exit(f"{OUT} exists: pick a new folder")
dst = OUT / "skills" / "skill-maestro"
for rel in KEEP:
    s = SRC / rel
    if s.is_file():
        (dst / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(s, dst / rel)
    else:
        print("missing (skipped):", rel)
meta = {"name": "skill-maestro", "version": VERSION,
        "description": "Pick and actually use the best skills from whatever skills you have, at a known cost, fairly: "
                       "triage first, read the task by meaning, prove each pick on the real subject, keep receipts."}
(OUT / ".claude-plugin").mkdir(parents=True)
(OUT / ".claude-plugin" / "plugin.json").write_text(json.dumps({**meta, "author": {"name": "OWNER"},
                                                                  "license": "LICENSE-TO-CHOOSE"}, indent=2), encoding="utf-8")
(OUT / ".claude-plugin" / "marketplace.json").write_text(json.dumps(
    {"name": "skill-maestro", "description": meta["description"], "owner": {"name": "OWNER"},
     "plugins": [{"name": "skill-maestro", "description": meta["description"], "source": "./"}]}, indent=2), encoding="utf-8")
(OUT / "README.md").write_text(
    "# SKILL Maestro\n\n" + meta["description"] + "\n\n## Install\n\n```\nclaude plugin marketplace add <owner>/<repo>\n"
    "claude plugin install skill-maestro@skill-maestro\n```\n\nThen, once per library: "
    "`python ~/.claude/plugins/.../skills/skill-maestro/maestro.py cards --auto` (meaning lines for every skill you "
    "have). Start with `skills/skill-maestro/WELCOME.md`.\n", encoding="utf-8")
print("built", OUT, "files:", sum(1 for p in OUT.rglob("*") if p.is_file()))
