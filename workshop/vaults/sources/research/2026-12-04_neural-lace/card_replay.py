"""Evidence for ticket 03 (neural-lace map), not a tool: replay the CARDS route.focus would have shown. Episodes in time order; before each one, ask the table learned
from the earlier ones only, keep what the hook keeps (up to 3 plain file names that exist inside the checkout; no command), and
count: a card shown, a card with a named file the episode then touched, and the same not counting files most earlier episodes touched.
    python3 -I -B workshop/vaults/sources/research/2026-12-04_neural-lace/card_replay.py <checkout> <transcripts folder>
Run 2026-12-04 in a cloud container on its own 109 transcripts (mostly one long session and its helpers): a card in 18 of 80
episodes that touched a file, 9 of the 18 named a file the episode then touched, and 0 search calls came before those hits.
"""
import os, sys
from collections import Counter
from pathlib import Path
top = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(top / "loadout/kits/find/route/route.focus"), str(top / "loadout/kits"), str(top / "loadout/kits/find/index/index.synapse"), str(top / "loadout")]
import synapse, route_focus as focus
eps = synapse.episodes_of(synapse.transcripts_in([Path(sys.argv[2])]), top)
table, real_top, touched, before = synapse.Table(), os.path.realpath(top), Counter(), 0
with_files = shown = hit = hit_rare = named = named_hit = searches = 0
for ep in eps:
    files_touched = {t for t in ep["targets"] if not t.startswith("$ ")}
    if files_touched:
        with_files += 1
        offered = [t for _, t in table.ask(ep["terms"][:], focus.ASK, top) if not t.startswith("$ ") and focus.inside(real_top, top, t)][:synapse.MAX_NAMED]
        if offered:
            shown += 1; named += len(offered)
            right = [t for t in offered if t in files_touched]
            named_hit += len(right); hit += bool(right)
            hit_rare += any(not (touched[t] >= synapse.LAW_AT and 2 * touched[t] > before) for t in right)
            if right:
                first = next(i for i, (_, got) in enumerate(ep["calls"]) if any(t in got for t in right))
                searches += sum(1 for search, _ in ep["calls"][:first] if search)
        touched.update(files_touched); before += 1
    table.learn(ep)
print(f"episodes with a prompt: {len(eps)}; that touched a file: {with_files}")
print(f"a card would have been shown in {shown} of {with_files} ({shown / with_files:.3f}); silent in {with_files - shown}")
print(f"cards naming a file the episode then touched: {hit} of {shown} ({hit / shown:.3f})")
print(f"the same, not counting files that over half the earlier episodes touched: {hit_rare} of {shown} ({hit_rare / shown:.3f})")
print(f"files named: {named}; of them touched: {named_hit} ({named_hit / named:.3f})")
print(f"search calls made before the first named file was touched, in the {hit} hit episodes: {searches}")
