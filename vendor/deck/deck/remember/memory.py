"""Memory that evolves: Deck's notes learn which of them are worth a session's tokens, by code, with no model.

Notes used to be a flat key-value store: written once, shown whenever their words matched, never told whether they
helped. Here every note has a life:

  versions   `deck note KEY TEXT` on a key that exists keeps the old text in its history (`deck get KEY --history`):
             a fact is revised, not overwritten.
  feedback   each time Deck puts a note in front of a session (the session-start lines, a prompt's recall) it is
             SHOWN; each `deck get KEY` is a USE. Usefulness = (used + 1) / (shown + 2): a note shown ten times and
             never opened sinks, one opened every time rises. Kept in DECK_HOME/memory.json (this machine's counts).
  decay      the weight of a note halves every memory_half_life_days (45) since it was last used or written.
  episodes   when a task is done, Deck writes episode-<ID>: its steps, handoffs, the files it touched and its log
             lines, in one note. The next task that shares its words recalls how the last one went.
  recall     at each prompt, at most 3 notes that match the prompt and that this session has not been given yet
             (DECK_HOME/recall/<sid>.json): context grows by what the conversation turns to, never twice.
  archive    `deck memory archive KEY` takes a note out of every recall and card; it stays readable by key.
  report     `deck memory`: what is used, what is cold (shown, never opened), near duplicates, episodes.

Rank = match strength (library.matching: one rare word or two common ones) x (0.5 + usefulness) x (0.5 + decay/2).
A long prompt needs more (match_bar); a number or commit id never matches alone; a word most prompts use counts 0
(common_words); a program's prompt (a template, a harness notice) gets no recall at all (machine_prompt).
"""
import calendar
import json
import os
import re
import time

from deck.handoff import library
from deck.remember import memindex
from deck.base import store

ARCHIVED = "archived"


def _stats_path() -> str:
    return store.path("memory.json")


def local_stats() -> dict:
    """This machine's own counts (what it pushes)."""
    got = store._read_json(_stats_path(), {})
    return got if isinstance(got, dict) else {}


def machine() -> str:
    import socket
    return str(store.config().get("machine") or socket.gethostname() or "this-pc")[:64]


def stats() -> dict:
    """Every machine's counts added together (step 7): this machine's live file plus the rows other machines pushed
    to the shared state. Grow-only counters, so adding them never double counts and never goes back."""
    mine = local_stats()
    others = (store.load_local().get("memstats") or {})
    if not isinstance(others, dict) or not others:
        return mine
    out = {k: dict(v) for k, v in mine.items() if isinstance(v, dict)}
    me = machine()
    for m, rows in others.items():
        if m == me or not isinstance(rows, dict):
            continue
        for k, r in rows.items():
            if not isinstance(r, list) or len(r) < 3:
                continue
            row = out.setdefault(k, {"shown": 0, "used": 0, "last": 0.0})
            row["shown"] = row.get("shown", 0) + int(r[0])
            row["used"] = row.get("used", 0) + int(r[1])
            row["last"] = max(float(row.get("last") or 0), float(r[2]))
    return out


def push_stats(change, every: float = 600, force: bool = False) -> str:
    """Send this machine's counts to the shared state (at most every `every` seconds). change is core.change."""
    mark_file = store.path("memstats_pushed")
    try:
        if not force and time.time() - os.path.getmtime(mark_file) < every:
            return ""
    except OSError:
        pass
    rows = {k: [int(v.get("shown", 0)), int(v.get("used", 0)), round(float(v.get("last") or 0))]
            for k, v in local_stats().items() if isinstance(v, dict) and (v.get("shown") or v.get("used"))}
    if not rows:
        return ""
    with open(mark_file, "w") as f:
        f.write(str(time.time()))
    return change("memstats_put", machine=machine(), rows=rows)


def mark(keys: list, field: str, task: str = "") -> None:
    """Count a show or a use of these notes (and, given, the task it was for: resonance). Never raises: bookkeeping
    must not break a hook."""
    if not keys:
        return
    try:
        with store.lock("memory.lock", wait=2.0):
            st = local_stats()
            for k in keys:
                row = st.setdefault(k, {"shown": 0, "used": 0, "last": 0.0})
                row[field] = row.get(field, 0) + 1
                if field == "used":
                    row["last"] = time.time()
                if task and task not in row.setdefault("tasks", []):
                    row["tasks"] = (row["tasks"] + [task])[-RESONANT_KEEP:]
            store._write_json(_stats_path(), st)
    except (OSError, TimeoutError):
        pass


def useful(row: dict) -> float:
    return (row.get("used", 0) + 1) / (row.get("shown", 0) + 2)


def _when(note: dict) -> float:
    try:
        return float(calendar.timegm(time.strptime(note.get("t") or "", "%Y-%m-%d %H:%M:%S")))
    except (ValueError, OverflowError):
        return 0.0


