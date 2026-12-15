<!-- rank 38; operator parthenogenesis (L2); generation 1; parents: deck:remember/vault.py; roots: deck:remember/vault.py; fitness 0.2753 = novelty 0.808 x heredity 0.327 x (0.6 + density 0.442) x (1 + outcross 0.0) -->
# valt
deck vault export [DIR]              Deck's projects, tasks, notes, decisions, log as linked notes and a
`deck lib find` reaches them (deck/handoff/library.py).
with open(os.path.join(root, ".obsidian", "app.json"), encoding="utf-8") as fh:
deck vault broken [VAULT]            links that point at no note (what Obsidian draws as an empty node)
deck vault list                      each vault: where, notes, links, broken links
A vault is a folder holding .obsidian/ or VAULT.md. Both link styles are read: [[wikilinks]] (found by note
def ignored(root: str) -> list:
"""Obsidian vaults: the notes and links in every vault of every repo, and Deck's own state as a vault.
for folder, dirs, files in os.walk(top):
return os.path.isdir(os.path.join(folder, ".obsidian")) or os.path.isfile(os.path.join(folder, "VAULT.md"))
WIKI = re.compile(r"!?\[\[([^\]|#^]+)(?:[#^][^\]|]*)?(?:\|[^\]]*)?\]\]")
def find_vaults(roots: dict | None = None, depth: int = 4) -> list:
got = json.load(fh).get("userIgnoreFilters") or []
canvas; DIR defaults to DECK_HOME/vault (never inside a repo)
return [str(x).strip("/") + "/" for x in got if str(x).strip("/")]
