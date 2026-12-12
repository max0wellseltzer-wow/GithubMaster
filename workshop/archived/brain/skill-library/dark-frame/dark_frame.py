"""dark_frame - subtract the timing harness's own "dark current" before believing a speedup.

[IMAGINED pitch] An astronomer takes a dark frame - an exposure with the shutter closed - and subtracts it from every
image, because the sensor glows a little on its own. A benchmark glows too: the timer call, the loop, the function
call and the argument packing cost time even when the code under test does nothing.
[REAL mechanism] Time an EMPTY callable with the same call shape (the dark frame) in the same interleaved rounds as
the candidates, so drift and turbo affect both alike. Per candidate report: median raw time, median dark, signal =
raw - dark, noise = 1.4826 * MAD of the dark (robust sd), and SNR = signal / noise. A pair comparison (A vs B)
reports the dark-corrected ratio and whether the difference stands above the noise:
  BELOW NOISE FLOOR  signal < 3 noise: the code is too fast to time this way (batch more calls per sample)
  NO DIFFERENCE      |A - B| < 3 * combined noise
  A FASTER / B FASTER with the corrected ratio (the raw ratio overstates/understates it - both are printed)

    python dark_frame.py mod.py:old mod.py:new --arg 1000 --number 200 --repeat 31
    from dark_frame import measure, compare
    python dark_frame.py --selftest
`--arg` values are passed to every function (parsed as int/float when they look like one). Paper speed claims go
through speed-proof; this only says whether the timing can see the difference.
Exit: 0 a difference above noise (or one function measured above noise), 1 below noise / no difference, 2 bad input.
"""
from __future__ import annotations

import importlib.util
import statistics
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True


def _dark(*a, **k):
    return None


def _sample(fn, args, number: int) -> float:
    t0 = time.perf_counter()
    for _ in range(number):
        fn(*args)
    return (time.perf_counter() - t0) / number


def measure(funcs: dict, args=(), number: int = 100, repeat: int = 21) -> dict:
    """Interleaved rounds: each round times the dark frame and every function once. Returns per-name samples (s)."""
    names = list(funcs)
    samples = {"__dark__": [], **{n: [] for n in names}}
    for _ in range(repeat):
        samples["__dark__"].append(_sample(_dark, args, number))
        for n in names:
            samples[n].append(_sample(funcs[n], args, number))
    return samples


def _robust_sd(xs) -> float:
    m = statistics.median(xs)
    return 1.4826 * statistics.median(abs(x - m) for x in xs)


def summarize(samples: dict) -> dict:
    dark = samples["__dark__"]
    d_med, d_noise = statistics.median(dark), _robust_sd(dark)
    out = {"dark": d_med, "noise": d_noise, "rows": {}}
    for n, xs in samples.items():
        if n == "__dark__":
            continue
        raw = statistics.median(xs)
        noise = max(d_noise, 1e-12)                       # the floor: how much the empty call itself jitters
        sig = raw - d_med
        # standard error of a median ~ 1.2533 * sd / sqrt(n); the target's own spread decides comparisons
        se = 1.2533 * max(_robust_sd(xs), d_noise) / len(xs) ** 0.5
        out["rows"][n] = {"raw": raw, "signal": sig, "noise": noise, "snr": sig / noise, "se": se,
                          "below_floor": sig < 3 * noise}
    return out


def compare(summary: dict, a: str, b: str) -> dict:
    ra, rb = summary["rows"][a], summary["rows"][b]
    combined = (ra["se"] ** 2 + rb["se"] ** 2) ** 0.5
    diff = ra["signal"] - rb["signal"]
    res = {"raw_ratio": ra["raw"] / rb["raw"] if rb["raw"] else float("inf"),
           "corrected_ratio": ra["signal"] / rb["signal"] if rb["signal"] > 0 else float("inf"),
           "diff": diff, "noise": combined}
    if ra["below_floor"] and rb["below_floor"]:
        res["verdict"] = "BELOW NOISE FLOOR"
    elif abs(diff) < 3 * combined:
        res["verdict"] = "NO DIFFERENCE"
    else:
        res["verdict"] = f"{b} FASTER" if diff > 0 else f"{a} FASTER"
    return res


