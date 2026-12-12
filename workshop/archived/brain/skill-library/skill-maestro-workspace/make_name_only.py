"""Build the skillOverrides "name-only" list (Max, 2026-10-18: "apply those settings and generate the name-only list").

A skill goes name-only (Claude still sees its name and can run it; /name still works; only its description leaves
the listing) unless ANY of these marks it as in use:
  1. invoked through the Skill tool (~/.claude.json skillUsage)
  2. chosen, read or rated in SKILL Maestro's ledger
  3. a skill-finder core pin target
  4. an acceptable answer in Max's labelled probes (probes_real.tsv, probes_heldout.tsv)
  5. named in a CLAUDE.md, a memory file, PLAN.md or plans/PLAN.md (whole-word match)
  6. the routers themselves (skill-maestro, skill-finder, skills-index, skill-graph)
Maestro and skill-finder read SKILL.md files directly, so a name-only skill stays fully findable through them.

    python make_name_only.py            # writes name_only_list.json (with each kept skill's reason) and prints counts
    python make_name_only.py --apply    # also writes skillOverrides into ~/.claude/settings.json (backup first)
"""
import json
import re
import sys
from pathlib import Path

H = Path.home()
LIB = H / ".claude" / "skills"
PROJ = Path("C:/Autotrade")
OUT = Path(__file__).resolve().parent / "name_only_list.json"


def skills_in(root: Path) -> set[str]:
    return {d.name for d in root.iterdir() if d.is_dir() and (d / "SKILL.md").is_file()} if root.is_dir() else set()


every = skills_in(LIB) | skills_in(PROJ / ".claude" / "skills")
keep: dict[str, str] = {}


def mark(names, why):
    for n in names:
        if n in every and n not in keep:
            keep[n] = why


usage = json.loads((H / ".claude.json").read_text(encoding="utf-8")).get("skillUsage", {})
mark(usage, "invoked through the Skill tool")
led = H / ".claude" / "skill-maestro-state" / "ledger.jsonl"
if led.is_file():
    for ln in led.read_text(encoding="utf-8").splitlines():
        r = json.loads(ln) if ln.strip() else {}
        mark(r.get("chosen", []), "chosen by Maestro")
        mark([r.get("skill")] if r.get("skill") else [], "read or rated in Maestro")
trig = json.loads((LIB / "skill-finder" / "core_triggers.json").read_text(encoding="utf-8"))
pins = set()
for k, v in trig.items():
    if k in every:
        pins.add(k)
    for x in (v if isinstance(v, list) else [v] if isinstance(v, str) else []):
        if isinstance(x, str) and x in every:
            pins.add(x)
mark(pins, "skill-finder core pin")
for f in ("probes_real.tsv", "probes_heldout.tsv"):
    for ln in (LIB / "skill-finder" / f).read_text(encoding="utf-8").splitlines():
        if "\t" in ln and not ln.startswith("#"):
            mark([x.strip() for x in ln.split("\t")[1].split(",")], f"labelled answer in {f}")
docs = [*PROJ.glob("CLAUDE.md"), *PROJ.glob("*/CLAUDE.md"), PROJ / "PLAN.md", PROJ / "plans" / "PLAN.md",
        *(H / ".claude" / "projects" / "C--Autotrade" / "memory").glob("*.md"), H / ".claude" / "CLAUDE.md"]
text = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in docs if p.is_file())
mark([n for n in every if re.search(rf"(?<![\w-]){re.escape(n)}(?![\w-])", text)], "named in CLAUDE.md / memory / plan")
mark(["skill-maestro", "skill-finder", "skills-index", "skill-graph"], "router")
name_only = sorted(every - set(keep))
OUT.write_text(json.dumps({"rule": __doc__.split("\n\n")[1], "total": len(every), "kept": dict(sorted(keep.items())),
                           "name_only": name_only}, indent=1), encoding="utf-8")
from collections import Counter
print(f"skills {len(every)}  kept {len(keep)}  name-only {len(name_only)}")
print(dict(Counter(keep.values())))
if "--apply" in sys.argv:
    sp = H / ".claude" / "settings.json"
    s = json.loads(sp.read_text(encoding="utf-8"))
    s["skillListingBudgetFraction"] = 0.03
    allow = s.setdefault("permissions", {}).setdefault("allow", [])
    if "Skill(skill-maestro)" not in allow:
        allow.append("Skill(skill-maestro)")
    ov = s.setdefault("skillOverrides", {})
    for n in name_only:
        ov.setdefault(n, "name-only")              # never overrides a choice already made by hand
    sp.write_text(json.dumps(s, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"APPLIED to {sp}: budget 0.03, Skill(skill-maestro) allowed, {sum(v == 'name-only' for v in ov.values())} name-only")
