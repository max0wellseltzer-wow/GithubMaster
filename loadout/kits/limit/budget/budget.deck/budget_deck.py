"""Deck: the CPU and RAM for many Claude sessions at once, desktop and cloud.

One process, `serve`, holds the deck in memory (the RAM: notes, tasks, cards, each session's size and state) and
makes every decision (the CPU). Each session's hooks ask it at every tool call, so the deck speaks to a session
in the MIDDLE of a response, not only between prompts. Many sessions run at once; ONE holds the slot at a time:
only it may write files (deep work) and only it is given the deck's instructions. The others go on reading,
searching and planning. The slot passes at the holder's end of turn when anyone is waiting, or when its time
slice ends (GHM_DECK_SLICE seconds after its last write, 600), or when it goes quiet (GHM_DECK_IDLE, 1800).

Hooks (one script, `--hook`; every call is one HTTP round trip to the deck):
  SessionStart       registers the session (desktop:<host> or cloud); shows its slot, task and only the notes that
                     task needs (at most 1,500 bytes): the deck keeps context so the session does not carry it
  UserPromptSubmit   `deck: <fact>` puts a fact in the deck (`deck! <fact>` pins it for every session);
                     `task: <words>` sets this session's task and pulls its notes; a new task in a session already
                     past GHM_DECK_SWITCH tokens (60000) is told a fresh session would carry it far smaller
  PreToolUse         a write (Write/Edit/MultiEdit/NotebookEdit) takes the slot or is refused, holder named
  PostToolUse        intra-response: the slot holder is handed any instruction waiting for it (`tell`)
  Stop               end of turn: an instruction still waiting sends the holder back to work on it; else the slot
                     passes to the first waiting session. Records context size; when a fresh start pays
                     (budget.fresh's ski-rental rule) the owner is told once, with the command that retires it
  SessionEnd         the session leaves; its slot passes on; its last words stay in the deck as its card

Commands (from any session or terminal that can reach the deck):
  python -S -B budget_deck.py serve [--port 7377] [--public]   the deck itself; --public binds every address and
                                                               then refuses to start without GHM_DECK_TOKEN
  python -S -B budget_deck.py status                           sessions, slot, sizes, bloat, queue, round trip ms
  python -S -B budget_deck.py tell <id> "<instruction>"        command a session; delivered mid-response once it
                                                               holds the slot (it is queued for the slot)
  python -S -B budget_deck.py note "<fact>" [--pin] | notes [words] | queue "<task>" | next | retire <id> | yield [<id>]
  python budget_deck.py --selftest

Client settings: GHM_DECK_URL (http://127.0.0.1:7377), GHM_DECK_TOKEN (sent as X-Deck-Token; a secret, never in
a repo). The server keeps a copy of the RAM in GHM_DECK_DIR/deck.json (~/.claude/ghm-deck) so a restart loses at most
the last second (SAVE_EVERY). Fail open: a deck not reached within GHM_DECK_WAIT_MS (400) never stops a session; the hook is silent.
Cost: no tokens unless the deck speaks; one Python start (~30 ms) plus one round trip per hook (a few ms on one
machine, measured by --selftest; a cloud session's round trip is its network's).
"""

from __future__ import annotations

import json
import os
import re
import socket
import sys
import threading
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = ([str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
                + [str(HERE.parent / "budget.fresh")])
import hookkit as kit  # noqa: E402
import fresh_start  # noqa: E402   the bloat rule, kept once (budget.fresh); install.py copies it beside this file

WRITERS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
NOTE_BYTES = 1500
SAVE_EVERY = 1.0                         # seconds the disk copy may trail RAM
STOP = set("the and for with that this from into are was were not but you your have has its our they them then "
           "than what when where which who how all any can will just also more most some such only own same".split())
ME = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/budget_deck.py"'


def knob(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name) or default)
    except ValueError:
        return default


def where() -> str:
    return "cloud" if os.environ.get("CLAUDE_CODE_REMOTE") else "desktop:" + socket.gethostname()


def blank() -> dict:
    return {"v": 1, "deep": {}, "sessions": {}, "notes": [], "queue": [], "inbox": {}}