def decay(note: dict, row: dict, now: float | None = None) -> float:
    cfg = store.config()
    by_tag = cfg.get("memory_half_life_by_tag") or {}  # e.g. {"decision": 365, "gotcha": 20}: the shortest that fits
    days = [float(by_tag[t]) for t in note.get("tags") or [] if t in by_tag]
    half = (min(days) if days else float(cfg.get("memory_half_life_days", 45))) * 86400
    last = max(_when(note), float(row.get("last") or 0))
    if not last:
        return 1.0
    return 0.5 ** (max((now or time.time()) - last, 0) / half)


def live_keys(s: dict) -> list:
    """Notes still in play: not archived, and not past their own expiry (deck note KEY TEXT --until DATE)."""
    from deck.base import core
    now = store.now()
    return [k for k, v in s["notes"].items() if ARCHIVED not in (v.get("tags") or [])
            and not core.expired(v.get("until", ""), now)
            and not (v.get("embargo") and now[:len(v["embargo"])] < v["embargo"])]


def match_bar(query: str) -> int:
    """The match strength a note needs: 2 (one rare word) for a short prompt; a long prompt shares a rare word with
    almost any note by chance, so 3 past 25 words and 4 past 80."""
    n = len(library.words(query))
    return 2 if n <= 25 else 3 if n <= 80 else 4


def rank(s: dict, query: str, top: int = 3, exclude=(), tag: str = "") -> list:
    """[(score, key)] of the notes that match query, best first; archived and excluded keys never come back.
    A note matches by its own words, or by words that earlier misses linked to it (step 2)."""
    keys = [k for k in live_keys(s) if k not in exclude and (not tag or tag in (s["notes"][k].get("tags") or []))]
    if not keys or not query.strip():
        return []
    texts = [f"{k} {s['notes'][k]['text']} {' '.join(s['notes'][k].get('tags') or [])}" for k in keys]
    st, now = stats(), time.time()
    bar = match_bar(query)
    found = {i: strength for strength, i in memindex.matching(keys, texts, query, common_words())
             if strength >= bar}  # memindex: an index past 500 notes
    linked = link_strength(query)
    need = min(2, len(library.words(query)))
    for i, k in enumerate(keys):
        if need and linked.get(k, 0) >= need:
            found[i] = max(found.get(i, 0), min(linked[k], 4))
    out = []
    for i, strength in found.items():
        k = keys[i]
        row = st.get(k, {})
        out.append((round(strength * (0.5 + useful(row)) * (0.5 + decay(s["notes"][k], row, now) / 2), 3), k))
    # FIFO on a tie: the older note first, so a long-standing fact is not pushed out by a newer equal one
    return sorted(out, key=lambda x: (-x[0], s["notes"][x[1]].get("born") or s["notes"][x[1]].get("t", ""), x[1]))[:top]


def line(s: dict, key: str, width: int = 160) -> str:
    n = s["notes"][key]
    tags = n.get("tags") or []
    kind = next((k for k in ("lesson", "episode", "question", "decision") if k in tags), "note")
    return f"{kind} {key}: {' '.join(n['text'].split())[:width]}"


# ---- what each session has been given (so recall never repeats itself) ----

def _given_path(sid: str) -> str:
    safe = "".join(ch for ch in sid if ch.isalnum() or ch in "-_")[:64] or "x"
    return os.path.join(store.path("recall"), safe + ".json")


def given(sid: str) -> set:
    got = store._read_json(_given_path(sid), []) if sid else []
    return set(got) if isinstance(got, list) else set()


def give(sid: str, keys: list) -> None:
    if not sid or not keys:
        return
    try:
        os.makedirs(store.path("recall"), exist_ok=True)
        store._write_json(_given_path(sid), sorted(given(sid) | set(keys)))
    except OSError:
        pass


def offer(s: dict, query: str, sid: str = "", top: int = 3) -> list:
    """The notes to put in front of this session now: ranked, not given before; counted as shown and given. A beat
    reporter's own area comes first; herd-immune notes are left out."""
    seen = given(sid)
    beat = beat_of(s, sid) if sid else ""
    first = [k for _, k in rank(s, query, 1, exclude=seen, tag=beat)] if beat else []
    hits = first + [k for _, k in rank(s, query, top + 2, exclude=seen | set(first))]
    from deck.remember import proof
    hits = proof.held(s, herd_immune(s, hits))[:top]  # a note whose proof fails is never offered unasked
    from deck.base import core
    t = core.session_task(s, sid) if sid else None
    mark(hits, "shown", (t or {}).get("id", ""))
    give(sid, hits)
    if hits:
        prime(sid, "recall")
    return hits


RESONANT_KEEP, RESONANT_TASKS, RESONANT_USED = 20, 4, 2
PRIME_UNDER = 3
_VOCAB: dict = {"key": None, "words": frozenset()}


