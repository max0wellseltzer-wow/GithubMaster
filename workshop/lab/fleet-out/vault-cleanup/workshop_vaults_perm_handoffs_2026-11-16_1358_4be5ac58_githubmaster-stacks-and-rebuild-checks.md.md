I checked the note against the repo. Seven of its claims are out of date, one target path is gone, and its tags are fine. The diff only touches lines where something I read contradicts the note.

## Links (each target checked)

| Note line | Target | Result |
|---|---|---|
| 9 | `README.md` | exists |
| 10 | `workshop/maps/PIECES.md` | exists, generated (PIECES.md:3) |
| 11 | `workshop/bench/STACKS.md` | exists, generated (STACKS.md:3) |
| 12 | `C:\brain\brain\handoffs\2026-11-16_1320_…-self-guard.md` | NOT CHECKED (it is outside the repo). I also looked for it in the archived copy (`workshop/archived/brain/`, README.md:79) at `…/brain/handoffs/` and `…/handoffs/`. It is not at either path. |
| 14, 15 | `C:\Program Files\ClaudeCode\sacred\*.md` | NOT CHECKED (outside the repo) |
| 14 | `loadout/practices/README.md` | exists |
| 35 | `apply.py` | **broken**: `loadout/apply.py` does not exist. The tool is now `loadout/applyGHM.py` (README.md:99). |
| 35 | `seed.py` | exists (`loadout/starts/seed/seed.base/seed.py`) |
| 52 | `config/checks.txt`, `config/twins-allowed.txt`, `.githooks/pre-commit`, `.claude/settings.json` | all exist |
| 56 | `loadout/checks/rebuild/rebuild.judge/judge_check.py`, `ask()` | exists. `ask` is at judge_check.py:108, and the "about 2,000 tokens, 2 seconds" figure is at judge_check.py:16. |
| 63 | `graphify-out/graph.json` | exists (the file is too large to read). "623 nodes" NOT CHECKED. |

## Tags
The note has no tags or frontmatter. I sampled 5 other notes in the folder:
- Two have frontmatter, but neither has a `tags:` field: `2026-11-24_0026_…:1-8` and `2026-11-30_1334_…:1-5`.
- Three have no frontmatter at all: `2026-11-23_2132_…:1`, `2026-11-23_0839_…:1`, `2026-11-30_0638_…:1`.

So there is no tag mismatch to fix. The other 15 notes listed in VAULT.md:14-34: NOT CHECKED.

