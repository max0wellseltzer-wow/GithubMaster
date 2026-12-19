## What lean-lang changes

lean-lang says it is "lean-long plus Max's saving languages" (loadout/presets/use/lean-lang.json:3). It has not been measured. It stays only "if its arms beat lean-long (ticket 13)" (lean-lang.json:3). Compared with lean-long, the file differs in these ways:

| Area | lean-lang | lean-long |
|---|---|---|
| Skills | Adds `skills.lang` with sutra, longrun, ops-lean and indra (lean-lang.json:17). Their four descriptions are listed at every session start, about 1,100 bytes (lean-lang.json:39) | No skills listed. "Never install one: +136 tokens a request" (lean-long.json:61) |
| Skill listing budget | `0.03` (lean-lang.json:36) | `0.001` (lean-long.json:40) |
| Caveman | `CAVEMAN_DEFAULT_MODE: ultracave` (lean-lang.json:29). The caveman plugin must be installed (lean-lang.json:65-66) | Left out on purpose (lean-long.json:51). The plugin is switched off (lean-long.json:9) |
| context7 | Plugin not switched off (lean-lang.json:7). Step 3 sends library docs to it (lean-lang.json:52) | Switched off (lean-long.json:9) |
| graphify MCP server | On. You have to approve the server by hand (lean-lang.json:69-70). No `graphify.nomcp` | `graphify.nomcp` (lean-long.json:11): "-22% $ on a big repo" (lean-long.json:70) |
| Pieces missing | `tools.core`, `graphify.nomcp`, `compact.window`, `compact.indra`, `subagents.lean`, `run.lean` (compare lean-lang.json:4-18 with lean-long.json:4-23) | All present |
| Helpers (step 3) | "a subagent (haiku) that returns a card" (lean-lang.json:52) | apex-reader and apex-worker, plus `leanp.py` for side questions (lean-long.json:58) |
| Step 6 | Use /sutra for notes and briefs, /indra for memory, /ops-lean for handoffs, /longrun near the usage limit (lean-lang.json:56) | Find skills with the librarian and never install one (lean-long.json:61) |
| Step 7 | Adds "What Max reads stays plain English" (lean-lang.json:57) | Three-line end only (lean-long.json:62) |
| TOLL line | Missing | lean-long.json:55 |

The env limits, the 1h cache, the Concise style, memory off and away summary off are the same in both.

## Conflicts

**With lean-long's measurements**

These are the presets in the same folder that I could read.
- **Caveman.** lean-long found "caveman off beat every caveman mode". It adds: "ultracave +10% … dropped the must-say fact more often" (lean-long.json:51). lean-lang turns ultracave on anyway.
- **caveman and context7 plugins.** Having them on cost about 8% more, and "Neither was ever called (0 Skill, 0 MCP calls in 816 turns)" (lean-long.json:72). lean-lang needs both.
- **compact.indra.** Runs without it cost "+19% median" (lean-long.json:74). lean-lang leaves it out, even though it relies on indra for memory (lean-lang.json:56).
- **Helpers.** lean-long measured subagents.lean's lean-reader at 3,515 units against 22,708 for general-purpose, "-85%" (lean-long.json:50). lean-lang does not have that piece, yet step 3 sends all wide reading to subagents.
- **Skills.** lean-long says "Never install one" (lean-long.json:61). lean-lang installs four.

**With itself**
- "slower is allowed, more usage is not" (lean-lang.json:50) works against what the file adds: about 1,100 bytes of skill descriptions at every start (lean-lang.json:39), two plugins and the graphify MCP server. Its own `judged` block gives no measured saving for any of these. It says the numbers are "its author's own … none is a bench row here yet" (lean-lang.json:39).
- Ultracave replies (lean-lang.json:29) against "What Max reads stays plain English" (lean-lang.json:57). The caveman exemption covers only "code, commands, commits and anything written to a file" (lean-lang.json:42), so normal replies to Max are not exempt. Concise output style (lean-lang.json:33) shortens replies again on top of that.
- **Memory.** "Memory: /indra" and "Notes, memory … /sutra" (lean-lang.json:56) both claim memory. Meanwhile `autoMemoryEnabled: false` (lean-lang.json:34) and `leaves_out` names "memory notes" (lean-lang.json:77).
- **Handoffs.** /ops-lean is named for handoffs (lean-lang.json:56). `outside` also says to type `/mattpocock-skills:handoff` by hand because "Claude may not start that skill" (lean-lang.json:73-74). That gives two handoff routes and no rule for choosing between them.

**Drift guard.** presetGHM.py's selftest checks that lean-short, lean-talk and sure-quality still match lean-long (loadout/presets/presetGHM.py:369-407). It has no such check for lean-lang, so nothing would catch it if it fell further behind lean-long.

## Rule a model is most likely to ignore

**Step 6: calling /sutra, /indra, /ops-lean or /longrun by itself** (lean-lang.json:56).
- The only evidence here is that in lean-long's runs the plugins were "never called (0 Skill, 0 MCP calls in 816 turns)" (lean-long.json:72).
- The preset itself admits Claude "may not start" a handoff skill (lean-lang.json:74).
- The trigger for /longrun, "Usage near its limit", is something the session probably cannot see from inside. I did not check whether it can.

So the four skills are likely to cost their listing at every start and almost never be used. The runner-up is "plain English" losing to ultracave.

## Nearest preset

The nearest preset is lean-long, which lean-lang names as its base (lean-lang.json:3). sure-quality is lean-long plus extra pieces and quality steps (sure-quality.json:22-44, 88-90), so it is further away.

## 5 tasks that would show the difference from lean-long

1. **A long task with 5 or more compactions** (like ticket 26, lean-long.json:74). Tests the missing compact.indra and compact.window. Measure cost, and how much is re-read after each compaction.
2. **Wide reading across many files** that a helper must summarise. Tests general-purpose haiku against lean-reader/apex-reader. Measure units per helper.
3. **A question about a third-party library's API.** Only lean-lang has context7. Check whether it is actually called and whether the answer is right.
4. **Write a brief or handoff, then `/clear` and resume.** Check whether /sutra or /ops-lean fires without being asked, and what the resumed session pays in cost and gets right.
5. **A plain-English reply to Max that must contain one specific fact**, on a big repo (like ticket 21-e3). Tests whether ultracave drops the fact or breaks the plain-English rule. It also measures what the graphify MCP server costs compared with `graphify.nomcp`.

## Not checked
- **The full preset list.** The tool cannot list a directory, so I found presets by guessing names. In `use/` I read lean-long, lean-short, solo-recall and sure-quality. lean-talk and x-apex are mentioned (presetGHM.py:389, sure-quality.json:104) but are not at `use/<name>.json`. Presets can also sit under `experiments/` (presetGHM.py:55), which I did not look at.
- **The `skills.lang` piece and the four skill files.** Not read.
- **Whether every piece named in lean-lang exists.**
- **lean-lang's step size.** By my estimate its steps are about 790 bytes, under the 900-byte limit (presetGHM.py:358), but I did not count them exactly.
