"""sonify - hear a series: map it to pentatonic tones and write a WAV file (backs sonify).

    python sonify.py --selftest
    python sonify.py <series file> [--opt out=<file.wav>] [--opt tone_ms=120] [--json]
Pitch: the value, min-max scaled onto 15 notes of C-major pentatonic over three octaves from C4 (no wrong notes, so
the ear hears contour, not dissonance). Loudness: the size of the bar's move relative to the largest move, so a crash
is loud. Each bar is one tone with a 5 ms fade at both ends (no clicks); 8 kHz mono 16-bit PCM via the stdlib wave
module. Series longer than max_bars are thinned by an even stride. Reports the file, its duration, the pitch range,
the notes visited and the loudest jumps (bar, note to note, interval in scale steps).
"""
from __future__ import annotations

import array
import hashlib
import math
import sys
import tempfile
import wave
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, view  # noqa: E402

NAME = "sonify"
RATE = 8000
STEPS = [0, 2, 4, 7, 9]  # pentatonic semitone offsets
NOTE_NAMES = ["C", "D", "E", "G", "A"]
SCALE = [(f"{NOTE_NAMES[i % 5]}{4 + i // 5}", 261.6256 * 2 ** ((12 * (i // 5) + STEPS[i % 5]) / 12)) for i in range(15)]


def pitches(x):
    lo, hi = min(x), max(x)
    return [0 if hi == lo else round((v - lo) / (hi - lo) * (len(SCALE) - 1)) for v in x]


def apply(subject, kind=None, out: str = "", tone_ms: float = 120, max_bars: float = 2000, **opts) -> dict:
    k, x = load_subject(subject, kind)
    if k != "series":
        raise ValueError(f"{NAME} reads a series, not {k}")
    if len(x) < 2:
        raise ValueError(f"{NAME} needs >= 2 points")
    stride = max(1, math.ceil(len(x) / int(max_bars)))
    x = x[::stride]
    idx = pitches(x)
    moves = [0.0] + [abs(b - a) for a, b in zip(x, x[1:])]
    big = max(moves) or 1.0
    n = int(RATE * tone_ms / 1000)
    fade = max(1, int(RATE * 0.005))
    pcm = array.array("h")
    for p, mv in zip(idx, moves):
        f0, amp = SCALE[p][1], 0.25 + 0.6 * mv / big
        w = 2 * math.pi * f0 / RATE
        for t in range(n):
            env = min(1.0, t / fade, (n - 1 - t) / fade)
            pcm.append(int(32767 * amp * env * math.sin(w * t)))
    path = Path(out) if out else Path(tempfile.gettempdir()) / (
        "sonify_" + hashlib.sha1(repr(x).encode()).hexdigest()[:8] + ".wav")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(RATE)
        wf.writeframes(pcm.tobytes())
    jumps = sorted(range(1, len(idx)), key=lambda i: (-abs(idx[i] - idx[i - 1]), -moves[i], i))[:5]
    f = [{"what": f"wrote {path} ({len(x)} tones x {int(tone_ms)} ms = {len(x) * tone_ms / 1000:.1f} s, 8 kHz mono 16-bit)", "file": str(path)}]
    f.append({"what": f"pitch range {SCALE[min(idx)][0]}..{SCALE[max(idx)][0]} ({len(set(idx))} distinct notes); "
                      f"starts on {SCALE[idx[0]][0]}, ends on {SCALE[idx[-1]][0]}"})
    for i in jumps:
        if idx[i] != idx[i - 1]:
            f.append({"what": f"leap at bar {i * stride}: {SCALE[idx[i - 1]][0]} -> {SCALE[idx[i]][0]} "
                              f"({idx[i] - idx[i - 1]:+d} steps, loudness {0.25 + 0.6 * moves[i] / big:.2f})", "bar": i * stride,
                      "steps": idx[i] - idx[i - 1]})
    melody = " ".join(SCALE[p][0] for p in idx[:16]) + (" ..." if len(idx) > 16 else "")
    return view(NAME, "series", f, f"melody {melody}", file=str(path), seconds=round(len(x) * tone_ms / 1000, 2),
                stride=stride, notes=[SCALE[p][0] for p in idx])


def _selftest() -> bool:
    ok = {}
    tmp = Path(tempfile.gettempdir())
    p = apply(PROBES["series"], out=str(tmp / "sonify_selftest_probe.wav"))
    with wave.open(p["stats"]["file"], "rb") as wf:
        frames, ch, sw = wf.getnframes(), wf.getnchannels(), wf.getsampwidth()
    ok["probe: WAV written with 24 tones of 960 frames, mono 16-bit"] = (frames == 24 * 960 and ch == 1 and sw == 2)
    ok["probe: the crash is the biggest leap, downward, at bar 8"] = any(
        d.get("bar") == 8 and d["steps"] < 0 for d in p["findings"][2:3])
    ok["probe: the low of 97.5 is C4 and the high of 110.2 is A6"] = (
        p["stats"]["notes"][9] == "C4" and p["stats"]["notes"][22] == "A6")
    r = apply([1, 2, 3, 4, 5, 6], out=str(tmp / "sonify_selftest_rise.wav"))
    ok["planted rising series gives a rising melody"] = [n for n in r["stats"]["notes"]] == sorted(
        r["stats"]["notes"], key=lambda s: [n for n, _ in SCALE].index(s))
    flat = apply([5, 5, 5], out=str(tmp / "sonify_selftest_flat.wav"))
    ok["planted flat series is one repeated note"] = set(flat["stats"]["notes"]) == {"C4"}
    long = apply(list(range(5000)), out=str(tmp / "sonify_selftest_long.wav"), tone_ms=5)
    ok["long series is thinned to <= max_bars tones"] = long["stats"]["stride"] == 3 and len(long["stats"]["notes"]) <= 2000
    for fn in ("probe", "rise", "flat", "long"):
        (tmp / f"sonify_selftest_{fn}.wav").unlink(missing_ok=True)
    try:
        apply("words not numbers", kind="text")
        ok["planted bad input (text) is refused"] = False
    except ValueError:
        ok["planted bad input (text) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
