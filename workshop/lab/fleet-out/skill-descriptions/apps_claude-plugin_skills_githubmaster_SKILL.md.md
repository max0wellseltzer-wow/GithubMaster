## The description now

`apps/claude-plugin/skills/githubmaster/SKILL.md:3`:

> Use when the user wants to set up a folder for Claude sessions with GithubMaster, check or repair one (hooks not running, a piece missing, a program like rtk or graphify not installed), choose or apply a stack, read what sessions spent, update GithubMaster, or take it out of a workspace. Runs the `ghm` command.

**What goes wrong with it:**
- **"set up a folder for Claude sessions"** is close to ordinary Claude Code setup: writing a CLAUDE.md, running `/init`, or adding settings by hand. "With GithubMaster" comes in the middle of the sentence, so it does little to narrow the match.
- **"hooks not running"** with nothing around it fits any Claude Code hook problem. The skill only fixes this through `ghm doctor` (SKILL.md:21).
- **"read what sessions spent"** fits general cost or token questions (`/cost`, API billing). The skill only reads `ghm usage <folder>` (SKILL.md:23).
- **The name "GithubMaster"** can pull in GitHub tasks like PRs, issues, Actions or `gh`. Nothing in the description rules them out.
- **Installing `ghm` itself** is handled by a separate command, `/githubmaster:install` (`apps/claude-plugin/commands/install.md:2`). The skill only checks for `ghm` and then sends the user there (SKILL.md:13). The description doesn't say this, so "install GithubMaster" could land on the skill.
- **Vocabulary the skill uses is missing:** `doctor`, `plan`, `uninstall`, and the kinds `seed`/`project`/`prototype` (SKILL.md:19–25). A user who says "ghm doctor says…" or "make a prototype workspace" gets a weaker match.

## The new description

> Runs GithubMaster's `ghm` command on a workspace (a folder Claude sessions work in). Use when the user names GithubMaster, ghm, a ghm stack or piece (e.g. `rtk.base`), or asks to: start a new seed/project/prototype workspace with `ghm init`; preview or apply a stack (`ghm plan`/`apply`); diagnose a GithubMaster workspace (`ghm doctor`, its hooks or pieces not working, rtk/graphify missing → `ghm ready --install-tools`); see session spend via `ghm usage`; update GithubMaster and its workspaces (`ghm update`); or remove it from a folder (`ghm uninstall`). Not for: installing ghm itself (use /githubmaster:install), GitHub repos/PRs/issues/Actions/`gh`, writing CLAUDE.md or Claude Code hooks/settings by hand, or Claude/API billing outside `ghm usage`.

## 8 requests that should pick it

1. "Set up ~/code/newthing as a GithubMaster prototype workspace with the default stack." → `ghm init … --kind prototype` (SKILL.md:19)
2. "What would applying the `research` stack to this folder change? Don't install anything yet." → `ghm plan` (SKILL.md:20)
3. "Apply that stack but leave out the graphify piece." → `ghm apply … --without` (SKILL.md:20)
4. "The GithubMaster hooks in this workspace stopped firing. What's broken?" → `ghm doctor` (SKILL.md:21)
5. "ghm says rtk isn't installed. Can you fix that?" → `ghm api programs`, `ghm ready --install-tools` (SKILL.md:22)
6. "How much did my sessions in this workspace spend this week?" in a GithubMaster folder → `ghm usage --week` (SKILL.md:23)
7. "Bring GithubMaster and all my workspaces up to date." → `ghm update` (SKILL.md:24)
8. "Take GithubMaster out of ~/old-project. Show me what it would remove first." → `ghm uninstall`, then `--yes` (SKILL.md:25)

## 8 near misses that should not pick it

1. "Install ghm on my laptop." → this belongs to `/githubmaster:install` (commands/install.md:2–13). The skill only sends the user there (SKILL.md:13).
2. "Open a PR on GitHub for this branch." → GitHub work, which only looks related because of the name.
3. "Why is my GitHub Actions workflow failing?" → CI, not a ghm workspace.
4. "Write a CLAUDE.md for this repo." → general Claude Code setup, not `ghm init`.
5. "My PreToolUse hook in .claude/settings.json isn't running." → a hook the user wrote, not a GithubMaster piece.
6. "How much have I spent on the Anthropic API this month?" → account billing, not `ghm usage`.
7. "Install ripgrep with brew." → a general package install. `ready --install-tools` only covers programs the pieces need.
8. "Set up a Python virtualenv and pre-commit hooks for this project." → general project setup that never mentions GithubMaster.

## Why this version works better

- **It leads with what's specific to the skill:** GithubMaster, `ghm`, stack/piece, and the kind words. The finder anchors on these and not on general phrases like "set up a folder" or "hooks".
- **Each action is paired with the `ghm` subcommand it runs**, taken from the table at SKILL.md:17–26. A request that uses either the task wording or the command name will match, and the description stays true to what the skill does.
- **Hooks, spend and tool installs are only claimed inside a GithubMaster workspace.** This removes the three broadest false matches.
- **The "Not for" line names the four likeliest wrong pulls:** the separate install command, GitHub work, general Claude Code setup, and billing. It also sends the first of these to `/githubmaster:install`.

**NOT CHECKED:** other skills or commands in the plugin (I only read `commands/install.md`; `install.md:13` mentions `/githubmaster:init`, which might overlap with `ghm init`), and the stack names that actually exist. The `research` stack in request 2 is only an example.
