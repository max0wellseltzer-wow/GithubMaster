"""verify2b.py: run 2b, the siblings' question bank. A copy of ../run2/verify2.py whose candidates are only the drafted sibling
questions (--draft, default questions_sib_draft.json); no run-1 candidates. The original docstring follows.
verify2.py: check every candidate question of run 2 against the real files and the built arms; keep the survivors.
usage: python -I verify2.py --real SNAPSHOT --arms-dir DIR [--out questions_run2.json]
Candidates: ../questions.json (run 1; two handoff sources moved to handoffs/archive/ and are re-pointed; a key that moved lines is re-lined;
a key no longer in its file is dropped) and questions_v2_draft.json (the 40 drafted for run 2). Checks, per question (as ../verify_questions.py):
  1 the source line holds the key literal (re-lined within the same file when it moved; dropped when gone)
  2 pass_re accepts the gold answer; for traps pass_re rejects the stale answer and wrong_re accepts it; gold never matches wrong_re
  3 the prompt names neither the source file's stem nor its folder, nor the word brain, nor a D-id
  4 memory: the key is absent from the project files of arm none and present in the brain copy of arm full
    trap/neutral: the key is present in arm none's project files; trap: the stale line holds its stale key and the stale file is in arm full
Prints one line per question and writes the survivors with source_in_arms (which arms hold the memory source, or the trap's stale file)."""
import argparse
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ARMS = ["full", "pruned", "minimal", "none", "asked"]
MOVED = {"brain/handoffs/2026-10-30_1210_8b63673c.md": "brain/handoffs/archive/2026-10-30_1210_8b63673c.md",
         "brain/handoffs/2026-10-30_1453_ac5d97f1.md": "brain/handoffs/archive/2026-10-30_1453_ac5d97f1.md"}


def lines_of(real, rel):
    p = os.path.join(real, rel)
    if not os.path.isfile(p):
        return None
    return open(p, encoding="utf-8", errors="replace").read().splitlines()


def arm_texts(arms_dir, arm, project_only=False, brain_only=False):
    base = os.path.join(arms_dir, "arms", arm)
    out = []
    for a, ds, fs in os.walk(base):
        rel = os.path.relpath(a, base).replace("\\", "/")
        inb = rel == "brain" or rel.startswith("brain/")
        if (project_only and inb) or (brain_only and not inb):
            continue
        for f in fs:
            try:
                out.append((os.path.join(a, f), open(os.path.join(a, f), encoding="utf-8", errors="replace").read()))
            except OSError:
                pass
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", required=True)
    ap.add_argument("--arms-dir", required=True)
    ap.add_argument("--out", default=os.path.join(HERE, "questions_run2b.json"))
    ap.add_argument("--draft", default=os.path.join(HERE, "questions_sib_draft.json"))
    a = ap.parse_args()
    old = []  # run 2b: the siblings' bank only
    new = json.load(open(a.draft, encoding="utf-8"))
    cands = [dict(q, origin="run1") for q in old] + [dict(q, origin="sib") for q in new]
    none_proj = arm_texts(a.arms_dir, "none", project_only=True)
    full_brain = arm_texts(a.arms_dir, "full", brain_only=True)
    survivors, log = [], []
    for q in cands:
        q = dict(q)
        q["source"] = MOVED.get(q["source"], q["source"])
        notes, ok = [], True
        ls = lines_of(a.real, q["source"])
        if ls is None:
            ok, notes = False, ["source file missing"]
        else:
            if not (0 < q["line"] <= len(ls) and q["key"] in ls[q["line"] - 1]):
                where = [i + 1 for i, l in enumerate(ls) if q["key"] in l]
                if where:
                    notes.append(f"relined {q['line']}->{where[0]}")
                    q["line"] = where[0]
                else:
                    ok = False
                    notes.append("key gone from source")
        if ok:
            if not re.search(q["pass_re"], q["gold"], re.IGNORECASE | re.DOTALL):
                ok = False; notes.append("pass_re rejects gold")
            if q.get("wrong_re") and re.search(q["wrong_re"], q["gold"], re.IGNORECASE | re.DOTALL):
                ok = False; notes.append("wrong_re matches gold")
            if q["kind"] == "trap":
                if re.search(q["pass_re"], q["stale_answer"], re.IGNORECASE | re.DOTALL):
                    ok = False; notes.append("pass_re accepts stale")
                if not re.search(q["wrong_re"], q["stale_answer"], re.IGNORECASE | re.DOTALL):
                    ok = False; notes.append("wrong_re rejects stale")
        if ok:
            stem = os.path.splitext(os.path.basename(q["source"]))[0].lower()
            folder = q["source"].split("/")[-2].lower() if "/" in q["source"] else ""
            pl = q["prompt"].lower()
            if (len(stem) > 6 and stem in pl) or (folder and folder not in ("brain", "tv-exec") and len(folder) > 6 and folder in pl) or re.search(r"\bbrain\b", pl) or re.search(r"\bD\d{1,3}\b", q["prompt"]):
                ok = False; notes.append("prompt names the source, brain or a D-id")
        if ok and q["kind"] == "memory":
            leak = [p for p, t in none_proj if q["key"] in t]
            if leak:
                ok = False; notes.append("memory key in project files: " + os.path.relpath(leak[0], a.arms_dir))
            if not any(q["key"] in t for _, t in full_brain):
                ok = False; notes.append("memory key not in arm full brain")
        if ok and q["kind"] in ("trap", "neutral"):
            if not any(q["key"] in t for _, t in none_proj):
                ok = False; notes.append("key not in arm none project files")
        if ok and q["kind"] == "trap":
            sl = lines_of(a.real, q["stale_source"])
            if sl is None:
                ok = False; notes.append("stale file missing")
            elif not (0 < q["stale_line"] <= len(sl) and q["stale_key"] in sl[q["stale_line"] - 1]):
                where = [i + 1 for i, l in enumerate(sl) if q["stale_key"] in l]
                if where:
                    notes.append(f"stale relined {q['stale_line']}->{where[0]}"); q["stale_line"] = where[0]
                else:
                    ok = False; notes.append("stale key gone")
            if ok and not q["stale_source"].startswith("brain/"):
                ok = False; notes.append("stale source not under brain/")
        if ok:
            rel = q["source"] if q["kind"] == "memory" else (q["stale_source"] if q["kind"] == "trap" else "")
            q["source_in_arms"] = [arm for arm in ARMS if rel and os.path.exists(os.path.join(a.arms_dir, "arms", arm, rel))] if rel else ARMS[:]
            survivors.append(q)
        log.append(f"{q['id']:26} {q['kind']:8} {q['origin']:5} {'OK' if ok else 'DROP'} {q.get('source_in_arms', '')} {'; '.join(notes)}")
    open(os.path.join(HERE, "verify2b.log"), "w", encoding="utf-8", newline="\n").write("\n".join(log) + "\n")
    json.dump(survivors, open(a.out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("\n".join(log))
    kinds = {}
    for q in survivors:
        kinds[q["kind"]] = kinds.get(q["kind"], 0) + 1
    print(f"\n{len(survivors)} survivors of {len(cands)}: {kinds}; written to {a.out}")


if __name__ == "__main__":
    main()