## Text repeated in another note
- **Lines 39–44** (Max's six quotes) are repeated in `loadout/practices/README.md:12-17`. That page names this note as its source (practices/README.md:20-21, VAULT.md:14), so this note is the original. Deleting the quotes would break that source link, so I kept them and added a pointer.
- Line 41 "Keep 8" also matches README.md:183.

## Claims that no longer match the repo
1. **L17 and L32**, `Slopvault1/` at the repo root: it is not at the root, and not in `workshop/vaults/` either.
2. **L26**, the `incidents` kind is "waiting": it now exists as a bench mode, not a kind. See README.md:351, README.md:368-369 and workshop/bench/incidents.txt:1-3.
3. **L35**, "installers only add (no way to remove a piece)": `mirrorGHM.py unapply` now removes a piece (mirrorGHM.py:3, mirrorGHM.py:14; README.md:110). "`apply.py` is 69 lines" points to a file that no longer exists.
4. **L40 and L67**, "GithubMaster holds no handoffs" and "never in GithubMaster": since 2026-11-18 this vault holds handoffs, and since 2026-11-27 it is the one handoff folder (VAULT.md:3-9; README.md:88-90; `GHM_HANDOFF_DIR` at settings.json:394).
5. **L61**, the `caveman:ultracave` skill: both caveman plugins are disabled (settings.json:397, :403). The mode variable is still set (settings.json:386). Also, `lean-talk` (which used caveman) was archived (README.md:177-178).

These claims still hold: the file deny list (settings.json:5-15), the `git add -A` deny (settings.json:112-115), and "Keep 8" (README.md:183).

NOT CHECKED: the commit range on L13, the uncommitted files in other repos (L21-24), the hooks on L50, the bench timings on L54, and the subagent rules on L55.

```diff
--- a/workshop/vaults/perm handoffs/2026-11-16_1358_4be5ac58_githubmaster-stacks-and-rebuild-checks.md
+++ b/workshop/vaults/perm handoffs/2026-11-16_1358_4be5ac58_githubmaster-stacks-and-rebuild-checks.md
@@ -9,12 +9,12 @@
 | The repo's map: kinds, checks, stacks, worktrees, how it guards itself | `C:\GithubMaster\README.md` |
 | Every piece, what it is, what it needs, which stacks hold it (generated) | `C:\GithubMaster\workshop\maps\PIECES.md` |
 | What stacks on what, and what each stack costs (generated) | `C:\GithubMaster\workshop\bench\STACKS.md` |
-| This session's note: what is true now, the other repos, what is open | `C:\brain\brain\handoffs\2026-11-16_1320_4be5ac58_githubmaster-self-guard.md` |
+| This session's note: what is true now, the other repos, what is open | `C:\brain\brain\handoffs\2026-11-16_1320_4be5ac58_githubmaster-self-guard.md` (outside this repo; not in the copy under `workshop/archived/brain/`) |
 | What changed, commit by commit (17 commits) | `git -C C:/GithubMaster log 7b1b37e..HEAD` |
 | Max's standing rulings, in his words | `C:\Program Files\ClaudeCode\sacred\max-rulings.md`, and `loadout/practices/README.md` |
 | Where a new file or folder may go | `C:\Program Files\ClaudeCode\sacred\new-files-and-folders.md` |
 
-GithubMaster's tree is clean except `Slopvault1/` (Max's vault, untracked). Nothing is pushed anywhere.
+On 2026-11-16 GithubMaster's tree was clean except `Slopvault1/` (Max's vault, untracked; no longer at the root). Nothing was pushed anywhere.
 
 ## Waiting on Max (asked, not answered)
 
@@ -23,13 +23,13 @@
    - `C:\brain`: the handoff note named above.
 2. Leave `C:\Autotrade` untouched (his directory marks it archived, read-only; he also said "apply to autotrade")? Recommended yes.
-3. Build an `incidents` kind next: each real mistake becomes a case the bench replays against the guards? Recommended yes.
+3. ~~Build an `incidents` kind next~~ Built as a bench mode, not a kind: `workshop/bench/incidents.txt`, run by `benchGHM.py --incidents`, results in `INCIDENTS.md`.
 4. Make `deny.base` ask Max before every `git commit`? Recommended yes.
 5. Where did he see "python did not find the executable"? Not reproduced: every `python` runs, the pre-commit hook passes through PowerShell, Token Optimizer's hooks run.
 
 ## Not done
 
-- `Slopvault1/` is still at the repo root. Move it to `workshop/vaults/` only when Obsidian is closed (it was open all session).
+- `Slopvault1/` was at the repo root; it is no longer there (nor in `workshop/vaults/`).
 - The two canvases were checked against the JSON Canvas format, never seen inside Obsidian.
 - Other kinds bred but not built: `briefs` (one budgeted piece owns what a session reads at start), `lanes` (one session, one worktree, one claimed set of folders).
-- Known weak spots: installers only add (no way to remove a piece); the skeleton exists twice (text in `seed.py`, files in `project.base`); `apply.py` is 69 lines.
+- Known weak spot: the skeleton exists twice (text in `seed.py`, files in `project.base`). (Since then a piece can be removed with `loadout/mirrorGHM.py unapply`, and `apply.py` became `loadout/applyGHM.py`.)
 
 ## What Max said this session (obey these; quoted exactly)
 
+Copied, with dates, to `loadout/practices/README.md` (the rows marked †); this note is their source.
+
 - "Do not over engineer or slop up our githubmaster folder whatever you do."
-- "my github master which is above all essential to stay concise and clean" (said after a handoff was written into it: GithubMaster holds no handoffs, prompts or session notes).
+- "my github master which is above all essential to stay concise and clean" (said after a handoff was written into it. Since 2026-11-18 handoffs that must outlive a session go only in `workshop/vaults/perm handoffs/`, on his word; see its `VAULT.md`).
 - "Keep 8" (send-backs before the gate shuts a response down).
@@ -58,10 +60,10 @@
 ## Suggested skills
 
-- `caveman:ultracave`: the reply style he switched on; it stays on until he says stop.
+- `caveman:ultracave`: the reply style he switched on then. Both caveman plugins are now disabled in `.claude/settings.json`, and `lean-talk` (caveman) is archived.
 - `mattpocock-skills:grilling`: he asks for "grill-me" rounds. Number the questions, give a recommended answer, word each so yes accepts it.
 - `graphify`: `graphify-out/graph.json` exists (623 nodes, docs included). Query it before reading files.
 - `librarian`: finds his library skills by name. Ones he names: `cross-breed`, `fascination-forge`, `mutation-forge`, `word-sex`.
 - `skill-maestro`: he invokes it. Run `score`, then rate each pick afterwards; it reports unrated runs as debt.
 - `superpowers:verification-before-completion`: before saying anything is done or passing.
-- `mattpocock-skills:handoff`: for the next handoff. It goes in Temp or `C:\brain\brain\handoffs`, never in GithubMaster.
+- `mattpocock-skills:handoff`: for the next handoff. It goes in `workshop/vaults/perm handoffs/`, named as its `VAULT.md` says (GithubMaster's one handoff folder since 2026-11-27).
```

The diff changes how the note reads, not just its facts: the note's present-tense lines become dated or marked as no longer true. The other way to keep it as a 2026-11-16 record is to leave the body alone and add a single "since then" section at the end.