def short(sid: str) -> str:
    return str(sid)[:8]


def hhmm(t: float) -> str:
    return time.strftime("%H:%M", time.localtime(t))


# ---- the scheduler: pure changes to the deck in memory -------------------------------------------------------

def live(deck: dict, sid: str) -> bool:
    return (deck["sessions"].get(sid) or {}).get("state") == "live"


def give(deck: dict, sid: str, t: float, waiting: list) -> None:
    deck["deep"] = {"sid": sid, "until": t + knob("GHM_DECK_SLICE", 600), "waiting": [w for w in waiting if w != sid]}


def hand_on(deck: dict, t: float) -> None:
    """The slot passes to the first live waiting session with an instruction waiting, else the first live waiting
    session, else it is free."""
    waiting = [w for w in (deck.get("deep") or {}).get("waiting", []) if live(deck, w)]
    waiting.sort(key=lambda w: not deck["inbox"].get(w))
    if waiting:
        give(deck, waiting[0], t, waiting)
    else:
        deck["deep"] = {}


def tidy(deck: dict, t: float) -> None:
    for s in deck["sessions"].values():
        if s.get("state") == "live" and t - s.get("seen", 0) > knob("GHM_DECK_IDLE", 1800):
            s["state"] = "gone"
    deep = deck.get("deep") or {}
    if deep and (deep.get("until", 0) < t or not live(deck, deep.get("sid", ""))):
        hand_on(deck, t)


def touch(deck: dict, sid: str, t: float, **facts) -> dict:
    s = deck["sessions"].setdefault(sid, {"since": t, "task": "", "ctx": 0})
    if s.get("state") not in ("ended", "retired"):
        s["state"] = "live"
    s.update(seen=t, **facts)
    tidy(deck, t)
    return s


def wait_for_slot(deck: dict, sid: str, t: float) -> None:
    deep = deck.get("deep") or {}
    if not deep:
        give(deck, sid, t, [])
    elif deep.get("sid") != sid and sid not in deep.setdefault("waiting", []):
        deep["waiting"].append(sid)


def want_deep(deck: dict, sid: str, t: float):
    """None: the slot is this session's (until now + slice). Else the session that holds it."""
    deep = deck.get("deep") or {}
    if not deep or deep.get("sid") == sid:
        give(deck, sid, t, deep.get("waiting", []))
        return None
    wait_for_slot(deck, sid, t)
    return deep["sid"]


def let_go(deck: dict, sid: str, t: float, force: bool = False) -> None:
    deep = deck.get("deep") or {}
    if deep.get("sid") == sid and (force or deep.get("waiting")):
        hand_on(deck, t)
    elif sid in deep.get("waiting", []):
        deep["waiting"].remove(sid)


def words(text: str) -> set:
    return {w for w in re.findall(r"[a-z0-9]{3,}", text.lower()) if w not in STOP}


def relevant(deck: dict, task: str, budget: int = NOTE_BYTES) -> list:
    """The notes a task needs: pinned ones, then the ones sharing most words with it, newest first, under budget.
    No task: pinned ones and the five newest."""
    want, notes = words(task), deck.get("notes", [])
    if want:
        pool = sorted(notes, key=lambda n: (not n.get("pin"), -len(want & words(n["text"])), -n.get("t", 0)))
        pool = [n for n in pool if n.get("pin") or want & words(n["text"])]
    else:
        pool = [n for n in notes if n.get("pin")] + sorted([n for n in notes if not n.get("pin")],
                                                          key=lambda n: -n.get("t", 0))[:5]
    out, size = [], 0
    for n in pool:
        line = "- " + n["text"]
        if size + len(line) > budget:
            break
        out.append(line)
        size += len(line) + 1
    return out


def note(deck: dict, text: str, by: str, t: float, pin: bool = False) -> None:
    text = " ".join(text.split())
    deck["notes"] = [n for n in deck["notes"] if n["text"] != text] + [{"t": t, "by": by, "text": text, "pin": pin}]


