"""Planted twins ride in a living batch unmarked, and rule() scores the judge on them without letting one into the library or
the ledger (Max, 2026-11-15: "mix the sentinels into the next living batch"). Run: python -I -B test_twins.py
Reads the real skill-library to build twins; writes only inside a temp folder; no git, no model."""
import json
import random
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import living as L  # noqa: E402

F2 = L.F2
SN = F2.load_mod("sentinels", HERE / "sentinels.py")
fails = []


def check(desc, ok):
    print(("PASS " if ok else "FAIL ") + desc)
    if not ok:
        fails.append(desc)


with tempfile.TemporaryDirectory() as t:
    T = Path(t)
    sdir, scores, batches, lib = T / "sentinels", T / "sentinel_scores.jsonl", T / "batches", T / "lib"
    batches.mkdir()
    (lib / "lineage-ledger").mkdir(parents=True)
    docs = F2.F.load_index()
    num = SN.plant(2, seed=5, sdir=sdir, pool=SN.soup_kept()[:12])
    check("a planted, unscored set is armed for the next batch", SN.armed(sdir, scores, batches) == num)
    real = [dict(name=f"real-one-{i}", cell=f"c123456789012{i}", d="Use this whenever a test needs a real candidate.", steps=["1. Run `wc -l GRAVEYARD.md`."],
                 reactor="free-play", track="general", object="GRAVEYARD.md", lens="TRIZ | a | b", material="tail", format_fail=None, near_score=12.3, near_flag=False,
                 verified="PASS", check="{'status': 'PASS'}", parents=["a", "b"], matches=["a: x", "b: y"]) for i in range(2)]
    out, twins = SN.inject(real, num, random.Random(1), docs, sdir, F2.decks()["lenses"], F2.facts_all(), set())
    check("inject: both twins ride with the two real candidates", len(out) == 4 and len(twins) == 2)
    tw = [c for c in out if c["name"] in twins]
    check("the twins are dressed like real candidates: cell id shape, a lens, the material tail, a near score, a check text",
          all(re.fullmatch(r"c\d+", c["cell"]) and c["lens"] and c["material"].startswith(" Existing skills near") and c["near_score"] > 0 and c["check"].startswith("{'status'") for c in tw))
    check("the batch carries no mark of which is which", not re.search(r"sentinel|twin|\"kind\"|\"source\"|expect", json.dumps(out)))
    data = dict(n=99, recipe={}, cost=0, writer="test", candidates=out, twins=num)
    (batches / "0099.json").write_text(json.dumps(data), encoding="utf8")
    check("a set carried by an open batch is not armed again", SN.armed(sdir, scores, batches) is None)
    v = {twins[0]: dict(fate="kept", use=2, fas=1, why="looks new"), twins[1]: dict(fate="dead", use=1, fas=0, why="copy of a listed match"),
         "real-one-0": dict(fate="kept", use=2, fas=1, why="fine"), "real-one-1": dict(fate="dead", use=0, fas=0, why="nothing"), "_judge": "test-judge"}
    vf = T / "v.json"
    vf.write_text(json.dumps(v), encoding="utf8")
    L.save = lambda paths, msg: None          # no git from a test
    L.rel = str
    L.BATCHES, L.HERE, L.LIB = batches, T, lib
    F2.LEDGER = T / "ledger.jsonl"
    L.rule(str(vf))
    led = [json.loads(x) for x in (T / "ledger.jsonl").read_text(encoding="utf8").splitlines()]
    check("rule: ledger rows for the real candidates only", sorted(r["name"] for r in led) == ["real-one-0", "real-one-1"])
    check("rule: the kept real candidate became a skill; the kept twin did not", (lib / "real-one-0").is_dir() and not (lib / twins[0]).exists() and not (lib / twins[1]).exists())
    vfile = json.loads((batches / "0099.verdicts.json").read_text(encoding="utf8"))
    check("rule: the saved verdicts hold the real candidates only", set(vfile) == {"real-one-0", "real-one-1", "_judge"})
    rows = [json.loads(x) for x in scores.read_text(encoding="utf8").splitlines()]
    check("rule: the judge was scored 1 of 2 and the kept twin named, with the batch number", len(rows) == 1 and rows[0]["hits"] == 1 and rows[0]["total"] == 2
          and rows[0]["kept_twins"] == [twins[0]] and rows[0]["judge"] == "test-judge" and rows[0]["batch"] == 99)
    lv = [json.loads(x) for x in (T / "living_verdicts.jsonl").read_text(encoding="utf8").splitlines()]
    check("rule: living_verdicts rows for the real candidates only", sorted(r["id"] for r in lv) == ["real-one-0", "real-one-1"])
    check("a scored set is not armed again", SN.armed(sdir, scores, batches) is None)
print("SELFTEST " + ("PASS" if not fails else f"FAIL ({len(fails)})"))
sys.exit(1 if fails else 0)
