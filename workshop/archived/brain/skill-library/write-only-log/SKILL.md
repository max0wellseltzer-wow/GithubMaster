---
name: write-only-log
description: Scan a code tree with ast for every file it appends or writes to (open in a or w mode, write_text, write_bytes, Path.open in a mode), resolve the path literals, search the code for any reader of each path and flag the logs and ledgers nobody reads with their size on disk. Use this whenever Max asks why we log something, which logs or ledgers are dead weight, or what files a tree writes that no code ever reads back. Pairs with vestigial, built-not-wired and log-lens.
---

# write-only-log

Mined evidence: Max asked "why do we need to log our skills any way?" A log earns its place only when something reads it. This tool finds every file that a tree's code writes and looks for code that reads each one back. Files with no reader are flagged, along with what they cost on disk.

## The tool (ships with this skill)

`write_only_log.py` is pure stdlib (ast). Selftest has 10 checks, including:
- a planted ledger with no reader, which shows as WRITE-ONLY with its 1234 bytes on disk;
- a path imported from another module;
- a parameter path bound at an imported call site;
- an unparseable file and a missing tree, both refused.

```
python write_only_log.py TREE                     # WRITE-ONLY and MENTIONED rows
python write_only_log.py TREE --all               # also READ, UNRESOLVED, TEMP rows
python write_only_log.py TREE --data-root DIR --include-tests --json
python write_only_log.py --selftest
```

- **Writes it sees**: `open(P, 'a'|'w'|'x')`, `io`/`codecs.open`, `P.open('a'|'w')`, `write_text`, `write_bytes`, and the logging `FileHandler` family.
- **Reads it sees**: `open(P)`, `P.open()`, `read_text`, `read_bytes`, any `read*` or `load*(P)` call, and `glob` / `rglob` patterns.
- **Path resolution**:
  - literals, f-strings (each hole becomes `*`), `/` and `+`, and `Path(...)` or `os.path.join(...)`;
  - `with_suffix` and `joinpath`;
  - names from the enclosing function and from the module;
  - a name defined once at module level anywhere in the tree (covers `from config import LOG`).
  - One hop: a write through a bare function parameter is bound at the call sites that can see that function.
- **Statuses**:
  - **READ**: a reader matches the file's basename, globs included.
  - **MENTIONED**: no resolved reader, but the basename appears elsewhere in the code, such as `.bat`, `.ps1`, `.sh`, `.js` or `.html` files, or in a non-defining literal. It may be read indirectly.
  - **WRITE-ONLY**: no reader and no mention.
  - **UNRESOLVED**: the path could not be resolved to a name.
  - **TEMP**: `*.tmp`, `.part` or `.lock` files.
- **Size on disk**: it stats the files whose names match, and never opens data files.

Real runs, 2026-10-16, both read-only:

| Tree | .py files | Time | READ | WRITE-ONLY | MENTIONED | UNRESOLVED | TEMP |
|---|---|---|---|---|---|---|---|
| ~/.claude/skills | 833 | 26 s | 76 | 7 | 3 | 85 | 2 |
| C:\Autotrade | 2296 | ~4 min, mostly the size walk over 669k files | 191 | 4 | 1 | 193 | 15 |

- **~/.claude/skills**: no skill ledger or log is write-only. LINEAGE and similar files have readers, so the answer to Max's question is "they are read". The 7 write-only hits are plugin office-script scratch files, hook-preflight's `preflight_note.txt`, a trap-street fixture and union-resolve's `gitconfig`, which git itself reads.
- **C:\Autotrade**: the write-only files are `check_anti.out` (2 files, 496 B) and `check_compounds.out` (238 B) in plans/beyond_the_plan_2026-10-13, tv-core's `*.sealing`, and `gitconfig`. `pyne_worker.log` (tv-screener runner, append) is MENTIONED only: nothing in the code reads it, and the copy on disk is 0 bytes.
- **No large dead log found.** The tree's logs and ledgers are read back.

## Uses and limits

- "No reader in code" is not "nobody reads it". Humans, git, a scheduled task or an external tool may read the file. Check each WRITE-ONLY row before deleting anything, and never delete a ledger on this tool's word alone.
- About half of all write sites stay UNRESOLVED: paths built from CLI args, loop variables or attributes, and parameters more than one hop away. Those files are neither cleared nor flagged. `--all` lists them.
- Readers are matched on basename only. Two different files with the same name in different folders look like one.
- Writes inside `_selftest` or `test_*` functions and test files are skipped unless `--include-tests` is given.
