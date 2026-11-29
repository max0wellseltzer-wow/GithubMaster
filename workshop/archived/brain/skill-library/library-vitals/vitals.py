"""vitals - one-call dashboard of the skill library's vital signs (backs the library-vitals skill).

Each sign gets a plain verdict: healthy / watch / act.
  skills          count                                   (info: always healthy if > 0)
  tool-backed     share of skills shipping a .py          healthy >= 60%, watch >= 40%, else act
  FAIL            skill_health failures                   healthy 0, else act
  WARN            skill_health warnings                   healthy 0, watch <= 5% of skills, else act
  route top-1     route_audit: pitch routes to itself     healthy >= 70%, watch >= 50%, else act
  route top-3                                             healthy >= 90%, watch >= 75%, else act
  births/deaths   vs --prev snapshot (wave-yield)         healthy if no skill was killed without a merge;
                                                          watch <= 5% of the old library killed, else act
  orphans         skill-graph degree 0                    healthy <= 3%, watch <= 8%, else act
  dangling refs   Pairs-with names with no folder         healthy 0, watch <= 5, else act
  mutation        (only with --mutation a,b) kill rate    healthy >= 80%, watch >= 60%, else act
  autopoiesis     share of maintenance jobs with a skill  healthy >= 80%, watch >= 50%, else act
maturity(root) grades each skill EXPERIMENTAL / TESTED / PROVEN / CUTTING-EDGE from evidence (python vitals.py
maturity [ROOT] [--only a,b] [--mutation-cache rates.json]).

    python vitals.py live [--prev OLD_ROOT] [--no-health] [--mutation skill-a,skill-b]
    python vitals.py ROOT ...
    python vitals.py --selftest

skill_health runs every tool's selftest (a minute or more on ~220 skills); --no-health skips it.
Mutation testing is slow and never runs unless --mutation names skills. Pure stdlib + sibling imports.
"""
from __future__ import annotations

import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
SK = Path(__file__).resolve().parents[1]
for _d in ("skill-health", "route-audit", "wave-yield", "skill-graph"):
    sys.path.insert(0, str(SK / _d))
from route_audit import route_audit  # noqa: E402
from skill_graph import build, roles  # noqa: E402
from skill_health import check_library  # noqa: E402
from wave_yield import wave_yield  # noqa: E402


def grade(x, healthy, watch, higher_is_better=True) -> str:
    if x is None:
        return "watch"
    if higher_is_better:
        return "healthy" if x >= healthy else "watch" if x >= watch else "act"
    return "healthy" if x <= healthy else "watch" if x <= watch else "act"


# autopoiesis (merged from autopoiesis): a living system produces the parts that maintain it. Each of the library's
# own maintenance jobs, and the skill that does it - a present folder means the job is automated. Salvage was planned as
# nucleosynthesis and landed as skill-finder --salvage; scaffolding lives in skill-foundry (scaffold.py).
MAINTENANCE = {"health": "skill-health", "index": "skills-index", "routing": "route-audit", "graph": "skill-graph",
               "births": "lineage-ledger", "dedupe": "convergence-detector", "salvage": "skill-finder",
               "merge evidence": "wave-yield", "scaffolding": "skill-foundry"}


def autopoiesis(root: Path, jobs=None) -> dict:
    jobs = jobs or MAINTENANCE
    present = {j: s for j, s in jobs.items() if (Path(root) / s / "SKILL.md").exists()}
    missing = {j: s for j, s in jobs.items() if j not in present}
    return {"share": len(present) / len(jobs) if jobs else 0.0, "present": present, "missing": missing}


REAL_RUN = re.compile(r"first (?:real[- ]data |real |live )?run|real[- ]data run|real output|on real data|"
                      r"on the live library|ran on real", re.I)


