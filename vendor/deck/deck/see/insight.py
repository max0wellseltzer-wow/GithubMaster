"""Reading the state the way other trades read theirs. Pure code over state.json: no model, no tokens.

standup    (agile) since N hours: done, active, decided, handed off, and what blocks (held sessions, the andon,
           strings waiting for Max, failed runs, tasks waiting on others, broken strings).
pulse      (kanban flow metrics) lead time, throughput, work in progress, Little's law (WIP / throughput = how
           long the open work takes at this pace), aging work, blown timeboxes, run health.
premortem  (Gary Klein) before a task starts: imagine it failed, and list the likely whys from what Deck already
           knows: similar episodes, failures in the log, strings that break, decisions that bind, missing guards.
ready      (Make / topological order) which tasks can start now, most unblocking first.
"""
import contextlib
import os
import re
import statistics
import time

from deck.base import core, errlog, store
from deck.work import guard
from deck.handoff import library

FAIL_WORDS = re.compile(r"\b(fail\w*|error\w*|broke\w*|revert\w*|held|drift|blocked|wrong|regress\w*|crash\w*|"
                        r"timed? ?out|rollback|ANDON)\b", re.I)


def _cut(hours: float) -> str:
    # clamped at the epoch: Windows gmtime refuses a negative time (days=1e6 means "all of it")
    return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(max(0.0, time.time() - hours * 3600)))


def _run_stamp(r: dict) -> str:
    """When a run began, as Deck writes a time (UTC); "" when its id does not say."""
    at = guard._run_time(r)
    return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(at)) if at > 0 else ""


def standup(s: dict, hours: float = 24) -> dict:
    cut = _cut(hours)
    a = core.active(s)
    nxt = core.next_step(a) if a else None
    blockers = []
    if s.get("andon"):
        blockers.append(f"ANDON: line stopped by {s['andon']['who']}: {s['andon']['text']}")
    for sid, se in s["sessions"].items():
        if se.get("status") == "held" and not str(se.get("reason", "")).startswith("andon:"):
            blockers.append(f"session {se.get('label') or sid[:8]} held: {se.get('reason', '')}")
    wq = [q for q in s["queue"] if q["status"] == "waiting"]
    if wq:
        blockers.append(f"{len(wq)} string(s) wait for the user: " + ", ".join(q["string"] for q in wq[:5]))
    for t in s["tasks"]:
        if t["status"] != "done" and t["project"] == s["focus"] and core.blockers(s, t):
            blockers.append(f"{t['id']} waits for {', '.join(core.blockers(s, t))}")
    for n, _, _, _, v in guard.flaky(s):
        if v == "broken":
            blockers.append(f"string {n} is broken (its last 3 runs failed)")
    failed = [r for r in s.get("runs", []) if not r.get("ok") and _run_stamp(r) >= cut]
    return {
        "since": cut, "hours": hours,
        "done": [f"{t['id']} {t['title']}" for t in s["tasks"] if t["status"] == "done" and (t.get("finished") or "") >= cut],
        "active": ({"id": a["id"], "title": a["title"], "steps_done": sum(x["done"] for x in a["steps"]),
                    "steps": len(a["steps"]), "next": nxt[1]["text"] if nxt else None} if a else None),
        "decided": [f"{d['id']} {d['text']}" for d in s.get("decisions", []) if d.get("t", "") >= cut and not d.get("revoked")],
        "handoffs": [f"{x['who']}: {x['text'][len('handoff '):]}" for x in s["log"]
                     if x["t"] >= cut and x["text"].startswith("handoff ")],
        "failed_runs": [f"{r['string']} by {r.get('by', '?')} ({r.get('log', '')})" for r in failed],
        "blockers": blockers,
        "log_lines": sum(x["t"] >= cut for x in s["log"]),
    }


def standup_text(r: dict) -> str:
    out = [f"STANDUP since {r['since']} UTC ({r['hours']:g} h, {r['log_lines']} log lines)"]
    out.append("DONE: " + ("; ".join(r["done"]) if r["done"] else "nothing finished"))
    a = r["active"]
    out.append(f"NOW: {a['id']} {a['title']} [{a['steps_done']}/{a['steps']}]" + (f", next: {a['next']}" if a["next"] else "")
               if a else "NOW: no active task")
    for k, label in (("decided", "DECIDED"), ("handoffs", "HANDOFFS"), ("failed_runs", "FAILED RUNS")):
        if r[k]:
            out.append(f"{label}:")
            out += ["  " + x[:140] for x in r[k][-6:]]
    out.append("BLOCKERS: " + ("none" if not r["blockers"] else ""))
    out += ["  " + x[:140] for x in r["blockers"]]
    return "\n".join(out)


def _mins(a: str, b: str) -> float:
    return core.minutes_since(a, b)


def pulse(s: dict, now: str | None = None) -> dict:
    now = now or store.now()
    done = [t for t in s["tasks"] if t["status"] == "done" and t.get("finished") and t.get("created")]
    lead = sorted(_mins(t["created"], t["finished"]) / 60 for t in done)
    wk = [t for t in done if _mins(t["finished"], now) <= 7 * 1440]
    mo = [t for t in done if _mins(t["finished"], now) <= 28 * 1440]
    per_day = len(mo) / 28 if mo else 0.0
    wip = [t for t in s["tasks"] if t["status"] != "done"]
    aging = sorted(((round(_mins(t.get("created", now), now) / 1440, 1), t["id"], t["title"]) for t in wip), reverse=True)
    over = []
    for t in wip:
        tb = t.get("timebox")
        if tb and _mins(tb["from"], now) > tb["min"]:
            over.append(f"{t['id']} {_mins(tb['from'], now):.0f}/{tb['min']:g} min")
    runs = s.get("runs", [])
    return {
        "done": len(done), "lead_hours_median": round(statistics.median(lead), 1) if lead else None,
        "lead_hours_p85": round(lead[min(len(lead) - 1, int(len(lead) * 0.85))], 1) if lead else None,
        "done_7d": len(wk), "per_day_28d": round(per_day, 2), "wip": len(wip),
        "littles_law_days": round(len(wip) / per_day, 1) if per_day else None,
        "oldest": [f"{i} {d}d {ti[:60]}" for d, i, ti in aging[:3]], "timebox_over": over,
        "run_pass": round(sum(bool(r.get("ok")) for r in runs) / len(runs), 2) if runs else None,
        "strings": [f"{n} {v} ({k} runs, {int(f * 100)}% fail, {int(fl * 100)}% flips)"
                    for n, k, f, fl, v in guard.flaky(s) if v != "steady"],
    }


def pulse_text(r: dict) -> str:
    out = ["PULSE (flow, as a kanban board reads it)"]
    out.append(f"done {r['done']} | lead time median {r['lead_hours_median']} h, 85% within {r['lead_hours_p85']} h"
               if r["lead_hours_median"] is not None else f"done {r['done']} | no lead times yet")
    out.append(f"throughput {r['done_7d']} in 7 days, {r['per_day_28d']}/day over 28 | WIP {r['wip']}"
               + (f" | Little's law: open work clears in ~{r['littles_law_days']} days at this pace"
                  if r["littles_law_days"] is not None else ""))
    if r["oldest"]:
        out.append("oldest open: " + "; ".join(r["oldest"]))
    if r["timebox_over"]:
        out.append("over timebox: " + "; ".join(r["timebox_over"]))
    if r["run_pass"] is not None:
        out.append(f"runs passing: {int(r['run_pass'] * 100)}%")
    out += ["string " + x for x in r["strings"]]
    return "\n".join(out)


