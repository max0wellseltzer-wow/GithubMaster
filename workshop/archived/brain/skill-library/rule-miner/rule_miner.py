"""rule_miner - mine the standing rules hidden in Max's prompts and gate which ones deserve a skill (backs rule-miner).

1. Pull every rule-shaped sentence (always / never / must / stop / don't / do not / I need you to / you need to /
   make sure / from now on / be upfront / literally) out of Max's real prompts (prompt-genealogy's reader).
2. Merge near-identical sentences (content-word Jaccard >= --dup, default 0.8).
3. Cluster the rest by shared content words (leader clustering on words that are not everywhere - no chaining).
4. --gate applies the ESSENTIALS GATES to each cluster:
     G1 recurs  - said in >= 2 distinct sessions/files
     G2 enforced - some member carries a correction word (stop / never / must / don't / do not / I need you to)
     G3 orphaned - skill-finder's top hit for the cluster scores <= --covered (default 12); above it = covered
   ESSENTIAL = all three: a rule Max keeps having to repeat that no skill carries yet.

    python rule_miner.py [transcripts...] [--top 25] [--gate] [--only-essential] [--covered 12] [--skills DIR]
    python rule_miner.py --selftest
"""
from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
SK = Path(__file__).resolve().parents[1]
for _d in ("prompt-genealogy", "skill-finder"):
    sys.path.insert(0, str(SK / _d))
from find_skill import _tokens, load, search  # noqa: E402  (sibling skills)
from genealogy import default_paths, iter_prompts, redact  # noqa: E402

RULE = re.compile(r"\b(always|never|must|stop|don't|dont|do not|i need you to|you need to|make sure|from now on|"
                  r"be upfront|literally)\b", re.I)
CORRECTION = re.compile(r"\b(stop|never|must|don't|dont|do not|i need you to)\b", re.I)
TRIGGER_WORDS = set(_tokens("always never must stop don't dont not need sure now upfront literally"))
SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")


def content(sentence: str) -> frozenset:
    return frozenset(t for t in _tokens(sentence.replace("'", "")) if t not in TRIGGER_WORDS)


def rule_sentences(prompts, min_words: int = 4, max_words: int = 80):
    for p in prompts:
        for s in SPLIT.split(p["text"].replace("’", "'")):
            s = " ".join(s.split()).strip(" -*>#")
            n = len(s.split())
            if min_words <= n <= max_words and RULE.search(s) and content(s):
                yield {"text": s, "ts": p["ts"], "session": p["session"], "file": p["file"], "words": content(s)}


def jaccard(a, b) -> float:
    return len(a & b) / len(a | b) if a or b else 0.0


def dedupe(items, thr: float = 0.8) -> list:
    """Merge near-identical rules; each kept rule carries every occurrence (inverted index, no full n^2)."""
    rules, index = [], {}
    for it in items:
        counts = Counter(j for w in it["words"] for j in index.get(w, ()))
        best = max((j for j, c in counts.items() if c >= thr * len(it["words"])
                    and jaccard(rules[j]["words"], it["words"]) >= thr), default=None,
                   key=lambda j: jaccard(rules[j]["words"], it["words"]))
        if best is None:
            rules.append({"text": it["text"], "words": it["words"], "occ": [it]})
            for w in it["words"]:
                index.setdefault(w, []).append(len(rules) - 1)
        else:
            rules[best]["occ"].append(it)
    return rules


