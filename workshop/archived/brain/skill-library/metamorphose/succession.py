"""succession - advance through maturity stages one step at a time, but a disturbance can set you back (the going-back option of the metamorphose skill).

Fascination: ecological succession. A cleared field doesn't jump to old-growth forest - it passes through
ordered stages (pioneer weeds, shrubs, fast trees, climax forest), each preparing the ground for the next, and
you cannot skip ahead. But a disturbance (fire, flood) knocks it BACK to an earlier stage, and it has to rebuild.
That is the distinction from a one-way lifecycle: succession is forward-one-step-at-a-time AND can regress under
disturbance. Useful for maturity models, recovery stages, readiness levels that an incident can reset. Pure stdlib.

    from succession import Succession
    python succession.py --selftest   # 6/6; advances one stage at a time, caps at climax, a disturbance sets back
"""
from __future__ import annotations

import sys

DEFAULT_STAGES = ["bare", "pioneer", "shrub", "young-forest", "climax"]


class Succession:
    """A staged maturity that advances exactly one step at a time (no skipping) and is set back by disturbances."""

    def __init__(self, stages=None, start: int = 0):
        self.stages = list(stages) if stages else list(DEFAULT_STAGES)
        self.i = start

    @property
    def stage(self) -> str:
        return self.stages[self.i]

    def advance(self) -> bool:
        """Mature one stage. Returns False if already at the climax (cannot go further)."""
        if self.i < len(self.stages) - 1:
            self.i += 1
            return True
        return False

    def disturb(self, severity: int = 1) -> str:
        """A disturbance knocks the community back `severity` stages, floored at the first (bare) stage."""
        self.i = max(0, self.i - severity)
        return self.stage


def _selftest() -> bool:
    ok = {}
    s = Succession()
    ok["starts at the earliest stage"] = (s.stage == "bare")
    s.advance(); s.advance()
    ok["advances one stage at a time"] = (s.stage == "shrub")
    # climb to climax and confirm it caps
    while s.advance():
        pass
    ok["reaches and caps at the climax stage"] = (s.stage == "climax" and s.advance() is False)
    # a disturbance sets it back
    s.disturb(2)
    ok["a disturbance sets the stage back"] = (s.stage == "shrub")
    # a severe disturbance is floored at the earliest stage (not negative)
    s.disturb(99)
    ok["a severe disturbance floors at the earliest stage"] = (s.stage == "bare")
    # it rebuilds after a setback
    s.advance()
    ok["it can rebuild after a setback"] = (s.stage == "pioneer")
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("succession is a library: from succession import Succession")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