def premortem(s: dict, task: dict) -> list:
    """(weight, why) the task may fail, strongest first. Weight 3 = seen before, 2 = structural, 1 = watch."""
    from deck.remember import memory
    q = " ".join([task["title"]] + [x["text"] for x in task.get("steps", [])])
    risks = []
    for _, k in memory.rank(s, q, 3, exclude=(f"episode-{task['id']}",), tag="episode"):
        text = s["notes"][k]["text"]
        bad = FAIL_WORDS.findall(text)
        risks.append((3 if bad else 1, f"like {k}" + (f" which met: {', '.join(sorted(set(b.lower() for b in bad)))[:80]}"
                                                     if bad else "") + f" — deck get {k}"))
    fails = [x for x in s["log"] if FAIL_WORDS.search(x["text"])]
    for _, i in library.matching([x["text"] for x in fails], q)[:3]:
        risks.append((3, f"the log says ({fails[i]['t'][:10]}): {fails[i]['text'][:110]}"))
    named = [x.get("run") for x in task.get("steps", []) if x.get("run")] + ([task["gate"]] if task.get("gate") else [])
    health = {n: v for n, _, _, _, v in guard.flaky(s, least=2)}
    for n in dict.fromkeys(named):
        if health.get(n) in ("broken", "flaky", "shaky"):
            risks.append((3, f"string {n} is {health[n]}: its result may not mean what it says (deck flaky)"))
    waits = core.blockers(s, task)
    if waits:
        risks.append((3, f"it waits for {', '.join(waits)}, not done yet"))
    for d in core.decisions_for(s, task):
        risks.append((1, f"bound by {d['id']}: {d['text'][:100]} (do not reopen)"))
    if not task.get("paths"):
        risks.append((2, "no paths: any edit is in scope, so drift is never caught (deck task paths ID GLOBS)"))
    if not task.get("gate"):
        risks.append((2, "no gate: done is on someone's word (deck gate ID STRING)"))
    if not task.get("steps"):
        risks.append((2, "no steps: nobody can tell how far it is (deck step ID TEXT)"))
    elif len(task["steps"]) > 8:
        risks.append((2, f"{len(task['steps'])} steps: big tasks stall; split it"))
    if not task.get("timebox"):
        risks.append((1, "no timebox: overrun goes unseen (deck timebox ID MIN)"))
    return sorted(risks, key=lambda x: -x[0])


def premortem_text(task: dict, risks: list) -> str:
    out = [f"PREMORTEM {task['id']} {task['title']}: imagine it failed. Likely why:"]
    mark = {3: "!!", 2: "! ", 1: ". "}
    out += [f" {mark[w]} {why}" for w, why in risks] or ["  nothing Deck knows points to a failure"]
    return "\n".join(out)


def ready(s: dict) -> tuple[list, list]:
    """(can start, waiting) open tasks of the focus project. Can-start is ordered by how many tasks wait on it."""
    open_ = [t for t in s["tasks"] if t["status"] != "done" and t["project"] == s["focus"]]
    unlocks = {t["id"]: 0 for t in s["tasks"]}
    for t in s["tasks"]:
        if t["status"] != "done":
            for b in t.get("after") or []:
                seen, todo = set(), [b]
                while todo:  # everything b sits under counts for b
                    x = todo.pop()
                    if x in seen:
                        continue
                    seen.add(x)
                    unlocks[x] = unlocks.get(x, 0) + 1
                    todo += next((y.get("after") or [] for y in s["tasks"] if y["id"] == x), [])
    go = sorted((t for t in open_ if not core.blockers(s, t)), key=lambda t: (t["status"] != "active", -unlocks.get(t["id"], 0), int(t["id"][1:])))
    wait = [t for t in open_ if core.blockers(s, t)]
    return ([(t, unlocks.get(t["id"], 0)) for t in go], [(t, core.blockers(s, t)) for t in wait])


# ---------------- round two ----------------

def aar(s: dict, task: dict, now: str | None = None) -> list:
    """After-action review (military AAR): what was planned, what happened, why the gap, what to keep."""
    now = now or store.now()
    end = task.get("finished") or now
    steps = task.get("steps", [])
    done = [x for x in steps if x["done"]]
    lead = core.minutes_since(task.get("created") or end, end)
    work = core.minutes_since(task.get("started") or task.get("created") or end, end)
    out = [f"AAR {task['id']} {task['title']} ({task['status']})"]
    plan = f"planned: {len(steps)} steps" + (f", timebox {task['timebox']['min']:g} min" if task.get("timebox") else "") \
        + (f", gate {task['gate']}" if task.get("gate") else "") + (f", intent: {task['intent']}" if task.get("intent") else "")
    out.append(plan)
    if task.get("prediction"):
        pr = task["prediction"]
        out.append(f"predicted ({'before' if pr.get('before_start') else 'after'} start, {pr['t'][:10]}): {pr['text']}")
        if "p" in pr or "hit" in pr:
            out.append("forecast: " + (f"p={pr['p']:g}" if "p" in pr else "no p") + ", "
                       + ({True: "came true", False: "did not come true"}.get(pr.get("hit"), "not judged (deck outcome)")))
    if task.get("hindsight"):
        out.append(f"hindsight: it did achieve: {task['hindsight']['text']}")
    out.append(f"happened: {len(done)}/{len(steps)} steps, {work:.0f} min from start ({lead / 60:.1f} h from creation)"
               + (f", reopened {task['reopened']}x" if task.get("reopened") else ""))
    if task.get("timebox"):
        tb = task["timebox"]
        used = core.minutes_since(tb["from"], end)
        out.append(f"timebox: {used:.0f}/{tb['min']:g} min" + (" OVER by " + f"{used - tb['min']:.0f}" if used > tb["min"] else " kept"))
    tid = re.compile(rf"\b{task['id']}\b")
    lines = [x for x in s["log"] if tid.search(x["text"])]
    trouble = [x for x in lines if FAIL_WORDS.search(x["text"])]
    holds = [x for x in s["log"] if "held" in x["text"] and tid.search(x["text"])]
    names = {x.get("run") for x in steps if x.get("run")} | ({task["gate"]} if task.get("gate") else set())
    runs = [r for r in s.get("runs", []) if r.get("string") in names]
    fails = [r for r in runs if not r.get("ok")]
    out.append(f"gap: {len(trouble)} trouble line(s) in the log, {len(holds)} hold(s), "
               f"{len(fails)}/{len(runs)} runs of its strings failed, {len(task.get('handoffs') or [])} handoff(s)")
    out += ["  " + x["text"][:130] for x in trouble[-3:]]
    sp = splits_of(task)
    if sp:
        slow = max(sp, key=lambda x: x[1])
        out.append(f"slowest step: {slow[0]}. {steps[slow[0] - 1]['text'][:80]} ({slow[1]:.0f} min)")
    keep = "kept the timebox" if task.get("timebox") and core.minutes_since(task["timebox"]["from"], end) <= task["timebox"]["min"] else ""
    out.append("keep: " + (", ".join(x for x in (keep, "no failed runs" if runs and not fails else "",
                                                  "no holds" if not holds else "") if x) or "-"))
    return out


def splits_of(task: dict) -> list:
    """[(step number, minutes)] for ticked steps that carry a time (speedrun splits)."""
    prev = task.get("started") or task.get("created")
    out = []
    for i, x in enumerate(task.get("steps", []), 1):
        if x.get("done") and x.get("at"):
            if prev:
                out.append((i, max(core.minutes_since(prev, x["at"]), 0.0)))
            prev = x["at"]
    return out


def splits(s: dict, flow: str) -> list:
    """[(step number, text, median min, best min, runs)] over the tasks made from a flow."""
    per: dict = {}
    texts: dict = {}
    for t in s["tasks"]:
        if t.get("flow") != flow:
            continue
        for n, m in splits_of(t):
            per.setdefault(n, []).append(m)
            texts.setdefault(n, t["steps"][n - 1]["text"])
    return [(n, texts[n], round(statistics.median(v), 1), round(min(v), 1), len(v)) for n, v in sorted(per.items())]


