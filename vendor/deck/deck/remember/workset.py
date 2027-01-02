"""The working set: which files a session reads and edits, recorded by code on every tool call (no tokens).

A fresh session, a rebirth or a new model spends its first turns finding the files the work lives in. Deck already
watched the old session find them: every Read, Edit, Write and NotebookEdit appends one line to
DECK_HOME/workset/<sid>.tsv (time, r or e, path). The card then names the task's files, edits first, so the next
context starts where the last one had to search its way to. No Deck imports: the fast hook path loads it too.
"""
import os
import re
import time

READS = {"Read": "file_path"}
EDITS = {"Edit": "file_path", "Write": "file_path", "MultiEdit": "file_path", "NotebookEdit": "notebook_path"}
KEEP_DAYS = 30


def _home() -> str:
    return os.environ.get("DECK_HOME") or os.path.join(os.path.expanduser("~"), ".deck")


def folder() -> str:
    return os.path.join(_home(), "workset")


def _rel(path: str, cwd: str) -> str:
    p = path.replace("\\", "/")
    c = (cwd or "").replace("\\", "/").rstrip("/")
    if c and p.startswith(c + "/"):
        return p[len(c) + 1:]
    return p


def size_of(resp) -> int:
    """Characters a Read put into the context (its file content), without serialising the whole response."""
    if isinstance(resp, dict):
        f = resp.get("file")
        if isinstance(f, dict) and isinstance(f.get("content"), str):
            return len(f["content"])
        c = resp.get("content") or resp.get("output") or resp.get("stdout")
        return len(c) if isinstance(c, str) else 0
    return len(resp) if isinstance(resp, str) else 0


CARD_ASK = re.compile(r"\bdeck\s+(brief|card)\b")


def card_ask(tool: str, inp) -> bool:
    """The call asks for the whole card or brief (the change-only card's quality test counts these)."""
    if tool.startswith("mcp__") and tool.rsplit("__", 1)[-1] in ("deck_brief", "deck_card"):
        return True
    return tool in ("Bash", "PowerShell") and isinstance(inp, dict) and bool(CARD_ASK.search(str(inp.get("command") or "")))


def path_of(tool: str, inp) -> str:
    """The file a Read or an edit tool call touched, as given (absolute): '' for anything else."""
    key = READS.get(tool) or EDITS.get(tool)
    return str(inp.get(key) or "") if key and isinstance(inp, dict) else ""


def record(sid: str, tool: str, inp, cwd: str = "", size: int = 0) -> bool:
    """One line for a file this tool call read or changed (a read also logs its size, for deck memory eval).
    False when it touched no file (or there is no sid)."""
    if not sid or not isinstance(inp, dict):
        return False
    key, kind = (READS.get(tool), "r") if tool in READS else (EDITS.get(tool), "e")
    path = str(inp.get(key) or "") if key else ""
    if not path or "\t" in path or "\n" in path:
        return False
    line = edit_line(tool, inp, path, cwd) if kind == "e" else 0
    try:
        os.makedirs(folder(), exist_ok=True)
        safe = "".join(ch for ch in sid if ch.isalnum() or ch in "-_")[:64] or "x"
        with open(os.path.join(folder(), safe + ".tsv"), "a", encoding="utf-8") as f:
            f.write(f"{time.time():.0f}\t{kind}\t{_rel(path, cwd)}\t{int(size) if size else ''}"
                    + (f"\t{line}" if line else "") + "\n")
        return True
    except OSError:
        return False


