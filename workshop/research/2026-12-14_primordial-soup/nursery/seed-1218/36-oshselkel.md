<!-- rank 36; operator symbiogenesis (L4); generation 1; parents: deck:commands/discharge.py x skill:swarmvault; roots: deck:commands/discharge.py, skill:swarmvault; fitness 0.278 = novelty 0.606 x heredity 0.374 x (0.6 + density 0.467) x (1 + outcross 0.15) -->
# swarmvaurge
"""deck discharge: a drafted handoff (Done / Left / Watch) from what Deck saw
Moved unchanged from deck/base/extras.py. Tests that run it: COVERED_BY."""
_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
COVERED_BY = ('tests/test_xbreed3.py',)
def discharge(a, as_json):
t = _task_or_active(s, a)
text = insight.discharge(s, t)
_json({"task": t["id"], "handoff": text})
print(f'  save it: deck handoff --task {t["id"]} "{text}"')

## organelle: skill:swarmvault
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
