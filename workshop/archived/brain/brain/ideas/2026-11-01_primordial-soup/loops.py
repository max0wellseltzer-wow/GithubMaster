"""Feedback loops for the soup. Each one reads what the soup wrote and writes something the next run reads. No model is called.

Loops that fascinate a reader like me:
  loops.py predict NAME "first line you expect"   record a guess BEFORE harvest.py runs NAME (predictions.jsonl)
  loops.py score                                  score every unscored guess against the first harvester run after it; prints calibration
  loops.py fertility                              which surprises breed: children per parent, and whether the children bred in turn (LINEAGE.jsonl)
  loops.py selfgaze                               share of kept skills whose subject is the soup itself; past the floor it prints RETURN TO OBJECTS

Loops that are boring and that humans read every day anyway:
  loops.py streaks        days in a row with a harvester run; with a living verdict; days since Max last spot-checked
  loops.py leaderboard    most-run skills, most-fertile parents, judges by keep rate, cards earned per skill
  loops.py records        personal bests: biggest harvest day, most births in a day, longest output; says when one breaks
  loops.py onthisday      what the brain wrote 7, 30 and 90 days before today (decisions, handoffs, ledger rows)
  loops.py progress       kept candidates run / total, with a bar and the days left at the current pace
  loops.py digest         all of the above into DAILY.md (overwritten each day; the one file a human opens)

The floor: SELF_FLOOR share of self-pointing skills, after which meta-work is told to stop (plan: "Self-applied floor").
"""
import collections as C, datetime as dt, json, pathlib, re, sys, time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUNS, LEDGER, VERD, SPOT, PRED = HERE / "harvest_runs.jsonl", HERE / "ledger.jsonl", HERE / "living_verdicts.jsonl", HERE / "spotcheck.jsonl", HERE / "predictions.jsonl"
LINEAGE = ROOT / "skill-library/lineage-ledger/LINEAGE.jsonl"
RECORDS = HERE / "records.json"
PLAN = ROOT / "plans/PLANactive.md"
SELF_FLOOR = 0.30
TODAY = dt.date.today()


def jl(p):
    return [json.loads(x) for x in p.read_text(encoding="utf8").splitlines() if x.strip()] if p.exists() else []


def append(p, row):
    with p.open("a", encoding="utf8", newline="\n") as f:
        f.write(json.dumps(row) + "\n")


def day(s):
    return (s or "")[:10]


def kept():
    seen, out = set(), []
    for r in jl(LEDGER):
        if r.get("fate") == "kept" and r.get("name") not in seen:
            seen.add(r["name"]); out.append(r)
    return out


# ---------- fascinating ----------
def predict(name, guess):
    append(PRED, dict(name=name, guess=guess, at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))
    print(f"recorded: {name} -> {guess!r}. Now run harvest.py run {name}, then loops.py score")


def score():
    preds, runs = jl(PRED), jl(RUNS)
    out, hits, total = [], 0, 0
    for p in preds:
        if "hit" in p:
            hits += p["hit"]; total += 1; out.append(p); continue
        later = [r for r in runs if r["name"] == p["name"] and r.get("status") == "RAN" and r["at"] >= p["at"]]
        if later:
            first = (later[0].get("out") or "").strip().splitlines()
            first = first[0] if first else ""
            p["hit"] = int(p["guess"].strip().lower() in first.lower()); p["actual"] = first[:160]; p["run"] = later[0]["run"]
            hits += p["hit"]; total += 1
            print(f"{'HIT ' if p['hit'] else 'MISS'} {p['name']}: guessed {p['guess']!r}, got {first[:100]!r}")
        out.append(p)
    PRED.write_text("".join(json.dumps(p) + "\n" for p in out), encoding="utf8", newline="\n")
    print(f"calibration: {hits}/{total} guesses contained in the real first line" + ("" if total else " (no scored guesses yet: make one with loops.py predict)"))
    return hits, total


