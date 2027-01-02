"""The protocol in force: standing orders every session is given whole at its start, until Max revokes them.

`deck protocol set FILE [--name N]` keeps the text in DECK_HOME/protocols/N.txt and puts it in force; every
SessionStart (startup, resume, clear, compact) then opens with it, word for word, so it survives a compaction. The
text is fixed bytes at the head of the context, so it never breaks the prompt cache after its first write.

When the protocol in force asks that every number be computed or cited (SPARK rules 1 and 4), Deck checks it by code at
each Stop: the numbers in the answer are looked up in what this session was given (the user's words, tool results,
Deck's own context). A number found nowhere is named back once, before the turn ends ("number_audit": false in
config.json turns it off). It matches text, not meaning: a number that is in the sources but used wrongly passes.

Deck ships the SPARK protocol (deck/protocols/SPARK.txt). A new Deck starts with none in force (the user, 2026-12-07:
off on new installs); `deck protocol use SPARK` puts it in force.
"""
import hashlib
import json
import os
import re

from deck.base import store

MAX_BYTES = 9000  # Claude Code moves hook text over 10,000 characters to a file and shows a preview only


SHIPPED = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "protocols")
OFF = "-"  # ACTIVE holds this after `deck protocol off`: Max chose none, so install leaves it off


def _dir() -> str:
    return store.path("protocols")


def _active_path() -> str:
    return os.path.join(_dir(), "ACTIVE")


def active() -> str:
    try:
        with open(_active_path(), encoding="utf-8") as f:
            name = f.read().strip()
    except OSError:
        return ""
    return name if name and os.path.exists(os.path.join(_dir(), name + ".txt")) else ""


def text(name: str = "") -> str:
    name = name or active()
    if not name:
        return ""
    try:
        with open(os.path.join(_dir(), name + ".txt"), encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def _name(raw: str) -> str:
    n = "".join(c for c in raw if c.isalnum() or c in "-_.").strip(".")[:60]
    if not n:
        raise ValueError("a protocol name is letters, digits, - _ .")
    return n


def put(path: str, name: str = "") -> str:
    with open(path, encoding="utf-8", errors="replace") as f:
        body = f.read().replace("\r\n", "\n").strip() + "\n"
    if len(body.encode()) > MAX_BYTES:
        raise ValueError(f"{len(body.encode())} bytes; a protocol given at every start is kept under {MAX_BYTES}")
    n = _name(name or os.path.splitext(os.path.basename(path))[0])
    os.makedirs(_dir(), exist_ok=True)
    with open(os.path.join(_dir(), n + ".txt"), "w", encoding="utf-8") as f:
        f.write(body)
    with open(_active_path(), "w", encoding="utf-8") as f:
        f.write(n)
    return n


def off() -> None:
    os.makedirs(_dir(), exist_ok=True)
    with open(_active_path(), "w", encoding="utf-8") as f:
        f.write(OFF)


def shipped() -> list:
    try:
        return sorted(n[:-4] for n in os.listdir(SHIPPED) if n.endswith(".txt"))
    except OSError:
        return []


def use(name: str) -> None:
    """Put a kept or shipped protocol in force (a shipped one is copied into DECK_HOME first)."""
    if name not in names():
        if name not in shipped():
            raise KeyError(f"no protocol {name} (deck protocol lists them)")
        put(os.path.join(SHIPPED, name + ".txt"), name)
        return
    os.makedirs(_dir(), exist_ok=True)
    with open(_active_path(), "w", encoding="utf-8") as f:
        f.write(name)


def stamp(body: str) -> str:
    return hashlib.sha256(body.encode()).hexdigest()[:12]


def names() -> list:
    try:
        return sorted(n[:-4] for n in os.listdir(_dir()) if n.endswith(".txt"))
    except OSError:
        return []


def session_text() -> str:
    """What SessionStart gives: the protocol in force, whole, or '' (no protocol: 0 bytes)."""
    body = text()
    if not body:
        return ""
    return f"PROTOCOL IN FORCE: {active()} (sha {stamp(body)}). Standing orders until the user revokes them:\n{body}"


# ---- the number audit ----

NUM = re.compile(r"(?<![\w.$#/@:-])(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?(%|x\b|×)?(?![\w/])")
CODE = re.compile(r"```.*?```|`[^`\n]*`|https?://\S+|(?:[\w.-]+/)+[\w.-]+", re.S)


def wants_audit(body: str) -> bool:
    b = body.lower()
    return "every number" in b and ("cited" in b or "citation" in b or "computed" in b)


def numbers(answer: str) -> list:
    """The numbers a reader takes as claims: not in code, paths or links, not small counts, not ordinals of a list."""
    out = []
    for m in NUM.finditer(CODE.sub(" ", answer)):
        whole, frac, unit = m.group(1), m.group(2) or "", m.group(3) or ""
        digits = whole.replace(",", "")
        if not frac and not unit and int(digits) < 100:
            continue
        out.append(digits + frac + unit)
    seen, uniq = set(), []
    for n in out:
        if n not in seen:
            seen.add(n)
            uniq.append(n)
    return uniq


def _norm(s: str) -> str:
    return re.sub(r"(?<=\d),(?=\d{3}\b)", "", s)


def unsourced(answer: str, sources: str) -> list:
    src = _norm(sources)
    bad = []
    for n in numbers(answer):
        core = re.sub(r"[%x×]$", "", n)
        if not re.search(rf"(?<![\d.]){re.escape(core)}(?![\d])", src):
            bad.append(n)
    return bad


def transcript_sources(path: str, limit: int = 8 << 20) -> str:
    """Everything this session was given: user words, tool results and hook context (the last `limit` bytes)."""
    try:
        with open(path, "rb") as f:
            f.seek(max(os.path.getsize(path) - limit, 0))
            raw = f.read().decode("utf-8", "replace")
    except OSError:
        return ""
    parts = []
    for ln in raw.splitlines():
        try:
            row = json.loads(ln)
        except ValueError:
            continue
        msg = row.get("message") if isinstance(row, dict) else None
        if isinstance(row, dict) and row.get("type") == "attachment":
            parts.append(json.dumps(row.get("attachment"), ensure_ascii=False))
        if not isinstance(msg, dict) or msg.get("role") != "user":
            continue
        c = msg.get("content")
        parts.append(c if isinstance(c, str) else json.dumps(c, ensure_ascii=False))
        tr = row.get("toolUseResult")
        if tr is not None:
            parts.append(tr if isinstance(tr, str) else json.dumps(tr, ensure_ascii=False))
    return "\n".join(parts)


def audit(answer: str, transcript: str, extra: str = "") -> str:
    """The Stop hook's reason to go on, or '' when every number has a source (or the audit is off)."""
    body = text()
    if body and answer.strip():
        from deck.work import fire
        if fire.wants(body):
            why = fire.audit(answer)
            if why:
                return why
    if not body or not answer.strip() or not wants_audit(body) or store.config().get("number_audit", True) is False:
        return ""
    bad = unsourced(answer, transcript_sources(transcript) + "\n" + extra + "\n" + body)
    if not bad:
        return ""
    shown = ", ".join(bad[:12]) + (f" (+{len(bad) - 12})" if len(bad) > 12 else "")
    return (f"Protocol {active()}: these numbers in your answer appear nowhere in what this session computed or was "
            f"given: {shown}. Compute each with a tool, cite its source, or cut it; then give the corrected lines "
            "only (one honest line each).")
