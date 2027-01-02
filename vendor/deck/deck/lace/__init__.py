"""The lace: Deck's plug-in bus for braces. A brace is one small module that takes a piece of work off the model.

Every Claude Code hook event Deck sees (pre-tool, post-tool, post-fail, prompt, stop, session-start, compact, end)
also goes through the lace. Each brace that is switched on may answer with a verdict:

    deny     (pre-tool)   refuse the call; the reason is what the model reads instead of a tool result
    ask      (pre-tool)   ask Max instead of the model deciding
    input    (pre-tool)   the call's arguments, rewritten (Claude Code's updatedInput); later braces see the new ones
    output   (post-tool)  the tool's result, replaced (updatedToolOutput)
    context  (any)        text added for the model (additionalContext); every brace's text is joined
    block    (prompt)     the prompt never reaches the model; the reason is shown to Max (a zero-token turn)
             (stop)       the model is sent back once with the reason
    message  (any)        a line shown to Max only (systemMessage)

Rules every brace keeps:
  - standard library only, and no Deck imports at module level: the fast hook path loads the lace without Deck.
  - fail open: a brace that raises is skipped and its error logged (DECK_HOME/lace/errors.log). Deck never blocks
    work because a brace broke. After BENCH_AFTER errors in a row it is benched (DECK_HOME/lace/benched.json): not
    asked at all until its file changes or RETRY_S pass, then tried once more (an old sibling repo, a half-done
    update: the error repeats on every event otherwise). One success takes it off the bench.
  - on by default only when it acts on a narrow, checkable condition and lets a repeat through (DEFAULT_ON);
    the rest wait for Max (DEFAULT_OFF says why). `deck lace on|off NAME` (or `all`) is Max's switch; config
    "lace": {"NAME": false}; DECK_LACE=0 in the environment turns every brace off at once.
  - every verdict is counted in DECK_HOME/lace/fired.jsonl (time, brace, event, kind, session), so `deck lace`
    shows what each brace did and `deck lace census` can weigh it against the turns it saved.

A brace module defines NAME, ABOUT and any of the handlers below; each gets an Event and returns a dict or None.
    pre_tool  post_tool  post_fail  prompt  stop  session_start  compact  end
It may also define cli(args: list) -> int for `deck lace NAME ARGS...`.
"""
import hashlib
import importlib
import json
import os
import re
import sys
import time

# Every brace, in the order the bus asks them. A deny or block from an earlier brace ends the round for that event.
BRACES = ["screen", "egress", "heldgate", "echo", "scaffold", "frames", "symbols", "clerk", "maxonly", "res_judicata", "editfix",
          "gauge", "negcache", "residency", "twins", "drift", "orient", "polltrap", "laws", "speechact", "certs", "doneproof", "planfirst", "reprofirst", "askcover", "redlast", "callers", "subproof", "hedgecheck", "intentions",
          "speedbugs", "turnmeter", "supervisor", "antidote", "cells", "capsule", "reflex", "transpose",
          "subroute", "misroute", "think", "atlas", "preload", "offer", "selfcheck"]
TOOLS_ONLY = ["census", "uptake", "prophet", "tactics", "drill"]
# On unless Max turns them off: each acts only on a narrow, checkable condition and lets a repeat through.
DEFAULT_ON = {"doneproof", "planfirst", "reprofirst", "askcover", "redlast", "callers", "subproof", "hedgecheck", "twins", "drift", "orient", "heldgate", "res_judicata", "editfix", "gauge", "negcache", "polltrap", "laws", "certs",
              "intentions", "speedbugs", "supervisor", "antidote", "cells", "capsule", "reflex", "transpose",
              "scaffold", "frames", "symbols", "clerk", "screen", "egress", "subroute", "misroute", "think",
              "atlas", "preload", "offer", "selfcheck"}
