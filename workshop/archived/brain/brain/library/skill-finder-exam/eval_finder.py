"""Score the skill finder on real (Max's words, skill used) pairs. Prints totals only, never the words.

Usage: eval_finder.py PAIRS.json
The pairs stay outside the repo. Earlier half = dev, later half = holdout (split by time, whole sessions kept together).
A pair is a proxy: the skill Claude went on to use, which was not always the best one.
"""
import collections, importlib.util as u, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
s = u.spec_from_file_location("find", ROOT / ".claude/skills/librarian/find.py")
F = u.module_from_spec(s)
s.loader.exec_module(F)
docs = F.load_index()


def old_rank(q, docs):
    """The finder before 2026-11-01: count shared stems, 3 points in the name, 1 in the description."""
    want = set(F.stems(q))
    hits = [(3 * len(want & set(d["name_st"])) + len(want & set(d["desc_st"])), d) for d in docs]
    return sorted([h for h in hits if h[0]], key=lambda h: (-h[0], h[1]["name"]))


pairs = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf8"))
sessions = list(dict.fromkeys(p["sess"] for p in pairs))
n = 0
dev_s = set()
for x in sessions:
    if n >= len(pairs) / 2:
        break
    dev_s.add(x)
    n += sum(p["sess"] == x for p in pairs)


def score(fn, ps):
    rr, top1, top5, top8 = 0.0, 0, 0, 0
    per = collections.defaultdict(list)
    for p in ps:
        names = [h[1]["name"] for h in fn(p["q"], docs)]
        r = names.index(p["skill"]) + 1 if p["skill"] in names else None
        top1 += r == 1
        top5 += bool(r and r <= 5)
        top8 += bool(r and r <= 8)
        rr += 1 / r if r else 0
        per[p["skill"]].append(bool(r and r <= 8))
    macro = sum(sum(v) / len(v) for v in per.values()) / max(len(per), 1)
    return dict(n=len(ps), top1=top1, top5=top5, top8=top8, mrr=round(rr / max(len(ps), 1), 3), per_skill_top8=round(macro, 3))


out = {}
for split, ps in (("dev", [p for p in pairs if p["sess"] in dev_s]), ("holdout", [p for p in pairs if p["sess"] not in dev_s]),
                  ("no_maestro", [p for p in pairs if p["skill"] != "skill-maestro"])):
    out[split] = dict(old=score(old_rank, ps), bm25=score(F.rank_bm25, ps))
    print(split, out[split])
(pathlib.Path(__file__).with_name("results.json")).write_text(json.dumps(out, indent=1), encoding="utf8")
