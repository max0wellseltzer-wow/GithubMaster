---
name: skill-retire
description: Take one skill out of the library safely by folding it into a host skill - archive the old folder, move its tool files into the host under the same names (refusing on any name collision), append a "## capability (merged from old)" section, add the old description's trigger phrases to the host's YAML-safe one-line description, repoint every reference to the old name across the library's SKILL.md and .py files, verify with skill-finder that the old description now routes to the host at rank 1, list (never edit) mentions of the old folder in repo tools/ and hooks given with --also and refuse to apply while any exist, then remove the old folder; dry run by default. Use this whenever Max asks to merge, fold, retire, cull, deduplicate or remove a skill, after skill-foundry or metaphor-to-algorithm says FOLD INTO X, or when collision-registry or wave-yield shows two skills doing one job. Pairs with skill-foundry, skill-finder, skill-health, wave-yield, lineage-ledger and collision-registry.
---

# skill-retire

Reverses **skill-foundry**. Angle flip: skill-foundry looks at the library from outside a new skill and asks whether that skill may be born; skill-retire looks at it from inside an existing skill and asks how to take it out so that nothing that pointed at it breaks.

It automates the fold that was done by hand on 2026-10-15/16 (broadcast-spawn "merged from partheno", diff-patch "merged from stale-patch-apply", library-vitals x3, and others). The hand folds kept missing the same things: a stale `sys.path` sibling import, a description that no longer matched what the merged section did, and a check that the old trigger words still found anything.

1. **Pick the host.** Use the skill that skill-finder ranks next for the old skill's description, or the FOLD target named by metaphor-to-algorithm or skill-foundry.
2. **Dry run.** `python retire.py OLD HOST`. Read every REPOINT line, because a mention of the old name inside a sentence is repointed too. Choose a `--capability` heading that says what the merged section does.
3. **Apply.** `python retire.py OLD HOST --capability "..." --apply`. Then run `skill_health --only HOST,<repointed skills>`, and record the death in lineage-ledger (operator `skill-retire`).

## The tool (ships with this skill)

`retire.py` is pure stdlib plus skill-finder's `find_skill` (load and search). Its selftest runs 12 checks on a synthetic temp library and never touches the real one.

```
python retire.py adf-test hurst                         # dry run: every planned change printed, nothing touched
python retire.py OLD HOST --capability "Stationarity test" --apply [--root DIR] [--archive DIR]
from retire import retire, Refused
retire(old, host, root, archive_root, capability=None, dry_run=True)   # -> plan, refs, archive, new_desc, verified, done
python retire.py --selftest
```

The order is archive, move, repoint, section, describe, verify, remove. The routing check runs once in memory before anything is written: if the old description would not route to the host, the call raises `Refused` and touches nothing. The check runs again on disk after the writes, and only a pass removes the old folder. If that second check fails, the old folder is kept and the archive path is printed. The default `--root` is the library this skill lives in, and the default `--archive` is `skills_archive` next to it, as `<date>_retired_<old>`.

Exit codes: 0 planned or done, 1 refused, 2 bad args.

## Uses and limits

- Repointing is a whole-word text replace (`tide-clock` matches, `tide-clock-pro` does not). It cannot tell "pairs with old" from "split out of old", so read the dry-run list. A mention inside the host's own SKILL.md becomes a self-reference, so edit that line by hand.
- Only SKILL.md and .py files are repointed. Memory notes, LINEAGE.jsonl, receipts and repo copies keep the old name, and that is correct for history. Sync a repo copy by landing it (skills-are-global).
- The routing check uses skill-finder's TF-IDF ranking, not the live harness router. Rank 1 there is necessary, not proof.
- Moved tools keep their file names. A tool that imports a sibling from its own old folder by path works only once that `sys.path` line has been repointed, which the dry run lists.
- **Code outside the library can name the old folder too** (a repo's `tools/`, `.git/hooks`, `.claude/hooks`). Pass each with `--also DIR`: every hit is an `OUTSIDE` line, never edited, and `--apply` refuses while any exist unless `--outside-ok` (use it only after those files are fixed or you have said why they are safe). Real read-only run 2026-10-24: `OUTSIDE  C:/Autotrade/tools/landing_guard.py:9  markers   every tracked text file, scanned with conflict-marker-gate's rule ...` (4 lines; the file now has a fallback list).

## Scars
- 2026-10-24 (session cd78402b, L11510-L11528): conflict-marker-gate had been folded into precommit-bundle (repo commit ff400b9, "15 merged-away removed"), but the repo's `tools/landing_guard.py` still loaded `.claude/skills/conflict-marker-gate/marker_gate.py`. The pre-push hook printed "LANDING_GUARD CANNOT VERIFY" and the push failed until the path was found by hand. Fix: `--also C:/Autotrade/tools --also C:/Autotrade/.git/hooks` on every fold of a skill that ships a tool.
