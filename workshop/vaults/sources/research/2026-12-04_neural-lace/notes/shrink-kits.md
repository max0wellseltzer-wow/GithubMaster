# shrink-kits: ground note for the lace

Scope read: <repo>/loadout/kits/shrink/ (12 kit folders: ansi, briefs, caveman, glossary, json, rtk,
trace, trim) and <repo>/workshop/vaults/languages/ (VAULT.md plus sutra, sutra-glyph, braid, longrun,
ops-lean, indra, indra-corpus, receipt-cage). Method: module docstrings read; constants grepped with line numbers;
the --selftest of 20 scripts run locally (no model, no bench exam). Numbers are the kits' own docstring claims unless
marked "replayed" (run by the author over saved outputs), "live" (seen in a session), "selftest" (run here) or
"not measured". No local copy of the official hook docs was found; the closest doc quote is a research note (Q| below).

Mechanism shared by the hook kits: a PostToolUse hook gets the finished tool call and returns
`hookSpecificOutput.updatedToolOutput`, which replaces what the model sees. The command itself is not changed
(<repo>/loadout/kits/shrink/trim/trim.pointer/trim_pointer.py:131; trim/trim.same/trim_same.py:13).

Escape hatch in every kit: a command ending in ` # all` (` # again` for trim.same) passes whole. The escape pays the
whole text again (<repo>/loadout/kits/shrink/trim/trim.quiet/trim_quiet.py:13-14).

## What exists