def start_message(deck: dict, task: str, card: str = "") -> str:
    lines = [f"task: {task}", "", "Deck context (only what this task needs):"] + (relevant(deck, task) or ["- (none yet)"])
    if card:
        lines += ["", "Where the session before this one stopped:", card]
    return "\n".join(lines)


def find(deck: dict, part: str) -> str:
    hits = [sid for sid in deck["sessions"] if part and sid.startswith(part)]
    return hits[0] if len(hits) == 1 else ""


def slot_line(deck: dict, sid: str) -> str:
    deep = deck.get("deep") or {}
    if not deep:
        return "Slot: free; your first write takes it."
    if deep.get("sid") == sid:
        return f"Slot: YOURS until {hhmm(deep['until'])} (each write renews it)."
    holder = deck["sessions"].get(deep["sid"], {})
    return (f"Slot: held by {short(deep['sid'])} ({holder.get('where', '?')}, task: {holder.get('task') or '-'}) "
            f"until {hhmm(deep['until'])}. Do shallow work (read, search, plan, review); your write waits its turn.")


def pop_inbox(deck: dict, sid: str) -> list:
    """Instructions go to the slot holder only: one session at a time is commanded."""
    if (deck.get("deep") or {}).get("sid") != sid:
        return []
    return deck["inbox"].pop(sid, [])


