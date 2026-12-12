"""prion_guard - detect a self-propagating BAD pattern spreading across files (backs prion-guard).

Reproduction here is pathological: a prion is a misfolded protein that templates more misfolding - a copy
mechanism with no benefit, only spread. Bad code patterns do the same: a wrong idiom gets copy-pasted until
it is everywhere, and then it looks "standard". This scans for a misfold signature and flags it as an OUTBREAK
only when it has spread to several hosts - distinguishing a contagious antipattern from a one-off. Pure stdlib.

    from prion_guard import scan_outbreak
    python prion_guard.py --selftest   # 6/6; a spread across files is flagged, a one-off is not an outbreak
"""
from __future__ import annotations

import re
import sys

BENIGN_MARKER = "prion-ok"   # a reviewed, deliberate use opts out of the outbreak count


def scan_outbreak(files: dict, misfold_regex: str, min_hosts: int = 2) -> dict:
    """Scan file contents for the misfold signature. Returns the infected files and whether the spread has
    reached `min_hosts` (an outbreak) vs a single isolated case. Lines/files marked `prion-ok` are excluded -
    a deliberate, reviewed use is not contagion."""
    rx = re.compile(misfold_regex)
    infected = []
    for path, text in sorted(files.items()):
        hits = [ln for ln in text.splitlines() if rx.search(ln) and BENIGN_MARKER not in ln]
        if hits:
            infected.append(path)
    return {"infected": infected, "count": len(infected),
            "outbreak": len(infected) >= min_hosts, "min_hosts": min_hosts}


def _selftest() -> bool:
    ok = {}
    bad = r"except\s*:\s*pass"        # the misfold: a bare except that swallows everything
    spread = {
        "a.py": "try:\n    f()\nexcept: pass",
        "b.py": "try:\n    g()\nexcept: pass",
        "c.py": "try:\n    h()\nexcept: pass",
        "clean.py": "try:\n    k()\nexcept ValueError:\n    log()",
    }
    r = scan_outbreak(spread, bad, min_hosts=2)
    ok["flags the spread as an OUTBREAK (3 hosts)"] = (r["outbreak"] is True and r["count"] == 3)
    ok["a clean file is not infected"] = ("clean.py" not in r["infected"])
    # a single isolated case is NOT an outbreak
    one = {"only.py": "try:\n    f()\nexcept: pass", "clean.py": "x = 1"}
    r2 = scan_outbreak(one, bad, min_hosts=2)
    ok["a one-off is NOT an outbreak"] = (r2["outbreak"] is False and r2["count"] == 1)
    # a reviewed, deliberate use opts out
    excused = {"a.py": "except: pass  # prion-ok deliberate", "b.py": "except: pass  # prion-ok"}
    r3 = scan_outbreak(excused, bad, min_hosts=2)
    ok["`prion-ok` excuses a reviewed use"] = (r3["count"] == 0)
    ok["reports the infected host list"] = (r["infected"] == ["a.py", "b.py", "c.py"])
    ok["min_hosts threshold is honored"] = (scan_outbreak(spread, bad, min_hosts=4)["outbreak"] is False)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("prion_guard is a library: from prion_guard import scan_outbreak")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