def fertility():
    L = jl(LINEAGE)
    kids = C.Counter(p for r in L for p in r.get("parents", []))
    parents_of = {r["skill"]: r.get("parents", []) for r in L}
    grand = {p: sum(kids.get(k, 0) for k, ps in parents_of.items() if p in ps) for p in kids}
    rows = sorted(kids.items(), key=lambda x: (-x[1], x[0]))[:15]
    print("parent                                   children  grandchildren")
    for p, n in rows:
        print(f"{p:<40} {n:>8}  {grand.get(p, 0):>12}")
    fertile = sum(1 for p in kids if grand.get(p, 0))
    print(f"{len(kids)} parents; {fertile} have grandchildren (their surprises kept breeding); {len(L)} skills in the ledger")
    return rows


def selfgaze():
    k = kept()
    me = [r for r in k if "2026-11-01_primordial-soup" in (r.get("object") or "")]
    share = len(me) / len(k) if k else 0
    verdict = "RETURN TO OBJECTS" if share > SELF_FLOOR else "below the floor"
    print(f"{len(me)} of {len(k)} kept skills look at the soup itself ({share:.0%}); floor {SELF_FLOOR:.0%}: {verdict}")
    recent = [r for r in k[-20:]]
    rs = sum("2026-11-01_primordial-soup" in (r.get("object") or "") for r in recent) / max(1, len(recent))
    print(f"last 20 keeps: {rs:.0%} self-pointing" + ("  <- the newest work is the navel-gazing part" if rs > SELF_FLOOR else ""))
    return share, rs


# ---------- boring, and read every day ----------
def _streak(days):
    days = sorted(set(days))
    if not days:
        return 0, 0, None
    d = [dt.date.fromisoformat(x) for x in days]
    best = cur = 1
    for a, b in zip(d, d[1:]):
        cur = cur + 1 if (b - a).days == 1 else 1
        best = max(best, cur)
    live = cur if (TODAY - d[-1]).days <= 1 else 0
    return live, best, d[-1]


def streaks():
    r_days = [day(r["at"]) for r in jl(RUNS)]
    v_days = [day(v["at"]) for v in jl(VERD)]
    s_days = [day(s.get("shown", "")) for s in jl(SPOT) if s.get("max")]
    for label, ds in (("harvester runs", r_days), ("living verdicts", v_days)):
        live, best, last = _streak(ds)
        print(f"{label:<16} current streak {live} day(s), best {best}, last {last}")
    last_spot = max((d for d in s_days if d), default=None)
    since = (TODAY - dt.date.fromisoformat(last_spot)).days if last_spot else None
    print(f"days since Max spot-checked a verdict: {since if since is not None else 'never'}")
    return since


def leaderboard():
    runs = jl(RUNS)
    print("most run:", C.Counter(r["name"] for r in runs).most_common(5))
    print("most fertile parents:", C.Counter(p for r in jl(LINEAGE) for p in r.get("parents", [])).most_common(5))
    k = C.Counter((r.get("judge", "auto"), r["fate"]) for r in jl(LEDGER) if r.get("fate"))
    for j in sorted({a for a, _ in k}):
        t = sum(v for (a, b), v in k.items() if a == j)
        print(f"judge {j:<7} kept {k[(j, 'kept')]}/{t} = {k[(j, 'kept')] / t:.2f}")
    text = PLAN.read_text(encoding="utf8", errors="replace") if PLAN.exists() else ""
    cards = C.Counter()
    names = {r["name"] for r in kept()}
    for m in re.finditer(r"^### (GT\d+):(.*?)(?=^### |\Z)", text, re.S | re.M):
        for n in names:
            if f"`{n}`" in m.group(2):
                cards[n] += 1
    print("cards earned per skill:", cards.most_common(8) or "none cite a skill by name yet")


