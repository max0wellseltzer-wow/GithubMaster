"""apoptosis - retire a component gracefully once it fails health checks, not on a transient (backs apoptosis).

Fascination: apoptosis, programmed cell death. A cell that is damaged or no longer useful runs an orderly
self-destruct that protects the organism - the opposite of necrosis (a messy, harmful death). The engineering
version: a component that fails its health check for several checks IN A ROW is retired cleanly, while a single
transient blip is tolerated (and a recovery resets the clock). This is how you cull a sick worker / connection /
strategy without killing it on one bad reading or letting a truly dead one linger. Pure stdlib.

    from apoptosis import HealthTracker
    python apoptosis.py --selftest   # 6/6; a sustained failure retires; a transient blip survives; recovery resets
"""
from __future__ import annotations

import sys


class HealthTracker:
    """Track components' consecutive health-check failures; retire (apoptose) one that fails `patience` times
    in a row. A healthy check resets its counter, so only SUSTAINED ill health triggers removal."""

    def __init__(self, patience: int = 3):
        self.patience = patience
        self.fails: dict = {}
        self.retired: set = set()

    def check(self, component, healthy: bool) -> str:
        if component in self.retired:
            return "retired"
        if healthy:
            self.fails[component] = 0
            return "alive"
        self.fails[component] = self.fails.get(component, 0) + 1
        if self.fails[component] >= self.patience:
            self.retired.add(component)
            return "apoptosis"          # cleanly marked for removal this check
        return "ailing"


def _selftest() -> bool:
    ok = {}
    h = HealthTracker(patience=3)
    seq = [h.check("w1", False) for _ in range(3)]
    ok["three consecutive failures trigger apoptosis"] = (seq == ["ailing", "ailing", "apoptosis"])
    ok["an apoptosed component reads retired after"] = (h.check("w1", False) == "retired")
    # a transient: fail, recover, fail, recover ... never retires
    h2 = HealthTracker(patience=3)
    pattern = [("w2", False), ("w2", True), ("w2", False), ("w2", True), ("w2", False)]
    res = [h2.check(c, hb) for c, hb in pattern]
    ok["a transient blip does not retire (recovery resets)"] = ("w2" not in h2.retired)
    ok["recovery returns the component to alive"] = (res[1] == "alive" and res[3] == "alive")
    # a consistently healthy component stays alive
    h3 = HealthTracker(patience=2)
    ok["a healthy component stays alive"] = (all(h3.check("w3", True) == "alive" for _ in range(5)))
    # patience is honored exactly (2 fails with patience 2 -> apoptosis on the 2nd)
    h4 = HealthTracker(patience=2)
    ok["patience threshold is exact"] = ([h4.check("w4", False) for _ in range(2)] == ["ailing", "apoptosis"])
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("apoptosis is a library: from apoptosis import HealthTracker")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