# Off until Max turns them on, and why.
DEFAULT_OFF = {
    "maxonly": "asks the user a permission question: an unattended cloud session would wait on it",
    "residency": "Claude Code itself added, then removed, the same re-read dedup (v2.1.86 -> v2.1.317); unmeasured here",
    "speechact": "writes seeds, questions and notes into the shared state; its precision is not measured yet",
    "echo": "it changes what the user gets back for a repeated prompt (a re-ask may mean try again)",
    "turnmeter": "a fixed turn cap cost about 5 points of solve rate in the study it comes from; wait for the census",
}  # no hook handlers: commands only (deck lace NAME ...)
HANDLERS = ("pre_tool", "post_tool", "post_fail", "prompt", "stop", "subagent_stop", "session_start", "compact", "end")
EVENT_HANDLER = {"pre-tool": "pre_tool", "post-tool": "post_tool", "post-fail": "post_fail", "prompt": "prompt",
                 "stop": "stop", "subagent-stop": "subagent_stop", "session-start": "session_start", "compact": "compact", "end": "end"}
_cfg = {"key": None, "data": {}}
_mods: dict = {}


def home() -> str:
    return os.environ.get("DECK_HOME") or os.path.join(os.path.expanduser("~"), ".deck")


def path(*parts: str) -> str:
    p = os.path.join(home(), "lace", *parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p


def config() -> dict:
    """DECK_HOME/config.json, read again only when it changed (hooks run on every tool call)."""
    p = os.path.join(home(), "config.json")
    try:
        st = os.stat(p)
    except OSError:
        return {}
    m = (p, st.st_mtime_ns, st.st_size)
    if m != _cfg["key"]:
        try:
            with open(p, encoding="utf-8-sig") as f:
                _cfg["data"] = json.load(f)
        except (OSError, ValueError):
            _cfg["data"] = {}
        _cfg["key"] = m
    return _cfg["data"] if isinstance(_cfg["data"], dict) else {}


def enabled(name: str) -> bool:
    """Max's switch for this brace, else his switch for all, else the default. DECK_LACE=0 turns every brace off."""
    if os.environ.get("DECK_LACE") == "0":
        return False
    on = config().get("lace") or {}
    if not isinstance(on, dict):
        on = {}
    if name in on:
        return bool(on[name])
    if "all" in on:
        return bool(on["all"])
    return name in DEFAULT_ON


def setting(name: str, key: str, default=None):
    """A brace's own knob: config "lace_NAME": {"KEY": value}."""
    s = config().get(f"lace_{name}") or {}
    return s.get(key, default) if isinstance(s, dict) else default


_HANDLER_DEF = None
_handlers: dict = {}


def handles(name: str, h: str) -> bool:
    """Does brace NAME define handler H, read from its source without importing it? Each hook is a fresh process, so
    every brace was imported on every call. Measured 2026-12-07 (4 alternating rounds of 25 calls, no live link):
    pre-tool median 105 -> 95 ms, post-tool unchanged (~86 ms). A brace whose source cannot be read is imported."""
    global _HANDLER_DEF
    if name in _mods:
        return getattr(_mods[name], h, None) is not None
    if name not in _handlers:
        try:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), name + ".py"), encoding="utf-8") as f:
                src = f.read()
        except OSError:
            return True
        if _HANDLER_DEF is None:
            import re
            _HANDLER_DEF = re.compile(r"^(?:async\s+)?def\s+(" + "|".join(HANDLERS) + r")\s*\(|^(" + "|".join(HANDLERS)
                                      + r")\s*=", re.M)
        _handlers[name] = {a or b for a, b in _HANDLER_DEF.findall(src)}
    return h in _handlers[name]


def module(name: str):
    if name not in _mods:
        _mods[name] = importlib.import_module(f"{__name__}.{name}")
    return _mods[name]


