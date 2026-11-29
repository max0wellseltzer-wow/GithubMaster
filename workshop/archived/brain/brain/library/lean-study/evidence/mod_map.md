# max-buttons mod map (read-only survey, 2026-10-31)
Paths: M = C:\Users\Max\.claude\mods\max-buttons ; T = hooks\tools.tsx ; R = hooks\register.tsx ; D = .claude-plugin\types\claude-code\index.d.ts

## 1. /handoff: who clears, pastes, sends
- Button: R:176 sets atom 'confirm'; R:144-159 shows "Are you sure?"; Yes (R:150-156) does $.prompt.submit({text:'handoff', asUser:true}). Cancel/"writing handoff... (cancel)" = R:158, R:175 (atom reset only).
- The mod does NOT clear (test: hooks\buttons.test.tsx:39; comment R:126). The model's /handoff skill writes the note and starts brain\copy_handoff.ps1 -Delay.
- copy_handoff.ps1: finds WindowsTerminal (:35), waits until Max idle 4 s (:46-49, 120 s cap), forces window front (:52-59), writes "<epoch ms> <note path>" to ~\.claude\handoff_send (:75), SendKeys "/clear" + ENTER (:76), polls the file every 500 ms up to 20 s (:78-82). Aborts if focus moves or Max presses a key (:67-68).
- Mod side: on 'session.end' with reason 'clear' (T:567-578) takeHandoff reads that file (T:535-546; must be under 30 s old, T:16), empties it, then $.clock.after(1000, $.prompt.submit({text: note, asUser:true})) (T:574).
- Trigger + cancel key: yes for the pasting half. The clear half needs a way to clear: the mod has no verified clear call ($.command.run({command:'clear'}) is used only for 'compact'/'model', T:1089, R:168; I did not confirm 'clear' works there). Cheapest design: reuse the handoff_send file and session.end hook (T:567) unchanged, and fire the existing R:150-156 path from a trigger (timer, turn.complete T/R:127, or cache-age check). A cancel key = the Cancel button (R:158) or a toast with a button; there is no global hotkey API I found in this survey.
- Note: handoff_watch.py (~/.claude/hooks, settings.json UserPromptSubmit) only marks notes resumed and blocks an old TICK; it no longer triggers anything (its docstring :1-8).

## 2. Intercepting a prompt before send
- API: on('prompt.submit', ($, e, next) => ...) , D:4242-4252 (type PromptSubmitInput D:9609). Fires before the turn starts. Rewrite with next({...e, text}); stop with {drop: reason}; e.context lets a hook attach hidden blocks (D:9644-9648). Caveat: a failing hook lets the prompt through unless .catch is added (D:4249-4250).
- Show a choice and keep text: not used by the mod yet (no on('prompt.submit') in hooks; grep). Pattern that exists: an "asking" row in the AbovePrompt render (T:~1086-1112, question() called at R:142) with buttons, driven by an atom; $.prompt.read() gets the box text (T:346, T:1101), $.prompt.fill({text, mode:'replace'}) puts text back (T:336, T:1280). So: on prompt.submit -> if stale cache/big context, return {drop:'...'}, set atom, fill the box with e.text, render two buttons; the Yes button calls $.prompt.submit({text, asUser:true}) (as T:312). Whether drop leaves the box text in place is unverified, so fill it back explicitly.
- Context size and last-reply time at that moment: yes. Atoms ctxTok/ctxWin set by measureInto (T:901-905) from 'session.measure' (T:580) and $.session.usage() (D:2918, SessionUsage D:12472, context = status-line figures); lastDone = ms of last main reply (T:883, read at T:591). turn.start already does the cache-expired check but only toasts, after the turn starts (T:585-596; CACHE_MIN constant).

