"""epiphany-log - record the moments a lens changed a conclusion, with the before and after (backs epiphany-log).

    python epiphany_log.py --selftest
    python epiphany_log.py <series|text|plan> [--opt lenses=pinhole,prism,foreshortening --opt n=8 --opt log=PATH] [--json]
    python epiphany_log.py <records.json>        # items with before/after keys: score them directly
Run mode: the plain verdict is the subject's surface polarity (series: sign of the net move; text: positive minus
negative words). Each lens's verdict comes from its own structured output first: a stats verdict/direction/polarity/
sign key, else the sign of a stats slope/delta/net_move/change/drift. Only when it has none is the verdict the
polarity of its summary from a fixed lexicon, and that row is marked LOW-CONFIDENCE. A lens whose verdict is
non-zero and opposite to the plain one is an EPIPHANY. Records mode: a record whose before differs from its after is an
epiphany, with the words it added and dropped. --opt log appends the epiphanies to a JSONL file (nothing written otherwise).
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import random
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, view, words  # noqa: E402

NAME = "epiphany-log"
POS = set("up rise rises rising gain gains good pass passes passed strong real robust stable clean agree agrees confirmed "
          "win wins winning profit positive survives works healthy fresh warm proportional observable small".split())
NEG = set("down fall falls falling loss losses bad fail fails failed weak fragile distort distorts distorted inflated "
          "inflation stale noise illusion wrong misleads misleading negative broken drawdown worse unobservable fake "
          "stuck reversal refuted dead danger large".split())


def polarity(text: str) -> int:
    ws = words(text)
    s = sum(w in POS for w in ws) - sum(w in NEG for w in ws)
    return (s > 0) - (s < 0)


VERDICT_KEYS = ("verdict", "direction", "polarity", "sign")      # a lens's own call, string or signed number
SIGNED_KEYS = ("slope", "delta", "net_move", "net_change", "change", "drift")   # a signed measurement
UP = {"up", "bull", "bullish", "long", "rise", "rising", "positive", "pos", "+", "buy", "higher"}
DOWN = {"down", "bear", "bearish", "short", "fall", "falling", "negative", "neg", "-", "sell", "lower"}


def _sign(x):
    if isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        return (x > 0) - (x < 0)
    if isinstance(x, str):
        t = x.strip().lower()
        return 1 if t in UP else -1 if t in DOWN else None
    return None


def lens_polarity(out: dict):
    """(polarity, source). The lens's structured stats first - a verdict/direction key, then the sign of a slope or
    delta; only when neither exists, the summary's words, marked source='words' (LOW-CONFIDENCE)."""
    st = out.get("stats") or {}
    for keys in (VERDICT_KEYS, SIGNED_KEYS):
        for k in keys:
            s = _sign(st.get(k))
            if s is not None:
                return s, f"stats.{k}"
    return polarity(out.get("summary", "")), "words"


def family(skip=("pov-core", NAME)):
    for d in sorted(SK.iterdir()):
        if d.is_dir() and d.name not in skip:
            for py in d.glob("*.py"):
                src = py.read_text(encoding="utf-8", errors="replace")
                if "pov_core" in src and "def apply(" in src and "transcript" not in src.lower():
                    yield d.name, py


def load_lens(name, py):
    spec = importlib.util.spec_from_file_location("pov_lens_" + name.replace("-", "_"), py)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.apply


def _resolve(lenses, n, seed):
    if lenses and not isinstance(lenses, str):
        return [(getattr(fn, "__name__", f"lens{i}"), fn) for i, fn in enumerate(lenses)]
    fam = dict(family())
    names = [x.strip() for x in lenses.split(",")] if lenses else random.Random(f"{NAME}/{seed}").sample(sorted(fam), len(fam))
    return ((nm, load_lens(nm, fam[nm])) for nm in names if nm in fam)   # lazy: the caller stops after n lenses that could read it


