"""Split an `eval --misses` result by the KIND of answer key: a probe whose key names a CONTEXT-DRIVEN skill (hindsight
reach: reached for again and again after prompts that share no words with the skill's description) vs a probe whose key
is a purpose skill. Two prediction problems have been measured as one number. Input: the saved output of
`maestro.py eval --misses` for one or two probe files (the hits are the probes NOT listed as misses)."""
import json
import re
import sys
from pathlib import Path

HERE = Path.home() / ".claude" / "skills" / "skill-maestro"
sys.path.insert(0, str(HERE))
import maestro as M          # noqa: E402
import hindsight as H        # noqa: E402

STATE = Path.home() / ".claude" / "skill-maestro-state"
OUT = Path(sys.argv[1])                      # the eval --misses output (both keys, in order)
KEYS = [Path(p) for p in sys.argv[2:]]       # the probe files, in the same order as the output's sections

lib = M.Library(Path.home() / ".claude" / "skills", everything=True)
rc = H.reach(H.rows_of(STATE), lib.desc, lib.fs._tokens)
ctx = {u for u, _, _ in rc["context_driven"]}
print(f"context-driven skills ({len(ctx)}, hindsight reach): {', '.join(sorted(ctx))}\n")

text = OUT.read_text(encoding="utf-8", errors="replace")
sections = re.split(r"^=+ WALK-FORWARD =+$", text, flags=re.M)
MISS = re.compile(r"^\s+(POOL_MISS|TOP3_MISS) (.+?) \| key (\S+) \| top-3", re.M)
for sec, key_file in zip(sections, KEYS):
    misses = {}                                   # repr(prompt[:88]) -> tag, as eval --misses prints it
    for tag, prompt_repr, key in MISS.findall(sec):
        misses[prompt_repr] = tag
    probes = [ln.split("\t") for ln in key_file.read_text(encoding="utf-8").splitlines()
              if ln.strip() and not ln.startswith("#") and "\t" in ln]
    groups = {"context-driven key": [0, 0, 0], "purpose key": [0, 0, 0]}        # n, top-3 hits, pool hits
    matched = 0
    for prompt, ok in probes:
        good = [x.strip() for x in ok.split(",") if x.strip()]
        g = groups["context-driven key"] if set(good) & ctx else groups["purpose key"]
        g[0] += 1
        tag = misses.get(repr(prompt[:88]))
        if tag:
            matched += 1
            g[2] += tag == "TOP3_MISS"           # in the pool, not in the top 3
        else:
            g[1] += 1
            g[2] += 1
    n_all = sum(g[0] for g in groups.values())
    print(f"{key_file.name}: n {n_all}, misses listed {len(misses)}, matched to a probe {matched}"
          + ("" if matched == len(misses) else "  <- UNMATCHED misses count as hits: numbers unsafe"))
    for name, (n, top3, pool) in groups.items():
        if n:
            print(f"  {name:<20} n {n:>3}  top-3 {top3:>3} ({100 * top3 // n}%)  pool@40 {pool:>3} ({100 * pool // n}%)")
    print()
