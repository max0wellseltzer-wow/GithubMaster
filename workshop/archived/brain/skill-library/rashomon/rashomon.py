"""rashomon - several accounts of one event, lined up fact by fact, with the conflicts tabulated (backs rashomon).

    python rashomon.py --selftest
    python rashomon.py <file|text|json> [--json]
Accounts: items with a text/account field, a list of strings, or text blocks split on blank lines ('Name: ...'
labels a block). Each account is reduced to slot -> value facts:
  time/day  clock times (3 am, 14:05) under time; weekdays, dates, yesterday/today under day;
  number    a number with a unit word (40 minutes, 5 bps, 12 trades) under the unit as slot, else under the noun it
            counts (608 picks -> pick), else under the content word just before it (Sharpe was 3.4 -> sharpe);
  polarity  every content word shared by >= 2 accounts gets yes/no from a negation (not, never, no, n't, didn't)
            within three words before it.
An account that states several values for one slot keeps all of them (ran 15 hours ... the 8 hour limit -> hour =
8/15), so agreement needs the same value(s) from every account that states the slot - the 2026-10-24 survey saw
'hour = 8' and 'number = 608' called agreed when one account said 15 hours and another 0 picks.
The table lists each slot's value per account; CONFLICT where two accounts give different values, agreed where all
that mention it match, and silent accounts per slot.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, label_of, load_subject, report, run_cli, sentences, view  # noqa: E402

NAME = "rashomon"
TIME = re.compile(r"\b(\d{1,2}(?::\d{2})?\s*(?:am|pm)|\d{1,2}:\d{2}|monday|tuesday|wednesday|thursday|friday|saturday|sunday|"
                  r"\d{4}-\d{2}-\d{2}|yesterday|today|tonight)\b", re.I)
NUM = re.compile(r"(?<![\w.])(\d[\d,]*\.?\d*)\s*(%|[A-Za-z]+)?")
UNITS = {"minute": "minute", "min": "minute", "hour": "hour", "h": "hour", "hr": "hour", "second": "second", "sec": "second",
         "s": "second", "day": "day", "week": "week", "bar": "bar", "trade": "trade", "row": "row", "%": "percent",
         "percent": "percent", "bps": "bps", "bp": "bps", "ms": "ms", "gb": "gb", "mb": "mb", "file": "file", "job": "job",
         "skill": "skill", "test": "test", "error": "error", "lane": "lane", "x": "x"}
NEG = {"not", "never", "no", "didn't", "didnt", "wasn't", "isn't", "don't", "doesn't", "nothing", "without"}


def _stem(w: str) -> str:
    w = w.lower()
    for suf in ("ing", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[: -len(suf)]
    return w


def accounts(subject, kind=None) -> list:
    if isinstance(subject, (list, tuple)) and subject and all(isinstance(x, dict) for x in subject):
        out = []
        for i, it in enumerate(subject):
            body = it.get("text") or it.get("account") or it.get("description")
            if not isinstance(body, str):
                raise ValueError(f"{NAME}: item {i} has no text/account field")
            out.append((str(it.get("source") or label_of(it, i)), body))
        return out
    k, val = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    if k == "plan":
        return [(f"#{i}", s) for i, s in enumerate(val)]
    if k != "text":
        raise ValueError(f"{NAME} reads several accounts (text blocks, a list or items), not {k}")
    out = []
    for i, b in enumerate(x for x in re.split(r"\n\s*\n", val.strip()) if x.strip()):
        m = re.match(r"\s*([\w\- ]{1,30}):\s+(.*)", b, re.S)
        out.append((m.group(1).strip(), m.group(2)) if m else (f"#{i}", b))
    return out


def _add(out: dict, slot: str, value: str) -> None:
    """Keep EVERY distinct value an account states for a slot. The last-one-wins store made the 2026-10-24 survey's
    PC account ('ran for 15 hours ... the 8 hour limit') read hour = 8, and three accounts then 'agreed' on 8."""
    vals = out.setdefault(slot, [])
    if value not in vals:
        vals.append(value)


def _join(vals: list) -> str:
    """One comparable string per slot: numbers in numeric order, then words (8/15)."""
    def key(v):
        try:
            return (0, float(v), v)
        except ValueError:
            return (1, 0.0, v)
    return "/".join(sorted(vals, key=key))


CLOCK = re.compile(r"\d{1,2}(?::\d{2})?(?: ?[ap]m)?$")


def facts(text: str) -> dict:
    out = {}
    for s in sentences(text) or [text]:
        for t in TIME.findall(s):
            t = re.sub(r"\s+", " ", t.lower())
            _add(out, "time" if CLOCK.match(t) else "day", t)
        rest = TIME.sub(" ", s)
        toks = re.findall(r"[A-Za-z']+|\d[\d,]*\.?\d*|%", rest)
        for m in NUM.finditer(rest):
            w = (m.group(2) or "").lower()
            unit = UNITS.get(w) or UNITS.get(w.rstrip("s"))
            if unit:
                slot = unit
            elif w.isalpha() and len(w) >= 3 and w not in STOP and w not in NEG:
                slot = _stem(w)                   # the noun the number counts: '608 picks' and '0 picks' -> pick
            else:
                before = [t for t in re.findall(r"[A-Za-z']+", rest[:m.start()]) if t.lower() not in STOP and len(t) >= 3]
                slot = _stem(before[-1]) if before else "number"
            _add(out, slot, m.group(1).replace(",", ""))
        low = [t.lower() for t in toks]
        for i, t in enumerate(low):
            if t.isalpha() and t not in STOP and t not in NEG and len(t) >= 3:
                neg = any(x in NEG or x.endswith("n't") for x in low[max(0, i - 3):i])
                out.setdefault("?" + _stem(t), "no" if neg else "yes")
    return {k: (_join(v) if isinstance(v, list) else v) for k, v in out.items()}


def apply(subject, kind=None, **opts) -> dict:
    acc = accounts(subject, kind)
    if len(acc) < 2:
        raise ValueError(f"{NAME} needs >= 2 accounts, got {len(acc)} (separate them with blank lines)")
    F = {lab: facts(t) for lab, t in acc}
    slots = {}
    for lab, fs in F.items():
        for s, v in fs.items():
            slots.setdefault(s, {})[lab] = v
    f, conflicts, agreed = [], [], []
    for s, vals in sorted(slots.items(), key=lambda kv: (kv[0].startswith("?"), kv[0])):
        if len(vals) < 2:
            continue
        name = f"did '{s[1:]}' happen" if s.startswith("?") else s
        silent = [lab for lab in F if lab not in vals]
        if len(set(vals.values())) > 1:
            conflicts.append(name)
            f.append({"what": f"CONFLICT {name}: " + "; ".join(f"{a}={v}" for a, v in vals.items())
                              + (f" (silent: {silent})" if silent else ""), "slot": name, "values": vals, "conflict": True})
        elif not s.startswith("?") or len(vals) == len(F):
            agreed.append(name)
            f.append({"what": f"agreed {name} = {next(iter(vals.values()))} ({len(vals)}/{len(F)} accounts)",
                      "slot": name, "values": vals, "conflict": False})
    return view(NAME, "text", f, f"{len(F)} accounts; {len(conflicts)} conflicting slots {conflicts[:5]}; "
                f"{len(agreed)} agreed", conflicts=conflicts, agreed=agreed, accounts=len(F))


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["plan"])
    ok["probe plan: steps share no fact slots, so no conflict"] = p["stats"]["conflicts"] == [] and p["stats"]["accounts"] == 6
    plant = ("Ops: The job failed at 3 am after 40 minutes.\n\n"
             "Dev: The job did not fail; it ran at 4 am for 40 minutes.\n\n"
             "Log: The job failed at 3 am with 12 errors.")
    q = apply(plant)
    ok["planted: the clock time conflicts (3 am vs 4 am)"] = "time" in q["stats"]["conflicts"]
    ok["planted: whether the job failed conflicts (did not fail vs failed)"] = "did 'fail' happen" in q["stats"]["conflicts"]
    ok["planted: 40 minutes is agreed by the two accounts that give a duration"] = "minute" in q["stats"]["agreed"]
    ok["a number without a unit is slotted under the word before it"] = facts("The Sharpe was 3.4.").get("sharpe") == "3.4"
    r = apply([{"source": "a", "text": "Fill rate was 92%."}, {"source": "b", "text": "Fill rate was 88%."}])
    ok["items mode: 92% vs 88% conflict under percent"] = "percent" in r["stats"]["conflicts"]
    # survey 2026-10-24 (three accounts of one nightly refresh-cache run): 'number = 608' and 'hour = 8' read agreed
    night = ("PC: The nightly job started at 1 am and ran for 15 hours, so it did not finish before the 8 hour limit. "
             "608 picks were stored.\n\n"
             "Cloud: The nightly job started at 2 am and finished in 8 hours. 608 picks were stored and the pages were "
             "rebuilt.\n\nLog: started at 1 am, killed at the 8 hour limit; 0 picks were stored; pages were not rebuilt.")
    n = apply(night)
    ok["608 vs 0 picks conflicts under 'pick', 15 vs 8 hours under 'hour' (8/15 kept), nothing 'agreed' on them"] = (
        "pick" in n["stats"]["conflicts"] and "hour" in n["stats"]["conflicts"]
        and not any(a in n["stats"]["agreed"] for a in ("pick", "hour", "number"))
        and any(f["slot"] == "hour" and f["values"].get("PC") == "8/15" for f in n["findings"]))
    try:
        apply(PROBES["text"], kind="text")
        ok["planted bad input (one account) is refused"] = False
    except ValueError:
        ok["planted bad input (one account) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
