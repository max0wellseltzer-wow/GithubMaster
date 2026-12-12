"""E28 (pre-registered, PREREG Amendments 6-8): taste v8b on the nine E27 cases plus six held-out cases N1-N6.
Each skill's question comes from its card (cards/cards_*.jsonl, written by agents that never saw these cases);
FIND_GAPS applies when any of the card's questions is FIND_GAPS. Planted tools have no card. Writes results_e28.json.

    python e28_taste_v8b.py <run2 folder with rules.md and block0.md> <blocks.md>"""
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
S = Path.home() / ".claude" / "skills"
spec = importlib.util.spec_from_file_location("maestro", S / "skill-maestro" / "maestro.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
SCR, BLK = Path(sys.argv[1]), Path(sys.argv[2])
PLAN, DEC = Path("C:/Autotrade/plans/PLAN.md"), Path("C:/Autotrade/DECISIONS.md")
cards = {}
for f in (HERE.parent / "cards").glob("cards_*.jsonl"):
    for ln in f.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            c = json.loads(ln)
            cards[c["name"]] = c
W = Path(tempfile.mkdtemp(prefix="e28_"))
pl = W / "planted"
pl.mkdir()
(pl / "const.py").write_text("print('ok')\n", encoding="utf-8")
(pl / "vocab.py").write_text("import sys\nprint(sorted(set(open(sys.argv[1], encoding='utf-8').read().split())))\n", encoding="utf-8")
(pl / "lines.py").write_text("import sys\nL = open(sys.argv[1], encoding='utf-8').read().splitlines()\n"
                             "print(len(L)); print([len(x.split()) for x in L])\n", encoding="utf-8")
(pl / "echo.py").write_text("import sys\nprint(open(sys.argv[1], encoding='utf-8').read())\n", encoding="utf-8")
(pl / "count.py").write_text("import sys\nprint(len(open(sys.argv[1], encoding='utf-8').read().split()))\n", encoding="utf-8")
BAD = {"SATURATED", "CONSTANT"}
py = lambda skill, script: ["python", str(S / skill / script)]  # noqa: E731
CASES = [
    ("T1", "outsider-council", py("outsider-council", "outsider_council.py") + ["{subject}"], PLAN, lambda v: v in BAD),
    ("T2", "outsider-council", py("outsider-council", "outsider_council.py") + ["{subject}"], BLK, lambda v: v not in BAD),
    ("T3", "negative-space", py("negative-space", "negative_space.py") + ["{subject}", "--opt", "domain=plan"], PLAN, lambda v: v in BAD),
    ("T4", "negative-space", py("negative-space", "negative_space.py") + ["{subject}", "--opt", "domain=plan"], BLK, lambda v: v not in BAD),
    ("T5", None, ["python", str(pl / "const.py"), "{subject}"], BLK, lambda v: v == "CONSTANT"),
    ("T6", None, ["python", str(pl / "vocab.py"), "{subject}"], BLK, lambda v: v == "LEXICAL"),
    ("T7", None, ["python", str(pl / "lines.py"), "{subject}"], BLK, lambda v: v in ("STRUCTURAL", "READS_IT")),
    ("T8", "cross-cutting-check", py("cross-cutting-check", "cross_cutting.py") + ["{subject}"], DEC, lambda v: v not in BAD),
    ("T9", "rules-binding-audit", py("rules-binding-audit", "rules_audit.py") + ["{subject}"], SCR / "rules.md", lambda v: v not in BAD),
    ("N1", "max-inbox", py("max-inbox", "max_inbox.py") + ["{subject}"], PLAN, lambda v: v not in BAD),
    ("N2", "beginners-eye", py("beginners-eye", "beginners_eye.py") + ["{subject}"], SCR / "block0.md", lambda v: v != "CONSTANT"),
    ("N3", "erase-the-center", py("erase-the-center", "erase_the_center.py") + ["{subject}"], PLAN, lambda v: v in BAD),
    ("N4", "remove-the-hero", py("remove-the-hero", "remove_the_hero.py") + ["{subject}"], PLAN, lambda v: v in BAD),
    ("N5", None, ["python", str(pl / "echo.py"), "{subject}"], BLK, lambda v: v == "CONSTANT"),
    ("N6", None, ["python", str(pl / "count.py"), "{subject}"], BLK, lambda v: v != "CONSTANT"),
]
res, hits, held = {}, 0, 0
for cid, skill, cmd, subj, ok in CASES:
    q = "FIND_GAPS" if skill and "FIND_GAPS" in cards.get(skill, {}).get("questions", []) else None
    if skill and skill not in cards:
        print(f"{cid} NO_CARD for {skill}: question unknown, taken as None", flush=True)
    r = m.taste(cmd, subj, W / cid, question=q)
    good = ok(r["verdict"])
    hits += good
    held += good and cid.startswith("N")
    res[cid] = {"skill": skill, "question": q, "verdict": r["verdict"], "sims": r["sims"], "as_predicted": good}
    print(cid, skill or "planted", q or "-", r["verdict"], r["sims"], "as predicted" if good else "NOT as predicted", flush=True)
verdict = "PASS" if hits >= 13 and held >= 5 else "FAIL"
print(f"E28 {verdict}: {hits}/15 as predicted, held-out {held}/6")
(HERE / "results_e28.json").write_text(json.dumps({"verdict": verdict, "hits": hits, "held_out": held, "cases": res,
                                                   "same_at": m.SAME_AT}, indent=1), encoding="utf-8")
