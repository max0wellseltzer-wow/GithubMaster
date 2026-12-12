---
name: chain-fork-guard
description: Before merging, landing or pulling anything, find the append-only and hash-chained records (*.chain.jsonl, DECISIONS.md, errata.md, progress.txt, MAX_PROMPTS_*) that BOTH sides extended - including entries the live checkout appended on disk but never committed - and send the incoming side's extra chain entries to an archive file instead of into the chain. Use before merging a cloud or wip branch, before `git pull` / fast-forwarding C:\Autotrade, when a landing touches shared/, when a pull refuses with "local changes would be overwritten" on a chain file, and whenever a merge "just worked" on a chain. Ships scripts/fork_check.py (reads git and disk; never writes a chain).
---

# chain-fork-guard

A hash chain cannot be merged. Each entry carries the hash of the one before it, so two histories that grew from
the same entry are two different chains, and a union of their lines is a corrupt third one. On 2026-10-13 the
tv-lens merge brought 6 cloud-written entries into `shared/packets.chain.jsonl` on main. The live checkout had
meanwhile appended 30 entries of its own on disk, uncommitted, as the tools do. Between commits the history
looked clean (the branch's +6 were "one-sided"), so git merged without complaint. The fork only appeared when the
live checkout could no longer fast-forward. tv-guard rightly blocks any write to a *.chain.jsonl, so the repair had
to go to Max as a script.

## The procedure

1. **Before merging a branch:**
   `python .claude/skills/chain-fork-guard/scripts/fork_check.py --repo <clone> --target origin/main --branch <branch>`
2. **Before landing into, or pulling into, the live checkout**, compare against its DISK, not its HEAD:
   `python .claude/skills/chain-fork-guard/scripts/fork_check.py --repo C:/Autotrade --target HEAD --branch origin/main --live C:/Autotrade`
3. **Read each kind:**
   - `CHAIN_FORK`: do not merge that file. The side that owns the chain keeps it (the live machine's chain is the
     record of what ran here). The other side's extra entries go to an archive:
     `--archive plans/from_cloud_branches` writes `<stem>.fork-<branch>.jsonl`, never a `*.chain.jsonl`. Commit
     that archive file, then make the merge take the owner's version of the chain. If the chain on main is already
     forked, the repair edits a chain: write a script for Max to run with `!`. Never bypass tv-guard.
   - `REWRITE`: a side changed or deleted lines that existed at the base. Append-only was broken (or files were
     deleted, like the undecided `ideas/` moves). Stop and find out who and why before anything lands.
   - `TEXT_FORK`: both sides appended to a text record. Union by order only; DECISIONS.md goes through
     decision-renumber, progress.txt and tests.json through `tv_core.land` (union-merge).
   - `ONE_SIDED`: a normal append.
4. **Say it in the landing report**: which chains forked, how many entries were archived where, and what Max must run.

## Rules
- The chain is never "fixed" by editing lines, re-hashing or concatenating. Entries move only into an archive file.
- A clean `git merge` is not evidence. Run the check, and with `--live` whenever the live checkout is involved.
- Tools that append to chains locally (registry, writer, packets, cadence) make the live checkout diverge every
  day. Expect ONE_SIDED on those files, and treat a CHAIN_FORK as normal-but-blocking, not as a surprise.

## Tests and real run
`python -m pytest -q .claude/skills/chain-fork-guard/scripts/test_fork_check.py` (8 tests, each on a throwaway git
repo): a fork with the archive written and the chain byte-identical, a one-sided append, a rewrite, a text fork,
identical entries on both sides, archive names, a bad ref, and live mode seeing uncommitted appends that commits
alone hide. Real run, 2026-10-13, `--live C:/Autotrade` vs origin/main: `CHAIN_FORK shared/packets.chain.jsonl
(target +30, branch +6)`, plus REWRITE for the two uncommitted `ideas/` deletions. Exit 1, as it should be.

Related: decision-renumber (DECISIONS.md), merge-cloud-branch, land-a-change (incl. land.py).

Selftest: `python scripts/fork_check.py --selftest` (hermetic: pure checks + one temp git repo; PASS/FAIL per check).

## See also (resolving the TEXT_FORK side) - added 2026-10-16
- precommit-bundle resolves TEXT_FORK files (progress.txt, errata.md with id renumbering, tests.json) as ours-then-theirs, CRLF-safe; it refuses *.chain.jsonl on purpose, so CHAIN_FORK stays with this skill.