def records():
    runs, verd, L = jl(RUNS), jl(VERD), jl(LINEAGE)
    now = dict(
        biggest_harvest_day=max(C.Counter(day(r["at"]) for r in runs).items(), key=lambda x: x[1], default=("", 0)),
        most_births_day=max(C.Counter(r.get("date", "") for r in L).items(), key=lambda x: x[1], default=("", 0)),
        longest_output=max(((r["name"], len(r.get("out") or "")) for r in runs), key=lambda x: x[1], default=("", 0)),
        most_verdicts_day=max(C.Counter(day(v["at"]) for v in verd).items(), key=lambda x: x[1], default=("", 0)),
    )
    old = json.loads(RECORDS.read_text(encoding="utf8")) if RECORDS.exists() else {}
    for k, (who, n) in now.items():
        prev = old.get(k, ["", 0])
        flag = "  RECORD BROKEN" if n > prev[1] and prev[1] else ("  first record" if not prev[1] else "")
        print(f"{k:<20} {who:<28} {n:>6}  (best before: {prev[0]} {prev[1]}){flag}")
    RECORDS.write_text(json.dumps({k: list(v) for k, v in now.items()}, indent=1), encoding="utf8", newline="\n")


def onthisday():
    dec = (ROOT / "DECISIONS.md").read_text(encoding="utf8", errors="replace") if (ROOT / "DECISIONS.md").exists() else ""
    hand = [p.name for p in (ROOT / "brain/handoffs").glob("*.md")] + [p.name for p in (ROOT / "brain/handoffs/archive").glob("*.md")]
    led = jl(LEDGER)
    for back in (7, 30, 90):
        d = (TODAY - dt.timedelta(days=back)).isoformat()
        ds = [m.group(1) for m in re.finditer(rf"^\| (D\d+) \|[^\n]*{d}", dec, re.M)]
        hs = [h for h in hand if h.startswith(d)]
        ls = sum(1 for r in led if day(r.get("at", "")) == d)
        print(f"{back:>2} days ago ({d}): decisions {ds[:6] or 'none'}; handoffs {len(hs)}; soup ledger rows {ls}")


def progress():
    k = kept()
    run = {r["name"] for r in jl(RUNS) if r.get("status") == "RAN"}
    done = sum(1 for r in k if r["name"] in run)
    days = len({day(r["at"]) for r in jl(RUNS)}) or 1
    pace = done / days
    left = len(k) - done
    bar = "#" * int(30 * done / max(1, len(k))) + "-" * (30 - int(30 * done / max(1, len(k))))
    print(f"[{bar}] {done}/{len(k)} kept candidates have run on their real subject ({done / max(1, len(k)):.0%}); {pace:.0f}/day; {left / pace:.0f} day(s) left at this pace" if pace else f"[{bar}] {done}/{len(k)}")


def digest():
    import io, contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        def nightly():
            rows = jl(HERE / "nightly_health.jsonl")
            for r in rows[-7:]:
                print(f"{r['day']}  {r['state']:<8} ok {r['ok']:>2} failed {r['failed']}")
            print(f"{len(rows)} days in nightly_health.jsonl; run nightly_health.py to add the new ones")
        for title, fn in (("Progress", progress), ("Streaks", streaks), ("Nights (nightly_health)", nightly), ("Records", records), ("Leaderboard", leaderboard), ("On this day", onthisday),
                          ("Calibration (guesses before runs)", score), ("Fertility (which surprises breed)", fertility), ("Self-gaze (the floor)", selfgaze)):
            print(f"\n## {title}\n```"); fn(); print("```")
    (HERE / "DAILY.md").write_text(f"# The soup today, {TODAY.isoformat()} (written by loops.py digest; read it, then run one thing it names)\n" + buf.getvalue(), encoding="utf8", newline="\n")
    print(buf.getvalue()); print(f"wrote {HERE / 'DAILY.md'}")


if __name__ == "__main__":
    a = sys.argv[1:]
    cmds = dict(score=score, fertility=fertility, selfgaze=selfgaze, streaks=streaks, leaderboard=leaderboard, records=records, onthisday=onthisday, progress=progress, digest=digest)
    if a and a[0] == "predict" and len(a) >= 3:
        predict(a[1], " ".join(a[2:]))
    elif a and a[0] in cmds:
        cmds[a[0]]()
    else:
        print(__doc__)