def edit_line(tool: str, inp: dict, path: str, cwd: str = "") -> int:
    """The line an edit landed on (after it), found by its new text; 1 for a whole-file Write; 0 when unknown."""
    if tool == "Write":
        return 1
    new = str(inp.get("new_string") or "")
    if not new and isinstance(inp.get("edits"), list) and inp["edits"] and isinstance(inp["edits"][0], dict):
        new = str(inp["edits"][0].get("new_string") or "")
    new = new.strip()[:200]
    if not new:
        return 0
    f = path if os.path.isabs(path) else os.path.join(cwd or ".", path)
    try:
        if os.path.getsize(f) > 4_000_000:
            return 0
        with open(f, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError:
        return 0
    at = text.find(new)
    return text.count("\n", 0, at) + 1 if at >= 0 else 0


def edited_lines(sids: list) -> dict:
    """{path: [line, ...]} of every edit these sessions made whose line is known, newest last."""
    out: dict = {}
    for sid in sids:
        for _, kind, path, _, line in rows_of(sid, lines=True):
            if kind == "e" and line:
                out.setdefault(path, []).append(line)
    return out


def files(sids: list, top: int = 6) -> list:
    """[(path, edits, reads)] over these sessions, most edited first, then most read; at most top."""
    count: dict = {}
    for sid in sids:
        safe = "".join(ch for ch in sid if ch.isalnum() or ch in "-_")[:64]
        try:
            with open(os.path.join(folder(), safe + ".tsv"), encoding="utf-8") as f:
                rows = f.read().splitlines()
        except OSError:
            continue
        for ln in rows:
            bits = ln.split("\t")[:3]
            if len(bits) != 3:
                continue
            c = count.setdefault(bits[2], [0, 0, 0.0])
            c[0 if bits[1] == "e" else 1] += 1
            try:
                c[2] = max(c[2], float(bits[0]))
            except ValueError:
                pass
    rows = sorted(count.items(), key=lambda kv: (-kv[1][0], -kv[1][1], -kv[1][2]))
    return [(p, e, r) for p, (e, r, _) in rows[:top]]


def rows_of(sid: str, lines: bool = False) -> list:
    """[(time, kind, path, size)] of one session, in order; lines: (time, kind, path, size, line)."""
    safe = "".join(ch for ch in sid if ch.isalnum() or ch in "-_")[:64]
    out = []
    try:
        with open(os.path.join(folder(), safe + ".tsv"), encoding="utf-8") as f:
            for ln in f.read().splitlines():
                b = ln.split("\t")
                if len(b) >= 3:
                    try:
                        row = (float(b[0]), b[1], b[2], int(b[3]) if len(b) > 3 and b[3].isdigit() else 0)
                        out.append(row + ((int(b[4]) if len(b) > 4 and b[4].isdigit() else 0),) if lines else row)
                    except ValueError:
                        continue
    except OSError:
        pass
    return out


def sessions() -> list:
    try:
        return [n[:-4] for n in os.listdir(folder()) if n.endswith(".tsv")]
    except OSError:
        return []


def orientation(sid: str):
    """(reads, chars read) before the session's first edit; None when it never edited."""
    reads = chars = 0
    for _, kind, _, size in rows_of(sid):
        if kind == "e":
            return reads, chars
        reads += 1
        chars += size
    return None


# ---- step 3: the co-edit map ----

GIT_COMMIT = ("git commit", "git -c")


def edited_sets() -> dict:
    """{sid: set of files it edited} over every recorded session."""
    out = {}
    for sid in sessions():
        e = {p for _, kind, p, _ in rows_of(sid) if kind == "e"}
        if e:
            out[sid] = e
    return out


def partners(path: str, support: int = 3, conf: float = 0.6, sets: dict | None = None) -> list:
    """[(other, together, sessions that edited path)] for files edited with `path` in >= conf of its sessions."""
    sets = edited_sets() if sets is None else sets
    mine = [e for e in sets.values() if path in e]
    count: dict = {}
    for e in mine:
        for o in e - {path}:
            count[o] = count.get(o, 0) + 1
    n = len(mine)
    return sorted([(o, k, n) for o, k in count.items() if k >= support and k / n >= conf], key=lambda r: (-r[1], r[0]))


def commit_warning(sid: str, cmd: str) -> str:
    """After a git commit: files that usually change with what this session edited, and that it did not edit."""
    if not sid or "git" not in cmd or " commit" not in cmd:
        return ""
    sets = edited_sets()
    mine = sets.get("".join(ch for ch in sid if ch.isalnum() or ch in "-_")[:64]) or set()
    seen, out = set(), []
    for f in sorted(mine):
        for o, k, n in partners(f, sets={k: v for k, v in sets.items() if v is not mine}):
            if o not in mine and o not in seen:
                seen.add(o)
                out.append(f"{o} usually changes with {f} ({k}/{n} sessions)")
    return ("deck co-edit check: " + "; ".join(out[:3]) + ". Did this commit miss it?") if out else ""


def text(rows: list) -> str:
    return ", ".join(f"{p} (" + (f"e{e} " if e else "") + f"r{r})" for p, e, r in rows)


def prune(days: int = KEEP_DAYS) -> int:
    """Drop the files of sessions not seen for `days`. Returns how many went."""
    gone, cut = 0, time.time() - days * 86400
    try:
        for name in os.listdir(folder()):
            p = os.path.join(folder(), name)
            if os.path.getmtime(p) < cut:
                os.remove(p)
                gone += 1
    except OSError:
        pass
    return gone
