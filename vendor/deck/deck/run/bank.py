"""The bank: every shell output a session gets is kept once, by its content's hash, and never paid for twice.

A command a session runs again (same tool, folder and command line) is answered from what that context already holds:
  same output     a one-line pointer: the earlier output is still in the context, the whole text is in the bank
  changed output  only the changed lines (a unified diff against the earlier output) when that is less than half
                  the output; else the output goes through as it is
The ledger is per context: a session and each of its subagents (agent_id) apart, and forgotten when the context is
(SessionStart clear / compact / fork, PreCompact). Every answer names the blob, so `deck bank get HASH` brings the
whole text back; DECK_BANK=0 before a command (or "bank": false in config.json) lets its output through untouched.
Every saving is written to DECK_HOME/bank/ledger.jsonl as bytes in and bytes out, so `deck bank` reports measured
bytes, never an estimate. No Deck imports: the fast hook path (deck/hookrun.py) loads it.
"""
import difflib
import hashlib
import json
import os
import time


def _scrub():
    """deck/handoff/scrub.py's scrub: from the package on the full path, from deck/ on sys.path on the fast one (hookrun.py)."""
    import importlib
    return importlib.import_module("deck.handoff.scrub" if __package__ else "scrub").scrub


MIN_BYTES = 400  # a shorter output costs about what its pointer would
DIFF_SHARE = 0.5  # a diff is sent only when it is at most this share of the output it stands for
KEEP_BYTES = 64 << 20  # blobs kept, newest first


def home() -> str:
    return os.environ.get("DECK_HOME") or os.path.join(os.path.expanduser("~"), ".deck")


def root(*parts) -> str:
    return os.path.join(home(), "bank", *parts)


def enabled() -> bool:
    try:
        with open(os.path.join(home(), "config.json"), encoding="utf-8-sig") as f:
            return json.load(f).get("bank", True) is not False
    except (OSError, ValueError, AttributeError):
        return True


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()


def put(text: str) -> str:
    """Store text once under its hash (secrets masked first); the hash is returned either way."""
    scrub = _scrub()
    text = scrub(text)
    h = sha(text)
    p = root("blobs", h[:2], h)
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tmp = f"{p}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8", errors="replace", newline="") as f:
            f.write(text)
        os.replace(tmp, p)
    return h


def get(prefix: str) -> str | None:
    """A blob by its hash or a unique prefix of at least 8 characters."""
    prefix = "".join(c for c in prefix.lower() if c in "0123456789abcdef")
    if len(prefix) < 8:
        return None
    d = root("blobs", prefix[:2])
    try:
        hits = [n for n in os.listdir(d) if n.startswith(prefix) and not n.endswith(".tmp")]
    except OSError:
        return None
    if len(hits) != 1:
        return None
    with open(os.path.join(d, hits[0]), encoding="utf-8", errors="replace", newline="") as f:
        return f.read()


# ---- what one context holds ----

def context_id(sid: str, agent: str = "") -> str:
    raw = f"{sid}|{agent}" if agent else sid
    safe = "".join(c for c in raw if c.isalnum() or c in "-_|").replace("|", "~")[:100]
    return safe or "x"


def _seen_path(ctx: str) -> str:
    return root("seen", ctx + ".json")


def seen(ctx: str) -> dict:
    try:
        with open(_seen_path(ctx), encoding="utf-8") as f:
            got = json.load(f)
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_seen(ctx: str, rows: dict) -> None:
    p = _seen_path(ctx)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = f"{p}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(rows, f)
    os.replace(tmp, p)


def forget(sid: str) -> int:
    """The context was cleared or compacted: what it held is gone, for the session and each of its subagents."""
    n = 0
    base = context_id(sid)
    try:
        for name in os.listdir(root("seen")):
            if name == base + ".json" or name.startswith(base + "~"):
                os.remove(root("seen", name))
                n += 1
    except OSError:
        pass
    return n


def key(tool: str, cmd: str, cwd: str) -> str:
    return hashlib.sha1(f"{tool}\0{cwd}\0{' '.join(cmd.split())}".encode("utf-8", "replace")).hexdigest()[:16]


# ---- the ledger: measured bytes ----

def record(kind: str, before: int, after: int, sid: str = "") -> None:
    try:
        os.makedirs(root(), exist_ok=True)
        with open(root("ledger.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"t": round(time.time()), "kind": kind, "in": before, "out": after,
                                "sid": sid[:8]}) + "\n")
    except OSError:
        pass


