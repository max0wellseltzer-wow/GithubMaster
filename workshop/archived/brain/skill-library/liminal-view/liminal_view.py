"""liminal-view - count items in transition (half-done, pending, in flight) as their own category (backs liminal-view).

    python liminal_view.py --selftest
    python liminal_view.py <file|text|plan|items.json> [--json]
Every line, step or item is sorted into LIMINAL (pending, in progress, WIP, draft, queued, running, waiting, blocked,
staged, uncommitted, not yet, awaiting, on hold, unmerged...), DONE (done, landed, merged, shipped, passed, fixed...),
NOT-STARTED (todo, backlog, planned, proposed, idea) or UNMARKED. Liminal markers win over done ("not yet done" is
liminal). Items use a status/state/stage field and, if present, an age column for the oldest thing stuck in between.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, label_of, load_subject, report, run_cli, sentences, view  # noqa: E402

NAME = "liminal-view"
PATS = [("LIMINAL", r"\b(?:pending|in[- ]progress|wip|half[- ]?(?:done|finished|built|way)|partial(?:ly)?|drafts?|queued|running|"
                    r"waiting|blocked|in[- ]flight|staged|uncommitted|not yet|awaiting|on hold|paused|ongoing|unmerged|"
                    r"under review|in review|started|midway|stuck)\b"),
        ("DONE", r"\b(?:done|landed|merged|shipped|completed?|finished|passed|closed|fixed|resolved|delivered)\b"),
        ("NOT-STARTED", r"\b(?:todo|to do|not started|backlog|planned|proposed|idea|someday)\b")]
AGE_KEYS = ("age", "age_days", "days", "days_ago")


def classify(s: str) -> str:
    low = s.lower()
    return next((c for c, p in PATS if re.search(p, low)), "UNMARKED")


def apply(subject, kind=None, **opts) -> dict:
    k, v = load_subject(subject, kind)
    ages = {}
    if k == "text":
        lines = [ln.strip() for ln in v.splitlines() if ln.strip()]
        units = lines if len(lines) >= 3 else sentences(v)
        units = [(u[:90], u) for u in units]
    elif k == "plan":
        units = [(u[:90], u) for u in v]
    elif k in ("items", "table"):
        sk = next((s for s in ("status", "state", "stage") if s in v[0]), None)
        ak = next((a for a in AGE_KEYS if all(isinstance(it.get(a), (int, float)) for it in v)), None)
        units = []
        for i, it in enumerate(v):
            txt = str(it[sk]) if sk else " ".join(str(x) for x in it.values() if isinstance(x, str))
            units.append((label_of(it, i), txt))
            if ak:
                ages[label_of(it, i)] = it[ak]
    else:
        raise ValueError(f"liminal-view reads text, a plan or items, not {k}")
    if not units:
        raise ValueError("liminal-view needs at least one line or item")
    cls = {lab: classify(txt) for lab, txt in units}
    counts = {c: sum(x == c for x in cls.values()) for c in ("LIMINAL", "DONE", "NOT-STARTED", "UNMARKED")}
    lim = [lab for lab in cls if cls[lab] == "LIMINAL"]
    lim.sort(key=lambda lab: -ages.get(lab, 0))
    f = [{"what": f"IN BETWEEN{f' ({ages[lab]:g} old)' if lab in ages else ''}: {lab}", "state": "LIMINAL"} for lab in lim]
    marked = counts["LIMINAL"] + counts["DONE"] + counts["NOT-STARTED"]
    share = counts["LIMINAL"] / marked if marked else 0.0
    f.append({"what": "tally " + ", ".join(f"{c.lower()} {n}" for c, n in counts.items())})
    oldest = lim[0] if lim and ages else None
    summ = (f"{counts['LIMINAL']} of {len(units)} in transition ({share:.0%} of the marked); done {counts['DONE']}, not started {counts['NOT-STARTED']}"
            + (f"; oldest in between '{oldest}'" if oldest else ""))
    return view(NAME, k, f, summ, liminal_share=round(share, 4), oldest=oldest, **{c.lower().replace("-", "_"): n for c, n in counts.items()})


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["plan"])
    ok["probe plan: plain imperative steps carry no state, all unmarked"] = p["stats"]["unmarked"] == 6 and p["stats"]["liminal"] == 0
    board = "cache rebuild: done\nscreener v2: in progress\nforward record: not yet done\nalpaca feed: blocked on keys\nnew lens: todo\nnotes: merged"
    b = apply(board)
    ok["planted board: 3 in between, 2 done, 1 todo; 'not yet done' counts as in between"] = (
        b["stats"]["liminal"] == 3 and b["stats"]["done"] == 2 and b["stats"]["not_started"] == 1)
    its = [{"name": "a", "status": "WIP", "age": 2}, {"name": "b", "status": "pending review", "age": 30},
           {"name": "c", "status": "shipped", "age": 90}]
    i = apply(its)
    ok["planted items: oldest in-between is b (30 old), shipped c is done"] = i["stats"]["oldest"] == "b" and i["stats"]["done"] == 1
    ok["classify: 'half-done', 'staged', 'uncommitted' are liminal; 'landed' is done"] = (
        [classify(x) for x in ("half-done port", "staged files", "uncommitted edits", "landed on main")] == ["LIMINAL"] * 3 + ["DONE"])
    ok["probe text: no transition markers"] = apply(PROBES["text"])["stats"]["liminal"] == 0
    try:
        apply(PROBES["series"])
        ok["planted bad input (series) is refused"] = False
    except ValueError:
        ok["planted bad input (series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
