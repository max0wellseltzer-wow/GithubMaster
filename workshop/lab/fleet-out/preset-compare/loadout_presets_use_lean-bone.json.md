I found the presets in `use/` by guessing file names. I read **lean-bone**, **lean-long**, **lean-short**, **solo-recall** and **sure-quality**. Other names I tried were not there (`lean`, `bare`, `lean-fast`, `lean-talk`, `x-apex`). Since I can't list the folder, there may be other presets in it: NOT CHECKED. I did not read the code behind any piece (`skills.skeleton`, `tools.core`, `fractal.rules`, etc.). So the "five rules" of the Skeleton style are NOT CHECKED.

## What lean-bone changes

Its own description calls it lean-long with the Skeleton output style on top and no subagents (`lean-bone.json:3`). So **lean-long is the nearest preset**. Compared with lean-long:

| Area | lean-bone | lean-long |
|---|---|---|
| Subagents | `tools.core --no-agents` (`:7`), "Agent/Task denied" (`:69`) | `tools.core` plus `subagents.base`, `subagents.lean` (`lean-long.json:7,20-21`) |
| Pieces dropped | none of `compact.indra`, `subagents.*`, `run.lean` in `:5-19` | `lean-long.json:19-22` |
| Piece added | `skills.skeleton` (`:19`) | — |
| Plugins | `plugins.lean` with no `--off` (`:9`) | turns off vercel, expo, frontend-design, caveman and context7 (`lean-long.json:9`) |
| Subagent env | no `CLAUDE_CODE_SUBAGENT_*` (`:21-29`) | haiku, effort medium (`lean-long.json:28-29`) |
| Output style | `Skeleton` (`:32`); judged "fewer turns (3.6 -> 2.5)" (`:39`) | `Concise` (`lean-long.json:37`) |
| Skill listing | `0.03` (`:35`) | `0.001` (`lean-long.json:40`) |
| Steps | no TOLL line, no "/clear on a new task, no model switch" step, context7 for library docs (`:49`) | TOLL (`:55`), step 5 (`:60`), helpers (`:58`) |

In practice a session reads everything in its main context and cannot hand work to a helper. It has caveman, context7 and the other plugins available. It gets a skill listing 30 times larger. Its reply style is meant to cut turns.

## Conflicts

**With other presets:**
- **`compact.indra` is dropped.** lean-long measured costs **+19% median** without it: "every run without it over every run with it" (`lean-long.json:74`). lean-bone gives no reason for leaving it out.
- **Caveman and context7 are left on.** lean-long measured them as never called and about 8% more expensive (`lean-long.json:72`). lean-bone even lists them as needed in `outside` (`:57-62`).
- **Skill listing budget.** lean-long chose 0.001 for "almost no skill listing; the librarian finds skills" (`lean-long.json:49`). lean-bone uses 0.03 (`:35`), and its reason is that this matches "Max's own settings" (`:42`).
- **The `/clear` step is missing.** It is in lean-long (`:60`), sure-quality (`:86`) and solo-recall (`:24`).

**With itself:**
- **Caveman: needed or not?** `outside` requires the caveman plugin (`:61-62`). Yet `judged` says caveman off "beat every caveman mode" and caveman modes "cost more" (`:43`). Only the default mode is left out; the plugin's load is still paid.
- **Two step 6s and no step 5** (`:51`, `:52`). Both say how to find skills. The first uses a short path, `librarian/find.py`. The second uses `python3 brain/skill-library/librarian/find.py`. Whether the short path resolves from the repo root is NOT CHECKED.
- **Large listing vs. "use the librarian".** A 3% skill listing (`:35`) sits beside a step that sends the session to the librarian (`:52`). The listing invites the session to pick from it directly.
- **`leaves_out` still says "helpers"** (`:69`), even though the preset denies subagents outright. That part is consistent, just said twice.
- **Steps 1 and 3 repeat each other** ("cards first, then line ranges", `:47`, `:49`).
- **Possibly too long.** The steps are written to `preset.md` and shown "at most 900 bytes" (`presetGHM.py:15,144`). sure-quality trimmed its steps "to fit 900 bytes" (`sure-quality.json:75`). By my rough count lean-bone's steps (`:46-53`) are about 870–880 bytes, close to the limit. Whether the end gets cut off is NOT CHECKED, since I didn't read the `fractal.base` code.

## Rule most likely to be ignored

**Steps 1 and 3: find code with `fractal.py find` / `open` before reading files** (`:47`, `:49`).

- `fractal.py` is a command-line tool unique to this repo. Grep, Glob and Read are built-in tools whose descriptions are always in the prompt, so a model reaches for them by habit.
- lean-long can hand wide reading to helpers that are told the card index (`lean-long.json:44`). lean-bone has none, so all searching happens in the main session, where Grep is the easiest option.
- Skeleton pushes toward fewer turns (`:39`). One Grep feels like fewer steps than `find` followed by `open`.
- Whether a hook enforces this rule (for example in `fractal.rules`): NOT CHECKED. As written, it is only advice.

A close second is step 3's "Library docs through context7" (`:49`). It only works if the plugin was installed by hand (`:57-58`), and lean-long found context7 was never called in 816 turns (`lean-long.json:72`).

## Five tasks to tell lean-bone from lean-long

1. **A wide-read task**, e.g. "find every caller of X across the repo and say how each one uses it." lean-long should send this to its read helper (`lean-long.json:58`); lean-bone can't. Compare main-context tokens, Agent calls (none expected under lean-bone) and correctness.
2. **A long task that compacts many times**, like ticket 26 (`lean-long.json:74`). This tests the missing `compact.indra`. Prediction: lean-bone costs more after each compaction.
3. **A question about a third-party library's API**, e.g. a pytest fixture-scope detail. lean-bone has context7 (`:49`, `:57`); lean-long has it off. Compare MCP calls, cost and whether the answer is right.
4. **"Use the right skill for X"**, where X is a skill in the library but not installed. This tests the 0.03 vs 0.001 listing (`:35`) against the librarian step (`:52`). Record whether the session calls `find.py` or picks from the listing, and the size of each request.
5. **A session with two tasks**: finish task A, then ask for unrelated task B. lean-long's step 5 says `/clear` (`:60`); lean-bone has no such step. Check whether it asks for `/clear`. Also check that both presets end with the RESULT / FILES / OPEN lines under Skeleton (`:53`).

The lean-bone numbers in its description (-56% haiku recall, -62% sonnet edit, `:3`) have no `measured` block or bench rows I could open. Those results are NOT CHECKED.
