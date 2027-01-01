"""Rounds eight to eleven of the cross-bred commands (docs/IDEAS.md, "Built in round eight" and after). Same rules as deck/base/extras.py:
each is off or silent until used, reads Deck's own records (state, journal, workset, ledger, runs), and costs no
tokens. `deck more` lists them with the rest.

 blackbox SID [--events N]      flight recorder: a session's last journal events and files, kept as one incident file
 goaround [--dir D] [--yes]     abort the landing: the uncommitted diff goes to a labelled git stash, the step restarts
 stash ID [--dir D] | unstash ID [--dir D]   park a task's uncommitted diff under its id; put it back later
 blame KEY                      every version of a note: who wrote it, when, and what changed
 quests                         the main quest (the focus project) apart from the side quests (every other project)
 ooda [--days N]                the gap from each failing run to that session's next edit; long gaps flag a lost session
 score [--n N]                  the conductor's score: who held the slot when, from the journal
 expo [ok ID]                   the expediter's pass: finished work nobody has looked at yet
 phase                          WIP against lead time: the point where adding work makes everything slower
 nottodo [TEXT --why W]         the not-to-do list: every closed decision as a line never to reopen
 film [--days N]                film review: the three costliest sessions of the week and where their money went
 shrinkage SID                  context spent on reads never used again (not edited, not read again)
 antifragile [--days N]         failures that taught nothing: failed runs with no note, kaizen or string change after
 (also: circuit N --close M     hysteresis: an open breaker closes only after M passes in a row)
 vitals [--min N]               one line per session: status, age, reads and edits in the last N minutes, failures
 metabolism [--days N]          tokens burnt per turn, per session; slow burners (2x the median) flagged
 fatigue [--model M]            wrong-answer rate by context size, per model: the knee where it doubles
 forecast ID MIN | forecast     say "done in MIN minutes"; calibration of every forecaster against what happened
 balance [--days N]             fixers (bug tasks) against makers (feature tasks), open and done
 why SID TEXT | why             one "why" for a held session; a why given 3 times proposes a path or flow change
 dlq [--n N]                    dead letters: strings whose last N runs (3) all failed; not to be re-run blind
 rules                          the invariants Deck keeps (one active task...), each checked now; exit 1 if broken
 loops                          open loops, oldest first: unfinished steps, half-done tasks, stashes, queue, holds
 yesand TEXT                    work found mid-task becomes a new task (linked to the active one), never done in place
 timeline SID [--n N]           a session replayed: journal, reads, edits and runs in one time order, quiet gaps shown
 quarantine [--n N]             sessions whose last N runs (3) failed: work in a git worktree until one passes
 inflation [--cap N]            tags holding more than N notes (12): each note worth less; the least used listed
 waitfor ID CMD | waitfor       a do-nothing task: CMD is checked now and on each `deck waitfor`; exit 0 closes ID
 tcas [--min N]                 files two or more sessions touched in the last N minutes (10): who else is there
 dose SID [--cap KB]            bytes a session read per hour; hours past the cap (400 KB) flagged
 trails [--top N]               files done tasks edited, glowing by how many and how recently; old trails fade
 circadian [--days N]           the hours Max works, from his log lines: when to warm the pool and let it cool
 bounty ID N | bounties         Max: a bounty on a task; idle workers take the richest ready task first
 advantage [--days N]           each task kind to the model with the biggest edge over its own average (Ricardo)
 owners GLOB WHO | owners FILE | owners    Max: who owns which paths (last match wins, like CODEOWNERS)
 loan DIR [--tag T]             read-only: another Deck's notes (DIR is its DECK_HOME), by tag
 places ID                      is every session on the task idle? exit 1 while one still works
 chores                         upkeep for idle workers: notes to weed, dead letters, swollen tags, broken rules
 dupes [--min F]                near-duplicate notes (word overlap F, 0.6) to merge
 confidence ID N 1-5 | confidence    how sure a step is done right; 1 or 2 asks for a check
 wander MIN                     a timeboxed task with no paths: explore, log findings, change nothing
 backpressure [--n N]           exit 1 when N (5) or more strings wait for Max: pool workers take nothing new
 gatehook [REPO] [--off]        Max: a git pre-commit hook runs the active task's gate; a failing gate stops the commit
 provenance KEY                 where a note came from: who, when, its task, its files, how many versions
 aids [DIR]                     a finding aid: one line per top folder of a repo (files, kinds, last change, hottest file)
 redteam ID                     a prompt for a second session: break the task's change, write failing tests, fix nothing
 consult ID                     a second opinion: the failing gate and its log, for a different model to fix on its own
 mise ID [--dir D]              mise en place: the files the task will need, with sizes, before the first prompt
 residue                        attention residue: the last task you left, where it stopped, once, before the next
 fog ID [--dir D]               fog of war: the Python files within one import of the task's paths; the rest is fog
 smed [--n N]                   quick changeover: minutes from a session's rebirth to the fresh session's first edit
 widen GLOB [--why W]           mission command: a session widens its task's paths itself, once per task, logged
 rest HH:MM MIN [WHY]           Max: a planned quiet period: the line stops at HH:MM and clears itself MIN later
 again ID [TITLE]               new game plus: a finished task again, with its tuned steps, paths, gate and timebox
 flowfit                        each flow's step lists that competed: the one with the shortest lead time and fewest
                                gate failures survives (copy its steps into the flow file)
 pace [N|off]                   Max: the pace car: during an incident every session waits N seconds between tool calls
 track QID                      a queued run's tracking number: its status and its dashboard page (/q/QID)
 role [SID] chef|sous|prep|off  the brigade: config brigade maps a role to the paths it may edit
"""
import os
import re
import subprocess
import time as _t

from deck.base import args as deck_args
from deck.base import core, store

HELP = __doc__.split("\n\n", 1)[1]


_flag, _json, _sid = deck_args.flag, deck_args.out_json, deck_args.sid


def _sid_of(s: dict, prefix: str) -> str:
    return next((k for k in s["sessions"] if k.startswith(prefix)), prefix)


def _git(cwd: str, *args) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=60)


def _secs(stamp: str) -> float:
    """Deck's 'YYYY-mm-dd HH:MM:SS' (UTC) as epoch seconds; 0 when unreadable."""
    return core.utc_secs(stamp)


def _run_t(r: dict) -> float:
    from deck.work import guard
    return guard._run_time(r)


# ---- 12 black box ----

def blackbox(a, as_json):
    from deck.handoff import spine
    from deck.remember import workset
    if not a:
        print("deck blackbox SID [--events N]")
        return 2
    s = core.state()
    sid = _sid_of(s, a[0])
    n = int(_flag(a, "--events", 50))
    events = [e for e in spine.read_all(store.path("journal.jsonl")) if str(e.get("sid", "")).startswith(sid[:8])][-n:]
    files = workset.rows_of(sid)[-30:]
    d = store.path("incidents")
    os.makedirs(d, exist_ok=True)
    where = os.path.join(d, f"{sid[:8]}-{_t.strftime('%Y%m%d-%H%M%S')}.md")
    se = s["sessions"].get(sid, {})
    body = [f"# Black box: session {sid}", "", f"status {se.get('status', '?')}, task {se.get('task') or '-'}, "
            f"cwd {se.get('cwd') or '-'}", "", f"## Last {len(events)} journal events"]
    body += [spine.line(e) for e in events if e.get("seq", -1) >= 0] or ["(none in the journal)"]
    body += ["", f"## Last {len(files)} files read or edited"]
    body += [f"{_t.strftime('%H:%M:%S', _t.gmtime(t))} {'edit' if k == 'e' else 'read'} {f}" for t, k, f, _ in files] \
        or ["(none recorded)"]
    with open(where, "w", encoding="utf-8") as f:
        f.write("\n".join(body) + "\n")
    if as_json:
        _json({"file": where, "events": len(events), "files": len(files)})
    else:
        print(f"black box of {sid[:8]}: {len(events)} events, {len(files)} files -> {where}")
    return 0


# ---- 15 go-around, 65 stash for tasks ----

def _dirty(cwd: str) -> list:
    r = _git(cwd, "status", "--porcelain")
    return [ln for ln in r.stdout.splitlines() if ln.strip()] if r.returncode == 0 else []


def _stash(cwd: str, label: str) -> str:
    """Stash every uncommitted change (untracked too) with a label; the stash's sha, or ''."""
    if _git(cwd, "stash", "push", "-u", "-m", label).returncode:
        return ""
    r = _git(cwd, "rev-parse", "stash@{0}")
    return r.stdout.strip() if r.returncode == 0 else ""


def goaround(a, as_json):
    cwd = os.path.abspath(_flag(a, "--dir", os.getcwd()))
    s = core.state()
    t = core.session_task(s, _sid())
    nxt = core.next_step(t) if t else None
    dirty = _dirty(cwd)
    if not dirty:
        print("nothing uncommitted: no go-around needed")
        return 0
    label = f"deck goaround {t['id'] if t else '-'} step {nxt[0] if nxt else '-'} {_t.strftime('%Y-%m-%d %H:%M')}"
    if "--yes" not in a:
        print(f"would stash {len(dirty)} changed file(s) as '{label}' and leave the work tree clean:")
        print("\n".join("  " + x for x in dirty[:20]))
        print("deck goaround --yes does it; git stash pop brings it back")
        return 0
    sha = _stash(cwd, label)
    if not sha:
        print("git stash failed; nothing changed")
        return 1
    core.change("log_add", text=f"go-around: {len(dirty)} file(s) stashed as {sha[:9]} ({label}); restarting the step",
                who="deck")
    print(f"stashed {len(dirty)} file(s) as {sha[:9]}; the step starts clean. Undo: git stash apply {sha[:9]}")
    return 0


def _stashes() -> dict:
    return store._read_json(store.path("task_stashes.json"), {})


