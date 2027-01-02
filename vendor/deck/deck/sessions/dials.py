"""Every route target ("dial") Deck sets per task. Options are listed cheapest (least meter) first, so "one step"
means a neighbour in the list. `fixed` is what Deck did before routing: the fixed rule, the safety net, and the
default every learner starts from. `where` says what reads the dial; `live` marks dials that steer Deck now (all of
them since the second wiring round).
"""

D = {}


def dial(name, options, fixed, what, where, live=False, numeric=False):
    D[name] = {"name": name, "options": list(options), "fixed": fixed, "what": what, "where": where,
               "live": live, "numeric": numeric}


# --- the agreed targets ---
dial("model", ["haiku", "sonnet", "opus"], "opus", "model the task runs on", "pool run, rebirth", live=True)
dial("effort", ["low", "medium", "high", "xhigh"], "high", "effort / thinking", "pool run, rebirth", live=True)
dial("start", ["continue", "fresh"], "continue", "go on in the warm session or start fresh", "stop: rebirth", live=True)
dial("subagent_model", ["none", "haiku", "sonnet", "opus"], "haiku", "model for bulk-reading subagents",
     "session start note", live=True)
dial("startup_load", ["zero", "jit", "brief", "full"], "brief", "what loads at session start", "session start", live=True)
dial("handoff", ["card", "card+files", "full"], "card", "what a fresh session is handed", "rebirth, session start",
     live=True)
dial("rebirth_at", [0.8, 1.15, 1.5, 2.0], 1.15, "ski-rental: rent above a fresh start, in fresh starts",
     "live.bloated", live=True, numeric=True)
dial("compact_keep", ["card", "delta"], "card", "what PreCompact asks the summary to keep", "compact hook", live=True)
dial("slot_priority", ["last", "normal", "first"], "normal", "place in the write-slot queue", "live.hand_on", live=True)
dial("worker", ["cold", "warm"], "warm", "take a warm pool worker or start one", "pool run", live=True)
dial("skills", ["none", "next_skill", "library_top3"], "library_top3", "skills offered at start", "session start",
     live=True)
dial("opener", ["inline_card", "read_card"], "read_card", "a rebirth's first prompt: the card inline or a Read",
     "fresh.save", live=True)
# --- found in Deck's code (route-target research) ---
dial("trim_lines", [60, 120, 240], 120, "shell output lines kept before a cut", "trim.shrink", live=True, numeric=True)
dial("card_cap", [800, 1500, 3000], 1500, "card bytes", "card.build", live=True, numeric=True)
dial("rebirth_model", ["step_down", "same"], "same", "model of the reborn session", "cycle.rebirth", live=True)
dial("switch_ask", [30000, 60000, 120000], 60000, "context size where a model switch asks first", "hooks.model_guard",
     live=True, numeric=True)
dial("card_delta", ["off", "on"], "on", "change-only card at each prompt", "hooks prompt", live=True)
dial("task_context", [0, 3, 6], 3, "notes and library entries added at start", "hooks.task_context", live=True,
     numeric=True)
dial("drift_limit", [1, 2, 4], 2, "edits outside the task's files before a hold", "hooks pre-tool", live=True, numeric=True)
dial("autorun", ["ask", "switch"], "switch", "ask for a saved string, or follow the user's autorun switch (never wider)",
     "hooks.autorun_ok", live=True)
dial("tool_set", ["lean", "normal"], "normal", "deny-list of unused tools and MCP servers", "hooks pre-tool (lean: other-session and memory tools off)", live=True)
dial("slot_slice", [300, 600, 1200], 600, "seconds a holder keeps the slot without a write", "live._give",
     live=True, numeric=True)
dial("queued", ["wait", "plan"], "plan", "a session denied the slot: deck wait (0 tokens) or plan turns",
     "live.slot_line", live=True)
dial("inbox", ["mid_turn", "at_stop"], "mid_turn", "when deck tell reaches a session", "live._pop", live=True)
dial("check", ["none", "tests", "task_string"], "none", "check run when a step is done", "session note", live=True)
dial("escalation", ["none", "effort_up", "model_up", "ask_max"], "none", "after a failed check",
     "pool (a failed worker task re-runs once a step up), session note", live=True)
dial("pool_warm", [0, 1, 2], 1, "warm workers kept for this kind", "pool.refill", live=True, numeric=True)
dial("batch", ["split", "batch"], "split", "small tasks share one worker or one each", "pool.run", live=True)
dial("schedule", ["now", "while_warm"], "now", "start now, or while a cache is warm",
     "live.hand_on (while_warm)", live=True)
dial("ask_first", ["no", "yes"], "no", "ask the user to confirm the plan before work", "session start", live=True)
dial("reply_len", ["terse", "normal", "full"], "normal", "reply length asked for", "session start", live=True)
dial("flow", ["none", "bugfix", "feature", "session-review"], "none", "flow template that seeds the steps", "deck task add", live=True)

ORDER = list(D)
FIRST = ["model", "effort", "start", "handoff", "rebirth_at"]  # learning starts with these (build step 6)


def options(name: str) -> list:
    return D[name]["options"]


def fixed(name: str, kind: str = "", risk: str = "") -> object:
    """The fixed rule: Deck's old behaviour, a little shaped by the task (an architecture change starts one step
    dearer on model and effort; a trivial one a step cheaper)."""
    d = D[name]
    v = d["fixed"]
    if name in ("model", "effort") and risk in ("architecture", "trivial"):
        return step(name, v, +1 if risk == "architecture" else -1)
    return v


def step(name: str, value, by: int):
    o = options(name)
    i = o.index(value) if value in o else 0
    return o[max(0, min(len(o) - 1, i + by))]


def near(name: str, value, other) -> bool:
    """Within one step of value."""
    o = options(name)
    if value not in o or other not in o:
        return False
    return abs(o.index(value) - o.index(other)) <= 1
