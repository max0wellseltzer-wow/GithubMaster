"""Merge cards_1..6.jsonl into skill-maestro/cards/cards.jsonl, validating every card against CARD_SPEC.md and the
library: fields, question ids, input kinds, assumes 1-3, cost, probe placeholders, and that every skill in the library
has exactly one card. Exit 1 on any problem (nothing is written then)."""
import json
import sys
from pathlib import Path

H = Path(__file__).resolve().parent
QS = {"FIND_GAPS", "FIND_CONFLICTS", "ORDER", "VERIFY_CLAIM", "MEASURE", "GENERATE", "BUILD", "EXPLAIN", "CHOOSE",
      "GUARD", "RECORD", "TRANSFORM", "FORECAST", "SIMPLIFY"}
KINDS = {"PLAN", "TEXT", "LOG", "CODE", "GIT", "SERIES", "TABLE", "TRADES", "GRAPH", "CLAIM", "RULES", "SKILLS",
         "COMMAND", "NONE"}
COSTS = {"seconds", "minutes", "hours", "a session"}
FIELDS = {"name", "questions", "input", "assumes", "output", "cost", "probe", "not_for", "tool"}
expected = []
for i in range(1, 7):
    expected += [b["name"] for b in json.loads((H / "cards" / f"batch_{i}.json").read_text(encoding="utf-8"))]
cards, problems = {}, []
for i in range(1, 7):
    for n, ln in enumerate((H / f"cards_{i}.jsonl").read_text(encoding="utf-8").splitlines(), 1):
        if not ln.strip():
            continue
        try:
            c = json.loads(ln)
        except ValueError as exc:
            problems.append(f"cards_{i}:{n} JSON {exc}")
            continue
        nm = c.get("name", f"?{i}:{n}")
        if set(c) != FIELDS:
            problems.append(f"{nm}: fields {sorted(set(c) ^ FIELDS)}")
        if not (1 <= len(c.get("questions", [])) <= 2) or not set(c.get("questions", [])) <= QS:
            problems.append(f"{nm}: questions {c.get('questions')}")
        if (c.get("input") or {}).get("kind") not in KINDS:
            problems.append(f"{nm}: kind {(c.get('input') or {}).get('kind')}")
        if not (1 <= len(c.get("assumes", [])) <= 3):
            problems.append(f"{nm}: assumes {len(c.get('assumes', []))}")
        if c.get("cost") not in COSTS:
            problems.append(f"{nm}: cost {c.get('cost')}")
        pr = c.get("probe")
        if pr is not None and ("{skill_dir}" not in pr or "{subject}" not in pr):
            problems.append(f"{nm}: probe placeholders")
        if nm in cards:
            problems.append(f"{nm}: duplicate card")
        cards[nm] = c
missing = [n for n in expected if n not in cards]
extra = [n for n in cards if n not in set(expected)]
problems += [f"{n}: no card" for n in missing] + [f"{n}: card for a skill not in the batches" for n in extra]
print(f"cards {len(cards)} expected {len(expected)} problems {len(problems)}")
for p in problems[:30]:
    print(" ", p)
if problems:
    sys.exit(1)
out = Path.home() / ".claude" / "skills" / "skill-maestro" / "cards" / "cards.jsonl"
out.parent.mkdir(exist_ok=True)
out.write_text("".join(json.dumps(cards[n], ensure_ascii=False, sort_keys=True) + "\n" for n in sorted(cards)),
               encoding="utf-8")
from collections import Counter
print("written", out)
print("questions", dict(Counter(q for c in cards.values() for q in c["questions"]).most_common()))
print("kinds", dict(Counter(c["input"]["kind"] for c in cards.values()).most_common()))
print("probes", sum(c["probe"] is not None for c in cards.values()), "of", len(cards))
