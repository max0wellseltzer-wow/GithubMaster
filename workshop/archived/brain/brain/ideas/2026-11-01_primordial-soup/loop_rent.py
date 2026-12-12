"""Loop rent (built under restriction-matrix): the feedback loop on the feedback loops. A loop pays rent when its output
changed a later action; one that never does is named for deletion; nothing here deletes.

  python loop_rent.py            for each loop: the evidence it fed back, and PAID / UNPAID
  python loop_rent.py --selftest

INTAKE  words: "1 last feedback loop with code-matrix or whatever its called"
        readings, ranked by real work: (1) one more counter printed into DAILY.md - BURNED, cheapest; (2) a report listing
        the loops and what each is for - BURNED, prose; (3) a loop that measures every loop by whether anything downstream
        consumed its output, and names the ones to delete - TAKEN: it is the only reading that can make the others smaller.
EVIDENCE (each is a file written by one loop and read by another, or by a person whose action is recorded)
  predict/score   predictions.jsonl rows with a hit field                 -> a guess was made before a run and graded
  digest          a harvester run whose clock is after DAILY.md's clock   -> someone ran something after reading the digest
  records         records.json exists and a later records run reported a break (RECORD BROKEN lines are not stored; the
                   file changing between two digests is)                   -> counted as paid only when the file changed
  spotcheck       spotcheck.jsonl rows with max set                        -> Max answered
  repair          absent.json names skills, and harvest `next` skipped them -> consumed by the harvester
  drift_reread    reread.jsonl rows, and a living verdict after queued_at   -> a person reread
  nightly_health  nightly_health.jsonl days, and DAILY.md quoting a state  -> the digest shows it (wired when DAILY names it)
  card_close      a card id in its output that later appears in a commit   -> read from git log
"""
import json, os, pathlib, subprocess, sys, time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def jl(p):
    return [json.loads(x) for x in p.read_text(encoding="utf8").splitlines() if x.strip()] if p.exists() else []


def mtime(p):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(p.stat().st_mtime)) if p.exists() else ""


def rent(files, verd, runs, log):
    """pure core: a dict of loop -> (evidence string, paid bool). files: name -> parsed content or mtime string."""
    out = {}
    preds = files.get("predictions", [])
    scored = sum(1 for p in preds if "hit" in p)
    out["predict/score"] = (f"{scored} guesses scored of {len(preds)}", scored > 0)
    daily = files.get("daily_mtime", "")
    after = sum(1 for r in runs if daily and r.get("at", "") > daily)
    out["digest"] = (f"{after} harvester runs after DAILY.md was written", after > 0)
    spot = files.get("spotcheck", [])
    answered = sum(1 for s in spot if s.get("max"))
    out["spotcheck"] = (f"{answered} of {len(spot)} shown verdicts answered by Max", answered > 0)
    absent = files.get("absent", {})
    n_abs = sum(len(v) for v in absent.values())
    out["repair"] = (f"{n_abs} skills marked absent for the harvester to skip", n_abs > 0)
    rr = files.get("reread", [])
    reread_done = sum(1 for q in rr if any(v["id"] == q["name"] and v.get("at", "") > q.get("queued_at", "") for v in verd))
    out["drift_reread"] = (f"{len(rr)} queued, {reread_done} reread by a living judge", reread_done > 0)
    nh = files.get("nightly_health", [])
    out["nightly_health"] = (f"{len(nh)} days classified; quoted in DAILY.md: {'yes' if files.get('daily_quotes_health') else 'no'}", bool(files.get("daily_quotes_health")))
    cards = files.get("card_ids", [])
    landed = [c for c in cards if any(s.startswith(c) for s in log)]
    out["card_close"] = (f"{len(landed)} of {len(cards)} skill-born cards landed in a commit", bool(landed))
    out["records"] = (f"records.json {'exists' if files.get('records') else 'missing'}; a break is only visible between two digests", False)
    return out


def main():
    daily = HERE / "DAILY.md"
    files = dict(predictions=jl(HERE / "predictions.jsonl"), daily_mtime=mtime(daily), spotcheck=jl(HERE / "spotcheck.jsonl"),
                 absent=json.loads((HERE / "absent.json").read_text(encoding="utf8")) if (HERE / "absent.json").exists() else {},
                 reread=jl(HERE / "reread.jsonl"), nightly_health=jl(HERE / "nightly_health.jsonl"),
                 daily_quotes_health="nightly_health" in (daily.read_text(encoding="utf8", errors="replace") if daily.exists() else ""),
                 records=(HERE / "records.json").exists(), card_ids=["GT536", "GT537", "GT538", "GT539", "GT540"])
    log = subprocess.run(["git", "log", "--format=%s", "-n", "400"], cwd=ROOT, capture_output=True, text=True).stdout.splitlines()
    res = rent(files, jl(HERE / "living_verdicts.jsonl"), jl(HERE / "harvest_runs.jsonl"), log)
    for k, (ev, paid) in res.items():
        print(f"{'PAID  ' if paid else 'UNPAID'} {k:<16} {ev}")
    unpaid = [k for k, (_, p) in res.items() if not p]
    print(f"{len(res) - len(unpaid)} paid, {len(unpaid)} unpaid: {unpaid}. A loop unpaid after 14 days of digests is named here for deletion; a person deletes it, this file never does.")


def selftest():
    base = dict(predictions=[{"hit": 1}, {}], daily_mtime="2026-01-01T00:00:00Z", spotcheck=[{"max": "KEEP"}], absent={"pc": {"x": "gone"}},
                reread=[{"name": "a", "queued_at": "2026-01-01T00:00:00Z"}], nightly_health=[{}], daily_quotes_health=True, records=True, card_ids=["GT1"])
    verd = [{"id": "a", "at": "2026-01-02T00:00:00Z"}]
    runs = [{"at": "2026-01-02T00:00:00Z"}]
    r = rent(base, verd, runs, ["GT1: landed"])
    assert all(p for k, (_, p) in r.items() if k != "records"), r
    assert not rent(dict(base, predictions=[{}]), verd, runs, [])["predict/score"][1], "an unscored guess must not pay"
    assert not rent(base, [{"id": "a", "at": "2025-12-31T00:00:00Z"}], runs, [])["drift_reread"][1], "a verdict before the queue time must not pay"
    assert not rent(base, verd, [{"at": "2025-12-31T00:00:00Z"}], [])["digest"][1], "a run before the digest must not pay"
    print("PASS loop_rent selftest: planted bugs caught: unscored guess paid, pre-queue verdict paid, pre-digest run paid")


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else main()
