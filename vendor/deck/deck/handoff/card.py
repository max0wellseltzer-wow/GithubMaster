"""The card: what a fresh session, a new model or a standby worker needs to go on, built by code, capped in bytes.

Taken from Max's own formats: packet.handbrief (6 parts, ~1.5 KB, "closed, never do again"), the SLOP state packet
(sealed paths, explicit non-actions, a confirmation line), assay's handoff (done / not done / next) and mindpack's
label (a new model gets a rebuild, not a restore). No model writes it; Deck rebuilds it from its state each time.
"""
import hashlib
import os
import subprocess
import threading
import time

from deck.base import core, store
from deck.handoff import library
from deck.remember import memory, proof, workset

CAP = int(os.environ.get("DECK_CARD_BYTES") or 1500)
CHUNK = 7  # working memory: no section lists more than seven items


_GIT: dict = {}  # cwd -> [time read, lines, refreshing]; git status of a big repo takes 100+ ms, never on a hook's path
_GIT_LOCK = threading.Lock()


def _git_read(cwd: str) -> list:
    try:
        out = subprocess.run(["git", "-C", cwd, "status", "--short"], capture_output=True, text=True, timeout=3,
                             encoding="utf-8", errors="replace").stdout
    except (OSError, subprocess.SubprocessError, ValueError):
        return []
    return [ln.strip() for ln in (out or "").splitlines() if ln.strip()]


def _refresh(cwd: str) -> list:
    began, got = time.time(), []
    try:
        got = _git_read(cwd)
    finally:  # always ends the refresh, and an older reading never overwrites a newer one
        with _GIT_LOCK:
            cur = _GIT.get(cwd)
            if not cur or cur[0] <= began:
                _GIT[cwd] = [began, got, 0]
            elif cur[2]:
                cur[2] = 0
    return got


def _git_changed(cwd: str, wait: bool = False) -> list:
    """Uncommitted files. wait=False (a hook inside the live link): the last reading, refreshed in the background, so
    a prompt never pays for git status; the card is at most one prompt behind. wait=True: read now."""
    if not cwd or not os.path.isdir(cwd):
        return []
    if wait:
        return _refresh(cwd)
    now = time.time()
    with _GIT_LOCK:
        got = _GIT.get(cwd)
        if got and (now - got[0] < 2 or 0 < now - got[2] < 10):  # fresh, or a refresh is running (not stuck)
            return got[1]
        _GIT[cwd] = [got[0] if got else 0, got[1] if got else [], now]
    try:
        threading.Thread(target=_refresh, args=(cwd,), daemon=True).start()
    except RuntimeError:
        pass
    return got[1] if got else []


def last_run(s: dict, task: dict) -> dict:
    """The newest string run for TASK: one recorded with its id, its gate, or one a session on it ran."""
    sids = {k[:8] for k, v in (s.get("sessions") or {}).items() if v.get("task") == task["id"]}
    for r in reversed(s.get("runs") or []):
        if r.get("task") == task["id"] or (task.get("gate") and r.get("string") == task["gate"]) or r.get("sid") in sids:
            return r
    return {}


def immune_pins(s: dict, task: dict) -> list:
    """The corrections pinned to this task's kind (deck/handoff/route.py immune), newest first, at most 3."""
    from deck.handoff import route
    tag = "kind:" + route.kind_of(task.get("title") or "")
    got = [n for n in s["notes"].values() if "immune" in (n.get("tags") or []) and tag in (n.get("tags") or [])]
    return [" ".join(n["text"].split())[:140] for n in got[::-1][:3]]