def maturity(root: Path, only=None, mutation=None, ledger=None, today=None, young_days: int = 3,
             timeout: int = 90) -> list:
    """Maturity grades (merged from maturity-grade; seed: "experimental and some cutting edge" x "good to go on all
    projects"). Per skill, from evidence only:
      selftest     every shipped tool's --selftest passes (run from a neutral cwd, as skill-health does), PASS count
      mutation     kill rate from a CACHED mutation-audit result ({skill: rate} or a JSON file) - never run here
      routing      route-audit: does the skill's body pitch route back to it (top-1 / top-3 / missed / no pitch)
      real run     SKILL.md records a real-data run ("first real run", "real-data run", "on the live library"...)
      age          days since the lineage-ledger birth record
    EXPERIMENTAL = no selftest or a failing one; PROVEN = >= 6 checks, findable in top-3, a real run, mutation >= 80%
    if known, and not younger than young_days; CUTTING-EDGE = young, >= 6 checks, no real run yet; else TESTED."""
    import datetime as _dt
    import json as _json
    import subprocess
    from skill_health import _offers_selftest, _tools
    root = Path(root)
    today = today or _dt.date.today()
    if isinstance(mutation, (str, Path)):
        mutation = _json.loads(Path(mutation).read_text(encoding="utf-8"))
    mutation = mutation or {}
    ledger = Path(ledger) if ledger else SK / "lineage-ledger" / "LINEAGE.jsonl"
    born = {}
    if ledger.exists():
        for ln in ledger.read_text(encoding="utf-8").splitlines():
            try:
                r = _json.loads(ln)
                born.setdefault(r["skill"], _dt.date.fromisoformat(r["date"][:10]))
            except (ValueError, KeyError, TypeError):
                continue
    ra = route_audit(root)
    skills = sorted(d for d in root.iterdir() if d.is_dir() and (d / "SKILL.md").exists())
    if only:
        skills = [d for d in skills if d.name in only]
    neutral = tempfile.mkdtemp(prefix="maturity_")
    rows = []
    try:
        for d in skills:
            tools = [p for p in _tools(d) if _offers_selftest(p)]
            passes, fails, ok = 0, 0, bool(tools)
            for py in tools:
                try:
                    r = subprocess.run([sys.executable, "-B", str(py), "--selftest"], cwd=neutral, capture_output=True,
                                       text=True, timeout=timeout, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
                    passes += sum(ln.startswith("PASS") for ln in r.stdout.splitlines())
                    fails += sum(ln.startswith("FAIL") for ln in r.stdout.splitlines())
                    ok = ok and r.returncode == 0
                except subprocess.TimeoutExpired:
                    ok = False
            name = d.name
            route = ("no pitch" if name in ra["skipped_no_pitch"] else "missed" if name in ra["missed"]
                     else "top-3" if any(a == name for a, _ in ra["confusions"]) else "top-1")
            real = bool(REAL_RUN.search((d / "SKILL.md").read_text(encoding="utf-8", errors="replace")))
            age = max(0, (today - born[name]).days) if name in born else None
            mut = mutation.get(name)
            young = age is not None and age <= young_days
            ev = {"selftest": ("pass" if ok else "fail" if tools else "none"), "checks": passes, "fails": fails,
                  "mutation": mut, "routing": route, "real_run": real, "age_days": age}
            why = [f"selftest {ev['selftest']} ({passes} PASS)", f"routing {route}",
                   "real-data run recorded" if real else "no real-data run recorded",
                   f"born {age} day(s) ago" if age is not None else "no lineage record"]
            if mut is not None:
                why.append(f"mutation kill {mut:.0%}")
            if not ok:
                g = "EXPERIMENTAL"
            # PROVEN needs RECORDED evidence, not absence of it: a known mutation kill rate and a known lineage age.
            # A SKILL.md saying it ran on real data is the skill describing itself (peacock-tail's point), so it is
            # necessary but never sufficient (tightened 2026-10-16).
            elif (passes >= 6 and route in ("top-1", "top-3") and real and mut is not None and mut >= .8
                  and age is not None and not young):
                g = "PROVEN"
            elif young and passes >= 6 and not real and (mut is None or mut >= .6):
                g = "CUTTING-EDGE"
            else:
                g = "TESTED"
            rows.append({"skill": name, "grade": g, "evidence": ev, "why": "; ".join(why)})
    finally:
        shutil.rmtree(neutral, ignore_errors=True)
    return rows


def vitals(root: Path, prev=None, mutation=None, health: bool = True) -> list:
    root = Path(root)
    if not root.is_dir():
        raise FileNotFoundError(f"not a library root: {root}")
    signs = []

    def add(sign, value, verdict, note=""):
        signs.append({"sign": sign, "value": value, "verdict": verdict, "note": note})

    graph = roles(build(root))
    n = graph["nodes"]
    add("skills", n, "healthy" if n else "act")
    if health:
        h = check_library(root)
        share = h["tool_backed"] / h["skills"] if h["skills"] else 0
        add("tool-backed", f"{share:.0%}", grade(share, .6, .4), f"{h['tool_backed']}/{h['skills']}")
        bad = [r["skill"] for r in h["rows"] if r["status"] == "FAIL"]
        add("FAIL", h["fails"], "healthy" if not h["fails"] else "act", ", ".join(bad[:6]))
        add("WARN", h["warns"], grade(h["warns"] / max(n, 1), 0, .05, False))
    else:
        add("FAIL/WARN", "skipped", "watch", "--no-health")
    ra = route_audit(root)
    add("route top-1", f"{ra['top1']:.0%}" if ra["top1"] is not None else "n/a", grade(ra["top1"], .7, .5),
        f"{len(ra['confusions'])} confusions")
    add("route top-3", f"{ra['top3']:.0%}" if ra["top3"] is not None else "n/a", grade(ra["top3"], .9, .75),
        f"missed: {', '.join(ra['missed'][:5])}" if ra["missed"] else "")
    if prev:
        w = wave_yield(Path(prev), root)
        kshare = len(w["killed"]) / w["before"] if w["before"] else 0
        add("births/deaths", f"+{len(w['births'])} / -{len(w['deaths'])}",
            "healthy" if not w["killed"] else grade(kshare, 0, .05, False),
            f"{len(w['merges'])} merged, {len(w['killed'])} killed")
        # counterweight (merged from counterweight): every generate step owes a prune step. A wave that births
        # far more than it prunes is how the 10-14 nature waves piled up 15 duplicates before the 10-15 merge.
        cw = len(w["births"]) / max(1, len(w["deaths"]))
        add("counterweight", f"{cw:.1f} births/prune", grade(cw, 2, 4, False),
            "generate:prune ratio since the previous snapshot; above 4 = schedule a merge/prune pass")
    orph = [r["skill"] for r in graph["rows"] if "ORPHAN" in r["roles"]]
    add("orphans", len(orph), grade(len(orph) / max(n, 1), .03, .08, False), ", ".join(orph[:6]))
    dang = sum(map(len, graph["dangling"].values()))
    add("dangling refs", dang, grade(dang, 0, 5, False),
        "; ".join(f"{k}->{','.join(v)}" for k, v in sorted(graph["dangling"].items()))[:120])
    ap = autopoiesis(root)
    add("autopoiesis", f"{ap['share']:.0%}", grade(ap["share"], .8, .5),
        "missing: " + ", ".join(f"{j}={s}" for j, s in ap["missing"].items()) if ap["missing"] else "every job automated")
    if mutation:
        sys.path.insert(0, str(SK / "mutation-audit"))
        from mutation_audit import audit
        k = s = 0
        for name in mutation:
            for py in sorted((root / name).glob("*.py")):
                if "--selftest" in py.read_text(encoding="utf-8", errors="replace"):
                    r = audit(py)
                    k, s = k + r["killed"], s + r["survived"]
        rate = k / (k + s) if k + s else None
        add("mutation", f"{rate:.0%}" if rate is not None else "n/a", grade(rate, .8, .6), f"{k} killed, {s} survived")
    return signs


def overall(signs: list) -> str:
    v = {s["verdict"] for s in signs}
    return "act" if "act" in v else "watch" if "watch" in v else "healthy"


def _print(signs: list) -> None:
    for s in signs:
        print(f"{s['sign']:14s} {str(s['value']):>14s}  {s['verdict']:8s} {s['note']}")
    print(f"\noverall: {overall(signs)}")


def _selftest() -> bool:
    ok = {}
    tmp = Path(tempfile.mkdtemp(prefix="vitals_"))
    try:
        def mk(root, name, desc, body, tool=None):
            d = root / name
            d.mkdir(parents=True)
            (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {desc}\n---\n\n# {name}\n\n{body}\n",
                                        encoding="utf-8")
            if tool is not None:
                (d / "t.py").write_text(tool, encoding="utf-8")
        good = "import sys\ndef _selftest():\n    print('PASS ok')\n    return True\n" \
               "if __name__ == '__main__':\n    sys.exit(0 if _selftest() else 1)  # --selftest\n"
        live, old = tmp / "live", tmp / "old"
        mk(live, "series-trend", "Classify a time series as trending or mean reverting via an exponent.",
           "Tell whether a price series keeps trending or keeps reverting back toward its mean level.\n\n"
           "Pairs with alert-throttle.", good)
        mk(live, "alert-throttle", "Throttle alerts with a token bucket cooldown so a rate limit is respected.",
           "Stop a noisy notifier from flooding the channel by spacing messages with a cooldown budget.\n\n"
           "Pairs with series-trend and ghost-skill.", good)
        mk(old, "series-trend", "x", "x")
        mk(old, "vanished", "x", "x")
        signs = vitals(live, prev=old)
        S = {s["sign"]: s for s in signs}
        ok["skill count and full tool-backed share are healthy"] = (
            S["skills"]["value"] == 2 and S["tool-backed"]["verdict"] == "healthy")
        ok["clean selftests give FAIL 0 healthy"] = S["FAIL"]["value"] == 0 and S["FAIL"]["verdict"] == "healthy"
        ok["routing on a two-skill library is perfect (top-1 healthy)"] = S["route top-1"]["verdict"] == "healthy"
        ok["a killed skill vs --prev is flagged act"] = (
            S["births/deaths"]["value"] == "+1 / -1" and S["births/deaths"]["verdict"] == "act")
        ok["counterweight: one birth per prune reads healthy"] = (
            S["counterweight"]["value"] == "1.0 births/prune" and S["counterweight"]["verdict"] == "healthy")
        ok["the planted dangling ref is counted (watch)"] = (
            S["dangling refs"]["value"] == 1 and S["dangling refs"]["verdict"] == "watch")
        mk(live, "broken-tool", "Broken.", "A tool whose selftest fails on purpose to plant a failure here now.",
           good.replace("return True", "return False"))
        S2 = {s["sign"]: s for s in vitals(live)}
        ok["planted bad input: a failing selftest turns FAIL to act and overall to act"] = (
            S2["FAIL"]["value"] == 1 and S2["FAIL"]["verdict"] == "act" and overall(vitals(live, health=True)) == "act")
        ok["--no-health skips the slow check and says so"] = (
            {s["sign"]: s for s in vitals(live, health=False)}["FAIL/WARN"]["value"] == "skipped")
        ok["grade honours direction and bands"] = (grade(.95, .9, .75) == "healthy" and grade(.8, .9, .75) == "watch"
                                                   and grade(3, 0, 5, False) == "watch" and grade(9, 0, 5, False) == "act")
        ap = autopoiesis(live)
        S3 = {s["sign"]: s for s in vitals(live, health=False)}
        mk(live, "skill-health", "Check the library.", "Checks every skill in the library for problems at once.")
        ap2 = autopoiesis(live)
        ok["autopoiesis: share of maintenance jobs with a present skill folder, missing ones named"] = (
            ap["share"] == 0 and S3["autopoiesis"]["verdict"] == "act" and "health=skill-health" in S3["autopoiesis"]["note"]
            and ap2["share"] == 1 / len(MAINTENANCE) and "health" in ap2["present"] and "health" not in ap2["missing"])
        import datetime as _dt
        mlib, led = tmp / "mlib", tmp / "LINEAGE.jsonl"
        six = good.replace("    print('PASS ok')", "    for i in range(6):\n        print('PASS c%d' % i)")
        mk(mlib, "harbour-tides", "Forecast harbour tide heights from lunar phase and bay geometry.",
           "Sailors need to know when harbour water rises and falls from the moon phase and bay shape.\n\n"
           "First real-data run 2026-10-01 on the port tables.", six)
        mk(mlib, "alert-spacing", "Space noisy alert messages with a token bucket cooldown budget.",
           "Stop a notifier from flooding the channel by spacing alert messages with a cooldown budget.", six)
        mk(mlib, "colour-mixer", "Mix paint colours by pigment ratios for a target swatch.",
           "Painters want a pigment recipe that reproduces a target swatch colour from ratios of tubes.", good)
        mk(mlib, "broken-gauge", "Gauge rainfall from bucket weight readings.",
           "Weather watchers convert bucket weight readings into rainfall depth for each storm event.",
           good.replace("return True", "return False"))
        led.write_text('{"skill": "harbour-tides", "date": "2026-10-01"}\n{"skill": "alert-spacing", "date": "2026-10-14"}\n',
                       encoding="utf-8")
        today = _dt.date(2026, 10, 15)
        G = {r["skill"]: r for r in maturity(mlib, ledger=led, today=today, mutation={"harbour-tides": 0.9})}
        Gu = {r["skill"]: r for r in maturity(mlib, only={"harbour-tides"}, ledger=led, today=today)}
        ok["maturity: a self-described real run without a recorded mutation rate is not PROVEN"] = (
            Gu["harbour-tides"]["grade"] != "PROVEN")
        Gm = {r["skill"]: r for r in maturity(mlib, only={"harbour-tides"}, ledger=led, today=today,
                                              mutation={"harbour-tides": 0.4})}
        ok["maturity: PROVEN / CUTTING-EDGE / TESTED / EXPERIMENTAL from evidence; a low cached mutation rate demotes"] = (
            G["harbour-tides"]["grade"] == "PROVEN" and G["alert-spacing"]["grade"] == "CUTTING-EDGE"
            and G["colour-mixer"]["grade"] == "TESTED" and G["broken-gauge"]["grade"] == "EXPERIMENTAL"
            and Gm["harbour-tides"]["grade"] == "TESTED" and "mutation kill 40%" in Gm["harbour-tides"]["why"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    opts, rest, i = {}, [], 0
    while i < len(argv):
        if argv[i] in ("--prev", "--mutation", "--only", "--mutation-cache") and i + 1 < len(argv):
            opts[argv[i]] = argv[i + 1]
            i += 2
        else:
            rest.append(argv[i])
            i += 1
    if rest and rest[0] == "maturity":
        root = Path(rest[1]) if len(rest) > 1 else Path.home() / ".claude" / "skills"
        only = set(opts["--only"].split(",")) if "--only" in opts else None
        for r in maturity(root, only=only, mutation=opts.get("--mutation-cache")):
            print(f"{r['grade']:13s} {r['skill']:28s} {r['why']}")
        return 0
    root = Path(rest[0]) if rest and rest[0] != "live" else Path.home() / ".claude" / "skills"
    mut = [m for m in opts.get("--mutation", "").split(",") if m] or None
    signs = vitals(root, prev=opts.get("--prev"), mutation=mut, health="--no-health" not in rest)
    _print(signs)
    return 0 if overall(signs) != "act" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