Columns: name | model work it replaces or avoids | Claude Code event (installer's hook) | mechanism | measured effect (kind, source) | evidence (path:line; all under <repo>/loadout/kits/shrink/)

| name | replaces / avoids | event | mechanism | measured effect | evidence |
|---|---|---|---|---|---|
| ansi.strip | color codes and CR progress rewrites in shell output | PostToolUse Bash or PowerShell (ansi/ansi.strip/install.py:18) | drops ANSI codes; keeps last segment of CR-rewritten lines; acts only if codes are >= SHARE 0.05 of output over MIN 2000 B | not measured | ansi/ansi.strip/ansi_strip.py:22-24 |
| json.skeleton | a big JSON stdout read whole | PostToolUse Bash or PowerShell (json/json.skeleton/install.py:18) | replaces JSON over MIN 8000 B with keys, types, array length, strings cut to CUT 40, DEPTH 4; model reruns with ` # all` for the whole | not measured | json/json.skeleton/json_skeleton.py:22-24 |
| trace.frames | library frames in Python tracebacks | PostToolUse Bash or PowerShell (trace/trace.frames/install.py:18) | keeps checkout frames; folds each run of library frames to one line; acts only if it saves MIN 1000 B | not measured | trace/trace.frames/trace_frames.py:22 |
| briefs.base | every SessionStart hook printing its own text, each with its own cap | SessionStart (briefs/briefs.base/install.py:69, 104) | moves the SessionStart hooks into .claude/briefs.json, one runner, fixed order (stable text first), one byte budget BUDGET 9000; on resume sends only parts whose text changed | "unmeasured" per its own install doc (saving not measured) | briefs/briefs.base/briefs.py:37-41 |
| caveman.core | the caveman plugin's 600-1,200-token rule block | SessionStart (caveman/cave_install.py:19) | about 70 tokens of reply rules on every start, /clear, resume, compaction | Ticket 22: TIE everywhere, no preset uses it (caveman/caveman.core/install.py:1) | caveman/cave_line.py:33-40 |
| caveman.gate | terse style on every prompt | UserPromptSubmit | one ~25-token line only when the prompt matches ASKS (a question or "explain") | TIE (caveman/caveman.gate/install.py:1) | caveman/cave_line.py:94,105 |
| caveman.later | rules on every prompt | UserPromptSubmit | nothing for the first AFTER=2 prompts, then full caveman rules once, then a one-line REMIND | "cost more on reply 1 and less on every reply after" (Ticket 22-E2); no number | caveman/cave_line.py:41-42; caveman/caveman.later/install.py:1 |
| caveman.sub | subagent final-report length | SubagentStart (cave_install.py:19) | fragments-only SUB text for helpers; parent replies untouched | TIE (caveman/caveman.sub/install.py:1) | caveman/cave_line.py:38 |
| caveman.style | the built-in Concise output style | outputStyle setting | copies max.md to .claude/output-styles and sets outputStyle "Max" | MEASURED LOSS: median $0.184 vs lean-long $0.164 (+12%); caveman@githubmaster +22% LOSS; third-party caveman -7% TIE (sonnet, chain_exam.py, 6 sessions per arm) | caveman/caveman.style/install.py:16-21, 48 |
| caveman.steps | "how do I" answers going terse | UserPromptSubmit; SessionStart (--start YOUR TURN list) (caveman/caveman.steps/install.py:36-37) | numbered literal steps when the prompt matches the HOW regex | not measured on the bench (caveman/caveman.steps/install.py:11) | caveman/caveman.steps/steps_line.py:26 |
| glossary.compile | the same long path or id coming back in many outputs | SessionStart; PostToolUse Bash or PowerShell (glossary/glossary.compile/install.py:28-29) | mines the repo's last SESSIONS 40 transcripts; a term needs LONG 25 B, SPREAD 3 sessions, TIMES 8; up to KEEP 40 terms; a long string in an output becomes {§N} when that saves >= SAVE 80 B | not measured | glossary/glossary.compile/glossary.py:59-70 |
| rtk.base | command output volume, via RTK rewrite | PreToolUse Bash (rtk hook claude and rtk_guard.py); SessionStart --start (rtk/rtk.base/install.py:36-39) | RTK rewrites known commands; rtk_guard re-applies deny and ask rules to the command with `rtk` stripped | not measured here (kit has no number; `rtk gain` is the tool's own counter) | rtk/rtk.base/rtk_guard.py:29-33 |
| trim.pointer | any long shell output | PostToolUse Bash or PowerShell (trim/trim.pointer/install.py:32) | over LIMIT 6000 B: whole text to scratch/out/<id>.txt; session gets header, head and tail (KEEP 4000 B, half each end), WIDE 400 B per line; a failing pytest run over TEST_LIMIT 1500 B is cut to its evidence lines | replayed counterfactual on the author's PC: 2,903 Bash outputs, 18,308,510 B "would have been cut" (not a live count); not seen acting on PowerShell | trim/trim.pointer/trim_pointer.py:7, 21-23, 32, 40-44, 74-75 |
| trim.shell | a whole file printed by cat or sed -n | PostToolUse Bash or PowerShell (trim/trim.shell/install.py:41) | replaces the print with reads.outline's outline when the file has big lines and 3+ marks; command unchanged | replayed: GithubMaster 7 files 331,112 to 14,404 B (23x); brain 236 of 272 files, 9,735,884 to 490,669 B (19.8x). Acted 0 times in this machine's transcripts (trim/trim.shell/install.py:17-18). "adds a turn on average" is a kill test, not measured | trim/trim.shell/install.py:8, 14-18 |
| trim.diff | a file re-read after it changed | PostToolUse Read; SessionStart compact or clear; PreCompact (trim/trim.diff/install.py:45-47) | returns unified diff vs kept copy when diff <= half the text; kept copy per read key; CAP 1,000,000 B | replayed: GithubMaster 7,322,088 to 879,252 B (8.3x; 397 of 510 re-reads acted; patch rebuild exact 397 of 397); brain 418,950 to 51,886 B (8.1x). Acted 0 times in this machine's 9 Reads (trim/trim.diff/install.py:17-21) | trim/trim.diff/trim_diff.py:36 |
| trim.echo | shell output echoing the command, or a file just written | PostToolUse Bash, PowerShell, Write, Edit, MultiEdit, NotebookEdit; SessionStart; PreCompact (trim/trim.echo/install.py:25-27) | MIN 400 B; acts when SHARE 0.9 of output lines are in the command; remembers each Write's hash | not measured | trim/trim.echo/trim_echo.py:28-29 |
| trim.same | a command printing exactly what it printed last time | PostToolUse Bash or PowerShell; SessionStart; PreCompact (trim/trim.same/install.py:31-33) | hash of last output per command; one line saying how many commands ago; MIN 400 B | live: one haiku session 2026-11-24, a second cat of a 3,091-byte file reached the model as one line (trim/trim.same/trim_same.py:17) | trim/trim.same/trim_same.py:30 |
| trim.novel | output mostly already seen in this context | PostToolUse Bash or PowerShell; SessionStart; PreCompact (trim/trim.novel/install.py:25-27) | per-line hashes; at SEEN 0.7 share already given and MIN 800 B, only the new lines pass, with a count | not measured | trim/trim.novel/trim_novel.py:28-30 |
| trim.paths | cwd absolute path repeated in shell, Glob and Grep output | PostToolUse Bash, PowerShell, Glob, Grep (trim/trim.paths/install.py:23) | strips the `<cwd>/` prefix; acts if it saves MIN 300 B; Read and Edit still need the full path (the line on top says so) | not measured | trim/trim.paths/trim_paths.py:23 |
| trim.quiet | a passing repo check, test or lint printing a page | PostToolUse Bash or PowerShell (trim/trim.quiet/install.py:46) | only RUNS-matching commands (pytest, unittest, mypy, ruff, flake8, --selftest); FAILS regex passes the whole output; a pass becomes one line plus the tally | GithubMaster: acted on 3 of 47 runs (4,863 to 627 B; selftests 1,950 to 162 B); brain: acted on 611 of 661 passing runs (324,868 to 105,756 B, 3.1x). 0 acts in this machine's transcripts. No bench row (trim/trim.quiet/install.py:17-25) | trim/trim.quiet/trim_quiet.py:22,24 |
| trim.install | pages of package-manager progress on a successful install | PostToolUse Bash or PowerShell (trim/trim.install/install.py:23) | one install command, no pipe or chain; keeps warning, error, conflict lines (max SHOWN 20) and the last line; MIN 1200 B | not measured | trim/trim.install/trim_install.py:23-24, 32 |
| trim.blob | minified JS, base64, hex dumps | PostToolUse Bash or PowerShell (trim/trim.blob/install.py:25) | lines >= LONG 2000 chars, or runs of RUN 400 encoded chars, become a tag and a path; full output kept in scratch/blob | not measured | trim/trim.blob/trim_blob.py:24-27 |
| trim.predict | output the session already expected | PostToolUse Bash or PowerShell; SessionStart RULE line (trim/trim.predict/install.py:24-25) | model writes `# expect: <text>`; exit 0 and every piece present gives "as predicted"; a miss passes whole; MIN 300 B | not measured | trim/trim.predict/trim_predict.py:24-27 |
| trim.checkline | a compressed note silently losing a "not" or a flipped decision | none (CLI: add, verify) | check line: decisions count, sum of numbers, negation counts, decision words in order | count only: 0 of 5 flips caught; with words: 10 of 10 (haiku readers, 2026-11-24 and 2026-11-27) (trim/trim.checkline/install.py:12-13). The install's --selftest was not run here | trim/trim.checkline/check_line.py:30-34 |
| sutra (vault) | Claude's notes, memory, status, replies | skill /sutra; no hook | terse English plus named-concept pointers; never on a problem to be reasoned through | author's own "about 38%" (VAULT.md map; not measured here) | workshop/vaults/languages/sutra.md:3, 22 (Q| lines 1-2) |
| sutra-glyph (vault) | a long table, log or document sent into chat | skill; glyph.py renders PNG | image tokens = ceil(w/28)*ceil(h/28) (+3); pack text into pixels | author's tests: 25/25 on a 703-token table (5.7x proxy, 8.8x real Claude tokens); digits fail at 7px and below | sutra-glyph.md:8, 26-28 (Q| lines 3-6) |
| longrun (vault) | a long session or project | skill; scripts/focus.py | per-question small context from disk, verbatim, by section; handoff brief at most 600 tokens | author's tests: answer key in context 33/36 at ~1.1k tokens; the full 88.6k memory 33/36 (reader-graded) | longrun.md:14, 17, 27 (Q| lines 7-9) |
| ops-lean (vault) | startup text re-sent every turn | skill; handbrief; term table | target startup 1.5k real tokens, hard cap 9.3k; seal = handbrief then fresh chat | author: startup 3.5k to 1.5k moved combined saving 26.8x to 34.3x; untested terms marked as such | ops-lean.md:22, 28, 30, 75 (Q| lines 10-12, 21) |
| indra (vault) | memory across chats | skill; line grammar | L0 one line; L1 live decisions with `was` and `because`; L2 details by id | author's test: 3.7k text + 9.2k image tokens answered all 42 that a 42.7k raw log answered | indra.md:37, 39 (Q| lines 16-17) |
| indra-corpus (vault) | a corpus too big for a context | skill + corpus.py | splits, dedups, clusters versions, reading batches of ~34k tokens; then L2, core, quiz | 627k to 296k tokens; full memory 40/42; 16.4k core ~24/36 (author's tests) | indra-corpus.md:8, 12 (Q| lines 18-20) |
| braid (vault) | a status claim with no proof of how it is known | skill | a proof word per fact (did, saw, sign, told, recall, guess) | VAULT.md: "saves nothing; it marks proof"; v2.3 words untested | braid.md:8 (Q| lines 13, 25) |
| receipt-cage (vault) | a report whose claims nobody can check | skill + cage.py log and check | every action logged with a receipt number; script marks each claim CAGED, STANDS or QUOTED | author's test on 1,650 generated false claims: 87% caught; meaning lies 67% missed; 2 of 6 honest claims QUOTED first time (receipt-cage.md:65-67; Q| lines 14-15) | receipt-cage.md:38, 55 |

The vault pages are copies from the author's claude.ai account, not measured in this repo (VAULT.md says no bench row
yet; Q| lines 23-24).

## Mechanisms worth copying

1. Replace the output, never the command. Every hook keeps the command and its exit status, so permission rules and
   guards see the original (trim/trim.pointer/trim_pointer.py:14).
2. Keep a lossless pointer when cutting. trim.pointer writes the full text to scratch/out/<tool_use_id>.txt and names
   the path in its header (trim_pointer.py:7). trim.blob does the same under scratch/blob (trim/trim.blob/trim_blob.py:10).
3. Cut by bytes, not lines. A line over WIDE 400 B is cut in the middle with a count of the bytes left out
   (trim_pointer.py:40-44). A budget in lines lets one huge line blow it.
4. Head and tail, with the drop counted in the middle, and the original size stated up front (trim_pointer.py:8-12,
   attributed by the author to OpenAI Codex's truncation).
5. Test output: keep evidence, not the middle. The EVIDENCE regex keeps failure headers, `E ` lines, FAILED lines,
   `file.py:NN:` locations and the tally (trim_pointer.py:74); trim_quiet.py:22,24 for the pass/fail split.
6. Repeat detection by hash, not by text. trim.same keeps the hash of the last output per command (trim_same.py:6, 17).
   trim.novel keeps one hash per line and never the line (trim/trim.novel/trim_novel.py:11-12).
7. Expectation marker. `# expect: <text>` read by MARK (trim/trim.predict/trim_predict.py:25); a miss passes whole;
   FAILS (line 26) overrides a pass.
8. Diff with an exact rebuild. trim.diff rebuilt the new file from the kept copy plus the diff exactly in 397 of 397
   cases (trim/trim.diff/install.py:17-18), so an anchor taken from the diff is the file's own. A diff is sent only
   when it is at most half the text (trim/trim.diff/trim_diff.py docstring).
9. Glossary stability for the prompt cache. The start text stays byte for byte the same between sessions, so the
   cache holds; the file is rewritten only when at least CHURN 0.25 of its terms change (glossary.py:24, :63). A code
   is braced ({§12}) so it does not run into digits (glossary.py:31).
10. Do not code what must be exact. glossary.py leaves cat, head, sed, git show and git diff output alone, because the
    model copies that text into Edit's old_string, which must match byte for byte (glossary.py:33; PRINTS at :70).
11. One runner for start text. briefs.py puts stable text first and changing text last, under BUDGET 9000 B
    (briefs.py:39); a resume re-sends only the parts whose text changed (briefs.py docstring, the "on a resume" bullet).
12. Check lines from code. check_line writes four facts into the note; the words, not the counts, caught flips
    (trim/trim.checkline/install.py:12-13). Not caught (check_line.py:15-17): swapped numbers, sign or unit changes,
    inflected decision words, a flip with a word not on the list.
13. Glyph layout rule: at most 8 characters per image token for exact digits; mono 11px regular; row label at both
    ends; banded rows (sutra-glyph.md:35-36; Q| line 4 for the 7px cliff).
14. Start-text cost is priced in the docstrings and should be copied as a habit: caveman.core about 70 tokens
    (caveman/cave_line.py:7; caveman/caveman.core/install.py:1), trim.predict RULE about 60 tokens at start
    (trim/trim.predict/trim_predict.py:16), caveman.steps about 60 tokens at start (caveman/caveman.steps/install.py:10).

## Limits and traps

- Measured losses exist. caveman.style cost +12% and caveman@githubmaster +22% in its own runs, both LOSS
  (caveman/caveman.style/install.py:19-21). The plugin's rules cut output -31% to -39% but raised the bill +10% to
  +47% (caveman/cave_line.py:5-6). Ticket 22 found TIE everywhere; no preset uses caveman.core, gate, sub or later.
- Live use is mostly unseen. In the author's transcripts, trim.shell acted 0 times (trim/trim.shell/install.py:18),
  trim.diff 0 of 9 Reads (trim/trim.diff/install.py:21), trim.quiet 0 (trim/trim.quiet/install.py:23). Nearly every
  "measured" figure is a replay over saved outputs, not a live session; label it so.
- Hook stacking is undefined. Eight or more kits register PostToolUse for Bash. Which updatedToolOutput Claude Code
  keeps when two hooks rewrite one output "has not been seen in a live session" (trim/trim.quiet/install.py:13-14;
  trim/trim.same/trim_same.py:18-19; trim/trim.shell/install.py:12). The author says either answer is true.
- PostToolUse fires only on a successful call, by the author's account (trim/trim.quiet/trim_quiet.py:7-8;
  trim/trim.install/trim_install.py:8). The author says a non-zero exit reaches the model as an error ("Exit code 2",
  seen in transcripts). Not re-verified here; treat as the author's claim.
- updatedToolOutput on PowerShell: "has not been seen acting on PowerShell in a live session" (trim_pointer.py:23).
- Hard constraints in the vault: never compress a problem to be reasoned through (sutra.md:22; Q| line 1); never
  negation, decisions, relative numbers or time spans in shorthand (sutra.md:33-39); never image terse shorthand at
  small px (sutra-glyph.md:29; Q| line 5); no QR codes, colour-coded bits, or heatmaps for exact values
  (sutra-glyph.md:40).
- Digits fail first and silently: 7px cropped 19/25; 6px 14/25; 5px 0/25 (sutra-glyph.md:28; Q| line 4). Shape
  questions go to a chart, not numbers (sutra-glyph.md:34; Q| line 6); charts give no exact values (longrun.md:27;
  Q| line 7). Images above 1568 px on a side are downscaled silently (sutra-glyph.md:31).
- Write-out-first for multi-row questions costs output tokens, about 5x the input price (sutra-glyph.md:19).
- receipt-cage: meaning lies pass (67% missed); a receipted claim cannot contain "not" (receipt-cage.md:38, 55); an
  honest claim must be reworded with the log's own words before it can be QUOTED (receipt-cage.md:67; Q| line 15).
- trim.checkline: a count-only check misses decision flips (0 of 5). A flip that keeps the words and the sum still
  passes (check_line.py:15-17).
- glossary: a misread code is a wrong path in a command; it fails loudly, not silently (glossary.py:43). The glossary
  is built from past outputs only, so a repo's first sessions have none (glossary.py:44).
- Bytes paid at every start: glossary KEEP up to about 2 KB (glossary.py:41); briefs budget 9000 B (briefs.py:39);
  trim.predict RULE about 60 tokens; caveman.core about 70 tokens.
- State lives in the system temp folder (trim_diff.py:37; trim_echo.py:30; trim_same.py:31; trim_novel.py:31;
  glossary.py:68). A compaction or /clear empties the context, so each installer adds SessionStart compact|clear and
  PreCompact hooks to forget (trim/trim.same/install.py:31-33).
- Selftests run here (read-only). Printed their last line OK: ansi_strip ("ANSI STRIP OK"), json_skeleton, trace_frames,
  trim_pointer ("211889 bytes -> 4223"), trim_same, trim_novel, trim_predict, trim_blob, trim_quiet ("259 bytes -> 146"),
  trim_echo, trim_install, trim_paths, trim_shell ("6870 bytes -> 3957"), trim_diff ("1699 bytes -> 341"), cave_line,
  glossary, steps_line. check_line.py has no --selftest and printed its usage error. rtk_guard.py and briefs.py
  --selftest printed nothing. Exit codes were not captured, so only the last printed line is claimed.

## Gaps for the lace

1. The winner among PostToolUse rewrites is unknown. Idea: one runner per event, as briefs.base does for SessionStart,
   that calls each kit in order and returns one updatedToolOutput. First a probe: a fixture with two rewriting hooks,
   and read back what the model saw.
2. No live counter per kit. Idea: hookkit logs bytes in, bytes out and whether each hook acted, into a ledger under
   scratch/. Then the replayed numbers above become measured sessions.
3. The model decides when `# expect:` is right. Code can check it after the fact (trim_predict does) but cannot
   write it. Idea: suggest the expected text from the last run of the same command (trim_same's hash already knows
   it), and the model only confirms or edits it.
4. Choosing ` # all` over a rerun. Every escape pays the whole output again. Idea: code names the line range that
   answers the failing test name, from the scratch file, so the model reads a few lines and not the whole.
5. Judgement on what a note's decision is about. check_line catches flips of listed words only (check_line.py:15-17).
   Idea: build the word list from the notes that were actually flipped, from the author's own test data.
6. Which text must stay full English is not decided by code (sutra.md:20-22). Idea: a line classifier using the same
   kinds of regex as check_line's NEGATES and DECIDES, so math, negations and questions stay whole.
7. Reader verification of sutra and sutra-glyph answers is a model step (quote, or NOT IN CONTEXT). Code could check
   the quote against the source file and the numbers in the answer; longrun's focus.py already holds the section index.
8. Cross-session repetition is not shared. trim.same, trim.novel and glossary are per-session or per-repo. Idea: the
   glossary already mines transcripts; extend the same mining to line hashes.
9. No kit sums the whole start budget. ops-lean says 1.5k target and 9.3k cap; briefs says 9000 B. Idea: one check that
   adds every SessionStart part against the target and names the biggest.
10. Reply quality is checked only by the caveman.style reader exam (chain_exam.py), and steps answers are not checked
    in a live session (caveman.steps says so). Idea: a lint in code (numbered steps, a YOUR TURN line when the person
    must act) run before the reply is sent, not after.

## Doc facts (Q| lines: one quote per line, copied from the file)

Q| <repo>/workshop/vaults/languages/sutra.md | Stripping grammar from a problem statement cut GPT-4o math accuracy 90% -> 74% (CAVEWOMAN 2026)
Q| <repo>/workshop/vaults/languages/sutra.md | ~38% fewer real Claude tokens, all facts kept.
Q| <repo>/workshop/vaults/languages/sutra-glyph.md | Claude bills an image by area: ceil(w/28)*ceil(h/28) tokens (+3 per image; confirmed with the count_tokens API)
Q| <repo>/workshop/vaults/languages/sutra-glyph.md | same 7px pixels cropped short: 19/25; 6px: 14/25; 5px: 0/25. Digits fail first, silently
Q| <repo>/workshop/vaults/languages/sutra-glyph.md | never image terse shorthand (sutra) at small px: decision flipped in test
Q| <repo>/workshop/vaults/languages/sutra-glyph.md | shape questions (trend, spikes, level shifts, cycles, hot spots, clusters): send a chart, not numbers
Q| <repo>/workshop/vaults/languages/longrun.md | 395 vs 22,003 tok, 21/21. Charts give no exact values
Q| <repo>/workshop/vaults/languages/longrun.md | the full 88.6k-token memory scored 33/36 with readers [M]
Q| <repo>/workshop/vaults/languages/longrun.md | 0 invented answers in 36 questions, 0/24 capitulations under pressure [M]
Q| <repo>/workshop/vaults/languages/ops-lean.md | Startup material is re-sent on every turn, so one token cut from startup saves about k+1 tokens per k-turn chat.
Q| <repo>/workshop/vaults/languages/ops-lean.md | Measured: cutting startup from ~3.5k to ~1.5k raised the combined saving from 26.8x to 34.3x.
Q| <repo>/workshop/vaults/languages/ops-lean.md | each helper costs ~65k tok overhead (measured, 3 runs)
Q| <repo>/workshop/vaults/languages/braid.md | v2.3 words (owner, once, none, wow, by, enough, with, vow, mend, wild pack) are NOT tested yet.
Q| <repo>/workshop/vaults/languages/braid.md | the small proof-marked language Max and Claude built (v2.3)
Q| <repo>/workshop/vaults/languages/receipt-cage.md | A claim that keeps one true word and changes another
Q| <repo>/workshop/vaults/languages/receipt-cage.md | Cost: only 2 of 6 honest claims were QUOTED as first written.
Q| <repo>/workshop/vaults/languages/indra.md | they bloated agent-written memories by 15-30%
Q| <repo>/workshop/vaults/languages/indra.md | 3.7k text + 9.2k image tokens answered all 42 Qs that a 42.7k raw log answered
Q| <repo>/workshop/vaults/languages/indra-corpus.md | the 16.4k-token always-loaded core answered ~24/36 and never invented an answer
Q| <repo>/workshop/vaults/languages/indra-corpus.md | without it a 6.4k core scored 9/36 on held-out questions (corrected key)
Q| <repo>/workshop/vaults/languages/indra-corpus.md | readers 33-35/36 from 0.9-2.4k-token contexts vs 33/36 for the 88.6k full memory
Q| <repo>/workshop/vaults/languages/ops-lean.md | In a reference project, startup at 1.5k gave a 34x combined saving; at 9.3k, only 16x.
Q| <repo>/workshop/research/2026-11-18_token-savers/1_claude-code-knobs.md | PostToolUse `updatedToolOutput` replaces what the model sees of a tool's result
Q| <repo>/workshop/vaults/languages/VAULT.md | None is a bench row of GithubMaster yet: ticket 13 there lists the strategies to
Q| <repo>/workshop/vaults/languages/VAULT.md | Nobody edits a page here by hand: a new version is copied in whole from the account.
