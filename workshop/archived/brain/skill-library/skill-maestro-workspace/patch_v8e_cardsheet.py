"""v8e (argv[1] = maestro.py): the score sheet shows each pick's card (questions, input kind and shape, assumes,
not_for) and the FIT CHECK uses the card's probe when the SKILL.md has no command line. Display only (E29: cards do
not rank)."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")


def rep(a: str, b: str) -> None:
    global t
    assert t.count(a) == 1, f"{t.count(a)}: {a[:70]}"
    t = t.replace(a, b)


rep('''    reads = {(r["skill"], r.get("sha")) for r in st.rows() if r.get("kind") == "READ"}
    for c in chosen:''', '''    reads = {(r["skill"], r.get("sha")) for r in st.rows() if r.get("kind") == "READ"}
    cards = load_cards()
    for c in chosen:
        c["card"] = cards.get(c["name"])''')
rep('''        if c.get("kept_because"):
            L.append(f"       {c['kept_because']}")''', '''        if c.get("kept_because"):
            L.append(f"       {c['kept_because']}")
        cd = c.get("card")
        if cd:
            L.append(f"       card: answers {'/'.join(cd['questions'])}; takes {cd['input']['kind']} "
                     f"({cd['input']['shape'][:70]}); assumes: {'; '.join(a[:70] for a in cd['assumes'])}")
            L.append(f"       not for: {cd['not_for'][:110]}")''')
rep('''        L.append(f"  {c['name']:<30} its command: {c.get('first_cmd') or '(none in SKILL.md: read its tool section)'}"''',
    '''        probe = (c.get("card") or {}).get("probe")
        cmd = c.get("first_cmd") or (probe and probe.replace("{skill_dir}", str(Path(c["skill_md"]).parent)))
        L.append(f"  {c['name']:<30} its command: {cmd or '(none in SKILL.md: read its tool section)'}"''')
p.write_text(t, encoding="utf-8", newline="\n")
print("v8e patched")
