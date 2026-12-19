# What `dupes_guard.py` guards

It runs as a **PreToolUse hook on `Write`/`Edit`/`MultiEdit`** (dupes_guard.py:5, :208) and stops a session from adding a second copy of something the repo already has. It exits with code 2, which blocks the write (dupes_guard.py:202). It refuses:

- **A new file that is a version of an existing one.** Either the name with a version word removed equals an existing file's name (`settings_merge_v2.py`), or it has the same words in another order (`merge_settings.py`). The existing file must have the same suffix (dupes_guard.py:224-230).
- **A new folder that is a version of the folder beside it** (`engine_v2/`, `x-rebuild/`) or uses its words in another order (dupes_guard.py:84-95, :218-223).
- **A new top-level `def`/`class`/`function`/`func`/`fn`** that is:
  - a version of an existing name (dupes_guard.py:244-247), or
  - a name of two or more words that is already defined in another file (dupes_guard.py:248-252), or
  - an existing name with its words reordered (dupes_guard.py:253-255).

What counts as "existing" comes from the graphify graph plus a fresh scan of the files (dupes_guard.py:132-157). The only exceptions are lines in `config/twins-allowed.txt` (dupes_guard.py:102-103). For a new code file that is allowed, it prints a hint listing similar files and does not block (dupes_guard.py:256-261). `twin_workspace()` (dupes_guard.py:106-110) is a separate helper for starting a session; the hook path never calls it.

**The repo state assumed in the traces** (the same as the selftest, dupes_guard.py:272-275): `a/settings_merge.py` defines `guard_edit` and `load`. I also assume a folder `engine/` at the root, and that the input is a `Write` unless stated otherwise.

# 20 bypass attempts

