"""forward_ledger - a portable forward-scoring ledger with anti-backdating (backs the forward-score skill).

The forward-score discipline in any project, not just Autotrade: register a signal (frozen, with its pre-reg
hash), log timestamped predictions going FORWARD only, and score them out-of-sample. Backdating is refused
twice: at write time (no prediction dated before the signal was registered) and at score time (a prediction
only counts against an outcome that became known AFTER the prediction was made). Storage is a plain JSONL
file you choose. Inside the Autotrade repo, experiments/forward_scorer.py remains the in-repo option.

    from forward_ledger import Ledger
    L = Ledger("forward.jsonl"); L.register("sig", "sha256:...", t=100)
    L.log("sig", asof=110, target="m1", value=0.7)
    L.score("sig", {"m1": (1.0, 150)})        # outcome value and the time it became known
    python forward_ledger.py --selftest
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


class Ledger:
    def __init__(self, path):
        self.path = Path(path)
        self._regs, self._seen, self.bytes_read = {}, 0, 0      # registrations cached; tail-read only new bytes

    def _rows(self):
        if not self.path.exists():
            return []
        return [json.loads(l) for l in self.path.read_text(encoding="utf-8").splitlines() if l.strip()]

    def _refresh(self):
        """Read only what was appended since the last look (the file is append-only; other processes may append).
        Before 2026-10-16 every log() re-read the whole ledger, so n logs cost O(n^2)."""
        if not self.path.exists():
            self._regs, self._seen = {}, 0
            return
        size = self.path.stat().st_size
        if size < self._seen:                                    # rewritten/truncated: start over
            self._regs, self._seen = {}, 0
        if size == self._seen:
            return
        with self.path.open("rb") as fh:
            fh.seek(self._seen)
            chunk = fh.read()
        end = chunk.rfind(b"\n") + 1                             # leave a half-written last line for next time
        self.bytes_read += end
        for line in chunk[:end].decode("utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                if r["kind"] == "register":
                    self._regs.setdefault(r["signal"], r)
        self._seen += end

    def _append(self, row):
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\n")

    def registration(self, signal):
        self._refresh()
        return self._regs.get(signal)

    def register(self, signal, prereg_hash, t):
        if self.registration(signal):
            raise ValueError(f"{signal} already registered (a new idea is a new registration)")
        self._append({"kind": "register", "signal": signal, "prereg_hash": prereg_hash, "t": t})

    def log(self, signal, asof, target, value):
        reg = self.registration(signal)
        if reg is None:
            raise ValueError(f"{signal} is not registered - register (freeze) it first")
        if asof < reg["t"]:
            raise ValueError(f"backdated: asof {asof} is before registration at {reg['t']}")
        self._append({"kind": "pred", "signal": signal, "asof": asof, "target": target, "value": value})

    def score(self, signal, outcomes: dict) -> dict:
        """outcomes: {target: (outcome_value, time_known)}. Only predictions made strictly BEFORE the outcome
        was known are scored. Returns Brier score over scored predictions and the counts."""
        preds = [r for r in self._rows() if r["kind"] == "pred" and r["signal"] == signal]
        scored, excluded, sq = 0, 0, 0.0
        for p in preds:
            if p["target"] not in outcomes:
                continue
            y, t_known = outcomes[p["target"]]
            if p["asof"] >= t_known:
                excluded += 1              # made after the answer was known -> look-ahead, not scored
                continue
            sq += (p["value"] - y) ** 2
            scored += 1
        return {"n_scored": scored, "n_excluded_lookahead": excluded,
                "brier": round(sq / scored, 6) if scored else None}


def _selftest() -> bool:
    import tempfile
    ok = {}
    L = Ledger(Path(tempfile.mkdtemp()) / "f.jsonl")
    L.register("sig", "sha256:abc", t=100)
    L.log("sig", 110, "m1", 0.8)
    L.log("sig", 120, "m2", 0.1)
    back = False
    try:
        L.log("sig", 90, "m3", 0.5)
    except ValueError:
        back = True
    ok["a backdated prediction is refused at write time"] = back
    unreg = False
    try:
        L.log("other", 200, "m1", 0.5)
    except ValueError:
        unreg = True
    ok["logging for an unregistered signal is refused"] = unreg
    dup = False
    try:
        L.register("sig", "sha256:new", t=300)
    except ValueError:
        dup = True
    ok["re-registering (editing) a frozen signal is refused"] = dup
    L.log("sig", 160, "m1", 0.99)            # made AFTER m1's outcome became known (150)
    s = L.score("sig", {"m1": (1.0, 150), "m2": (0.0, 150)})
    ok["a prediction made after the outcome is excluded (look-ahead)"] = (s["n_excluded_lookahead"] == 1)
    ok["only genuine forward predictions are scored (2)"] = (s["n_scored"] == 2)
    ok["Brier is exact: ((0.8-1)^2 + (0.1-0)^2)/2 = 0.025"] = (s["brier"] == 0.025)
    big = Ledger(Path(tempfile.mkdtemp()) / "big.jsonl")
    big.register("s", "sha256:x", t=0)
    for i in range(400):
        big.log("s", i + 1, f"t{i}", 0.5)
    size = big.path.stat().st_size
    ok["400 logs read the ledger once in total, not 400 times (linear, not quadratic)"] = (
        big.bytes_read <= size)
    other = Ledger(big.path)                                  # a second process appends a registration
    other.register("late", "sha256:y", t=5000)
    ok["a registration appended by another writer is still seen"] = big.registration("late") is not None
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
