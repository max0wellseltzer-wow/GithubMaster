"""graft - put a new capability (scion) on a proven base (rootstock) so it inherits the base's guards (backs graft).

Reproduction here is grafting: a scion (the new fruiting shoot) joins a rootstock (established, hardy roots),
and the combined plant keeps the rootstock's robustness while bearing the scion's fruit. For code: wrap a new,
unproven function (scion) inside a proven harness's input/output guards (rootstock), so the new capability
cannot violate the invariants the base already enforces. A bad scion output is caught at the graft union.
Pure stdlib.

    from graft import graft
    safe = graft(new_fn, rootstock_pre=validate_in, rootstock_post=validate_out)
    python graft.py --selftest    # 5/5; a scion that emits a bad value is caught by the rootstock's post-check
"""
from __future__ import annotations

import sys


def graft(scion, rootstock_pre=None, rootstock_post=None, on_reject=None):
    """Return a grafted callable: the rootstock validates the input, the scion runs, the rootstock validates
    the scion's output. Either guard failing raises ValueError (or calls on_reject if given). The scion bears
    the fruit; the rootstock keeps it honest."""
    def grafted(x):
        if rootstock_pre is not None and not rootstock_pre(x):
            if on_reject:
                return on_reject("input", x)
            raise ValueError("rootstock rejected the input (scion never ran)")
        y = scion(x)
        if rootstock_post is not None and not rootstock_post(y):
            if on_reject:
                return on_reject("output", y)
            raise ValueError("rootstock rejected the scion's output")
        return y
    return grafted


def _selftest() -> bool:
    ok = {}
    scion = lambda x: x * 2                      # noqa: E731  the new fruit
    bad_scion = lambda x: x * 2 + 1000           # noqa: E731  emits out-of-range values
    pre = lambda x: x >= 0                        # noqa: E731  rootstock: non-negative inputs only
    post = lambda y: y < 100                      # noqa: E731  rootstock: outputs must stay bounded
    g = graft(scion, pre, post)
    ok["grafted scion bears fruit on good input"] = (g(5) == 10)
    rej_in = False
    try:
        g(-1)
    except ValueError:
        rej_in = True
    ok["rootstock rejects a bad input (scion never runs)"] = rej_in
    rej_out = False
    try:
        g(60)                                     # 120 violates post<100
    except ValueError:
        rej_out = True
    ok["rootstock rejects an out-of-bounds scion output"] = rej_out
    # a buggy scion is caught by the rootstock it was grafted onto
    gb = graft(bad_scion, pre, post)
    caught = False
    try:
        gb(1)                                     # 1002 >= 100
    except ValueError:
        caught = True
    ok["a buggy scion is caught at the graft union"] = caught
    # on_reject hook returns instead of raising
    g2 = graft(scion, pre, post, on_reject=lambda where, v: f"rejected@{where}")
    ok["on_reject hook returns a value instead of raising"] = (g2(-1) == "rejected@input")
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("graft is a library: from graft import graft")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