def stash(a, as_json):
    if not a:
        rows = _stashes()
        for tid, x in rows.items():
            print(f"{tid}: {x['sha'][:9]} in {x['dir']} ({x['files']} files, {x['t']})")
        print("" if rows else "no task stashes (deck stash ID)", end="" if rows else "\n")
        return 0
    s = core.state()
    tid = core._task(s, a[0])["id"]
    cwd = os.path.abspath(_flag(a, "--dir", os.getcwd()))
    dirty = _dirty(cwd)
    if not dirty:
        print(f"{tid}: nothing uncommitted to stash")
        return 0
    sha = _stash(cwd, f"deck task {tid}")
    if not sha:
        print("git stash failed; nothing changed")
        return 1
    rows = _stashes()
    old, n, x = rows.get(tid), 1, rows.get(tid)  # a second stash of a task lies on the first, whose work must still be found
    while x:
        n, x = n + 1, x.get("under")
    ref = f"refs/deck/stash/{tid}" + (f"-{n}" if n > 1 else "")
    _git(cwd, "update-ref", ref, sha)
    rows[tid] = {"sha": sha, "dir": cwd, "files": len(dirty), "t": store.now(), "ref": ref, **({"under": old} if old else {})}
    store._write_json(store.path("task_stashes.json"), rows)
    print(f"{tid}: {len(dirty)} file(s) stashed ({sha[:9]}, also {ref}); deck unstash {tid}"
          + (f". On top of {n - 1} stashed before; each unstash brings back the newest" if old else ""))
    return 0


def unstash(a, as_json):
    if not a:
        print("deck unstash ID")
        return 2
    rows = _stashes()
    tid = a[0].upper()
    x = rows.get(tid)
    if not x:
        print(f"no stash for {tid} (deck stash lists them)")
        return 2
    cwd = os.path.abspath(_flag(a, "--dir", x["dir"]))
    r = _git(cwd, "stash", "apply", x["sha"])
    if r.returncode:
        print(f"git stash apply {x['sha'][:9]} failed: {(r.stderr or r.stdout).strip()[:300]}")
        return 1
    lst = _git(cwd, "stash", "list", "--format=%H %gd").stdout.splitlines()
    ref = next((ln.split()[1] for ln in lst if ln.startswith(x["sha"])), "")
    if ref:
        _git(cwd, "stash", "drop", ref)
    _git(cwd, "update-ref", "-d", x.get("ref") or f"refs/deck/stash/{tid}")
    rows.pop(tid)
    if x.get("under"):
        rows[tid] = x["under"]
    store._write_json(store.path("task_stashes.json"), rows)
    print(f"{tid}: its {x['files']} file(s) are back in {cwd}" + (f"; an older stash of {tid} is left" if x.get("under") else ""))
    return 0


# ---- 64 blame for notes ----

def blame(a, as_json):
    if not a:
        print("deck blame KEY")
        return 2
    n = core.state()["notes"].get(a[0])
    if not n:
        print(f"no note {a[0]}")
        return 2
    versions = list(n.get("history") or []) + [{"by": n.get("by", "?"), "t": n.get("t", ""), "text": n["text"],
                                                 "task": n.get("task", "")}]
    if as_json:
        _json(versions)
        return 0
    print(f"{a[0]}: {len(versions)} version(s), born {n.get('born', '?')}")
    prev = ""
    for i, v in enumerate(versions, 1):
        words_old, words_new = set(prev.split()), set(v["text"].split())
        change = "" if i == 1 else f"  (+{len(words_new - words_old)} / -{len(words_old - words_new)} words)"
        print(f" v{i} {v.get('t', '')} {v.get('by', '?')}" + (f" on {v['task']}" if v.get("task") else "") + change)
        print("    " + v["text"][:300].replace("\n", " "))
        prev = v["text"]
    return 0


# ---- 75 quest log ----

def quests(a, as_json):
    s = core.state()
    focus = s.get("focus") or ""
    open_ = [t for t in s["tasks"] if t["status"] in ("todo", "active", "parked")]
    main = [t for t in open_ if t["project"] == focus]
    side: dict = {}
    for t in open_:
        if t["project"] != focus:
            side.setdefault(t["project"], []).append(t)
    if as_json:
        _json({"main": {focus: [t["id"] for t in main]}, "side": {k: [t["id"] for t in v] for k, v in side.items()}})
        return 0

    def row(t):
        d = sum(x["done"] for x in t["steps"])
        return f"  {t['id']:>5} {t['status']:<7} {d}/{len(t['steps'])}  {t['title']}"
    print(f"MAIN QUEST: {focus or '(no focus: deck focus PROJECT)'}" +
          (f" — {s['projects'].get(focus, {}).get('goal')}" if s["projects"].get(focus, {}).get("goal") else ""))
    print("\n".join(row(t) for t in main) or "  nothing open")
    for p, ts in sorted(side.items()):
        print(f"side quest: {p} ({len(ts)} open)")
        print("\n".join(row(t) for t in ts[:5]) + (f"\n  ... {len(ts) - 5} more" if len(ts) > 5 else ""))
    return 0


# ---- 94 OODA timing ----

def ooda(a, as_json):
    from deck.remember import workset
    days = float(_flag(a, "--days", 7))
    since = _t.time() - days * 86400
    rows = []
    for r in core.state().get("runs", []):
        t0 = _run_t(r)
        if r.get("ok") or not r.get("sid") or t0 < since:
            continue
        sid = next((k for k in workset.sessions() if k.startswith(r["sid"])), "")
        edits = [t for t, k, _, _ in workset.rows_of(sid) if k == "e" and t > t0 + float(r.get("secs") or 0)] if sid else []
        gap = (edits[0] - t0) if edits else None
        rows.append({"run": r["id"], "string": r.get("string"), "sid": r["sid"], "gap_s": round(gap) if gap else None})
    if as_json:
        _json(rows)
        return 0
    if not rows:
        print(f"no failed runs by a session in {days:g} days")
        return 0
    for x in rows:
        g = x["gap_s"]
        print(f"  {x['sid']} {x['string']:<18} " + (f"next edit {g / 60:.1f} min after the failure"
                                                    + ("  <- slow loop: lost?" if g > 900 else "") if g is not None
                                                    else "no edit since: acted on it? (deck gemba SID)"))
    done = sorted(x["gap_s"] for x in rows if x["gap_s"] is not None)
    if done:
        print(f"median observe-to-act gap {done[len(done) // 2] / 60:.1f} min over {len(done)} failures")
    return 0


# ---- 111 conductor's score ----

def score(a, as_json):
    from deck.handoff import spine
    n = int(_flag(a, "--n", 30))
    ev = [e for e in spine.read_all(store.path("journal.jsonl")) if e.get("kind") in ("slot", "free", "preempt")][-n:]
    bars = []
    for i, e in enumerate(ev):
        if e["kind"] == "free":
            continue
        end = next((x["t"] for x in ev[i + 1:]), None)
        bars.append({"sid": e.get("sid", "?"), "from": e["t"], "secs": round(end - e["t"]) if end else None})
    if as_json:
        _json(bars)
        return 0
    if not bars:
        print("no slot moves in the journal yet")
        return 0
    span = max(1, max((b["secs"] or 0) for b in bars))
    for b in bars:
        w = max(1, round(30 * (b["secs"] or 0) / span)) if b["secs"] else 1
        print(f"{_t.strftime('%H:%M:%S', _t.localtime(b['from']))} {b['sid'][:8]:<8} {'█' * w}"
              f" {str(b['secs']) + 's' if b['secs'] is not None else 'holding'}")
    return 0


# ---- 122 expediter ----

def _expo() -> dict:
    return store._read_json(store.path("expo.json"), {})


def expo(a, as_json):
    if a[:1] == ["ok"] and len(a) > 1:
        seen = _expo()
        seen[a[1].upper()] = store.now()
        store._write_json(store.path("expo.json"), seen)
        print(f"{a[1].upper()} passed the expediter")
        return 0
    s, seen = core.state(), _expo()
    done = [t for t in s["tasks"] if t["status"] == "done" and t["id"] not in seen][-15:]
    qs = [q for q in s["queue"] if q["status"] in ("done", "failed") and q["id"] not in seen][-10:]
    if as_json:
        _json({"tasks": [t["id"] for t in done], "queue": [q["id"] for q in qs]})
        return 0
    for t in done:
        print(f"  task {t['id']:>5} done {t.get('done', '')}  {t['title']}" + ("  (gate passed)" if t.get("gate") else ""))
    for q in qs:
        print(f"  run  {q['id']:>5} {q['status']:<6} {q.get('string', '')}  {str(q.get('result', ''))[:60]}")
    print("nothing waiting at the pass" if not (done or qs) else "look, then: deck expo ok ID")
    return 0


# ---- 147 phase transitions ----