def format_report(s: dict, cmp=None, names=()) -> str:
    out = [f"dark frame (empty call): {s['dark'] * 1e9:.1f} ns, noise {s['noise'] * 1e9:.1f} ns",
           f"{'function':<24}{'raw ns':>12}{'signal ns':>12}{'noise ns':>11}{'SNR':>9}"]
    for n, r in s["rows"].items():
        out.append(f"{n:<24}{r['raw'] * 1e9:>12.1f}{r['signal'] * 1e9:>12.1f}{r['noise'] * 1e9:>11.1f}{r['snr']:>9.1f}"
                   + ("  BELOW NOISE FLOOR" if r["below_floor"] else ""))
    if cmp:
        a, b = names
        out.append(f"{a} / {b}: raw ratio {cmp['raw_ratio']:.3f}, dark-corrected ratio {cmp['corrected_ratio']:.3f}"
                   f" -> {cmp['verdict']}")
    return "\n".join(out)


# ---------------------------------------------------------------- selftest
def _selftest() -> int:
    fails = 0

    def check(name, cond):
        nonlocal fails
        print(("PASS " if cond else "FAIL ") + name)
        fails += 0 if cond else 1

    def tiny_a(x):
        return x

    def tiny_b(x):
        return x

    def slow(x):
        s = 0
        for i in range(x):
            s += i
        return s

    def slower(x):
        s = 0
        for i in range(3 * x):
            s += i
        return s

    smp = measure({"tiny_a": tiny_a, "tiny_b": tiny_b, "slow": slow, "slower": slower}, (2000,), number=20,
                  repeat=15)
    s = summarize(smp)
    check("an identity function is at or below the noise floor", s["rows"]["tiny_a"]["snr"] < 20)
    check("a 2000-step loop stands far above the floor", not s["rows"]["slow"]["below_floor"]
          and s["rows"]["slow"]["snr"] > 20)
    c = compare(s, "slow", "slower")
    check("3x the work is seen as slow FASTER with corrected ratio near 1/3",
          c["verdict"] == "slow FASTER" and 0.2 < c["corrected_ratio"] < 0.5)
    check("two identical tiny functions are not called different",
          compare(s, "tiny_a", "tiny_b")["verdict"] in ("BELOW NOISE FLOOR", "NO DIFFERENCE"))
    fake = {"__dark__": [100e-9] * 9 + [101e-9], "a": [150e-9] * 10, "b": [400e-9] * 10}
    fs = summarize(fake)
    check("dark subtraction: raw ratio 0.375 becomes corrected 0.167",
          abs(compare(fs, "a", "b")["raw_ratio"] - 0.375) < 1e-9
          and abs(compare(fs, "a", "b")["corrected_ratio"] - 50 / 300) < 1e-9)
    check("report prints the dark frame line", format_report(fs).startswith("dark frame"))
    noisy = {"__dark__": [100e-9] * 10, "a": [x * 1e-9 for x in (380, 420, 400, 390, 410, 400, 395, 405)],
             "b": [x * 1e-9 for x in (405, 395, 400, 410, 390, 400, 420, 380)]}
    check("equal signals above the floor are NO DIFFERENCE", compare(summarize(noisy), "a", "b")["verdict"]
          == "NO DIFFERENCE")
    print("selftest:", "ALL PASS" if not fails else f"{fails} FAILED")
    return 0 if not fails else 1


def _parse(v: str):
    for cast in (int, float):
        try:
            return cast(v)
        except ValueError:
            pass
    return v


def main(argv) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return _selftest()
    args = list(argv)
    fargs, number, repeat = [], 100, 21
    try:
        while "--arg" in args:
            i = args.index("--arg")
            fargs.append(_parse(args[i + 1]))
            del args[i:i + 2]
        for name in ("--number", "--repeat"):
            if name in args:
                i = args.index(name)
                v = int(args[i + 1])
                del args[i:i + 2]
                number, repeat = (v, repeat) if name == "--number" else (number, v)
        funcs = {}
        for t in args:
            path, _, fn = t.rpartition(":")
            p = Path(path).resolve()
            sys.path.insert(0, str(p.parent))
            spec = importlib.util.spec_from_file_location("_df_" + p.stem, p)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            funcs[fn if fn not in funcs else t] = getattr(mod, fn)
        if not funcs:
            raise ValueError("name one or two functions as path.py:func")
        s = summarize(measure(funcs, tuple(fargs), number, repeat))
    except (ValueError, OSError, IndexError, AttributeError, ImportError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    names = list(funcs)[:2]
    c = compare(s, *names) if len(names) == 2 else None
    print(format_report(s, c, names))
    if c:
        return 0 if c["verdict"].endswith("FASTER") else 1
    return 1 if s["rows"][names[0]]["below_floor"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
