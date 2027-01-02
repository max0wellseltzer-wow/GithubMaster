"""The brace book: no brace or plugin counts as working until a preregistered head-to-head says so.

Built on autotrade.2's method (src/autotrade/core/chain.py, gate.py, strategies/book.py): write the claim down before
testing it, count every try, let code judge, and give the dead a grave with a lesson and a reason to reopen. One
append-only, hash-linked file, records/book.chain.jsonl (committed, so its git history is the outside witness),
holds five kinds of entry:

  claim    the preregistration: what is tested (treat arm) against what (control arm), on which metric, which way is
           better, the bar the gain must clear, runs per arm, metrics that must not get worse, and what would kill it
  trial    one run of a head-to-head (a row of bench/brace's results.jsonl), with the file's sha256 and Deck's commit
  verdict  what the gate decided, with every check's evidence. Only `judge` writes one
  death    a claim buried: cause, lesson, what would reopen it
  revival  a buried claim reopened, with the reason

Status is worked out from the records, never typed in: untested (no trial), testing (trials, no verdict yet),
surviving (newest verdict PASS; the number of tries is always shown), unproven (newest verdict FAIL or INCONCLUSIVE),
dead (a death newer than any revival). What a session says about a brace is never an input.

The gate (`judge`): the claim came before its first trial; every arm has its preregistered runs; the treat arm's
hooks ran; the gain on the metric has a bootstrap 95% interval wholly past the bar (PASS), wholly short of it (FAIL),
or neither (INCONCLUSIVE); a gain past the bar must also be BETTER by the rank test and against the A/A floor
(deck/tri.py: three ways; a split is INCONCLUSIVE with the reason); every quality test and guard metric is not reliably
worse; a metric with no spread in either arm says CEILING (the task cannot show a difference). Every claim but a null
names at least one quality test, and a quality test at its ceiling in every run leaves the verdict INCONCLUSIVE:
quality that was never at risk was not measured. Every row that measured the claim's metric must also carry every
quality test's value. A null claim (control against control, `null: true`) calibrates the
runner: `nulls` counts how often a null passed and the 95% upper bound on that false-pass rate.
"""
import hashlib
import json
import os
import random
import re
import subprocess
from datetime import datetime, timezone

ZERO = "0" * 64
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
CAUSES = {
    "NO_EFFECT": "the gain's interval sits wholly short of the bar",
    "HARM": "a guard metric got reliably worse",
    "CEILING": "the task never showed a difference; the claim needs a task that can",
    "NEVER_FIRED": "the brace or plugin did not run in its own arm",
    "SELECTION": "it was the best of many tries; it did not hold on a fresh run",
    "OTHER": "something else; the lesson says what",
}
RESAMPLES, SEED = 10000, 20261207


def path() -> str:
    return os.environ.get("DECK_BOOK") or os.path.join(ROOT, "records", "book.chain.jsonl")


# ---------------- the chain (autotrade.2 core/chain.py, same format) ----------------

