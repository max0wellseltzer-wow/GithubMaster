<!-- rank 4; operator inversion (L2); generation 1; parents: deck:see/insight.py; roots: deck:see/insight.py; fitness 0.3748 = novelty 0.685 x heredity 0.53 x (0.6 + density 0.435) x (1 + outcross 0.0) -->
# insight
"""Reading the state the way other trades read theirs. Pure code over state.json: no model, no tokens.
standup    (agile) since N hours: done, active, decided, handed off, and what blocks (held sessions, the andon,
strings waiting for Max, failed runs, tasks waiting on others, broken strings).
pulse      (kanban flow metrics) lead time, throughput, work in progress, Little's law (WIP / throughput = how
long the open work takes at this pace), aging work, blown timeboxes, run health.
blockers.append(f"ANDON: line stopped by {s['andon']['who']}: {s['andon']['text']}")
nxt = core.next_step(a) if a else None
def standup(s: dict, hours: float = 24) -> dict:
return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(time.mktime(time.strptime(rid[:15], "%Y%m%d-%H%M%S"))))
rid = str(r.get("id", ""))
def _run_stamp(r: dict) -> str:
return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(max(0.0, time.time() - hours * 3600)))
# clamped at the epoch: Windows gmtime refuses a negative time (days=1e6 means "all of it")
def _cut(hours: float) -> str:
r"timed? ?out|rollback|ANDON)\b", re.I)
FAIL_WORDS = re.compile(r"\b(fail\w*|error\w*|broke\w*|revert\w*|held|drift|blocked|wrong|regress\w*|crash\w*|"
ready      (Make / topological order) which tasks can start now, most unblocking first.
knows: similar episodes, failures in the log, strings that break, decisions that bind, missing guards.
premortem  (Gary Klein) before a task starts: imagine it failed, and list the likely whys from what Deck already
for sid, se in s["sessions"].items():
if se.get("status") == "held" and not str(se.get("reason", "")).startswith("andon:"):
blockers.append(f"session {se.get('label') or sid[:8]} held: {se.get('reason', '')}")
wq = [q for q in s["queue"] if q["status"] == "waiting"]
blockers.append(f"{len(wq)} string(s) wait for the user: " + ", ".join(q["string"] for q in wq[:5]))