def build(s: dict, sid: str = "", last: str = "", cwd: str = "", model: str = "", wait: bool = True,
          cap: int = 0) -> str:
    task = core.session_task(s, sid)
    proj = s["projects"].get((task or {}).get("project") or s.get("focus") or "", {})
    head = (f"DECK CARD | task {task['id']}: {' '.join(task['title'].split())}" if task else "DECK CARD | no task") + \
        (f" | from session {sid[:8]}" if sid else "") + (f" | now on {model}: a rebuild, not a restore" if model else "")
    parts = [head]
    mine = own_handoff(sid) if sid else ""
    if mine:  # the session's own words at its stopping point: the most exact line on the card, so it comes first
        parts.append("HANDOFF (the last session wrote it as it stopped):\n" + mine)
    if proj.get("goal"):
        parts.append(f"GOAL: {proj['goal']}" + (f" (done when: {proj['done_when']})" if proj.get("done_when") else ""))
    if task:
        done = [x["text"] for x in task.get("steps", []) if x["done"]]
        todo = [x["text"] for x in task.get("steps", []) if not x["done"]]
        if done:
            parts.append("DONE: " + "; ".join(done[-3:]))
        if todo:
            parts.append("NEXT: " + "; ".join(todo[:3]))
        dec = core.decisions_for(s, task)
        if dec:
            parts.append("DECIDED, DO NOT REOPEN: " + "; ".join(f"{d['id']} {d['text'][:140]}" for d in dec[:CHUNK])
                         + (f" (+{len(dec) - CHUNK}: deck decisions)" if len(dec) > CHUNK else ""))
        pins = immune_pins(s, task)
        if pins:  # immune memory: what Max had to say twice about this kind of task
            parts.append("MAX SAID THIS TWICE: " + "; ".join(pins))
        if task.get("paths"):
            parts.append("ONLY IN: " + ", ".join(task["paths"][:CHUNK])
                         + (f" (+{len(task['paths']) - CHUNK})" if len(task["paths"]) > CHUNK else ""))
        r = last_run(s, task)
        if r and not r.get("ok"):  # the last run failed: a handoff that forgets it cannot lose it here
            bad = [x for x in r.get("steps") or [] if x.get("code")]
            why = r.get("tail") or (f"{bad[-1].get('step', '')} -> exit {bad[-1].get('code')}" if bad else "")
            parts.append(f"LAST RUN FAILED: {r.get('string', '')}: " + " ".join(str(why).split())[-200:])
        if task.get("handoff") and not mine:
            parts.append("HANDOFF: " + core.clip_handoff(task["handoff"]["text"]))
    if last and not mine:
        parts.append("WHERE IT STOPPED: " + " ".join(last.split())[-400:])
    if cwd:  # the last check results, kept by code (deck/lace/res_judicata.py): a handoff never has to carry them
        try:
            from deck.lace import enabled, res_judicata
            checks = res_judicata.last_lines(cwd) if enabled("res_judicata") else ""
        except Exception as e:  # noqa: BLE001 a card is never lost for a brace
            from deck.base import errlog
            errlog.note("card checks", e, quiet=True)
            checks = ""
        if checks:
            parts.append("CHECKS (" + "; ".join(x.strip() for x in checks.splitlines()[1:4]) + ")")
    changed = _git_changed(cwd, wait)
    if changed:
        parts.append(f"UNCOMMITTED in {cwd}: " + ", ".join(changed[:8]) + (f" (+{len(changed) - 8})" if len(changed) > 8 else ""))
    q = " ".join([task["title"]] + [x["text"] for x in task.get("steps", []) if not x["done"]][:2]) if task else ""
    if q:
        hits = memory.rank(s, q, 3, tag="sealed")
        if hits:
            parts.append("CLOSED, NEVER DO AGAIN: " + "; ".join(s["notes"][k]["text"][:140] for _, k in hits))
        sealed = {k for _, k in hits}
    qs = memory.questions(s, task) if task else []
    if qs:
        parts.append("OPEN QUESTIONS (deck answer KEY TEXT once you know): "
                     + "; ".join(f"{k}: {s['notes'][k]['text'][:120]}" for k in qs))
    ws = workset.files(([sid] if sid else []) + [k for k, v in s["sessions"].items()
                                                  if task and v.get("task") == task["id"] and k != sid])
    sp = spans(([sid] if sid else []) + [k for k, v in s["sessions"].items()
                                         if task and v.get("task") == task["id"] and k != sid], cwd)
    if sp:  # Block B (2026-12-07): fresh sessions re-read whole files the card named; point at the lines instead
        parts.append("EDITED SPANS (where the last session's edits are; open one only if your task needs it, and "
                     "then only that range with offset and limit): " + sp)
    if ws:
        parts.append("FILES (what the last session touched, e = edits, r = reads; not a reading list; open only "
                     "what your task names): " + workset.text(ws))
    if q:
        ptr = [next((x for x in ("lesson", "episode") if x in (s["notes"][k].get("tags") or [])), "note") + " " + k
               + (" (maybe stale)" if memory.stale_mark(s, k, cwd) else "")
               for k in proof.held(s, [k for _, k in memory.rank(s, q, 3, exclude=sealed | {f"episode-{task['id']}"})])]
        ptr += [f"lib {e['name']}" for e in library.find(q, top=3)]
        if ptr:
            parts.append("LOOK UP ONLY IF NEEDED (deck get / deck lib get): " + ", ".join(ptr))
    parts.append(f"FIRST LINE OF YOUR ANSWER: card loaded: {task['id'] if task else 'no task'}. Then go on from "
                 + ("the HANDOFF's Next." if mine else "NEXT."))
    if not cap:
        from deck.handoff import route
        cap = int(route.value(sid, "card_cap", CAP) or CAP) if sid else CAP
    from deck.handoff import cardlearn  # over the cap: optional sections by how this project's sessions use them (step 9)
    return "\n".join(cardlearn.pack(parts, cap, (task or {}).get("project") or s.get("focus") or ""))