def entropy(s: dict, now: str | None = None) -> dict:
    """Disorder as one number (thermodynamics): every loose end Deck can count, weighted by how much it costs."""
    from deck.remember import memory
    now = now or store.now()
    day = 24 * 60
    parts = {
        "stale queue (>1 day)": sum(q["status"] == "waiting" and core.minutes_since(q.get("t") or now, now) > day for q in s["queue"]),
        "long holds (>1 day)": sum(se.get("status") == "held" and core.minutes_since(se.get("since") or now, now) > day
                                   for se in s["sessions"].values()),
        "open tasks with no steps": sum(t["status"] != "done" and not t["steps"] for t in s["tasks"]),
        "open tasks older than 14 days": sum(t["status"] != "done" and core.minutes_since(t.get("created") or now, now) > 14 * day
                                             for t in s["tasks"]),
        "expired NOTAMs kept": sum(core.expired(n["until"], now) for n in s.get("notams") or []),
        "expired decisions": sum(core.expired(d.get("until", ""), now) and not d.get("revoked") for d in s.get("decisions", [])),
        "near-duplicate notes": len(memory.duplicates(s)),
        "broken strings": sum(v == "broken" for *_, v in guard.flaky(s)),
        "unjoined task deps": sum(bool(core.blockers(s, t)) for t in s["tasks"] if t["status"] == "active"),
    }
    return {"entropy": sum(parts.values()), "parts": {k: v for k, v in parts.items() if v}}


def nearmiss(top: int = 8) -> dict:
    """Refusals grouped by kind and by the file they were about (aviation near-miss reporting)."""
    import json
    rows = []
    try:
        with open(store.path("nearmiss.jsonl"), encoding="utf-8") as f:
            for ln in f:
                try:
                    rows.append(json.loads(ln))
                except ValueError:
                    pass
    except OSError:
        pass
    kinds: dict = {}
    files: dict = {}
    for r in rows:
        w = r.get("why", "")
        k = ("off track" if "outside" in w else "protected" if "protected" in w else "on hold" if "on hold" in w
             else "slot" if "slot" in w else "deck files" if "DECK_HOME" in w or "token" in w else "--yes" if "--yes" in w else "other")
        kinds[k] = kinds.get(k, 0) + 1
        m = re.search(r"deck: (?:off track; )?(\S+) is (?:outside|protected)", w)
        if m:
            files[m.group(1)] = files.get(m.group(1), 0) + 1
    return {"total": len(rows), "kinds": sorted(kinds.items(), key=lambda x: -x[1]),
            "files": sorted(files.items(), key=lambda x: -x[1])[:top]}


def blindspots(s: dict, task: dict, root: str, top: int = 15, limit: int = 5000) -> list:
    """In-scope files that no session on this task (or its episode) ever read or edited: negative space."""
    import os
    from deck.remember import memory
    seen = {f.replace("\\", "/").lstrip("./") for f, _, _ in memory.task_files(s, task["id"], 100000)}
    out = []
    walked = 0
    for d, dirs, fs in os.walk(root):
        dirs[:] = [x for x in dirs if not x.startswith(".") and x not in ("node_modules", "__pycache__", "target", "build", "dist")]
        for f in fs:
            walked += 1
            if walked > limit:
                break
            rel = os.path.relpath(os.path.join(d, f), root).replace("\\", "/")
            if task.get("paths") and not core.in_scope(task, rel, root):
                continue
            if rel not in seen and not any(x.endswith("/" + rel) or rel.endswith("/" + x) for x in seen):
                try:
                    size = os.path.getsize(os.path.join(d, f))
                except OSError:
                    size = 0
                out.append((size, rel))
    return [r for _, r in sorted(out, key=lambda x: -x[0])[:top]]


def state_diff(old: dict, new: dict) -> list:
    """What moved between two copies of the state (a tag and now)."""
    out = []
    ot = {t["id"]: t for t in old.get("tasks", [])}
    for t in new.get("tasks", []):
        o = ot.get(t["id"])
        if not o:
            out.append(f"+ task {t['id']} {t['title']} ({t['status']})")
            continue
        if o["status"] != t["status"]:
            out.append(f"~ task {t['id']} {o['status']} -> {t['status']}")
        d0, d1 = sum(x["done"] for x in o.get("steps", [])), sum(x["done"] for x in t.get("steps", []))
        if d1 != d0 or len(t.get("steps", [])) != len(o.get("steps", [])):
            out.append(f"~ task {t['id']} steps {d0}/{len(o.get('steps', []))} -> {d1}/{len(t.get('steps', []))}")
    for k in set(ot) - {t["id"] for t in new.get("tasks", [])}:
        out.append(f"- task {k}")
    on, nn = old.get("notes", {}), new.get("notes", {})
    out += [f"+ note {k}" for k in sorted(set(nn) - set(on))]
    out += [f"- note {k}" for k in sorted(set(on) - set(nn))]
    out += [f"~ note {k}" for k in sorted(set(on) & set(nn)) if on[k].get("text") != nn[k].get("text")]
    od = {d["id"] for d in old.get("decisions", [])}
    out += [f"+ decision {d['id']}: {d['text'][:80]}" for d in new.get("decisions", []) if d["id"] not in od]
    if old.get("focus") != new.get("focus"):
        out.append(f"~ focus {old.get('focus')} -> {new.get('focus')}")
    last = (old.get("log") or [{}])[-1].get("t", "")
    out.append(f"log +{sum(x['t'] > last for x in new.get('log', []))} lines, rev {old.get('rev')} -> {new.get('rev')}")
    return out


# ---------------- round three ----------------

def setlist(s: dict) -> list:
    """(task, minutes or None, running total or None): the ready tasks in order, as a day's setlist."""
    go, _ = ready(s)
    total, out = 0.0, []
    for t, _ in go:
        m = (t.get("timebox") or {}).get("min")
        if total is not None and m:
            total += m
        elif not m:
            total = None
        out.append((t, m, total))
    return out


def duck(s: dict, text: str) -> list:
    """Rubber duck: the stuck point, said out loud, matched against what Deck knows."""
    from deck.remember import memory
    out = [f"note {k}: {' '.join(s['notes'][k]['text'].split())[:110]}" for _, k in memory.rank(s, text, 3)]
    out += [f"decision {s['decisions'][i]['id']}: {s['decisions'][i]['text'][:110]}"
            for _, i in library.matching([d["text"] for d in s.get("decisions", [])], text)[:2]]
    logs = s["log"]
    out += [f"log {logs[i]['t'][:10]} {logs[i]['who']}: {logs[i]['text'][:110]}"
            for _, i in library.matching([x["text"] for x in logs], text)[:3]]
    try:
        lib = library.find(text, top=2)
        out += ["library " + library.line(e) for e in lib]
    except Exception as e:  # noqa: BLE001 no library yet
        errlog.note("insight library", e, quiet=True)
    return out


def forget_topic(s: dict, words: str) -> list:
    """Live notes about a topic (not decisions): what `deck forget-topic` would archive."""
    from deck.remember import memory
    keys = [k for k in memory.live_keys(s) if not k.startswith("decision-")]
    return [keys[i] for _, i in library.matching([f"{k} {s['notes'][k]['text']}" for k in keys], words)]


