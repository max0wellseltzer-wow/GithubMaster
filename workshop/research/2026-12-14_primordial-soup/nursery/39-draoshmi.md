<!-- rank 39; operator inversion (L2); generation 1; parents: deck:remember/mods.py; roots: deck:remember/mods.py; fitness 0.2747 = novelty 0.431 x heredity 0.598 x (0.6 + density 0.464) x (1 + outcross 0.0) -->
# mods
"""Plugins and mods: every one the repos hold, and whether this machine has it on.
deck mods [--json] [--all]       one line each: name, kind, repo, state, and how to turn it on
Found in every repo Deck knows (deck/remember/repos.py): .claude-plugin/plugin.json (a plugin, or a mod when its
hooks/hooks.json loads function-hook "modules" or it ships types/), and .claude-plugin/marketplace.json (each
plugin it offers, including ones that live only there, like GithubMaster's ghm-lean, ghm-guard, ghm-find,
State: a plugin is "on" or "off" by enabledPlugins in ~/.claude/settings.json (a repo's own settings are named
when they decide), "installed" when ~/.claude/plugins/installed_plugins.json has it, else "not installed". A mod
is "installed" when ~/.claude/mods/NAME (CLAUDE_CONFIG_DIR when set) or ~/.claude/skills/NAME holds it, and "differs" when that copy's files
are not the repo's (the copy runs; the repo is the backup).
# _runs: benchmark scratch (bench/save copies whole repos there: 96k files on the PC made deck mods run for minutes)
SKIP = {".git", "node_modules", "graphify-out", "__pycache__", ".venv", "venv", "archived", "archive", ".trash", "_runs"}
# data: a repo's raw data, results and records (repo-kit layout), never a plugin. Only the search skips it: a plugin's
# own data/ still counts when its copy is compared. C:\Autotrade\data alone (694k files) made deck mods take 81 s.
FIND_SKIP = SKIP | {"data"}
with open(path, encoding="utf-8") as fh:
except (OSError, ValueError):
def _is_mod(plugin_dir: str, meta: dict) -> bool:
for repo, top in (roots or repos.all_repos()).items():
"""Every plugin, mod and marketplace entry under the repos."""
def found(roots: dict | None = None) -> list:
return "types" in meta or (isinstance(hooks, dict) and "modules" in hooks)
hooks = _json(os.path.join(plugin_dir, "hooks", "hooks.json"))
for folder, dirs, files in os.walk(top):
dirs[:] = [d for d in dirs if d not in FIND_SKIP and (not d.startswith(".") or d in (".claude-plugin", ".claude"))]
