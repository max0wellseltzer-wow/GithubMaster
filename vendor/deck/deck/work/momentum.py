"""Momentum, made visible. What got done today and this week, the streak, how far each project and the
active task have come, and the nearest win. Read from state by code; it costs no model anything.

deck momentum [--json] for Max and any model (MCP tool deck_momentum; deck pulse is the flow metrics); one line of it reaches the brief when there is
momentum; finishing a task prints the win with its numbers.
"""
import datetime
import time


def _day(t: str) -> str:
    return (t or "")[:10]


def _days_ago(day: str, today: str) -> int:
    try:
        return (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(day)).days
    except ValueError:
        return 10 ** 6


def bar(done: int, total: int, width: int = 10) -> str:
    if total <= 0:
        return "[" + "." * width + "]"
    n = round(width * done / total)
    return "[" + "#" * n + "." * (width - n) + "]"


def events(s: dict) -> list:
    """(day, kind, text): every finished thing with a date."""
    out = []
    for t in s["tasks"]:
        for st in t["steps"]:
            when = st.get("at") or st.get("done_at") if st.get("done") else ""
            if when:
                out.append((_day(when), "step", f"{t['id']} {st['text']}"))
        if t["status"] == "done" and t.get("finished"):
            out.append((_day(t["finished"]), "task", f"{t['id']} {t['title']}"))
        for h in t.get("handoffs") or []:
            out.append((_day(h.get("t", "")), "handoff", f"{t['id']}"))
    for r in s.get("runs", []):
        if r.get("t"):
            out.append((_day(r["t"]), "run_ok" if r.get("ok") else "run_failed", r.get("string", "")))
    for d in s.get("decisions", []):
        out.append((_day(d.get("t", "")), "decision", d.get("id", "")))
    return [e for e in out if e[0]]


def pulse(s: dict, today: str | None = None) -> dict:
    today = today or time.strftime("%Y-%m-%d", time.gmtime())
    ev = events(s)

    def count(days: int) -> dict:
        c = {}
        for day, kind, _ in ev:
            if 0 <= _days_ago(day, today) < days:
                c[kind] = c.get(kind, 0) + 1
        return c

    work_days = {day for day, kind, _ in ev if kind in ("step", "task")}
    d0 = datetime.date.fromisoformat(today)
    k = 0 if today in work_days else 1  # a day not started yet does not break the streak
    streak = 0
    while (d0 - datetime.timedelta(days=k + streak)).isoformat() in work_days:
        streak += 1
    projects = []
    for name, p in s["projects"].items():
        ts = [t for t in s["tasks"] if t["project"] == name]
        steps = sum(len(t["steps"]) for t in ts)
        sdone = sum(x["done"] for t in ts for x in t["steps"])
        projects.append({"name": name, "goal": p.get("goal", ""), "focus": name == s["focus"],
                         "tasks": len(ts), "tasks_done": sum(t["status"] == "done" for t in ts),
                         "steps": steps, "steps_done": sdone})
    active = next((t for t in s["tasks"] if t["status"] == "active"), None)
    open_ = [t for t in s["tasks"] if t["status"] != "done" and t["steps"]]
    nearest = min(open_, key=lambda t: (sum(not x["done"] for x in t["steps"]), t["status"] != "active"), default=None)
    wins = sorted([e for e in ev if e[1] == "task"], key=lambda e: e[0])[-5:][::-1]
    return {"today": count(1), "week": count(7), "streak": streak, "projects": projects,
            "active": ({"id": active["id"], "title": active["title"], "steps": len(active["steps"]),
                        "steps_done": sum(x["done"] for x in active["steps"])} if active else None),
            "nearest_win": ({"id": nearest["id"], "title": nearest["title"],
                             "left": sum(not x["done"] for x in nearest["steps"])} if nearest else None),
            "wins": [{"day": d, "what": w} for d, _, w in wins]}


def _counts(c: dict) -> str:
    parts = [(c.get("step", 0), "step"), (c.get("task", 0), "task"), (c.get("run_ok", 0), "green run"),
             (c.get("decision", 0), "decision"), (c.get("handoff", 0), "handoff")]
    out = [f"{n} {w}{'' if n == 1 else 's'}" for n, w in parts if n]
    if c.get("run_failed"):
        out.append(f"{c['run_failed']} red run{'' if c['run_failed'] == 1 else 's'}")
    return ", ".join(out) or "nothing yet"


def text(p: dict) -> str:
    out = ["DECK PULSE",
           f"  today:     {_counts(p['today'])}",
           f"  this week: {_counts(p['week'])}",
           f"  streak:    {p['streak']} day{'' if p['streak'] == 1 else 's'} in a row with work done"]
    if p["active"]:
        a = p["active"]
        out.append(f"  ACTIVE {a['id']} {bar(a['steps_done'], a['steps'])} {a['steps_done']}/{a['steps']}  {a['title']}")
    if p["nearest_win"] and (not p["active"] or p["nearest_win"]["id"] != p["active"]["id"]):
        n = p["nearest_win"]
        out.append(f"  nearest win: {n['id']} {n['title']} ({n['left']} step{'' if n['left'] == 1 else 's'} left)")
    elif p["nearest_win"]:
        n = p["nearest_win"]
        out.append(f"  {n['left']} step{'' if n['left'] == 1 else 's'} to finish {n['id']}")
    if p["projects"]:
        out.append("PROJECTS")
        for x in p["projects"]:
            out.append(f"  {'*' if x['focus'] else ' '} {x['name']:<14} {bar(x['tasks_done'], x['tasks'])} "
                       f"{x['tasks_done']}/{x['tasks']} tasks, {x['steps_done']}/{x['steps']} steps"
                       + (f"  — {x['goal']}" if x["goal"] else ""))
    if p["wins"]:
        out.append("RECENT WINS")
        out += [f"  {w['day']}  {w['what']}" for w in p["wins"]]
    return "\n".join(out)


def line(p: dict) -> str:
    """One line for the brief, only when there is momentum to show."""
    t, w = p["today"], p["week"]
    if not (t.get("step") or t.get("task") or w.get("task") or p["streak"] > 1):
        return ""
    bits = [f"today {_counts(t)}"] if (t.get("step") or t.get("task")) else []
    if w.get("task"):
        bits.append(f"{w['task']} task{'' if w['task'] == 1 else 's'} done this week")
    if p["streak"] > 1:
        bits.append(f"{p['streak']}-day streak")
    return "momentum: " + "; ".join(bits)


def win(s: dict, tid: str) -> str:
    """The line printed when a task is done: what it took, and what the week looks like now."""
    t = next((x for x in s["tasks"] if x["id"] == tid), None)
    if not t:
        return ""
    p = pulse(s)
    took = ""
    if t.get("created") and t.get("finished"):
        d = _days_ago(_day(t["created"]), _day(t["finished"]))
        took = " in under a day" if d <= 0 else f" in {d} day{'' if d == 1 else 's'}"
    proj = next((x for x in p["projects"] if x["name"] == t["project"]), None)
    pr = f"; {t['project']} {bar(proj['tasks_done'], proj['tasks'])} {proj['tasks_done']}/{proj['tasks']}" if proj else ""
    return (f"WIN: {t['id']} {t['title']} — {sum(x['done'] for x in t['steps'])} steps{took}. "
            f"{p['week'].get('task', 0)} done this week{pr}" + (f", {p['streak']}-day streak" if p["streak"] > 1 else ""))