def might_know(s: dict, text: str) -> bool:
    """Bloom-style pre-check: does any word of the text appear in any live note at all? False means recall can skip
    ranking (no note can match). One set, rebuilt only when the notes change."""
    key = (store.home(), s.get("rev"), len(s["notes"]), max((n.get("t", "") for n in s["notes"].values()), default=""))
    if _VOCAB["key"] != key:
        ws = set()
        for k in live_keys(s):
            n = s["notes"][k]
            ws |= library.words(f"{k} {n['text']} {' '.join(n.get('tags') or [])}")
        _VOCAB.update(key=key, words=frozenset(ws))
    return bool(library.words(text) & _VOCAB["words"]) or bool(link_strength(text))


def primer(s: dict, sid: str, prompt: str) -> str:
    """Priming: a session's first recall also searches with its task's title and latest handoff, when the prompt
    says too little to search with on its own ("ok go", "continue"). A prompt with PRIME_UNDER or more words of its
    own is searched as it is: the task's words matched the same task notes into every prompt of the session."""
    if given(sid) or len(library.words(prompt)) >= PRIME_UNDER:
        return prompt
    from deck.base import core
    t = core.session_task(s, sid)
    if not t:
        return prompt
    return " ".join([prompt, t["title"], ((t.get("handoff") or {}).get("text") or "")[:300]])


def herd_immune(s: dict, keys: list, st: dict | None = None) -> list:
    """Herd immunity (config herd_at, 0 is off): a lesson or gotcha shown to that many sessions and never used since
    has spread as far as it will; it stops being injected (deck get KEY still has it)."""
    n = int(store.config().get("herd_at", 0) or 0)
    if not n:
        return keys
    st = stats() if st is None else st
    return [k for k in keys if not ({"lesson", "gotcha"} & set(s["notes"][k].get("tags") or [])
                                    and st.get(k, {}).get("shown", 0) >= n and not st.get(k, {}).get("used", 0))]


def resonant(s: dict, st: dict | None = None) -> list:
    """Resonance: notes shown for RESONANT_TASKS or more different tasks and used at least RESONANT_USED times:
    core knowledge, offered in every brief."""
    st = stats() if st is None else st
    return [k for k in live_keys(s) if len(st.get(k, {}).get("tasks") or []) >= RESONANT_TASKS
            and st.get(k, {}).get("used", 0) >= RESONANT_USED]


def beat_of(s: dict, sid: str) -> str:
    """Beat reporters: a session labelled for an area (deck name SID LABEL) whose label is a note tag."""
    label = str((s["sessions"].get(sid) or {}).get("label") or "").lower()
    return label if label and any(label in (n.get("tags") or []) for n in s["notes"].values()) else ""


# ---- what prompts look like: programs' templates (no recall) and the words most prompts use (weak) ----

NO_RECALL_ENV = ("DECK_TEACHER_CHILD", "DECK_NO_RECALL")  # Deck's own `claude -p` children; anyone's opt-out
HARNESS_TAGS = ("<task-notification>", "<local-command", "<command-name>", "<bash-")  # notices, not asks
SHAPE_WORDS, SHAPE_AT, SHAPE_KEEP = 8, 3, 400
COMMON_FROM, COMMON_SHARE, WORDS_KEEP = 20, 0.1, 4000


def _prompts_path() -> str:
    return store.path("prompts.json")


def _shape(prompt: str) -> str:
    ws = re.findall(r"\w+", prompt.lower())[:SHAPE_WORDS]
    return " ".join(ws) if len(ws) == SHAPE_WORDS else ""


def learn_prompt(sid: str, prompt: str) -> int:
    """Count a session's first prompt (later prompts change nothing): its shape (first 8 words) and its words.
    Returns how many sessions opened with this shape. Never raises."""
    shape, sid8 = _shape(prompt), sid[:8]
    try:
        with store.lock("memory.lock", wait=2.0):
            got = store._read_json(_prompts_path(), None)
            if not isinstance(got, dict):
                got = _seed(sid)
                store._write_json(_prompts_path(), got)
            shapes = got.get("shapes") if isinstance(got.get("shapes"), dict) else {}
            seen = shapes.get(shape) if shape and isinstance(shapes.get(shape), list) else []
            if sid8 in seen or given(sid) or last_query(sid):
                return len(seen)
            if shape:
                shapes.pop(shape, None)
                shapes[shape] = (seen + [sid8])[-SHAPE_AT * 2:]  # newest last: the oldest shapes go first
                while len(shapes) > SHAPE_KEEP:
                    shapes.pop(next(iter(shapes)))
            df = got.get("df") if isinstance(got.get("df"), dict) else {}
            if len(seen) < 1:  # a template's words count once, not once per run
                for w in library.words(prompt):
                    df[w] = int(df.get(w, 0)) + 1
            if len(df) > WORDS_KEEP:  # words seen once go first
                df = {w: c for w, c in df.items() if c > 1}
            n = int(got.get("n", 0) or 0) + (len(seen) < 1)
            store._write_json(_prompts_path(), {"n": n, "shapes": shapes, "df": df})
            return len(shapes.get(shape, []))
    except (OSError, TimeoutError, ValueError, TypeError):
        return 0


