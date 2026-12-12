"""cost_myth - test a claim about token cost with numbers, and save the answer so nobody has to ask again.

  listing  measures the claim "installed skills cost no tokens": every session start carries a skill_listing
           attachment (content + skillCount). Prints, per skill count seen, the listing size in ~tokens (chars/4)
           and how many sessions started with it, then the cost per extra skill (least-squares slope) and what
           N more or fewer skills would cost every session start. Verdict TRUE/FALSE with the numbers.
  record   any before/after claim: --before X --after Y --expect lower|higher|same [--tol 0.05] -> TRUE/FALSE
  list     the saved answers (claims.jsonl beside this script)

    python cost_myth.py listing [--days 14] [--project SUBSTR] [--delta 52] [--save]
    python cost_myth.py record "CLAIM" --before X --after Y --expect lower [--unit tokens] [--how "command"]
    python cost_myth.py list
    python cost_myth.py --selftest
Stdlib only. Reads transcripts; writes only claims.jsonl (and only with --save or record).
"""
from __future__ import annotations

import json
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path

PROJECTS = Path.home() / ".claude" / "projects"
CLAIMS = Path(__file__).resolve().parent / "claims.jsonl"


def listings(root: Path, days: float, project: str = "") -> list:
    """(session, skillCount, content chars, day) for each session's first (isInitial) skill listing."""
    cutoff, out = time.time() - days * 86400, []
    for f in root.glob("*/*.jsonl"):
        if f.stat().st_mtime < cutoff or (project and project.lower() not in str(f).lower()):
            continue
        for line in f.open(encoding="utf-8", errors="replace"):
            if '"skill_listing"' not in line:
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            a = d.get("attachment") or {}
            if a.get("type") == "skill_listing" and a.get("isInitial", True):
                out.append((f.stem[:8], int(a.get("skillCount") or 0), len(a.get("content") or ""),
                            str(d.get("timestamp", ""))[:10]))
                break
    return out


def slope(pts: list) -> float:
    """Least-squares tokens per skill; 0 when every point has the same skill count."""
    n = len(pts)
    mx, my = sum(x for x, _ in pts) / n, sum(y for _, y in pts) / n
    sxx = sum((x - mx) ** 2 for x, _ in pts)
    return sum((x - mx) * (y - my) for x, y in pts) / sxx if sxx else 0.0


def caps(pts: list) -> list:
    """Listing sizes that 3+ different skill counts land on within 0.5%: a budget, not a cost per skill."""
    out = []
    for _, t in sorted(pts, key=lambda p: p[1]):
        if any(abs(t - c) <= c * 0.005 for c in out):
            continue
        if len({k for k, u in pts if abs(u - t) <= t * 0.005}) >= 3:
            out.append(t)
    return out


