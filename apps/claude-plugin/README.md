# GithubMaster's Claude Code plugin

GithubMaster inside Claude Code: slash commands that run `ghm`, a skill that knows how, and a start check.
The marketplace that lists it is `.claude-plugin/marketplace.json` at the repository's root.

## Install it (inside Claude Code)

1. Type `/plugin marketplace add max0wellseltzer-wow/GithubMaster` and press Enter.
2. Type `/plugin install githubmaster@githubmaster` and press Enter.
3. Restart Claude Code. Type `/githubmaster:` to see the commands.

The plugin runs the `ghm` command; it does not carry GithubMaster itself. Without `ghm`, the start check says
the one line that installs it, and `/githubmaster:install` runs it for you.

## Commands

| Command | Does |
|---|---|
| `/githubmaster:install` | installs `ghm` on this computer (asks first) |
| `/githubmaster:init [folder]` | sets up a folder, one question at a time |
| `/githubmaster:doctor [folder]` | whether the workspace's pieces work |
| `/githubmaster:apply [stack]` | a stack on this folder, or its update |
| `/githubmaster:ready` | the programs the pieces need, and installs them |
| `/githubmaster:usage [--week]` | what sessions spent |
| `/githubmaster:update` | GithubMaster and every tracked workspace made current |
| `/githubmaster:uninstall` | GithubMaster out of this folder (shows what first) |
| `/githubmaster:dashboard [--lan]` | how to open the dashboard |

## Files here

| File | What it is |
|---|---|
| `.claude-plugin/plugin.json` | the plugin's name, version and description |
| `commands/*.md` | one slash command each (the table above) |
| `skills/githubmaster/SKILL.md` | the skill: when to use `ghm`, and which call does what |
| `hooks/hooks.json` | the start check: silent when `ghm` is installed, else says how to install it |
| `README.md` | this page |
