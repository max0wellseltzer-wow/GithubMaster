<!-- rank 5; operator inversion (L2); generation 1; parents: deck:remember/vault.py; roots: deck:remember/vault.py; fitness 0.3701 = novelty 0.692 x heredity 0.495 x (0.6 + density 0.481) x (1 + outcross 0.0) -->
# vault
"""Obsidian vaults: the notes and links in every vault of every repo, and Deck's own state as a vault.
deck vault list                      each vault: where, notes, links, broken links
deck vault links NOTE                a note's links out and its backlinks
deck vault broken [VAULT]            links that point at no note (what Obsidian draws as an empty node)
deck vault export [DIR]              Deck's projects, tasks, notes, decisions, log as linked notes and a
canvas; DIR defaults to DECK_HOME/vault (never inside a repo)
A vault is a folder holding .obsidian/ or VAULT.md. Both link styles are read: [[wikilinks]] (found by note
name, as Obsidian does) and [text](relative/path.md) (brain's vault uses those). The vault's own
userIgnoreFilters (.obsidian/app.json) are kept. `deck lib scan` indexes vault notes and canvases too, so
`deck lib find` reaches them (deck/handoff/library.py).
WIKI = re.compile(r"!?\[\[([^\]|#^]+)(?:[#^][^\]|]*)?(?:\|[^\]]*)?\]\]")
def ignored(root: str) -> list:
return os.path.isdir(os.path.join(folder, ".obsidian")) or os.path.isfile(os.path.join(folder, "VAULT.md"))
def is_vault(folder: str) -> bool:
SKIP = {".git", "node_modules", "graphify-out", "__pycache__", ".venv", "venv", ".trash", ".obsidian"}
MDLINK = re.compile(r"\[[^\]]*\]\(([^)\s]+?\.md)(?:#[^)]*)?\)")
"""The vault's userIgnoreFilters, as relative path prefixes."""
with open(os.path.join(root, ".obsidian", "app.json"), encoding="utf-8") as fh:
got = json.load(fh).get("userIgnoreFilters") or []
except (OSError, ValueError, AttributeError):
return [str(x).strip("/") + "/" for x in got if str(x).strip("/")]
def find_vaults(roots: dict | None = None, depth: int = 4) -> list:
"""[(name, folder)] of every vault in the repos: a repo that is one, and folders up to `depth` below."""
for name, top in (roots or repos.all_repos()).items():
