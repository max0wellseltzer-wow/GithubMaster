"""v8g (argv[1] = maestro.py; PREREG Amendment 11): novelty leaves the ranking. E31's post-hoc diagnostic showed the
first-pick drift on untouched tasks came from the global 'times chosen' novelty term; exploration now lives only in
the curiosity slot (Thompson draw) and menu B. Fascination keeps Max-rated fascination only."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")
a = '''        fasc = 0.5 / (1 + st.get("chosen", 0)) + 0.5 * min(1.0, st.get("fascinating", 0) / 2)   # novelty + ratings'''
b = '''        fasc = 0.5 * min(1.0, st.get("fascinating", 0) / 2)   # rated fascination only (v8g: novelty drifted rank 1, E31)'''
assert t.count(a) == 1
t = t.replace(a, b)
p.write_text(t, encoding="utf-8", newline="\n")
print("v8g patched")