def cluster(rules, min_shared: int = 2, min_jac: float = 0.2, common: float = 0.1) -> list:
    df = Counter(w for r in rules for w in r["words"])
    cap = max(3, common * len(rules))
    sig = [frozenset(w for w in r["words"] if df[w] <= cap) for r in rules]
    order = sorted(range(len(rules)), key=lambda i: (-len(rules[i]["occ"]), rules[i]["occ"][0]["ts"]))
    clusters = []
    for i in order:
        home = next((c for c in clusters if len(c["lead"] & sig[i]) >= min_shared
                     and jaccard(c["lead"], sig[i]) >= min_jac), None)
        if home is None:
            clusters.append({"lead": sig[i], "rules": [rules[i]]})
        else:
            home["rules"].append(rules[i])
    for c in clusters:
        occ = sorted((o for r in c["rules"] for o in r["occ"]), key=lambda o: o["ts"])
        c["occ"] = occ
        c["sessions"] = len({o["file"] for o in occ})
        c["label"] = [w for w, _ in Counter(w for o in occ for w in o["words"] if df[w] <= cap).most_common(4)] or \
            sorted(c["rules"][0]["words"])[:4]
    clusters.sort(key=lambda c: (-c["sessions"], -len(c["occ"]), c["occ"][0]["ts"]))
    return clusters


def gate(c, skills, covered: float = 12.0) -> dict:
    g1 = c["sessions"] >= 2
    g2 = any(CORRECTION.search(o["text"]) for o in c["occ"])
    hits = search(skills, " ".join(c["label"]) + " " + c["rules"][0]["text"], top=1)
    top = hits[0] if hits else {"name": "-", "score": 0.0}
    g3 = top["score"] <= covered
    return {"recurs": g1, "enforced": g2, "orphaned": g3, "top_skill": top["name"], "top_score": top["score"],
            "verdict": "ESSENTIAL" if g1 and g2 and g3 else "covered" if g1 and g2 else "drop"}


def mine(paths, skills_root=None, covered: float = 12.0, dup: float = 0.8, do_gate: bool = False) -> list:
    clusters = cluster(dedupe(rule_sentences(iter_prompts(paths)), dup))
    if do_gate:
        skills = load(Path(skills_root) if skills_root else SK)
        for c in clusters:
            c["gate"] = gate(c, skills, covered)
        rank = {"ESSENTIAL": 0, "covered": 1, "drop": 2}
        clusters.sort(key=lambda c: rank[c["gate"]["verdict"]])
    return clusters


def render(clusters, top: int = 25, quotes: int = 3, only_essential: bool = False) -> str:
    shown = [c for c in clusters if not only_essential or c.get("gate", {}).get("verdict") == "ESSENTIAL"]
    out = [f"# {len(clusters)} rule cluster(s), {sum(len(c['occ']) for c in clusters)} rule sentence(s)"]
    if clusters and "gate" in clusters[0]:
        v = Counter(c["gate"]["verdict"] for c in clusters)
        out[0] += f"; gates: ESSENTIAL {v['ESSENTIAL']}, covered {v['covered']}, drop {v['drop']}"
    for c in shown[:top]:
        head = f"[{'/'.join(c['label'])}] {len(c['occ'])}x in {c['sessions']} session(s), " \
               f"{c['occ'][0]['ts'][:10]} -> {c['occ'][-1]['ts'][:10]}"
        if "gate" in c:
            g = c["gate"]
            marks = "".join("+" if g[k] else "-" for k in ("recurs", "enforced", "orphaned"))
            head = f"{g['verdict']:9s} G{marks} top={g['top_skill']}({g['top_score']:.1f}) " + head
        out.append(head)
        for o in c["occ"][:quotes]:
            out.append(f"    {o['ts'][:10]} [{o['session']}] \"{redact(o['text'])[:220]}\"")
    return "\n".join(out)


