"""predict_run - write down what I expect BEFORE I run it, then let the run grade me (calibration + surprise-log).

    python predict_run.py predict --kind selftest --label "skill-health on 3 new skills" --expect pass --p 0.9
                                  [--secs 20] [--count 9] [--tag skill-health] [--id ID]      -> prints the id
    python predict_run.py run <id> [--timeout 600] [--count-regex '^PASS'] -- <cmd> [args...]
    python predict_run.py record <id> --outcome hit|miss [--secs S] [--count N] [--note TEXT]
    python predict_run.py score [--kind K]
    python predict_run.py surprises [--limit 20] [--to-rule]
    python predict_run.py --selftest
Every command takes --ledger PATH (default ~/.claude/predictions.jsonl). The ledger is append-only JSONL: one
"predict" row, then "outcome" rows; the newest outcome for an id wins.

kind: selftest | command | data | claim.  --expect pass|fail|<free text>. `run` marks a HIT when the exit code
matches pass (0) or fail (non-zero); free text counts as pass. p is my probability that the expectation comes true.
`run` never uses a shell: the command after `--` is executed as an argument list.
"""
from __future__ import annotations

import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from statistics import median

sys.dont_write_bytecode = True
KINDS = ("selftest", "command", "data", "claim")
BUCKETS = [(0.0, 0.2), (0.2, 0.4), (0.4, 0.6), (0.6, 0.8), (0.8, 1.0001)]


