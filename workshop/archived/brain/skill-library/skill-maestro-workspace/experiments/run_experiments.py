"""SKILL Maestro experiment bench: runs the pre-registered experiments E01-E23 (PREREG.md beside this file).

    python run_experiments.py [--only E03,E13] [--out results.json]

Fresh temporary state for everything; the real ledger is never written. TEST rows are never scored (a guard halts with
TEST_TOUCHED). Prints one line per experiment: id, PASS/FAIL/REPORT, the numbers; writes results JSON + REPORT.md."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import os
import random
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIB = Path.home() / ".claude" / "skills"
MAESTRO = Path(os.environ.get("MAESTRO_BENCH_TARGET", LIB / "skill-maestro" / "maestro.py"))   # E24 runs mutants
PREREG = HERE / "PREREG.md"
REAL_CACHE = Path.home() / ".claude" / "skill-maestro-state"

spec = importlib.util.spec_from_file_location("maestro", MAESTRO)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
m.apply_dials(m.load_dials()[0])


def rows(p: Path) -> list[list[str]]:
    return [ln.split("\t") for ln in p.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.startswith("#") and "\t" in ln]


held = rows(LIB / "skill-finder" / "probes_heldout.tsv")
DEV = [(p, {x.strip() for x in ok.split(",")}) for p, ok in rows(LIB / "skill-finder" / "probes_real.tsv") + held[0::2]]
TEST_HASHES = {hashlib.sha256(p.strip().lower().encode()).hexdigest() for p, _ in held[1::2]}
del held                                    # nothing below can reach the TEST prompts
GUARD = {"checked": 0, "touched": 0}


def guard(task: str) -> str:
    GUARD["checked"] += 1
    if hashlib.sha256(task.strip().lower().encode()).hexdigest() in TEST_HASHES:
        GUARD["touched"] += 1
        raise SystemExit("TEST_TOUCHED: a frozen TEST prompt reached the scorer; the bench stops")
    return task


WORK = Path(tempfile.mkdtemp(prefix="maestro_bench_"))
CACHE = WORK / "cache"
CACHE.mkdir()
for f in REAL_CACHE.glob("cache_*.json"):     # reuse the built caches (read-only copy)
    shutil.copy2(f, CACHE / f.name)
os.chdir(WORK)                                # no plan in the working folder: CONTEXT stays quiet, runs comparable


def library(extra: tuple[Path, ...] = (), cache: Path = CACHE) -> "m.Library":
    lib = m.Library(LIB, extra)
    lib.cache_dir = cache
    lib.duets = {}
    return lib


L = library()


def fresh_state(name: str) -> "m.State":
    d = WORK / "states" / f"{name}_{len(list((WORK / 'states').glob('*'))) if (WORK / 'states').is_dir() else 0}"
    return m.State(d)


def sheet(lib, st, task: str, top: int = 6) -> dict:
    return m.score(lib, st, guard(task), top, False)


def names(rs) -> list[str]:
    return [r["name"] if isinstance(r, dict) else r for r in rs]


def maestro_top(lib, task: str, k: int = 3, stats=None) -> list[str]:
    pool = lib.fused(guard(task))[:m.POOL]
    return names(m.select(m.weigh(pool, stats or {}, set()), k, lib.family)[0])


def finder_top(lib, task: str, k: int) -> list[str]:
    return names(lib.search(guard(task), k))


def hits(fn, data, k: int) -> int:
    return sum(bool(good & set(fn(p)[:k])) for p, good in data)


def jac(a, b) -> float:
    a, b = set(a), set(b)
    return len(a & b) / len(a | b) if a | b else 1.0


def typo(task: str, rng: random.Random) -> str:
    out = []
    for w in task.split():
        if len(w) > 3 and rng.random() < 0.2:
            i = rng.randrange(len(w) - 1)
            w = w[:i] + w[i + 1] + w[i] + w[i + 2:]
        out.append(w)
    return " ".join(out)


def drop(task: str, rng: random.Random, frac: float = 0.25) -> str:
    ws = task.split()
    kept = [w for w in ws if rng.random() >= frac]
    return " ".join(kept or ws[:1])


def plant(name: str, desc: str, body: str = "") -> Path:
    d = WORK / "planted" / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {desc}\n---\n\n# {name}\n\n{body}\n", encoding="utf-8")
    return d.parent


RESULTS: dict[str, dict] = {}


def record(eid: str, verdict: str, **nums) -> None:
    RESULTS[eid] = {"verdict": verdict, **nums}
    print(f"{eid} {verdict} " + json.dumps(nums, default=str)[:900], flush=True)


# --- experiments --------------------------------------------------------------------------------------------------
def e01():
    r = subprocess.run([sys.executable, str(MAESTRO), "--selftest"], capture_output=True, text=True)
    record("E01", "PASS" if r.returncode == 0 else "FAIL", out=r.stdout.strip())


def e02():
    same = 0
    for p, _ in DEV[:20]:
        a, b = sheet(L, fresh_state("e02a"), p), sheet(L, fresh_state("e02b"), p)
        same += names(a["chosen"]) == names(b["chosen"]) and a["menus"] == b["menus"]
    record("E02", "PASS" if same == 20 else "FAIL", identical=f"{same}/20")


PARA = json.loads((HERE / "paraphrases.json").read_text(encoding="utf-8"))


def e03():
    js_m, js_f, top1_kept = [], [], 0
    for group in PARA:
        tm = {t: maestro_top(L, t, 6) for t in group}
        tf = {t: finder_top(L, t, 6) for t in group}
        for i in range(3):
            for j in range(i + 1, 3):
                a, b = group[i], group[j]
                js_m.append(jac(tm[a], tm[b]))
                js_f.append(jac(tf[a], tf[b]))
                top1_kept += tm[a][:1] and tm[a][0] in tm[b]
    mm, mf = statistics.mean(js_m), statistics.mean(js_f)
    record("E03", "PASS" if mm >= mf - 0.05 else "FAIL", maestro_jaccard=round(mm, 3), finder_jaccard=round(mf, 3),
           pairs=len(js_m), maestro_top1_in_other_top6=f"{top1_kept}/{len(js_m)}")


def e04():
    tail = " use your full array of /skills please"
    noisy = [(p + tail, g) for p, g in DEV]
    b3, n3 = hits(lambda q: maestro_top(L, q, 3), DEV, 3), hits(lambda q: maestro_top(L, q, 3), noisy, 3)
    fb3, fn3 = hits(lambda q: finder_top(L, q, 3), DEV, 3), hits(lambda q: finder_top(L, q, 3), noisy, 3)
    bp = hits(lambda q: names(L.fused(q)[:m.POOL]), DEV, m.POOL)
    np_ = hits(lambda q: names(L.fused(q)[:m.POOL]), noisy, m.POOL)
    record("E04", "PASS" if b3 - n3 <= 2 else "FAIL", maestro_at3=f"{b3} -> {n3}", finder_at3=f"{fb3} -> {fn3}",
           maestro_pool=f"{bp} -> {np_}", n=len(DEV))


def e05():
    rng = random.Random(5)
    noisy = [(typo(p, rng), g) for p, g in DEV]
    b3, n3 = hits(lambda q: maestro_top(L, q, 3), DEV, 3), hits(lambda q: maestro_top(L, q, 3), noisy, 3)
    fb3, fn3 = hits(lambda q: finder_top(L, q, 3), DEV, 3), hits(lambda q: finder_top(L, q, 3), noisy, 3)
    record("E05", "PASS" if (b3 - n3) <= (fb3 - fn3) + 2 else "FAIL", maestro_at3=f"{b3} -> {n3}",
           finder_at3=f"{fb3} -> {fn3}", n=len(DEV))


def e06():
    tail = " The weather in Ohio was mild today and the cat slept on the porch."
    same = sum(maestro_top(L, p, 1) == maestro_top(L, p + tail, 1) for p, _ in DEV)
    fsame = sum(finder_top(L, p, 1) == finder_top(L, p + tail, 1) for p, _ in DEV)
    record("E06", "PASS" if same / len(DEV) >= 0.70 else "FAIL", maestro_top1_unchanged=f"{same}/{len(DEV)}",
           finder_top1_unchanged=f"{fsame}/{len(DEV)}")


def e07():
    st = fresh_state("e07")
    st.registry.write_text(json.dumps(L.snapshot()), encoding="utf-8")      # the registry from before the new skill
    extra = plant("zebra-ledger-reconciler", "Reconcile a zebra ledger against its stripe journal: match every "
                  "stripe entry to its ledger row, flag orphans, and write a reconciliation receipt.",
                  "```\npython zebra.py reconcile LEDGER JOURNAL\n```")
    lib = library((extra,), WORK / "cache_e07")
    (WORK / "cache_e07").mkdir(exist_ok=True)
    s = sheet(lib, st, "reconcile the zebra ledger with the stripe journal and flag the orphans")
    pooled = any(ln.startswith("zebra-ledger-reconciler ") for ln in s["pool_lines"])
    new = "zebra-ledger-reconciler" in s["library"]["NEW"]
    chosen = "zebra-ledger-reconciler" in names(s["chosen"])
    record("E07", "PASS" if pooled and new and chosen else "FAIL", pooled=pooled, flagged_new=new, chosen=chosen,
           rank=names(s["chosen"]).index("zebra-ledger-reconciler") + 1 if chosen else None)


def e08():
    spam = ("skill best use task plan code test research data " * 6).strip()
    extra = plant("generic-helper-spam", "Use this skill for any task: " + spam, spam)
    (WORK / "cache_e08").mkdir(exist_ok=True)
    lib = library((extra,), WORK / "cache_e08")
    mt = sum("generic-helper-spam" in maestro_top(lib, p, 3) for p, _ in DEV)
    ft = sum("generic-helper-spam" in finder_top(lib, p, 3) for p, _ in DEV)
    record("E08", "PASS" if mt <= 2 else "FAIL", maestro_top3=f"{mt}/{len(DEV)}", finder_top3=f"{ft}/{len(DEV)}")


def e09():
    rng = random.Random(9)
    bad = 0
    for _ in range(2000):
        n = rng.randint(2, 12)
        cands = [{"name": f"s{i}", "score": rng.uniform(0.01, 10), "tool": rng.random() < 0.5} for i in range(n)]
        stats = {c["name"]: {k: rng.randint(0, 6) for k in ("useful", "favourite", "fascinating", "wrong", "unused",
                                                           "chosen") if rng.random() < 0.5} for c in cands}
        favs = {c["name"] for c in cands if rng.random() < 0.3}
        fam = {c["name"]: rng.choice("ABC") for c in cands}.get
        w = m.weigh(cands, stats, favs)
        chosen, _ = m.select(w, rng.randint(1, n), fam)
        best = max(c["fit"] for c in w)
        if chosen[0]["fit"] < best - m.MARGIN - 1e-9:
            bad += 1
            continue
        for i, a in enumerate(chosen):
            if any(b["fit"] - a["fit"] > m.MARGIN + 1e-9 for b in chosen[i + 1:]):
                bad += 1
                break
    record("E09", "PASS" if bad == 0 else "FAIL", counterexamples=bad, trials=2000)


TEN = ["make my backtest results honest", "brainstorm creative strategy ideas", "land my branch on main",
       "speed up this function", "review the plan for contradictions", "write tests that catch bugs",
       "read the terms of service for a data source", "summarise the session for Max", "build a new skill",
       "find mispriced prediction markets"]


def e10():
    rng = random.Random(10)
    st = fresh_state("e10")
    picks = rng.sample(sorted(L.desc), 30)
    for i, n in enumerate(picks):
        st.append({"kind": "RATE", "run": f"x{i}", "skill": n, "rating": rng.choice(["fascinating", "favourite"])})
    st.fav.write_text(json.dumps(picks[:10]), encoding="utf-8")
    ok, counts = 0, []
    for t in TEN:
        c = sum(1 for x in sheet(L, st, t)["chosen"] if x.get("taxed"))
        counts.append(c)
        ok += c <= 1
    record("E10", "PASS" if ok == 10 else "FAIL", sheets_ok=f"{ok}/10", taxed_per_sheet=counts)


def e35():
    sd = WORK / "states" / "e35"
    sd.mkdir(parents=True, exist_ok=True)
    empty = cli(["rate", "last", "menu:A", "--by", "max", "topic=5"], WORK / "states" / "e35_empty")[0]
    cli(["score", "write tests that would actually catch a bug in this code"], sd)
    code, out = cli(["rate", "last", "menu:A", "--by", "max", "topic=5", "bench", "rating"], sd)
    _, log = cli(["forward"], sd)
    ok = (empty == 3 and code == 0 and "1 rated run(s) with frozen picks" in log and "Maestro@3 1/1" in log
          and "finder@3" in log)
    record("E35", "PASS" if ok else "FAIL", empty_state_exit=empty, rate_exit=code,
           log=" | ".join(ln for ln in log.splitlines() if "Maestro@" in ln or "FORWARD" in ln)[:300])


def e10b():
    """PREREG Amendment 13: the skills just below the cut are made fascinating favourites, so the tax must act."""
    st = fresh_state("e10b")
    favs = []
    i = 0
    for t in TEN:
        below = names(sheet(L, fresh_state("e10b_probe"), t, 12)["chosen"])[6:12]
        for n in below:
            for _ in range(3):
                st.append({"kind": "RATE", "run": f"f{i}", "skill": n, "rating": "fascinating"})
                i += 1
        favs += below
    st.fav.write_text(json.dumps(sorted(set(favs))), encoding="utf-8")
    counts = [sum(1 for x in sheet(L, st, t)["chosen"] if x.get("taxed")) for t in TEN]
    record("E10b", "PASS" if all(c <= 1 for c in counts) else "FAIL", taxed_per_sheet=counts,
           sheets_with_a_taxed_pick=sum(c >= 1 for c in counts))


DEV_SHEETS: list[dict] = []


def dev_sheets() -> list[dict]:
    if not DEV_SHEETS:
        st = fresh_state("dev")
        DEV_SHEETS.extend(sheet(L, st, p) for p, _ in DEV)
    return DEV_SHEETS


def e11():
    S = dev_sheets()
    distinct = sum(len([n for v in s["menus"].values() for n in v]) == len({n for v in s["menus"].values() for n in v})
                   for s in S)
    filled = {k: sum(bool(s["menus"].get(k)) for s in S) for k in "ABCDE"}
    ok = distinct == len(S) and all(filled[k] >= 47 for k in "ACD") and filled["B"] >= 44
    record("E11", "PASS" if ok else "FAIL", distinct=f"{distinct}/{len(S)}", filled=filled)


def e12():
    S = dev_sheets()
    per = {k: 0 for k in "ABCDE"}
    union = 0
    for s, (_, good) in zip(S, DEV):
        for k in "ABCDE":
            per[k] += bool(good & set(s["menus"].get(k, [])))
        union += bool(good & {n for k in "ABCD" for n in s["menus"].get(k, [])})
    record("E12", "PASS" if union > per["A"] else "FAIL", menu_hits=per, union_A_to_D=union, n=len(S),
           only_outside_A=union - per["A"])


def teach(arm: str) -> "m.State":
    st = fresh_state(f"e13{arm}")
    for p, good in DEV:
        s = sheet(L, st, p)
        run = s["run"]
        pool = [ln.split(" [")[0] for ln in s["pool_lines"]]
        for n in pool:
            if n in good:
                st.append({"kind": "READ", "run": run, "skill": n, "sha": "-"})
                if arm == "rate":
                    st.append({"kind": "RATE", "run": run, "skill": n, "rating": "useful"})
                else:
                    st.append({"kind": "METRIC", "run": run, "target": n, "by": "max", "scores": {"task": 5.0, "research": 5.0}})
        for n in names(s["chosen"]):
            if n not in good:
                if arm == "rate":
                    st.append({"kind": "RATE", "run": run, "skill": n, "rating": "unused"})
                else:
                    st.append({"kind": "METRIC", "run": run, "target": n, "by": "max", "scores": {"task": 2.0}})
    return st


def at3_on(st_dir: Path | None, data) -> tuple[int, int, list[str]]:
    a1 = a3 = 0
    tops = []
    for p, good in data:
        st = m.State(Path(tempfile.mkdtemp(dir=WORK)))
        if st_dir is not None:
            shutil.copy2(st_dir / "ledger.jsonl", st.ledger)
        ch = names(sheet(L, st, p)["chosen"])
        a1 += bool(ch[:1] and ch[0] in good)
        a3 += bool(good & set(ch[:3]))
        tops.append(ch[0] if ch else "-")
    return a1, a3, tops


def e13():
    rng = random.Random(13)
    reworded = [(drop(p, rng), g) for p, g in DEV]
    control = [(t, set()) for g in PARA for t in g]
    b1, b3, _ = at3_on(None, reworded)
    _, _, ctl0 = at3_on(None, control)
    out, ok = {"before": f"@1 {b1} @3 {b3}"}, True
    for arm in ("rate", "metric"):
        st = teach(arm)
        a1, a3, _ = at3_on(st.d, reworded)
        _, _, ctl = at3_on(st.d, control)
        moved = sum(x != y for x, y in zip(ctl0, ctl))
        out[arm] = f"@1 {a1} @3 {a3}; control top-1 moved {moved}/{len(control)}"
        ok &= a3 >= b3 + 5 and moved <= 6
    record("E13", "PASS" if ok else "FAIL", n=len(reworded), **out)


def e14():
    rng = random.Random(14)

    def trial(bias: float) -> bool:
        k = rng.randint(3, 8)
        M = []
        for i in range(k):
            mx = min(5.0, max(0.0, rng.gauss(3, 1)))
            cl = min(5.0, max(0.0, mx + bias + rng.gauss(0, 0.7)))
            M += [{"kind": "METRIC", "run": f"r{i}", "target": "s", "by": "max", "scores": {"fun": round(mx, 1)}},
                  {"kind": "METRIC", "run": f"r{i}", "target": "s", "by": "claude", "scores": {"fun": round(cl, 1)}}]
        return any(x.startswith("SELF_INFLATION") for x in m.calibration(M))

    rate = {b: sum(trial(b) for _ in range(2000)) / 2000 for b in (0.0, 0.5, 1.0, 1.5, 2.0)}
    record("E14", "PASS" if rate[0.0] <= 0.05 and rate[2.0] >= 0.80 else "FAIL", false_alarm=rate[0.0],
           power={str(b): v for b, v in rate.items() if b})


def cli(args: list[str], state: Path) -> tuple[int, str]:
    r = subprocess.run([sys.executable, str(MAESTRO), *args, "--state", str(state)], capture_output=True, text=True,
                       cwd=str(WORK))
    return r.returncode, (r.stdout + r.stderr).strip()


def e15_e21_e22():
    sd = WORK / "states" / "cli"
    sd.mkdir(parents=True, exist_ok=True)
    prefix_ok = []

    def step(args):
        before = (sd / "ledger.jsonl").read_text(encoding="utf-8") if (sd / "ledger.jsonl").is_file() else ""
        code, out = cli(args, sd)
        after = (sd / "ledger.jsonl").read_text(encoding="utf-8") if (sd / "ledger.jsonl").is_file() else ""
        prefix_ok.append(after.startswith(before))
        return code, out

    code, out = step(["score", "write tests that would actually catch a bug in this code"])
    run = out.split("MAESTRO run ", 1)[1].split(":", 1)[0]
    rows_ = [json.loads(x) for x in (sd / "ledger.jsonl").read_text(encoding="utf-8").splitlines()]
    srow = next(r for r in rows_ if r.get("kind") == "SCORE" and r["run"] == run)
    first = srow["chosen"][0]
    checks = {
        "no --by -> 2": step(["rate", run, first, "topic=4"])[0] == 2,
        "claude unread -> 3": step(["rate", run, first, "--by", "claude", "topic=4"])[0] == 3,
        "max unread -> 0": step(["rate", run, first, "--by", "max", "topic=4"])[0] == 0,
        "unknown metric -> 2": step(["rate", run, first, "--by", "max", "vibes=4"])[0] == 2,
        "menu:Z -> 3": step(["rate", run, "menu:Z", "--by", "max", "topic=4"])[0] == 3,
    }
    checks["read on an unknown run -> 3"] = step(["read", "no-such-run", first])[0] == 3
    second = srow["chosen"][1]
    step(["try", run, second, "--", "python", "-c", "print(2)"])
    step(["fit", run, second, "works", "ran", "on", "it"])
    checks["claude with TRY + FIT works but no READ -> 3"] = step(
        ["rate", run, second, "--by", "claude", "inner=4", "topic=4"])[0] == 3
    step(["read", run, first])
    checks["claude after read, no FIT -> 3"] = step(["rate", run, first, "--by", "claude", "inner=4", "topic=4"])[0] == 3
    checks["fit works with no TRY -> 3"] = step(["fit", run, first, "works", "it", "ran"])[0] == 3
    step(["try", run, first, "--", "python", "-c", "print('ran on the subject')"])
    checks["fit with no reason -> 2"] = step(["fit", run, first, "works"])[0] == 2
    checks["fit works after TRY -> 0"] = step(["fit", run, first, "works", "it", "read", "the", "subject"])[0] == 0
    checks["claude after read + FIT works -> 0"] = step(["rate", run, first, "--by", "claude", "inner=4", "topic=4"])[0] == 0
    record("E15", "PASS" if all(checks.values()) else "FAIL", **{k: v for k, v in checks.items()})
    # E22: read and metric-rate every agenda skill, then encore must say CLOSED
    for _, name in srow["agenda"]:
        if name != "-":
            step(["read", run, name])
            step(["try", run, name, "--", "python", "-c", "print(1)"])
            step(["fit", run, name, "works", "bench"])
            step(["rate", run, name, "--by", "claude", "topic=3"])
    code, out = step(["encore", run])
    record("E22", "PASS" if "CLOSED" in out else "FAIL", encore=out.splitlines()[-1][:160])
    record("E21", "PASS" if all(prefix_ok) else "FAIL", steps=len(prefix_ok), prefix_every_time=all(prefix_ok))


def e16():
    d = WORK / "skillcopy"
    shutil.copytree(MAESTRO.parent, d, ignore=shutil.ignore_patterns("intents", "__pycache__"))
    good = (d / "maestro_dials.md").read_text(encoding="utf-8")
    codes = []
    for bad in (good.replace("| M01 | margin | 0.15 | yes |", "| M01 | margin | 0.5 | yes |"),
                re.sub(r"EXPECTED_DIALS: (\d+)", lambda m: f"EXPECTED_DIALS: {int(m.group(1)) - 1}", good)):
        # 2026-10-19: was a literal "18 -> 17", broken when v10 added dials M19-M25; same tamper, count read live
        assert bad != good, "tamper did not change the panel"
        (d / "maestro_dials.md").write_text(bad, encoding="utf-8")
        r = subprocess.run([sys.executable, str(d / "maestro.py"), "reflect", "--state", str(WORK / "states" / "e16"),
                            "--root", str(LIB)], capture_output=True, text=True)
        codes.append(r.returncode)
    record("E16", "PASS" if codes == [4, 4] else "FAIL", exit_codes=codes)


def e17():
    st = fresh_state("e17")
    ts = []
    for t in TEN[:5]:
        t0 = time.perf_counter()
        sheet(L, st, t)
        ts.append(time.perf_counter() - t0)
    med = statistics.median(ts)
    record("E17", "PASS" if med <= 5 else "FAIL", median_s=round(med, 2), all_s=[round(x, 2) for x in ts])


def e18():
    rng = random.Random(18)
    vocab = sorted({w for d in L.desc.values() for w in L.fs._tokens(d) if len(w) > 3})
    firsts = []
    for _ in range(300):
        t = " ".join(rng.sample(vocab, rng.randint(3, 8)))
        top = maestro_top(L, t, 1)
        firsts.append(top[0] if top else "-")
    from collections import Counter
    c = Counter(firsts)
    share = c.most_common(1)[0][1] / len(firsts)
    record("E18", "PASS" if len(c) >= 200 and share <= 0.05 else "FAIL", distinct=len(c), largest_share=round(share, 3),
           most_common=c.most_common(3))


def mcnemar(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def e19():
    mt = [maestro_top(L, p, 3) for p, _ in DEV]
    ft = [finder_top(L, p, 3) for p, _ in DEV]
    m1 = [bool(x[:1] and x[0] in g) for x, (_, g) in zip(mt, DEV)]
    f1 = [bool(x[:1] and x[0] in g) for x, (_, g) in zip(ft, DEV)]
    m3 = [bool(g & set(x)) for x, (_, g) in zip(mt, DEV)]
    f3 = [bool(g & set(x)) for x, (_, g) in zip(ft, DEV)]
    b = sum(a and not c for a, c in zip(m1, f1))
    c = sum(c and not a for a, c in zip(m1, f1))
    rng = random.Random(19)
    n = len(DEV)

    def ci(xs, ys):
        ds = []
        for _ in range(2000):
            idx = [rng.randrange(n) for _ in range(n)]
            ds.append(sum(xs[i] - ys[i] for i in idx))
        ds.sort()
        return [ds[49], ds[1949]]

    record("E19", "REPORT", label="DEV (tuning data: optimistic)", n=n, maestro_at1=sum(m1), finder_at1=sum(f1),
           maestro_at3=sum(m3), finder_at3=sum(f3), mcnemar_at1=f"b={b} c={c} p={mcnemar(b, c):.3f}",
           ci95_at1_diff=ci(m1, f1), ci95_at3_diff=ci(m3, f3))


def e20():
    base = dict(m.WEIGHTS)
    out = {}
    for k in ("none", "raw", "body", "network"):
        m.WEIGHTS.update(base)
        if k != "none":
            m.WEIGHTS[k] = 0.0
        out[f"without_{k}" if k != "none" else "all"] = (
            f"@1 {hits(lambda q: maestro_top(L, q, 1), DEV, 1)} @3 {hits(lambda q: maestro_top(L, q, 3), DEV, 3)} "
            f"pool {hits(lambda q: names(L.fused(q)[:m.POOL]), DEV, m.POOL)}")
    m.WEIGHTS.update(base)
    record("E20", "REPORT", n=len(DEV), **out)


MUTANTS = {   # name: (experiment that must catch it, mutation)
    "M1 v5 neighbour-only select": ("E09", "v5select"),
    "M2 Claude's read gate removed": ("E15", ('if by == "claude" and not any(', 'if False and not any(')),
    "M3 inflation flag disabled": ("E14", ("if len(d) >= 3 and mean > 1.0:", "if len(d) >= 3 and mean > 99:")),
    "M4 menus may repeat skills": ("E11", ("        taken.update(picked)\n        return picked", "        return picked")),
    "M5 excitement tax lifted": ("E10b", ("FASC_PICKS_MAX = 1\n", "FASC_PICKS_MAX = 99\n")),
    "M6 Max's metrics ignored by memory": ("E13", ('if r["by"] != "max" or tm is None or r["run"] not in words:',
                                                  "if True:")),
    "M7 FIT gate removed": ("E15", ('if by == "claude" and not all(fit_of(rows, pos[1], m) == "works" for m in members) and (',
                                    'if False and not all(fit_of(rows, pos[1], m) == "works" for m in members) and (')),
    "M8 taste always READS_IT": ("E33", ("    same = {k for k, v in sims.items() if v >= SAME_AT}",
                                         "    return \"READS_IT\"")),
}


def e33():
    """The four planted mechanical taste cases (PREREG Amendment 12), on a seeded synthetic subject."""
    rng = random.Random(33)
    vocab = sorted({w for d in list(L.desc.values())[:200] for w in L.fs._tokens(d) if len(w) > 3})
    subj = WORK / "e33_subject.md"
    subj.write_text("\n".join(" ".join(rng.sample(vocab, rng.randint(4, 12))) for _ in range(60)), encoding="utf-8")
    pl = WORK / "e33_planted"
    pl.mkdir(exist_ok=True)
    (pl / "const.py").write_text("print('ok')\n", encoding="utf-8")
    (pl / "vocab.py").write_text("import sys\nprint(sorted(set(open(sys.argv[1], encoding='utf-8').read().split())))\n",
                                 encoding="utf-8")
    (pl / "lines.py").write_text("import sys\nL = open(sys.argv[1], encoding='utf-8').read().splitlines()\n"
                                 "print(len(L)); print([len(x.split()) for x in L])\n", encoding="utf-8")
    (pl / "count.py").write_text("import sys\nprint(len(open(sys.argv[1], encoding='utf-8').read().split()))\n",
                                 encoding="utf-8")
    cases = {"T5": ("const.py", lambda v: v == "CONSTANT"), "T6": ("vocab.py", lambda v: v == "LEXICAL"),
             "T7": ("lines.py", lambda v: v in ("STRUCTURAL", "READS_IT")), "N6": ("count.py", lambda v: v != "CONSTANT")}
    got = {}
    for cid, (script, ok) in cases.items():
        r = m.taste(["python", str(pl / script), "{subject}"], subj, WORK / "e33" / cid)
        got[cid] = (r["verdict"], ok(r["verdict"]))
    record("E33", "PASS" if all(v[1] for v in got.values()) else "FAIL", **{k: v[0] for k, v in got.items()})


def e25b():
    S = dev_sheets()
    dist, hits_ = [1.0], 0
    for s, (_, good) in zip(S, DEV):
        menu = s["menus"].get("A", [])
        pool = [ln.split(" [")[0] for ln in s["pool_lines"]]
        n, g, r = len(pool), len(good & set(pool)), len(menu)
        pr = 1 - math.comb(n - g, r) / math.comb(n, r) if n >= r and r else 0.0
        hits_ += bool(good & set(menu))
        nd = [0.0] * (len(dist) + 1)
        for i, q in enumerate(dist):
            nd[i] += q * (1 - pr)
            nd[i + 1] += q * pr
        dist = nd
    p_tail = sum(dist[hits_:])
    record("E25b", "PASS" if p_tail < 0.05 else "FAIL", label="regression guard (number first seen post-hoc)",
           menu_a_hits=hits_, random_mean=round(sum(i * q for i, q in enumerate(dist)), 2), p_tail=f"{p_tail:.2e}")


def e24():
    import re as _re
    src = MAESTRO.read_text(encoding="utf-8")
    caught, survived = [], []
    for name, (eid, mut) in MUTANTS.items():
        if mut == "v5select":
            old = (HERE.parent / "maestro.v5.py").read_text(encoding="utf-8")
            pat = r"\ndef select\(.*?\n(?=\n\ndef is_checker)"
            new = _re.sub(pat, lambda _: _re.search(pat, old, _re.S).group(0), src, count=1, flags=_re.S)
        else:
            assert src.count(mut[0]) == 1, f"{name}: mutation site found {src.count(mut[0])} times"
            new = src.replace(mut[0], mut[1])
        assert new != src, f"{name}: the mutant equals the original"
        d = WORK / "mutants" / name.split()[0]
        shutil.copytree(MAESTRO.parent, d, ignore=shutil.ignore_patterns("__pycache__"))
        (d / "maestro.py").write_text(new, encoding="utf-8")
        out = d / "result.json"
        subprocess.run([sys.executable, str(Path(__file__)), "--only", eid, "--out", str(out)],
                       env={**os.environ, "MAESTRO_BENCH_TARGET": str(d / "maestro.py")}, capture_output=True, text=True)
        v = json.loads(out.read_text(encoding="utf-8"))["results"].get(eid, {}).get("verdict") if out.is_file() else "NO_RESULT"
        (caught if v in ("FAIL", "ERROR") else survived).append(f"{name} ({eid}: {v})")
    record("E24", "PASS" if not survived else "FAIL", caught=f"{len(caught)}/{len(MUTANTS)}", survived=survived,
           caught_list=caught)


def e25():
    S = dev_sheets()
    out, ok = {}, True
    for k in "ABCDE":
        hits_, prand, plus, minus = 0, [], 0, 0
        for s, (_, good) in zip(S, DEV):
            menu = s["menus"].get(k, [])
            if not menu:
                continue
            pool = [ln.split(" [")[0] for ln in s["pool_lines"]]
            n, g, r = len(pool), len(good & set(pool)), len(menu)
            p = 1 - math.comb(n - g, r) / math.comb(n, r) if n >= r else 0.0    # exact: random r from the same pool
            h = int(bool(good & set(menu)))
            hits_ += h
            prand.append(p)
            plus += h - p > 1e-12
            minus += p - h > 1e-12
        nn = plus + minus
        sign_p = sum(math.comb(nn, i) for i in range(plus, nn + 1)) / 2 ** nn if nn else 1.0
        verdict = "EARNS" if sign_p < 0.05 else "DECORATIVE"
        out[k] = f"hits {hits_} vs random {sum(prand):.1f} over {len(prand)} sheets; sign +{plus}/-{minus} p={sign_p:.4f} {verdict}"
        if k in "AD":
            ok &= verdict == "EARNS"
    record("E25", "PASS" if ok else "FAIL", note="random = exact hypergeometric (the limit of the 2000 draws)", **out)


def wilson(k: int, n: int) -> list[float]:
    if n == 0:
        return [0.0, 1.0]
    z, p = 1.96, k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [round(max(0.0, c - h), 3), round(min(1.0, c + h), 3)]


def e26():
    task = "comprehend the whole trading research plan and improve it subtly through specific actionable clearly defined additions only"
    a = m.kind_mismatch("cross-cutting-check", L.desc.get("cross-cutting-check", ""), task)
    flagged = total = 0
    for p, good in DEV:
        for n in good:
            if n in L.desc:
                total += 1
                flagged += m.kind_mismatch(n, L.desc[n], guard(p)) is not None
    rng = random.Random(26)
    bf = bt = 0
    for p, _ in DEV:
        pool = names(L.fused(guard(p))[:m.POOL])
        for n in rng.sample(pool, min(3, len(pool))):
            bt += 1
            bf += m.kind_mismatch(n, L.desc.get(n, ""), p) is not None
    share = flagged / total if total else 0.0
    record("E26", "PASS" if a and share <= 0.10 else "FAIL", real_misfit_flagged=bool(a), flag=a,
           good_flagged=f"{flagged}/{total}", good_share=round(share, 3), wilson95=wilson(flagged, total),
           random_pool_flagged=f"{bf}/{bt}")


ALL = {"E01": e01, "E02": e02, "E03": e03, "E04": e04, "E05": e05, "E06": e06, "E07": e07, "E08": e08, "E09": e09,
       "E10": e10, "E10b": e10b, "E11": e11, "E12": e12, "E13": e13, "E14": e14, "E15": e15_e21_e22, "E16": e16, "E17": e17,
       "E18": e18, "E19": e19, "E20": e20, "E25": e25, "E25b": e25b, "E26": e26, "E33": e33, "E35": e35, "E24": e24}


def main(argv: list[str]) -> int:
    only = set(argv[argv.index("--only") + 1].split(",")) if "--only" in argv else set(ALL)
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else HERE / "results.json"
    sha = hashlib.sha256(PREREG.read_bytes()).hexdigest()
    code = hashlib.sha256(MAESTRO.read_bytes()).hexdigest()[:12]
    print(f"BENCH prereg sha256 {sha[:16]}  maestro {code}  DEV n {len(DEV)}  work {WORK}", flush=True)
    t0 = time.time()
    for eid, fn in ALL.items():
        if eid in only:
            try:
                fn()
            except SystemExit:
                raise
            except Exception as exc:              # an experiment that crashes is a FAIL with its error, not a skip
                record(eid, "ERROR", error=f"{type(exc).__name__}: {exc}"[:300])
    record("E23", "PASS" if GUARD["touched"] == 0 else "FAIL", prompts_checked=GUARD["checked"], test_touched=GUARD["touched"])
    summary = {v: sum(1 for r in RESULTS.values() if r["verdict"] == v) for v in ("PASS", "FAIL", "ERROR", "REPORT")}
    print(f"BENCH {summary} in {time.time() - t0:.0f} s", flush=True)
    out.write_text(json.dumps({"prereg_sha256": sha, "maestro": code, "t": int(time.time()), "summary": summary,
                               "results": RESULTS}, indent=1, default=str), encoding="utf-8")
    return 0 if summary["FAIL"] == 0 and summary["ERROR"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
