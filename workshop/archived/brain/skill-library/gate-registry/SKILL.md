---
name: gate-registry
description: Keep a registry of gates (checks, guards, refusals) in which a gate counts as ARMED only after a recorded proof - in a temp copy it passed on clean input AND went red on one planted fault - stamped with the sha256 of its source files, so any later edit makes it STALE; also reports DUD (stayed green on the fault), BROKEN (red on clean input), MISSING-PLANT and AMBIGUOUS-PLANT, and `require` lets a check script refuse to run behind an unproven gate. Use this whenever a new gate, guard, validator or refusal is written, before a gate is cited as protection, when Max asks "can this gate even fail?", "which of our guards are proven?", "is that check still the one we tested?", and in a session-close audit of the guards. Pairs with plant-the-bug and mutation-audit.
---
# gate-registry

Catalogue name: `pollinate-plant-the-bug` (row 2 of CATALOG_JUDGED.md, 2026-10-16).

## The problem
On 2026-10-16 the catalogue judgement listed "gates that cannot fail" as a high-value hole: plant-the-bug and
mutation-audit can prove one gate at one moment, but nothing RECORDS which gates were proven, and nothing notices
when the gate's code changes after the proof. library-vitals tracks this for skills only. The ground-truth note of
2026-10-10 says only the hourly job runs and its guards were never tested live. A gate that was never seen red is
a decoration; a gate proven before an edit is a different gate.

## Procedure
1. `add` each gate: its root folder, the command that runs it (exit 0 = pass), the source files that ARE the gate,
   and one planted fault (file, exact old text, new text) that the gate must catch. Pick the fault the gate exists
   for (a duplicate row, a future timestamp, a banned host), not a syntax error.
2. `prove` it. The tool copies the root to a temp dir (never edits the real one), runs clean, plants, runs again.
3. Act on the verdict: ARMED -> it may be cited. DUD -> the gate does not see its own fault; fix the gate.
   BROKEN -> it fails on clean input; fix it before anything else. MISSING-/AMBIGUOUS-PLANT -> the old text is
   absent or occurs more than once; make it unique.
4. Put `require` in front of anything that relies on a gate. After any edit to the gate's sources it is STALE
   until proven again.

## The tool (example output is illustrative, not a recorded run)
```
python gate_registry.py add gates.json no-dup-ticks --root REPO --cmd "python check_ticks.py data" --sources check_ticks.py --plant-file data/ticks.csv --old "2026-10-15T10:00" --new "2026-10-15T09:00"
python gate_registry.py prove gates.json            -> no-dup-ticks  ARMED  clean_rc=0 planted_rc=1 plant_count=1
python gate_registry.py status gates.json           -> one line per gate + "ARMED k/n"; exit 1 unless all ARMED
python gate_registry.py require gates.json no-dup-ticks
python gate_registry.py --selftest
```
The source hash ignores CRLF vs LF, so a checkout on another OS does not mark a gate STALE.

## Proof
Selftest 11/11: a real duplicate gate is ARMED; an always-green gate is DUD; absent and triple plant text are
MISSING-PLANT and AMBIGUOUS-PLANT; a gate red on clean input is BROKEN; the real root is untouched; a CRLF-only
rewrite stays ARMED; an edited source goes STALE; status exits 1 when a gate is not armed.
Planted 4, caught 4 (DUD verdict forced to ARMED, ambiguous plant accepted, STALE check skipped, CRLF not normalised).

## Pairs with
plant-the-bug (plants many faults in tests), plant-ledger (a ratchet on planted-bug kills per test suite; this skill instead certifies each GATE and expires the certificate when the gate changes), mutation-audit (kill rate of a selftest), module-rent (which ARMED
gates ever catch anything in real runs), brood-parasite-check (the same idea against a real job's input), swiss-cheese.

## Provenance
- skill-foundry dry run 2026-10-16: `gate-registry: PASSES ALL GATES` (finder top hit plant-the-bug norm 0.31 vs 0.6; metaphor BUILD; no collision).
- Source: CATALOG_JUDGED.md row 2; CROSS_POLLINATION_SKILLS_2026-10-13.md line 27 (`pollinate-plant-the-bug`, KEEP).
