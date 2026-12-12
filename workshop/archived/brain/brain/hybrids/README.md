# Hybrids: a brain file crossed with something from outside the brain

A hybrid is one file in this folder: the record of one cross between a brain file (Parent A) and something that is
not in the brain (Parent B: a paper, a page, a video, another repo), bred by one named operator, judged by a measured
vigor, and counted as KEEP only while it is expressed somewhere in Autotrade. It is the fifth way an idea reproduces,
beside bud, cross, clone and compost in `../ideas/2026-10-27_how-ideas-reproduce.md`: those four stay inside the
brain; uptake brings material in from outside. One file per cross, named `YYYY-MM-DD_<slug>.md`, like `ideas/`.

## Why a kind of its own, and where its rules come from

The first hybrid (`2026-11-05_uptake.md`) was bred from the bdelloid rotifers: tiny freshwater animals that dry out
completely, come back when wet, and carry 8 to 14 percent foreign genes taken from bacteria, fungi and plants. Three
of their habits became the rules of this folder, because each one answers a clash the brain's own reproduction note
could not:

1. **Periphery, never the core.** Their foreign genes sit at the chromosome ends with the mobile elements, away from
   the gene-rich core. A hybrid lives here, at sleep tier L2 (read when needed, by the `brain/**/*.md` line of
   `_sleep/sources.txt`), never in `_me/`, never in a file a session loads at start. Material from outside gets no
   authority from being inside the brain; the brain-memory research (`../library/research-2026-11-02/brain-memory.md`,
   section 8) found that auto-loaded files carry the most poisoning risk.
2. **Uptake happens at repair.** They take DNA in while mending the breaks that drying out caused. A brain file is bred
   with the outside when it is still, dormant or ripe (sleep's STILL and DORMANT lists, pulse's RIPE line), not while
   it is fresh and still changing.
3. **Kept only if expressed.** About 80 percent of their foreign genes are working enzymes, and under attack those
   genes are switched on twice as often as the rest. A hybrid is KEEP only with a receipt of where the child did work
   in Autotrade. Without one its Status says so (UNTESTED or STERILE), and the file stays: nothing in the brain is
   deleted, and a failed cross is a finding.

## The shape (`check.py` enforces it)

| part | what it must hold |
|---|---|
| title | `# Hybrid: <child> = <parent A> x <parent B> [<operator>]` |
| `Status:` | KEEP, STERILE, DEPRESSION, MIMICRY (cross-breed's verdicts) or UNTESTED (vigor never measured) |
| `Born:` | date, session, whose words asked for the cross, quoted verbatim, and who chose (Max or Claude) |
| Parent A (the brain file) | its path in backticks and its sha256 (12 hex or more). If the file changes later the check says STALE: the parent moved under the hybrid, re-read it |
| Parent B (from outside) | plain words on what it is, then every source as its own bullet (wrapped onto indented lines if long) with an http link and an evidence tag: `[read]` the page was read, `[abs]` abstract or search excerpt only, `[sec]` secondary or vendor claim |
| Operator | one of cross-breed's table (crossover, mediant, heterosis, pollination, grafting, conjugation or horizontal transfer, reassortment, symbiogenesis, meiosis), and the brain's cross rule applied: the goal of one parent, the hardest limit of the other |
| Where the parents clash | a table of the invariants the two parents disagree on and the child's answer to each (the chimera skill names them) |
| The child | what it claims or adds; never an average, never a copy of a parent |
| Vigor | the metric, each parent's score, the child's score, the command that produced them, a `verdict:` line that agrees with Status, and what is still owed |
| Expression | where the child did work in Autotrade; required for KEEP |
| Lineage | the exact line added to `../_lineage.md`; the check refuses a line that is not really there |
| What it still does not do | plain words |

The sections come in that order. `python brain/hybrids/check.py` reads every hybrid and prints OK or the problems;
`python brain/hybrids/check.py new <slug>` writes a template that fails the check until it is filled in;
`python brain/hybrids/check.py --selftest` shows a good file passing and nine planted bugs each going red.

## How to breed one

1. Pick the brain parent from pulse's RIPE line or sleep's still and dormant lists, not a fresh note.
2. Find the outside parent and tag every source as you go; the tag says how far the number was checked.
3. `python brain/hybrids/check.py new <slug>`, then fill the template.
4. Pick the operator with `skill-library/cross-breed/breed_plan.py`, name the clashes with
   `skill-library/chimera/chimera.py`, measure the vigor (`breed_plan.vigor(a, b, child)`), write the line into
   `../_lineage.md`, and give the parent note one line pointing at its child.
5. `python brain/hybrids/check.py` must print OK before the hybrid is committed.

## What the check does not do

It checks shape, not truth: a wrong number under a correct tag passes. It does not run the vigor measurement; it only
asks that one was written. It does not decide whether a hybrid was worth its cost; that is the field test every hybrid
owes, written in its Vigor section with a date.

## Born

2026-11-05, at Max's request, as the first new kind of brain file with a written shape and a checker. Its birth line
is in `../_lineage.md`; its first instance is `2026-11-05_uptake.md`; the Skill Maestro run that picked the breeding
skills is 3396494d11 in `../../shared/skill-maestro/ledger.jsonl`.
