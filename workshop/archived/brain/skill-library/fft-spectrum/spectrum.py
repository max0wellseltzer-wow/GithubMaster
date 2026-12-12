"""spectrum - the fast Fourier transform and a power spectrum: which frequencies make up a signal (backs fft-spectrum).

Any series can be rewritten as a sum of sine waves; the FFT finds their strengths in O(n log n). This provides
a radix-2 Cooley-Tukey FFT (zero-padding to a power of two), its inverse, a one-sided power spectrum, and the
dominant frequencies - so "what cycles are in this?" gets every frequency at once, not just one period.
Complements resonance (autocorrelation finds ONE dominant period) - the spectrum shows them all. Pure stdlib
(cmath).

    from spectrum import fft, ifft, power_spectrum, dominant_frequencies
    dominant_frequencies(series, top=3)     # -> [(cycles_per_sample, power), ...]
    spectrogram(series, window=256, step=128)   # dominant period per sliding window (cycle drift)
    python spectrum.py --selftest
"""
from __future__ import annotations

import cmath
import math
import sys


def _next_pow2(n: int) -> int:
    p = 1
    while p < n:
        p *= 2
    return p


def fft(x):
    """Radix-2 FFT. Input is zero-padded to a power of two. Returns a list of complex coefficients."""
    n = _next_pow2(len(x))
    a = [complex(v) for v in x] + [0j] * (n - len(x))
    return _fft(a)


def _fft(a):
    n = len(a)
    if n == 1:
        return a
    even, odd = _fft(a[0::2]), _fft(a[1::2])
    out = [0j] * n
    for k in range(n // 2):
        t = cmath.exp(-2j * math.pi * k / n) * odd[k]
        out[k] = even[k] + t
        out[k + n // 2] = even[k] - t
    return out


def ifft(X):
    """Inverse FFT (length must be a power of two)."""
    n = len(X)
    conj = _fft([c.conjugate() for c in X])
    return [c.conjugate() / n for c in conj]


def power_spectrum(x, detrend: bool = True) -> list:
    """One-sided power at each frequency bin, as (cycles_per_sample, power). Removes the mean first so the
    zero-frequency bin doesn't swamp everything."""
    if detrend:
        m = sum(x) / len(x)
        x = [v - m for v in x]
    X = fft(x)
    n = len(X)
    return [(k / n, abs(X[k]) ** 2 / n) for k in range(n // 2 + 1)]


def dominant_frequencies(x, top: int = 3) -> list:
    """The strongest frequency bins (excluding 0), with their implied period (1/frequency) in samples."""
    ps = power_spectrum(x)[1:]
    ps.sort(key=lambda fp: -fp[1])
    return [{"freq": round(f, 6), "period": round(1 / f, 3) if f else None, "power": round(p, 4)} for f, p in ps[:top]]


def spectrogram(x, window: int, step: int = None, pad: int = 4) -> list:
    """Short-time Fourier transform: slide a Hann-tapered window along the series and report each window's
    dominant period - how a cycle drifts over time (a lengthening period is a 'redshift'). The window is
    zero-padded to pad x the next power of two and the peak is refined by parabolic interpolation on log power.
    Returns [{start, center, freq, period, power}] per window."""
    step = step or max(1, window // 2)
    if window < 8 or window > len(x) or step < 1:
        raise ValueError("need 8 <= window <= len(series) and step >= 1")
    hann = [0.5 - 0.5 * math.cos(2 * math.pi * i / (window - 1)) for i in range(window)]
    nfft = _next_pow2(window) * pad
    out = []
    for s in range(0, len(x) - window + 1, step):
        seg = x[s:s + window]
        m = sum(seg) / window
        X = fft([(v - m) * w for v, w in zip(seg, hann)] + [0.0] * (nfft - window))
        P = [abs(X[k]) ** 2 for k in range(nfft // 2 + 1)]
        k = max(range(1, len(P)), key=lambda i: P[i])
        kf = float(k)
        if 1 <= k < len(P) - 1 and min(P[k - 1], P[k], P[k + 1]) > 0:
            a, b, c = math.log(P[k - 1]), math.log(P[k]), math.log(P[k + 1])
            den = a - 2 * b + c
            if den:
                kf = k + 0.5 * (a - c) / den
        f = kf / nfft
        out.append({"start": s, "center": s + (window - 1) / 2, "freq": round(f, 6),
                    "period": round(1 / f, 3) if f > 0 else None, "power": round(P[k] / window, 4)})
    return out


def _selftest() -> bool:
    ok = {}
    n = 256
    sig = [math.sin(2 * math.pi * 16 * i / n) for i in range(n)]          # 16 cycles over 256 samples
    top = dominant_frequencies(sig, 1)[0]
    ok["a pure sine shows its frequency (16/256)"] = (abs(top["freq"] - 16 / 256) < 1e-9)
    ok["and its period (16 samples)"] = (abs(top["period"] - 16) < 1e-6)
    # FFT matches a naive DFT
    xs = [0.3, -1.2, 2.5, 0.0, 1.1, -0.7, 0.4, 0.9]
    naive = [sum(xs[t] * cmath.exp(-2j * math.pi * k * t / 8) for t in range(8)) for k in range(8)]
    ok["the FFT equals a brute-force DFT"] = all(abs(a - b) < 1e-9 for a, b in zip(fft(xs), naive))
    ok["the inverse FFT recovers the signal"] = all(abs(a.real - b) < 1e-9 for a, b in zip(ifft(fft(xs)), xs))
    # Parseval: energy in time == energy in frequency / n
    X = fft(xs)
    ok["Parseval's energy identity holds"] = abs(sum(v * v for v in xs) - sum(abs(c) ** 2 for c in X) / 8) < 1e-9
    # two tones -> two peaks
    two = [math.sin(2 * math.pi * 8 * i / n) + 0.5 * math.sin(2 * math.pi * 40 * i / n) for i in range(n)]
    peaks = {round(d["freq"] * n) for d in dominant_frequencies(two, 2)}
    ok["a two-tone signal shows both peaks (8 and 40)"] = (peaks == {8, 40})
    # spectrogram: a chirp whose period lengthens 10 -> 40 samples is tracked window by window
    N = 2048
    per = [10 + 30 * t / (N - 1) for t in range(N)]
    ph, chirp = 0.0, []
    for t in range(N):
        chirp.append(math.sin(ph))
        ph += 2 * math.pi / per[t]
    sg = spectrogram(chirp, 256, 128)
    errs = [abs(w["period"] / per[int(w["center"])] - 1) for w in sg]
    ok["spectrogram tracks a chirp lengthening 10 -> 40 (rising, each window within 10%)"] = (
        max(errs) < 0.10 and all(b["period"] > a["period"] for a, b in zip(sg, sg[1:])))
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