def understand(s: dict, sid: str, text: str) -> list:
    """Reverse brief: a session says what it thinks it is doing; Deck checks that against the state.
    (ok, line) per check."""
    lo = text.lower()
    out = []
    se = s["sessions"].get(sid, {})
    t = core.session_task(s, sid)
    if se.get("status") == "held":
        out.append((False, f"you are HELD ({se.get('reason')}); no work until the user wakes you"))
    if s.get("andon"):
        out.append((False, f"the andon is pulled: {s['andon']['text']}"))
    if not t:
        out.append((False, "there is no active task"))
        return out
    named = set(re.findall(r"\bT\d+\b", text.upper()))
    if t["id"] in named:
        out.append((True, f"names {t['id']}"))
    tw = library.words(t["title"])
    hit = tw & library.words(text)
    if not named and len(hit) * 2 >= max(1, len(tw)):
        out.append((True, f"describes {t['id']} ({t['title']})"))
    elif t["id"] not in named:
        out.append((False, f"does not name the task: {t['id']} {t['title']}"))
    for other in sorted(named - {t["id"]}):
        out.append((False, f"names {other}, which is not your task"))
    nxt = core.next_step(t)
    if nxt:
        sw = library.words(nxt[1]["text"])
        ok = bool(sw & library.words(text)) or f"step {nxt[0]}" in lo
        out.append((ok, f"next step {nxt[0]}: {nxt[1]['text']}" + ("" if ok else " (not mentioned)")))
    for g in t.get("paths") or []:
        if g.rstrip("/*").lower() in lo:
            out.append((True, f"stays in {g}"))
            break
    else:
        if t.get("paths") and re.search(r"[\w-]+/[\w./-]+|\w+\.\w{1,4}\b", text):
            files = re.findall(r"[\w./-]+/[\w./-]+|\b[\w-]+\.\w{1,4}\b", text)
            bad = [f for f in files if not core.in_scope(t, f)]
            if bad:
                out.append((False, f"outside {t['id']}'s paths ({' '.join(t['paths'])}): {', '.join(bad[:3])}"))
    for x in (s["projects"].get(t["project"]) or {}).get("antigoals") or []:
        if library.words(x) & library.words(text) and len(library.words(x) & library.words(text)) * 2 >= len(library.words(x)):
            out.append((False, f"close to an anti-goal: must not {x}"))
    return out


def playbook(s: dict) -> list:
    """Per flow: tasks, done, reopened, median lead hours, gate pass share. Best plays first."""
    rows = []
    for f in sorted({t.get("flow") for t in s["tasks"] if t.get("flow")}):
        ts = [t for t in s["tasks"] if t.get("flow") == f]
        done = [t for t in ts if t["status"] == "done" and t.get("finished") and t.get("created")]
        lead = [core.minutes_since(t["created"], t["finished"]) / 60 for t in done]
        gates = {t["gate"] for t in ts if t.get("gate")}
        gr = [r for r in s.get("runs", []) if r.get("string") in gates]
        rows.append({"flow": f, "tasks": len(ts), "done": len(done), "reopened": sum(bool(t.get("reopened")) for t in ts),
                     "lead_h": round(statistics.median(lead), 1) if lead else None,
                     "gate_pass": round(sum(bool(r.get("ok")) for r in gr) / len(gr), 2) if gr else None})
    return sorted(rows, key=lambda r: (-(r["done"] - 2 * r["reopened"]), r["lead_h"] or 1e9))


def corrections(s: dict, days: float = 7) -> list:
    """(key, when, old, new): notes revised in the last N days, so sessions relearn what changed."""
    cut = _cut(days * 24)
    out = []
    for k, v in s["notes"].items():
        if v.get("history") and (v.get("t") or "") >= cut:
            out.append((k, v["t"], v["history"][-1]["text"], v["text"]))
    return sorted(out, key=lambda x: x[1], reverse=True)


def checklist(s: dict, task: dict) -> list:
    """Surgical time-out before work begins: (ok, line). One breath, everything that must be true."""
    out = []
    a = core.active(s)
    out.append((a is not None and a["id"] == task["id"], f"{task['id']} is the active task" if a and a["id"] == task["id"]
                else f"{task['id']} is not active (active: {a['id'] if a else 'none'})"))
    w = core.blockers(s, task)
    out.append((not w, "nothing to wait for" if not w else f"waits for {', '.join(w)}"))
    out.append((bool(task.get("paths")), f"paths: {' '.join(task['paths'])}" if task.get("paths") else "no paths set"))
    out.append((bool(task.get("gate")), f"gate: {task['gate']}" if task.get("gate") else "no gate"))
    out.append((bool(task.get("intent")), f"intent: {task['intent']}" if task.get("intent") else "no intent"))
    out.append((bool(task.get("steps")), f"{len(task.get('steps', []))} steps" if task.get("steps") else "no steps"))
    if task.get("timebox"):
        out.append((True, f"timebox {task['timebox']['min']:g} min"))
    if s.get("andon"):
        out.append((False, f"ANDON: {s['andon']['text']}"))
    now = store.now()
    for n in s.get("notams") or []:
        if not core.expired(n["until"], now):
            out.append((True, f"NOTAM {n['id']}: {n['text']}"))
    for x in (s["projects"].get(task["project"]) or {}).get("antigoals") or []:
        out.append((True, f"must not: {x}"))
    for wgt, why in premortem(s, task):
        if wgt >= 3:
            out.append((False, f"premortem: {why}"))
    return out


def discharge(s: dict, task: dict) -> str:
    """A drafted handoff from what Deck saw (discharge summary): Done / Left / Files / Watch."""
    from deck.remember import memory
    done = [x["text"] for x in task.get("steps", []) if x["done"]]
    left = [x["text"] for x in task.get("steps", []) if not x["done"]]
    files = [f for f, e, _ in memory.task_files(s, task["id"], 6) if e][:3]
    tid = re.compile(rf"\b{task['id']}\b")
    trouble = [x["text"] for x in s["log"] if tid.search(x["text"]) and FAIL_WORDS.search(x["text"])]
    parts = ["Done: " + ("; ".join(done) if done else "no steps ticked")]
    if files:
        parts[0] += f" ({', '.join(files)})"
    parts.append("Left: " + (left[0] + (f" (+{len(left) - 1} more)" if len(left) > 1 else "") if left else "nothing; deck done " + task["id"]))
    if trouble:
        parts.append("Watch: " + trouble[-1][:120])
    return ". ".join(parts) + "."


# ---------------- round four ----------------

def mm(s: dict, days: float = 7) -> dict:
    """Morbidity and mortality: what went wrong in the last N days, for the weekly look back."""
    cut = _cut(days * 24)
    logs = [x for x in s["log"] if x["t"] >= cut]
    pick = lambda pat: [f"{x['t'][:10]} {x['who']}: {x['text'][:120]}" for x in logs if re.search(pat, x["text"])]
    fails = [r for r in s.get("runs", []) if not r.get("ok") and _run_stamp(r) >= cut]
    return {"days": days, "reopened": pick(r"\breopened\b"), "andon": pick(r"^ANDON"), "holds": pick(r"^held "),
            "failed_runs": sorted({r["string"] for r in fails}), "failed_count": len(fails),
            "revoked": pick(r"^revoked "), "kaizen": pick(r"^kaizen: ")}


def lint(spec: dict) -> list:
    """Smells in a string's steps (shellcheck-lite): what may surprise whoever presses the button."""
    out = []
    for i, st in enumerate(spec.get("steps", []), 1):
        if not isinstance(st, str):
            continue
        if re.search(r"\bcurl\b[^|]*\|\s*(ba|z)?sh\b|\bwget\b[^|]*\|\s*(ba|z)?sh\b", st):
            out.append((i, "pipes a download into a shell"))
        if re.search(r"\bsudo\b", st):
            out.append((i, "uses sudo: it will hang waiting for a password"))
        if re.match(r"\s*cd\s+\S+\s*$", st):
            out.append((i, "a lone cd does nothing for the next step (each step is its own shell); use cwd = or &&"))
        if re.search(r"\{(\w+)\}", st):
            known = {"python", "deck", "brain", "forge", "home", "deck_home"} | set(store.config().get("vars", {}))
            for v in re.findall(r"\{(\w+)\}", st):
                if v not in known:
                    out.append((i, f"{{{v}}} is filled only when the run gives {v}=VALUE"))
        if re.search(r"\b(git\s+push|npm\s+publish|twine\s+upload|cargo\s+publish)\b", st) and not spec.get("confirm"):
            out.append((i, "publishes without confirm = true"))
        if re.search(r"(^|[;&|]\s*)read\s", st):
            out.append((i, "may wait for keyboard input"))
    if not spec.get("steps"):
        out.append((0, "no steps"))
    if not spec.get("about"):
        out.append((0, "no about line: the button has no label"))
    return out