def _selftest() -> bool:
    """Synthetic temp transcripts + a temp skill library only."""
    import json
    import shutil
    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix="rule_miner_selftest_"))
    checks = {}

    def rec(text, ts, sid):
        return json.dumps({"type": "user", "timestamp": ts, "sessionId": sid,
                           "message": {"role": "user", "content": text}})
    try:
        s1 = ["Never delete a branch without an archive tag. Also the weather is nice today.",
              "Stop writing summary files into the repo root please.",
              "You should always rename the variables nicely.",
              "Always eat breakfast before the market opens."]
        s2 = ["never delete a branch without an archive tag!",             # near-identical, other session
              "I need you to stop dumping summary report files in the repo root.",   # paraphrase, not a dup
              "Always eat breakfast before the market opens.",
              "<system-reminder>never touch this</system-reminder>"]
        (tmp / "t").mkdir()
        (tmp / "t" / "a.jsonl").write_text("\n".join(rec(t, f"2026-10-0{i + 1}T10:00:00Z", "aaaa1111")
                                                   for i, t in enumerate(s1)) + "\n{broken\n", encoding="utf-8")
        (tmp / "t" / "b.jsonl").write_text("\n".join(rec(t, f"2026-10-1{i}T10:00:00Z", "bbbb2222")
                                                   for i, t in enumerate(s2)), encoding="utf-8")
        lib = tmp / "skills"
        (lib / "branch-archive").mkdir(parents=True)
        (lib / "branch-archive" / "SKILL.md").write_text(
            "---\nname: branch-archive\ndescription: delete a branch only after an archive tag and sha check\n---\n",
            encoding="utf-8")
        (lib / "other").mkdir()
        (lib / "other" / "SKILL.md").write_text("---\nname: other\ndescription: unrelated thing\n---\n", encoding="utf-8")
        sents = list(rule_sentences(iter_prompts([tmp / "t"])))
        checks["rule sentences extracted, non-rules and reminder text skipped"] = (
            not any("weather" in s["text"] or "touch this" in s["text"] for s in sents) and len(sents) == 7)
        rules = dedupe(sents)
        checks["near-identical rules across sessions merge into one with both occurrences"] = any(
            "branch" in r["words"] and len(r["occ"]) == 2 for r in rules) and len(rules) == 5
        cl = mine([tmp / "t"], lib, covered=1.0, do_gate=True)
        g = {w: c["gate"] for c in cl for w in ("branch", "summary", "breakfast", "rename")
             if any(w in r["words"] for r in c["rules"])}
        checks["paraphrased 'stop writing summary files' clusters across 2 sessions and gates ESSENTIAL"] = (
            g["summary"]["verdict"] == "ESSENTIAL")
        checks["a rule an existing skill already carries is gated 'covered' (G3 fails)"] = (
            g["branch"]["verdict"] == "covered" and g["branch"]["top_skill"] == "branch-archive")
        checks["recurring but never enforced ('always eat breakfast') fails G2 -> drop"] = (
            g["breakfast"]["recurs"] and not g["breakfast"]["enforced"] and g["breakfast"]["verdict"] == "drop")
        checks["said once fails G1 -> drop"] = g["rename"]["recurs"] is False and g["rename"]["verdict"] == "drop"
        txt = render(cl, only_essential=True)
        checks["--only-essential render shows just the essential cluster, with dated quotes"] = (
            sum(ln.startswith("ESSENTIAL") for ln in txt.splitlines()) == 1 and "2026-10-02 [aaaa1111]" in txt and "breakfast" not in txt.split("\n", 1)[1])
        checks["planted bad input: empty transcript set yields no clusters, no crash"] = (
            mine([tmp / "missing"], lib, do_gate=True) == [] and render([]).startswith("# 0 rule"))
    except Exception as e:
        checks[f"selftest crashed: {type(e).__name__}: {e}"] = False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for k, v in checks.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(checks.values())


def main(argv) -> int:
    argv = list(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")       # Windows cp1252 console vs arrows/emoji in prompts
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    flags = {"--gate", "--only-essential", "--run"}
    opts = {}
    for name, cast, default in (("--top", int, 25), ("--covered", float, 12.0), ("--dup", float, 0.8),
                                ("--skills", str, ""), ("--quotes", int, 3)):
        opts[name] = default
        if name in argv:
            i = argv.index(name)
            opts[name] = cast(argv[i + 1])
            del argv[i:i + 2]
    do_gate, only = "--gate" in argv or "--only-essential" in argv, "--only-essential" in argv
    paths = [a for a in argv if a not in flags] or default_paths()
    cl = mine(paths, opts["--skills"] or None, opts["--covered"], opts["--dup"], do_gate)
    print(render(cl, opts["--top"], opts["--quotes"], only))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
