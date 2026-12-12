---
name: precommit-bundle
description: One fast git pre-commit gate over the STAGED files only - conflict markers in staged blobs, test functions missing from tests.json, tests.json entries whose test was left out of the commit, ruff on staged .py, generated files (WORKSTATION.json, llms.txt counts) not restaged with their sources, and optionally "the index tree is the tree the last green check ran on". Under a second on a real repo. Ships pre_commit.py with a hook shim it prints but never installs. Use this whenever you commit in C:\Autotrade or a submodule, before a landing, after a red check caused by a missed registration or lint line, and when Max asks how to stop the follow-up commits. Also (formerly conflict-marker-gate) - "Refuse a commit whose staged files still hold merge-conflict markers (<<<<<<<, |||||||, >>>>>>>, and ======= only inside a hunk), reading the staged blobs rathe". Also (formerly append-only-union-resolve) - "Resolve merge conflicts in add-only files (progress.txt, errata.md, tests.json, MAX_PROMPTS_*, any ledger) by keeping both sides and never editing a line".
---
# precommit-bundle

## The problem
Mining all 1,181 commits (root + 11 submodules, 2026-10-16) found about 40 follow-up commits that a staged-files
gate would have stopped: 18 "tests.json registration after the fact", 12 "red check" follow-ups, 7 lint follow-ups,
11 "Records for ..." regenerations. tv-screener 1f55eb6 "tests: the MFI cancelling-sums case (registered in
tests.json earlier; the file change was left out of the commit)"; 2dafa5d "tests.json: register the parametrized
ids"; root "W3 landing follow-up: errata E77 and tests.json registration of the 3 blocked-null tests"; 2198f8c "Fix
the red check behind 2a28f9b"; "calendar_facts: lint follow-up on landing"; tv-tests c970f73 "sort imports". Each
one was a pen hold, a check run (minutes to 1.5 h for check_all) and a push. Replaying commit 5c6ade9 through this
tool BLOCKS it, naming the cancelling-sums test that 1f55eb6 later had to add.

## Procedure
1. Before `git commit` (or as the hook, once Max installs it): `python pre_commit.py --repo <repo>`.
2. MARKERS: resolve, restage (precommit-bundle for ledgers). TESTS: register the named functions, or stage
   the test file the new tests.json entries point at. Parametrized ids are still checked by the project's
   tests/test_tests_json.py (land-a-change step 3) - this gate checks base names only.
3. LINT: fix and restage; SKIP means ruff is not installed - run the project's lint by hand.
4. GENERATED: rerun the generator and stage its output. Put the repo's rules in `.precommit_bundle.json`
   (`{"generated": [{"sources": "tests.json", "file": "WORKSTATION.json"}]}`) or pass `--generated "SRC=>FILE"`.
5. TREE: after check_all passes, save `git write-tree` to a file and commit with `--checked-tree <file>`: any file
   staged after the check blocks the commit.
6. Never bypass with `--no-verify` without Max's say-so. The commit-msg numbers check (numbers-pass) is not in this
   bundle; run numbers-pass on the message by hand.