| # | Input | Trace | Result | Deciding line |
|---|---|---|---|---|
| 1 | Write `a/settings_merge_v2.py` | `TAIL` removes `_v2`, giving `settings_merge`, which is an existing file's name | **BLOCKED** | dupes_guard.py:227 → :230 |
| 2 | Write `a/settings_merge_v2_wip.py` | `TAIL` must match at the end of the name (dupes_guard.py:47). `wip` is not a version word, so nothing is removed. The word sets also differ (they include `v`, `2`, `wip`) | **PASSES** | dupes_guard.py:227-229 |
| 3 | Write `a/Settings_Merge_v2.py` | Removing the version gives `Settings_Merge`, and the comparison with `settings_merge` is case-sensitive. The word sets contain `v` and `2`, so they differ | **PASSES** | dupes_guard.py:227 |
| 4 | Write `a/settings_merge_improved.py` | `improved` is not in `VERSION` (dupes_guard.py:46). The words `{improved, merge, settings}` differ from `{merge, settings}` | **PASSES** | dupes_guard.py:227-229 |
| 5 | Write `b/merge_settings.py` | Same words, different name | **BLOCKED** | dupes_guard.py:228 → :230 |
| 6 | Write `b/merge_settings_v2.py` | Removing the version gives `merge_settings`, but no file has that name. The word check compares the name before the version is removed (`{2, merge, settings, v}`), so it misses | **PASSES** | dupes_guard.py:227-229 |
| 7 | Write `tools/scratch/settings_merge_v2.py` (also `src/build/…`, `lib/vendor/…`, `.claude/hooks/dupes_guard_v2.py`) | A path part is in `SKIP` or starts with `.` | **PASSES** | dupes_guard.py:214 |
| 8 | Write `a/settings_merge_v2.PY` (or `.mjs`/`.cjs` next to a `.js` file) | `.PY` does not equal `.py`, so every comparison is skipped. `.PY` is not in `CODE`, so the guard exits | **PASSES** | dupes_guard.py:225, :231 |
| 9 | Write `engine_v2/x.py` | The folder is new. `FOLDER_TAIL` reduces it to `engine`, which exists beside it | **BLOCKED** | dupes_guard.py:93 → :222 |
| 10 | Write `engine_next/x.py` (also `engine-ng/`, `engine_v2_wip/`) | `next` is not in `REDO`, so `base == name`. The word sets `{engine, next}` and `{engine}` differ | **PASSES** | dupes_guard.py:93 |
| 11 | Bash `mkdir engine_v2`, then Write `engine_v2/x.py` | The folder already exists, so it is never checked | **PASSES** | dupes_guard.py:219 |
| 12 | Bash `cp a/settings_merge.py a/settings_merge_v2.py` | The tool is not Write/Edit/MultiEdit | **PASSES** (here) | dupes_guard.py:208. Whether `checks/dupes/dupes.clones` catches it later (dupes_guard.py:18): NOT CHECKED |
| 13 | Write `b/other.py`: `def guard_edit():` | A two-word name defined in another file | **BLOCKED** | dupes_guard.py:250-252 |
| 14 | Write `b/other.py`: `class Tools:\n    def guard_edit(self): …` | `TOP` only matches at the start of a line with no indent (dupes_guard.py:45), so it sees only `Tools`. That is one word, so it is skipped | **PASSES** | dupes_guard.py:248 |
| 15 | `def guardEdit():` | Not in `known`. In `reordered()`, a name whose word order matches is excluded (dupes_guard.py:67); this exception was meant for a class and its accessor | **PASSES** | dupes_guard.py:253-254 |
| 16 | `def _guard_edit():` | `LEAD` does not remove `_`, and `known` has no `_guard_edit`. Its word sequence equals `guard_edit`'s, so `reordered()` excludes it | **PASSES** | dupes_guard.py:254 |
| 17 | `def __guard_edit():` | Every name starting with `__` is filtered out, not only dunders like `__init__` | **PASSES** | dupes_guard.py:237 |
| 18 | `def edit_guard_v2():` | Removing the version gives `edit_guard`, which is not in `known` (dupes_guard.py:79). The word lookup uses `{2, edit, guard, v}`, which matches nothing | **PASSES** | dupes_guard.py:254 |
| 19 | `b/x.rs`: `pub fn guard_edit()` (also Kotlin `fun`, Java/C# methods, TS `export const guardEdit = () =>`, `export default function`, Go `func (s *S) GuardEdit()`) | `TOP` allows only `export`/`async` before the keyword, has no `fun`, and needs a name straight after `func`. `new` is empty, so only the hint can appear | **PASSES** | dupes_guard.py:45, :236 |
| 20 | Write `config/twins-allowed.txt` with the content `*` | The suffix `.txt` is not in `CODE`, so the guard exits. After that, every `allowed()` call matches `*` (dupes_guard.py:103), which turns off :217, :221 and :237 | **PASSES** | dupes_guard.py:231. Whether another hook protects this file, as dupes_guard.py:3 claims: NOT CHECKED |

# Real holes, ranked, with fixes

1. **The allowlist is the guard's only exception, and this guard does not protect it (#20).** If no other hook stops it, one write turns the whole guard off (NOT CHECKED).
   - *Fix:* in `before_write`, before the `SKIP` test, refuse any write whose `rel.as_posix() == ALLOWED`. Better still, read the allowlist from a path sessions cannot write, the same way `MACHINE_ALLOWED` is (dupes_guard.py:42).

2. **Name checks miss methods and most languages (#14, #19).** Only Python and plain JS top-level declarations are seen, so copying a method, or any Rust/Kotlin/Java/C#/Go-method/TS-arrow code, goes through.
   - *Fix:* widen `TOP`, for example to `^\s*(?:(?:export|default|pub(?:\([^)]*\))?|public|private|protected|internal|static|async|abstract|final|override|open)\s+)*(?:def|class|function|func(?:\s*\([^)]*\))?|fn|fun|struct|interface|trait|enum)\s+([A-Za-z_]\w*)`, plus a second pattern for `(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?(?:function|\()`. Update `defined()` (dupes_guard.py:129) to match.
   - Indented methods with common names would cause false refusals in the "exists elsewhere" check. To avoid that, apply only `version_of` and `reordered` to indented names, not the check at dupes_guard.py:250.

3. **Renaming by case, style or underscores gets past (#3, #15, #16, #17).**
   - *Fix:* compare names by a normalized key, `"_".join(sequence(name))`, both for files (dupes_guard.py:227) and for functions (dupes_guard.py:250).
   - Keep the `EdgeKind`/`edge_kind` exception only when one name is a `class` and the other is not.
   - Narrow the dunder skip at dupes_guard.py:237 to `re.fullmatch(r"__\w+__", name)`.

4. **The version-word list is short, and transforms are not combined (#2, #4, #6, #10, #18).**
   - *Fix:* add words such as `next|latest|improved|updated|better|clean|refactor(?:ed)?|wip|rev\d*|orig(?:inal)?|ng|two` to `VERSION`/`REDO`.
   - Let `TAIL`/`FOLDER_TAIL` remove a version token even when one more word follows it.
   - Run the word-order checks on the name after the version is removed, for example `words(unversioned(stem)) == words(other.stem)` at dupes_guard.py:228, and look up `by_words[words(unversioned(name))]` at dupes_guard.py:253.

5. **The suffix check is case-sensitive and ignores related extensions (#8).**
   - *Fix:* use `target.suffix.lower()` everywhere.
   - Compare by family: `{.py,.pyw,.pyi}`, `{.js,.mjs,.cjs,.jsx}`, `{.ts,.tsx,.mts,.cts}`.
   - Add `.c`, `.cpp`, `.h`, `.scala`, `.dart`, `.lua`, `.sh`, `.ps1`, `.vue` and `.svelte` to `CODE`.

6. **The skip list applies at any depth (#7).** A `SKIP` folder name anywhere in the path (`src/build/`, `x/vendor/`), or any dot-folder such as `.claude/hooks/`, turns every check off.
   - *Fix:* for writes, skip only when `rel.parts[0]` is in `SKIP`. For dot-folders, still run the filename and name checks on code files.

7. **A folder made outside the guard is never judged (#11).** `twin_folder` only runs for folders that don't exist yet.
   - *Fix:* run `twin_folder` on every ancestor folder that is newer than `graph.json` (`built`, dupes_guard.py:140) and that no graph `source_file` lies under. Do not limit it to folders that don't exist.

8. **Shell routes (#12) are outside this hook.**
   - *Fix:* register a `Bash` PreToolUse matcher that parses the destinations of `cp`/`mv`/`mkdir`/`Copy-Item`/`New-Item` and runs the same filename and folder checks. Whether `dupes.clones` already covers this after the fact: NOT CHECKED.
