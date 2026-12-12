#!/usr/bin/env python3
"""UserPromptSubmit hook: if the prompt matches a .brace, inject it (<=900 bytes) so Claude
follows ready steps instead of re-deriving them. No match -> prints nothing (costs 0 tokens)."""
import json, os, re, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try: prompt = json.load(sys.stdin).get("prompt", "")
except Exception: sys.exit(0)
words = set(re.findall(r"[a-z]+", prompt.lower())); best = (0, "", "")
d = os.path.join(HERE, "braces")
for f in sorted(os.listdir(d)):
    if not f.endswith(".brace"): continue
    t = open(os.path.join(d, f), encoding="utf-8").read()
    m = re.search(r"^@when (.+)$", t, re.M)
    s = len(words & set(m.group(1).lower().split())) if m else 0
    if s > best[0]: best = (s, f, t)
if best[0] >= 2:
    body = "\n".join(l for l in best[2].splitlines() if l.startswith(("@do", "@check", "@stop")))
    print(f"[brace {best[1]}] follow unless the task says otherwise:\n{body}"[:900])
