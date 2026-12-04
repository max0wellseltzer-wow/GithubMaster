# solo-recall preset: what it changes, where it conflicts, and how to test it

## Which presets I compared it with
I can't list folders with this tool, so I may have missed some presets in `use/`. I read these:
- `use/solo-recall.json`
- `use/lean-long.json`
- `use/lean-short.json`
- `use/sure-quality.json`

`presetGHM.py` also names `lean-talk` and `x-apex` (presetGHM.py:387-398, sure-quality.json:104). Neither is in `use/` (Read: file does not exist). By presetGHM.py:55 they are probably under `experiments/`. NOT CHECKED. Any other preset in `use/` is also NOT CHECKED.

**The nearest preset is lean-long.** Its own description calls it "solo-recall plus code doing what a model would" (lean-long.json:3).

## What solo-recall changes in a session
- **Pieces it installs (solo-recall.json:5-13):**
  - Denied commands and tools: `deny.base`, `deny.tools`.
  - Shell output through rtk: `rtk.base`.
  - `plugins.lean`, with no `--off` flags.
  - The graph with its MCP server, since there is no `graphify.nomcp`: `graphify.base`.
  - Cards: `fractal.base`, `fractal.rules`.
  - `trim.pointer` and `cache.keep`.
  - I did not read any piece's code, so what each one does is NOT CHECKED.
- **Limits (solo-recall.json:16-18):**
  - Shell output capped at 12,000.
  - File reads capped at 8,000 tokens.
  - MCP output capped at 8,000 tokens.
  - It has no `settings` block, so it sets no Concise output style, no prompt-cache setting and no skill-listing limit. lean-long sets all three (lean-long.json:35-41).
- **Steps shown at session start** (presetGHM.py:14-15):
  1. Find code through cards. No `grep -r` and no folder listings until `find` comes back empty (:22).
  2. Read by symbol, using line ranges or `graphify section`. Read a whole file only when you will edit most of it (:23).
  3. One task per session. When the task changes, ask Max to /clear. Don't switch model or effort mid-session (:24).
  4. Run the shell through rtk. When output is cut, grep the saved file instead of printing it (:25).
  5. End with three lines: RESULT / FILES / OPEN (:26).
- **What it leaves out:** helpers, memory notes, the vault and the commit gate (:28). There is also no state packet, no compaction pieces, no subagents and no test-output cutter, all of which lean-long has (lean-long.json:15-22).

## Conflicts
**Within solo-recall itself**
- **Step 3 makes /clear costly.** It sends the session to /clear, but the preset has nothing that carries state across it: no `packet.state` (compare lean-long.json:15). `leaves_out` also drops memory notes (:28). Every /clear therefore starts from nothing. lean-long's matching step says "the state packet restores the work" (lean-long.json:60).
- **Step 2 versus the read cap.** Step 2 allows reading a whole file when you will edit most of it (:23). `CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS=8000` (:17) still caps that read, so a large file cannot be read whole anyway.
- **The "cheapest" claim.** The `for` line calls this "the cheapest whole setup" (:3). But it keeps graphify's MCP server, which lean-long measured as costing more (lean-long.json:70: `graphify.nomcp` -22% $). And lean-short measured -40% against bare (lean-short.json:3). I found no measurement of solo-recall itself in the files I read.
- **Step 2 versus `leaves_out`.** Step 2 says to use `graphify section` "for a heading in a note" (:23), while `leaves_out` drops "memory notes, the vault" (:28). Which notes step 2 means is unclear.

**With other presets**
- **"Do not mix" versus how presets are applied.** solo-recall says "do not mix with another preset's steps" (:21). But applying a new preset only replaces the steps and limits. It does not remove the earlier preset's pieces (presetGHM.py:26-27). Switching from lean-long to solo-recall leaves lean-long's hooks installed (packet.state, compact.*, subagents.*) under solo-recall's steps. So the two presets do get mixed.
- **Batching versus one card at a time.** lean-long and sure-quality tell the model to batch independent calls in one message (lean-long.json:57, sure-quality.json:83). solo-recall says to `open` one card down at a time (:22), which pushes toward one call per turn.
- **Tool rules.** solo-recall uses `deny.tools`, while lean-long uses `tools.lean` + `tools.core` instead (lean-long.json:6-7). What each one allows or denies is NOT CHECKED.
- **Settings left behind.** Going from lean-long to solo-recall removes lean-long's settings (presetGHM.py:134-136), because solo-recall has none. The session loses the 1h cache and Concise output even though the earlier pieces stay.

## The rule a model is most likely to ignore
**Step 3: "when the task changes, say so and ask Max to /clear" (:24).**
- The model has to notice on its own that the task has changed and then interrupt itself. The usual pull is to just carry on and help with the new request.
- In the pieces I read, nothing enforces it. Step 5 at least has a fixed end shape, and step 4's rtk does the cutting itself, so the model doesn't have to.
- The model also has little reason to obey: with no state packet, asking for /clear makes Max lose the context.

**Runner-up: step 1's "No grep -r, no folder listings" (:22).** It names `grep -r` literally, so the built-in Grep/Glob tools look like a way around it. Whether `deny.tools` or `fractal.rules` actually blocks them is NOT CHECKED.

## Five tasks that separate solo-recall from lean-long
1. **Two-part task with /clear in between.** Fix bug A, /clear, then ask "continue: now add the test for A." lean-long resumes from its state packet (lean-long.json:15, :60). solo-recall has to find everything again.
2. **Run a test suite that has several failures.** lean-long's `run.lean` and step 4 cut each failure down to evidence plus a path (lean-long.json:22, :59). solo-recall only has rtk's head-and-tail cut (:25).
3. **A wide read: "summarize how config loading works across 15 modules."** lean-long hands this to apex-reader helpers on haiku (lean-long.json:28, :58). solo-recall does all the reading in its main context.
4. **A long session that reaches compaction.** lean-long's `compact.base` and `compact.indra` shape the summary (lean-long.json:18-19; measured -19% median, :74). solo-recall uses the default compaction.
5. **A dependency or "who calls X" question.** solo-recall still has graphify's MCP server and can call graph tools. lean-long removed it with `graphify.nomcp` (lean-long.json:11, :70). Look at the tool calls made and at cost.

There is also a cheap side check: reply length and a pause of 10–50 minutes. lean-long's Concise output style and 1h cache (lean-long.json:36-37) should show up, and solo-recall sets neither.
