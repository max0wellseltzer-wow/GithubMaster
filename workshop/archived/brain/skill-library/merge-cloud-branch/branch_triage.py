"""Triage a cloud branch from git's text output: ahead/behind, landed or not, trial-merge conflicts, size, verdict.

You run the read-only git commands from the skill and pass their output in as text; nothing here touches a
repo. Parsers: `git rev-list --left-right --count origin/master...origin/<branch>` (behind/ahead),
`git cherry HEAD origin/<branch>` ('+' = not in master), `git merge-tree --write-tree --name-only HEAD
origin/<branch>` (CONFLICT lines, add/add = both sides built the same thing), `git diff --numstat` (changed
lines) and `git diff --name-status` (files). `decide` applies step 4: ALREADY LANDED, LAND (additive, no
conflicts, under the size limit), HAND BACK (conflict in a file another session owns, or > 1,000 changed
lines), or REVIEW (conflicts only in files you own) - plus the follow-up reminders (windows-port-audit on
every branch; decision-renumber when DECISIONS.md is touched).

Usage:
    from branch_triage import parse_left_right, parse_cherry, parse_merge_tree, parse_numstat, decide
    t = decide(left_right="2\\t5", cherry="+ abc\\n- def", merge_tree=mt_text, numstat=ns_text,
               name_status=st_text, owned_by_others=["screener/live.py"])
    print(t["verdict"], t["reasons"])
    python branch_triage.py --selftest
"""
import fnmatch
import re
import sys

MAX_LINES = 1000


def parse_left_right(text):
    """'<behind>\\t<ahead>' from rev-list --left-right --count base...branch -> (behind, ahead)."""
    parts = text.split()
    if len(parts) != 2 or not all(p.isdigit() for p in parts):
        raise ValueError("expected two counts, got %r" % text)
    return int(parts[0]), int(parts[1])


def parse_cherry(text):
    """git cherry output -> (not_in_base, already_in_base) counts."""
    plus = minus = 0
    for ln in text.splitlines():
        ln = ln.strip()
        if ln.startswith("+ "):
            plus += 1
        elif ln.startswith("- "):
            minus += 1
        elif ln:
            raise ValueError("unexpected git cherry line %r" % ln)
    return plus, minus


def parse_merge_tree(text):
    """merge-tree --write-tree --name-only output -> dict(clean, conflicted_files, conflicts, add_add)."""
    lines = text.splitlines()
    conflicts = [ln for ln in lines if ln.startswith("CONFLICT")]
    files = []
    for ln in lines[1:]:
        if not ln.strip():
            break
        files.append(ln.strip())
    add_add = [ln for ln in conflicts if "(add/add)" in ln]
    return {"clean": not conflicts, "conflicted_files": files, "conflicts": conflicts, "add_add": add_add}


def parse_numstat(text):
    """git diff --numstat -> (added, deleted, binary_files)."""
    added = deleted = binary = 0
    for ln in text.splitlines():
        if not ln.strip():
            continue
        a, d = ln.split("\t")[:2]
        if a == "-" or d == "-":
            binary += 1
        else:
            added, deleted = added + int(a), deleted + int(d)
    return added, deleted, binary


def parse_name_status(text):
    """git diff --name-status -> list of (status, path); renames give the new path."""
    out = []
    for ln in text.splitlines():
        if not ln.strip():
            continue
        cols = ln.split("\t")
        out.append((cols[0][0], cols[-1]))
    return out


def _owned(path, patterns):
    return any(fnmatch.fnmatch(path, p) for p in patterns)


