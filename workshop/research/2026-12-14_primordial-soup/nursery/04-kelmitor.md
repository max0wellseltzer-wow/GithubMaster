<!-- rank 4; operator polyploidy (L2); generation 1; parents: piece:sweep.pycache x deck:commands/wip.py x deck:commands/shipped.py; roots: deck:commands/shipped.py, deck:commands/wip.py, piece:sweep.pycache; fitness 0.3841 = novelty 0.457 x heredity 0.664 x (0.6 + density 0.5) x (1 + outcross 0.15) -->
# sweep
Install the pycache sweep (sweep_pycache.py): after a command runs Python, the __pycache__ it left is removed.
"""deck wip: Max: warn at task add past N open tasks in a project (kanban)
"""deck shipped: last mile: committed, pushed, tracked
python <GithubMaster>/loadout/checks/sweep/sweep.pycache/install.py <repo>
Tests that run it: COVERED_BY."""
Moved unchanged from deck/base/extras.py. Tests that run it: COVERED_BY."""
python install.py --selftest
_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json
_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json
Copies sweep_pycache.py and kits/hookkit.py to .claude/hooks/ and adds it as a PostToolUse hook on Bash. Only
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
folders holding nothing but .pyc files go; virtual environments and .git are never walked. Says nothing. Stacks
COVERED_BY = ('tests/test_xbreed3.py',)
COVERED_BY = ('tests/test_xbreed4.py',)
on anything. Safe to run again.
cfg["wip_limit"] = 0 if a[0] == "off" else int(a[0])
rows = insight.shipped(os.path.abspath(_flag(a, "--dir", os.getcwd())))
n = int(cfg.get("wip_limit") or 0)
_json([{"ok": o, "check": c} for o, c in rows])
print(f"WIP limit: {n} open tasks per project" if n else "WIP limit off (deck wip N)")
print("\n".join(f"{'ok ' if o else 'NO '} {c}" for o, c in rows))