def phase_table(s: dict) -> list:
    """[(wip, n tasks, median lead hours)]: WIP at each task's start against its lead time."""
    ts = [t for t in s["tasks"] if t.get("started") and t.get("done") and t["status"] == "done"]
    spans = [(_secs(t["started"]), _secs(t["done"])) for t in s["tasks"] if t.get("started")]
    rows: dict = {}
    for t in ts:
        a, b = _secs(t["started"]), _secs(t["done"])
        if not a or b < a:
            continue
        wip = sum(1 for x, y in spans if x <= a and (not y or y >= a))
        rows.setdefault(wip, []).append((b - a) / 3600)
    out = []
    for w in sorted(rows):
        v = sorted(rows[w])
        out.append((w, len(v), round(v[len(v) // 2], 2)))
    return out


def phase(a, as_json):
    rows = phase_table(core.state())
    if as_json:
        _json([{"wip": w, "tasks": n, "median_lead_h": m} for w, n, m in rows])
        return 0
    if len(rows) < 2:
        print("not enough finished tasks at different WIP levels yet")
        return 0
    jump = next((rows[i] for i in range(1, len(rows)) if rows[i][2] >= 2 * max(rows[i - 1][2], 0.01)), None)
    for w, n, m in rows:
        print(f"  WIP {w:>2}: {n:>3} task(s), median lead {m:g} h" + ("  <- lead time jumps here" if jump and w == jump[0]
                                                                     else ""))
    print(f"keep WIP under {jump[0]}: past it work slows (deck wip {jump[0] - 1})" if jump else "no jump yet")
    return 0


# ---- 160 not-to-do list ----

def nottodo(a, as_json):
    if a:
        from deck.base import cli
        why = _flag(a, "--why", "")
        text = " ".join(x for x in a if x != "--why" and x != why)
        return cli.main(["decide", f"NOT TO DO: {text}"] + (["--why", why] if why else []))
    ds = [d for d in core.state()["decisions"] if not d.get("revoked")]
    if as_json:
        _json(ds)
        return 0
    for d in ds:
        print(f"  {d['id']:>4} never reopen: {d['text']}" + (f"  (why: {d['why']})" if d.get("why") else ""))
    print("" if ds else "nothing closed yet (deck nottodo TEXT --why W)", end="" if ds else "\n")
    return 0


# ---- 165 film review ----

def film(a, as_json):
    from deck.sessions import ledger
    days = float(_flag(a, "--days", 7))
    since = _t.time() - days * 86400
    by: dict = {}
    for r in ledger.rows():
        ts = float(r.get("ts") or 0)
        sid = str(r.get("sid") or r.get("session") or "")
        if ts < since or not sid:
            continue
        x = by.setdefault(sid, {"usd": 0.0, "rows": 0, "kinds": {}, "wrong": 0})
        x["usd"] += float(r.get("cost_list_usd") or 0)
        x["rows"] += 1
        x["kinds"][r.get("kind", "?")] = x["kinds"].get(r.get("kind", "?"), 0) + 1
        x["wrong"] += ledger.right(r) == 0.0
    top = sorted(by.items(), key=lambda kv: -kv[1]["usd"])[:3]
    if as_json:
        _json(dict(top))
        return 0
    if not top:
        print(f"no costed sessions in the ledger for {days:g} days")
        return 0
    for sid, x in top:
        print(f"  {sid[:8]} ${x['usd']:.2f} over {x['rows']} turn(s); kinds "
              + ", ".join(f"{k} {v}" for k, v in sorted(x["kinds"].items(), key=lambda kv: -kv[1]))
              + (f"; {x['wrong']} graded wrong" if x["wrong"] else "") + f"  (deck rent {sid[:8]}, deck blackbox {sid[:8]})")
    return 0


# ---- 178 shrinkage ----

def shrinkage_of(rows: list) -> dict:
    """Reads never used again: the file was neither edited nor read again later in the session."""
    waste, used, n = 0, 0, 0
    files = []
    for i, (t, k, f, size) in enumerate(rows):
        if k == "e":
            continue
        later = any(f2 == f for _, _, f2, _ in rows[i + 1:])
        if later:
            used += size
        else:
            waste += size
            n += 1
            files.append((size, f))
    return {"wasted_bytes": waste, "used_bytes": used, "reads": n, "top": sorted(files, reverse=True)[:8]}


def shrinkage(a, as_json):
    from deck.remember import workset
    if not a:
        print("deck shrinkage SID")
        return 2
    sid = _sid_of(core.state(), a[0])
    sid = next((k for k in workset.sessions() if k.startswith(sid[:8])), sid)
    r = shrinkage_of(workset.rows_of(sid))
    if as_json:
        _json(r)
        return 0
    total = r["wasted_bytes"] + r["used_bytes"]
    print(f"{sid[:8]}: {r['reads']} read(s) never used again, {r['wasted_bytes']:,} bytes"
          + (f" ({100 * r['wasted_bytes'] // total}% of what it read)" if total else ""))
    for size, f in r["top"]:
        print(f"  {size:>8,}  {f}")
    return 0


# ---- 210 antifragile log ----

def antifragile(a, as_json):
    days = float(_flag(a, "--days", 14))
    s = core.state()
    since = _t.time() - days * 86400
    taught = []
    for r in s.get("runs", []):
        t0 = _run_t(r)
        if r.get("ok") or t0 < since or not r.get("string"):
            continue
        name = r["string"]
        later = [x for x in s["log"] if _secs(x["t"]) >= t0 and name in x["text"]]
        notes = [k for k, n in s["notes"].items() if _secs(n.get("t", "")) >= t0 and name in (k + " " + n["text"])]
        fixed = any(x.get("string") == name and x.get("ok") and _run_t(x) > t0 and x.get("sku") != r.get("sku")
                    for x in s.get("runs", []))
        if not (later or notes or fixed):
            taught.append({"run": r["id"], "string": name, "log": r.get("log", "")})
    if as_json:
        _json(taught)
        return 0
    if not taught:
        print(f"every failure in {days:g} days left a note, a log line or a changed string")
        return 0
    print(f"{len(taught)} failure(s) that taught nothing yet (deck note KEY TEXT, deck kaizen TEXT, or fix the string):")
    for x in taught:
        print(f"  {x['run']}  {x['string']}  {x['log']}")
    return 0


# ---- round nine ----

def _since(a, days_default) -> float:
    return _t.time() - float(_flag(a, "--days", days_default)) * 86400


def _tokens(r: dict) -> int:
    return sum(int(r.get(k) or 0) for k in ("in", "out", "cache_read", "cache_write"))


# 22 vital signs strip

def vitals_rows(s: dict, minutes: float, now: float) -> list:
    from deck.remember import workset
    out = []
    for sid, se in s["sessions"].items():
        if se.get("status") == "archived":
            continue
        rows = [r for r in workset.rows_of(sid) if r[0] >= now - minutes * 60]
        fails = sum(1 for r in s.get("runs", []) if not r.get("ok") and str(r.get("sid") or "")[:8] == sid[:8]
                    and _run_t(r) >= now - 3600)
        joined = _secs(se.get("joined", ""))
        out.append({"sid": sid[:8], "status": se.get("status", "?"), "age_min": round((now - joined) / 60) if joined else None,
                    "reads": sum(1 for r in rows if r[1] != "e"), "edits": sum(1 for r in rows if r[1] == "e"),
                    "fails_1h": fails, "drift": se.get("drift", 0), "task": se.get("task") or "-"})
    return out


def vitals(a, as_json):
    m = float(_flag(a, "--min", 10))
    rows = vitals_rows(core.state(), m, _t.time())
    if as_json:
        _json(rows)
        return 0
    if not rows:
        print("no sessions")
        return 0
    for r in rows:
        print(f"  {r['sid']} {r['status']:<8} {r['task']:<6} age {r['age_min'] if r['age_min'] is not None else '?':>4} min"
              f"  {r['reads']:>3} reads {r['edits']:>3} edits /{m:g}min  {r['fails_1h']} fail(s)/h  drift {r['drift']}"
              + ("  <- check it (deck gemba)" if r["fails_1h"] >= 3 or r["drift"] else ""))
    return 0


# 40 metabolic rate

def metabolism(a, as_json):
    from deck.sessions import ledger
    since = _since(a, 7)
    by: dict = {}
    for r in ledger.rows():
        sid = str(r.get("sid") or r.get("session") or "")
        if float(r.get("ts") or 0) < since or not sid:
            continue
        x = by.setdefault(sid[:8], {"tokens": 0, "turns": 0})
        x["tokens"] += _tokens(r)
        x["turns"] += int(r.get("turns") or 0)
    rate = {k: round(v["tokens"] / v["turns"]) for k, v in by.items() if v["turns"]}
    med = sorted(rate.values())[len(rate) // 2] if rate else 0
    rows = [{"sid": k, "per_turn": v, "slow": bool(med) and v >= 2 * med} for k, v in sorted(rate.items(), key=lambda kv: -kv[1])]
    if as_json:
        _json({"median": med, "sessions": rows})
        return 0
    if not rows:
        print("no sessions with turns in the ledger")
        return 0
    for r in rows:
        print(f"  {r['sid']} {r['per_turn']:>10,} tokens/turn" + ("  <- slow burner (deck shrinkage, deck film)" if r["slow"] else ""))
    print(f"median {med:,} tokens/turn over {len(rows)} session(s)")
    return 0


# 168 fatigue knee

BANDS = (50_000, 100_000, 150_000)


def fatigue_table(rows: list) -> dict:
    """Per model: graded rows banded by context per turn (input + cache read over turns), wrong share per band,
    and the knee: the first band whose wrong share is at least twice the first band's (3+ rows each)."""
    from deck.sessions import ledger
    out: dict = {}
    for r in rows:
        g = ledger.right(r)
        if g is None:
            continue
        ctx = (int(r.get("in") or 0) + int(r.get("cache_read") or 0)) / max(1, int(r.get("turns") or 1))
        band = sum(ctx >= b for b in BANDS)
        m = out.setdefault(str(r.get("model") or "?"), {"bands": [[0, 0] for _ in range(len(BANDS) + 1)]})
        m["bands"][band][0] += 1
        m["bands"][band][1] += g == 0.0
    for m in out.values():
        rates = [w / n if n >= 3 else None for n, w in m["bands"]]
        base = next((x for x in rates if x is not None), None)
        m["knee"] = next((i for i, x in enumerate(rates) if x is not None and base is not None and i > rates.index(base)
                          and x >= max(2 * base, 0.1)), None)
    return out


def fatigue(a, as_json):
    from deck.sessions import ledger
    want = _flag(a, "--model", "")
    tab = {k: v for k, v in fatigue_table(ledger.rows()).items() if not want or want in k}
    if as_json:
        _json(tab)
        return 0
    if not tab:
        print("no graded ledger rows yet")
        return 0
    names = ["<50k", "50-100k", "100-150k", "150k+"]
    for model, m in tab.items():
        cells = [f"{names[i]} {w}/{n}" for i, (n, w) in enumerate(m["bands"]) if n]
        print(f"  {model}: wrong " + ", ".join(cells)
              + (f"  <- knee at {names[m['knee']]}: retire before it" if m["knee"] is not None else ""))
    return 0


# 43 forecasts and calibration

def _forecasts() -> dict:
    return store._read_json(store.path("forecasts.json"), {})


def calibration_rows(s: dict, fc: dict) -> dict:
    by: dict = {}
    for tid, f in fc.items():
        task = next((x for x in s["tasks"] if x["id"] == tid), None)
        if not task or task["status"] != "done" or not _secs(task.get("finished", "")):
            continue
        took = (_secs(task["finished"]) - f["t"]) / 60
        if took > 0:
            by.setdefault(f.get("who", "?"), []).append(round(took / max(f["min"], 0.1), 2))
    return {w: {"n": len(r), "median_ratio": sorted(r)[len(r) // 2]} for w, r in by.items()}


def forecast(a, as_json):
    from deck.base.extras import _who
    fc = _forecasts()
    if len(a) >= 2:
        s = core.state()
        tid = next((x["id"] for x in s["tasks"] if x["id"].lower() == a[0].lower()), "")
        if not tid:
            print(f"no task {a[0]}")
            return 2
        fc[tid] = {"min": float(a[1]), "t": round(_t.time()), "who": _who()}
        store._write_json(store.path("forecasts.json"), fc)
        print(f"{tid}: done in {float(a[1]):g} min, said by {fc[tid]['who']}; deck forecast shows how good the guesses are")
        return 0
    cal = calibration_rows(core.state(), fc)
    if as_json:
        _json(cal)
        return 0
    if not cal:
        print(f"{len(fc)} forecast(s), none on a finished task yet (deck forecast ID MIN)")
        return 0
    for w, c in sorted(cal.items(), key=lambda kv: abs(1 - kv[1]["median_ratio"]), reverse=True):
        r = c["median_ratio"]
        print(f"  {w:<12} {c['n']} forecast(s), actual/forecast median {r:g}x"
              + ("  <- optimistic" if r > 1.5 else "  <- pessimistic" if r < 0.67 else "  calibrated"))
    return 0


# 39 predator-prey: fixers against makers

FIX = re.compile(r"\b(fix|bug|broken|break|fail\w*|crash\w*|error|regress\w*|flaky|hotfix|repair)\b", re.I)


def balance(a, as_json):
    s = core.state()
    since = _since(a, 14)
    n = {"open": {"fixers": 0, "makers": 0}, "done": {"fixers": 0, "makers": 0}}
    for x in s["tasks"]:
        side = "fixers" if FIX.search(x["title"]) else "makers"
        if x["status"] in ("todo", "active"):
            n["open"][side] += 1
        elif x["status"] == "done" and _secs(x.get("finished", "")) >= since:
            n["done"][side] += 1
    o, d = n["open"], n["done"]
    warn = o["fixers"] > o["makers"] or (sum(d.values()) >= 4 and d["fixers"] > 2 * d["makers"])
    if as_json:
        _json({**n, "warn": warn})
        return 0
    print(f"open: {o['fixers']} fixer(s), {o['makers']} maker(s); done in {float(_flag(a, '--days', 14)):g} days: "
          f"{d['fixers']} fixer(s), {d['makers']} maker(s)")
    print("bugs are outgrowing features: finish fixes before new work" if warn else "in balance")
    return 0


# 6 five whys on held sessions

def _norm(text: str) -> str:
    return " ".join(sorted(set(re.findall(r"[a-z0-9]{3,}", text.lower()))))


def why(a, as_json):
    from deck.base.extras import _who
    p = store.path("whys.json")
    whys = store._read_json(p, [])
    if len(a) >= 2:
        s = core.state()
        sid = _sid_of(s, a[0])
        se = s["sessions"].get(sid, {})
        whys.append({"t": round(_t.time()), "sid": sid[:8], "reason": se.get("reason", ""), "why": " ".join(a[1:]),
                     "who": _who()})
        store._write_json(p, whys[-500:])
        same = sum(1 for w in whys if _norm(w["why"]) == _norm(" ".join(a[1:])))
        print(f"why kept for {sid[:8]}" + (f"; given {same} times: change the cause, not the session (widen its paths:"
                                             " deck task paths, or change the flow step that sends it there)"
                                             if same >= 3 else ""))
        return 0
    groups: dict = {}
    for w in whys:
        groups.setdefault(_norm(w["why"]), []).append(w)
    rows = sorted(groups.values(), key=len, reverse=True)
    if as_json:
        _json([{"why": g[-1]["why"], "times": len(g), "reasons": sorted({w["reason"] for w in g})[:3]} for g in rows])
        return 0
    if not rows:
        print("no whys yet (deck why SID TEXT, when a session is held)")
        return 0
    for g in rows[:10]:
        print(f"  {len(g)}x  {g[-1]['why']}" + ("  <- propose a path or flow change" if len(g) >= 3 else ""))
    return 0


# 59 dead-letter queue

def dead_letters(runs: list, n: int) -> list:
    by: dict = {}
    for r in runs:
        if r.get("string"):
            by.setdefault(r["string"], []).append(r)
    out = []
    for name, rs in by.items():
        last = sorted(rs, key=_run_t)[-n:]
        if len(last) >= n and not any(r.get("ok") for r in last):
            out.append({"string": name, "fails": len(last), "last_run": last[-1]["id"], "log": last[-1].get("log", "")})
    return out


def dlq(a, as_json):
    rows = dead_letters(core.state().get("runs", []), int(_flag(a, "--n", 3)))
    if as_json:
        _json(rows)
        return 0
    if not rows:
        print("no dead letters: no string failed its last runs in a row")
        return 0
    print("dead letters: do not re-run these blind; read the log, then fix the string or the code (deck firstbad):")
    for r in rows:
        print(f"  {r['string']:<20} last {r['fails']} failed, {r['last_run']}  {r['log']}")
    return 0


# 108 the constitution

def rules_check(s: dict) -> list:
    ids = [x["id"] for x in s["tasks"]]
    nums = [int(i[1:]) for i in ids + [q["id"] for q in s["queue"]] if i[1:].isdigit()]
    return [
        ("at most one task is active", sum(1 for x in s["tasks"] if x["status"] == "active") <= 1),
        ("task ids are unique", len(ids) == len(set(ids))),
        ("queue ids are unique", len({q["id"] for q in s["queue"]}) == len(s["queue"])),
        ("every task belongs to a project", all(x["project"] in s["projects"] for x in s["tasks"])),
        ("the focus is a project", not s.get("focus") or s["focus"] in s["projects"]),
        ("every session's task exists", all(not se.get("task") or se["task"] in ids for se in s["sessions"].values())),
        ("a held session says why", all(se.get("reason") for se in s["sessions"].values() if se.get("status") == "held")),
        ("the next id is new", all(n < s["next_id"] for n in nums)),
        ("a stopped line holds no working session it held",
         not s.get("andon") or all(s["sessions"].get(x, {}).get("status") != "working" for x in s["andon"].get("held", []))),
    ]


def rules(a, as_json):
    rs = rules_check(core.state())
    if as_json:
        _json([{"rule": r, "holds": ok} for r, ok in rs])
    else:
        for r, ok in rs:
            print(f"  {'✓' if ok else '✗'} {r}")
    return 0 if all(ok for _, ok in rs) else 1


# 132 Zeigarnik: open loops

def loops_of(s: dict) -> list:
    out = []
    a = core.active(s)
    if a:
        out += [(a.get("created", ""), f"{a['id']} step {i + 1} not done: {st['text']}")
                for i, st in enumerate(a["steps"]) if not st.get("done")]
    out += [(x.get("created", ""), f"{x['id']} started, not finished: {x['title']}")
            for x in s["tasks"] if x["status"] == "todo" and any(st.get("done") for st in x["steps"])]
    out += [(st.get("t", ""), f"{tid} stashed: {st.get('files', '?')} file(s) in {st.get('dir', '?')} (deck unstash {tid})")
            for tid, st in _stashes().items()]
    out += [(q.get("t", ""), f"{q['id']} queued for the user: {q['string']}") for q in s["queue"] if q["status"] == "waiting"]
    out += [(se.get("since", ""), f"{sid[:8]} held: {se.get('reason', '')}") for sid, se in s["sessions"].items()
            if se.get("status") == "held"]
    return [text for _, text in sorted(out, key=lambda x: str(x[0]))]


def loops(a, as_json):
    rows = loops_of(core.state())
    _json(rows) if as_json else print("\n".join(f"  {r}" for r in rows) if rows else "no open loops")
    return 0


# 120 improv "yes, and"

def yesand(a, as_json):
    if not a:
        print("deck yesand TEXT")
        return 2
    s = core.state()
    act = core.active(s)
    out = core.change("task_add", title=" ".join(a))
    print(out + (f"; stay on {act['id']}: the new task waits (its parent is {act['id']})" if act else ""))
    return 0


# 78 replay as a timeline

def timeline_of(s: dict, sid: str) -> list:
    from deck.handoff import spine
    from deck.remember import workset
    ev = [(e["t"], f"{e['kind']} " + " ".join(f"{k}={v}" for k, v in e.items() if k not in ("seq", "t", "kind", "sid", "h")))
          for e in spine.read_all(store.path("journal.jsonl")) if str(e.get("sid", "")).startswith(sid[:8])]
    ev += [(t, f"{'edit' if k == 'e' else 'read'} {f}") for t, k, f, _ in workset.rows_of(sid)]
    ev += [(_run_t(r), f"run {r.get('string')} {'ok' if r.get('ok') else 'FAILED'} {r['id']}")
           for r in s.get("runs", []) if str(r.get("sid") or "")[:8] == sid[:8]]
    return sorted(ev)


def timeline(a, as_json):
    if not a:
        print("deck timeline SID [--n N]")
        return 2
    s = core.state()
    sid = _sid_of(s, a[0])
    rows = timeline_of(s, sid)[-int(_flag(a, "--n", 60)):]
    if as_json:
        _json([{"t": t, "what": w} for t, w in rows])
        return 0
    if not rows:
        print(f"nothing recorded for {sid[:8]}")
        return 0
    prev = None
    for t, w in rows:
        if prev and t - prev > 300:
            print(f"           — {(t - prev) / 60:.0f} min quiet —")
        print(f"  {_t.strftime('%H:%M:%S', _t.localtime(t))} {w}")
        prev = t
    return 0


# 26 quarantine

def quarantined(runs: list, n: int) -> list:
    by: dict = {}
    for r in sorted(runs, key=_run_t):
        if r.get("sid"):
            by.setdefault(str(r["sid"])[:8], []).append(bool(r.get("ok")))
    return [sid for sid, oks in by.items() if len(oks) >= n and not any(oks[-n:])]


def quarantine(a, as_json):
    sids = quarantined(core.state().get("runs", []), int(_flag(a, "--n", 3)))
    if as_json:
        _json(sids)
        return 0
    if not sids:
        print("no session is failing run after run")
        return 0
    for sid in sids:
        line = f"git worktree add ../wt-{sid} && cd ../wt-{sid}"
        if os.name == "nt":  # Windows PowerShell 5.1 has no &&
            from deck.fix import winlint
            line = winlint.ps(line)
        print(f"  {sid}: last runs all failed; work in a worktree until one passes: {line}")
    return 0


# 48 inflation of notes

def inflation(a, as_json):
    from deck.remember import memory
    s = core.state()
    cap = int(_flag(a, "--cap", 12))
    st = memory.stats()
    tags: dict = {}
    for k in memory.live_keys(s):
        for tg in s["notes"][k].get("tags") or []:
            tags.setdefault(tg, []).append(k)
    over = {tg: sorted(ks, key=lambda k: (st.get(k, {}).get("used", 0), st.get(k, {}).get("shown", 0)))
            for tg, ks in tags.items() if len(ks) > cap}
    if as_json:
        _json({tg: {"notes": len(ks), "least_used": ks[:5]} for tg, ks in over.items()})
        return 0
    if not over:
        print(f"no tag holds more than {cap} notes")
        return 0
    for tg, ks in sorted(over.items(), key=lambda kv: -len(kv[1])):
        print(f"  {tg}: {len(ks)} notes (cap {cap}); merge or retire the least used: {', '.join(ks[:5])}")
    return 0


# 154 do-nothing tasks

def _check_wait(tid: str, w: dict) -> bool:
    try:
        return subprocess.run(w["cmd"], shell=True, cwd=w.get("cwd") or None, capture_output=True,
                              timeout=60).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def waitfor(a, as_json):
    p = store.path("waits.json")
    waits = store._read_json(p, {})
    if len(a) >= 2:
        s = core.state()
        tid = next((x["id"] for x in s["tasks"] if x["id"].lower() == a[0].lower()), "")
        if not tid:
            print(f"no task {a[0]}")
            return 2
        waits[tid] = {"cmd": " ".join(a[1:]), "cwd": os.getcwd(), "t": round(_t.time())}
        store._write_json(p, waits)
    done, still = [], []
    from deck.commands.done import gate
    why: dict = {}
    was, left = {t["id"]: t for t in core.state()["tasks"]}, {}

    def now(tid):  # a check takes up to a minute: a sync in that time may have renumbered the task, here and in the file
        return core.still(was[tid])[0] if tid in was else tid
    for old, w in waits.items():
        no = w["cmd"] if not _check_wait(old, w) else gate(core.state(), now(old), lambda x: None)[1]
        tid = now(old)
        if not no:
            core.change("task_done", tid=tid, note=f"waited for: {w['cmd']}")
            done.append(tid)
        else:
            left[tid], why[tid] = w, no
            still.append(tid)
    store._write_json(p, left)
    if as_json:
        _json({"done": done, "waiting": still})
    elif not done and not still:
        print("no task waits on a condition (deck waitfor ID CMD)")
    else:
        for tid in done:
            print(f"  {tid} done: its condition holds")
        for tid in still:
            print(f"  {tid} still waits: {why[tid]}")
    return 0


# ---- round ten ----

def _all_rows(since: float) -> dict:
    from deck.remember import workset
    return {sid: [r for r in workset.rows_of(sid) if r[0] >= since] for sid in workset.sessions()}


# 18 TCAS

def tcas_of(rows_by: dict) -> list:
    files: dict = {}
    for sid, rows in rows_by.items():
        for _, k, f, _ in rows:
            x = files.setdefault(f, {})
            x[sid[:8]] = x.get(sid[:8], "") + k
    return [{"file": f, "sessions": sorted(x), "both_edit": sum("e" in v for v in x.values()) >= 2}
            for f, x in sorted(files.items()) if len(x) >= 2]


def tcas(a, as_json):
    m = float(_flag(a, "--min", 10))
    rows = tcas_of(_all_rows(_t.time() - m * 60))
    if as_json:
        _json(rows)
        return 0
    if not rows:
        print(f"no file shared by two sessions in {m:g} min")
        return 0
    for r in rows:
        print(f"  {r['file']}: {', '.join(r['sessions'])}" + ("  <- both edit it: one takes the slot or a claim"
                                                             if r["both_edit"] else "  traffic: tell the other before editing"))
    return 0


# 29 dose limits

def dose(a, as_json):
    from deck.remember import workset
    if not a:
        print("deck dose SID [--cap KB]")
        return 2
    cap = float(_flag(a, "--cap", 400)) * 1024
    sid = next((k for k in workset.sessions() if k.startswith(a[0][:8])), a[0])
    hours: dict = {}
    for t, k, _, size in workset.rows_of(sid):
        if k != "e":
            h = _t.strftime("%Y-%m-%d %H:00", _t.localtime(t))
            hours[h] = hours.get(h, 0) + int(size or 0)
    if as_json:
        _json({"hours": hours, "cap": cap})
        return 0
    if not hours:
        print(f"no reads recorded for {sid[:8]}")
        return 0
    for h, b in sorted(hours.items()):
        print(f"  {h}  {b / 1024:>8.0f} KB" + ("  <- over the dose: trim, or read a smaller range" if b > cap else ""))
    return 0


# 33 stigmergy

def trails_of(s: dict, now: float, half_life_days: float = 30) -> list:
    glow: dict = {}
    for k, n in s["notes"].items():
        if not k.startswith("episode-"):
            continue
        m = re.search(r"files: ([^|\n]+)", n["text"])
        age = max(0.0, (now - _secs(n.get("t", ""))) / 86400) if _secs(n.get("t", "")) else 0.0
        for f in (m.group(1).split(", ") if m else []):
            f = f.strip()
            if f:
                glow[f] = glow.get(f, 0.0) + 0.5 ** (age / half_life_days)
    return sorted(((round(g, 2), f) for f, g in glow.items()), reverse=True)


def trails(a, as_json):
    rows = trails_of(core.state(), _t.time())[:int(_flag(a, "--top", 15))]
    if as_json:
        _json([{"file": f, "glow": g} for g, f in rows])
        return 0
    if not rows:
        print("no trails yet: finished tasks that name their files lay them")
        return 0
    for g, f in rows:
        print(f"  {g:>5.2f} {'*' * max(1, min(20, round(g * 4)))} {f}" + ("  (fading)" if g < 0.25 else ""))
    return 0


# 35 circadian rhythm

def circadian_hours(log: list, since: float) -> list:
    hours = [0] * 24
    for x in log:
        ts = _secs(x.get("t", ""))
        if x.get("who") == "max" and ts >= since:
            hours[_t.localtime(ts).tm_hour] += 1
    return hours


def circadian(a, as_json):
    hours = circadian_hours(core.state()["log"], _since(a, 28))
    top = max(hours)
    awake = [h for h, n in enumerate(hours) if top and n >= top * 0.1]
    if as_json:
        _json({"hours": hours, "warm_from": awake[0] if awake else None, "cool_after": awake[-1] if awake else None})
        return 0
    if not top:
        print("no lines by the user in the log yet")
        return 0
    for h, n in enumerate(hours):
        if n:
            print(f"  {h:02d}:00 {'█' * max(1, round(20 * n / top))} {n}")
    print(f"warm the pool from {awake[0]:02d}:00; let it cool after {awake[-1] + 1:02d}:00")
    return 0


# 42 bounties

def bounty(a, as_json):
    from deck.base.extras import _max_only
    p = store.path("bounties.json")
    b = store._read_json(p, {})
    if len(a) >= 2:
        if _max_only("bounty"):
            return 1
        tid = a[0].upper()
        b[tid] = float(a[1])
        if not b[tid]:
            b.pop(tid)
        store._write_json(p, b)
        print(f"{tid} bounty {float(a[1]):g}")
        return 0
    return bounties(a, as_json)


def bounties(a, as_json):
    b = store._read_json(store.path("bounties.json"), {})
    ready = [x for x in core.state()["tasks"] if x["status"] == "todo"]
    rows = sorted(({"id": x["id"], "title": x["title"], "bounty": b.get(x["id"], 0)} for x in ready),
                  key=lambda r: -r["bounty"])
    if as_json:
        _json(rows)
        return 0
    if not rows:
        print("no ready tasks")
        return 0
    for r in rows:
        print(f"  {r['bounty']:>6g}  {r['id']} {r['title']}")
    print(f"an idle worker takes {rows[0]['id']} (deck start {rows[0]['id']})")
    return 0


# 50 comparative advantage

def advantage_of(rows: list) -> dict:
    from deck.sessions import ledger
    cell: dict = {}
    for r in rows:
        g = ledger.right(r)
        if g is not None and r.get("model") and r.get("kind"):
            c = cell.setdefault((r["model"], r["kind"]), [0, 0.0])
            c[0] += 1
            c[1] += g
    rate = {k: v[1] / v[0] for k, v in cell.items() if v[0] >= 3}
    mean = {}
    for (m, _), v in rate.items():
        mean.setdefault(m, []).append(v)
    mean = {m: sum(v) / len(v) for m, v in mean.items()}
    out = {}
    for kind in sorted({k for _, k in rate}):
        here = {m: v for (m, k), v in rate.items() if k == kind}
        if len(here) < 2:
            continue
        edge = {m: v / mean[m] if mean[m] else 0.0 for m, v in here.items()}
        out[kind] = {"comparative": max(edge, key=edge.get), "absolute": max(here, key=here.get),
                     "rates": {m: round(v, 2) for m, v in here.items()}}
    return out


def advantage(a, as_json):
    from deck.sessions import ledger
    since = _since(a, 30)
    tab = advantage_of([r for r in ledger.rows() if float(r.get("ts") or 0) >= since])
    if as_json:
        _json(tab)
        return 0
    if not tab:
        print("not enough graded rows: two models with 3+ graded tasks of the same kind")
        return 0
    for kind, x in tab.items():
        print(f"  {kind:<12} -> {x['comparative']}" + (f" (absolute best {x['absolute']}, but its edge is smaller)"
                                                      if x["absolute"] != x["comparative"] else ""))
    return 0


# 68 owners

def owner_of(rules_: list, f: str) -> str:
    import fnmatch
    return next((who for glob, who in reversed(rules_) if fnmatch.fnmatch(f, glob) or fnmatch.fnmatch(f, "*/" + glob)), "")


def owners(a, as_json):
    from deck.base.extras import _max_only
    p = store.path("owners.json")
    rs = store._read_json(p, [])
    if len(a) >= 2:
        if _max_only("owners"):
            return 1
        rs = [r for r in rs if r[0] != a[0]] + [[a[0], a[1]]]
        store._write_json(p, rs)
        print(f"{a[0]} owned by {a[1]}")
        return 0
    if a:
        who = owner_of(rs, a[0])
        _json({"file": a[0], "owner": who}) if as_json else print(f"{a[0]}: {who or 'nobody owns it'}")
        return 0
    _json(rs) if as_json else print("\n".join(f"  {g:<30} {w}" for g, w in rs) if rs else "no owners (deck owners GLOB WHO)")
    return 0


# 87 interlibrary loan

def loan(a, as_json):
    if not a:
        print("deck loan DIR [--tag T]")
        return 2
    other = store._read_json(os.path.join(os.path.expanduser(a[0]), "state.json"), None)
    if not isinstance(other, dict) or not isinstance(other.get("notes"), dict):
        print(f"no Deck state in {a[0]}")
        return 2
    tag = _flag(a, "--tag", "")
    rows = {k: n["text"] for k, n in other["notes"].items() if not tag or tag in (n.get("tags") or [])}
    if as_json:
        _json(rows)
        return 0
    print(f"{len(rows)} note(s) on loan from {a[0]} (read-only; deck note KEY TEXT keeps one here):")
    for k, v in rows.items():
        print(f"  {k}: {v[:120]}")
    return 0


# 114 places call

def places(a, as_json):
    from deck.remember import workset
    s = core.state()
    task = core.active(s) if not a else next((x for x in s["tasks"] if x["id"].lower() == a[0].lower()), None)
    if not task:
        print("no such task")
        return 2
    now = _t.time()
    busy = []
    for sid, se in s["sessions"].items():
        if se.get("task") == task["id"] and se.get("status") == "working":
            last = max((r[0] for r in workset.rows_of(sid)), default=0)
            if now - last < 120:
                busy.append(sid[:8])
    if as_json:
        _json({"task": task["id"], "busy": busy})
    else:
        print(f"{task['id']}: " + (f"waiting on {', '.join(busy)} (active in the last 2 min)" if busy
                                   else "every session is idle: places, go"))
    return 1 if busy else 0


# 130 family meal

def chores_of(s: dict) -> list:
    from deck.see import insight
    from deck.remember import memory
    out = [f"weed note {k} (shown, never opened)" for k in insight.weed(s)[:5]]
    out += [f"dead letter {r['string']}: read {r['log']}" for r in dead_letters(s.get("runs", []), 3)]
    tags: dict = {}
    for k in memory.live_keys(s):
        for tg in s["notes"][k].get("tags") or []:
            tags[tg] = tags.get(tg, 0) + 1
    out += [f"tag {tg} holds {n} notes: deck inflation" for tg, n in tags.items() if n > 12]
    out += [f"rule broken: {r} (deck rules)" for r, ok in rules_check(s) if not ok]
    return out


def chores(a, as_json):
    s = core.state()
    rows = chores_of(s)
    from deck.interfaces import control
    waits = control.needs_you(s)
    if as_json:
        _json({"chores": rows, "work_waits": bool(waits)})
        return 0
    if waits:
        print(f"{len(waits)} thing(s) wait on the user first (deck inbox); chores after:")
    print("\n".join(f"  {r}" for r in rows) if rows else "no chores: the kitchen is clean")
    return 0


# 140 sleep consolidation: near duplicates

def dupes_of(s: dict, least: float) -> list:
    from deck.remember import memory
    keys = [k for k in memory.live_keys(s) if not k.startswith(("episode-", "decision-"))]
    words = {k: set(re.findall(r"[a-z0-9]{3,}", s["notes"][k]["text"].lower())) for k in keys}
    out = []
    for i, k in enumerate(keys):
        for k2 in keys[i + 1:]:
            u = words[k] | words[k2]
            if len(u) >= 3:
                j = len(words[k] & words[k2]) / len(u)
                if j >= least:
                    out.append((round(j, 2), k, k2))
    return sorted(out, reverse=True)


def dupes(a, as_json):
    rows = dupes_of(core.state(), float(_flag(a, "--min", 0.6)))
    if as_json:
        _json([{"overlap": j, "a": k, "b": k2} for j, k, k2 in rows])
        return 0
    if not rows:
        print("no near-duplicate notes")
        return 0
    for j, k, k2 in rows[:20]:
        print(f"  {j:.0%}  {k} ~ {k2}  (keep one: deck note {k} TEXT, then deck memory archive {k2})")
    return 0


# 139 metacognition

def confidence(a, as_json):
    p = store.path("confidence.json")
    c = store._read_json(p, {})
    if len(a) >= 3:
        lvl = int(a[2])
        if not 1 <= lvl <= 5:
            print("confidence is 1 (a guess) to 5 (proved)")
            return 2
        c.setdefault(a[0].upper(), {})[str(int(a[1]))] = lvl
        store._write_json(p, c)
        print(f"{a[0].upper()} step {a[1]}: confidence {lvl}" + ("; low: get it checked (deck review, or a verify step)"
                                                                 if lvl <= 2 else ""))
        return 0
    low = [{"task": tid, "step": int(n), "level": v} for tid, steps in c.items() for n, v in steps.items() if v <= 2]
    if as_json:
        _json({"all": c, "low": low})
        return 0
    print("\n".join(f"  {x['task']} step {x['step']}: {x['level']}/5, needs a check" for x in low)
          if low else "no step marked low confidence")
    return 0


# 151 wander mode

def wander(a, as_json):
    if not a:
        print("deck wander MIN")
        return 2
    m = float(a[0])
    out = core.change("task_add", title=f"wander {m:g} min: explore, log findings, change nothing",
                      steps=["explore", "log findings (deck log TEXT, deck note KEY TEXT)"])
    tid = out.split()[0]
    core.change("task_timebox", tid=tid, minutes=m)
    print(out + f"; timeboxed {m:g} min, no paths, so any edit is off track")
    return 0


# 57 backpressure

def backpressure(a, as_json):
    n = int(_flag(a, "--n", 5))
    waiting = sum(1 for q in core.state()["queue"] if q["status"] == "waiting")
    full = waiting >= n
    _json({"waiting": waiting, "limit": n, "full": full}) if as_json else \
        print(f"{waiting} string(s) wait for the user (limit {n}): " + ("take nothing new" if full else "take work"))
    return 1 if full else 0


PACE_MAX = 60  # a hook must answer well inside its timeout: one wait is never longer than this


def pace(sid: str) -> float:
    """Pace car (#167, config pace_car seconds, 0 = off): the pre-tool hook waits until N seconds have passed since
    this session's last tool call. Returns the seconds waited."""
    n = min(float(store.config().get("pace_car") or 0), PACE_MAX)
    if n <= 0 or not sid:
        return 0.0
    p = os.path.join(store.home(), "pace", re.sub(r"[^\w-]", "_", sid[:8]))
    try:
        wait = n - (_t.time() - os.path.getmtime(p))
    except OSError:
        wait = 0.0
    if wait > 0:
        _t.sleep(wait)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "a").close()
    os.utime(p)
    return max(0.0, wait)


def pace_car(a, as_json):
    """deck pace [N|off]: Max sets or clears the pace car."""
    cfg = store.config()
    if not a:
        n = float(cfg.get("pace_car") or 0)
        _json({"pace_car": n}) if as_json else print(f"pace car: one tool call per {n:g}s" if n else "pace car: off")
        return 0
    from deck.run import runner
    if runner.is_agent():
        print("deck pace: the user's switch only (it slows every session)")
        return 2
    n = 0.0 if a[0] == "off" else min(float(a[0]), PACE_MAX)
    cfg["pace_car"] = n
    store.save_config(cfg)
    print(f"pace car: one tool call per {n:g}s in every session" if n else "pace car: off")
    return 0


ROTATE_AFTER = 3  # crop rotation: the same session taking a project this many times in a row is told once


def rotation(tid: str, sid: str) -> str:
    """Crop rotation (#208): a session that took a project's last ROTATE_AFTER tasks is told that another session
    taking the next one spreads what is known. A hint only; nothing is refused."""
    s = core.state()
    try:
        project = core._task(s, tid)["project"]
    except KeyError:
        return ""
    if not sid or not project:
        return ""
    p = store.path("rotation.json")
    took = store._read_json(p, {})
    row = (took.get(project, []) + [sid[:8]])[-ROTATE_AFTER:]
    took[project] = row
    store._write_json(p, took)
    others = [k for k, v in s["sessions"].items() if k[:8] != sid[:8] and v.get("status") == "working"]
    if len(row) == ROTATE_AFTER and len(set(row)) == 1 and others:
        return (f"crop rotation: you took {project}'s last {ROTATE_AFTER} tasks; next time let another session "
                f"({others[0][:8]}) take one, so more than one knows {project}")
    return ""


def track(a, as_json):
    """deck track QID: a queued run's tracking number: its status, and its page on the dashboard."""
    if not a:
        print("deck track QID  (the id deck run printed when it queued)")
        return 2
    q = next((x for x in core.state()["queue"] if x["id"] == a[0].upper()), None)
    if q is None:
        print(f"no {a[0]} in the queue")
        return 2
    url = f"http://127.0.0.1:{int(store.config().get('control_port') or 8767)}/q/{q['id']}"
    if as_json:
        _json({**q, "url": url})
        return 0
    print(f"{q['id']} {q['status']}: {q['string']}" + (f" -> {q['result']}" if q.get("result") else ""))
    print(f"page: {url}  (deck control serve; needs a control token)")
    return 0


def role(a, as_json):
    """deck role [SID] chef|sous|prep|off: the brigade; config brigade maps a role to the paths it may edit."""
    sid = a[0] if len(a) > 1 else (os.environ.get("CLAUDE_CODE_SESSION_ID") or os.environ.get("DECK_SESSION") or "")
    if not a or not sid:
        roles = {k[:8]: v["role"] for k, v in core.state()["sessions"].items() if v.get("role")}
        _json(roles) if as_json else print("\n".join(f"{k} {v}" for k, v in roles.items()) or "no roles. deck role "
                                                                                          "[SID] chef|sous|prep")
        return 0
    print(core.change("session_role", sid=sid, role=a[-1]))
    return 0


# ---- wiring: what the brief, doctor, runner and pool read from these ----

def brief_line(s: dict) -> str:
    """One line for the session-start brief, only when something needs looking at."""
    from deck.interfaces import control
    parts = []
    n = len(control.needs_you(s))
    if n:
        parts.append(f"{n} wait on the user (deck inbox)")
    dead = dead_letters(s.get("runs", []), 3)
    if dead:
        parts.append(f"dead letters {', '.join(r['string'] for r in dead[:3])} (deck dlq: read the log before a re-run)")
    broken = [r for r, ok in rules_check(s) if not ok]
    if broken:
        parts.append(f"rule broken: {broken[0]} (deck rules)")
    out = ("Deck: " + "; ".join(parts)) if parts else ""
    from deck.remember import memory
    core_notes = memory.resonant(s)[:3]  # resonance: knowledge recalled across many tasks rides in every brief
    if core_notes:
        out += ("\n" if out else "") + "CORE (recalled across many tasks): " + "; ".join(
            f"{k}: {' '.join(s['notes'][k]['text'].split())[:120]}" for k in core_notes)
    return out


def jidoka(runs: list, name: str, n: int = 3) -> str:
    """Before a string runs: its last n runs all failed? Then say so, with the log to read first (autonomation)."""
    hit = next((r for r in dead_letters(runs, n) if r["string"] == name), None)
    return f"jidoka: the last {n} runs of {name} failed; read {hit['log']} before trusting this one" if hit else ""


def pressure(s: dict) -> tuple:
    """(waiting, limit): strings waiting for Max against the backpressure limit (config backpressure, 10; 0 is off)."""
    limit = int(store.config().get("backpressure", 10) or 0)
    return sum(1 for q in s["queue"] if q["status"] == "waiting"), limit


# ---- round eleven ----

def _task_arg(s: dict, a: list) -> dict | None:
    return core.active(s) if not a or a[0].startswith("--") else \
        next((x for x in s["tasks"] if x["id"].lower() == a[0].lower()), None)


# 69 pre-commit gate

GATE_MARK = "# deck gate hook"


def _hook(top: str, name: str) -> str:
    r = _git(top, "rev-parse", "--git-path", f"hooks/{name}")
    p = r.stdout.strip() if not r.returncode else ""
    return os.path.join(top, p) if p and not os.path.isabs(p) else p


def gatehook(a, as_json):
    from deck.base.extras import _max_only
    if _max_only("gatehook"):
        return 1
    repo = next((x for x in a if not x.startswith("--")), os.getcwd())
    r = _git(repo, "rev-parse", "--show-toplevel")
    if r.returncode:
        print(f"refused: {repo} is not a git repo")
        return 2
    hp = _hook(r.stdout.strip(), "pre-commit")
    old = _tail(hp, 10 ** 6) if os.path.exists(hp) else ""
    if "--off" in a:
        if GATE_MARK in old:
            os.remove(hp)
            print(f"gate hook removed from {hp}")
        else:
            print(f"no deck gate hook in {hp}")
        return 0
    if old and GATE_MARK not in old:
        print(f"refused: {hp} is another pre-commit hook; deck does not overwrite it")
        return 2
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).replace("\\", "/")  # sh turns \\ into \, then C:\actions is a \a escape
    py = __import__("sys").executable.replace("\\", "/")
    os.makedirs(os.path.dirname(hp), exist_ok=True)
    with open(hp, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"#!/bin/sh\n{GATE_MARK}: the active task's gate runs before a commit (git commit --no-verify skips)\n"
                f"exec \"{py}\" -B -c \"import sys; sys.path.insert(0, {root!r}); from deck.work import crossbred; "
                f"sys.exit(crossbred.pre_commit())\"\n")
    os.chmod(hp, 0o755)
    print(f"gate hook in {hp}: a commit runs the active task's gate first")
    return 0


def pre_commit() -> int:
    """git's pre-commit: 1 when the active task's gate fails; 0 when it passes, is queued, or anything goes wrong."""
    try:
        from deck.run import runner
        task = core.active(core.state())
        if not task or not task.get("gate"):
            return 0
        code = runner.run(task["gate"], {}, by="git pre-commit")
        if code == 1:
            print(f"deck: {task['id']}'s gate {task['gate']} fails; the commit is stopped (fix it, or --no-verify)")
            return 1
        return 0
    except Exception as e:  # a broken Deck never blocks git
        from deck.base import errlog
        errlog.note("commit gate", e, quiet=True)
        return 0


# 83 provenance

def provenance(a, as_json):
    if not a:
        print("deck provenance KEY")
        return 2
    s = core.state()
    n = s["notes"].get(a[0])
    if not n:
        print(f"no note {a[0]}")
        return 2
    tasks = [tg.split(":", 1)[1] for tg in n.get("tags") or [] if tg.startswith("task:")]
    born = n.get("born") or (n.get("history") or [{}])[0].get("t") or n.get("t", "")
    if not tasks and born:  # the task that was active when it was born: the last "Tn active" line before then
        act = [re.match(r"(T\d+) active", x["text"]) for x in s["log"] if x["t"] <= born]
        tasks = [m.group(1) for m in act if m][-1:]
    r = {"key": a[0], "born": born, "last": n.get("t", ""), "by": n.get("by", ""), "task": tasks,
         "files": n.get("files", []), "repo": n.get("repo", ""), "versions": len(n.get("history") or []) + 1,
         "tags": n.get("tags") or []}
    if as_json:
        _json(r)
        return 0
    print(f"{a[0]}: born {born or '?'}" + (f" by {r['by']}" if r["by"] else "") + f", {r['versions']} version(s)"
          + (f", last {r['last']}" if r["versions"] > 1 else ""))
    print(f"  task {', '.join(tasks) or '-'}; tags {', '.join(r['tags']) or '-'}")
    if r["files"]:
        print(f"  about {', '.join(r['files'])}" + (f" in {r['repo']}" if r["repo"] else ""))
    return 0


# 86 finding aids

def aids(a, as_json):
    d = next((x for x in a if not x.startswith("--")), os.getcwd())
    r = _git(d, "ls-files")
    if r.returncode:
        print(f"{d} is not a git repo")
        return 2
    hot = {f: g for g, f in trails_of(core.state(), _t.time())}
    groups: dict = {}
    for f in r.stdout.split("\n"):
        if f:
            top = f.split("/", 1)[0] if "/" in f else "."
            groups.setdefault(top, []).append(f)
    rows = []
    for top, files in sorted(groups.items()):
        kinds: dict = {}
        for f in files:
            ext = os.path.splitext(f)[1] or "(none)"
            kinds[ext] = kinds.get(ext, 0) + 1
        last = _git(d, "log", "-1", "--format=%cr", "--", top if top != "." else ":(top,glob)*").stdout.strip()
        warm = max(files, key=lambda f: max((g for h, g in hot.items() if h.endswith(f)), default=0))
        warm_g = max((g for h, g in hot.items() if h.endswith(warm)), default=0)
        rows.append({"folder": top, "files": len(files), "kinds": sorted(kinds, key=lambda k: -kinds[k])[:3],
                     "last_change": last, "hottest": warm if warm_g else ""})
    if as_json:
        _json(rows)
        return 0
    for x in rows:
        print(f"  {x['folder'] + '/' if x['folder'] != '.' else '(top)':<24} {x['files']:>5} files  {' '.join(x['kinds']):<18}"
              f" changed {x['last_change'] or '?'}" + (f"; hottest {x['hottest']}" if x["hottest"] else ""))
    return 0


# 95 red team, 27 second opinion

def _changed(cwd: str) -> str:
    r = _git(cwd, "diff", "--stat", "HEAD")
    return r.stdout.strip() if not r.returncode and r.stdout.strip() else "(no uncommitted change; read the last commits)"


def redteam(a, as_json):
    s = core.state()
    task = _task_arg(s, a)
    if not task:
        print("no such task")
        return 2
    lines = [f"RED TEAM for {task['id']}: {task['title']}",
             "Your job: break this change, not fix it. Write failing tests for edge cases, bad input, concurrency,"
             " and what the steps forgot. Report each break: deck log \"redteam {0}: ...\". Edit only tests.".format(task["id"]),
             f"Paths: {', '.join(task['paths']) or '(any)'}; gate: {task.get('gate') or '(none)'}",
             "Steps: " + "; ".join(st["text"] for st in task["steps"]) if task["steps"] else "Steps: (none written)",
             "Changed now:", _changed(os.getcwd())]
    _json({"prompt": "\n".join(lines)}) if as_json else print("\n".join(lines))
    return 0


def _tail(path: str, n: int = 30) -> str:
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return "".join(f.readlines()[-n:]).rstrip()
    except OSError:
        return "(log not readable here)"


def consult(a, as_json):
    s = core.state()
    task = _task_arg(s, a)
    if not task:
        print("no such task")
        return 2
    fails = [r for r in s.get("runs", []) if not r.get("ok") and r.get("string") == task.get("gate")]
    if not task.get("gate") or not fails:
        print(f"{task['id']} has no failing gate to consult on")
        return 2
    r = sorted(fails, key=_run_t)[-1]
    lines = [f"SECOND OPINION on {task['id']}: {task['title']}",
             "Fix this on your own: do not read the first session's notes or diff; start from the failure below."
             " Use a different model from the one that made it (deck route, or claude --model).",
             f"Gate {task['gate']} failed in run {r['id']}. Last lines of {r.get('log', '?')}:", _tail(r.get("log", ""))]
    _json({"prompt": "\n".join(lines)}) if as_json else print("\n".join(lines))
    return 0


# 121 mise en place

def mise(a, as_json):
    import glob
    from deck.remember import workset
    s = core.state()
    task = _task_arg(s, a)
    if not task:
        print("no such task")
        return 2
    d = _flag(a, "--dir", os.getcwd())
    files: dict = {}
    for p in task["paths"]:
        for f in sorted(glob.glob(os.path.join(glob.escape(d), p), recursive=True))[:10]:
            if os.path.isfile(f):
                files[os.path.relpath(f, d).replace(os.sep, "/")] = "path"
    for sid, se in s["sessions"].items():
        if se.get("task") == task["id"]:
            for _, k, f, _ in workset.rows_of(sid)[-40:]:
                files.setdefault(os.path.relpath(f, d).replace(os.sep, "/") if os.path.isabs(f) else f, "last session" if k == "e" else "read before")
    rows = [{"file": f, "why": w, "bytes": os.path.getsize(os.path.join(d, f)) if os.path.isfile(os.path.join(d, f)) else None}
            for f, w in files.items()]
    if as_json:
        _json(rows)
        return 0
    if not rows:
        print(f"{task['id']} names no paths and no session has worked on it: nothing to lay out")
        return 0
    for r in rows[:25]:
        print(f"  {(str(r['bytes'] // 1024) + ' KB') if r['bytes'] is not None else '  gone':>7}  {r['file']}  ({r['why']})")
    total = sum(r["bytes"] or 0 for r in rows)
    print(f"{len(rows)} file(s), {total // 1024} KB: read the small ones whole, the big ones by range")
    return 0


# 137 attention residue

def residue_of(s: dict) -> dict | None:
    act = core.active(s)
    for x in reversed(s["log"]):
        m = re.match(r"(T\d+) (active|parked|done)", x["text"])
        if m and (not act or m.group(1) != act["id"]):
            task = next((y for y in s["tasks"] if y["id"] == m.group(1)), None)
            if task:
                undone = [st["text"] for st in task["steps"] if not st.get("done")]
                said = [y["text"] for y in s["log"] if re.search(rf"\b{task['id']}\b", y["text"])][-2:]
                return {"id": task["id"], "title": task["title"], "status": task["status"], "open_steps": undone,
                        "last": said, "stashed": task["id"] in _stashes()}
    return None


def residue(a, as_json):
    r = residue_of(core.state())
    if as_json:
        _json(r)
        return 0
    if not r:
        print("no earlier task to leave behind")
        return 0
    print(f"last task: {r['id']} {r['title']} ({r['status']})" + ("; its diff is stashed" if r["stashed"] else ""))
    if r["open_steps"]:
        print(f"  stopped before: {r['open_steps'][0]}" + (f" (+{len(r['open_steps']) - 1} more)" if len(r["open_steps"]) > 1 else ""))
    for x in r["last"]:
        print(f"  {x[:120]}")
    print("set it down: it is recorded; the next task starts clean")
    return 0


# 71 fog of war

def _imports(path: str) -> set:
    import ast
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            tree = ast.parse(f.read())
    except (OSError, SyntaxError, ValueError):
        return set()
    out = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            out |= {x.name for x in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module and not n.level:
            out.add(n.module)
            out |= {f"{n.module}.{x.name}" for x in n.names}
    return out


def fog_of(d: str, paths: list) -> dict:
    import glob
    rel = lambda f: os.path.relpath(f, d).replace(os.sep, "/")  # noqa: E731  task paths use "/" on every OS
    py = [rel(f) for f in glob.glob(os.path.join(glob.escape(d), "**", "*.py"), recursive=True)
          if "/." not in f.replace(os.sep, "/") and "__pycache__" not in f]
    mod = {f[:-3].replace("/", ".").removesuffix(".__init__"): f for f in py}
    inside = {rel(f) for p in paths for f in glob.glob(os.path.join(glob.escape(d), p), recursive=True) if f.endswith(".py")}
    seen = set(inside)
    for f in inside:  # what the task's files import
        seen |= {mod[m] for m in _imports(os.path.join(d, f)) if m in mod}
    names = {m for m, f in mod.items() if f in inside}
    for f in py:  # what imports the task's files
        if f not in seen and _imports(os.path.join(d, f)) & names:
            seen.add(f)
    return {"task": sorted(inside), "near": sorted(seen - inside), "fog": len(py) - len(seen)}


def fog(a, as_json):
    s = core.state()
    task = _task_arg(s, a)
    if not task or not task["paths"]:
        print("the task needs paths for a map (deck task paths ID GLOB...)")
        return 2
    r = fog_of(_flag(a, "--dir", os.getcwd()), task["paths"])
    if as_json:
        _json(r)
        return 0
    print(f"{task['id']}: {len(r['task'])} file(s) in its paths, {len(r['near'])} one import away, {r['fog']} in the fog")
    for f in r["near"]:
        print(f"  near {f}")
    return 0


# ---- round fourteen ----

# 8 SMED: changeover time

def smed_rows(events: list, rows_of) -> list:
    out = []
    for e in events:
        if e.get("kind") != "rebirth":
            continue
        new = str(e.get("sid", ""))
        edits = [t for t, k, _, _ in rows_of(new) if k == "e" and t >= e["t"]]
        out.append({"was": e.get("was", "?"), "new": new[:8], "t": e["t"],
                    "min": round((edits[0] - e["t"]) / 60, 1) if edits else None})
    return out


def smed(a, as_json):
    from deck.handoff import spine
    from deck.remember import workset
    full = {k[:8]: k for k in workset.sessions()}
    rows = smed_rows(spine.read_all(store.path("journal.jsonl")),
                     lambda sid: workset.rows_of(full.get(sid[:8], sid)))[-int(_flag(a, "--n", 20)):]
    if as_json:
        _json(rows)
        return 0
    if not rows:
        print("no rebirths in the journal yet")
        return 0
    for r in rows:
        print(f"  {_t.strftime('%m-%d %H:%M', _t.localtime(r['t']))} {r['was']} -> {r['new']}: "
              + (f"first edit after {r['min']:g} min" if r["min"] is not None else "no edit yet"))
    got = sorted(r["min"] for r in rows if r["min"] is not None)
    if got:
        print(f"median changeover {got[len(got) // 2]:g} min over {len(got)}: the card and handoff are the setup to shorten")
    return 0


# 100 mission command

def widen(a, as_json):
    from deck.run import runner
    glob = next((x for x in a if not x.startswith("--")), "")
    if not glob:
        print("deck widen GLOB [--why W]")
        return 2
    s = core.state()
    task = core.session_task(s, _sid()) or core.active(s)
    if not task:
        print("no task to widen")
        return 2
    p = store.path("widened.json")
    done = store._read_json(p, {})
    who = _sid()[:8] or "max"
    if runner.is_agent() and who in done.get(task["id"], []):
        print(f"{task['id']}: this session widened it once already; ask the user (deck appeal TEXT)")
        return 1
    why = _flag(a, "--why", "") or "no reason given"
    out = core.change("task_edit", tid=task["id"], paths=list(dict.fromkeys(task["paths"] + [glob])))
    core.change("log_add", who=who, text=f"mission command: {who} widened {task['id']} by {glob}: {why}")
    done.setdefault(task["id"], []).append(who)
    store._write_json(p, done)
    print(f"{out}: paths now {', '.join(task['paths'] + [glob])} (logged; once per task for a session)")
    return 0


# 115 rests

def rest(a, as_json):
    from deck.work import autopilot
    from deck.base.extras import _max_only
    if len(a) < 2 or not re.fullmatch(r"\d{1,2}:\d{2}", a[0]) or not re.fullmatch(r"\d+", a[1]):
        print("deck rest HH:MM MIN [WHY]")
        return 2
    if _max_only("rest"):
        return 1
    h, m = map(int, a[0].split(":"))
    end = (h * 60 + m + int(a[1])) % 1440
    why = " ".join(a[2:]) or "The user reviewing"
    start = autopilot.parse_when(f"at {a[0]}")
    p1 = core.change("plan_add", when=f"at {a[0]}", cond=start, then=f"andon rest: {why}", who="max", surface="cli")
    until = f"{end // 60:02d}:{end % 60:02d}"
    p2 = core.change("plan_add", when=f"at {until}", cond={"kind": "at", "epoch": start["epoch"] + int(a[1]) * 60},
                     then="clear the andon", who="max", surface="cli")
    print(f"rest {a[0]}-{until}: the line stops ({p1}) and clears itself ({p2}); deck when list shows both")
    return 0


# ---- round fifteen ----

# 80 new game plus

def again(a, as_json):
    if not a:
        print("deck again ID [TITLE]")
        return 2
    s = core.state()
    old = next((x for x in s["tasks"] if x["id"].lower() == a[0].lower()), None)
    if not old:
        print(f"no task {a[0]}")
        return 2
    steps = [{k: v for k, v in st.items() if k in ("text", "run", "expect", "verify", "boss")} for st in old["steps"]]
    out = core.change("task_add", title=" ".join(a[1:]) or old["title"], project=old["project"], paths=old["paths"],
                      steps=steps, flow=old.get("flow", ""))
    tid = out.split()[0]
    if old.get("gate"):
        core.change("task_gate", tid=tid, string=old["gate"])
    if isinstance(old.get("timebox"), dict) and old["timebox"].get("min"):
        core.change("task_timebox", tid=tid, minutes=float(old["timebox"]["min"]))
    print(out + f"; from {old['id']}: {len(steps)} steps as they ended, paths, gate" + (" and timebox" if old.get("timebox") else ""))
    return 0


# 37 mutation and selection for flows

def flowfit_of(s: dict) -> dict:
    out: dict = {}
    for x in s["tasks"]:
        if x["status"] != "done" or not x.get("flow"):
            continue
        took = _secs(x.get("finished", "")) - _secs(x.get("created", ""))
        fails = sum(1 for r in s.get("runs", []) if x.get("gate") and r.get("string") == x["gate"] and not r.get("ok")
                    and _secs(x.get("created", "")) <= _run_t(r) <= _secs(x.get("finished", "")))
        sig = tuple(st["text"] for st in x["steps"])
        v = out.setdefault(x["flow"], {}).setdefault(sig, {"n": 0, "secs": 0.0, "fails": 0})
        v["n"] += 1
        v["secs"] += max(0.0, took)
        v["fails"] += fails
    return out


def flowfit(a, as_json):
    tab = flowfit_of(core.state())
    rows = {}
    for flow, variants in tab.items():
        ranked = sorted(variants.items(), key=lambda kv: (kv[1]["fails"] / kv[1]["n"], kv[1]["secs"] / kv[1]["n"]))
        rows[flow] = [{"steps": list(sig), "tasks": v["n"], "mean_min": round(v["secs"] / v["n"] / 60, 1),
                       "gate_fails": v["fails"]} for sig, v in ranked]
    if as_json:
        _json(rows)
        return 0
    if not rows:
        print("no finished tasks made from a flow yet")
        return 0
    for flow, vs in rows.items():
        print(f"{flow}: {len(vs)} variant(s)")
        for i, v in enumerate(vs):
            print(f"  {'survives' if i == 0 else 'loses   '} {v['tasks']} task(s), {v['mean_min']:g} min, "
                  f"{v['gate_fails']} gate fail(s): {' / '.join(v['steps'])[:160]}")
    return 0


COMMANDS = {"blackbox": blackbox, "goaround": goaround, "stash": stash, "unstash": unstash, "blame": blame,
            "quests": quests, "ooda": ooda, "score": score, "expo": expo, "phase": phase,
            "nottodo": nottodo, "film": film, "shrinkage": shrinkage, "antifragile": antifragile,
            "vitals": vitals, "metabolism": metabolism, "fatigue": fatigue, "forecast": forecast, "balance": balance,
            "why": why, "dlq": dlq, "rules": rules, "loops": loops, "yesand": yesand, "timeline": timeline,
            "quarantine": quarantine, "inflation": inflation, "waitfor": waitfor,
            "tcas": tcas, "dose": dose, "trails": trails, "circadian": circadian, "bounty": bounty, "bounties": bounties,
            "advantage": advantage, "owners": owners, "loan": loan, "places": places, "chores": chores, "dupes": dupes,
            "confidence": confidence, "wander": wander, "backpressure": backpressure,
            "gatehook": gatehook, "provenance": provenance, "aids": aids, "redteam": redteam, "consult": consult,
            "mise": mise, "residue": residue, "fog": fog, "smed": smed, "widen": widen, "rest": rest,
            "again": again, "flowfit": flowfit, "pace": pace_car,
            "track": track, "role": role}
