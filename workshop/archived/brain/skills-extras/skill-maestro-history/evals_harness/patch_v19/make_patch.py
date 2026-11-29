"""Build the v19 patch for maestro.py WITHOUT touching the live file (a peer session is editing it): copy it, apply two
exact-string edits to the copy, write a unified diff and the patched copy beside this script.

 (a) evaluate(): infer the operations per probe exactly as score() does with think_first = no, so the eval measures
     the ranking that runs (lib.concept_per was never set in eval: the concept reading, weight 2.0, was invisible to
     every eval number). `--no-infer` measures without it, so the reading's own effect is one paired compare away.
 (c) findable_v17(): the "no negative trigger" hint fired on 739 of 741 skills (every description over 150 chars),
     so it carried no information. Now it fires only when the skill's own first sentence is outranked by a survey
     look-alike (cards/tested.jsonl overlaps), and it names that neighbour: "Not for <its job> (use <neighbour>)".
"""
import difflib
import shutil
import sys
from pathlib import Path

SRC = Path.home() / ".claude" / "skills" / "skill-maestro" / "maestro.py"
HERE = Path(__file__).resolve().parent
snap = HERE / "maestro_snapshot.py"
out = HERE / "maestro_patched.py"
shutil.copyfile(SRC, snap)
text = snap.read_text(encoding="utf-8")

EDITS = [
    # (a) evaluate(): signature + per-probe inference
    (
        "def evaluate(lib: Library, st: State, probes: Path, fused: bool = True) -> dict:\n"
        "    rows = [ln.split(\"\\t\") for ln in probes.read_text(encoding=\"utf-8\").splitlines()\n"
        "            if ln.strip() and not ln.startswith(\"#\") and \"\\t\" in ln]\n",
        "def evaluate(lib: Library, st: State, probes: Path, fused: bool = True, infer: bool = True) -> dict:\n"
        "    rows = [ln.split(\"\\t\") for ln in probes.read_text(encoding=\"utf-8\").splitlines()\n"
        "            if ln.strip() and not ln.startswith(\"#\") and \"\\t\" in ln]\n"
        "    vocab = load_vocab() if (infer and fused and not THINK_FIRST and WEIGHTS.get(\"concept\")) else {}   # v19: as score() does with think_first = no\n"
        "    mechs_in = {n: m for n, m in load_mechanisms().items() if n in lib.desc} if vocab else {}\n",
    ),
    (
        "    for prompt, ok in rows:\n"
        "        good = {x.strip() for x in ok.split(\",\")}\n"
        "        f = lib.search(prompt, POOL)\n"
        "        ranked_all = lib.fused(prompt) if fused else f\n",
        "    for prompt, ok in rows:\n"
        "        good = {x.strip() for x in ok.split(\",\")}\n"
        "        f = lib.search(prompt, POOL)\n"
        "        lib.concept_per = []\n"
        "        if vocab:                                          # v19: the inferred-operations concept reading, as score() runs it\n"
        "            ops = infer_tags(prompt, vocab, lib.fs._tokens, k=3)\n"
        "            cons = parse_concepts(\"; \".join(f\"{t}: {prompt[:200]}\" for t, _, _ in ops), vocab, lib.fs._tokens) if ops else []\n"
        "            lib.concept_per = concept_scores(cons, mechs_in, lib.fs._tokens) if cons else []\n"
        "        ranked_all = lib.fused(prompt) if fused else f\n"
        "        lib.concept_per = []\n",
    ),
    (
        "    return {\"n\": len(rows), \"probes\": probes.name, **{k: f\"{v}/{len(rows)}\" for k, v in hits.items()},\n"
        "            \"vec\": [int(bool(set(d[\"good\"]) & set(d[\"m\"]))) for d in detail], \"_detail\": detail}\n",
        "    return {\"n\": len(rows), \"probes\": probes.name, **{k: f\"{v}/{len(rows)}\" for k, v in hits.items()},\n"
        "            \"inferred\": bool(vocab),                        # v19: whether the concept reading ran (as in a real score)\n"
        "            \"vec\": [int(bool(set(d[\"good\"]) & set(d[\"m\"]))) for d in detail], \"_detail\": detail}\n",
    ),
    (
        "        res = evaluate(lib, st, probes, fused=\"--plain\" not in flags)\n",
        "        res = evaluate(lib, st, probes, fused=\"--plain\" not in flags, infer=\"--no-infer\" not in flags)   # v19\n",
    ),
    (
        "FLAGS = (\"--graph\", \"--pool\", \"--json\", \"--plain\", \"--quick\", \"--keywords-only\", \"--full\", \"--custom-only\", \"--auto\", \"--no-ledger\", \"--misses\",\n",
        "FLAGS = (\"--graph\", \"--pool\", \"--json\", \"--plain\", \"--quick\", \"--keywords-only\", \"--full\", \"--custom-only\", \"--auto\", \"--no-ledger\", \"--misses\", \"--no-infer\",\n",
    ),
    # (c) findable_v17(): the negative-trigger hint becomes specific
    (
        "    if not NEG_TRIGGER.search(d) and len(d) > 150:\n"
        "        fixes.append(\"no negative trigger ('not for ...', 'does not apply when ...'): one clause saying when NOT to use it \"\n"
        "                     \"cuts misfires on neighbouring tasks\")\n",
        "    if not NEG_TRIGGER.search(d):                      # v19: only when a survey look-alike outranks it for its own words\n"
        "        try:\n"
        "            over = [o for o in (load_tested().get(name) or {}).get(\"overlaps\", []) if o in lib.desc and o != name]\n"
        "        except Exception:  # noqa: BLE001\n"
        "            over = []\n"
        "        if over:\n"
        "            first_ = re.split(r\"(?<=[.!?])\\s\", d.strip(), maxsplit=1)[0]\n"
        "            probe_ = \" \".join([w for w in lib.fs._tokens(first_) if w not in META][:8]) or name.replace(\"-\", \" \")\n"
        "            ahead = []\n"
        "            for r in lib.fused(probe_)[:12]:\n"
        "                if r[\"name\"] == name:\n"
        "                    break\n"
        "                if r[\"name\"] in over:\n"
        "                    ahead.append(r[\"name\"])\n"
        "            if ahead:\n"
        "                fixes.append(f\"no Not-for clause, and {', '.join(ahead[:2])} (a survey look-alike) outranks it for its own first \"\n"
        "                             f\"sentence: add one clause 'Not for <{ahead[0]}'s job> (use {ahead[0]})' so the two stop claiming the same words\")\n",
    ),
]

