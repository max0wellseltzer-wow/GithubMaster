"""The stop freshness gate: the slot passes on only after the holder's card is current and its open items are in
Deck's task list (SLOP turn_closure.py: a turn is not over until its gate is green, whatever the prose says).

At Stop, when another session waits for the slot, the live link marks the slot closing instead of passing it. This
module then, off the hook's path: reads the session's open items from its transcript (todo-list items not completed,
and "- [ ]" lines in its last words), adds each missing one as a step of its task (or to a task or note of its own),
writes the card as of now (DECK_HOME/cards/SID.md), and tells the live link the turn is closed, which passes the slot.
No model, no tokens. If the gate fails or hangs, the live link passes the slot after DECK_CLOSE_WAIT seconds anyway:
Deck never holds Claude up.
"""
import json
import os
import re

from deck.base import core, errlog, store

BOX = re.compile(r"^\s*[-*]\s*\[ \]\s+(.+?)\s*$", re.M)


def open_items(transcript: str, tail: int = 2_000_000) -> list:
    """What the session left open: its newest todo list's items not completed (TodoWrite, or TaskCreate/TaskUpdate),
    plus unticked "- [ ]" lines in its last reply. Reads only the transcript's tail."""
    try:
        with open(transcript, "rb") as f:
            f.seek(max(0, os.fstat(f.fileno()).st_size - tail))
            rows = f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return []
    todos, tasks, made, last = None, {}, {}, ""
    for ln in rows:
        if '"assistant"' not in ln and '"tool_result"' not in ln:
            continue
        try:
            row = json.loads(ln)
            msg = row.get("message") or {}
        except (ValueError, AttributeError):
            continue
        if not isinstance(msg, dict) or not isinstance(msg.get("content"), list):
            continue
        text = []
        for p in msg["content"]:
            if not isinstance(p, dict):
                continue
            if p.get("type") == "tool_result" and p.get("tool_use_id") in made:  # "Task #N created": Claude's own id
                m = re.search(r"#(\d+)", json.dumps(p.get("content")))
                if m:
                    tasks[m.group(1)] = [made.pop(p["tool_use_id"]), "pending"]
                continue
            if row.get("type") != "assistant":
                continue
            inp = p.get("input") if isinstance(p.get("input"), dict) else {}
            if p.get("type") == "tool_use" and p.get("name") == "TodoWrite" and isinstance(inp.get("todos"), list):
                todos = [(str(x.get("content") or ""), str(x.get("status") or "")) for x in inp["todos"] if isinstance(x, dict)]
            elif p.get("type") == "tool_use" and p.get("name") == "TaskCreate" and inp.get("subject"):
                made[p.get("id")] = str(inp["subject"])
            elif p.get("type") == "tool_use" and p.get("name") == "TaskUpdate" and str(inp.get("taskId")) in tasks:
                if inp.get("status"):  # an id Deck never saw created (cut off, or another list) is left alone
                    tasks[str(inp["taskId"])][1] = str(inp["status"])
            elif p.get("type") == "text":
                text.append(p.get("text") or "")
        if text:
            last = "\n".join(text)
    items = [c for c, st in (todos or []) if c and st != "completed"]
    items += [x[0] for x in tasks.values() if x[1] not in ("completed", "deleted")]
    items += [f"{x} (from the session's last reply)" for x in BOX.findall(last)]  # its own words: marked as such
    out, seen = [], set()
    for x in items:
        x = " ".join(x.split())[:200]
        if x and x.lower() not in seen:
            seen.add(x.lower())
            out.append(x)
    return out[:20]


def file_items(sid: str, items: list) -> str:
    """Each open item not yet in Deck goes in: a step of the session's task, else a task of its own in the focus
    project, else a note. Returns what was done ("" when everything was already there)."""
    if not items:
        return ""
    s = core.state()
    tid = (s["sessions"].get(sid) or {}).get("task")  # only the task this session claimed, never another's
    task = next((t for t in s["tasks"] if t["id"] == tid and t["status"] != "done"), None) if tid else None
    if task:
        have = {x["text"].lower() for x in task.get("steps", [])}
        new = [x for x in items if x.lower() not in have]
        for x in new:
            core.change("step_add", tid=task["id"], text=x)
        return f"{len(new)} open item(s) added to {task['id']}" if new else ""
    title = f"open items from session {sid[:8]}"
    if s.get("focus"):
        old = next((t for t in s["tasks"] if t["title"] == title and t["status"] != "done"), None)
        if old:
            have = {x["text"].lower() for x in old.get("steps", [])}
            new = [x for x in items if x.lower() not in have]
            for x in new:
                core.change("step_add", tid=old["id"], text=x)
            return f"{len(new)} open item(s) added to {old['id']}" if new else ""
        return core.change("task_add", title=title, steps=items)
    key = f"open-{sid[:8]}"
    text = "; ".join(items)
    if (s["notes"].get(key) or {}).get("text") == text:
        return ""
    core.change("note_set", key=key, text=text, tags=["open"])
    return f"{len(items)} open item(s) kept in note {key}"


def close(sid: str, transcript: str, cwd: str, snap) -> dict:
    """The gate. snap(sid, transcript, cwd) writes the card. Returns what it did; never raises."""
    did = {"filed": "", "card": False}
    try:
        did["filed"] = file_items(sid, open_items(transcript) if transcript else [])
    except Exception as e:  # noqa: BLE001
        did["filed"] = f"not filed: {e}"
    try:
        snap(sid, transcript, cwd)
        did["card"] = os.path.isfile(os.path.join(store.path("cards"), f"{sid}.md"))
    except Exception as e:  # noqa: BLE001
        errlog.note("closure card", e, quiet=True)
    return did
