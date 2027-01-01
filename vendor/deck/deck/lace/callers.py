"""callers: an edit that changes a function's parameters is told, once, where that function is called.

What it removes: the broken caller. A session changes `def parse(s)` to `def parse(s, strict)`, its own test passes,
and three other files still call `parse(x)`. Finding them is a search the model often skips. Here, by code, after an
Edit/MultiEdit (PostToolUse): when the old text holds `def NAME(...)` or `function NAME(...)` and the new text holds
the same NAME with a different parameter list, Deck runs `git grep -n -F "NAME("` in the repo (outside git: the same
search over the edited file's folder, files of its extension, at most 400) and adds the call
sites outside the definition (at most 12) as one line of context. Nothing is said when there are none.

Adjacent to doneproof on the "blast radius" axis: doneproof asks whether the change ran; callers asks what else the
change touches. It never blocks: it adds context (PostToolUse `additionalContext`, https://code.claude.com/docs/en/hooks).

Cost: one `git grep` (5 s cap) per signature change; nothing on any other edit. Once per name per session.
"""
import os
import re

from . import common

NAME = "callers"
ABOUT = "an edit that changes a function's parameters gets its call sites in the repo as one line of context"
SIG = re.compile(r"(?:\bdef|\bfunction|\bfunc|\bfn)\s+([A-Za-z_]\w{0,60})\s*\(([^)\n]{0,300})\)")


def changed(old: str, new: str) -> list:
    """Names whose parameter list differs between the old and the new text."""
    before = {m.group(1): re.sub(r"\s+", "", m.group(2)) for m in SIG.finditer((old or "")[:20000])}
    after = {m.group(1): re.sub(r"\s+", "", m.group(2)) for m in SIG.finditer((new or "")[:20000])}
    return [n for n in before if n in after and before[n] != after[n]]


def post_tool(ev):
    if ev.tool not in ("Edit", "MultiEdit"):
        return None
    pairs = [(ev.inp.get("old_string"), ev.inp.get("new_string"))]
    if ev.tool == "MultiEdit" and isinstance(ev.inp.get("edits"), list):
        pairs = [(e.get("old_string"), e.get("new_string")) for e in ev.inp["edits"] if isinstance(e, dict)]
    names = []
    for old, new in pairs:
        names += [n for n in changed(str(old or ""), str(new or "")) if n not in names]
    if not names:
        return None
    s = common.sess_load(ev.sid, NAME)
    names = [n for n in names if n not in (s.get("told") or [])]
    path = str(ev.inp.get("file_path") or "")
    top = common.root(os.path.dirname(path) or ev.cwd) or common.root(ev.cwd)
    if not names:
        return None
    lines = []
    for n in names[:3]:
        out = common.git(top, "grep", "-n", "-F", f"{n}(", "--", ".") if top else \
            _scan(os.path.dirname(path) or ev.cwd, f"{n}(", os.path.splitext(path)[1])
        for ln in out.splitlines():
            if re.search(rf"(?:\bdef|\bfunction|\bfunc|\bfn)\s+{re.escape(n)}\s*\(", ln):
                continue  # the definition itself
            lines.append(ln[:160])
            if len(lines) >= 12:
                break
    s["told"] = sorted(set(s.get("told") or []) | set(names))[-100:]
    common.sess_save(ev.sid, NAME, s)
    if not lines:
        return None
    return {"context": f"deck callers: {', '.join(names[:3])} changed its parameters; call sites to check: "
                       + " | ".join(lines)}


def _scan(folder: str, needle: str, ext: str, cap: int = 400) -> str:
    """`git grep -n -F` for a folder that is not a git repo (bench/brace round 4: callers stayed quiet in a plain
    folder although every run changed a signature). Files with the edited file's extension, at most `cap`."""
    out, seen = [], 0
    for d, subs, files in os.walk(folder or "."):
        subs[:] = [x for x in subs if not x.startswith(".") and x not in ("node_modules", "__pycache__", "venv")]
        for f in files:
            if ext and not f.endswith(ext):
                continue
            seen += 1
            if seen > cap:
                return "\n".join(out)
            fp = os.path.join(d, f)
            try:
                with open(fp, encoding="utf-8", errors="replace") as fh:
                    for k, ln in enumerate(fh, 1):
                        if needle in ln:
                            out.append(f"{os.path.relpath(fp, folder).replace(os.sep, '/')}:{k}:{ln.rstrip()}")
            except OSError:
                continue
    return "\n".join(out)


def forget(sid: str) -> None:
    common.sess_save(sid, NAME, {})
