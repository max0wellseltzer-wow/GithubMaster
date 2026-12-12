"""viral_spread - propagate a snippet into many files, BOUNDED so it can never run away (part of the safe-bulk-edit skill).

Reproduction here is viral / retrotransposon propagation: one snippet (a header, a guard, a check) copies
itself into every file that has a landing site. The danger is gray goo - uncontrolled self-copying - so this
is capped, dry-run by default, skips files already carrying it or marked opt-out, and only plans against
file CONTENTS passed in (it computes WHAT would change; writing is a separate, explicit apply step). Pure stdlib.

    from viral_spread import plan_spread
    python viral_spread.py --selftest    # 6/6; the cap and the skip-markers are proven to bite
"""
from __future__ import annotations

import re
import sys

SKIP_MARKER = "no-spread"   # a file containing this opts out of the infection


def plan_spread(files: dict, snippet: str, anchor_regex: str, cap: int) -> dict:
    """Decide which files WOULD receive the snippet. A file is a target iff it matches anchor_regex, does
    not already contain the snippet, and is not marked `no-spread`. The cap bounds how many are infected in
    one pass (the gray-goo guard): everything over the cap is reported as held back, never silently dropped.
    Returns a plan; it writes nothing."""
    targets = []
    for path, text in sorted(files.items()):
        if snippet in text or SKIP_MARKER in text:
            continue
        if re.search(anchor_regex, text):
            targets.append(path)
    return {"would_modify": targets[:cap], "held_back_over_cap": targets[cap:],
            "capped": len(targets) > cap, "cap": cap, "eligible": len(targets)}


def _selftest() -> bool:
    ok = {}
    snippet = "# checked-by-guard"
    files = {
        "a.py": "import os\n# anchor\ncode",
        "b.py": "import sys\n# anchor\nmore",
        "c.py": "# anchor\nthird",
        "d.py": "# anchor\n# no-spread\nopted out",     # opt-out marker
        "e.py": "# anchor\n# checked-by-guard already",  # already infected
        "f.py": "no landing site here",                  # no anchor
    }
    plan = plan_spread(files, snippet, r"# anchor", cap=2)
    ok["only files with a landing site are eligible (a,b,c = 3)"] = (plan["eligible"] == 3)
    ok["the cap bites: only 2 would be modified"] = (len(plan["would_modify"]) == 2)
    ok["the overflow is HELD BACK, not dropped"] = (len(plan["held_back_over_cap"]) == 1
                                                    and plan["capped"] is True)
    ok["a file already carrying the snippet is skipped"] = ("e.py" not in plan["would_modify"]
                                                            and "e.py" not in plan["held_back_over_cap"])
    ok["a `no-spread` opt-out is skipped"] = ("d.py" not in plan["would_modify"])
    ok["a file with no landing site is skipped"] = ("f.py" not in plan["would_modify"])
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str]) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("viral_spread is a library: from viral_spread import plan_spread (dry-run; writing is a separate step).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