def op(deck: dict, name: str, sid: str, a: dict, t: float) -> dict:
    """Every request the deck answers. {"hook": <hook JSON or None>} for a hook, {"text": ..., "code": n} for a command."""
    for key, value in blank().items():
        deck.setdefault(key, value)
    here = {k: a[k] for k in ("where", "repo") if a.get(k)}
    hook = lambda out: {"hook": out}  # noqa: E731

    if name == "start":
        s = touch(deck, sid, t, **here)
        alive = sum(1 for x in deck["sessions"].values() if x.get("state") == "live")
        lines = [f"DECK (the scheduler for every Claude session, desktop and cloud): you are {short(sid)} on "
                 f"{here.get('where', '?')}; {alive} live. {slot_line(deck, sid)}"]
        lines += [f"Your task: {s['task']}"] * bool(s.get("task")) + relevant(deck, s.get("task", ""))
        lines.append(f"Keep facts in the deck, not in your context: {ME} note \"<fact>\" | notes <words> | status")
        return hook(kit.context("SessionStart", "\n".join(lines)))

    if name == "prompt":
        said = str(a.get("text") or "").strip()
        head, body = said[:5].lower(), " ".join(said[5:].split())
        touch(deck, sid, t, **here)
        if head in ("deck:", "deck!") and body:
            note(deck, body, sid, t, pin=head == "deck!")
            return hook(kit.context("UserPromptSubmit", f"[deck] noted{' and pinned' if head == 'deck!' else ''}."))
        if head == "task:" and body:
            s = deck["sessions"][sid]
            old, ctx = s.get("task", ""), s.get("ctx", 0)
            s["task"] = body
            lines = [f"[deck] task set: {body}"] + relevant(deck, body)
            if old and old != body and ctx > knob("GHM_DECK_SWITCH", 60000):
                lines.append(f"[deck] this session already holds {ctx:,} tokens of '{old}'. A fresh session carries "
                             f"this task far smaller: tell the owner `{ME} queue \"{body}\"`, then `next`.")
            return hook(kit.context("UserPromptSubmit", "\n".join(lines)))
        return hook(None)

    if name == "write":
        touch(deck, sid, t, **here)
        if want_deep(deck, sid, t) is None:
            return hook(None)
        return hook(kit.deny(f"DECK: {slot_line(deck, sid)} You are queued for the slot. Keep what you find in the "
                             f"deck, not your context: {ME} note \"<fact>\"."))

    if name == "after":
        touch(deck, sid, t, **here)
        said = pop_inbox(deck, sid)
        return hook(kit.context("PostToolUse", "DECK instructs you now:\n" + "\n".join("- " + x for x in said))
                    if said else None)

    if name == "stop":
        s = touch(deck, sid, t, **here, ctx=a.get("ctx", 0), bloated=bool(a.get("bloated")), last=a.get("last", ""))
        said = pop_inbox(deck, sid)
        if said:
            return hook(kit.block("DECK instructs you, before you stop:\n" + "\n".join("- " + x for x in said)))
        let_go(deck, sid, t)
        if s["bloated"] and not s.get("told"):
            s["told"] = True
            return hook({"systemMessage": f"DECK: session {short(sid)} is bloated ({s['ctx']:,} tokens; a fresh start "
                                          f"pays now). Run: {ME} retire {short(sid)}  and paste what it prints into a "
                                          "new session."})
        return hook(None)

    if name == "end":
        s = touch(deck, sid, t, **here)
        s["state"] = "ended"
        s["last"] = a.get("last") or s.get("last", "")
        let_go(deck, sid, t, force=True)
        return hook(None)

    # commands
    text = str(a.get("text") or "").strip()
    tidy(deck, t)
    if name == "status":
        deep = deck["deep"]
        out = [f"slot: {short(deep['sid']) + ' until ' + hhmm(deep['until']) if deep else 'free'}"
               + (f"; waiting: {', '.join(map(short, deep['waiting']))}" if deep.get("waiting") else "")]
        for sid_, s in sorted(deck["sessions"].items(), key=lambda kv: -kv[1].get("seen", 0)):
            if s.get("state") == "live" or t - s.get("seen", 0) < 86400:
                out.append(f"  {short(sid_)}  {s.get('state', '?'):7} {s.get('where', '?')[:22]:22} "
                           f"{s.get('ctx', 0) // 1000:>4}k{' BLOATED' if s.get('bloated') and s.get('state') == 'live' else ''}"
                           f"{' inbox:' + str(len(deck['inbox'][sid_])) if deck['inbox'].get(sid_) else ''}  {s.get('task') or '-'}")
        open_ = [q for q in deck["queue"] if not q.get("taken")]
        out.append(f"queue: {len(open_)} waiting" + "".join(f"\n  - {q['task']}" for q in open_))
        out.append(f"notes: {len(deck['notes'])}")
        return {"text": "\n".join(out)}
    if name == "note" and text:
        note(deck, text, "cli", t, bool(a.get("pin")))
        return {"text": "noted" + (" and pinned" if a.get("pin") else "")}
    if name == "notes":
        return {"text": "\n".join(relevant(deck, text, 10 ** 6)) or "(no notes)"}
    if name == "queue" and text:
        deck["queue"].append({"t": t, "task": text, "taken": ""})
        return {"text": "queued"}
    if name == "next":
        for q in deck["queue"]:
            if not q.get("taken"):
                q["taken"] = hhmm(t)
                return {"text": start_message(deck, q["task"])}
        return {"text": "queue empty", "code": 1}
    if name == "retire":
        target = find(deck, text)
        if not target:
            return {"text": f"no single session starts with {text!r}", "code": 1}
        s = deck["sessions"][target]
        s["state"] = "retired"
        let_go(deck, target, t, force=True)
        return {"text": start_message(deck, s.get("task") or "(the retired session had no task: name it)", s.get("last", ""))}
    if name == "tell":
        target, _, said = text.partition(" ")
        target = find(deck, target)
        if not target or not said.strip():
            return {"text": "tell <session id> <instruction>", "code": 1}
        deck["inbox"].setdefault(target, []).append(said.strip())
        wait_for_slot(deck, target, t)
        return {"text": f"queued for {short(target)}; given at its next tool call once it holds the slot"}
    if name == "yield":
        target = find(deck, text) if text else deck["deep"].get("sid", "")
        if target:
            let_go(deck, target, t, force=True)
        return {"text": "slot passed on"}
    return {"text": __doc__.split("Commands", 1)[1].split("Client settings", 1)[0], "code": 2}


# ---- the deck process: RAM in memory, a copy on disk ----------------------------------------------------------

