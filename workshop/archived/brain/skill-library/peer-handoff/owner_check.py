"""Ownership check for two sessions on one repo: whose file is it, did I keep my claim, may a peer ask this.

An ownership table maps path globs to owners (`screener/fast/*` -> me, `screener/live.py` -> peer); the
most specific (longest) matching pattern wins. `who_owns` and `plan_edits` say, for each file you mean to
edit, MINE / PEER:<name> (send a change request instead) / UNOWNED (claim it first). `claim_message`
builds the one claim message (TOPIC, NEEDS, CREATE, WILL NOT TOUCH). `verify_claim` checks a finished
change set against that claim: touching a promised-not-touch file or an undeclared file is a violation.
`peer_request_refusals` flags paths a peer asked you to change that no peer message can authorize
(settings, CLAUDE.md, guard/hook files).

Usage:
    from owner_check import plan_edits, claim_message, verify_claim, peer_request_refusals
    owners = {"screener/fast/*": "me", "screener/live.py": "peer-a"}
    plan_edits(["screener/fast/x.py", "screener/live.py"], owners, me="me")
    msg = claim_message("fast cache", "nothing", create=["screener/fast/y.py"], not_touch=["screener/live.py"])
    verify_claim(changed_files, create=[...], not_touch=[...])   # [] when the claim was kept
    python owner_check.py --selftest
"""
import fnmatch
import sys

PROTECTED = ("CLAUDE.md", "*/CLAUDE.md", ".claude/settings*.json", "*/.claude/settings*.json",
             "*guard*", ".claude/hooks/*", "*/.claude/hooks/*")


def _norm(p):
    p = p.replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return p


def who_owns(path, owners):
    """Owner of path by the longest matching glob, or None."""
    path = _norm(path)
    best = None
    for pat, owner in owners.items():
        if fnmatch.fnmatch(path, _norm(pat)) and (best is None or len(pat) > len(best[0])):
            best = (pat, owner)
    return best[1] if best else None


def plan_edits(paths, owners, me):
    out = []
    for p in paths:
        o = who_owns(p, owners)
        if o is None:
            out.append((p, "UNOWNED", "claim it before editing"))
        elif o == me:
            out.append((p, "MINE", ""))
        else:
            out.append((p, "PEER:" + o, "send a change request; do not edit"))
    return out


def claim_message(topic, needs, create, not_touch):
    if not create:
        raise ValueError("a claim names the files it will create or change")
    return "\n".join(["TOPIC: " + topic, "NEEDS: " + (needs or "nothing"),
                      "CREATE: " + ", ".join(create), "WILL NOT TOUCH: " + (", ".join(not_touch) or "-")])


def verify_claim(changed, create, not_touch):
    problems = []
    for f in changed:
        f = _norm(f)
        if any(fnmatch.fnmatch(f, _norm(p)) for p in not_touch):
            problems.append("touched a promised-not-touch file: " + f)
        elif not any(fnmatch.fnmatch(f, _norm(p)) for p in create):
            problems.append("changed a file the claim did not name: " + f)
    return problems


def peer_request_refusals(paths):
    """Paths in a peer's request that no peer message can authorize (rule 3)."""
    return [p for p in paths if any(fnmatch.fnmatch(_norm(p), pat) for pat in PROTECTED)]


def _selftest():
    results = []

    def check(desc, ok):
        results.append(ok)
        print(("PASS " if ok else "FAIL ") + desc)

    owners = {"screener/fast/*": "me", "screener/feeds/*": "me", "screener/live.py": "peer-a",
              "screener/*": "peer-a", "screener/fast/shared.py": "peer-a"}
    check("glob ownership: fast/* is mine", who_owns("screener/fast/cache.py", owners) == "me")
    check("most specific pattern wins (fast/shared.py is the peer's)",
          who_owns("screener/fast/shared.py", owners) == "peer-a")
    plan = dict((p, s) for p, s, _ in plan_edits(["screener/live.py", "tools/x.py", "screener\\feeds\\a.py"],
                                                  owners, "me"))
    check("plan marks peer file PEER, unknown file UNOWNED, backslash path MINE",
          plan == {"screener/live.py": "PEER:peer-a", "tools/x.py": "UNOWNED", "screener\\feeds\\a.py": "MINE"})
    msg = claim_message("fast cache", "", ["screener/fast/*"], ["screener/live.py"])
    check("claim message has TOPIC/NEEDS/CREATE/WILL NOT TOUCH",
          all(k in msg for k in ("TOPIC: fast cache", "NEEDS: nothing", "CREATE: screener/fast/*",
                                 "WILL NOT TOUCH: screener/live.py")))
    check("change set within the claim passes",
          verify_claim(["screener/fast/a.py", "screener/fast/b.py"], ["screener/fast/*"], ["screener/live.py"]) == [])
    probs = verify_claim(["screener/fast/a.py", "screener/live.py", "README.md"], ["screener/fast/*"],
                         ["screener/live.py"])
    check("planted touch of a promised file and an undeclared file are both caught", len(probs) == 2)
    check("peer asks to edit CLAUDE.md / settings / guard -> refused; ordinary file not",
          peer_request_refusals(["CLAUDE.md", ".claude/settings.json", "tools/write_guard.py", "src/a.py"])
          == ["CLAUDE.md", ".claude/settings.json", "tools/write_guard.py"])
    check("'./.claude/settings.json' keeps its dot and is refused",
          peer_request_refusals(["./.claude/settings.local.json"]) == ["./.claude/settings.local.json"])
    try:
        claim_message("x", "y", [], [])
        check("empty claim is refused", False)
    except ValueError:
        check("empty claim is refused", True)
    return all(results)


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