## 3. What the mod adds to the model's context
- Hooks registered (grep of on(...)): session.start/end/measure/compact, turn.start/step/complete, model.complete, agent.spawn, tool.call, ui.render. NONE of prompt.section / prompt.compose / prompt.context / prompt.attachment / tool.describe / tool.register / command.register, which are the APIs that add system prompt, tools or reminders. So interactive mode adds 0 standing tokens, same as headless.
- Conditional text only: Bash/PowerShell cut notes in tool results (cap.ts:55,74), memo stubs "not sent again" and clipped errors (memo.tsx:4-9, :163, :186), deny messages (look-only T:654, subagents off T:644), the handoff note and any waiting prompt as user messages (T:574, T:312).
- Side effect worth knowing (inference, not measured): Cheap mode swaps the model per step (T:613) and effort changes per step; a different model/effort can miss the prompt cache.

## 4. What runs repeatedly
- $.clock.every(30000) (T:560): every 30 s, clock.now + atom update, which re-renders the AbovePrompt meter (reads about 14 atoms, T:1288-1306). Handle is not kept or cancelled; session.start fires once per load (comment T:566), so likely one timer, but a repeated session.start would stack. Cheap.
- $.clock.after one-shots: wait-for-reset (T:316), handoff send (T:574). Free.
- Per tool call: $.fs.stat on every Read (memo.tsx:178); Bash/PowerShell output scan; if cut, 1 write out-NN.txt (50 slots reused, T:672-681) plus store.get/set. changeStats reads and rewrites cap_stats.json (2.9 KB) on each cut and each model step (T:448-453, countStep T:514-531). Small, but about one disk read+write per step.
- No fs.watch, no setInterval, no subprocess spawned by the mod (grep: only 'agent.spawn' hook). scan\scan_prompts.py is a manual script (found_prompts.json 106 KB, last made Oct 30).
- Outside the mod, per prompt: python turn_log.py prompt, python handoff_watch.py, python turn_log.py stop (settings.json ~185-205): 3 interpreter starts per prompt cycle. Per refresh: statusline.py (section 6). Nothing here looks heavy for 3.9 GB; the python starts are the main repeated process cost.

## 5. hooks\cap.ts and NOCAP
- Only Bash and PowerShell output (T:659-704). Modes cap.ts:6-11: on = over 400 lines or 20,000 chars, keep 60 head + 60 tail + 40 error/warn lines; tight = 200 lines / 10,000 chars, 40+40+20; errors = 100 lines / 8,000 chars, head 0, tail 20, 40 signals (Max picks it only). off = uncut for one reply, then auto (T:895-898).
- auto (default): on below 150,000 context tokens, tight above (AUTO_TIGHT_AT cap.ts:21; T:510). Repeated identical lines of 3+ collapse to "[same line xN]" (cap.ts:37-49). Lines over 300 chars clipped; final char-level cut if still too big (:78-81).
- Full output is saved to mods-data\max-buttons\out\out-NN.txt (50 reused slots) and the note tells where (cap.ts:55).
- NOCAP: if the command text contains the word NOCAP, no cut and no repeat-stub (T:665, T:667-669). Last change: tight loosened 2026-10-31 (cap.ts:8).

## 6. statusline.py (121 lines; settings.json:216-219)
- Shows: model | folder | git branch | context bar % | session $ | plan left per window (5h, wk with reset weekday) | warnings (mem commit over 85%, disk under 15 GB, audit failures) | "rent N cents" and "cold $" over 150k | tool calls per reply (last 20) | FABLE flag | cache minutes or "cache cold" warning.
- Subprocess per refresh: one, `git -C cwd branch --show-current` (line 17, timeout 2 s), plus the Python interpreter itself. A 5 s watchdog exits it (line 6).
- Other work per refresh (not subprocesses): reads the last 400 KB of the transcript and JSON-parses assistant lines (lines 88-108); GlobalMemoryStatusEx and disk_usage (60-70); reads state\audit.json (71); reads limit_log.jsonl.last, appends only when percentages change (45-56).
- Cacheable: (a) git branch: read .git\HEAD directly or cache by cwd+HEAD mtime, removing the subprocess; (b) transcript calls/reply: cache by transcript size/mtime (or only recompute when size changed) in a small file; (c) audit.json and disk check: cache for 60 s. Refresh rate is set by Claude Code, not measured here.