def weed(s: dict, min_shown: int = 5) -> list:
    """Notes shown at least N times and never opened, oldest first: library weeding."""
    from deck.remember import memory
    st = memory.stats()
    keys = [k for k in memory.live_keys(s) if not k.startswith(("episode-", "decision-"))
            and "decision" not in (s["notes"][k].get("tags") or [])]
    rows = [(st.get(k, {}).get("shown", 0), k) for k in keys
            if st.get(k, {}).get("shown", 0) >= min_shown and not st.get(k, {}).get("used", 0)]
    return [k for _, k in sorted(rows, key=lambda x: (-x[0], x[1]))]


def charged(s: dict) -> list:
    """Potential energy: open, unblocked tasks whose steps are written and none done: cheap to start."""
    return [t for t in s["tasks"] if t["status"] == "todo" and t["project"] == s["focus"] and t["steps"]
            and not any(x["done"] for x in t["steps"]) and not core.blockers(s, t)]


def tree(s: dict) -> list:
    """The dependency graph (deck after) drawn as a tree, roots first (a tech tree)."""
    tasks = {t["id"]: t for t in s["tasks"]}
    kids: dict = {}
    for t in s["tasks"]:
        for b in t.get("after") or []:
            kids.setdefault(b, []).append(t["id"])
    roots = [t["id"] for t in s["tasks"] if not t.get("after") and (t["id"] in kids)]
    out = []

    def walk(tid, depth, seen):
        t = tasks.get(tid)
        mark = {"done": "x", "active": ">", "todo": " "}.get(t["status"] if t else "", "?")
        out.append(f"{'   ' * depth}[{mark}] {tid} {t['title'] if t else '(missing)'}")
        if tid in seen:
            return
        for k in sorted(kids.get(tid, []), key=lambda x: int(x[1:]) if x[1:].isdigit() else 0):
            walk(k, depth + 1, seen | {tid})

    for r in roots:
        walk(r, 0, set())
    return out


def scout(s: dict, top: int = 5) -> dict:
    """A scouting report for this repo's work: broken strings, hot files, where sessions drift, what fails."""
    import os
    from deck.remember import workset
    hot: dict = {}
    d = workset.folder()
    if os.path.isdir(d):
        sids = [f[:-4] for f in os.listdir(d) if f.endswith(".tsv")]
        for f, e, r in workset.files(sids, 50):
            hot[f] = e * 3 + r
    nm = nearmiss(top)
    fails = [x["text"][:100] for x in s["log"] if FAIL_WORDS.search(x["text"])][-top:]
    return {"strings": [f"{n} {v}" for n, _, _, _, v in guard.flaky(s) if v != "steady"],
            "hot_files": [f for f, _ in sorted(hot.items(), key=lambda x: -x[1])[:top]],
            "drift": [f"{f} ({n})" for f, n in nm["files"]], "trouble": fails}