class Event:
    """One hook event, as a brace sees it. Keys of Claude Code's input are reachable as attributes too."""

    def __init__(self, event: str, data: dict):
        self.event, self.data = event, data if isinstance(data, dict) else {}
        d = self.data
        self.sid = str(d.get("session_id") or "")
        self.cwd = str(d.get("cwd") or "")
        self.tool = str(d.get("tool_name") or "")
        inp = d.get("tool_input")
        self.inp = dict(inp) if isinstance(inp, dict) else {}
        self.resp = d.get("tool_response")
        self.prompt = str(d.get("prompt") or "")
        self.transcript = str(d.get("transcript_path") or "")
        self.again = bool(d.get("stop_hook_active"))
        self.agent = str(d.get("agent_id") or "")  # set when the event fires inside a subagent (hooks doc)

    @property
    def cmd(self) -> str:
        return str(self.inp.get("command") or "") if self.tool in ("Bash", "PowerShell") else ""

    @property
    def last_words(self) -> str:
        return str(self.data.get("last_assistant_message") or "")

    def text_out(self) -> str:
        """The tool's output as text (stdout + stderr for Bash, the file for Read, the error for a failure)."""
        return text_of(self.resp if self.event != "post-fail" else (self.data.get("error") or self.resp))


def text_of(resp) -> str:
    if isinstance(resp, str):
        return resp
    if isinstance(resp, dict):
        f = resp.get("file")
        if isinstance(f, dict) and isinstance(f.get("content"), str):
            return f["content"]
        parts = [resp.get(k) for k in ("stdout", "stderr", "output", "content", "error") if isinstance(resp.get(k), str)]
        return "\n".join(p for p in parts if p)
    if isinstance(resp, list):
        return "\n".join(text_of(x) if not isinstance(x, dict) else str(x.get("text") or "") for x in resp)
    return ""


def fired(name: str, event: str, kind: str, sid: str = "", **extra) -> None:
    try:
        with open(path("fired.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"t": round(time.time(), 3), "brace": name, "event": event, "kind": kind,
                                "sid": sid[:12], **extra}) + "\n")
    except OSError:
        pass


BENCH_AFTER = 3
RETRY_S = 3600
_bench = {"key": None, "data": {}}


def _src_sig(name: str) -> int:
    try:
        return os.stat(os.path.join(os.path.dirname(os.path.abspath(__file__)), name + ".py")).st_mtime_ns
    except OSError:
        return 0


def benched() -> dict:
    """{brace: {n, sig, t, last}}: braces that raised on their last calls. Read again only when the file changed."""
    p = os.path.join(home(), "lace", "benched.json")
    try:
        st = os.stat(p)
    except OSError:
        _bench.update(key=None, data={})
        return _bench["data"]
    k = (st.st_mtime_ns, st.st_size)
    if k != _bench["key"]:
        try:
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
        except (OSError, ValueError):
            d = {}
        _bench.update(key=k, data=d if isinstance(d, dict) else {})
    return _bench["data"]


def _bench_save(d: dict) -> None:
    p = path("benched.json")
    try:
        tmp = f"{p}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f)
        os.replace(tmp, p)
    except OSError:
        pass
    _bench.update(key=None)


def on_bench(name: str) -> bool:
    """True while the brace is benched: it raised BENCH_AFTER times in a row, its file is unchanged and its retry
    time has not come."""
    b = benched().get(name)
    if not isinstance(b, dict) or b.get("n", 0) < BENCH_AFTER:
        return False
    return b.get("sig") == _src_sig(name) and time.time() - float(b.get("t") or 0) < RETRY_S


def _ok(name: str) -> None:
    d = benched()
    if name in d:
        d = {k: v for k, v in d.items() if k != name}
        _bench_save(d)


def _err(name: str, event: str, e: Exception) -> None:
    d = dict(benched())
    b = d.get(name) if isinstance(d.get(name), dict) else {}
    n = int(b.get("n", 0)) + 1
    d[name] = {"n": n, "sig": _src_sig(name), "t": time.time(), "last": f"{type(e).__name__}: {e}"[:300]}
    _bench_save(d)
    if n == BENCH_AFTER:
        try:
            with open(path("errors.log"), "a", encoding="utf-8") as f:
                f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {name} benched: raised {n} times in a row; skipped until"
                        f" its file changes or {RETRY_S // 60} min pass, then tried again\n")
        except OSError:
            pass
        fired(name, event, "benched")
    try:
        with open(path("errors.log"), "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {name} {event}: {type(e).__name__}: {e}\n")
    except OSError:
        pass
    sys.stderr.write(f"deck lace {name}: {e}\n")


REFUSED_S = 3600  # a refused call run within this long counts against the refusal


