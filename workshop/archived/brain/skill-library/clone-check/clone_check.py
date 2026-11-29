"""clone_check - prove a clone is a faithful copy (backs the clone-check skill).

Reproduction here is mitosis / cloning: a copy is only a true clone if it behaves identically to its parent.
A copy that drifted, went stale, or copied incompletely is the bug cloning is supposed to prevent. This
fingerprints a source and its clone over a set of probes and proves they match - for a function (same
outputs on every probe) or a file (same bytes). Pure stdlib.

    from clone_check import clones_match, fingerprint_callable, file_fingerprint
    python clone_check.py --selftest     # 6/6; a stale clone is proven to FAIL the check
"""
from __future__ import annotations

import hashlib
import sys


def fingerprint_callable(fn, probes) -> str:
    """A content hash of fn's behavior: the outputs it gives on every probe. Two callables with the same
    fingerprint are behaviorally identical over those probes - that is what a clone must prove."""
    h = hashlib.sha256()
    for p in probes:
        h.update(repr((p, fn(p))).encode("utf-8"))
    return h.hexdigest()


def clones_match(a, b, probes) -> bool:
    return fingerprint_callable(a, probes) == fingerprint_callable(b, probes)


def file_fingerprint(path: str) -> str:
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def files_match(path_a: str, path_b: str) -> bool:
    return file_fingerprint(path_a) == file_fingerprint(path_b)


def _selftest() -> bool:
    import os
    import tempfile
    ok = {}
    probes = list(range(20))
    parent = lambda x: x * 2 + 1          # noqa: E731
    true_clone = lambda x: x * 2 + 1      # noqa: E731  identical behavior
    stale_clone = lambda x: x * 2         # noqa: E731  drifted by one -> NOT a true clone
    ok["a faithful clone MATCHES the parent"] = clones_match(parent, true_clone, probes)
    ok["a stale clone FAILS the check"] = not clones_match(parent, stale_clone, probes)
    ok["fingerprint is deterministic"] = (fingerprint_callable(parent, probes)
                                          == fingerprint_callable(parent, probes))
    # file-level
    d = tempfile.mkdtemp()
    a = os.path.join(d, "a.txt"); b = os.path.join(d, "b.txt"); c = os.path.join(d, "c.txt")
    open(a, "w").write("gene sequence"); open(b, "w").write("gene sequence"); open(c, "w").write("gene sequenceX")
    ok["identical files MATCH"] = files_match(a, b)
    ok["a file that copied incompletely FAILS"] = not files_match(a, c)
    ok["file fingerprint is 64 hex chars"] = (len(file_fingerprint(a)) == 64)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str]) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if len(argv) == 2:
        print("match" if files_match(argv[0], argv[1]) else "DIFFER")
        return 0
    print("usage: clone_check.py <file_a> <file_b>   (or import for callable fingerprints)")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
