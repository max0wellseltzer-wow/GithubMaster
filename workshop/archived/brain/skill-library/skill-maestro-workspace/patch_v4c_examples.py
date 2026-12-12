"""Maestro v4c (argv[1] = maestro.py): one example user query per skill shown in the judge's pool."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")
a = '''    pool_lines = [f"{r['name']} [{'T' if r.get('tool') else 'D'}] {lib.desc.get(r['name'], '')[:110]}" for r in pool]'''
b = '''    ex = lib.examples()
    pool_lines = [f"{r['name']} [{'T' if r.get('tool') else 'D'}] {lib.desc.get(r['name'], '')[:110]}"
                  + (f"  | e.g. '{ex[r['name']][:90]}'" if r["name"] in ex else "") for r in pool]'''
assert t.count(a) == 1
t = t.replace(a, b)
a = '''    quick = False
    _intents = None
'''
b = '''    quick = False
    _intents = None

    def examples(self) -> dict[str, str]:
        """One synthetic user query per skill (the first kept one), shown in the pool so the judge sees what each
        skill is FOR in a user's words. Not a ranking signal: as a fused reading it lowered DEV top-1 (19 -> 14)."""
        f = HERE / "intents" / "intents.json"
        if not f.is_file():
            return {}
        return {n: qs[0] for n, qs in json.loads(f.read_text(encoding="utf-8")).items() if qs}
'''
assert t.count(a) == 1
t = t.replace(a, b)
p.write_text(t, encoding="utf-8", newline="\n")
print("ok")
