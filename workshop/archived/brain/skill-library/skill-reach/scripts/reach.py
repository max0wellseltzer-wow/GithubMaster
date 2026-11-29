"""Finder rank of a skill per phrase. Usage: reach.py NAME PHRASE... | reach.py selftest"""
import importlib.util as u, sys
def finder():
    s = u.spec_from_file_location("find", "C:/Autotrade/.claude/skills/librarian/find.py")
    m = u.module_from_spec(s)
    s.loader.exec_module(m)
    return m
def rank_of(name, phrase, m, docs):
    names = [d["name"] for _, d in m.rank(phrase, docs)]
    return names.index(name) + 1 if name in names else None
a = sys.argv[1:]
m = finder()
docs = m.load_index()
if a == ["selftest"]:
    assert rank_of("mailbox-post", "post to the claude mailbox github issue", m, docs) <= 3
    assert rank_of("no-such-skill-here", "anything", m, docs) is None
    print("selftest passed")
else:
    for p in a[1:]:
        print(rank_of(a[0], p, m, docs), "|", p[:70])