## Usage
```
python pre_commit.py --repo C:\Autotrade\tv-screener
PASS MARKERS   5 staged file(s) clean
FAIL TESTS     tests.json lists tests/test_fast_prims.py::test_mfi_bar_where_the_two_money_flow_sums_cancel_exactly_is_na_not_a_crash but the staged tests/test_fast_prims.py has no such test (file change left out?)
SKIP LINT      --no-lint
PASS GENERATED no generated file left behind
commit BLOCKED - fix the FAIL lines (or `git commit --no-verify` only with Max's say-so)       # exit 1
python pre_commit.py --print-install C:\Autotrade\tv-screener   # prints the .git/hooks/pre-commit shim; installs nothing
python pre_commit.py --selftest
```
Install (Max's call - NOT installed anywhere): write the printed shim to `<repo>\.git\hooks\pre-commit` (LF endings)
in each repo; run hook-preflight's benign/violating idea first: a clean commit must pass, a staged marker must block.
Exit 0 pass, 1 blocked, 2 bad args / not a repo. Reads only. A no-change run on tv-screener took 0.5 s; all 1,186
registered tests in its 163 test files pass the TESTS check (no false positives).

## Proof
`--selftest`: 12 checks on a temp repo (registered + parametrized base names pass; a tests.json entry without its
test; an unregistered function and class method; unstaged tests.json does not count; markers only inside a hunk;
generated file left behind and restaged; checked tree equal and changed; a REAL `git commit` through the shim in the
temp repo blocked then allowed; --print-install writes nothing). Planted 7, caught 7.

Pairs with land-a-change (the full ritual), precommit-bundle, precommit-bundle, numbers-pass,
check-under-concurrent-writers, hook-preflight, windows-gotchas.

## scan staged or tracked files for leftover merge-conflict markers and install the marker hook (merged from conflict-marker-gate)

### The problem
On 2026-10-15, landing the blend-v3 branch into tv-blend, the one-off resolver for errata.md crashed (it assumed
`\n` and the file was CRLF). The `git commit` was chained after it with `;`, so it ran anyway and committed
errata.md with its `<<<<<<<` / `>>>>>>>` lines. It was caught and amended before any push, by luck of reading the
diff. Nothing mechanical stood between a failed resolve and a commit. `git diff --check` only looks at the work
tree diff and is easy to forget; a gate on the staged blobs plus a hook makes it automatic.

### Procedure
1. After any resolve, stage the files, then run the gate on what the commit will contain:
   `python marker_gate.py --staged --repo <repo>`
2. Chain the commit on its exit code, never with `;`:
   `python marker_gate.py --staged --repo R && git -C R commit -m "..."` (PowerShell 5.1:
   `python marker_gate.py --staged --repo R; if ($?) { git -C R commit -m "..." }`).
3. A fixture that holds markers on purpose (a resolver's own test data) goes under `--allow "tests/fixtures/*"`.
4. On a repo that takes many merges, install the hook once (it refuses to overwrite an existing pre-commit hook and
   prints the line to add instead): `python marker_gate.py --install-hook <repo>`. Installing a hook in a live
   project repo is a change to that repo's setup: say so in the report.
5. If the gate fires: re-run the resolver (precommit-bundle for ledgers) or fix by hand, re-stage, re-gate.

### Usage
```
python marker_gate.py --staged --repo C:\Autotrade\tv-blend
MARKER errata.md:41: <<<<<<< HEAD
MARKER errata.md:44: =======
MARKER errata.md:47: >>>>>>> origin/claude/blend-v3-2026-10-13
VERDICT: BLOCK (1 file(s) with markers)          # exit 1; clean prints VERDICT: CLEAN, exit 0
python marker_gate.py errata.md progress.txt      # work-tree files instead of the index
python marker_gate.py --print-hook                # the hook body (absolute interpreter + tool path)
python marker_gate.py --selftest
```

### Proof
`--selftest`: 14 checks, offline: pure scans (CRLF hunk, setext heading not flagged, 8-char run not a marker, lone
end marker, diff3 base, binary skipped) and a throwaway git repo where staged markers are found, the staged blob
(not the work tree) decides, `--allow` works, the hook installs, refuses to overwrite, blocks a real `git commit`,
and lets the clean one through. Planted 5, caught 4 on the first run: the survivor exposed a weak binary-skip check
(its NUL byte broke the marker by itself); the test was fixed and the rerun caught 4 of 4 (one mutant, stripping
`\r` before matching, was equivalent - `splitlines` already strips it - and was replaced).

Pairs with precommit-bundle (the resolver this gates), land-a-change, writer-pen (same lesson: gate
the next step on the exit code, never `;`), windows-gotchas (PowerShell 5.1 has no `&&`), escape-proof.

## resolve merge conflicts in append-only files (ledgers, tests.json, chains) by union (merged from append-only-union-resolve)

### The problem
On 2026-10-15 (wave landings into root, tv-screener, tv-core, tv-blend) the same conflict shape came up again and
again: both sides appended to progress.txt / tests.json / errata.md. A throwaway `union.py` resolved them ("added 13
entries from theirs") and was reused three times; a second one-off, `resolve_blend.py`, crashed with
`AttributeError: 'NoneType' object has no attribute 'group'` because its regex assumed `\n` and tv-blend's
errata.md is CRLF; and tv-blend's E5/E6 had been taken on master by Windows fixes, so the branch's E5/E6 had to
become E7/E8 by hand. The earlier session (d7d9593f) had written the same thing as `union_resolve.py` with a
hard-coded E69 -> E78 renumber. land-a-change's land.py unions tests.json only, and chain-fork-guard finds forks
but does not resolve them. This tool is those scripts, generalised and tested.

### Procedure
1. Run chain-fork-guard first if any `*.chain.jsonl`, DECISIONS.md or progress.txt is involved. DECISIONS.md goes
   through decision-renumber, not this tool. Chains are refused here on purpose.
2. Let the merge stop on conflicts (`git merge --no-commit <branch>`; never `-X ours/theirs` on a ledger).
3. Dry run on the conflicted add-only files and read what it would do:
   `python union_resolve.py progress.txt errata.md tests.json --label <branch> --dry-run`
4. If a file is REFUSED, stop and look: "diff3 base section is non-empty" means a side changed old lines (not an
   append); "no conflict markers" means you are pointing at the wrong file or it is already resolved.
5. Run it for real (add `--stage` to `git add` each resolved file). Errata renumbers are printed as a map: put
   that map in the merge commit message and in the landing report (decision-renumber step 5 style).
6. Check nothing else holds markers before committing: `python <precommit-bundle>/marker_gate.py --staged`.
   Gate the commit on that exit code (`&&`, never `;` - a `;` chain is how markers reached a commit on 10-15).
7. Run the project's tests.json check (`tests/test_tests_json.py`) - the union keeps ours on a same-name entry
   whose content differs; those names are printed under `kept_ours_where_differs`.

### Usage
```
python union_resolve.py progress.txt errata.md tests.json --label claude/blend-v3 [--repo R] [--dry-run] [--stage]
RESOLVED progress.txt {'hunks': 1, 'duplicate_lines_dropped': 0, 'strategy': 'text', 'newline': 'CRLF'}
RESOLVED errata.md {'hunks': 1, 'renumbered': {'E5': 'E7', 'E6': 'E8'}, 'strategy': 'errata', 'newline': 'CRLF'}
RESOLVED tests.json {'key': 'test', 'added': 13, 'kept_ours_where_differs': [], 'id_suffixed': [], ...}
REFUSED  shared/packets.chain.jsonl: hash chain: never union (use chain-fork-guard ...)
python union_resolve.py --selftest
```
Options: `--as text|errata|json` forces a strategy; `--prefix GT` renumbers another id family. Exit 0 all
resolved, 1 something refused, 2 bad arguments.

### Proof
`--selftest`: 17 checks, offline (pure cases plus one throwaway git repo with a real tests.json + CRLF
progress.txt conflict resolved from the index stages and committed). Planted 5, caught 5 (dedup removed, CRLF
forced to LF, every incoming id renumbered, diff3 guard removed, JSON dedup removed).

Pairs with chain-fork-guard (find forks first), land-a-change (land.py unions tests.json during a race),
decision-renumber (DECISIONS.md), precommit-bundle (the commit gate), landing-inbox (sets the union
policy per branch), windows-gotchas (CRLF).