def _seed(skip: str) -> dict:
    """The first time: learn from the prompts recall already kept (DECK_HOME/recall/<sid>.q, one per session), so a
    machine that has run Deck for a while knows its templates and common words at once."""
    shapes, df, n = {}, {}, 0
    d = store.path("recall")
    try:
        names = sorted((os.path.getmtime(os.path.join(d, f)), f) for f in os.listdir(d) if f.endswith(".q"))
    except OSError:
        names = []
    for _, f in names[-SHAPE_KEEP:]:
        if f[:-2] == skip:
            continue
        try:
            with open(os.path.join(d, f), encoding="utf-8", errors="replace") as fh:
                q = fh.read().lstrip()
        except OSError:
            continue
        sh = _shape(q)
        seen = shapes.get(sh, []) if sh else []
        if sh:
            shapes[sh] = (seen + [f[:8]])[-SHAPE_AT * 2:]
        if not seen:
            n += 1
            for w in library.words(q):
                df[w] = df.get(w, 0) + 1
    return {"n": n, "shapes": shapes, "df": df}


_COMMON: dict = {"mtime": None, "words": frozenset()}


def common_words() -> frozenset:
    """Words in COMMON_SHARE or more of the sessions' first prompts (after COMMON_FROM sessions): 'deck', 'claude',
    'message'. They still match, but count as common words, never as the one rare word that matches alone."""
    try:
        mt = os.path.getmtime(_prompts_path())
    except OSError:
        return frozenset()
    if _COMMON["mtime"] != mt:
        got = store._read_json(_prompts_path(), {})
        n = int((got or {}).get("n", 0) or 0) if isinstance(got, dict) else 0
        df = got.get("df") if n >= COMMON_FROM and isinstance(got.get("df"), dict) else {}
        _COMMON.update(mtime=mt, words=frozenset(w for w, c in df.items() if isinstance(c, int)
                                                 and c >= max(3, n * COMMON_SHARE)))
    return _COMMON["words"]


def machine_prompt(sid: str, prompt: str) -> str:
    """Why this prompt gets no recall ('' when it does): an opt-out in the environment, a harness notice, or a
    template (its first 8 words opened SHAPE_AT or more sessions: a program's prompt, like a settings picker or a
    bench probe). On the PC, 36 of the 40 sessions recall fed were such prompts, and none used a note."""
    if any(os.environ.get(v) for v in NO_RECALL_ENV):
        return "env"
    head = prompt.lstrip()
    if head.startswith(HARNESS_TAGS):
        return "notice"
    if not sid:
        return ""
    return "template" if learn_prompt(sid, head) >= SHAPE_AT else ""


def recall_context(s: dict, prompt: str, sid: str, cwd: str = "") -> str:
    """At a prompt: up to 3 matching notes this session has not seen. '' when nothing new matches (0 tokens)."""
    if store.config().get("recall", True) is False or not prompt.strip():
        return ""
    if machine_prompt(sid, prompt):
        return ""
    remember_query(sid, prompt)
    seal = sealed_context(s, prompt, sid)
    query = primer(s, sid, prompt)
    if not might_know(s, query):
        return seal
    hits = offer(s, query, sid, int(store.config().get("recall_top", 3)))
    if not hits:
        return seal
    return (seal + "\n" if seal else "") + ("DECK memory that matches this prompt (deck get KEY for the whole note; skip what does not help):\n"
            + "\n".join("  " + line(s, k) + trust_mark(s, k, cwd) for k in hits))


def sealed_context(s: dict, prompt: str, sid: str = "") -> str:
    """The reopen gate (Max's DO_NOT_REOPEN_LIST, sec. 5): a prompt that matches a sealed note (tag sealed) gets that
    note's verdict once per session, so a closed path is not paid for again. '' when none matches."""
    hits = [k for score, k in rank(s, prompt, 2, tag="sealed") if score >= 1.0]
    if not hits:
        return ""
    told = store._read_json(os.path.join(store.path("sealgate"), sid[:64] + ".json"), []) if sid else []
    new = [k for k in hits if k not in told]
    if not new:
        return ""
    if sid:
        os.makedirs(store.path("sealgate"), exist_ok=True)
        store._write_json(os.path.join(store.path("sealgate"), sid[:64] + ".json"), (told + new)[-200:])
    return ("DECK: this matches a SEALED path; its verdict stands. Do not rerun it unless you have a new object or "
            "evidence the seal did not see (then say so; the user reopens with deck memory archive KEY):\n"
            + "\n".join("  " + line(s, k).replace("note ", "sealed ", 1) for k in new))


