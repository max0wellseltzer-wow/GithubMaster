---
name: mise-en-place
description: Kitchen discipline for scripts and tests - run a Python script or module under an audit hook (PEP 578) in a child interpreter and list every ingredient it reached for, against the declared inputs and outputs - UNDECLARED READ (a data file the recipe never listed, like a test quietly reading live data), UNDECLARED WRITE (a write, append, delete, rename or mkdir outside the declared outputs), SUBPROCESS and NETWORK events - with code imports and the interpreter's own files listed apart. Use this whenever a test or experiment must be reproducible from its listed inputs, before trusting a fixture-only test, when a script might touch live shared/ or data/ records, when a result differs between machines, or when Max asks what a command actually reads and writes. Pairs with live-root-pollution-guard, declared-count, data-hygiene and cold-replication.
---
# mise-en-place

## Pitch [IMAGINED]
A cook lays out every ingredient before the heat goes on. A recipe that reaches into the pantry mid-cook has a hidden
dependency: the dish cannot be reproduced from the card, and a second cook gets a different dish.

## Mechanism [REAL]
`sys.addaudithook` raises an event for every open (builtins and os.open, with mode and flags), os.listdir/scandir,
os.remove/rmdir/mkdir/rename, shutil.rmtree/move, subprocess.Popen, os.system and socket.connect. A bootstrap installs
the hook in a child interpreter, runs the target with runpy, and streams events to a log through a raw file
descriptor (no recursion). The parent classifies every path against declared globs relative to --cwd, dropping the
interpreter's own files (prefix, stdlib, site-packages, __pycache__) and listing .py reads as code.

## Procedure
1. Declare the recipe: `--reads "data/*.csv" --writes "out/*"` (repeat the flags; `dir/**` covers a tree).
2. Run: `python mise_en_place.py --reads ... --writes ... -- script.py args` or `-- -m pytest -q tests/test_x.py`.
3. Every UNDECLARED READ is a hidden input: make it a fixture or declare it. Every UNDECLARED WRITE outside a temp
   dir is a pollution risk (check with live-root-pollution-guard). SUBPROCESS/NETWORK in a unit test is a smell.
4. Paste the clean report (0 undeclared) beside the result it supports.

## Usage
```
python mise_en_place.py --reads "data/a.csv" --writes "out/*" -- job.py
UNDECLARED READ   data/secret_b.csv
UNDECLARED WRITE  log.txt
ok read           data/a.csv
ok write          out/result.txt
2 undeclared ingredient(s); 1 declared reads, 1 declared writes
python mise_en_place.py --selftest          # 8 PASS lines
```
Exit: 0 everything declared, 1 something undeclared, 2 bad input. Audit hooks see Python-level access only; a C
extension reading files directly is invisible.

## Evidence
Real run 2026-10-16: importing tv-screener's prims through the read-only wrapper _evidence/gt_wrap.py reads only code
(.py) and lists four directories - 0 undeclared data reads, so prims has no hidden data dependency. The first real
run reported those imports as UNDECLARED READs (code outside cwd); .py reads are now code wherever they live.
Selftest: planted 3, caught 2 (.csv treated as code, subprocess events dropped). Narrowing write-mode detection to "w"
survived and is EQUIVALENT - open() also passes O_APPEND|O_CREAT flags, which mark the append as a write.

## Provenance
skill-foundry dry run 2026-10-16: "mise-en-place: PASSES ALL GATES" (finder top hit windows-port-audit norm 0.31;
metaphor BUILD - nearest command-tour 0.36 runs invocations for usability, it does not trace file access).

Pairs with live-root-pollution-guard (snapshot live records before/after), declared-count, data-hygiene,
cold-replication (the declared inputs become the packet), riffle-order.