def _call_key(tool: str, inp: dict) -> str:
    """One tool call, the same whether or not DECK_FRESH=1 (the documented way past a refusal) was put in front."""
    inp = dict(inp)
    if tool in ("Bash", "PowerShell"):
        inp["command"] = " ".join(re.sub(r"^\s*DECK_FRESH=1\s+", "", str(inp.get("command") or "")).split())
    return hashlib.sha1(f"{tool}\0{json.dumps(inp, sort_keys=True, default=str)}".encode()).hexdigest()[:16]


def _refused(ev, name: str = "") -> None:
    """The quality test of a refusal: a refused call that runs anyway within the hour is fired as 'overridden'.
    name given: remember this refused call. Else (post-tool): was this call refused a moment ago?"""
    p = path("refused.json")
    if not name and not os.path.exists(p):
        return
    try:
        with open(p, encoding="utf-8") as f:
            book = json.load(f)
    except FileNotFoundError:
        book = {}
    except ValueError:
        book = None
    if not isinstance(book, dict):  # moved aside (kept for a look), so the next call starts a clean record
        os.replace(p, p + ".bad")
        raise ValueError(f"{p} was not a JSON object; moved to {p}.bad, the refusals in it are not counted")
    now, k = time.time(), _call_key(ev.tool, ev.inp)
    mine = {x: v for x, v in (book.get(ev.sid) or {}).items() if now - v[1] < REFUSED_S}
    if name:
        mine[k] = [name, now]
    elif k in mine:
        fired(mine.pop(k)[0], "post-tool", "overridden", ev.sid, tool=ev.tool)
    else:
        return
    book[ev.sid] = mine
    with open(p, "w", encoding="utf-8") as f:
        json.dump({s: v for s, v in book.items() if v}, f)


NOT_WORDS = ("cells", "laws", "intentions")  # at a prompt these tell what changed or is due; the rest read what Max asks


def _notice(text: str) -> bool:
    if text.lstrip()[:1] not in ("<", "["):
        return False
    from deck.sessions import replies
    return replies.notice(text)


def run(event: str, data: dict, only=None) -> dict:
    """Ask every switched-on brace about one event. Returns the merged verdict (empty when none acted)."""
    h = EVENT_HANDLER.get(event)
    if not h:
        return {}
    ev = Event(event, data)
    if event == "post-tool" and ev.sid and ev.tool:
        try:
            _refused(ev)
        except Exception as e:  # noqa: BLE001 the quality count fails open like a brace, and is logged like one
            _err("refused", event, e)
    # what runs on this event: a brace that leaves a job to another (reflex's call log to capsule) sees it really runs
    names = [n for n in (only or BRACES) if event != "prompt" or n in NOT_WORDS or not _notice(ev.prompt)]
    ev.running = [n for n in (only or BRACES) if enabled(n) and not on_bench(n)]
    out: dict = {}
    ctx, msg = [], []
    for name in names:
        if not enabled(name) or on_bench(name) or not handles(name, h):
            continue
        try:
            fn = getattr(module(name), h, None)
            if fn is None:
                continue
            got = fn(ev)
        except Exception as e:  # noqa: BLE001 a broken brace never blocks work
            _err(name, event, e)
            continue
        if name in benched():
            _ok(name)
        if not got:
            continue
        got = soften(name, got)
        for kind in ("deny", "ask", "input", "output", "context", "block", "message"):
            if got.get(kind) not in (None, ""):
                fired(name, event, kind, ev.sid, **({"tool": ev.tool} if ev.tool else {}),
                      **({"call": str(ev.data.get("tool_use_id"))} if ev.data.get("tool_use_id") else {}))
        if got.get("context"):
            ctx.append(str(got["context"]))
        if got.get("message"):
            msg.append(str(got["message"]))
        if got.get("input") is not None:
            ev.inp = dict(got["input"])
            ev.data["tool_input"] = ev.inp
            out["input"] = ev.inp
        if got.get("output") is not None:
            out["output"] = got["output"]
            ev.resp = got["output"]
        for kind in ("deny", "block", "ask"):
            if got.get(kind):
                out[kind] = str(got[kind])
                out["by"] = name
        if out.get("deny") or out.get("block"):
            if out.get("deny") and ev.sid and ev.tool:
                try:
                    _refused(ev, name)
                except Exception as e:  # noqa: BLE001 as above
                    _err("refused", event, e)
            break
    if ctx:
        out["context"] = "\n".join(ctx)
    if msg:
        out["message"] = "\n".join(msg)
    return out


