---
name: safe-bulk-edit
description: Rules for any edit that is not a single hand-placed change - lint --fix, sed, scripted rewrites, generated files, heredocs - so it cannot corrupt code or spread to unrelated files. Use before running ruff --fix, sed -i, a python rewrite script, or writing a file with backslashes in it - and to propagate one snippet (header, guard, license line, check, annotation) into every file with a landing site, bounded/capped/dry-run, when rolling a convention out repo-wide ("apply this to every file that...") - and for an exact patch, i.e. a set of exact text replacements (old -> new) across one or many files as an all-or-nothing multi-site edit where every old must match exactly once or nothing is written, CRLF/LF and BOM kept, each site printed as file:line (exact_patch.py PATCH.json --dry-run), whenever you are about to write a script with assert s.count(old) == 1, when one change must hit several exact sites (retiring or renumbering a rule across docs, review fixes, a wording change in many CLAUDE.md files), when sed would need escaping, and before any multi-file doc edit in C:/Autotrade. Use this whenever reviewing another's auto-fix diff (scripts/import_audit.py).
---

# safe-bulk-edit

Born from this session: backslash-n turned into real line breaks inside generated Python at least five times; a lint fix reordered
imports in 12 files nobody meant to touch; a `sed -i 'Ns/.*/'` by line number overwrote the wrong line.

1. **Files with backslashes go through the Write or Edit tool, never a heredoc or a shell string.** The shell layer halves
   backslashes, so `\n` becomes a real line break and `\\n` becomes `\n`. Edit/Write keep your text exactly.
2. **Never `sed -i` by line number.** Print the line first (`sed -n 'Np'`) in the same command, or use the Edit tool with the
   exact old text.
3. **Name the files the task is allowed to touch**, then run `python tools/precheck.py <those paths>` after the edit. It compiles
   every changed Python file and lists changed files you did not name.
4. **A lint `--fix` runs on the named files only** (`ruff check --fix path`), never the whole tree. If the diff stat is larger
   than expected, revert the extras by rewriting them from `git show HEAD:path`, not with `git checkout` (the guard blocks that).
5. **Scripts that rewrite files restore them in a `finally:` block** and normalise line endings afterwards: Python on Windows
   writes CRLF, which shows every line as changed.
6. **Test registry:** adding a test means adding its id to `tests.json` in the same commit, and parametrized tests need one
   entry per case (`name[case]`). `tests/test_tests_json.py` is the check - run it before pushing.

## The tool (ships with this skill)
```
python ~/.claude/skills/safe-bulk-edit/bulk_edit_plan.py --root . --glob "*.py" --pattern "old_name" --repl "new_name" --allow a.py,b.py --per-file-cap 5 --total-cap 20          # dry run: previews only
... same command ... --apply                                                         # writes only an OK plan
python ~/.claude/skills/safe-bulk-edit/bulk_edit_plan.py --selftest
# library: from bulk_edit_plan import plan, apply_plan
```
A dry-run-first regex rewrite: every change is previewed as a before/after line, and the plan is REFUSED when a match
falls in a file outside the allowlist, a file or the total exceeds its cap, or an edited .py no longer compiles. Apply
writes bytes (CRLF stays CRLF) and rolls back already-written files if a write fails. In the repo, `tools/precheck.py`
remains the after-edit check.

## Bounded snippet spread (merged from viral-spread)

Roll one line (guard, header, `# type: ignore`, provenance stamp) into many files like a well-behaved transposon: BOUNDED, dry-run first, skipping the already-infected and the opted-out. It PLANS against file contents and writes nothing itself.

```
from viral_spread import plan_spread
plan = plan_spread(files, snippet, anchor_regex=r"^import ", cap=20)
# plan = {would_modify, held_back_over_cap, capped, eligible, cap}
python viral_spread.py --selftest   # 6/6
```
A file is a target iff it matches `anchor_regex`, lacks the snippet, and lacks the opt-out marker `no-spread`. The **cap** is the gray-goo guard: at most `cap` files per pass; the overflow is reported as `held_back_over_cap`, never silently dropped. Review `would_modify`, keep the cap low on the first pass, and apply the writes through `bulk_edit_plan.py` (allowlist, caps, compile check).

