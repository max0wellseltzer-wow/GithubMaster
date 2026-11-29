"""abort_modes - every phase of a risky operation gets a precomputed abort plan (backs abort-modes).

Crewed launch vehicles fly with abort modes worked out before launch for every phase of ascent (the Space
Shuttle had RTLS, TAL, ATO and AOA, each valid only in its window, from memory - verify), each with a
measurable trigger (an engine out, a velocity below a line), a known procedure, and a known end state. Past
a certain point some modes stop being available. Apply the same discipline to a merge wave, a migration, a
scheduled-task re-registration or a data rebuild: for every phase write

    abort_trigger      an OBSERVABLE condition (exit code != 0, sha mismatch, row count < N, test FAIL ...)
    rollback           the action that undoes this phase (using only this phase or earlier ones)
    state_after_abort  what the world looks like after the rollback
    point_of_no_return true on the phase after which a full rollback is no longer possible

check() FAILs a missing field, a duplicate phase, a vague trigger (no number, comparison or named observable),
a rollback that depends on a LATER phase, and a plan with no point-of-no-return marker (set
"no_point_of_no_return": true at plan level if everything is reversible). render() draws a one-screen table.

    python abort_modes.py check plan.json|plan.md     # exit 1 on any FAIL
    python abort_modes.py --selftest

Markdown form: a table with header | phase | trigger | rollback | state after abort | ponr | [| depends |].
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

FIELDS = ("abort_trigger", "rollback", "state_after_abort")
# observable markers: a digit, a comparison, or a named checkable thing
MEASURABLE = re.compile(
    r"\d|[<>=]|!=|\b(exit code|exit status|returns?|fails?|failed|FAIL|missing|absent|present|exists?|sha|hash|"
    r"count|rows?|http|status|timeout|times out|error|errors|diff|mismatch|differs?|empty|non-empty|lock|"
    r"conflict|selftest|test|tests|checksum|size|log line|alert|crash(es|ed)?|not found|unreachable)\b", re.I)
VAGUE = re.compile(r"\b(something|anything|goes wrong|looks? (off|bad|wrong|weird)|issues?|problems?|"
                   r"unexpected|if needed|as appropriate|feels?|seems?|maybe|tbd|todo)\b", re.I)


def parse_markdown(text: str) -> dict:
    rows = [ln.strip() for ln in text.splitlines() if ln.strip().startswith("|")]
    if len(rows) < 3:
        raise ValueError("no markdown table with a header, separator and at least one phase row")
    cells = lambda ln: [c.strip() for c in ln.strip().strip("|").split("|")]
    head = [h.lower() for h in cells(rows[0])]
    col = lambda *keys: next((i for i, h in enumerate(head) if any(k in h for k in keys)), None)
    ci = {"name": col("phase"), "abort_trigger": col("trigger"), "rollback": col("rollback"),
          "state_after_abort": col("state"), "point_of_no_return": col("ponr", "no return"),
          "rollback_depends_on": col("depend")}
    if ci["name"] is None:
        raise ValueError("markdown table has no 'phase' column")
    phases = []
    for ln in rows[2:]:
        c = cells(ln)
        get = lambda k: (c[ci[k]] if ci[k] is not None and ci[k] < len(c) else "")
        dep = get("rollback_depends_on")
        phases.append({"name": get("name"), "abort_trigger": get("abort_trigger"), "rollback": get("rollback"),
                       "state_after_abort": get("state_after_abort"),
                       "point_of_no_return": get("point_of_no_return").lower() in ("yes", "y", "true", "x", "ponr"),
                       "rollback_depends_on": [d.strip() for d in dep.split(",") if d.strip() and d.strip() != "-"]})
    nopo = bool(re.search(r"no[_ ]point[_ ]of[_ ]no[_ ]return\s*[:=]\s*(true|yes)", text, re.I))
    return {"phases": phases, "no_point_of_no_return": nopo}


def load(path) -> dict:
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    return json.loads(text) if p.suffix.lower() == ".json" else parse_markdown(text)


def check(plan: dict) -> list:
    """Return a list of (level, phase, message); level is FAIL or WARN. Empty list = plan is sound."""
    out = []
    phases = plan.get("phases") or []
    if not phases:
        return [("FAIL", "-", "plan has no phases")]
    names = [str(p.get("name", "")).strip() for p in phases]
    index = {}
    for i, nm in enumerate(names):
        if not nm:
            out.append(("FAIL", f"#{i + 1}", "phase has no name"))
        elif nm in index:
            out.append(("FAIL", nm, "duplicate phase name"))
        else:
            index[nm] = i
    for i, p in enumerate(phases):
        nm = names[i] or f"#{i + 1}"
        for f in FIELDS:
            if not str(p.get(f, "")).strip():
                out.append(("FAIL", nm, f"missing {f}"))
        trig = str(p.get("abort_trigger", ""))
        if trig.strip() and not MEASURABLE.search(trig):
            out.append(("FAIL", nm, f"trigger is not measurable (no number, comparison or observable): {trig!r}"))
        elif trig.strip() and VAGUE.search(trig) and not re.search(r"\d|[<>=]", trig):
            out.append(("WARN", nm, f"trigger reads vague - name the number or the check: {trig!r}"))
        later = names[i + 1:]
        deps = list(p.get("rollback_depends_on") or [])
        rb = str(p.get("rollback", ""))
        deps += [ln for ln in later if ln and re.search(r"(?<![\w-])" + re.escape(ln) + r"(?![\w-])", rb)]
        for d in dict.fromkeys(deps):
            if d not in index:
                out.append(("FAIL", nm, f"rollback depends on unknown phase {d!r}"))
            elif index[d] > i:
                out.append(("FAIL", nm, f"rollback depends on LATER phase {d!r} - it will not exist when aborting here"))
    ponr = [names[i] for i, p in enumerate(phases) if p.get("point_of_no_return")]
    if not ponr and not plan.get("no_point_of_no_return"):
        out.append(("FAIL", "-", "no phase marked point_of_no_return (or set no_point_of_no_return: true)"))
    if len(ponr) > 1:
        out.append(("WARN", ",".join(ponr), "more than one point of no return - the first one is the real one"))
    if ponr and ponr[0] == names[0] and len(names) > 1:
        out.append(("WARN", ponr[0], "the very first phase is the point of no return - nothing is reversible"))
    return out


def render(plan: dict, width: int = 118) -> str:
    phases = plan.get("phases") or []
    ponr_i = next((i for i, p in enumerate(phases) if p.get("point_of_no_return")), None)
    cols = [("#", 3), ("phase", 16), ("abort trigger", 30), ("rollback", 30), ("state after abort", 0)]
    fixed = sum(w for _, w in cols) + 2 * (len(cols) - 1)
    cols[-1] = (cols[-1][0], max(10, width - fixed))
    cut = lambda s, w: (s if len(s) <= w else s[: w - 1] + "~").ljust(w)
    line = lambda vals: "  ".join(cut(str(v), w) for v, (_, w) in zip(vals, cols)).rstrip()
    rows = [line([c for c, _ in cols]), "-" * min(width, fixed + cols[-1][1])]
    for i, p in enumerate(phases):
        rows.append(line([i + 1, p.get("name", ""), p.get("abort_trigger", ""), p.get("rollback", ""),
                          p.get("state_after_abort", "")]))
        if i == ponr_i:
            rows.append("=" * 10 + f" POINT OF NO RETURN after phase {i + 1} - aborts beyond here are forward-fixes "
                        + "=" * 10)
    return "\n".join(rows)


GOOD = {"name": "merge wave", "phases": [
    {"name": "snapshot", "abort_trigger": "git status not clean or tag push exit code != 0",
     "rollback": "delete the archive tag", "state_after_abort": "repo unchanged", "point_of_no_return": False},
    {"name": "merge", "abort_trigger": "conflict count > 0 or selftest FAIL",
     "rollback": "git reset --hard to the snapshot tag", "state_after_abort": "main at snapshot sha",
     "point_of_no_return": False},
    {"name": "push", "abort_trigger": "push returns non-zero or remote sha != local sha",
     "rollback": "revert commit on top, push again", "state_after_abort": "remote has merge + revert",
     "point_of_no_return": True},
    {"name": "delete branches", "abort_trigger": "archive tag sha mismatch for any branch",
     "rollback": "recreate branch from archive tag", "state_after_abort": "branch restored from tag",
     "point_of_no_return": False}]}


def _selftest() -> bool:
    import copy
    import random
    rng = random.Random("abort-modes/selftest")
    ok = {}
    ok["a complete plan with measurable triggers and one point of no return passes clean"] = check(GOOD) == []
    p = copy.deepcopy(GOOD)
    victim = rng.randrange(len(p["phases"]))
    p["phases"][victim]["rollback"] = ""
    r = check(p)
    ok["a phase with a missing rollback FAILs on that phase"] = (
        any(lv == "FAIL" and ph == GOOD["phases"][victim]["name"] and "rollback" in m for lv, ph, m in r))
    p = copy.deepcopy(GOOD)
    p["phases"][1]["abort_trigger"] = "if something goes wrong"
    ok["planted vague trigger ('if something goes wrong') FAILs as not measurable"] = (
        any(lv == "FAIL" and ph == "merge" and "measurable" in m for lv, ph, m in check(p)))
    p = copy.deepcopy(GOOD)
    p["phases"][0]["rollback"] = "restore from the backup taken in push"
    p["phases"][1]["rollback_depends_on"] = ["delete branches"]
    r = check(p)
    ok["rollbacks that depend on a LATER phase (by text and by field) both FAIL"] = (
        any(ph == "snapshot" and "LATER" in m for _, ph, m in r) and any(ph == "merge" and "LATER" in m for _, ph, m in r))
    p = copy.deepcopy(GOOD)
    p["phases"][2]["point_of_no_return"] = False
    p["phases"].append(dict(GOOD["phases"][0]))
    r = check(p)
    ok["no point-of-no-return marker FAILs; a duplicate phase name FAILs"] = (
        any("point_of_no_return" in m for _, _, m in r) and any("duplicate" in m for _, _, m in r))
    md = "| phase | trigger | rollback | state after abort | ponr |\n|---|---|---|---|---|\n" + "\n".join(
        f"| {ph['name']} | {ph['abort_trigger']} | {ph['rollback']} | {ph['state_after_abort']} | "
        f"{'yes' if ph['point_of_no_return'] else 'no'} |" for ph in GOOD["phases"])
    parsed = parse_markdown(md)
    ok["the markdown table parses to the same plan and checks clean"] = (
        [x["name"] for x in parsed["phases"]] == [x["name"] for x in GOOD["phases"]] and check(parsed) == []
        and parsed["phases"][2]["point_of_no_return"])
    t = render(GOOD).splitlines()
    ok["render is one screen: <= 118 wide, header + rule + 4 phases + the PONR line"] = (
        max(len(x) for x in t) <= 118 and len(t) == 7 and "POINT OF NO RETURN after phase 3" in t[5])
    try:
        parse_markdown("no table here")
        ok["text with no table raises instead of returning an empty, passing plan"] = False
    except ValueError:
        ok["text with no table raises instead of returning an empty, passing plan"] = check({"phases": []}) != []
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] == "check" and len(argv) > 1:
        plan = load(argv[1])
        print(render(plan))
        res = check(plan)
        print()
        for lv, ph, m in res:
            print(f"{lv} {ph}: {m}")
        fails = sum(lv == "FAIL" for lv, _, _ in res)
        print(f"{fails} FAIL, {len(res) - fails} WARN")
        return 1 if fails else 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