class Deck:
    def __init__(self, folder: Path | None):
        self.lock, self.file = threading.Lock(), (Path(folder) / "deck.json") if folder else None
        self.pending = None
        try:
            self.ram = json.loads(self.file.read_text(encoding="utf-8")) if self.file else blank()
        except (OSError, ValueError):
            self.ram = blank()

    def ask(self, name: str, sid: str, a: dict) -> dict:
        with self.lock:
            out = op(self.ram, name, sid, a, time.time())
            if self.file and not self.pending:    # the disk copy trails RAM by at most SAVE_EVERY seconds: a write
                self.pending = threading.Timer(SAVE_EVERY, self.save)    # per hook cost ~100 ms on Windows CI
                self.pending.daemon = True
                self.pending.start()
            return out

    def save(self) -> None:
        with self.lock:
            self.pending = None
            try:
                self.file.parent.mkdir(parents=True, exist_ok=True)
                tmp = self.file.with_suffix(".tmp")
                tmp.write_text(json.dumps(self.ram), encoding="utf-8")
                os.replace(tmp, self.file)
            except OSError:
                pass


def server(port: int = 7377, public: bool = False, folder: Path | None = None, token: str = "") -> ThreadingHTTPServer:
    if public and not token:
        raise SystemExit("REFUSED: --public needs GHM_DECK_TOKEN set, or anyone who finds the port commands your sessions.")
    deck = Deck(folder)

    class Handler(BaseHTTPRequestHandler):
        # headers and body leave as two small writes; TCP_NODELAY sends each at once (no wait on a delayed ACK).
        disable_nagle_algorithm = True

        def do_POST(self):  # noqa: N802
            if token and self.headers.get("X-Deck-Token") != token:
                self.send_error(403)
                return
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
                out = deck.ask(str(body.get("op")), str(body.get("sid") or ""), body.get("args") or {})
            except Exception as err:          # one bad request never stops the deck
                out = {"text": f"deck error: {err}", "code": 1}
            raw = json.dumps(out).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def log_message(self, *_):
            pass

    srv = ThreadingHTTPServer(("0.0.0.0" if public else "127.0.0.1", port), Handler)
    srv.daemon_threads = True
    srv.deck = deck
    return srv


def call(name: str, sid: str = "", **args) -> dict:
    """One round trip to the deck. Loopback skips any HTTP proxy (a cloud container routes the rest through one)."""
    url = (os.environ.get("GHM_DECK_URL") or "http://127.0.0.1:7377").rstrip("/") + "/op"
    host = urllib.parse.urlparse(url).hostname or ""
    handlers = [urllib.request.ProxyHandler({})] if host in ("127.0.0.1", "localhost", "::1") else []
    req = urllib.request.Request(url, data=json.dumps({"op": name, "sid": sid, "args": args}).encode(),
                                 headers={"Content-Type": "application/json",
                                          "X-Deck-Token": os.environ.get("GHM_DECK_TOKEN", "")})
    with urllib.request.build_opener(*handlers).open(req, timeout=knob("GHM_DECK_WAIT_MS", 400) / 1000) as got:
        return json.loads(got.read() or b"{}")


# ---- the hook: a thin client ----------------------------------------------------------------------------------

def last_words(ev: dict, size: int = 600) -> str:
    for row in reversed(kit.transcript(ev)):
        msg = row.get("message") or {}
        if isinstance(msg, dict) and msg.get("role") == "assistant" and isinstance(msg.get("content"), list):
            text = " ".join(p.get("text", "") for p in msg["content"] if isinstance(p, dict) and p.get("type") == "text")
            if text.strip():
                return text.strip()[-size:]
    return ""


def repo_name(ev: dict) -> str:
    """The checkout's folder name: nearest parent holding .git. No git process: a process start costs ~100 ms
    on Windows, twice the whole hook's budget (it made --selftest's round trip 150 ms there)."""
    start = Path(ev.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or ".").resolve()
    for d in (start, *start.parents):
        if (d / ".git").exists():
            return d.name
    return start.name


