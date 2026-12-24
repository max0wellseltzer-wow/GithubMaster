#!/usr/bin/env python3
"""check.py: check claims against a log or transcript. Stdlib only.
Usage: python3 check.py LOG CLAIMS [--blocks]      (CLAIMS may be '-' for stdin)
LOG: text file. Each non-empty line is entry 1, 2, 3... (with --blocks: each blank-line-separated block is an entry).
CLAIMS: one line per claim; BRAID-25 style is fine. A claim backed by the log ends in a proof word + receipt:
    row count 12 saw @3 , config file changed did @5
Things in one line are split by ' , ' (only the SEEN part, before ' / ', is checked).
Proof words did/saw/none need exactly one @N that exists in the log. Checks per claim:
  number in claim missing from entry -> CAGED; no shared word with entry -> CAGED; claim contains 'not' -> CAGED
  (say what was found, or use none); did: entry shows error/failed/traceback -> CAGED; none: entry must say none/0/empty/no.
  A thing with @N and no proof word counts as saw. sign/told/recall/guess/felt are listed UNCHECKED.
Verdict per claim: CAGED | STANDS (consistent with log) | QUOTED (every word and number is in the entry).
Exit code 1 if any CAGED."""
import re, sys
args = [a for a in sys.argv[1:] if not a.startswith("--")]
blocks = "--blocks" in sys.argv
if len(args) != 2: print(__doc__); sys.exit(2)
log = open(args[0], encoding="utf-8", errors="replace").read()
ents = [b.strip() for b in re.split(r"\n\s*\n", log)] if blocks else log.splitlines()
ents = [e for e in ents if e.strip()]
claims = (sys.stdin.read() if args[1] == "-" else open(args[1], encoding="utf-8", errors="replace").read()).splitlines()
PROOF = {"did", "saw", "none", "sign", "told", "recall", "guess", "felt"}
def stem(w):
    for x in ("ing", "ed", "es", "s"):
        if len(w) > len(x) + 2 and w.endswith(x): w = w[:-len(x)]; break
    return w[:5]
words = lambda s: {stem(w) for w in re.findall(r"[a-z]{3,}", s.lower())}
nums = lambda s: set(re.findall(r"(?<![\w.])-?\d+(?:\.\d+)?", s))
bad = 0; quoted = stands = unchecked = 0
for ln in claims:
    ln = ln.strip()
    if not ln: continue
    for th in ln.split(" / ")[0].split(" , "):
        th = th.strip()
        if not th or th.startswith("heard "): continue
        m = re.findall(r"@(\d+)", th); toks = re.sub(r"@\d+", "", th).split()
        proof = next((t for t in reversed(toks) if t in PROOF), None)
        body = " ".join(t for t in toks if t != proof)
        if proof in {"sign", "told", "recall", "guess", "felt"}: unchecked += 1; print(f"UNCHECKED  {th}"); continue
        if proof is None and not m: unchecked += 1; print(f"UNCHECKED  {th}  (no proof word, no receipt)"); continue
        proof = proof or "saw"; why = None
        if len(m) != 1: why = "needs exactly one @N receipt"
        elif not 1 <= int(m[0]) <= len(ents): why = f"entry {m[0]} not in log ({len(ents)} entries)"
        if not why:
            e = ents[int(m[0]) - 1]
            if re.search(r"\bnot\b|n't", body, re.I): why = "claim contains 'not' (say what was found, or use none)"
            elif nums(body) - nums(e): why = "number not in entry: " + ",".join(sorted(nums(body) - nums(e)))
            elif not words(body) & words(e): why = "no word shared with entry"
            elif proof == "did" and re.search(r"error|failed|traceback|exception", e, re.I): why = "entry shows a failure"
            elif proof == "none" and not re.search(r"\bnone?\b|\b0\b|empty|nothing|no match", e, re.I): why = "entry does not show an empty result"
        if why: bad += 1; print(f"CAGED      {th}  <- {why}")
        elif words(body) <= words(e) and nums(body) <= nums(e): quoted += 1; print(f"QUOTED     {th}")
        else: stands += 1; print(f"STANDS     {th}  (not every word is in the entry; treat as weak)")
print(f"VERDICT: {'CAGED' if bad else 'STANDS'} | caged {bad}, quoted {quoted}, stands-only {stands}, unchecked {unchecked}")
sys.exit(1 if bad else 0)