## CRLF-preserving scripted edits, and exact multi-site patches (added 2026-10-16)
Evidence: the `b = p.read_bytes(); crlf = b"\r\n" in b` pattern was retyped five times in session max-a1 (transcript
L412, L417, L627, L930, L1553); resolve_blend.py was written without it and crashed on a CRLF file (L2570); and the
whole "each old must match once, keep the endings" patch loop was hand-written about nine times (d161_*.py,
fix_d70_text.py, fix_blend_claude.py, patch_review.py).
1. A script that edits text files reads and writes through `crlf_io.py` (ships with this skill):
   `text, style = read_text_lf(p)` ... `write_text_like(p, new_text, style)`. Mixed CRLF/LF files raise
   `MixedEndings` instead of being silently normalised; a BOM survives.
   `python crlf_io.py FILE ...` prints each file's style; `python crlf_io.py --selftest` (5 PASS; planted 2, caught 2).
2. When the change is a list of exact (old -> new) sites, do not write that script at all: use `exact_patch.py`
   (next section).
3. After git warns "CRLF will be replaced by LF", check the result is byte-identical where it must be (L4242) rather
   than "fixing" the warning.

## All-or-nothing exact multi-site patch (merged from exact-patch)
Replaces the hand-written `assert s.count(old) == 1` patch script (written about nine times in max-a1; copies that
dropped the CRLF step crashed, and file-by-file copies left earlier files changed when a later one refused).
1. Write the edits as JSON with the Write tool (backslashes and quotes survive; a heredoc halves them):
   `[{"file": "CLAUDE.md", "old": "exact old text", "new": "replacement", "note": "D161"} ...]`. `file` is relative to
   `--root`; several edits to one file apply in list order, each `old` counted in the text after the earlier ones.
2. Dry run, read every printed file:line site: `python exact_patch.py edits.json --root C:/Autotrade --dry-run`.
3. Any `PROBLEM` line refuses the whole run and writes nothing (`matches 0 times` - re-read the file; `matches 2 times`
   - lengthen `old`; mixed line endings, not UTF-8, file not found, empty old, old == new). Fix the JSON, never the tool.
4. Apply (same command without `--dry-run`): temp sibling + move, rollback of already-written files if a write fails,
   CRLF/LF and BOM kept per file. Then `git diff --stat` must name only the JSON's files.
5. A regex is not an exact patch: for a pattern change use bulk_edit_plan.py.
```
python exact_patch.py edits.json [--root DIR] [--dry-run]   # exit 0 applied/clean dry run, 1 refused, 2 bad patch file
python exact_patch.py --selftest                            # 10 PASS
```
Planted 5, caught 5. Real 2026-10-16 dry run: 35 D161-era edits reversed against C:/Autotrade, 34 located once, one
matched 0 times (line edited again since) - refused, nothing written.

## Review an auto-fix diff before keeping it: import audit (added 2026-10-24)
Someone else's `ruff --fix` (or your own, or a peer's tidy-up) is a bulk edit you did not plan. Before keeping,
committing or landing it, list what it removed, by AST rather than by reading 50 diffs:
```
python scripts/import_audit.py --repo C:/Autotrade                  # HEAD vs working tree, every changed .py
python scripts/import_audit.py --repo C:/Autotrade --staged         # HEAD vs the index
python scripts/import_audit.py --base origin/main path/a.py         # chosen base and files
python scripts/import_audit.py --selftest                           # 10 PASS (temp git repo, planted dropped probe)
```
LOST / GAINED imports per file (moved or reordered lines are not counted), PROBE_LOST for an import inside
try/except ImportError, NOQA_REASON_LOST for a removed `noqa` that carried a reason, NOQA_REMOVED for a bare one.
Exit 1 when anything needs review. Restore every PROBE_LOST import and every reason (as a plain comment if the noqa
must go). Real run 2026-10-24 on the 50-file orphan patch of 10-23 (base blobs from C:\Autotrade, temp repo):
```
experiments/settlement_truth_store.py  PROBE_LOST _pa (line 40: inside try/except ImportError - an availability probe, keep it)
IMPORT_AUDIT REVIEW - 32 finding(s), 15 to review
```
(2 probes lost - `_pa` pyarrow and sklearn's `cosine_similarity` - and 8 noqa reasons stripped.)

## Scars (append only)
- 2026-10-23 L11660: the orphan auto-fix removed `import pyarrow as _pa` from a try/except ImportError block. It
  looks unused to a linter; it is an availability probe (the module decides its storage path by whether it imports).
- 2026-10-23 L11814: RUF100 removed `noqa: E402` comments that explained why an import sits below sys.path setup,
  because ruff here does not enable E402, so the noqa is "unused". Keep the reason as a plain comment, not a noqa.
  Same run: BLE001 / DTZ / S102 noqa reasons stripped (import_audit lists 8).
