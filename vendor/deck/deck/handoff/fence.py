"""Chesterton's fence: before a session removes lines, say why they are there (the commit that added them, the notes
about the file). Once per file per session, never a refusal. Max's switch: deck fence on."""
import os
import subprocess

from deck.run import runner
from deck.base import store


def removed_lines(tool: str, inp: dict) -> list:
    pairs = []
    if tool == "Edit":
        pairs = [(inp.get("old_string") or "", inp.get("new_string") or "")]
    elif tool == "MultiEdit":
        pairs = [(e.get("old_string") or "", e.get("new_string") or "") for e in inp.get("edits") or [] if isinstance(e, dict)]
    out = []
    for old, new in pairs:
        keep = {x.strip() for x in str(new).splitlines()}
        out += [x for x in str(old).splitlines() if len(x.strip()) >= 4 and x.strip() not in keep]
    return out


def _seen_file(sid: str) -> str:
    safe = "".join(ch for ch in sid if ch.isalnum() or ch in "-_")[:64] or "x"
    return os.path.join(store.home(), "fence", safe + ".txt")


def _seen(sid: str) -> set:
    try:
        with open(_seen_file(sid), encoding="utf-8") as f:
            return set(f.read().splitlines())
    except OSError:
        return set()


def _mark(sid: str, path: str) -> None:
    try:
        os.makedirs(os.path.dirname(_seen_file(sid)), exist_ok=True)
        with open(_seen_file(sid), "a", encoding="utf-8") as f:
            f.write(path + "\n")
    except OSError:
        pass


def blame(path: str, line: str) -> str:
    """'abc1234 subject (author, date)' of the commit that added this line, or ''."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            rows = f.read().splitlines()
    except OSError:
        return ""
    n = next((i for i, x in enumerate(rows, 1) if x == line), 0)
    if not n:
        return ""
    try:
        p = subprocess.run(["git", "blame", "--porcelain", "-L", f"{n},{n}", "--", os.path.basename(path)],
                           cwd=os.path.dirname(path) or ".", capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=5)
    except (OSError, subprocess.SubprocessError):
        return ""
    lines = p.stdout.splitlines()
    if p.returncode or not lines or lines[0].startswith("0" * 40):
        return ""
    info = dict(x.split(" ", 1) for x in lines[1:] if " " in x and not x.startswith("\t"))
    import time
    when = time.strftime("%Y-%m-%d", time.gmtime(int(info.get("author-time", "0") or 0)))
    return f"{lines[0][:7]} \"{info.get('summary', '')}\" ({info.get('author', '?')}, {when})"


def notes_about(s: dict, path: str, cwd: str = "", top: int = 2) -> list:
    rel = os.path.relpath(path, cwd).replace("\\", "/") if cwd and os.path.isabs(path) else path.replace("\\", "/")
    base = os.path.basename(path)
    out = []
    for k, n in s.get("notes", {}).items():
        if "archived" in (n.get("tags") or []):
            continue
        if rel in (n.get("files") or []) or (len(base) > 3 and base in n.get("text", "")):
            out.append(f"{k}: {' '.join(n['text'].split())[:140]}")
    return out[:top]


def note(s: dict, sid: str, tool: str, inp: dict, cwd: str = "") -> str:
    if not store.config().get("fence") or not runner.is_agent() or not isinstance(inp, dict):
        return ""
    path = str(inp.get("file_path") or "")
    gone = removed_lines(tool, inp)
    if not path or not gone or path in _seen(sid or "x"):
        return ""
    if not os.path.isabs(path) and cwd:
        path = os.path.join(cwd, path)
    why = next((b for b in (blame(path, x) for x in gone[:5]) if b), "")
    notes = notes_about(s, path, cwd)
    if not why and not notes:
        return ""
    _mark(sid or "x", str(inp.get("file_path")))
    out = f"deck fence (know why it is there before removing it): in {os.path.basename(path)}"
    if why:
        out += f", the lines you remove came in with {why}"
    if notes:
        out += ". Notes on this file: " + "; ".join(notes)
    return out + ". If the reason still holds, keep them; if not, go ahead."
