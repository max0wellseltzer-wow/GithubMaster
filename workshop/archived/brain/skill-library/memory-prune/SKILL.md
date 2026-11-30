---
name: memory-prune
description: Decide what a memory folder should FORGET - read the *.md memories and the MEMORY.md index and return a read-only REVIEW list with a reason per item - index lines to missing files, memories no index line loads, dangling [[links]], absolute paths and --flags/functions that no longer exist on disk, memories marked SUPERSEDED/REMOVED/CLOSED or replaced by a sibling, same-topic files with different versions or dates, and near-duplicate memories. It never deletes or edits. Use this whenever Max asks to clean up, audit, prune or trust the memory folder, when a memory looks stale or contradicts another, or before relying on an old memory to make a decision. Pairs with memory-gate, skill-retire, sunk-cost-check and session-ledger.
---

# memory-prune

Reverses **memory-gate**. Angle flip: memory-gate looks at the PC from the job forward and decides what may be held in memory (save and run when there is room); memory-prune looks at what memory already holds, from the present backward, and decides what should be let go.

A memory that is wrong is worse than none: a fresh session loads it and acts on it. Rot comes in a few recognisable shapes - an index line nobody updated, a file nobody indexed, a rule that a later rule removed but whose index hook still reads as live, a path that was deleted, two files saying the same thing. This tool finds those shapes and says why for each one. Whether to forget is Max's call (or the session's under D69 for its own notes); the tool only proposes.

## The tool (ships with this skill)

`memory_prune.py` - pure stdlib (plus skill-finder's tokenizer), read-only, selftest 10/10:

```
python memory_prune.py <memory_dir> [--dup 0.5] [--top 40] [--also-names <skills_dir>]
python memory_prune.py <memory_dir> --cost   # tokens per session + which index lines are trimmable
python memory_prune.py --selftest      # planted rot in a temp folder; proves the folder bytes are unchanged
from memory_prune import scan, render  # scan(folder) -> {items:[{kind, files, reason}], counts, paths_checked, paths_unchecked}
```

Kinds: `index-missing-file`, `unindexed-file`, `dangling-link`, `missing-path`, `missing-symbol`, `superseded`, `same-topic`, `near-duplicate`. `--also-names` makes subfolder names of another folder (e.g. the skills folder) valid `[[link]]` targets, since memories often link skills.

The index reader takes every `[Title](file.md)` link on a bullet line, not just the first: MEMORY.md packs two or three per line (`- [A](a.md) · [B](b.md) — hook`), and reading one per line made the 2026-10-24 survey report 25 `unindexed-file` items that were all indexed. The hook (text after the last link) is shared by that line's links, for the `superseded` check and `--cost`.

## Cost: "is memory using up tokens?" (Max, 10-19)

Answer with `--cost`, not a guess. Only `MEMORY.md` loads every session (on 10-19 it was 44 lines, ~1,780 tokens, cached after the first message); the other files cost nothing until opened. Trimmable lines are index lines whose own hook opens with a dead status (`D72: SUPERSEDED by v3`, `CLOSED: ...`). A hook that only mentions another rule being removed (`D70 REMOVED (D160)...`) is live and is not counted. The first draft searched whole files for REMOVED and wrongly flagged 3 live memories. Trimming when asked: move the file to `memory/archive/` (it no longer loads) and delete its index line; write the index back as UTF-8 **without** a BOM, because PowerShell 5.1's `Set-Content -Encoding utf8` adds one and the first line then stops parsing.

## Uses and limits

- **Read-only by construction.** Every file is opened for reading; the selftest hashes the folder before and after. Acting on the list (delete, merge, rewrite an index hook) is a separate, deliberate step.
- **Honest about what it could not check.** Paths are checked only when they resolve to an absolute path (`C:\...`, `/c/...`, `~/...`). Bare `name.py` tokens, templated names (`MAX_PROMPTS_<date>.md`), unmounted drives and paths cut ambiguously at a space are counted as unchecked, not guessed. A path on a line that already says "deleted/removed/gone" is not flagged.
- `missing-symbol` only checks a `--flag` or `func(` that sits on the same line as an existing absolute `.py` path, against that file. Symbols named elsewhere are not checked.
- `superseded` reads the description, the first lines of the body and the index hook. It means "check whether this still belongs in the index", not "delete it": history memories (design-rules-v2) are legitimately kept.
- `near-duplicate` is token Jaccard on the body (default 0.5). Paraphrased duplicates with different words are missed.
