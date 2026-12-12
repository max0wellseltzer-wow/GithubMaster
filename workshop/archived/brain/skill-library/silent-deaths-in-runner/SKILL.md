---
name: silent-deaths-in-runner
description: Finds branches in tv-exec/exec/runner.py that drop a row with no record, held against brain/_sleep/roots.tsv, which keeps counts in and out. Use this whenever a plan yields fewer intents than labels and nobody can see why.
---

# silent-deaths-in-runner

1. Read the claim with `awk -F'\t' '!/^#/{print $2,$3,$5}' brain/_sleep/roots.tsv`, which shows files in and items kept per root.
2. Run `python -c 'import ast,sys,pathlib;p=sys.argv[1];[print(p,n.lineno,sep=chr(58)) for n in ast.walk(ast.parse(pathlib.Path(p).read_bytes())) if isinstance(n,(ast.If,ast.ExceptHandler)) and len(n.body)==1 and isinstance(n.body[0],(ast.Continue,ast.Pass))]' tv-exec/exec/runner.py`.
3. Count each printed line as a silent death site.
4. Count survivor sites with `grep -cE 'out\.(append|extend)' tv-exec/exec/runner.py`, and report sites, not rows.

Born from: evo. Parents: roots-vs-forge-assumption, sleep-roots-graded-ledger.

Status: Read and kept by a living Claude (useful 2, fascinating 1): points at runner.py:312, where a symbol short of history leaves the plan with no record; the roots.tsv step is padding. Commands checked, status PASS. Not yet shown to help on a real task.
