"""Deterministic pilot cells: 20 objects, 5 per object. Arm B rotates six reactors and draws a lens card from creativity_lenses.md, seed 7."""
import json, pathlib, random, re

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = HERE / "pilot"
OUT.mkdir(exist_ok=True)
OBJECTS = """shared/registry.chain.jsonl shared/writer.chain.jsonl shared/readbacks.chain.jsonl shared/fascination.chain.jsonl shared/drift.chain.jsonl
tv-guard/data/session.chain.jsonl tv-forward/data/forward.chain.jsonl data/nightly/NIGHTLY_LOG.jsonl data/stocks/ACTIONS.jsonl brain/_sleep/roots.tsv
brain/_sleep/settled.tsv brain/_sleep/manifest.tsv brain/note_reads.json brain/_lineage.md brain/_decisions.md brain/library/catalog.jsonl
plans/MAX_QUOTES.json plans/PURPOSE_LOG.jsonl skill-library/lineage-ledger/LINEAGE.jsonl GRAVEYARD.md""".split()
REACTORS = ["birth-by-use", "empty-regions", "mechanism-card", "max-wish", "negative-space", "lens-verbalized"]
rep = (ROOT / "brain/library/memory-vein/reports/creativity_lenses.md").read_text(encoding="utf8")
lenses = re.findall(r"^(\d+)\. ([^|\n]+\|[^|\n]+\|[^|\n]+)\|", rep[rep.index("**2. Lens cards"):], re.M)
print("lens cards", len(lenses))
r = random.Random(7)
r.shuffle(lenses)
cells, i = [], 0
for o in OBJECTS:
    for k in range(5):
        cells.append(dict(cell=f"B{len(cells) + 1}", object=o, reactor=REACTORS[i % 6], lens=lenses[i % len(lenses)][1].strip()))
        i += 1
for w in range(2):
    (OUT / f"cells_B{w}.json").write_text(json.dumps(cells[w * 50:(w + 1) * 50], indent=0), encoding="utf8")
(OUT / "objects_A0.txt").write_text("\n".join(OBJECTS[:10]) + "\n", encoding="utf8")
(OUT / "objects_A1.txt").write_text("\n".join(OBJECTS[10:]) + "\n", encoding="utf8")
print("cells", len(cells), {x: sum(c["reactor"] == x for c in cells) for x in REACTORS})