# ---- step 8: open questions ----

def questions(s: dict, task: dict | None = None, n: int = 3) -> list:
    """Open question keys: the task's own first, then ones whose words match the task."""
    open_q = [k for k in live_keys(s) if "question" in (s["notes"][k].get("tags") or [])]
    if task is None:
        return open_q
    own = [k for k in open_q if f"task:{task['id']}" in (s["notes"][k].get("tags") or [])]
    q = " ".join([task["title"]] + [x["text"] for x in task.get("steps", []) if not x["done"]][:2])
    more = [k for _, k in rank(s, q, n, exclude=set(own), tag="question")]
    return (own[::-1] + more)[:n]


# ---- step 6: notes that know when they are stale ----

# Each alternative starts only where a word starts: unanchored, a long unbroken token (a hash, base64) was tried from
# every position, so a 20,000-character one took 4 s and a 100,000-character one 100 s (quadratic).
PATHISH = re.compile(r"(?<![\w.-])[\w.-]*(?:/[\w.-]*[\w-])+|(?<![\w-])[\w-]+\.(?:py|cpp|rs|js|ts|tsx|md|toml|json|yml|yaml|sh|bat|txt|c|h|go|java)\b")
_GIT: dict = {}


def _git(cwd: str, *a) -> str:
    import subprocess
    try:
        r = subprocess.run(["git", "-C", cwd, *a], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=3)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def repo_root(cwd: str) -> str:
    if not cwd or not os.path.isdir(cwd):
        return ""
    got = _GIT.get(("root", cwd))
    if got is None or time.time() - got[1] > 60:
        got = (_git(cwd, "rev-parse", "--show-toplevel"), time.time())
        _GIT[("root", cwd)] = got
    return got[0]


def files_in(text: str, cwd: str, extra: list = ()) -> tuple:
    """(repo name, [files relative to the repo]) that a note is about: --file F, and path-like words that exist."""
    root = repo_root(cwd)
    if not root:
        return "", []
    out = []
    for f in list(extra) + PATHISH.findall(text):
        f = f.strip("./") if not os.path.isabs(f) else os.path.relpath(f, root)
        cand = os.path.normpath(os.path.join(cwd if not os.path.isabs(f) else root, f))
        rel = os.path.relpath(cand, root).replace("\\", "/")
        if not rel.startswith("..") and os.path.exists(cand) and rel not in out and rel != ".":
            out.append(rel)
    return os.path.basename(root), out[:6]


def stale(note: dict, cwd: str) -> str:
    """The first file the note is about that git changed after the note was written; '' when none (or unknown)."""
    root = repo_root(cwd)
    if not root or not note.get("files") or os.path.basename(root) != note.get("repo"):
        return ""
    born = _when(note)
    for f in note["files"][:3]:
        got = _GIT.get((root, f))
        if got is None or time.time() - got[1] > 60:
            ct = _git(root, "log", "-1", "--format=%ct", "--", f)
            got = (float(ct) if ct.isdigit() else 0.0, time.time())
            _GIT[(root, f)] = got
        if got[0] > born:
            return f
    return ""


def stale_mark(s: dict, key: str, cwd: str) -> str:
    f = stale(s["notes"][key], cwd) if cwd else ""
    return f" (maybe stale: {f} changed since)" if f else ""


def trust_mark(s: dict, key: str, cwd: str) -> str:
    """What follows a note's line where it is handed over: its state (remember/proof.py). An unproven note with
    nothing changed gets '', and one whose file changed the same words as stale_mark."""
    from deck.remember import proof
    return proof.mark(s, key, cwd)


def used_by(sid: str, key: str) -> None:
    """This session opened this note (deck get): what a card's LOOK UP is scored on (step 9)."""
    if not sid:
        return
    try:
        os.makedirs(store.path("recall"), exist_ok=True)
        with open(_given_path(sid)[:-5] + ".used", "a", encoding="utf-8") as f:
            f.write(key + "\n")
    except OSError:
        pass


def opened(sid: str) -> set:
    try:
        with open(_given_path(sid)[:-5] + ".used", encoding="utf-8") as f:
            return {x.strip() for x in f if x.strip()}
    except OSError:
        return set()


# ---- step 2: learn from rediscovery misses ----

def _links_path() -> str:
    return store.path("memory_links.json")


def links() -> dict:
    got = store._read_json(_links_path(), {})
    return got if isinstance(got, dict) else {}


def link_strength(query: str) -> dict:
    """{key: how many of the query's words earlier misses linked to it}."""
    lk, out = links(), {}
    for w in library.words(query):
        for k, n in (lk.get(w) or {}).items():
            if isinstance(n, int):
                out[k] = out.get(k, 0) + min(n, 2)
    return out


