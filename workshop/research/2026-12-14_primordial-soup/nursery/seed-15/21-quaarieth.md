<!-- rank 21; operator horizontal (L2); generation 1; parents: skill:swarmvault x idea:Links_anddirectories x deck:commands/packets.py; roots: deck:commands/packets.py, idea:Links_anddirectories, skill:swarmvault; fitness 0.2875 = novelty 0.638 x heredity 0.368 x (0.6 + density 0.463) x (1 + outcross 0.15) -->
# swas
For onboarding, examples, command references, or troubleshooting, read the bundled `README.md`, `examples/`, `references/`, and `TROUBLESHOOTING.md` before improvising workflow advice.
- Work from the vault root.
- If the vault does not exist yet, run `swarmvault init`.
- Use `swarmvault demo --no-serve` when the user wants the fastest zero-config walkthrough before pointing SwarmVault at their own sources.
- Use `swarmvault scan <directory> --no-serve` when the user wants the fastest scratch pass over a local repo or docs tree without manually stepping through init + ingest + compile first.
- Read `swarmvault.schema.md` before compile or query work. It is the vault's operating contract.
- If `wiki/graph/report.md` exists, use it before broad repo search.
1. Initialize a vault with `swarmvault init` when needed.
2. Update `swarmvault.schema.md` before a serious compile. Use it for naming rules, categories, grounding, freshness expectations, and exclusions.
3. Use `swarmvault source add <input>` when the input is a recurring local file, local directory, public GitHub repo root, or docs hub that should stay registered.
8. Resolve staged work with `swarmvault review list|show|accept|reject` and `swarmvault candidate list|promote|archive`.
10. Use `swarmvault explore "<question>" --steps <n>` for save-first multi-step research loops, or `--format report|slides|chart|image` when the artifact should be presentation-oriented.

## transferred from deck:deck:commands/packets.py
def run(a: list, as_json: bool) -> int:
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
"""deck packets: state packets: checkpoints generated from the state, append-only, with quality tests and a staleness check
return shared("packets", a, as_json)
No test runs it yet: tests/test_plugins.py UNTESTED names it."""
EXAMPLES: list = []  # none: it starts something, or needs a live link