def reply(ev: dict) -> dict | None:
    name, sid = ev.get("hook_event_name"), str(ev.get("session_id") or "")
    if not sid:
        return None
    here = {"where": where(), "repo": repo_name(ev)}
    if name == "SessionStart":
        return call("start", sid, **here).get("hook")
    if name == "UserPromptSubmit":
        return call("prompt", sid, text=kit.prompt(ev), **here).get("hook")
    if name == "PreToolUse":
        return call("write", sid, **here).get("hook") if ev.get("tool_name") in WRITERS else None
    if name == "PostToolUse":
        return call("after", sid, **here).get("hook")
    if name == "Stop":
        path = Path(str(ev.get("transcript_path") or ""))
        ctx = fresh_start.contexts(path) if path.is_file() else []
        bloated, _ = fresh_start.verdict(ctx, knob("GHM_FRESH_HANDOFF", 3000), knob("GHM_FRESH_REREAD", 15000))
        return call("stop", sid, ctx=ctx[-1] if ctx else 0, bloated=bloated, last=last_words(ev), **here).get("hook")
    if name == "SessionEnd":
        return call("end", sid, last=last_words(ev), **here).get("hook")
    return None


def cli(args: list) -> int:
    cmd, rest = (args[0] if args else "status"), args[1:]
    if cmd == "serve":
        port = int(rest[rest.index("--port") + 1]) if "--port" in rest else 7377
        folder = Path(os.environ.get("GHM_DECK_DIR") or Path.home() / ".claude" / "ghm-deck")
        srv = server(port, "--public" in rest, folder, os.environ.get("GHM_DECK_TOKEN", ""))
        print(f"deck serving on {srv.server_address[0]}:{srv.server_address[1]}; RAM copy in {folder / 'deck.json'}")
        srv.serve_forever()
        return 0
    pin = "--pin" in rest
    text = " ".join(a for a in rest if a != "--pin")
    try:
        t0 = time.perf_counter()
        out = call(cmd, "", text=text, pin=pin)
        ms = (time.perf_counter() - t0) * 1000
    except (OSError, ValueError) as err:
        print(f"deck unreachable at {os.environ.get('GHM_DECK_URL') or 'http://127.0.0.1:7377'}: {err}. "
              "Start it: python -S -B budget_deck.py serve")
        return 1
    print(out.get("text", ""))
    if cmd == "status":
        print(f"round trip: {ms:.1f} ms")
    return int(out.get("code", 0))


# ---- the proof ------------------------------------------------------------------------------------------------