def remember_query(sid: str, query: str) -> None:
    """The words this session is working with now (its last prompt): what a miss links to."""
    if not sid or not query.strip():
        return
    try:
        os.makedirs(store.path("recall"), exist_ok=True)
        with open(_given_path(sid)[:-5] + ".q", "w", encoding="utf-8") as f:
            f.write(" ".join(query.split())[:2000])
    except OSError:
        pass


def last_query(sid: str) -> str:
    try:
        with open(_given_path(sid)[:-5] + ".q", encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def miss(s: dict, sid: str, key: str, why: str) -> bool:
    """The session needed `key` and was not given it: link its words (last prompt + task title) to the note."""
    if not sid or key not in s["notes"] or key in given(sid):
        return False
    task = None
    se = s["sessions"].get(sid) or {}
    if se.get("task"):
        task = next((t for t in s["tasks"] if t["id"] == se["task"]), None)
    ws = library.words(last_query(sid) + " " + (task["title"] if task else ""))
    own = library.words(f"{key} {s['notes'][key]['text']}")
    ws = ws - own  # the note's own words already find it
    try:
        with store.lock("memory.lock", wait=2.0):
            lk = links()
            for w in ws:
                row = lk.setdefault(w, {})
                row[key] = row.get(key, 0) + 1
            lk["_misses"] = (lk.get("_misses") if isinstance(lk.get("_misses"), int) else 0) + 1
            lk.setdefault("_why", {})
            lk["_why"][why] = lk["_why"].get(why, 0) + 1
            store._write_json(_links_path(), lk)
    except (OSError, TimeoutError):
        return False
    give(sid, [key])
    return True


def near(s: dict, text: str, skip: str = "", at: float = 0.6) -> list:
    """Live notes whose words overlap this text by Jaccard >= at."""
    w = library.words(text)
    return [k for k in live_keys(s) if k != skip and _jaccard(w, library.words(s["notes"][k]["text"])) >= at]


# ---- step 4: distil episodes into lessons ----

def _parts(text: str) -> dict:
    out = {}
    for p in text.split(" | "):
        head, sep, rest = p.partition(": ")
        if sep and head in ("steps", "files", "handoffs", "do not redo", "log", "notes"):
            out[head] = rest
    return out


def _common(lists: list, at: float = 0.5) -> list:
    count: dict = {}
    for xs in lists:
        for x in dict.fromkeys(xs):
            count[x] = count.get(x, 0) + 1
    need = max(2, -(-int(len(lists) * at * 100) // 100))
    return [x for x, n in sorted(count.items(), key=lambda kv: -kv[1]) if n >= need]


def groups(s: dict, at: float = 0.3, size: int = 3) -> list:
    """Live episodes that overlap by words (Jaccard >= at, single link), in groups of `size` or more."""
    eps = [k for k in live_keys(s) if "episode" in (s["notes"][k].get("tags") or [])]
    ws = {k: library.words(" ".join(s["notes"][k]["text"].split(" | ")[:2])) for k in eps}  # title and steps
    parent = {k: k for k in eps}

    def root(k):
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k
    for i, a in enumerate(eps):
        for b in eps[i + 1:]:
            if _jaccard(ws[a], ws[b]) >= at:
                parent[root(a)] = root(b)
    out: dict = {}
    for k in eps:
        out.setdefault(root(k), []).append(k)
    return [sorted(g) for g in out.values() if len(g) >= size]


def lesson(s: dict, group: list) -> tuple:
    """(key, text, tags) of the lesson a group of episodes teaches: what recurs in at least half of them."""
    ps = [_parts(s["notes"][k]["text"]) for k in group]
    split = lambda v, sep: [x.strip() for x in v.split(sep) if x.strip()]  # noqa: E731
    files = _common([split(p.get("files", ""), ",") for p in ps])
    steps = _common([split(p.get("steps", ""), ";") for p in ps])
    watch = _common([[w.strip(" .") for w in re.findall(r"Watch:\s*([^/|]+)", p.get("handoffs", ""))] for p in ps], 0.34)
    nogo = list(dict.fromkeys(x for p in ps for x in split(p.get("do not redo", ""), " / ")))[:4]
    df: dict = {}
    titles = [library.words(s["notes"][k]["text"].split(" | ")[0]) for k in group]
    for ws in titles:
        for w in ws:
            df[w] = df.get(w, 0) + 1
    top = sorted((w for w in df if not w.isdigit() and not re.fullmatch(r"t\d+", w)), key=lambda w: (-df[w], w))[:2]
    key = "lesson-" + ("-".join(top) or group[0])
    ids = [k.replace("episode-", "") for k in group]
    parts = [f"from {len(group)} tasks ({', '.join(ids)}): what keeps recurring"]
    if files:
        parts.append("files: " + ", ".join(files[:8]))
    if steps:
        parts.append("steps: " + "; ".join(steps[:6]))
    if watch:
        parts.append("watch: " + "; ".join(watch[:4]))
    if nogo:
        parts.append("do not redo: " + " / ".join(nogo))
    proj = next((t for t in s["notes"][group[0]].get("tags") or [] if t not in ("episode",) and not t.startswith("task:")), "")
    return key, " | ".join(parts), ["lesson"] + ([proj] if proj else []) + [f"from:{k}" for k in ids]


def distil(s: dict, change) -> list:
    """Write a lesson for every group of 3+ similar episodes and archive those episodes (still readable by key).
    change is core.change, passed in so this module never imports core."""
    out = []
    for g in groups(s):
        key, text, tags = lesson(s, g)
        change("note_set", key=key, text=text, tags=tags, why="more episodes like it" if key in s["notes"] else "")
        for k in g:
            change("note_tag", key=k, add=[ARCHIVED, "distilled"])
        out.append(f"{key} from {', '.join(g)}")
    return out


# ---- step 1: measure what memory saves ----

def prime(sid: str, how: str) -> None:
    """Mark a session as primed: Deck gave it memory (a card with FILES, a recalled note) before it worked."""
    if not sid:
        return
    try:
        os.makedirs(store.path("primed"), exist_ok=True)
        safe = "".join(ch for ch in sid if ch.isalnum() or ch in "-_")[:64]
        with open(os.path.join(store.path("primed"), safe), "a", encoding="utf-8") as f:
            f.write(how + "\n")
    except OSError:
        pass


def primed(sid: str) -> bool:
    safe = "".join(ch for ch in sid if ch.isalnum() or ch in "-_")[:64]
    return os.path.isfile(os.path.join(store.path("primed"), safe))


def _median(xs: list) -> float:
    xs = sorted(xs)
    if not xs:
        return 0.0
    m = len(xs) // 2
    return float(xs[m]) if len(xs) % 2 else (xs[m - 1] + xs[m]) / 2


def evaluate() -> dict:
    """Orientation cost (reads and characters read before the first edit) of primed vs unprimed sessions, and how
    often a shown note is opened. Sessions that never edited are left out."""
    from deck.remember import workset
    groups = {"primed": [], "unprimed": []}
    for sid in workset.sessions():
        o = workset.orientation(sid)
        if o is not None:
            edits = [p for _, kind, p, _ in workset.rows_of(sid) if kind == "e"]
            # the quality test beside the saving: re-edits, an edit to a file the session already edited
            groups["primed" if primed(sid) else "unprimed"].append((*o, len(edits) - len(set(edits))))
    out = {}
    for g, rows in groups.items():
        out[g] = {"sessions": len(rows), "reads": _median([r[0] for r in rows]),
                  "chars": _median([r[1] for r in rows]), "rework": _median([r[2] for r in rows])}
    both = out["primed"]["sessions"] and out["unprimed"]["sessions"]
    out["saved_reads"] = round(out["unprimed"]["reads"] - out["primed"]["reads"], 1) if both else None
    from deck import calib, tri
    out["saved_tokens"] = calib.tokens(out["unprimed"]["chars"] - out["primed"]["chars"]) if both else None
    out["ratio"] = calib.ratio()[1]
    rows = [{"arm": g, "reads": r, "chars": c} for g, rs in groups.items() for r, c, *_ in rs]
    out["three"] = {m: tri.three(rows, "primed", "unprimed", m, "lower", n=2000) for m in ("chars", "reads")} if both \
        else {}
    st = stats()
    shown = sum(int(r.get("shown", 0)) for k, r in st.items() if not k.startswith("_"))
    used = sum(int(r.get("used", 0)) for k, r in st.items() if not k.startswith("_"))
    out["shown"], out["used"] = shown, used
    out["conversion"] = round(used / shown, 2) if shown else None
    return out


def eval_text(e: dict) -> str:
    from deck import calib
    p, u = e["primed"], e["unprimed"]
    out = [f"orientation before the first edit (median): primed {p['sessions']} sessions: {p['reads']:g} reads, "
           f"~{calib.tokens(p['chars']):,} tokens | unprimed {u['sessions']}: {u['reads']:g} reads, "
           f"~{calib.tokens(u['chars']):,} tokens ({calib.ratio()[1]})"]
    if e["saved_tokens"] is not None:
        verb = "saves" if e["saved_tokens"] >= 0 else "costs"
        out.append(f"memory {verb} ~{abs(e['saved_tokens']):,} tokens and {abs(e['saved_reads']):g} reads per session"
                   " (medians)")
        for m, r in (e.get("three") or {}).items():
            out.append(f"three ways on {m} before the first edit: {r['verdict']}: {r['why']}")
        if e.get("three"):
            out.append("(primed and unprimed sessions were not assigned at random: a gap can be the kind of work)")
    else:
        out.append("not enough sessions in both groups yet to compare")
    if p["sessions"] or u["sessions"]:
        out.append(f"quality: re-edits per session (median): primed {p['rework']:g} | unprimed {u['rework']:g} "
                   "(an edit to a file the session already edited)")
    if e["conversion"] is not None:
        out.append(f"shown notes opened: {e['used']}/{e['shown']} ({int(100 * e['conversion'])}%)")
    return "\n".join(out)


# ---- the report ----

_jaccard = library.jaccard


def duplicates(s: dict, limit: int = 300, at: float = 0.6) -> list:
    keys = live_keys(s)[-limit:]
    ws = [library.words(f"{s['notes'][k]['text']}") for k in keys]
    out = []
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            sim = _jaccard(ws[i], ws[j])
            if sim >= at:
                out.append((round(sim, 2), keys[i], keys[j]))
    return sorted(out, reverse=True)[:10]


def report(s: dict) -> dict:
    st, now = stats(), time.time()
    keys = list(s["notes"])
    tags = {k: s["notes"][k].get("tags") or [] for k in keys}
    rows = []
    for k in live_keys(s):
        r = st.get(k, {})
        rows.append({"key": k, "shown": r.get("shown", 0), "used": r.get("used", 0),
                     "useful": round(useful(r), 2), "decay": round(decay(s["notes"][k], r, now), 2),
                     "versions": 1 + len(s["notes"][k].get("history") or [])})
    return {"notes": len(keys), "archived": sum(ARCHIVED in t for t in tags.values()),
            "episodes": sum("episode" in t for t in tags.values()),
            "decisions": sum("decision" in t for t in tags.values()),
            "used": sorted([r for r in rows if r["used"]], key=lambda r: -r["used"])[:5],
            "cold": sorted([r for r in rows if r["shown"] >= 3 and not r["used"]], key=lambda r: -r["shown"])[:5],
            "stale": sorted([r for r in rows if r["decay"] < 0.25], key=lambda r: r["decay"])[:5],
            "duplicates": [{"sim": a, "a": b, "b": c} for a, b, c in duplicates(s)],
            "misses": links().get("_misses", 0) if isinstance(links().get("_misses"), int) else 0}


def health(s: dict, limit: int = 60) -> list:
    """One row per note for the window and the dashboard (step 5): flagged ones first (cold, stale, duplicate)."""
    r, st, now = report(s), stats(), time.time()
    cold, stale = {x["key"] for x in r["cold"]}, {x["key"] for x in r["stale"]}
    dup = {x["a"] for x in r["duplicates"]} | {x["b"] for x in r["duplicates"]}
    rows = []
    for k, n in s["notes"].items():
        row = st.get(k, {})
        tags = n.get("tags") or []
        flags = [f for f, on in (("archived", ARCHIVED in tags), ("cold", k in cold), ("stale", k in stale),
                                 ("duplicate", k in dup)) if on]
        rows.append({"key": k, "kind": next((x for x in ("lesson", "episode", "question", "decision") if x in tags), "note"),
                     "shown": row.get("shown", 0), "used": row.get("used", 0), "useful": round(useful(row), 2),
                     "decay": round(decay(n, row, now), 2), "flags": flags, "text": " ".join(n["text"].split())[:140]})
    rows.sort(key=lambda x: (not [f for f in x["flags"] if f != "archived"], "archived" in x["flags"], -x["used"], x["key"]))
    return rows[:limit]


def report_text(r: dict) -> str:
    out = [f"memory: {r['notes']} notes ({r['episodes']} episodes, {r['decisions']} decisions, {r['archived']} archived)"
           + (f"; recall missed {r['misses']} time(s) and learned from it" if r.get("misses") else "")]
    if r["used"]:
        out.append("most used:  " + "; ".join(f"{x['key']} ({x['used']}/{x['shown']})" for x in r["used"]))
    if r["cold"]:
        out.append("cold (shown, never opened; deck memory archive KEY):  "
                   + "; ".join(f"{x['key']} (0/{x['shown']})" for x in r["cold"]))
    if r["stale"]:
        out.append("stale (untouched for months):  " + "; ".join(x["key"] for x in r["stale"]))
    if r["duplicates"]:
        out.append("near duplicates (merge with deck note KEY TEXT, archive the other):  "
                   + "; ".join(f"{x['a']} ~ {x['b']} ({x['sim']})" for x in r["duplicates"]))
    return "\n".join(out)


def task_files(s: dict, tid: str, top: int = 6) -> list:
    """The files the sessions on this task read and edited (deck/remember/workset.py)."""
    from deck.remember import workset
    sids = [k for k, v in s["sessions"].items() if v.get("task") == tid]
    return workset.files(sids, top)


def dumps(x) -> str:
    return json.dumps(x, indent=1, ensure_ascii=False)