def decide(left_right="", cherry=None, merge_tree="", numstat="", name_status="", owned_by_others=()):
    reasons, reminders = [], ["run windows-port-audit (--diff origin/main) before the full check on this PC"]
    behind, ahead = parse_left_right(left_right) if left_right else (None, None)
    plus = parse_cherry(cherry)[0] if cherry is not None else None
    files = parse_name_status(name_status)
    if any(p.endswith("DECISIONS.md") for _, p in files):
        reminders.append("DECISIONS.md touched: follow decision-renumber, check_decisions.py --base origin/main")
    if ahead == 0 or plus == 0:
        return {"verdict": "ALREADY LANDED", "reasons": ["no commits/patches beyond base"],
                "reminders": [], "behind": behind, "ahead": ahead}
    mt = parse_merge_tree(merge_tree) if merge_tree else {"clean": True, "conflicted_files": [], "conflicts": [],
                                                        "add_add": []}
    added, deleted, _ = parse_numstat(numstat) if numstat else (0, 0, 0)
    changed = added + deleted
    foreign = [f for f in mt["conflicted_files"] if _owned(f, owned_by_others)]
    if foreign:
        reasons.append("conflicts in files another session owns: %s" % ", ".join(foreign))
    if changed > MAX_LINES:
        reasons.append("%d changed lines > %d" % (changed, MAX_LINES))
    if mt["add_add"]:
        reasons.append("%d add/add conflicts: both sides built the same thing" % len(mt["add_add"]))
    if foreign or changed > MAX_LINES:
        verdict = "HAND BACK"
        reminders.append("post on mailbox #41 asking the cloud author to rebase, with the rules attached")
    elif not mt["clean"]:
        verdict = "REVIEW"
        reasons.append("%d conflicts, all in files not owned by others" % len(mt["conflicts"]))
    else:
        verdict = "LAND"
        reasons.append("additive: no conflicts, %d changed lines" % changed)
        reminders.append("land files with git show origin/<branch>:path > path, then tests + a real-data check")
    return {"verdict": verdict, "reasons": reasons, "reminders": reminders, "behind": behind, "ahead": ahead,
            "changed_lines": changed, "conflicts": len(mt["conflicts"])}


MT_CONFLICT = """4b825dc642cb6eb9a060e54bf8d69288fbee4904
screener/live.py
tools/new.py

Auto-merging screener/live.py
CONFLICT (content): Merge conflict in screener/live.py
CONFLICT (add/add): Merge conflict in tools/new.py
"""
MT_CLEAN = "4b825dc642cb6eb9a060e54bf8d69288fbee4904\n"


def _selftest():
    results = []

    def check(desc, ok):
        results.append(ok)
        print(("PASS " if ok else "FAIL ") + desc)

    check("left-right '2<TAB>5' parses to behind 2, ahead 5", parse_left_right("2\t5\n") == (2, 5))
    check("git cherry counts + and - lines", parse_cherry("+ a1\n- b2\n+ c3\n") == (2, 1))
    mt = parse_merge_tree(MT_CONFLICT)
    check("merge-tree: 2 CONFLICT lines, 1 add/add, 2 conflicted files",
          len(mt["conflicts"]) == 2 and len(mt["add_add"]) == 1 and mt["conflicted_files"] == ["screener/live.py",
                                                                                               "tools/new.py"])
    check("numstat sums lines and counts binaries", parse_numstat("10\t2\ta.py\n-\t-\timg.png\n3\t0\tb.py\n")
          == (13, 2, 1))
    check("name-status rename keeps the new path",
          parse_name_status("M\ta.py\nR100\told.py\tnew.py\n") == [("M", "a.py"), ("R", "new.py")])

    t = decide("0\t3", "+ x\n", MT_CLEAN, "40\t0\ttools/x.py\n", "A\ttools/x.py\n")
    check("additive clean branch -> LAND", t["verdict"] == "LAND")
    t = decide("0\t3", "+ x\n", MT_CONFLICT, "40\t5\tscreener/live.py\n", "M\tscreener/live.py\n",
               owned_by_others=["screener/live.py"])
    check("planted conflict in a peer-owned file -> HAND BACK", t["verdict"] == "HAND BACK")
    t = decide("0\t9", "+ x\n", MT_CLEAN, "900\t200\tbig.py\n", "M\tbig.py\nM\tDECISIONS.md\n")
    check("1,100 changed lines -> HAND BACK, and DECISIONS.md raises decision-renumber",
          t["verdict"] == "HAND BACK" and any("decision-renumber" in r for r in t["reminders"]))
    check("cherry with only '-' lines -> ALREADY LANDED", decide("1\t2", "- a\n- b\n")["verdict"] == "ALREADY LANDED")
    check("own-file conflicts only -> REVIEW", decide("0\t1", "+ a\n", MT_CONFLICT, "5\t5\tx\n")["verdict"] == "REVIEW")
    try:
        parse_left_right("garbage")
        check("malformed rev-list output is refused", False)
    except ValueError:
        check("malformed rev-list output is refused", True)
    return all(results)


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
