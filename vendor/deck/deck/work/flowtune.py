"""Flows that learn from the tasks made from them: which steps sessions skip, and which they add again and again.

A flow is a fixed TOML list. Sessions working a task made from it tick some steps, leave others open at `deck done`,
and add their own (`deck step ID TEXT`). Read over every done task of one flow, that is the flow's real shape:

  skipped  a flow step left open when the task was done, in at least `skip_share` of the tasks that had it
  added    a step not in the flow, added (same words) in at least `add_share` of the tasks and at least 2 of them

`deck flow tune NAME` shows both with their counts; nothing is proposed below `min_tasks` done tasks.
`deck flow tune NAME --apply` writes the proposal to DECK_HOME/flows/NAME.toml (this machine's flows win over the
shared ones of the same name) and keeps what that file held before in DECK_HOME/flows-history/. All by code.
"""
import os
import re
import time

from deck.work import flows
from deck.base import store

MIN_TASKS = 3
SKIP_SHARE = 0.5
ADD_SHARE = 0.5


def _key(text: str) -> str:
    return " ".join(re.findall(r"\w+", str(text).lower()))


def _text(step) -> str:
    return step.get("text", "") if isinstance(step, dict) else str(step)


def study(s: dict, name: str) -> dict:
    """The record of flow `name` over the done tasks made from it."""
    spec = flows.get(name)
    fsteps = list(spec.get("steps", []))
    fkeys = [_key(_text(x)) for x in fsteps]
    tasks = [t for t in s.get("tasks", []) if t.get("flow") == name and t.get("status") == "done"]
    per = {k: {"had": 0, "open": 0} for k in fkeys}
    added: dict = {}
    for t in tasks:
        seen = set()
        for st in t.get("steps", []):
            k = _key(st.get("text", ""))
            if k in per and k not in seen:
                per[k]["had"] += 1
                per[k]["open"] += 0 if st.get("done") else 1
            elif k and k not in per and k not in seen:
                a = added.setdefault(k, {"text": st.get("text", ""), "tasks": 0, "done": 0})
                a["tasks"] += 1
                a["done"] += 1 if st.get("done") else 0
            seen.add(k)
    return {"flow": name, "tasks": len(tasks), "steps": fsteps, "keys": fkeys, "per": per, "added": added}


def propose(r: dict, min_tasks: int = MIN_TASKS, skip_share: float = SKIP_SHARE, add_share: float = ADD_SHARE) -> dict:
    """Which flow steps to drop and which added steps to take in; nothing below min_tasks done tasks."""
    if r["tasks"] < min_tasks:
        return {"drop": [], "add": [], "why": f"{r['tasks']} done task(s) from flow {r['flow']}; {min_tasks} needed"}
    drop = [k for k in r["keys"] if r["per"][k]["had"] and r["per"][k]["open"] / r["per"][k]["had"] >= skip_share]
    add = [a for a in r["added"].values() if a["tasks"] >= 2 and a["tasks"] / r["tasks"] >= add_share]
    return {"drop": drop, "add": add, "why": ""}


def new_steps(r: dict, prop: dict) -> list:
    keep = [st for st, k in zip(r["steps"], r["keys"]) if k not in prop["drop"]]
    return keep + [a["text"] for a in prop["add"]]


def _toml_str(v: str) -> str:
    return '"' + str(v).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def _toml_val(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, list):
        return "[" + ", ".join(_toml_val(x) for x in v) + "]"
    return _toml_str(v)


def to_toml(spec: dict, steps: list) -> str:
    lines = [f"{k} = {_toml_val(v)}" for k, v in spec.items()
             if k not in ("steps", "file", "broken") and isinstance(v, (str, int, float, bool, list))]
    lines.append("steps = [")
    for st in steps:
        if isinstance(st, dict):
            lines.append("  { " + ", ".join(f"{k} = {_toml_val(v)}" for k, v in st.items()) + " },")
        else:
            lines.append(f"  {_toml_str(st)},")
    lines.append("]")
    return "\n".join(lines) + "\n"


def apply(name: str, steps: list) -> str:
    """Write the tuned flow to DECK_HOME/flows/NAME.toml; the file it replaces goes to DECK_HOME/flows-history/."""
    spec = flows.get(name)
    d = store.path("flows")
    os.makedirs(d, exist_ok=True)
    out = os.path.join(d, name + ".toml")
    kept = ""
    if os.path.exists(out):
        h = store.path("flows-history")
        os.makedirs(h, exist_ok=True)
        kept = os.path.join(h, f"{name}-{time.strftime('%Y%m%d-%H%M%S', time.gmtime())}.toml")
        os.replace(out, kept)
    spec = dict(spec, about=spec.get("about", "") or name)
    text = to_toml(spec, steps)
    with open(out, "w", encoding="utf-8") as f:
        f.write(text)
    flows.get(name)  # it must load back; a broken write raises here
    return f"flow {name}: {len(steps)} steps written to {out}" + (f"; the old file is {kept}" if kept else "")