def selftest() -> int:
    import contextlib
    import io
    import tempfile
    bad, saved = [], dict(os.environ)
    srv = server(0, folder=Path(tempfile.mkdtemp(prefix="deck-")))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ms = 0.0
    try:
        os.environ.update(GHM_DECK_URL=f"http://127.0.0.1:{srv.server_address[1]}", GHM_DECK_TOKEN="")
        os.environ.pop("CLAUDE_CODE_REMOTE", None)
        top = kit.sandbox()
        ev = lambda name, sid, **kw: {"hook_event_name": name, "session_id": sid, "cwd": str(top), **kw}  # noqa: E731
        edit = lambda sid: reply(ev("PreToolUse", sid, tool_name="Edit", tool_input={"file_path": "a"}))  # noqa: E731
        after = lambda sid: json.dumps(reply(ev("PostToolUse", sid, tool_name="Read")))  # noqa: E731

        # 1. one slot: a desktop session takes it, a cloud session is refused, end of turn hands it over
        bad += ["SessionStart said nothing"] * ("DECK" not in json.dumps(reply(ev("SessionStart", "AAAA1111"))))
        bad += ["the first writer was refused"] * (edit("AAAA1111") is not None)
        os.environ["CLAUDE_CODE_REMOTE"] = "true"
        reply(ev("SessionStart", "BBBB2222"))
        refused = json.dumps(edit("BBBB2222"))
        bad += ["a second session wrote while the slot was held"] * ("AAAA1111" not in refused or "deny" not in refused)
        reply(ev("Stop", "AAAA1111"))
        bad += ["the slot did not pass at the holder's end of turn"] * (edit("BBBB2222") is not None)
        bad += ["the old holder still writes"] * (edit("AAAA1111") is None)

        # 2. commanded mid-response, one session at a time: only the holder is given its instruction
        with contextlib.redirect_stdout(io.StringIO()):
            cli(["tell", "AAAA", "stop editing and write the tests"])
            cli(["tell", "BBBB", "run the linter"])
        bad += ["a session without the slot was instructed"] * ("tests" in after("AAAA1111"))
        bad += ["the holder was not instructed mid-response"] * ("linter" not in after("BBBB2222"))
        bad += ["an instruction was given twice"] * ("linter" in after("BBBB2222"))
        reply(ev("Stop", "BBBB2222"))                                   # B's turn ends; A has an instruction waiting
        bad += ["the session with an instruction waiting did not get the slot"] * ("tests" not in after("AAAA1111"))

        # 3. speed: one hook's round trip, in process
        t0 = time.perf_counter()
        for _ in range(50):
            after("BBBB2222")
        ms = (time.perf_counter() - t0) * 1000 / 50
        bad += [f"a round trip took {ms:.1f} ms (over 50)"] * (ms > 50)
        t0 = time.perf_counter()
        for _ in range(50):
            srv.deck.ask("after", "BBBB2222", {})
        inside = (time.perf_counter() - t0) * 1000 / 50
        t0 = time.perf_counter()
        for _ in range(50):
            call("after", "BBBB2222")
        http = (time.perf_counter() - t0) * 1000 / 50
        print(f"  of which: deck work {inside:.2f} ms, HTTP call {http:.2f} ms")
        time.sleep(SAVE_EVERY + 0.5)
        copy = srv.deck.file.read_text(encoding="utf-8") if srv.deck.file.is_file() else ""
        bad += ["the disk copy was not written within SAVE_EVERY"] * ("BBBB2222" not in copy)

        # 4. RAM: a fact in, a task that pulls only what it needs back out
        reply(ev("UserPromptSubmit", "BBBB2222", prompt="deck: the billing api lives in services/bill"))
        reply(ev("UserPromptSubmit", "BBBB2222", prompt="deck: the css uses tailwind"))
        said = json.dumps(reply(ev("UserPromptSubmit", "BBBB2222", prompt="task: fix billing totals")))
        bad += [f"the task was not shown exactly its note: {said}"] * ("services/bill" not in said or "tailwind" in said)

        # 5. bloat: told once, then retired into a fresh start that carries task, notes and card
        rows = [{"type": "assistant", "message": {"id": f"m{i}", "role": "assistant", "usage": {"input_tokens": c},
                 "content": [{"type": "text", "text": "OPEN: totals still off by one"}]}}
                for i, c in enumerate([20000] + [200000] * 10)]
        log = Path(tempfile.mkdtemp(prefix="deck-t-")) / "t.jsonl"
        log.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
        bad += ["a bloated session was not told"] * ("bloated" not in json.dumps(reply(ev("Stop", "BBBB2222", transcript_path=str(log)))))
        bad += ["a bloated session was told twice"] * (reply(ev("Stop", "BBBB2222", transcript_path=str(log))) is not None)
        with contextlib.redirect_stdout(io.StringIO()) as out:
            cli(["retire", "BBBB"])
            cli(["queue", "write the billing tests"])
            cli(["next"])
            cli(["status"])
        text = out.getvalue()
        bad += [f"retire/next/status printed the wrong thing: {text!r}"] * (
            "task: fix billing totals" not in text or "off by one" not in text
            or "task: write the billing tests" not in text or "round trip" not in text)

        # 6. fail open: no deck, an error for run() to swallow
        os.environ["GHM_DECK_URL"] = "http://127.0.0.1:9"
        try:
            reply(ev("PreToolUse", "CCCC3333", tool_name="Edit", tool_input={}))
            bad.append("an unreachable deck did not raise for run() to swallow")
        except OSError:
            pass
    finally:
        srv.shutdown()
        os.environ.clear()
        os.environ.update(saved)
    print(f"  one hook's round trip to the deck: {ms:.2f} ms")
    return kit.report("BUDGET DECK", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--hook"]:
        kit.run(reply)
    sys.exit(cli(sys.argv[1:]))
