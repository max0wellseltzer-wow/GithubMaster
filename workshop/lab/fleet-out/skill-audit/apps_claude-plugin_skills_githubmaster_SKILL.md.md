# Audit of `apps/claude-plugin/skills/githubmaster/SKILL.md`

**Verdict: mostly yes.** The skill covers what its description lists, except repair. The description promises to "check or repair" a folder, but the body only gives a way to check one, plus a way to install missing programs. Every `ghm` subcommand and flag in the skill exists in `loadout/ghmGHM.py`.

## Scores

| Criterion | Score | Why |
|---|---|---|
| Description matches body | **3/5** | Repair of hooks or missing pieces is promised (`SKILL.md:3`) but has no step in the body. |
| Steps a model can follow | **4/5** | The commands are exact and match the code. A few rows are ambiguous (`--week`, `init` kinds). |
| Named files exist | **5/5** | The skill names only `/githubmaster:install`, and `apps/claude-plugin/commands/install.md` exists. That command's next step, `/githubmaster:init`, also exists (`commands/init.md`). |
| No step contradicts another | **4/5** | "One call per action" is contradicted by two-call rows, and `init --yes` is left off the ask-first list. |

## What the code confirms

- `ghm version` exists (`loadout/ghmGHM.py:762-764`).
- `init` takes `--kind` (`seed`, `project`, `prototype`, `existing`), `--purpose`, `--stack`, `--owner`, `--install-tools` and `--yes` (`ghmGHM.py:269-274`). With no terminal, it refuses unless both a folder and `--yes` are given (`ghmGHM.py:278-280`). This matches the rule at `SKILL.md:33`.
- A start in a folder that already has files is refused (`ghmGHM.py:289-291`). This matches `SKILL.md:38`.
- `plan` runs `applyGHM.py … --plan` (`ghmGHM.py:788-789`).
- `apply`, `doctor` and `usage` are passed straight to their tools (`ghmGHM.py:780-787`).
- `api` accepts exactly `status|stacks|presets|pieces|programs|plan|usage` (`ghmGHM.py:239`). This matches `SKILL.md:28`.
- The doctor prints `<repo>: alive` or `N faults`, then one indented line per fault (`loadout/doctorGHM.py:570-572`). This matches `SKILL.md:21`.
- `uninstall` without `--yes` only prints what it would do (`ghmGHM.py:532-534`). This matches `SKILL.md:25,36`.
- `update` also runs the recorded stacks again on every tracked workspace (`ghmGHM.py:366-375`).
- NOT CHECKED: whether `applyGHM.py --plan` really writes nothing. Only `README.md:200` says so.
- NOT CHECKED: whether `applyGHM.py` accepts `--without`. Only `README.md:211` says so.

## Defects

1. **`SKILL.md:3` (repair is promised, but there is no repair step).** The description covers "check or repair one (hooks not running, a piece missing…)". The table (`SKILL.md:17-26`) only diagnoses with `ghm doctor`; it never says how to fix a fault the doctor finds. The doctor's own docstring says repair belongs to apply: "applyGHM.py brings a workspace up to date; this says whether it is" (`doctorGHM.py:15`). `README.md:23,202` says `apply <repo>` without a stack is the update.
   **Fix:** add a row: "doctor shows faults → `ghm apply <folder>` (runs the recorded stacks again; ask first), then `ghm doctor <folder>`."

2. **`SKILL.md:9` (contradicts the table).** It says "every action below is one `ghm` call", but the rows at `SKILL.md:20`, `:22` and `:25` each need two calls.
   **Fix:** reword to "each action below is one or two `ghm` calls, in the order shown."

3. **`SKILL.md:35` (`init` is missing from the ask-first list).** `ghm init … --yes` creates folders and applies a stack, and with `--install-tools` it installs programs (`ghmGHM.py:314-326`). The rule only lists `apply`, `ready --install-tools`, `update` and `uninstall --yes`. The rule at `:33` says to ask the questions, but not to get a yes before running. `commands/init.md:16` does require one ("Say exactly what will happen, and wait for a yes").
   **Fix:** add `init` to the list at `:35`.

4. **`SKILL.md:19` (`init` is incomplete next to the command and the code).** It leaves out `--kind existing` and `--install-tools`. Both are valid (`ghmGHM.py:269,273`), and `commands/init.md:18` uses both. A model following the skill can't add programs during setup, and gets steered to plan/apply for folders that already have work.
   **Fix:** show `--kind <seed|project|prototype|existing> … [--install-tools] --yes`. Alternatively, point to `/githubmaster:init`, which already has the full question flow (`commands/init.md:8-19`).

5. **`SKILL.md:33-34` (no list of the questions to ask).** "Ask the questions yourself" doesn't say which questions to ask, or what stack to recommend. `commands/init.md:10-15` does: kind, purpose, stack (`knowing` after a seed, `lean` on an existing folder), and whether to install tools.
   **Fix:** list those questions in the skill, or say "follow `commands/init.md` steps 1–6."

6. **`SKILL.md:23` (`--week` usage is unclear).** "`ghm usage <folder>` or `--week`" could be read as a separate command. The real form is `usageGHM.py <repo> --week` (`usageGHM.py:6`).
   **Fix:** write `` `ghm usage <folder>` (per session) or `ghm usage <folder> --week` (per week) ``.

7. **`SKILL.md:24` (update side effects not stated).** `update` runs `git pull --ff-only` on a clone, or reinstalls the package (`ghmGHM.py:350-365`). It then runs the stacks again on every tracked workspace (`ghmGHM.py:369-375`). The skill doesn't mention `--no-apply` (`ghmGHM.py:366`), which updates only GithubMaster.
   **Fix:** add "(`--no-apply` to update only GithubMaster, not the workspaces)" so the model can describe exactly what it is asking permission for.

8. **`SKILL.md:3` and `:26` (presets are left out).** The description says "choose or apply a stack", and `README.md:133,156-173` puts presets beside stacks as the other way to set up a workspace. The skill only gives `ghm api presets` (`:28`), with no way to apply one. `ghm preset <list|apply ...>` exists (`ghmGHM.py:14,780`).
   **Fix:** add a row: "a whole preset → `ghm preset list`, then `ghm preset apply <preset> <folder>` (ask first)." The argument order follows `README.md:133`; NOT CHECKED in `presetGHM.py`.

9. **`SKILL.md:13` (minor: why to stop isn't explained).** `commands/install.md:13` ends by telling the user to "open a new terminal". The skill doesn't say that `ghm` will still be missing from PATH in the current session afterwards.
   **Fix:** add "after installing, the user must start a new terminal or session before `ghm` is found."