missing = [i for i, (old, _) in enumerate(EDITS) if text.count(old) != 1]
if missing:
    for i in missing:
        print(f"EDIT {i}: found {text.count(EDITS[i][0])} time(s), need exactly 1")
    sys.exit(2)
patched = text
for old, new in EDITS:
    patched = patched.replace(old, new, 1)
out.write_text(patched, encoding="utf-8")
diff = difflib.unified_diff(text.splitlines(keepends=True), patched.splitlines(keepends=True),
                            fromfile="a/.claude/skills/skill-maestro/maestro.py", tofile="b/.claude/skills/skill-maestro/maestro.py")
# introspect.py: its "altered switches the readings off" check zeroes raw/body/network/meaning; the concept reading now
# runs in eval too (as in a real score), so the check must zero it as well or the inferred concepts still rank.
ISRC = SRC.parent / "introspect.py"
itext = ISRC.read_text(encoding="utf-8")
I_OLD = '        with altered(lib, st, {"WEIGHTS": {"raw": 0.0, "body": 0.0, "network": 0.0, "meaning": 0.0}}):\n'
I_NEW = '        with altered(lib, st, {"WEIGHTS": {"raw": 0.0, "body": 0.0, "network": 0.0, "meaning": 0.0, "concept": 0.0}}):   # v19: eval infers concepts\n'
if itext.count(I_OLD) != 1:
    print(f"introspect.py: the altered check line was found {itext.count(I_OLD)} time(s), need 1")
    sys.exit(2)
ipatched = itext.replace(I_OLD, I_NEW, 1)
(HERE / "introspect_patched.py").write_text(ipatched, encoding="utf-8")
idiff = difflib.unified_diff(itext.splitlines(keepends=True), ipatched.splitlines(keepends=True),
                             fromfile="a/.claude/skills/skill-maestro/introspect.py", tofile="b/.claude/skills/skill-maestro/introspect.py")
(HERE / "maestro_v19_evaluate_findable.diff").write_text("".join(diff) + "".join(idiff), encoding="utf-8")
print(f"snapshot {snap.name} -> patched {out.name} + introspect_patched.py; diff maestro_v19_evaluate_findable.diff ({len(EDITS) + 1} hunks)")