def ledger(since: float = 0) -> dict:
    """{kind: {"n", "in", "out"}} summed from the ledger file."""
    out: dict = {}
    try:
        with open(root("ledger.jsonl"), encoding="utf-8") as f:
            for ln in f:
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                if r.get("t", 0) < since:
                    continue
                k = out.setdefault(r.get("kind", "?"), {"n": 0, "in": 0, "out": 0})
                k["n"] += 1
                k["in"] += int(r.get("in") or 0)
                k["out"] += int(r.get("out") or 0)
    except OSError:
        pass
    return out


# ---- the answer ----

def diff(old: str, new: str) -> str:
    return "\n".join(difflib.unified_diff(old.split("\n"), new.split("\n"), "earlier", "now", n=2, lineterm=""))


def answer(old: str | None, new: str, ref: str, runs: int, ago: float) -> str | None:
    """What the context gets instead of `new`, or None to let it through. Pure: the replay bench uses it too."""
    size = len(new.encode("utf-8", "replace"))
    if old is None or size < MIN_BYTES:
        return None
    when = f"{int(ago // 60)} min ago" if ago >= 60 else f"{int(ago)} s ago"
    if old == new:
        return (f"[deck bank: the same output as your run {runs} of this command ({when}); it is still in your "
                f"context above. Whole text: deck bank get {ref[:12]}]")
    d = diff(old, new)
    if len(d.encode("utf-8", "replace")) > size * DIFF_SHARE:
        return None
    return (f"[deck bank: this output differs from your run {runs} of this command ({when}) only in the lines below "
            f"(- earlier, + now). Whole text: deck bank get {ref[:12]}]\n{d}")


def hidden(raw: str, text: str) -> str:
    """A hash of raw's lines that are not in text, its masked copy: two runs can differ in what became [SECRET] alone."""
    kept = set(text.split("\n"))
    lines = [ln for ln in raw.split("\n") if ln not in kept] if raw != text else []
    return sha("\n".join(lines))[:16] if lines else ""


def shell_text(resp: dict) -> str:
    out, err = str(resp.get("stdout") or ""), str(resp.get("stderr") or "")
    return out + ("\n--- stderr ---\n" + err if err else "")


def repeat(tool: str, inp, resp, sid: str, cwd: str = "", agent: str = "", call_id: str = "") -> tuple:
    """(new tool output, bytes saved) for a shell command this context ran before, else (None, 0).
    Always remembers this output for the next run of the same command. call_id (the hook's tool_use_id): one tool
    call seen by two hooks (settings and skill, or a retried hook) is one run, never "the same as your run 1"."""
    if tool not in ("Bash", "PowerShell") or not isinstance(resp, dict) or not isinstance(inp, dict) or not sid:
        return None, 0
    if resp.get("isImage") or resp.get("interrupted") or not enabled():
        return None, 0
    cmd = str(inp.get("command") or "")
    if not cmd.strip() or "DECK_BANK=0" in cmd or "deck bank" in cmd or inp.get("run_in_background"):
        return None, 0
    scrub = _scrub()
    raw = shell_text(resp)
    text = scrub(raw)  # Block C: a secret a command printed is never kept in a blob
    try:
        ref = put(text)
        ctx, k, now = context_id(sid, agent), key(tool, cmd, cwd), time.time()
        rows = seen(ctx)
        last = rows.get(k)
        if call_id and last and last.get("id") == call_id:
            return None, 0
        old = get(last["sha"]) if last and last.get("sha") else None
        runs = int(last.get("runs") or 0) if last else 0
        under = hidden(raw, text)
        got = None  # what changed under the mask is in no diff: such an output goes through whole
        if last and str(last.get("hidden") or "") == under:
            got = answer(old, text, ref, runs, now - float(last.get("t") or now))
        rows[k] = {"sha": ref, "t": now, "runs": runs + 1, "id": call_id, **({"hidden": under} if under else {})}
        _save_seen(ctx, rows)
    except OSError:
        return None, 0
    if got is None:
        return None, 0
    before, after = len(text.encode("utf-8", "replace")), len(got.encode("utf-8", "replace"))
    if after >= before:
        return None, 0
    record("same" if old == text else "diff", before, after, sid)
    new = dict(resp)
    new.update(stdout=got, stderr="")
    return new, before - after


def prune(keep: int = KEEP_BYTES) -> int:
    """Oldest blobs go once the bank holds more than `keep` bytes. Returns how many went."""
    files = []
    for dp, _, names in os.walk(root("blobs")):
        for n in names:
            p = os.path.join(dp, n)
            try:
                st = os.stat(p)
            except OSError:
                continue
            files.append((st.st_mtime, st.st_size, p))
    total, gone = sum(f[1] for f in files), 0
    for _, size, p in sorted(files):
        if total <= keep:
            break
        try:
            os.remove(p)
            total -= size
            gone += 1
        except OSError:
            pass
    return gone
