# Repeat the long-cheap way of working elsewhere

Max (2026-11-23): "I want all things/variables like settings to live in one place for ease of access and
improved organization. That one place is githubmaster." And: "We need the instructions on how to activate
any token saving measure that does not automatically get saved between sessions."

So the one place is the preset file, `loadout/presets/long-cheap.json`. It names every saving lever this
map's sessions use, including the ones that otherwise live only in Max's user settings on this PC: the
pieces, the limits (`env`), the settings (`settings`), why each lever without a bench row is in it by
judgment (`judged`), and what no file can hold (`outside`). Nothing about it is kept anywhere else.

A handoff is not enough to repeat it: a handoff carries what a session knew, not its settings.

## Use it

    python <GithubMaster>/loadout/presets/presetGHM.py show long-cheap
    python <GithubMaster>/loadout/presets/presetGHM.py apply long-cheap <folder>

`show` lists everything and checks this PC; `apply` installs it into the folder (run `git init` first) and
ends with the same check. Each line it prints is one of:

- `ok`: in place.
- `MISSING`: a plugin this PC lacks, with the command that gets it. A missing program (rtk, graphify, git)
  is shown in readyGHM's banner instead; `apply long-cheap <folder> --install-tools` installs it first.
- `BY HAND`: a step no file can hold, done each time: say yes to the graphify server the first time a
  session asks; type `/mattpocock-skills:handoff` yourself
  before a conversation has to carry over (Claude may not start that skill).

Apply again after a fresh clone: the limits and settings go into `.claude/settings.local.json`, which git
leaves out. A setting Max already set by hand in that file is kept, and `apply` says so.

## Which GithubMaster

Until branch `claude/githubmaster-refactor-932f78` is merged into `master`, the preset exists only in the
worktree `C:/GithubMaster/.claude/worktrees/gifted-lamarr-1781ec`. This prints a line once it is merged,
and nothing before:

    git -C C:/GithubMaster log --oneline -1 master -- loadout/presets/long-cheap.json
