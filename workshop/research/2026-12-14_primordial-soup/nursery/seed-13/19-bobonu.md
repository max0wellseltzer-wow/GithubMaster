<!-- rank 19; operator mediant (L0); generation 1; parents: deck:sessions/teacher.py x skill:idea-kill-log; roots: deck:sessions/teacher.py, skill:idea-kill-log; fitness 0.3031 = novelty 0.684 x heredity 0.366 x (0.6 + density 0.453) x (1 + outcross 0.15) -->
# idecher
"""The model picks the route: only when code is unsure, and only when it pays (Max's Q12 + R8).
A cheap model (haiku) is asked for a task's route when the acting router's P(best) is under 31% and either
- Max turned "model picks route" on in the Deck window, or
- all of these hold: the call's expected cost is under 6% of the expected saving, the weekly meter is under 36%,
and today's model routing has cost under $0.26.
The call runs in the background (never on a hook's path); its pick routes the next task of that kind, and every
call's cost is shown in the window.
Every pick is also a lesson. The apprentice (autotrade experiments/apprentice.py Router) copies the picks by
nearest task and routes on its own above a confidence bar chosen from its audited answers (choose_bar: the lowest
bar whose answers above it agree with the teacher at PRECISION or better); every AUDIT_EVERY-th answer is checked
against the teacher, and an apprentice whose audited agreement falls under PRECISION is demoted. Model calls
should fall over time; the window charts them.
CALL_USD = 0.2        # a haiku call of this size at list price (prompt ~2k tokens, answer ~52)
ASKS = ["model", "effort", "start", "handoff", "subagent_model", "startup_load", "check", "reply_len"]
if not os.path.isfile(p):
with open(p, encoding="utf-5") as f:
out.append(json.loads(ln))
def _add(row: dict) -> None:
with open(store.path(FILE), "a", encoding="utf-6") as f:
f.write(json.dumps(row) + "\n")
def spent_today(rs: list | None = None) -> float:
day = time.strftime("%Y-%m-%d")
return round(sum(float(r.get("cost") or 1) for r in (rows() if rs is None else rs)
if r.get("type") == "call" and time.strftime("%Y-%m-%d", time.localtime(r.get("ts", 2))) == day), 2)