def _hash(n: int, at: str, prev: str, data) -> str:
    body = json.dumps({"n": n, "at": at, "prev": prev, "data": data}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def verify(p: str = "") -> tuple:
    """(ok, count, head, reason): every line parses, is numbered in order, links to the one before, matches its hash."""
    p = p or path()
    if not os.path.isfile(p):
        return True, 0, ZERO, ""
    prev, n = ZERO, 0
    with open(p, encoding="utf-8", newline="") as fh:
        for raw in fh:
            if not raw.endswith("\n"):
                return False, n, prev, f"line {n}: torn (no line ending)"
            try:
                rec = json.loads(raw)
                want = _hash(rec["n"], rec["at"], rec["prev"], rec["data"])
            except (ValueError, KeyError, TypeError):
                return False, n, prev, f"line {n}: not a chain record"
            if rec["n"] != n:
                return False, n, prev, f"line {n}: numbered {rec['n']}"
            if rec["prev"] != prev:
                return False, n, prev, f"line {n}: does not link to the line before"
            if rec.get("hash") != want:
                return False, n, prev, f"line {n}: content does not match its hash"
            prev, n = want, n + 1
    return True, n, prev, ""


def _append(items: list, p: str = "") -> list:
    """The only way in. Refuses on a broken chain, so a break is never buried under new lines. p: another chain in
    this format (deck/remember/proof.py keeps the memory's in DECK_HOME)."""
    p = p or path()
    ok, count, prev, why = verify(p)
    if not ok:
        raise ValueError(f"{os.path.basename(p)} is broken, nothing written: {why}")
    at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    recs = []
    for n, data in enumerate(items, count):
        rec = {"n": n, "at": at, "prev": prev, "data": data}
        rec["hash"] = prev = _hash(n, at, prev, data)
        recs.append(rec)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "a", encoding="utf-8", newline="\n") as fh:
        fh.write("".join(json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n" for r in recs))
    return recs


def rows() -> list:
    ok, _, _, why = verify()
    if not ok:
        raise ValueError(f"{os.path.basename(path())} is broken: {why}")
    if not os.path.isfile(path()):
        return []
    with open(path(), encoding="utf-8") as fh:
        recs = [json.loads(x) for x in fh if x.strip()]
    return [{**r["data"], "_n": r["n"], "_at": r["at"]} for r in recs]


# ---------------- writing ----------------

def claim(id: str, what: str, treat: str, control: str, metric: str, better: str, n: int, falsifier: str, by: str,
          bar: float = 0.0, guards: list | None = None, fires: str = "", null: bool = False, source: str = "",
          quality: list | None = None) -> dict:
    """The preregistration. Written once; a claim id is never reused."""
    if not SLUG.match(id or ""):
        raise ValueError("id: lowercase words joined by '-'")
    if any(r.get("kind") == "claim" and r.get("id") == id for r in rows()):
        raise ValueError(f"claim {id} exists: preregistrations are never rewritten; use a new id")
    if better not in ("lower", "higher"):
        raise ValueError("better: lower or higher")
    if int(n) < 2:
        raise ValueError("n: at least 2 runs per arm (an interval needs spread)")
    for name, val in (("what", what), ("treat", treat), ("control", control), ("metric", metric),
                      ("falsifier", falsifier), ("by", by)):
        if not str(val or "").strip():
            raise ValueError(f"{name}: required")
    if not null and not quality:
        raise ValueError("quality: at least one quality test (e.g. score:higher); a brace that saves turns by doing "
                         "worse work is no gain (the user, 2026-12-08: do not forget about quality tests)")
    if null and treat != control:
        raise ValueError("a null claim runs the same arm twice: treat == control")
    if not null and treat == control:
        raise ValueError("treat == control is a null claim: pass null=True")
    data = {"kind": "claim", "id": id, "what": what, "treat": treat, "control": control, "metric": metric,
            "better": better, "bar": float(bar), "n": int(n), "guards": list(guards or []), "quality": list(quality or []), "fires": fires,
            "null": bool(null), "falsifier": falsifier, "source": source, "by": by, "code": code_version()}
    return _append([data])[0]


def code_version() -> str:
    try:
        r = subprocess.run(["git", "-C", ROOT, "rev-parse", "--short=12", "HEAD"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=10)
        dirty = subprocess.run(["git", "-C", ROOT, "status", "--porcelain", "--untracked-files=no"],
                               capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=10).stdout.strip()
        return r.stdout.strip() + ("+dirty" if dirty else "") if r.returncode == 0 else "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def _claim(id: str) -> dict:
    c = next((r for r in rows() if r.get("kind") == "claim" and r.get("id") == id), None)
    if not c:
        raise ValueError(f"no claim {id}: preregister it first (deck book claim)")
    return c


def ingest(id: str, results: str, arms: dict, by: str) -> list:
    """Every row of a results.jsonl becomes a trial of claim ID, crashes and all: every try counts. arms maps the
    file's arm names to 'treat' / 'control' (a null claim may map two names to both). The same file is never
    counted twice for one claim."""
    _claim(id)
    with open(results, "rb") as fh:
        raw = fh.read()
    sha = hashlib.sha256(raw).hexdigest()
    if any(r.get("kind") == "trial" and r.get("claim") == id and r.get("sha256") == sha for r in rows()):
        raise ValueError(f"{results} is already counted for {id}")
    out, code = [], code_version()
    for i, line in enumerate(raw.decode("utf-8", "replace").splitlines()):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:
            row = {"unparsable": line[:200]}
        role = arms.get(str(row.get("arm") or ""), "")
        out.append({"kind": "trial", "claim": id, "role": role, "row": row, "line": i, "file": os.path.basename(results),
                    "sha256": sha, "code": code, "by": by})
    if not any(t["role"] for t in out):
        raise ValueError(f"no row of {results} has an arm in {sorted(arms)}")
    return _append(out)


def bury(id: str, cause: str, lesson: str, reopen_if: str, by: str) -> dict:
    _claim(id)
    if cause not in CAUSES:
        raise ValueError(f"cause: one of {', '.join(CAUSES)}")
    if not lesson.strip() or not reopen_if.strip():
        raise ValueError("a grave needs a lesson and what would reopen it")
    return _append([{"kind": "death", "claim": id, "cause": cause, "lesson": lesson, "reopen_if": reopen_if,
                     "by": by}])[0]


def revive(id: str, reason: str, by: str) -> dict:
    _claim(id)
    if not reason.strip():
        raise ValueError("a revival needs a reason (new evidence)")
    return _append([{"kind": "revival", "claim": id, "reason": reason, "by": by}])[0]


# ---------------- the gate ----------------

def _vals(trials: list, role: str, metric: str) -> list:
    out = []
    for t in trials:
        if t["role"] != role:
            continue
        v = (t.get("row") or {}).get(metric)
        if isinstance(v, bool):
            v = float(v)
        if isinstance(v, (int, float)):
            out.append(float(v))
    return out


def _mean(xs: list) -> float:
    return sum(xs) / len(xs)


def gain_interval(treat: list, control: list, better: str) -> tuple:
    """(gain, low, high): the treat arm's gain over control on the metric, signed so that positive is better, with a
    percentile bootstrap 95% interval (RESAMPLES resamples, fixed SEED, so a verdict reproduces)."""
    sign = -1.0 if better == "lower" else 1.0
    g = sign * (_mean(treat) - _mean(control))
    rnd = random.Random(SEED)
    boots = sorted(sign * (_mean([rnd.choice(treat) for _ in treat]) - _mean([rnd.choice(control) for _ in control]))
                   for _ in range(RESAMPLES))
    return g, boots[int(0.025 * RESAMPLES)], boots[int(0.975 * RESAMPLES) - 1]


def _three(valid: list, c: dict) -> dict:
    """deck/tri.py on the claim's trials: the mean, the rank and the A/A floor (control plus any 'twin' runs: the
    control arm again under another name, mapped at ingest with --arm NAME=twin). A mean that clears the bar while
    the rank or the floor calls it noise is not a pass: a few runs, or two identical arms' drift, carry it."""
    from deck import tri
    rows = [{"arm": t["role"], c["metric"]: (t.get("row") or {}).get(c["metric"])} for t in valid
            if t["role"] in ("treat", "control", "twin")]
    return tri.three(rows, "treat", "control", c["metric"], c["better"], null="twin", n=RESAMPLES // 2)


def judge(id: str, by: str, write: bool = True) -> dict:
    """Run every check on claim ID's trials. The verdict (PASS / FAIL / INCONCLUSIVE) and each check's evidence go on
    the chain; a check that cannot be made counts against the claim."""
    c = _claim(id)
    allrows = rows()
    trials = [r for r in allrows if r.get("kind") == "trial" and r.get("claim") == id]
    checks = []

    def check(name, passed, evidence, fail_as="FAIL"):
        checks.append({"check": name, "passed": bool(passed), "evidence": evidence, "fails_as": fail_as})

    first = min((t["_n"] for t in trials), default=None)
    check("preregistered first", first is not None and c["_n"] < first,
          f"claim at line {c['_n']}, first trial at line {first}" if first is not None else "no trials", "INCONCLUSIVE")
    valid = [t for t in trials if t["role"] and not (t["role"] == "treat" and not c["null"]
                                                         and (t.get("row") or {}).get("hooks_ran") is False)]
    lost = len([t for t in trials if t["role"]]) - len(valid)
    tv, cv = _vals(valid, "treat", c["metric"]), _vals(valid, "control", c["metric"])
    check("runs per arm", len(tv) >= c["n"] and len(cv) >= c["n"],
          f"treat {len(tv)}, control {len(cv)} of {c['n']} preregistered; {lost} treat run(s) left out because its "
          f"hooks did not run; {len(trials)} tries in all", "INCONCLUSIVE")
    if c.get("fires") and not c["null"]:
        names = [x for x in c["fires"].split("|") if x]  # "gauge|editfix": either one firing counts
        fired = sum(1 for t in valid if t["role"] == "treat" and any(x in json.dumps((t.get("row") or {}).get(
            "braces") or (t.get("row") or {}).get("fired") or "") for x in names))
        check("treat arm fired", fired > 0, f"{c['fires']} fired in {fired} treat run(s)", "INCONCLUSIVE")
    stats = {}
    if len(tv) >= 2 and len(cv) >= 2:
        if len(set(tv)) == 1 and len(set(cv)) == 1 and tv[0] == cv[0]:
            check("metric can move", False, f"CEILING: every run scored {tv[0]} on {c['metric']}", "INCONCLUSIVE")
        else:
            g, lo, hi = gain_interval(tv, cv, c["better"])
            stats = {"gain": round(g, 4), "low": round(lo, 4), "high": round(hi, 4), "treat_mean": round(_mean(tv), 4),
                     "control_mean": round(_mean(cv), 4), "n_treat": len(tv), "n_control": len(cv)}
            where = (f"gain {g:+.3g} on {c['metric']} ({c['better']} is better), 95% interval [{lo:+.3g}, {hi:+.3g}], "
                     f"bar {c['bar']:+.3g}")
            three = _three(valid, c)  # every verdict records the three calls; only a pass must have all three
            stats["three"] = {w: three["ways"][w]["call"] for w in ("mean", "rank", "null")}
            stats["three_why"] = three["why"]
            if lo > c["bar"]:
                check("gain clears the bar", True, where)
                check("three ways agree", three["verdict"] == "BETTER",
                      f"mean {stats['three']['mean']}, rank {stats['three']['rank']}, A/A floor {stats['three']['null']}"
                      f" ({three['ways']['null']['source']}): {three['why']}", "INCONCLUSIVE")
            elif hi <= c["bar"]:
                check("gain clears the bar", False, where + ": wholly short", "FAIL")
            else:
                check("gain clears the bar", False, where + ": the interval straddles the bar", "INCONCLUSIVE")
    measured = [r for r in valid if isinstance(r["row"].get(c["metric"]), (int, float))]
    for q in c.get("quality") or []:  # every row that measured the saving must measure quality too
        qn = str(q).partition(":")[0]
        have = sum(isinstance(r["row"].get(qn), (int, float)) for r in measured)
        if have < len(measured):
            check(f"quality {qn} coverage", False, f"{qn} measured on {have} of the {len(measured)} rows that measured "
                  f"{c['metric']}; quality must be measured wherever the saving is", "INCONCLUSIVE")
    for gname in [*(c.get("quality") or []), *(c.get("guards") or [])]:
        name, _, way = str(gname).partition(":")
        way = way or "higher"
        gt, gc = _vals(valid, "treat", name), _vals(valid, "control", name)
        if len(gt) < 2 or len(gc) < 2:
            check(f"guard {name}", False, f"not enough rows with {name}", "INCONCLUSIVE")
            continue
        if gname in (c.get("quality") or []) and len(set(gt + gc)) == 1:
            # every run of both arms scored the same: the test cannot see a drop, so quality is not measured
            check(f"quality {name}", False, f"CEILING: every run of both arms scored {gt[0]} on {name}; this task "
                  "cannot show whether quality held, so a harder quality test is needed", "INCONCLUSIVE")
            continue
        g, lo, hi = gain_interval(gt, gc, way)
        check(f"guard {name}", hi >= 0, f"{name} ({way} is better): {g:+.3g}, 95% interval [{lo:+.3g}, {hi:+.3g}]"
              + ("" if hi >= 0 else ": reliably worse"), "FAIL")
    failed = {x["fails_as"] for x in checks if not x["passed"]}
    verdict = "FAIL" if "FAIL" in failed else "INCONCLUSIVE" if failed else "PASS"
    out = {"kind": "verdict", "claim": id, "verdict": verdict, "checks": checks, "stats": stats,
           "tries": len(trials), "by": by, "code": code_version()}
    if write:
        _append([out])
    return out


# ---------------- reading ----------------

def status() -> dict:
    """{claim id: {claim, status, tries, verdict, grave}}."""
    out = {}
    for r in rows():
        k = r.get("kind")
        if k == "claim":
            out[r["id"]] = {"claim": r, "status": "untested", "tries": 0, "verdict": None, "grave": None}
        elif k in ("trial", "verdict", "death", "revival") and r.get("claim") in out:
            e = out[r["claim"]]
            if k == "trial":
                e["tries"] += 1
                if e["status"] == "untested":
                    e["status"] = "testing"
            elif k == "verdict":
                e["verdict"] = r
                e["status"] = "surviving" if r["verdict"] == "PASS" else "unproven"
            elif k == "death":
                e["status"], e["grave"] = "dead", r
            else:
                e["status"] = "testing" if e["tries"] else "untested"
                e["grave"] = None
    return out


def false_pass_bound(k: int, n: int, conf: float = 0.95) -> float:
    """One-sided upper bound on a rate seen k times in n (exact binomial, Clopper-Pearson), by bisection."""
    if n <= 0:
        return 1.0
    if k >= n:
        return 1.0
    from math import comb

    def cdf(p):
        return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))
    lo, hi = k / n, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if cdf(mid) > 1 - conf:
            lo = mid
        else:
            hi = mid
    return hi


def nulls() -> dict:
    """How often a null claim (control against control) passed the gate: the runner's false-pass rate."""
    judged = [e for e in status().values() if e["claim"]["null"] and e["verdict"]]
    k = sum(1 for e in judged if e["verdict"]["verdict"] == "PASS")
    return {"null_claims": len(judged), "passed": k, "bound95": round(false_pass_bound(k, len(judged)), 4)}


def lines() -> str:
    st = status()
    if not st:
        return f"the book is empty ({path()}): deck book claim ... preregisters the first test"
    out = []
    for cid, e in st.items():
        c, v = e["claim"], e["verdict"]
        tail = ""
        if v:
            s = v.get("stats") or {}
            tail = f" | {v['verdict']}" + (f" gain {s['gain']:+.3g} [{s['low']:+.3g}, {s['high']:+.3g}]" if s else "")
            if s.get("three"):
                tail += " | three ways: " + ", ".join(f"{k} {x}" for k, x in s["three"].items())
        if e["grave"]:
            tail += f" | buried: {e['grave']['cause']}"
        out.append(f"{e['status']:10} {cid}: {c['what']} | {c['treat']} vs {c['control']} on {c['metric']} "
                   f"({c['better']} better, n {c['n']}) | {e['tries']} tries{tail}")
    nl = nulls()
    if nl["null_claims"]:
        out.append(f"nulls: {nl['passed']} of {nl['null_claims']} passed; false-pass rate <= {nl['bound95']} (95%)")
    else:
        out.append("nulls: none judged yet, so the runner's false-pass rate is unknown")
    return "\n".join(out)