def _enclosing(tree, line: int):
    """(start, end, name) of the innermost def or class holding line, or None."""
    import ast
    best = None
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.end_lineno \
                and n.lineno <= line <= n.end_lineno and (not best or n.lineno >= best[0]):
            best = (min([n.lineno] + [d.lineno for d in n.decorator_list]), n.end_lineno, n.name)
    return best


def spans(sids: list, cwd: str = "", top: int = 6, width: int = 30) -> str:
    """Where the edits of these sessions landed, as line ranges to read: the enclosing function or class in a .py
    file (by ast, now), else the edited line +-width/2. Merged per file, newest edits first; '' when none known."""
    import ast
    out = []
    for path, lines in sorted(workset.edited_lines(sids).items(), key=lambda kv: -len(kv[1])):
        f = path if os.path.isabs(path) else os.path.join(cwd or ".", path)
        try:
            with open(f, encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except OSError:
            continue
        n_lines = text.count("\n") + 1
        tree = None
        if f.endswith(".py"):
            try:
                tree = ast.parse(text)
            except (SyntaxError, ValueError):
                tree = None
        got = []
        for ln in sorted(set(lines)):
            if ln > n_lines:
                continue
            enc = _enclosing(tree, ln) if tree else None
            got.append(enc or (max(1, ln - width // 2), min(n_lines, ln + width // 2), ""))
        got.sort()
        merged = []
        for a, b, name in got:
            if merged and a <= merged[-1][1] + 3:
                pa, pb, pn = merged[-1]
                merged[-1] = (pa, max(pb, b), pn if pn == name or not name else (pn + "/" + name if pn else name))
            else:
                merged.append((a, b, name))
        if merged:
            out.append(path + " " + ", ".join(f"L{a}-{b}" + (f" {nm}()" if nm else "") for a, b, nm in merged[:4]))
        if len(out) >= top:
            break
    return "; ".join(out)


HANDOFF_CAP = 900  # inside the card's CAP (1500 bytes), with room for the head and the confirmation line


def _handoff_file(sid: str) -> str:
    return os.path.join(store.path("handoffs"), f"{sid}.md")


def save_handoff(sid: str, text: str) -> str:
    """The handoff a session wrote at its stopping point (DECK_HOME/handoffs/SID.md); every card of it carries it."""
    text = text.strip()[:HANDOFF_CAP]
    if sid and text:
        os.makedirs(store.path("handoffs"), exist_ok=True)
        with open(_handoff_file(sid), "w", encoding="utf-8") as f:
            f.write(text)
    return text


def own_handoff(sid: str) -> str:
    try:
        with open(_handoff_file(sid), encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def stamp(text: str) -> str:
    return hashlib.sha1(text.encode()).hexdigest()[:10]
