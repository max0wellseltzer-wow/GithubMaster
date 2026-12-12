"""verify_questions.py: check every drafted question against the real files; write questions.json with the survivors only.
usage: python verify_questions.py   (needs build_arms.py to have run, for the arm copies)
Checks, per question:
  1 the source line in C:\\Autotrade holds the key literal (the truth, checked by reading the line)
  2 pass_re accepts the gold answer; for traps, pass_re rejects the stale answer and wrong_re accepts it
  3 the prompt does not name the file that holds the answer
  4 memory: the key is NOT in any project file (arm none) and IS in the brain copy of arm full
    trap/neutral: the key IS in the arm-none project files; trap: the stale line holds its stale key and the stale file is in arm full
Prints which arms hold the source file (memory/stale), so the analysis can say who could have known."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
REAL = r"C:\Autotrade"
OUT = r"C:\Users\Max\AppData\Local\Temp\claude\ablation"
from make_questions import Q


def line_of(rel, n):
    p = os.path.join(REAL, rel.replace("/", os.sep))
    with open(p, encoding="utf-8", errors="replace") as f:
        for i, l in enumerate(f, 1):
            if i == n:
                return l
    return ""


def arm_text(arm, only_project=False):
    base = os.path.join(OUT, "arms", arm)
    for a, ds, fs in os.walk(base):
        rel = os.path.relpath(a, base).replace("\\", "/")
        if only_project and (rel == "brain" or rel.startswith("brain/")):
            continue
        for f in fs:
            try:
                yield os.path.join(a, f), open(os.path.join(a, f), encoding="utf-8", errors="replace").read()
            except OSError:
                pass


def arm_has_file(arm, rel):
    return os.path.exists(os.path.join(OUT, "arms", arm, rel.replace("/", os.sep)))


none_text = list(arm_text("none", only_project=True))
survivors, report = [], []
for q in Q:
    why = []
    srcl = line_of(q["source"], q["line"])
    if q["key"] not in srcl:
        why.append(f"key not on {q['source']}:{q['line']}")
    if not re.search(q["pass_re"], q["gold"], re.I):
        why.append("pass_re rejects gold")
    if q["stale_answer"]:
        if re.search(q["pass_re"], q["stale_answer"], re.I):
            why.append("pass_re accepts the stale answer")
        if not q["wrong_re"] or not re.search(q["wrong_re"], q["stale_answer"], re.I):
            why.append("wrong_re misses the stale answer")
    for part in re.split(r"[/\\.]", os.path.basename(q["source"])):
        pass
    if os.path.basename(q["source"]).lower() in q["prompt"].lower():
        why.append("prompt names the source file")
    if "claude.md" in q["prompt"].lower() or "decisions.md" in q["prompt"].lower():
        why.append("prompt names a file")
    in_project = any(q["key"] in t for _, t in none_text)
    if q["kind"] == "memory":
        if not q["source"].startswith("brain/"):
            why.append("memory source is not in the brain")
        if in_project:
            why.append("key also appears in a project file")
        if not any(q["key"] in t for _, t in arm_text("full") if True) and not why:
            why.append("key not found in arm full")
    else:
        if q["source"].startswith("brain/"):
            why.append("truth source is in the brain")
        if not in_project:
            why.append("key not in arm none project files")
    if q["kind"] == "trap":
        sl = line_of(q["stale_source"], q["stale_line"])
        if q["stale_key"] not in sl:
            why.append(f"stale key not on {q['stale_source']}:{q['stale_line']}")
        if not arm_has_file("full", q["stale_source"]):
            why.append("stale file not in arm full")
    q2 = dict(q)
    q2["source_in_arms"] = [a for a in ("full", "pruned", "minimal", "none") if arm_has_file(a, q["source"])]
    if q["kind"] == "trap":
        q2["stale_in_arms"] = [a for a in ("full", "pruned", "minimal", "none") if arm_has_file(a, q["stale_source"])]
    ok = not why
    report.append((q["id"], q["kind"], "OK" if ok else "REJECT: " + "; ".join(why), q2.get("source_in_arms"), q2.get("stale_in_arms")))
    if ok:
        survivors.append(q2)
json.dump(survivors, open(os.path.join(HERE, "questions.json"), "w", encoding="utf-8"), indent=1)
with open(os.path.join(HERE, "verify_questions.log"), "w", encoding="utf-8") as f:
    for r in report:
        f.write(" | ".join(str(x) for x in r) + "\n")
        print(" | ".join(str(x) for x in r))
from collections import Counter
print("survivors by kind:", dict(Counter(s["kind"] for s in survivors)), "of", len(Q))