def shipped(root: str) -> list:
    """The last mile: (ok, line). Committed, pushed, branch tracked."""
    import subprocess

    def git(*a):
        try:
            p = subprocess.run(["git", "-C", root, *a], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=10)
            return p.returncode, p.stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return 1, ""
    code, _ = git("rev-parse", "--git-dir")
    br = git("symbolic-ref", "--short", "HEAD")[1] or "HEAD"
    if code:
        return [(False, f"not a git repository: {root}")]
    out = []
    _, st = git("status", "--porcelain")
    n = len([x for x in st.splitlines() if x.strip()])
    out.append((n == 0, "everything committed" if not n else f"{n} file(s) not committed"))
    code, up = git("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    if code:
        out.append((False, f"{br} has no upstream: git push -u origin {br}"))
        return out
    _, ahead = git("rev-list", "--count", f"{up}..HEAD")
    _, behind = git("rev-list", "--count", f"HEAD..{up}")
    out.append((ahead == "0", f"pushed to {up}" if ahead == "0" else f"{ahead} commit(s) not pushed to {up}"))
    if behind not in ("", "0"):
        out.append((False, f"{behind} commit(s) on {up} not here (as of the last fetch)"))
    return out


# ---------------- round five ----------------

def gate_failures(s: dict, project: str, days: float = 7) -> int:
    """Failed runs of the gates of a project's tasks in the last N days (the error budget's spend)."""
    gates = {t["gate"] for t in s["tasks"] if t.get("gate") and t["project"] == project}
    cut = _cut(days * 24)
    return sum(1 for r in s.get("runs", []) if r.get("string") in gates and not r.get("ok") and _run_stamp(r) >= cut)


def scoreboard(s: dict, days: float = 7) -> dict:
    cut = _cut(days * 24)
    runs = [r for r in s.get("runs", []) if _run_stamp(r) >= cut]
    steps = sum(1 for t in s["tasks"] for x in t.get("steps", []) if x.get("done") and (x.get("at") or "") >= cut)
    nm = nearmiss()
    return {"days": days, "tasks_done": sum((t.get("finished") or "") >= cut for t in s["tasks"] if t["status"] == "done"),
            "steps_ticked": steps, "runs_passed": sum(bool(r.get("ok")) for r in runs), "runs": len(runs),
            "decisions": sum(d.get("t", "") >= cut for d in s.get("decisions", [])),
            "notes_written": sum((v.get("t") or "") >= cut for v in s["notes"].values()),
            "refusals": nm["total"], "reopened": sum(1 for x in s["log"] if x["t"] >= cut and " reopened: " in x["text"])}


def prep(s: dict) -> list:
    """(task, what is missing) for the open tasks of the focus project: what to prepare before they start."""
    out = []
    for t in s["tasks"]:
        if t["status"] != "todo" or t["project"] != s["focus"]:
            continue
        miss = [x for x, ok in (("steps", t.get("steps")), ("paths", t.get("paths")), ("gate", t.get("gate")),
                                ("intent", t.get("intent")), ("timebox", t.get("timebox") or t.get("spike"))) if not ok]
        if miss:
            out.append((t, miss))
    return out


CHAOS_EVENTS = [("session-start", {}), ("prompt", {"prompt": "go on"}),
                ("pre-tool", {"tool_name": "Edit", "tool_input": {"file_path": "/w/src/a.py"}}),
                ("pre-tool", {"tool_name": "Bash", "tool_input": {"command": "echo hi > x.txt"}}),
                ("post-tool", {"tool_name": "Bash", "tool_input": {"command": "ls"},
                               "tool_response": {"stdout": "line\n" * 3000}}),
                ("stop", {}), ("end", {})]


def _hung_link():
    """A live link that takes the connection and never answers: the worst case for a hook (it must not wait on it)."""
    import socket
    import threading
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(64)
    held = []

    def hold():
        while True:
            try:
                c, _ = srv.accept()
            except OSError:
                return
            held.append(c)
    threading.Thread(target=hold, daemon=True).start()
    return srv, held


CHAOS_LIMIT = float(__import__("os").environ.get("DECK_CHAOS_LIMIT") or 25.0)  # seconds a hook may take in the worst case before Claude Code's own timeout (30 s) would bite.
# Above hookrun.py's own 20 s watchdog: a hook that gives up there has failed open, as designed; at 15 s chaos called
# that "hung" (huge stdin / stop on Max's loaded Windows PC, 2026-12-17)


def chaos(quick: bool = False) -> list:
    """Chaos engineering for Deck's hooks: break things in a throwaway DECK_HOME and check every hook still fails
    open (exit 0, no deny, no traceback, under CHAOS_LIMIT s). Runs deck/hookrun.py, the entry Claude Code starts.
    (scenario, event, ok, why) per run."""
    import json
    import os
    import shutil
    import subprocess
    import sys
    import tempfile
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    entry = os.path.join(root, "deck", "hookrun.py")
    scenarios = {"no state": None, "corrupt state": "{not json", "state with missing keys": '{"rev": 1}',
                 "state not an object": "[1, 2]", "state with wrong types": '{"tasks": {}, "sessions": [], "rev": "x"}',
                 "corrupt config": "CONFIG", "garbage stdin": "STDIN", "stdin not an object": "LIST",
                 "fields of the wrong type": "TYPES", "huge stdin": "HUGE", "hung live link": "HUNG"}
    if quick:
        scenarios = {k: scenarios[k] for k in ("corrupt state", "garbage stdin", "fields of the wrong type")}
    out = []
    for name, broken in scenarios.items():
        home = tempfile.mkdtemp(prefix="deck-chaos-")
        srv, held = (_hung_link() if broken == "HUNG" else (None, []))
        try:
            if broken and broken[0] in "{[":
                with open(os.path.join(home, "state.json"), "w") as f:
                    f.write(broken)
            if broken == "CONFIG":
                with open(os.path.join(home, "config.json"), "w") as f:
                    f.write("[1, 2")
            url = f"http://127.0.0.1:{srv.getsockname()[1]}" if srv else "http://127.0.0.1:9"
            env = {**os.environ, "DECK_HOME": home, "DECK_NO_AUTOSTART": "1", "DECK_NO_LAUNCH": "1", "DECK_NO_KILL": "1",
                   "DECK_NO_KEEPALIVE": "1", "DECK_NO_AUTO_ARCHIVE": "1", "DECK_NO_RELOAD": "1",
                   "DECK_LIVE_URL": url, "CLAUDECODE": "1", "PYTHONPATH": root}
            if srv:
                with open(os.path.join(home, "live_token"), "w") as f:
                    f.write("chaos")
            for ev, data in CHAOS_EVENTS[:3] if quick else CHAOS_EVENTS:
                body = {"session_id": "chaos1", "cwd": "/w", **data}
                if broken == "STDIN":
                    stdin = "\x00garbage{"
                elif broken == "LIST":
                    stdin = "[1, 2, 3]"
                elif broken == "TYPES":
                    stdin = json.dumps({"session_id": 7, "cwd": ["x"], "tool_name": {"a": 1}, "tool_input": "str",
                                        "tool_response": 12, "prompt": None, "transcript_path": 5})
                elif broken == "HUGE":
                    stdin = json.dumps({**body, "tool_response": {"stdout": "x" * 2_000_000}})
                else:
                    stdin = json.dumps(body)
                t0 = time.time()
                try:
                    p = subprocess.run([sys.executable, "-S", "-B", entry, ev], input=stdin, text=True,
                                       encoding="utf-8", capture_output=True, timeout=CHAOS_LIMIT, cwd=root, env=env)
                    deny = '"deny"' in p.stdout or '"block"' in p.stdout
                    tb = "Traceback" in p.stderr
                    ok = p.returncode == 0 and not deny and not tb
                    why = "" if ok else (f"exit {p.returncode}" if p.returncode else "denied" if deny else "traceback") \
                        + ": " + (p.stderr or p.stdout)[-160:]
                except subprocess.TimeoutExpired:
                    ok, why = False, f"hung over {CHAOS_LIMIT:g} s"
                label = ev + (f" {data.get('tool_name')}" if data.get("tool_name") else "")
                caught = [x for x in (p.stderr or "").splitlines() if x.startswith("deck hook")] if ok else []
                out.append((name, label, ok, why.strip() or (f"failed open, caught: {caught[-1][:140]}" if caught
                                                              else f"{time.time() - t0:.1f} s")))
        finally:
            if srv:
                srv.close()
                for c in held:
                    c.close()
            shutil.rmtree(home, ignore_errors=True)
    return out


# ---------------- round six ----------------

def eta(s: dict, task: dict, now: str | None = None) -> dict:
    """Dead reckoning: open steps x this task's own pace (else its flow's median step, else none)."""
    now = now or store.now()
    left = [x for x in task.get("steps", []) if not x["done"]]
    mine = [m for _, m in splits_of(task)]
    pace = statistics.median(mine) if mine else None
    src = "its own pace"
    if pace is None and task.get("flow"):
        fl = [m for _, _, m, _, _ in splits(s, task["flow"])]
        pace, src = (statistics.median(fl), f"flow {task['flow']}") if fl else (None, "")
    mins = round(pace * len(left)) if pace is not None else None
    finish = None
    if mins is not None:
        import calendar
        t0 = calendar.timegm(time.strptime(now, "%Y-%m-%d %H:%M:%S"))
        finish = time.strftime("%Y-%m-%d %H:%M", time.gmtime(t0 + mins * 60))
    return {"task": task["id"], "left": len(left), "pace_min": round(pace, 1) if pace is not None else None,
            "from": src, "minutes": mins, "finish_utc": finish}


def _git(root: str, *a) -> str:
    import subprocess
    try:
        return subprocess.run(["git", "-C", root, *a], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def reconcile(s: dict, root: str, days: float = 30) -> list:
    """Ledger reconciliation: done tasks (last N days) with no commit touching their paths between start and finish."""
    out = []
    cut = _cut(days * 24)
    for t in s["tasks"]:
        if t["status"] != "done" or (t.get("finished") or "") < cut or not t.get("paths"):
            continue
        since = t.get("started") or t.get("created") or ""
        log = _git(root, "log", f"--since={since} +0000", f"--until={t['finished']} +0000", "--name-only", "--format=")
        files = {x.strip() for x in log.splitlines() if x.strip()}
        hit = [f for f in files if core.in_scope(t, f, root)]
        out.append((t, len(hit)))
    return out


def audit(s: dict, task: dict) -> list:
    """Double entry: each ticked step should have evidence: a passing run of its string, or files edited by the
    task's sessions in the window before the tick, or a log line about the task in that window. (n, text, evidence)."""
    import os
    from deck.remember import workset
    sids = [k for k, v in s["sessions"].items() if v.get("task") == task["id"]]
    edits = []
    for sid in sids:
        p = os.path.join(workset.folder(), f"{sid}.tsv")
        try:
            with open(p, encoding="utf-8") as f:
                for ln in f:
                    parts = ln.rstrip("\n").split("\t")
                    if len(parts) >= 3 and parts[1] == "e":
                        edits.append(float(parts[0]))
        except (OSError, ValueError):
            pass
    import calendar

    def ts(x):
        try:
            return calendar.timegm(time.strptime(x, "%Y-%m-%d %H:%M:%S"))
        except (TypeError, ValueError):
            return None
    tid = re.compile(rf"\b{task['id']}\b")
    prev = task.get("started") or task.get("created") or ""
    out = []
    for i, x in enumerate(task.get("steps", []), 1):
        if not x["done"]:
            continue
        at = x.get("at") or ""
        lo, hi = ts(prev), ts(at)
        ev = []
        if x.get("run") and any(r.get("string") == x["run"] and r.get("ok") for r in s.get("runs", [])):
            ev.append(f"run {x['run']} passed")
        if lo is not None and hi is not None:
            n = sum(lo <= e <= hi for e in edits)
            if n:
                ev.append(f"{n} edit(s)")
            if any(tid.search(l["text"]) and prev <= l["t"] <= at for l in s["log"]):
                ev.append("log line")
        if x.get("expect"):
            ev.append(f"file {x['expect']}")
        out.append((i, x["text"], ev))
        prev = at or prev
    return out


def subtract(s: dict) -> dict:
    """Via negativa: what could go. Strings never run, flows never used, cold notes, tasks untouched for a month."""
    from deck.work import flows
    from deck.run import runner
    ran = {r.get("string") for r in s.get("runs", [])}
    used_flows = {t.get("flow") for t in s["tasks"]}
    now = store.now()
    return {"strings never run": sorted(set(runner.all_strings()) - ran),
            "flows never used": sorted(set(flows.all_flows()) - used_flows),
            "cold notes": weed(s, 3),
            "open tasks untouched 30+ days": [t["id"] for t in s["tasks"] if t["status"] == "todo"
                                              and core.minutes_since(t.get("created") or now, now) > 30 * 1440
                                              and not any(x["done"] for x in t["steps"])],
            "seeds older than 90 days": [x["id"] for x in s.get("seeds") or []
                                         if core.minutes_since(x["t"], now) > 90 * 1440]}


OBLIQUE = ["Do the step you are avoiding first.", "What would you do if the deadline were in one hour?",
           "Remove the part you are proudest of.", "Make the smallest change that could be wrong, and find out.",
           "Explain it to someone who has never seen the code.", "Work backwards from the test.",
           "What is the opposite of what you are trying? Try it for five minutes.",
           "Is the problem in the place you are looking?", "Which assumption have you not checked today?",
           "Ask what a careful reviewer would reject.", "Turn the bug into a test before touching the fix.",
           "Stop adding. What can you delete?", "Look at the last thing that changed.",
           "Write the handoff now; the gap will show.", "Read the error message again, slowly, word by word.",
           "Do it by hand once before you automate it."]


def oblique(seed: str = "") -> str:
    """Oblique strategies (Eno & Schmidt) for a stuck session: a lateral prompt, chosen by the hour and the words."""
    import hashlib
    h = int(hashlib.sha1((seed + time.strftime("%Y%m%d%H")).encode()).hexdigest(), 16)
    return OBLIQUE[h % len(OBLIQUE)]


def serendipity(s: dict) -> str:
    """The opposite of ranking: one live note that has not been shown for the longest time (or never)."""
    from deck.remember import memory
    st = memory.stats()
    keys = [k for k in memory.live_keys(s) if not k.startswith("decision-")]
    if not keys:
        return ""
    return min(keys, key=lambda k: (st.get(k, {}).get("shown", 0), memory._when(s["notes"][k]), k))


def compost(s: dict, least: int = 3) -> list:
    """Old work turned into soil: steps written by hand (not from a flow) in N+ tasks: a flow waiting to be made.
    [(count, step text, task ids)]"""
    from deck.work import flows
    flowed = {(x if isinstance(x, str) else x.get("text", "")).lower() for f in flows.all_flows().values()
              for x in f.get("steps", [])}
    seen: dict = {}
    for t in s["tasks"]:
        for x in t.get("steps", []):
            k = " ".join(library.words(x["text"]) and sorted(library.words(x["text"])))
            if not k or x["text"].lower() in flowed:
                continue
            seen.setdefault(k, (x["text"], []))[1].append(t["id"])
    rows = [(len(set(ids)), text, sorted(set(ids))) for text, ids in seen.values() if len(set(ids)) >= least]
    return sorted(rows, key=lambda r: -r[0])


def trace(s: dict, name: str) -> dict:
    """Contact tracing: a string broke; which sessions edited files between its last pass and its first failure since."""
    import os
    from deck.remember import workset
    rs = guard.runs_of(s, name)
    last_ok = next((r for r in reversed(rs) if r.get("ok")), None)
    first_bad = next((r for r in rs if not r.get("ok") and (not last_ok or guard.run_order(r) > guard.run_order(last_ok))), None)
    if not first_bad:
        return {"string": name, "broken": False}
    lo = guard._run_time(last_ok) if last_ok else 0.0
    hi = guard._run_time(first_bad) + 1
    hits: dict = {}
    d = workset.folder()
    for f in os.listdir(d) if os.path.isdir(d) else []:
        if not f.endswith(".tsv"):
            continue
        try:
            with open(os.path.join(d, f), encoding="utf-8") as fh:
                for ln in fh:
                    parts = ln.rstrip("\n").split("\t")
                    if len(parts) >= 3 and parts[1] == "e" and lo <= float(parts[0]) <= hi:
                        hits.setdefault(f[:-4], set()).add(parts[2])
        except (OSError, ValueError):
            pass
    who = {sid: (s["sessions"].get(sid) or {}) for sid in hits}
    return {"string": name, "broken": True, "last_ok": last_ok["id"] if last_ok else None, "first_bad": first_bad["id"],
            "sessions": [{"sid": sid[:8], "label": who[sid].get("label", ""), "task": who[sid].get("task"),
                          "files": sorted(fs)[:8]} for sid, fs in sorted(hits.items(), key=lambda x: -len(x[1]))]}


def lineage(s: dict, tid: str) -> list:
    """A task's ancestors (the tasks active when each was found) and its descendants."""
    by = {t["id"]: t for t in s["tasks"]}
    up, x = [], by.get(tid, {}).get("parent")
    while x and x not in up and x in by:
        up.append(x)
        x = by[x].get("parent")
    kids = [t["id"] for t in s["tasks"] if t.get("parent") == tid]
    return [f"{a} {by[a]['title']}" for a in reversed(up)] + [f"> {tid} {by[tid]['title']}"] + \
        [f"  {k} {by[k]['title']}" for k in kids]


# ---------------- round seven ----------------

def churn(root: str, days: float = 7) -> dict:
    """Deletion as progress: lines added and removed per day; removed lines count as output too."""
    log = _git(root, "log", f"--since={days:g} days ago", "--numstat", "--format=@%ad", "--date=short")
    per: dict = {}
    day = ""
    for ln in log.splitlines():
        if ln.startswith("@"):
            day = ln[1:]
            per.setdefault(day, [0, 0, 0])
            per[day][2] += 1
            continue
        b = ln.split("\t")
        if len(b) == 3 and b[0].isdigit() and b[1].isdigit() and day:
            per[day][0] += int(b[0])
            per[day][1] += int(b[1])
    rows = [{"day": d, "added": a, "removed": r, "commits": c} for d, (a, r, c) in sorted(per.items())]
    return {"days": rows, "added": sum(x["added"] for x in rows), "removed": sum(x["removed"] for x in rows)}


def _last_touch(t: dict) -> str:
    stamps = [t.get("created", ""), t.get("started", ""), t.get("finished", "")]
    stamps += [x.get("at", "") for x in t.get("steps", [])]
    stamps += [(t.get("handoff") or {}).get("t", "")]
    return max(x or "" for x in stamps)


def fallow(s: dict, weeks: float = 4) -> list:
    """[(project, last touched or '', open tasks)] for projects with no task activity in N weeks."""
    cut = _cut(weeks * 7 * 24)
    out = []
    for name in s.get("projects", {}):
        ts = [t for t in s["tasks"] if t.get("project") == name]
        last = max((_last_touch(t) for t in ts), default="")
        if last < cut:
            out.append((name, last, sum(t["status"] != "done" for t in ts)))
    return sorted(out, key=lambda r: r[1])


def _words(text: str) -> set:
    return {w for w in re.findall(r"[a-z][a-z0-9_]{3,}", (text or "").lower())}


def mycelium(s: dict, min_shared: int = 2) -> list:
    """[(a, b, shared rare words)] for live notes that share rare words (in at most 2 notes) and are not linked."""
    from deck.remember import links, memory
    keys = memory.live_keys(s)
    bag = {k: _words(s["notes"][k].get("text", "")) for k in keys}
    df: dict = {}
    for ws in bag.values():
        for w in ws:
            df[w] = df.get(w, 0) + 1
    rare = {k: {w for w in ws if df[w] == 2} for k, ws in bag.items()}
    out = []
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            sh = rare[a] & rare[b]
            if len(sh) >= min_shared:
                la, lb = links.of(s["notes"][a].get("text", "")), links.of(s["notes"][b].get("text", ""))
                if b not in la and a not in lb:
                    out.append((a, b, sorted(sh)))
    return sorted(out, key=lambda r: -len(r[2]))


TEST_FILE = re.compile(r"(^|/)(tests?/|test_[^/]*$|[^/]*_test\.[a-z]+$|[^/]*\.(test|spec)\.[a-z]+$)")


def watershed(root: str, path: str, commits: int = 500) -> list:
    """[(test file, commits with both)]: the tests that changed in the same commits as `path`."""
    log = _git(root, "log", f"-{int(commits)}", "--name-only", "--format=format:@")
    count: dict = {}
    for chunk in log.split("@"):
        files = {x.strip() for x in chunk.splitlines() if x.strip()}
        if path in files:
            for f in files:
                if f != path and TEST_FILE.search(f):
                    count[f] = count.get(f, 0) + 1
    return sorted(count.items(), key=lambda kv: (-kv[1], kv[0]))


def tides(s: dict, days: float = 14) -> list:
    """[(UTC hour, log lines)] over the last N days: high tide and low tide."""
    cut = _cut(days * 24)
    per = [0] * 24
    for x in s.get("log", []):
        t = x.get("t") or ""
        if t >= cut and len(t) >= 13 and t[11:13].isdigit():
            per[int(t[11:13])] += 1
    return list(enumerate(per))


def rail(s: dict, now: str = "") -> list:
    """Ticket rail: [(task, minutes since started, done steps, steps)] for started, unfinished tasks, oldest first."""
    now = now or store.now()
    out = []
    for t in s["tasks"]:
        if t["status"] != "done" and t.get("started"):
            st = t.get("steps", [])
            out.append((t, round(core.minutes_since(t["started"], now)), sum(x["done"] for x in st), len(st)))
    return sorted(out, key=lambda r: -r[1])


def tempo(s: dict, days: int = 7, now: str = "") -> dict:
    """Step ticks per day over N days; slowing when the last day is under half the median of the days before."""
    now = now or store.now()
    import calendar
    end = calendar.timegm(time.strptime(now[:10], "%Y-%m-%d"))
    names = [time.strftime("%Y-%m-%d", time.gmtime(max(0.0, end - i * 86400))) for i in range(int(days) - 1, -1, -1)]
    per = dict.fromkeys(names, 0)
    for t in s["tasks"]:
        for x in t.get("steps", []):
            d = (x.get("at") or "")[:10]
            if x.get("done") and d in per:
                per[d] += 1
    vals = list(per.values())
    before = sorted(vals[:-1])
    med = before[len(before) // 2] if before else 0
    return {"days": per, "median": med, "slowing": bool(med) and vals[-1] < med / 2}


def cost(s: dict, tid: str) -> list:
    """Opportunity cost: the tasks that wait on this one, directly or further down the chain."""
    tid = core._task(s, tid)["id"]
    return [t for t in s["tasks"] if t["id"] != tid and t["status"] != "done" and core._reaches(s, t["id"], tid)]


def gemba(sid: str, n: int = 10) -> list:
    """Go and see: the last N files a session read or edited, newest last."""
    from deck.remember import workset
    return workset.rows_of(sid)[-int(n):]


def calibration(s: dict) -> dict:
    """Forecasters' scoring: {"by": {who: row}, "model": {model: row}, "buckets": {p: row}}; row = n, Brier, hit rate."""
    preds = [t["prediction"] for t in s["tasks"] if "p" in (t.get("prediction") or {}) and "hit" in t["prediction"]]

    def row(ps):
        n = len(ps)
        return {"n": n, "brier": round(sum((x["p"] - x["hit"]) ** 2 for x in ps) / n, 3),
                "said": round(sum(x["p"] for x in ps) / n, 2), "right": round(sum(x["hit"] for x in ps) / n, 2)}

    out: dict = {"by": {}, "model": {}, "buckets": {}, "n": len(preds)}
    for key, field in (("by", "who"), ("model", "model")):
        groups: dict = {}
        for x in preds:
            groups.setdefault(x.get(field) or "?", []).append(x)
        out[key] = {k: row(v) for k, v in sorted(groups.items())}
    b: dict = {}
    for x in preds:
        b.setdefault(f"{min(int(x['p'] * 10), 9) / 10:.1f}", []).append(x)
    out["buckets"] = {k: row(v) for k, v in sorted(b.items())}
    return out


MUTATIONS = [(" == ", " != "), (" != ", " == "), (" <= ", " > "), (" >= ", " < "), (" < ", " >= "), (" > ", " <= "),
             (" and ", " or "), (" && ", " || "), (" || ", " && "), ("True", "False"), ("False", "True"),
             ("true", "false"), ("false", "true"), (" + 1", " - 1"), (" - 1", " + 1")]


def mutants(root: str, files: list, n: int = 3) -> list:
    """[(file, line number, old line, new line)]: up to n small deliberate breaks, spread over the files."""
    cands = []
    for f in sorted(files):
        try:
            with open(os.path.join(root, f), encoding="utf-8") as fh:
                rows = fh.read().splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        for i, ln in enumerate(rows, 1):
            st = ln.strip()
            if not st or st.startswith(("#", "//", "*", "/*", "--")) or '"""' in st:
                continue
            for a, b in MUTATIONS:
                if a in ln:
                    cands.append((f, i, ln, ln.replace(a, b, 1)))
                    break
    if len(cands) <= n:
        return cands
    step = len(cands) / n
    return [cands[int(k * step)] for k in range(n)]


def sham(task: dict, root: str, cmd: str, n: int = 3, timeout: float = 600) -> dict:
    """Run cmd in a throwaway worktree of the current work (git stash create, and the new files beside it, so what is not committed counts): once as is,
    then once per deliberate break in the task's paths. A break the gate passes 'survived'."""
    import shutil
    import subprocess
    import tempfile
    from deck.fix import firstbad as bs
    code, top = bs._git(["rev-parse", "--show-toplevel"], root)
    if code:
        return {"ok": False, "text": f"not a git repository: {root}"}
    top = top.strip()
    _, base = bs._git(["stash", "create", "deck sham"], top)
    base = (base.split() or ["HEAD"])[-1]  # Windows: after git's remarks on line ends, which come on stderr
    _, listed = bs._git(["ls-files"], top)
    new = bs._git(["ls-files", "-z", "--others", "--exclude-standard"], top)[1].split("\0")[:-1]
    files = [f for f in listed.splitlines() + new if f and core.in_scope(task, f, top) and not TEST_FILE.search(f)]
    tmp = tempfile.mkdtemp(prefix="deck-sham-")
    wt = os.path.join(tmp, "wt")

    def gate() -> int:
        try:
            return subprocess.run([bs._sh(), "-c", cmd], cwd=wt, capture_output=True, timeout=timeout).returncode
        except subprocess.TimeoutExpired:
            return 124
        except OSError:
            return 127
    try:
        code, out = bs._git(["worktree", "add", "--detach", wt, base], top)
        if code:
            return {"ok": False, "text": "worktree: " + out.strip()[-300:]}
        for f in new:
            with contextlib.suppress(OSError):  # a repo inside this one, or a file that cannot be read
                os.makedirs(os.path.dirname(os.path.join(wt, f)), exist_ok=True)
                shutil.copy2(os.path.join(top, f), os.path.join(wt, f))
        if gate() != 0:
            return {"ok": False, "text": "the gate already fails on the work as it is; a sham test means nothing yet"}
        muts = mutants(wt, files, n)
        if not muts:
            return {"ok": False, "text": "no line in the task's paths to break (comparisons, booleans, +/- 1)"}
        rows = []
        for f, i, old, new in muts:
            p = os.path.join(wt, f)
            with open(p, encoding="utf-8") as fh:
                text = fh.read()
            lines = text.splitlines(keepends=True)
            end = lines[i - 1][len(lines[i - 1].rstrip("\r\n")):]
            lines[i - 1] = new + end
            with open(p, "w", encoding="utf-8", newline="") as fh:
                fh.write("".join(lines))
            rc = gate()
            with open(p, "w", encoding="utf-8", newline="") as fh:
                fh.write(text)
            rows.append({"file": f, "line": i, "was": old.strip()[:120], "now": new.strip()[:120], "caught": rc != 0})
        survived = [r for r in rows if not r["caught"]]
        return {"ok": True, "rows": rows, "tried": len(rows), "survived": len(survived),
                "text": f"{len(rows) - len(survived)} of {len(rows)} deliberate breaks caught by the gate"}
    finally:
        bs._git(["worktree", "remove", "--force", wt], top)
        bs._git(["worktree", "prune"], top)
        shutil.rmtree(tmp, ignore_errors=True)