def judge_listing(rows: list, delta: int) -> dict:
    by = defaultdict(list)
    for r in rows:
        by[r[1]].append(r[2] // 4)
    allpts = [(r[1], r[2] // 4) for r in rows]
    cs = caps(allpts)
    pts = [p for p in allpts if not any(abs(p[1] - c) <= c * 0.005 for c in cs)] or allpts
    many = len({k for k, _ in pts}) > 1
    s = slope(pts) if many else (sum(t for _, t in pts) / max(1, sum(k for k, _ in pts)))
    mean = sum(t for _, t in allpts) / len(allpts) if allpts else 0
    return {"claim": "installed skills cost no tokens", "verdict": "FALSE" if mean > 0 else "TRUE",
            "sessions": len(rows), "mean_listing_tokens": round(mean), "tokens_per_skill": round(s, 1),
            "caps": cs, "capped_sessions": len(allpts) - len(pts) if pts is not allpts else 0,
            "delta_skills": delta, "delta_tokens_per_session": round(s * delta),
            "by_count": {k: (len(v), round(sum(v) / len(v))) for k, v in sorted(by.items())},
            "slope_kind": "fit across skill counts" if many else "mean / count (one count seen)"}


def judge_record(before: float, after: float, expect: str, tol: float) -> str:
    rel = (after - before) / before if before else (0.0 if after == before else float("inf"))
    hit = {"lower": rel < -tol, "higher": rel > tol, "same": abs(rel) <= tol}[expect]
    return "TRUE" if hit else "FALSE"


def save(row: dict, path: Path = CLAIMS) -> None:
    row = {"when": time.strftime("%Y-%m-%d %H:%M"), **row}
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")


def _selftest() -> bool:
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "projects"
        (root / "p").mkdir(parents=True)
        for i, (k, chars) in enumerate([(700, 28000), (700, 28000), (800, 32000)]):
            att = {"type": "skill_listing", "isInitial": True, "skillCount": k, "content": "x" * chars}
            later = {"type": "skill_listing", "isInitial": False, "skillCount": 1, "content": "y" * 40}
            (root / "p" / f"s{i}.jsonl").write_text(json.dumps({"attachment": att}) + "\n" +
                                                    json.dumps({"attachment": later}) + "\n", encoding="utf-8")
        rows = listings(root, 30)
        ok["one initial listing per session"] = len(rows) == 3 and all(r[2] >= 28000 for r in rows)
        r = judge_listing(rows, 52)
        ok["cost per skill from the fit (10 tok)"] = r["tokens_per_skill"] == 10.0
        ok["52 skills -> 520 tokens a session"] = r["delta_tokens_per_session"] == 520
        ok["'no tokens' claim FALSE"] = r["verdict"] == "FALSE"
        capped = rows + [("c", k, 30000, "") for k in (900, 950, 1000)]
        rc = judge_listing(capped, 52)
        ok["cap found, slope from uncapped points"] = rc["caps"] == [7500] and rc["tokens_per_skill"] == 10.0
        ok["one count seen -> mean / count"] = judge_listing(rows[:2], 10)["tokens_per_skill"] == 10.0
        ok["record lower TRUE"] = judge_record(100, 60, "lower", 0.05) == "TRUE"
        ok["record lower FALSE when it rose"] = judge_record(100, 120, "lower", 0.05) == "FALSE"
        ok["record same within tolerance"] = judge_record(100, 103, "same", 0.05) == "TRUE"
        p = Path(td) / "c.jsonl"
        save({"claim": "x", "verdict": "TRUE"}, p)
        ok["answer saved"] = json.loads(p.read_text(encoding="utf-8"))["verdict"] == "TRUE"
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if not argv or "--selftest" in argv:
        return 0 if _selftest() else 1
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    if argv[0] == "listing":
        rows = listings(PROJECTS, float(opt("--days", 14)), opt("--project", ""))
        if not rows:
            print("no skill_listing attachments in that window")
            return 1
        r = judge_listing(rows, int(opt("--delta", 52)))
        r["how"] = "cost_myth.py listing (skill_listing attachments, chars/4)"
        print(f"{r['verdict']}: \"{r['claim']}\" - {r['sessions']} session starts, listing ~{r['mean_listing_tokens']} "
              f"tokens each")
        for k, (n, t) in r["by_count"].items():
            print(f"    {k:>5} skills  ~{t:>6} tokens  ({n} sessions)")
        print(f"    ~{r['tokens_per_skill']} tokens per skill ({r['slope_kind']}); {r['delta_skills']} skills = "
              f"~{r['delta_tokens_per_session']} tokens at every session start (below a cap)")
        for c in r["caps"]:
            ks = sorted({k for _, k, ch, *_ in rows if abs(ch // 4 - c) <= c * 0.005})
            print(f"    CAP ~{c} tokens: {len(ks)} skill counts ({ks[0]}..{ks[-1]}) all land here")
        if r["caps"]:
            print("    at a cap more skills add no tokens; they push descriptions out of the listing (a findability"
                  " cost). Which cap applies is set by Claude Code, not by the skill count.")
        if "--save" in argv:
            save(r)
            print("saved to", CLAIMS)
        return 0
    if argv[0] == "record":
        before, after = float(opt("--before", "nan")), float(opt("--after", "nan"))
        expect = opt("--expect", "lower")
        if expect not in ("lower", "higher", "same") or before != before or after != after:
            print("need --before X --after Y --expect lower|higher|same")
            return 2
        v = judge_record(before, after, expect, float(opt("--tol", 0.05)))
        row = {"claim": argv[1], "verdict": v, "before": before, "after": after, "expect": expect,
               "unit": opt("--unit", "tokens"), "how": opt("--how", "")}
        save(row)
        print(f"{v}: {argv[1]}  ({before:g} -> {after:g} {row['unit']}, expected {expect})")
        return 0
    if argv[0] == "list":
        for line in CLAIMS.open(encoding="utf-8") if CLAIMS.exists() else []:
            r = json.loads(line)
            print(f"{r['when']}  {r['verdict']:<5} {r['claim']}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
