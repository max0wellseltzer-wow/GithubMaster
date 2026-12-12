"""maestro.py (argv[1]): the sheet's header lists the readings that really vote (weight > 0)."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")
a = '''            "readings": [k for k in var if not k.startswith("_")], "context": plan_ctx, "agenda": phased,'''
b = '''            "readings": [k for k in [*var, "body", "network"] if not k.startswith("_") and WEIGHTS.get(k, 1.0) > 0
                         and (k in var or k in ("body", "network"))],
            "context": plan_ctx, "agenda": phased,'''
assert t.count(a) == 1
t = t.replace(a, b)
p.write_text(t, encoding="utf-8", newline="\n")
print("ok")