def default_ledger() -> Path:
    return Path.home() / ".claude" / "predictions.jsonl"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load(ledger: Path) -> tuple:
    """Return (predictions by id in order, bad line count). Each prediction carries its newest outcome (or None)."""
    preds, bad = {}, 0
    if not ledger.exists():
        return preds, 0
    with open(ledger, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            try:
                r = json.loads(line)
                if r["type"] == "predict":
                    preds[r["id"]] = dict(r, outcome=None)
                elif r["type"] == "outcome" and r["id"] in preds:
                    preds[r["id"]]["outcome"] = r
                else:
                    bad += 1
            except (ValueError, KeyError, TypeError):
                bad += 1
    return preds, bad


def _append(ledger: Path, row: dict) -> None:
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with open(ledger, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def predict(ledger: Path, kind: str, label: str, expect: str, p: float, secs=None, count=None, tag=None, pid=None) -> str:
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {KINDS}")
    if not (0.0 <= p <= 1.0):
        raise ValueError("p must be a probability in [0, 1]")
    if secs is not None and secs <= 0:
        raise ValueError("expected seconds must be > 0")
    preds, _ = load(ledger)
    pid = pid or f"{datetime.now():%m%d-%H%M%S}-{os.urandom(2).hex()}"
    if pid in preds:
        raise ValueError(f"id {pid} already in the ledger")
    _append(ledger, {"type": "predict", "id": pid, "ts": _now(), "kind": kind, "label": label, "expect": expect,
                     "p": p, "secs": secs, "count": count, "tag": tag or (label.split() or ["?"])[0].lower()})
    return pid


def _get(ledger: Path, pid: str) -> dict:
    preds, _ = load(ledger)
    if pid not in preds:
        raise KeyError(f"no prediction with id {pid}")
    return preds[pid]


def record(ledger: Path, pid: str, hit: bool, secs=None, count=None, note="", exit_code=None) -> dict:
    _get(ledger, pid)
    row = {"type": "outcome", "id": pid, "ts": _now(), "hit": bool(hit), "secs": secs, "count": count,
           "exit": exit_code, "note": note}
    _append(ledger, row)
    return row


def run(ledger: Path, pid: str, cmd: list, timeout: float = 600, count_regex=None) -> dict:
    pr = _get(ledger, pid)
    if not cmd:
        raise ValueError("nothing to run: give the command after --")
    t0 = time.perf_counter()
    try:
        cp = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=timeout, shell=False)
        code, out, note = cp.returncode, (cp.stdout or "") + (cp.stderr or ""), ""
    except subprocess.TimeoutExpired as e:
        code, out, note = None, str(e.stdout or ""), f"timeout after {timeout}s"
    except OSError as e:
        code, out, note = None, "", f"could not start: {e}"
    secs = round(time.perf_counter() - t0, 3)
    count = len(re.findall(count_regex, out, flags=re.M)) if count_regex else None
    want_fail = str(pr["expect"]).strip().lower() == "fail"
    hit = code is not None and ((code != 0) if want_fail else (code == 0))
    tail = " | ".join(out.strip().splitlines()[-2:])[:160]
    return record(ledger, pid, hit, secs=secs, count=count, exit_code=code, note=note or tail)


def _resolved(preds: dict, kind=None) -> list:
    return [r for r in preds.values() if r["outcome"] and (kind is None or r["kind"] == kind)]


def score(ledger: Path, kind=None) -> dict:
    preds, bad = load(ledger)
    out = {"bad_lines": bad, "open": sum(1 for r in preds.values() if not r["outcome"]), "kinds": {}}
    for k in sorted({r["kind"] for r in _resolved(preds, kind)}):
        rows = _resolved(preds, k)
        ys = [1.0 if r["outcome"]["hit"] else 0.0 for r in rows]
        brier = sum((r["p"] - y) ** 2 for r, y in zip(rows, ys)) / len(rows)
        table = []
        for lo, hi in BUCKETS:
            b = [(r["p"], y) for r, y in zip(rows, ys) if lo <= r["p"] < hi]
            if b:
                table.append({"bucket": f"{lo:.1f}-{min(hi, 1.0):.1f}", "n": len(b),
                              "mean_p": round(sum(p for p, _ in b) / len(b), 3), "hit_rate": round(sum(y for _, y in b) / len(b), 3)})
        rt = [math.log2(r["outcome"]["secs"] / r["secs"]) for r in rows
              if r.get("secs") and r["outcome"].get("secs") and r["outcome"]["secs"] > 0]
        ct = [(r["count"], r["outcome"]["count"]) for r in rows if r.get("count") is not None and r["outcome"].get("count") is not None]
        out["kinds"][k] = {"n": len(rows), "brier": round(brier, 4), "base_rate": round(sum(ys) / len(ys), 3),
                           "calibration": table,
                           "runtime_log2_bias": round(median(rt), 3) if rt else None, "runtime_n": len(rt),
                           "count_exact": round(sum(1 for e, a in ct if e == a) / len(ct), 3) if ct else None,
                           "count_median_abs_err": median(abs(e - a) for e, a in ct) if ct else None, "count_n": len(ct)}
    return out


def surprises(ledger: Path, limit: int = 20) -> list:
    preds, _ = load(ledger)
    rows = []
    for r in _resolved(preds):
        hit = r["outcome"]["hit"]
        if (r["p"] >= 0.8 and not hit) or (r["p"] <= 0.2 and hit):
            o = r["outcome"]
            facts = [f"exit {o['exit']}" if o.get("exit") is not None else "", f"{o['secs']}s" if o.get("secs") else "",
                     f"count {o['count']} (expected {r['count']})" if o.get("count") is not None and r.get("count") is not None else "",
                     o.get("note") or ""]
            rows.append({"id": r["id"], "ts": o["ts"], "kind": r["kind"], "tag": r["tag"],
                         "direction": "overconfident" if not hit else "underconfident",
                         "line": f"[{r['id']}] {r['kind']}/{r['tag']}: believed '{r['expect']}' for '{r['label']}' at p={r['p']}"
                                 f" / happened: {'MISS' if not hit else 'HIT'} ({', '.join(x for x in facts if x)})"})
    rows.sort(key=lambda x: (x["ts"], x["id"]), reverse=True)
    return rows[:limit]


def to_rule(rows: list) -> list:
    """Same kind of surprise 2+ times (kind, tag, direction) -> a scar-to-rule candidate text."""
    groups = {}
    for r in rows:
        groups.setdefault((r["kind"], r["tag"], r["direction"]), []).append(r)
    out = []
    for (k, tag, d), g in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        if len(g) >= 2:
            verb = "assumed it would go my way and it did not" if d == "overconfident" else "assumed it would fail and it worked"
            out.append(f"SCAR->RULE candidate ({len(g)}x {d}, kind={k}, tag={tag}): I {verb}. Proposed rule: for {tag} "
                       f"{k}s, run the cheapest check before stating the outcome; cap my stated confidence at the measured "
                       f"hit rate until 5 straight predictions land. Evidence: {', '.join(x['id'] for x in g)}. "
                       f"Hand to scar-to-rule.")
    return out


# ---------------------------------------------------------------- selftest
def _selftest() -> bool:
    tmp =Path(tempfile.mkdtemp(prefix="predict_run_"))
    L = tmp / "pred.jsonl"
    py = sys.executable
    ok = {}
    a = predict(L, "selftest", "toy passes", "pass", 0.9, secs=1, count=2, tag="toy")
    r = run(L, a, [py, "-B", "-c", "print('PASS a'); print('PASS b')"], timeout=30, count_regex=r"^PASS")
    ok["run records exit 0, a HIT and the PASS count"] = r["hit"] and r["exit"] == 0 and r["count"] == 2
    b = predict(L, "selftest", "toy passes", "pass", 0.95, tag="toy")
    r = run(L, b, [py, "-B", "-c", "import sys; print('FAIL x'); sys.exit(3)"], timeout=30)
    ok["non-zero exit against 'pass' is a MISS with exit 3"] = (not r["hit"]) and r["exit"] == 3
    c = predict(L, "command", "slow thing", "pass", 0.85, tag="slow")
    r = run(L, c, [py, "-B", "-c", "import time; time.sleep(5)"], timeout=0.5)
    ok["timeout kills the run and is a MISS, not a hang"] = (not r["hit"]) and "timeout" in r["note"] and r["secs"] < 4
    d = predict(L, "claim", "the file has a header", "true", 0.1, tag="hdr")
    record(L, d, hit=True, note="it did")
    ok["shell metacharacters stay literal (no shell)"] = run(L, predict(L, "command", "echo", "pass", 0.5),
                                                              [py, "-B", "-c", "import sys; print(sys.argv[1])", "x && echo PWNED"],
                                                              timeout=30, count_regex=r"^PWNED\s*$")["count"] == 0
    s = score(L)
    toy = s["kinds"]["selftest"]
    want = round(((0.9 - 1) ** 2 + (0.95 - 0) ** 2) / 2, 4)
    ok["Brier for selftest kind equals the hand value"] = toy["brier"] == want and toy["n"] == 2
    ok["count accuracy and runtime bias are computed"] = toy["count_exact"] == 1.0 and toy["runtime_n"] == 1
    sp = surprises(L)
    ids = [x["id"] for x in sp]
    ok["surprises = confident misses + confident hits only, newest first"] = (set(ids) == {b, c, d}) and \
        sp[0]["ts"] >= sp[-1]["ts"] and "believed" in sp[0]["line"] and "happened" in sp[0]["line"]
    ok["one surprise per tag gives no rule; a repeat gives a candidate"] = to_rule(sp) == []
    e = predict(L, "selftest", "toy passes again", "pass", 0.9, tag="toy")
    record(L, e, hit=False)
    rules = to_rule(surprises(L))
    ok["one surprise per tag gives no rule; a repeat gives a candidate"] &= len(rules) == 1 and "tag=toy" in rules[0]
    bad = []
    for args in (("selftest", "x", "pass", 1.5), ("guess", "x", "pass", 0.5)):
        try:
            predict(L, *args)
        except ValueError:
            bad.append(True)
    try:
        record(L, "nope", True)
    except KeyError:
        bad.append(True)
    with open(L, "a", encoding="utf-8") as f:
        f.write("{broken json\n")
    ok["planted bad inputs: p>1, unknown kind, unknown id rejected; broken ledger line skipped"] = \
        len(bad) == 3 and score(L)["bad_lines"] == 1
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    L.unlink()
    tmp.rmdir()
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    try:
        sys.stdout.reconfigure(errors="backslashreplace")
    except (AttributeError, ValueError):
        pass
    cmd = []
    if "--" in argv:
        i = argv.index("--")
        argv, cmd = argv[:i], argv[i + 1:]
    verb, rest = argv[0], argv[1:]

    def opt(name, default=None, cast=str):
        return cast(rest[rest.index(name) + 1]) if name in rest else default
    L = Path(opt("--ledger", str(default_ledger())))
    try:
        if verb == "predict":
            print(predict(L, opt("--kind"), opt("--label", ""), opt("--expect", "pass"), opt("--p", None, float),
                          secs=opt("--secs", None, float), count=opt("--count", None, int), tag=opt("--tag"), pid=opt("--id")))
        elif verb == "run":
            r = run(L, rest[0], cmd, timeout=opt("--timeout", 600, float), count_regex=opt("--count-regex"))
            print(json.dumps(r))
            return 0 if r["hit"] else 1
        elif verb == "record":
            o = opt("--outcome", "").lower()
            if o not in ("hit", "miss"):
                raise ValueError("--outcome must be hit or miss")
            print(json.dumps(record(L, rest[0], o == "hit", secs=opt("--secs", None, float),
                                    count=opt("--count", None, int), note=opt("--note", ""))))
        elif verb == "score":
            print(json.dumps(score(L, kind=opt("--kind")), indent=1))
        elif verb == "surprises":
            rows = surprises(L, limit=opt("--limit", 20, int))
            for r in rows:
                print(r["line"])
            if not rows:
                print("no confident misses yet (or nothing resolved)")
            if "--to-rule" in rest:
                for t in to_rule(surprises(L, limit=10 ** 6)) or ["no surprise kind has repeated 2+ times"]:
                    print(t)
        else:
            print(__doc__)
            return 2
    except (ValueError, KeyError, IndexError, TypeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