def apply(subject, kind=None, lenses=None, n=8, seed=0, log=None, **opts) -> dict:
    k, v = load_subject(subject, kind)
    if k == "items" and all("before" in r and "after" in r for r in v):
        f = []
        for i, r in enumerate(v):
            b, a = str(r["before"]), str(r["after"])
            if b.strip().lower() != a.strip().lower():
                add = sorted(set(words(a)) - set(words(b)) - STOP)[:6]
                drop = sorted(set(words(b)) - set(words(a)) - STOP)[:6]
                f.append({"what": f"{r.get('lens', f'#{i}')}: '{b[:50]}' -> '{a[:50]}' (+{add} -{drop})", "lens": r.get("lens", f"#{i}"),
                          "before": b, "after": a})
        flips = f
        base = None
    else:
        if k == "series":
            base = (v[-1] > v[0]) - (v[-1] < v[0])
            plain = f"net move {v[-1] - v[0]:+.4g}"
        elif k in ("text", "plan"):
            plain_text = v if k == "text" else ". ".join(v)
            base, plain = polarity(plain_text), "surface tone of the text"
        else:
            raise ValueError(f"epiphany-log runs lenses on a series, text or plan, or reads before/after records, not {k}")
        f, flips = [], []
        for nm, fn in _resolve(lenses, n, seed):
            if len(f) >= int(n):
                break
            try:
                out = fn(subject, kind=kind)
            except Exception:  # a lens that cannot read this kind is simply silent
                continue
            pol, src = lens_polarity(out)
            low = src == "words"
            row = {"what": f"{nm}: {'+' if pol > 0 else '-' if pol < 0 else '0'} vs plain {'+' if base > 0 else '-' if base < 0 else '0'}"
                           f" [{'LOW-CONFIDENCE words' if low else src}] - {out.get('summary', '')[:110]}",
                   "lens": nm, "before": plain, "after": out.get("summary", ""), "polarity": pol, "source": src,
                   "confidence": "LOW" if low else "structured"}
            if pol and pol != base:
                row["what"] = "EPIPHANY " + row["what"]
                flips.append(row)
            f.append(row)
        f.sort(key=lambda r: not r["what"].startswith("EPIPHANY"))
    if log and flips:
        stamp = dt.datetime.now().isoformat(timespec="seconds")
        with open(str(log), "a", encoding="utf-8") as fh:
            for r in flips:
                fh.write(json.dumps({"ts": stamp, "lens": r["lens"], "before": r["before"], "after": r["after"]}) + "\n")
    summ = f"{len(flips)} epiphany(ies) in {len(f) if base is not None else len(v)} " + ("lens run(s)" if base is not None else "record(s)")
    low = [r["lens"] for r in flips if r.get("confidence") == "LOW"]
    if low:
        summ += f" ({len(low)} LOW-CONFIDENCE: read from summary words, the lens gave no verdict/slope)"
    return view(NAME, k, f, summ, epiphanies=[r["lens"] for r in flips], plain=base, low_confidence=low)


def _selftest() -> bool:
    ok = {}

    def bull(s, kind=None):
        return {"summary": "strong gains, robust and real"}

    def bear(s, kind=None):
        return {"summary": "fragile: the drawdown is an illusion of noise"}

    def mute(s, kind=None):
        raise ValueError("cannot read")
    bull.__name__, bear.__name__, mute.__name__ = "bull", "bear", "mute"
    p = apply(PROBES["series"], lenses=[bull, bear, mute])
    ok["probe series rose (+): the bearish lens is the one epiphany, the mute lens is silent"] = p["stats"]["epiphanies"] == ["bear"] and p["stats"]["plain"] == 1
    ok["planted falling series: the bullish lens becomes the epiphany"] = apply([5.0, 4, 3, 2, 1], lenses=[bull, bear])["stats"]["epiphanies"] == ["bull"]
    recs = [{"lens": "prism", "before": "trend carries the book", "after": "one whale carries the book"},
            {"lens": "pinhole", "before": "up", "after": "Up"}]
    r = apply(recs)
    ok["records mode: a changed conclusion is logged, a case-only change is not"] = r["stats"]["epiphanies"] == ["prism"]
    def warp(s, kind=None):
        return {"summary": "the scale is distorted, the rise looks inflated", "stats": {"slope": 0.42}}
    warp.__name__ = "warp"
    w = apply(PROBES["series"], lenses=[warp, bear])
    ok["planted 'distorted' summary with a positive slope stat is NOT bearish; the word-only bear is LOW-CONFIDENCE"] = (
        w["stats"]["epiphanies"] == ["bear"] and w["stats"].get("low_confidence") == ["bear"])
    ok["polarity lexicon: 'stale and distorted' is negative, 'clean pass' positive"] = polarity("stale and distorted") == -1 and polarity("clean pass") == 1
    tmp = Path(__file__).with_name("_epiphany_selftest.jsonl")
    try:
        apply(PROBES["series"], lenses=[bear], log=tmp)
        ok["--opt log appends one JSONL line per epiphany"] = len(tmp.read_text(encoding="utf-8").splitlines()) == 1
    finally:
        tmp.unlink(missing_ok=True)
    try:
        apply(PROBES["code"], lenses=[bull])
        ok["planted bad input (code) is refused"] = False
    except ValueError:
        ok["planted bad input (code) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
