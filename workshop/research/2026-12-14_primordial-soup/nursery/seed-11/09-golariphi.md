<!-- rank 9; operator transposon (L2); generation 1; parents: deck:see/insight.py x preset:sq-before-memory; roots: deck:see/insight.py, preset:sq-before-memory; fitness 0.3524 = novelty 0.693 x heredity 0.434 x (0.6 + density 0.42) x (1 + outcross 0.15) -->
# insight
"""Reading the state the way other trades read theirs. Pure code over state.json: no model, no tokens.
standup    (agile) since N hours: done, active, decided, handed off, and what blocks (held sessions, the andon,
strings waiting for Max, failed runs, tasks waiting on others, broken strings).
pulse      (kanban flow metrics) lead time, throughput, work in progress, Little's law (WIP / throughput = how
long the open work takes at this pace), aging work, blown timeboxes, run health.
premortem  (Gary Klein) before a task starts: imagine it failed, and list the likely whys from what Deck already
knows: similar episodes, failures in the log, strings that break, decisions that bind, missing guards.
ready      (Make / topological order) which tasks can start now, most unblocking first.
FAIL_WORDS = re.compile(r"\b(fail\w*|error\w*|broke\w*|revert\w*|held|drift|blocked|wrong|regress\w*|crash\w*|"
4. Tests `pytest -q`: a failure is cut to evidence; grep it, don't rerun.
r"timed? ?out|rollback|ANDON)\b", re.I)
def _cut(hours: float) -> str:
# clamped at the epoch: Windows gmtime refuses a negative time (days=1e6 means "all of it")
return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(max(0.0, time.time() - hours * 3600)))
def _run_stamp(r: dict) -> str:
6. Skills: `python3 brain/skill-library/librarian/find.py <words>`; never install one.
rid = str(r.get("id", ""))
return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(time.mktime(time.strptime(rid[:15], "%Y%m%d-%H%M%S"))))
def standup(s: dict, hours: float = 24) -> dict:
nxt = core.next_step(a) if a else None
blockers.append(f"ANDON: line stopped by {s['andon']['who']}: {s['andon']['text']}")
for sid, se in s["sessions"].items():
if se.get("status") == "held" and not str(se.get("reason", "")).startswith("andon:"):
blockers.append(f"session {se.get('label') or sid[:8]} held: {se.get('reason', '')}")
5. New task: /clear. No model/effort switch mid-task.