def soften(name: str, got: dict) -> dict:
    """Strictness switch: a brace listed in config "lace_soft" says its refusal as one line of context instead of
    refusing (deny) or sending back (block). For sessions Max watches: the gate informs, the model decides."""
    soft = config().get("lace_soft") or []
    if not isinstance(soft, list) or name not in soft or not (got.get("deny") or got.get("block")):
        return got
    why = str(got.get("deny") or got.get("block"))
    rest = {k: v for k, v in got.items() if k not in ("deny", "block")}
    rest["context"] = "\n".join(x for x in (rest.get("context"), f"deck {name} (soft): {why}") if x)
    return rest


HOOK_NAME = {"pre-tool": "PreToolUse", "post-tool": "PostToolUse", "post-fail": "PostToolUseFailure",
             "prompt": "UserPromptSubmit", "stop": "Stop", "subagent-stop": "SubagentStop", "session-start": "SessionStart", "compact": "PreCompact",
             "end": "SessionEnd"}


def merge(event: str, deck_out: str, verdict: dict) -> str:
    """Join the lace's verdict with what Deck's own hook already answered. Deck's own refusals and blocks win."""
    if not verdict:
        return deck_out
    if event == "compact":  # PreCompact answers in plain text: the summary's instructions
        return "\n".join(x for x in (deck_out, verdict.get("context", "")) if x)
    try:
        base = json.loads(deck_out) if deck_out else {}
    except ValueError:
        return deck_out
    if not isinstance(base, dict):
        return deck_out
    hso = base.get("hookSpecificOutput") if isinstance(base.get("hookSpecificOutput"), dict) else {}
    name = HOOK_NAME.get(event, "")
    if event == "pre-tool":
        if hso.get("permissionDecision") == "deny":
            return deck_out
        if verdict.get("deny"):
            hso = {"hookEventName": name, "permissionDecision": "deny",
                   "permissionDecisionReason": f"deck {verdict.get('by', 'lace')}: {verdict['deny']}"}
        else:
            if verdict.get("ask"):
                hso.update(hookEventName=name, permissionDecision="ask",
                           permissionDecisionReason=f"deck {verdict.get('by', 'lace')}: {verdict['ask']}")
            if verdict.get("input") is not None:
                hso.update(hookEventName=name, updatedInput=verdict["input"])
                hso.setdefault("permissionDecision", "allow" if not verdict.get("ask") else "ask")
            if verdict.get("context"):
                hso.update(hookEventName=name, additionalContext="\n".join(
                    x for x in (hso.get("additionalContext"), verdict["context"]) if x))
    elif event in ("prompt", "stop", "subagent-stop"):
        if base.get("decision") == "block":
            return deck_out
        if verdict.get("block"):
            base = {"decision": "block", "reason": verdict["block"]}
            if event == "prompt":  # the reason goes to Max; nothing reaches the model
                base["systemMessage"] = verdict["block"]
            hso = {}
        elif verdict.get("context"):
            hso.update(hookEventName=name, additionalContext="\n".join(
                x for x in (hso.get("additionalContext"), verdict["context"]) if x))
    else:
        if verdict.get("output") is not None and event == "post-tool":
            hso.update(hookEventName=name, updatedToolOutput=verdict["output"])
        if verdict.get("context"):
            hso.update(hookEventName=name, additionalContext="\n".join(
                x for x in (hso.get("additionalContext"), verdict["context"]) if x))
    if hso:
        base["hookSpecificOutput"] = hso
    if verdict.get("message"):
        base["systemMessage"] = "\n".join(x for x in (base.get("systemMessage"), verdict["message"]) if x)
    return json.dumps(base) if base else ""


def any_on() -> bool:
    return any(enabled(n) for n in BRACES)
