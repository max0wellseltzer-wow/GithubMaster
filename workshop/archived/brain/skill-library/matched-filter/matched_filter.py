"""matched_filter - find a known template signal buried in noise (backs the matched-filter skill).

Fascination: the matched filter - the provably optimal detector for a KNOWN shape in noise. It is how radar
finds an echo, how gravitational-wave detectors pull a chirp out of a storm of noise, how a barcode scanner
locks onto a pattern. Slide the template along the signal, measure the normalized correlation at each offset,
and the peak is where (and how strongly) the pattern occurs. This finds the best-matching offset and its score,
and says whether it clears a detection threshold. Pure stdlib.

    from matched_filter import detect, correlate_at
    python matched_filter.py --selftest   # 6/6; an embedded template is located; pure noise does not trip it
"""
from __future__ import annotations

import sys


def correlate_at(signal, template, lag: int) -> float:
    """Normalized cross-correlation (Pearson) of the template against the signal window at `lag`. In [-1, 1];
    1 means the window has the template's exact shape."""
    m = len(template)
    win = signal[lag:lag + m]
    tm = sum(template) / m
    wm = sum(win) / m
    t = [v - tm for v in template]
    w = [v - wm for v in win]
    tn = sum(v * v for v in t) ** 0.5 or 1e-12
    wn = sum(v * v for v in w) ** 0.5 or 1e-12
    return sum(w[i] * t[i] for i in range(m)) / (tn * wn)


def detect(signal, template, threshold: float = 0.8) -> dict:
    """Slide the template over the signal; return the best-matching lag, its correlation score, and whether it
    clears `threshold` (a detection)."""
    n, m = len(signal), len(template)
    if m > n:
        return {"lag": None, "score": 0.0, "detected": False}
    best_lag, best = 0, -2.0
    for lag in range(n - m + 1):
        c = correlate_at(signal, template, lag)
        if c > best:
            best, best_lag = c, lag
    return {"lag": best_lag, "score": round(best, 4), "detected": best >= threshold}


def _lcg(seed):
    s = {"v": seed & 0x7FFFFFFF}

    def g():
        s["v"] = (1103515245 * s["v"] + 12345) & 0x7FFFFFFF
        return s["v"] / 0x7FFFFFFF - 0.5
    return g


def _selftest() -> bool:
    ok = {}
    template = [0, 1, 2, 3, 4, 3, 2, 1, 0, -1]      # a distinctive bump
    g = _lcg(1)
    # embed the template at offset 40 in a noisy signal
    signal = [0.4 * g() for _ in range(100)]
    for i, tv in enumerate(template):
        signal[40 + i] += tv
    r = detect(signal, template, threshold=0.8)
    ok["locates the embedded template (lag ~40)"] = (abs(r["lag"] - 40) <= 1)
    ok["scores the match high"] = (r["score"] > 0.9)
    ok["flags a detection"] = (r["detected"] is True)
    # pure noise should NOT trip the detector at a strict threshold
    noise = [0.4 * g() for _ in range(100)]
    rn = detect(noise, template, threshold=0.9)
    ok["pure noise does not trip a strict detector"] = (rn["detected"] is False)
    # an exact copy correlates ~1
    ok["an exact match correlates ~1"] = (abs(correlate_at(template, template, 0) - 1.0) < 1e-9)
    # an inverted template correlates ~-1 (anti-match)
    ok["an inverted template anti-correlates"] = (correlate_at([-v for v in template], template, 0) < -0.99)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  embedded: lag={r['lag']} score={r['score']}; noise best score={rn['score']}")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("matched_filter is a library: from matched_filter import detect, correlate_at")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
