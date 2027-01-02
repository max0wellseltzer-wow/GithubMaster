"""Claude Code hooks: how Deck keeps every session (desktop or cloud) on the one active task.

session-start  joins the session to the active task and gives it the short brief (instead of many file reads),
               plus the notes and library entries the task needs (only ones that match it; at most 3 each)
prompt         says nothing while the session is on track; tells a held session it is on hold
pre-tool       a held session may only run deck commands; an edit outside the task's paths is refused, and
               the second one puts the session on hold; a Claude session cannot pass --yes to deck run, nor
               write Deck's own files; deep work (edits, shell writes, git commit/push...) needs the slot
               (deck/sessions/live.py); with autorun on (Max's switch), `deck run NAME` of a safe string needs no prompt
               while another session resolves merge conflicts against main, a move of main is refused
               (deck/sessions/freeze.py)
post-tool      a git merge/pull/rebase that stops in conflicts against main freezes main for this session;
               the slot holder is handed Deck's instructions mid-response (deck tell); long shell output is cut
               to its head, tail and error lines before Claude reads it, the whole saved to a file (deck/handoff/trim.py)
stop           an instruction still waiting sends the holder back to it; else the slot passes on; context size
               is measured and Max is told once when a fresh session would cost less (deck retire)
end            the session leaves the live link; its slot passes on
Install into a folder: deck install FOLDER [--lean]. Remove: deck uninstall FOLDER.
Install also registers the deck MCP server (FOLDER/.mcp.json, enabled in settings.json), so the session has Deck's
commands as tools (deck_board, deck_next, deck_log, deck_handoff, ...), and copies the deck skill to
FOLDER/.claude/skills/deck (how to work through Deck).
"""
import contextlib
import json
import os
import pathlib
import re
import shlex
import shutil
import sys
import threading
import time

from deck.run import bank, runner
from deck.base import core, errlog, store
from deck.sessions import freeze, live
from deck.handoff import keepalive, library, recorder, trim
from deck import lace
from deck.remember import memory, workset

EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
SKILL_DIR = r"(?<![\w-])skill(?:s|-library)[\\/]+([\w.-]+)[\\/]+"
SKILL_READ = re.compile(SKILL_DIR + r"SKILL\.md\b", re.I)  # reading a skill's page is using it
SKILL_RUN = re.compile(r"(?<![\w-])(?:python3?|py|bash|sh|node|pwsh|powershell)(?:\.exe)?\s+(?:-\S+\s+)*[\"']?[^\s\"']*?"
                       + SKILL_DIR + r"(?:[\w.-]+[\\/]+)*[\w.-]+\.(?:py|sh|js|ps1)\b", re.I)  # running its script
GIT_MOVES = re.compile(r"\bgit\s+(commit|push|merge|rebase|reset|checkout|switch|cherry-pick|revert|stash|apply|am|tag)\b")
SHELL_WRITES = re.compile(r"(?:^|[\s;&|(])(?:\d?>>?|&>)\s*([^\s;&|<>()]+)|\btee\s+(?:-a\s+)?([^\s;&|]+)"
                          r"|\b(?:rm|rmdir|mv|cp|touch|mkdir|ln|chmod|truncate|install)\s+([^;&|]+)"
                          r"|\bsed\s+-i\S*\s+([^;&|]+)|\b(?:Set-Content|Add-Content|Out-File|Remove-Item|"
                          r"New-Item|Move-Item|Copy-Item)\b([^;&|]*)", re.I)
REDIRECT = re.compile(r"(?:\"(?:[^\"\\]|\\.)*\"|'[^']*')|(?:\d?>>?\|?|&>>?)\s*(\"[^\"]*\"|'[^']*'|[^\s;&|<>()]+)")
REMOVERS = {"rm", "rmdir", "mv", "unlink", "shred", "git rm", "git mv", "ri", "del", "erase", "rd", "mi", "move", "ren", "rni",
            "remove-item", "move-item", "rename-item"}
WRITERS = {"touch", "truncate", "tee", "chmod", "mkdir", "git checkout", "git restore", "sc", "ac", "ni", "clc", "set-content",
           "add-content", "clear-content", "out-file", "new-item"}
COPIERS = {"cp", "ln", "install", "rsync", "copy", "copy-item", "cpi"}
MAY_WRITE = re.compile(r">|\b(?:" + "|".join(sorted({w.split()[-1] for w in REMOVERS | WRITERS | COPIERS})) +
                       r"|sed|perl|find|dd|curl|wget|sort|patch)\b", re.I)  # the only commands worth taking apart
SCRATCH = ("/tmp/", "/dev/", "/var/tmp/", "$TMP", "$TEMP", "%TEMP%", "$env:TEMP")
PY = r"[\w./\\:~-]*python[\w.-]*(?:\.exe)?"
RUN_ONLY = re.compile(r"\s*(?:" + PY + r"\s+(?:-\S+\s+)*(?:-m\s+deck|\S*deck[/\\]hookrun\.py)|deck)\s+run\s+"
                      r"([A-Za-z0-9_.-]+)((?:\s+[A-Za-z0-9_]+=[A-Za-z0-9_./:@-]*)*)\s*")
DECK_CMD = re.compile(r"^\s*(" + PY + r"\s+(-\S+\s+)*(-m\s+deck|\S*deck[/\\]hookrun\.py)|deck)\b")
BEFORE = re.compile(r"^\s*(?:(?:if|then|elif|else|while|until|do|!|\{|time|\w+=[^\s\"']*)\s+)+")
INTO = r"\"(?:[^\"ESC]|ESC.)*\"|'[^']*'|(>>?\s*(?:\"[^\"]*\"|'[^']*'|[^\s;&|<>()]+))"  # a > outside of quotes, and its file
# Tools that read other sessions or Claude's own memory; denied by `deck install --lean`. Check names with /mcp.
LEAN_DENY = ["mcp__claude-code-remote__list_sessions", "mcp__claude-code-remote__list_events",
             "mcp__claude-code-remote__get_event", "mcp__ccd_session_mgmt__list_sessions",
             "mcp__ccd_session_mgmt__get_session"]


CONTEXT_CAP = 9500  # Claude Code moves hook text over 10,000 characters to a file and shows Claude a preview only


def capped(text: str, event: str = "") -> str:
    """Hook text under CONTEXT_CAP characters: a longer one keeps its head, and the whole goes to DECK_HOME/out/, so
    Claude reads the part that matters in full instead of a preview, and the prefix stays small and stable."""
    if not isinstance(text, str) or len(text) <= CONTEXT_CAP:
        return text
    d = store.path("out")
    os.makedirs(d, exist_ok=True)
    where = os.path.join(d, f"context-{event or 'hook'}-{time.strftime('%Y%m%d-%H%M%S')}-{os.getpid()}.txt")
    from deck.handoff.scrub import scrub
    with open(where, "w", encoding="utf-8", errors="replace") as f:
        f.write(scrub(text))
    kept = text[:CONTEXT_CAP - 300].rsplit("\n", 1)[0]
    return kept + f"\n[deck: {len(text) - len(kept):,} characters cut to stay under 10,000; whole text: {where}]"


def _out(event: str, **kw) -> str:
    if "additionalContext" in kw:
        kw["additionalContext"] = capped(kw["additionalContext"], event)
    return json.dumps({"hookSpecificOutput": {"hookEventName": event, **kw}})


def link() -> str:
    rid = os.environ.get("CLAUDE_CODE_REMOTE_SESSION_ID", "")
    return f"https://claude.ai/code/{rid.replace('cse_', 'session_', 1)}" if rid else ""


def shell_targets(cmd: str) -> list:
    """What a shell command writes or removes, as written (best effort). [] for a read."""
    out = []
    for m in SHELL_WRITES.finditer(cmd):
        part = next(g for g in m.groups() if g is not None)
        words = [w for w in part.split() if not w.startswith("-")] or [part.strip()]
        out += [w.strip("'\"") for w in words if w.strip("'\"") and not re.fullmatch(r"&?\d", w)]
    return out


def deep_work(tool: str, inp: dict) -> list:
    """The paths a call changes in the work tree ([] for shallow work: reads, searches, temp files)."""
    if tool in EDIT_TOOLS:
        return [inp.get("file_path") or inp.get("notebook_path") or "(file)"]
    cmd = inp.get("command", "") if tool in ("Bash", "PowerShell") else ""
    if DECK_CMD.match(cmd):  # the words of a deck command are no work, but where it writes to and what comes after it are
        from deck.fix import askfirst
        ps = tool == "PowerShell"
        cmd = "\n".join(" ".join(re.findall(INTO.replace("ESC", "`" if ps else r"\\"), st)) if DECK_CMD.match(BEFORE.sub("", st))
                        else st for st, _ in askfirst._commands(cmd, ps, words=True)[0])
    if not cmd:
        return []
    if GIT_MOVES.search(cmd):
        return ["(git history)"]
    return [t for t in shell_targets(cmd) if not t.replace("\\", "/").startswith(SCRATCH)]


def writes(tool: str, inp: dict, cwd: str = "") -> list:
    """Every path a call changes, whole, for the guards that no session may pass (protect, DECK_HOME). deep_work answers
    another question, which slot a call needs: one git word there stands for the whole command, a `cd` before a name and a
    quoted name with a space are not followed, and /tmp is nobody's. A folder that is removed or moved ends with /."""
    if tool in EDIT_TOOLS:
        return [str(inp.get("file_path") or inp.get("notebook_path") or "")]
    cmd = str(inp.get("command") or "") if tool in ("Bash", "PowerShell") else ""
    if not cmd or not MAY_WRITE.search(cmd):
        return []
    from deck.fix import askfirst
    ps, out = tool == "PowerShell", []
    for st, here in askfirst._commands(re.sub(r"\\\r?\n", " ", cmd), ps, words=True)[0]:
        got = [m[1].strip("\"'") for m in REDIRECT.finditer(st) if m[1]]
        try:
            words = shlex.split(re.sub(r"\\(?![\"'])", r"\\\\", st) if ps or os.name == "nt" else st)
        except ValueError:
            words = [w.strip("\"'") for w in st.split()]
        while words and (words[0] in freeze.BEFORE or re.match(r"\w+=", words[0])):
            words = words[1:]
        got += _written(words)
        for x in got:
            x = os.path.join(os.path.expanduser(here), os.path.expanduser(x)).replace("\\", "/")
            whole = os.path.normpath(os.path.join(cwd, x)).replace("\\", "/") + ("/" if x.endswith("/") else "")
            if not x.startswith(SCRATCH) or "/.deck/" in whole + "/" or cwd and whole.startswith(cwd.replace("\\", "/").rstrip("/") + "/"):
                out.append(whole if cwd else x)
    return out


def _written(words: list) -> list:
    """The files one simple command (its words) writes or removes."""
    for i, w in enumerate(words):  # what comes after a > is REDIRECT's
        if re.match(r"\d?>|&>|\d?<", w):
            words = words[:i]
            break
    if not words:
        return []
    prog, rest = re.split(r"[\\/]", words[0])[-1].lower().removesuffix(".exe"), words[1:]
    if prog == "git":
        rest, at = freeze._git_args(words, "")
        prog, rest = "git " + (rest[0] if rest else ""), rest[1:]
        if prog == "git checkout":  # a branch, unless names follow a --
            rest = rest[rest.index("--") + 1:] if "--" in rest else []
        rest = [os.path.join(at, w) if at not in ("", ".") and not w.startswith("-") else w for w in rest]
    named = [w for w in rest if not w.startswith("-")]
    if prog in REMOVERS:
        return named + [w.rstrip("/\\") + "/" for w in named]
    if prog in WRITERS:
        return named
    if prog in COPIERS and named:
        into = next((rest[i + 1] for i, w in enumerate(rest[:-1]) if w.lower() in ("-t", "--target-directory", "-destination")), named[-1])
        return [into] + [into.rstrip("/\\") + "/" + re.split(r"[\\/]", w.rstrip("/\\"))[-1] for w in named if w != into]
    if prog in ("sed", "perl") and any(re.match(r"-(?:i|-in-place|[a-zA-Z]*i\b)", w) for w in rest):
        return named
    if prog == "find" and ("-delete" in rest or re.search(r"-(?:exec|ok)(?:dir)? (?:\S*/)?(?:rm|mv|truncate) ", " ".join(rest))):
        return [x for w in rest[:next((i for i, w in enumerate(rest) if w.startswith("-")), 0)] for x in (w, w.rstrip("/") + "/")]
    if prog == "dd":
        return [w[3:] for w in rest if w.startswith("of=")]
    if prog in ("curl", "wget", "sort"):
        return [rest[i + 1] for i, w in enumerate(rest[:-1]) if w == ("-O" if prog == "wget" else "-o") or w == "--output"]
    return named[:1] if prog == "patch" else []


def lane_of(paths: list, cwd: str = "") -> list:
    """The lanes (git work-tree roots) a call changes: one slot per repo (deck/sessions/live.py LANES). A path that is not a
    file (git history, a shell write with no target) is the working folder's. [""]: no repo, or config
    "slot_per_repo": false, so the one shared slot."""
    cfg = store.config()
    if cfg.get("slot_per_repo") is False:
        return [""]
    split = cfg.get("slot_split") or {}  # {"GithubMaster": ["loadout", "workshop"]}: those folders get a slot each
    out = set()
    for p in paths or ["(here)"]:
        q = cwd if p.startswith("(") else os.path.expanduser(p)
        if not q or not (os.path.isabs(q) or cwd):  # a relative path and no folder: its repo is unknown
            out.add("")
            continue
        q = os.path.abspath(os.path.join(cwd, q))
        d = q if os.path.isdir(q) else os.path.dirname(q)
        root = ""
        while d:
            if os.path.exists(os.path.join(d, ".git")):
                root = d.replace("\\", "/")
                top = os.path.relpath(q, d).replace("\\", "/").split("/")[0]
                if top in (split.get(os.path.basename(d)) or []):
                    root += "/" + top  # a big repo split in lanes: each named folder has its own slot
                break
            up = os.path.dirname(d)
            d = "" if up == d else up
        out.add(root)
    return sorted(out)


def touches_deck_home(paths: list, cwd: str = "") -> bool:
    home = os.path.realpath(store.home()).replace("\\", "/").rstrip("/")
    for p in paths:
        q = p.replace("\\", "/")
        if q.startswith("~"):
            q = os.path.expanduser(q).replace("\\", "/")
        elif not os.path.isabs(q) and cwd:
            q = os.path.join(cwd, q).replace("\\", "/")
        if ".deck/" in q or q.endswith(".deck") or (os.path.isabs(q) and (os.path.realpath(q).replace("\\", "/") + "/").startswith(home + "/")):
            return True
    return False


def autorun_ok(cmd: str, sid: str = "") -> str:
    """The string name when Max's autorun switch is on and cmd is exactly `deck run NAME [K=V]...` of a string that
    is not confirm-only, has no destructive step and may run here. Else ""."""
    m = RUN_ONLY.fullmatch(cmd or "")
    if not m or not store.config().get("autorun"):
        return ""
    from deck.handoff import route
    if sid and route.value(sid, "autorun", "switch") == "ask":  # the route may only narrow Max's switch
        return ""
    spec = runner.all_strings().get(m.group(1))
    args = dict(x.split("=", 1) for x in m.group(2).split())
    if not spec or spec.get("confirm") or runner.dangers(spec, args):
        return ""
    if spec.get("where", "any") not in ("any", runner.here()):
        return ""
    return m.group(1)


def _held(sid: str) -> bool:
    return (core.state(max_age=60)["sessions"].get(sid) or {}).get("status") == "held"


def statusline(sid: str, data: dict | None = None) -> str:
    """One line for Claude Code's status bar (deck/handoff/fastlink.py formats it). Its input carries the account's real
    meter (rate_limits): handed to the live link with the same call."""
    from deck.handoff import fastlink
    rl = (data or {}).get("rate_limits")
    try:
        return fastlink.status_text(live.call("state", sid, wait_ms=150, **({"meter": rl} if rl else {}))["state"], sid)
    except (OSError, ValueError, KeyError):
        return "deck: live link off"


def model_guard(data: dict) -> str:
    """Before /model: a warm, big context re-sent to a new model costs a full cache write. Ask, and name the cheaper
    path: a fresh session on that model that starts from Deck's brief (deck swap)."""
    ctx, warm = int(data.get("context_tokens") or 0), bool(data.get("prompt_cache_warm"))
    from deck.handoff import route
    at = route.ruled(str(data.get("session_id") or ""), "switch_ask", "switch_ask_tokens", 60000)
    if ctx < int(at or 60000):
        return ""
    usd = data.get("estimated_cache_write_usd")
    to = str(data.get("requested_model") or data.get("to_model") or "")
    cost = f" (about ${float(usd):.2f})" if isinstance(usd, (int, float)) else ""
    return _out("PreModelSwitch", permissionDecision="ask", permissionDecisionReason=(
        f"Deck: this switch re-sends {ctx // 1000}k tokens to {to}{cost}"
        + (" and drops a warm cache" if warm else "") + ". Cheaper: start fresh on it from Deck's brief: "
        f"deck swap {str(data.get('session_id', ''))[:8]} --model {to}"))


def task_context(s: dict, task: dict | None, sid: str = "", n: int = 3, skills: str = "library_top3",
                 cwd: str = "") -> list:
    """The notes and library entries the task needs: only ones that match it, n of each at most (the task_context
    dial; the skills dial 'none' leaves the library out). Notes are ranked by how often sessions opened them
    (deck/remember/memory.py) and counted as shown, so later prompts do not repeat them."""
    if not task or n <= 0:
        return []
    query = " ".join([task["title"]] + [x["text"] for x in task.get("steps", []) if not x["done"]][:2])
    lines = [memory.line(s, k) + memory.trust_mark(s, k, cwd) for k in memory.offer(s, query, sid, n)]
    if skills != "none":
        lines += ["lib " + library.line(e) for e in library.find(query, top=n)]
    return (["for this task (deck get KEY | deck lib get NAME):"] + ["  " + x for x in lines]) if lines else []


def _join(data: dict) -> dict:
    core.change("session_join", sid=data.get("session_id", "unknown"), kind=runner.here(),
                cwd=data.get("cwd", ""), link=link())
    return core.state()


def _snap(sid: str, tp: str, cwd: str) -> None:
    """The card as of this Stop, in DECK_HOME/cards/SID.md: a swap, a retire or a crash always has a current one."""
    try:
        from deck.handoff import card
        d = store.path("cards")
        text = card.build(core.state(), sid, live.last_words(tp) if tp else "", cwd)
        if store.path("cards") != d:  # DECK_HOME changed while the card was built (a test ended and restored the
            return  # real one): writing now put a test's card in the real ~/.deck (tests/test_gauntlet_core.py)
        os.makedirs(d, exist_ok=True)
        store.write_text(os.path.join(d, f"{sid}.md"), text)  # whole: a reader mid-write once got an empty card
    except Exception as e:  # noqa: BLE001 a snapshot never breaks a hook
        errlog.note("card snapshot", e)


def _rent(sid: str, tp: str, cwd: str) -> None:
    try:
        from deck.see import rent
        b = rent.bill(tp, cwd=cwd)
        d = store.path("rent")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, f"{sid[:8]}.txt"), "w", encoding="utf-8") as f:
            f.write(rent.text(b) + "\n")
        live.hook_call("rent_top", sid, line=rent.top_line(b))
    except Exception as e:  # noqa: BLE001
        errlog.note("rent", e)


def _gate(sid: str, tp: str, cwd: str) -> None:
    from deck.handoff import closure
    did = closure.close(sid, tp, cwd, _snap)
    live.hook_call("closed", sid, filed=did["filed"], card=did["card"])


def _find_pid(sid: str, start: int) -> None:
    """Off the hook path (Windows lists processes slowly): remember which claude process this session is."""
    entry = os.environ.get("CLAUDE_CODE_ENTRYPOINT", "") if live.LOCAL is None else ""  # the session's own env

    def go():
        from deck.handoff import cycle
        pid, app = cycle.find(start, entry)
        if pid or app:
            live.hook_call("pid", sid, pid=pid, app=app)
    if live.LOCAL is None:  # a one-shot hook process: the live link walks it, so this hook returns at once
        live.hook_call("pid_from", sid, start=start, entry=entry)
        return
    threading.Thread(target=go, daemon=True).start()


def saved_card(s: dict, sid: str, cwd: str, last: str = "") -> str:
    """The card a session left at its last Stop (DECK_HOME/cards/SID.md), else one built now."""
    from deck.handoff import card
    if not last:
        try:
            with open(os.path.join(store.path("cards"), f"{sid}.md"), encoding="utf-8") as f:
                return f.read()
        except OSError:
            pass
    return card.build(s, sid, last, cwd, wait=live.LOCAL is None)  # a one-shot process has no cache


def card_delta(s: dict, sid: str, cwd: str) -> str:
    """Change-only card (on unless config card_delta is false): at each prompt, only the card lines this session has
    not been given yet. Nothing changed: nothing sent, 0 tokens. A compaction forgets what was seen (deck/sessions/live.py)."""
    from deck.handoff import card
    if not core.session_task(s, sid):
        return ""
    full = card.build(s, sid, "", cwd, wait=live.LOCAL is None)
    lines = full.splitlines()[:-1]  # the head names the task, so a task switch is said; not the confirmation line
    got = live.hook_call("seen", sid, lines=lines, full=len(full.encode()))
    new = (got.get("new") or []) + [f"no longer true: {x}" for x in got.get("gone") or []]
    return _out("UserPromptSubmit", additionalContext="DECK, changed since you last saw it:\n" + "\n".join(new)) if new else ""


NOTES = {  # a route value that asks something of the session: one short line, only when it differs from the default
    ("reply_len", "terse"): "Keep replies to a few lines.",
    ("reply_len", "full"): "Explain fully in replies.",
    ("ask_first", "yes"): "Before working, state your plan in 3 lines and wait for the user's go.",
    ("subagent_model", "none"): "Do not start subagents for this task.",
    ("subagent_model", "sonnet"): "Subagents for bulk reading: sonnet.",
    ("subagent_model", "opus"): "Subagents for bulk reading: opus.",
    ("check", "tests"): "When a step is done, run the tests before marking it done.",
    ("check", "task_string"): "When a step is done, run its string (deck next --go) before marking it done.",
    ("escalation", "ask_max"): "If a check fails twice, stop and ask the user.",
    ("escalation", "model_up"): "If a check fails twice, say so and suggest a stronger model (deck swap).",
}


def _route_prompt(sid: str, data: dict) -> str:
    """The task's first prompt routes it (deck/handoff/route.py): the dials that ask something of the session say so."""
    from deck.handoff import route
    have = route.opened(sid)
    if have and have.get("text"):
        return ""
    rt = live.hook_call("route_task", sid, text=str(data.get("prompt") or ""), cwd=data.get("cwd") or "").get("route") or {}
    lines = [NOTES[(d, v)] for d, v in rt.items() if (d, v) in NOTES]
    return ("Deck route: " + " ".join(lines)) if lines else ""


def _ctx_of(out: str) -> str:
    try:
        return json.loads(out)["hookSpecificOutput"]["additionalContext"] if out else ""
    except (ValueError, KeyError, TypeError):
        return out


def _archive_soon() -> None:
    """Inside the live link only: a one-shot hook process never pays for the sweep (deck/handoff/archive.py)."""
    if live.LOCAL is not None:
        from deck.handoff import archive
        archive.soon()


def _lvl(data: dict) -> str:
    e = data.get("effort")
    return str(e.get("level") or "") if isinstance(e, dict) else ""


def handle(event: str, data: dict) -> str:
    """Deck's own answer to a hook event, then the lace's braces (deck/lace/): Deck's refusals and blocks win.
    A harness tag in the answer (`</system-reminder>` from a note or a file) is escaped (deck/handoff/scrub.py, Block A15)."""
    from deck.handoff.scrub import tags
    return tags(_handle_laced(event, data))


def _handle_laced(event: str, data: dict) -> str:
    if event not in lace.EVENT_HANDLER or data.get("_laced") or not lace.any_on():
        return _handle(event, data)
    if event == "prompt":
        got = {}

        def answered() -> str:  # a prompt Deck answers itself never reaches the model: nothing may be handed over with it
            got.update(lace.run(event, data))
            return lace.merge(event, "", got) if got.get("block") else ""
        out = _handle(event, data, answered)
        return out if '"block"' in out else lace.merge(event, out, got)
    out = _handle(event, data)
    if (event == "pre-tool" and '"deny"' in out) or (event == "stop" and '"block"' in out):
        return out
    return lace.merge(event, out, lace.run(event, data))


def _handle(event: str, data: dict, answered=None) -> str:
    if event == "subagent-stop":  # a subagent's Stop: Deck itself has nothing to add; the lace judges it
        return ""
    sid = data.get("session_id", "")
    if event not in ("stop", "end") and not data.get("_rec") and recorder.on():  # deck replay (roadmap step 11)
        recorder.add(event, data)
    if event == "session-start":
        # also starts the live link when it is down, before the first HTTP hook
        born = live.hook_call("born", sid, source=str(data.get("source") or ""), cwd=data.get("cwd") or "")
        if data.get("source") in ("clear", "compact"):  # the context was emptied: the bank's pointers would lie
            bank.forget(sid)
            enforce_mod().forget(sid)  # and so would the word that it is too big
        # no core.sync() first: the join below is a shared-state write, which pulls the newest state and sends any
        # waiting changes itself. A sync before it cost a second GitHub round trip (2.5-5.5 s each on Max's PC,
        # 2026-12-09) under the state lock, and session-start ran past its 20 s limit 42 times in two days.
        s = _join(data)
        try:  # this machine's memory use goes to the shared state, so every machine ranks with it (step 7)
            memory.push_stats(core.change)
        except Exception as e:  # noqa: BLE001
            errlog.note("memstats", e)
        _archive_soon()  # a successor just joined: its predecessor may be done now
        task = core.session_task(s, sid)
        rt = {} if os.environ.get("DECK_TEACHER_CHILD") else live.hook_call(  # a teacher's own child is not routed
            "route_task", sid, text=(task or {}).get("title", ""), cwd=data.get("cwd") or "",
            source=str(data.get("source") or "")).get("route") or {}
        load = rt.get("startup_load", "brief")
        extra = task_context(s, task, sid, int(rt.get("task_context", 3)) * (2 if load == "full" else 1),
                             str(rt.get("skills", "library_top3")), data.get("cwd") or "") \
            if load in ("brief", "full") and not memory.machine_prompt("", "") else []  # a program's child: no notes
        pp = data.get("_ppid")
        start = (pp if isinstance(pp, int) and not isinstance(pp, bool) else 0) or (os.getppid() if live.LOCAL is None else 0)
        if start and runner.here() == "desktop":
            _find_pid(sid, start)
        if born.get("card_from"):  # a rebirth: the fresh context starts from the old session's card, nothing else
            extra = [saved_card(s, born["card_from"], data.get("cwd") or "")] + extra
            if "\nFILES (" in extra[0]:
                memory.prime(sid, "card")
            from deck.handoff import cardlearn
            t = core.session_task(s, sid)
            cardlearn.given(sid, (t or {}).get("project") or s.get("focus") or "", extra[0])
        from deck.run import packet, protocol
        head = protocol.session_text()  # first and word for word: the same bytes every start, so the cache holds
        if load == "zero" and not born.get("card_from"):  # the baseline: load nothing (but the orders in force)
            return _out("SessionStart", additionalContext=head) if head else ""
        if data.get("source") == "compact" and (task or core.active(s)):
            extra.append(packet.build(s, sid, "a compaction of this session")[0])  # what the summary may have lost
        brief = core.brief(s, sid)
        if load == "jit":  # just in time: the brief's first line; the rest on demand
            brief = brief.splitlines()[0] if brief else ""
        else:
            from deck.remember import graph
            gl = graph.brief_line(data.get("cwd") or "")
            if gl:
                extra.append(gl)
            from deck.work import crossbred
            cl = crossbred.brief_line(s)
            if cl:
                extra.append(cl)
        return _out("SessionStart", additionalContext=(head + "\n" if head else "") + "\n".join([brief] + extra))
    if event == "model-pre":
        return model_guard(data)
    if event == "model-post":
        live.hook_call("model", sid, model=str(data.get("to_model") or ""))
        return ""
    if event == "statusline":
        return statusline(sid, data)
    if event == "post-fail":  # PostToolUseFailure: the tool ended, with an error
        _heavy_done(sid)
        live.hook_call("after", sid)
        return ""
    if event == "post-tool":
        inp = data.get("tool_input") or {}
        if data.get("tool_name") in ("Bash", "PowerShell"):
            _heavy_done(sid)
        if data.get("tool_name") in ("Agent", "Task"):
            try:
                from deck.handoff import agentcache
                agentcache.after(str(data.get("tool_name")), inp, data.get("tool_response"), data.get("cwd") or "")
            except Exception as e:  # noqa: BLE001
                errlog.note("agentcache", e)
        if not data.get("_ws"):
            workset.record(sid, str(data.get("tool_name") or ""), inp, data.get("cwd") or "",
                           workset.size_of(data.get("tool_response")))
            from deck.remember import published  # an artifact or Claude Doc made: kept with its link (deck/remember/published.py)
            published.record(sid, str(data.get("tool_name") or ""), inp, data.get("tool_response"))
        skill = str(inp.get("skill") or "") if data.get("tool_name") == "Skill" and isinstance(inp, dict) else ""
        if not skill and isinstance(inp, dict) and data.get("tool_name") in ("Read", "Bash", "PowerShell"):
            m = (SKILL_READ.search(str(inp.get("file_path") or "")) if data.get("tool_name") == "Read"
                 else SKILL_RUN.search(str(inp.get("command") or "")))  # a skill read or run by path
            skill = m.group(1) if m else ""
        skill = skill.split(":")[-1].lower()  # plugin:name and a path to name are one skill
        banked = (None, 0) if data.get("_banked") else bank.repeat(
            str(data.get("tool_name") or ""), inp, data.get("tool_response"), sid, data.get("cwd") or "",
            str(data.get("agent_id") or ""), str(data.get("tool_use_id") or ""))
        tr = data.get("_trimmed")
        tr = tr if isinstance(tr, (list, tuple)) and len(tr) == 2 else None  # set by hookrun.py, never trusted raw
        new, saved = tr or ((banked[0], 0) if banked[0] is not None else
                                              trim.shrink(str(data.get("tool_name") or ""), data.get("tool_response"), sid, inp))
        said = live.hook_call("after", sid, effort=_lvl(data), skill=skill, trimmed=saved,
                              file=workset.path_of(str(data.get("tool_name") or ""), inp),
                              card_ask=int(workset.card_ask(str(data.get("tool_name") or ""), inp))).get("say")
        kw = {"updatedToolOutput": new} if new is not None else {}
        if said:
            kw["additionalContext"] = "DECK instructs you now:\n" + "\n".join("- " + x for x in said)
        if data.get("_ws"):
            co = data.get("_coedit")
        elif data.get("tool_name") in ("Bash", "PowerShell"):
            from deck.handoff import receipts
            co = "\n".join(x for x in (workset.commit_warning(sid, str(inp.get("command") or "")),
                                        receipts.warn_now(str(data.get("tool_name")), inp, data.get("tool_response"))) if x)
        else:
            co = ""
        if co:
            kw["additionalContext"] = (kw.get("additionalContext", "") + "\n" + co).strip()
        try:
            froze = freeze.after(sid, str(data.get("tool_name") or ""), inp, data.get("cwd") or "")
        except Exception as e:  # noqa: BLE001 no network: the cut output still reaches Claude
            errlog.note("freeze", e)
            froze = ""
        if froze:
            kw["additionalContext"] = (kw.get("additionalContext", "") + "\n" + froze).strip()
        return _out("PostToolUse", **kw) if kw else ""
    if event == "stop":
        tp = data.get("transcript_path") or ""
        ctx = data["_ctx"] if isinstance(data.get("_ctx"), list) else (live.contexts(tp) if tp else [])
        last = data["_last"] if isinstance(data.get("_last"), str) else live.last_words(tp)
        if recorder.on():
            recorder.add(event, data, {"_ctx": ctx[-50:], "_last": last})
        from deck.handoff import route
        at = float(route.value(sid, "rebirth_at", 1.15) or 1.15)
        big = live.bloated(ctx, at=at) or (route.value(sid, "start") == "fresh" and bool(ctx) and ctx[-1] > 40000
                                           and ((route.opened(sid) or {}).get("ctx") or {}).get("source") == "resume")
        # work still running (a workflow under ultracode, a subagent, a background shell): Claude Code says the session
        # is paused waiting on it, not done (code.claude.com/docs/en/hooks, Stop input background_tasks)
        busy = [x for x in (data.get("background_tasks") or []) if isinstance(x, dict)]
        big = big and not busy  # no rebirth while its own background work runs: that work would not continue
        reborns = store.config().get("auto_cycle", True) and runner.here() == "desktop"
        got = live.hook_call("stop", sid, ctx=ctx[-1] if ctx else 0, bloated=big, paused=len(busy),
                             last=last, again=bool(data.get("stop_hook_active")), effort=_lvl(data),
                             no_gate=live.LOCAL is None, tp=tp,  # a one-shot hook process never runs the gate inline
                             ask=bool(reborns and store.config().get("handoff_ask", True)))
        if got.get("ping"):  # the keep-alive's own turn: the card stays the session's
            return ""
        if got.get("close"):  # the freshness gate: file the open items, write the card, then the slot passes
            threading.Thread(target=_gate, args=(sid, tp, data.get("cwd") or ""), daemon=True).start()
        elif live.LOCAL is not None:  # in the live link: keep this session's card current, off the hook's path
            threading.Thread(target=_snap, args=(sid, tp, data.get("cwd") or ""), daemon=True).start()
        if got.get("block"):
            return json.dumps({"decision": "block", "reason": "DECK instructs you, before you stop:\n"
                               + "\n".join("- " + x for x in got["block"])})
        if got.get("handoff"):  # a rebirth is due: the session writes its own handoff first (deck/handoff/cycle.py)
            from deck.handoff import cycle
            return json.dumps({"decision": "block", "reason": cycle.HANDOFF_ASK})
        if big and (not reborns or (not got and enforce_mod().link_down())):  # Deck cannot open the next session here (cloud, auto_cycle
            from deck.handoff import enforce  # off, or the live link down): the rule is enforced by handoff and held prompts
            said = str(data.get("last_assistant_message") or "") or (live.last_words(tp, 4000) if tp else "")
            held = enforce.stop(sid, ctx[-1] if ctx else 0, big, said, data.get("cwd") or "")
            if held:
                return held
        elif not big and ctx and not busy:
            from deck.handoff import enforce
            enforce.stop(sid, ctx[-1], False, "", data.get("cwd") or "")
        if not data.get("stop_hook_active"):  # the protocol's number check, once per answer (deck/run/protocol.py)
            from deck.run import protocol
            said = str(data.get("last_assistant_message") or "") or (live.last_words(tp, 20000) if tp else "")
            why = protocol.audit(said, tp)
            if not why and store.config().get("claim_check", True) is not False:
                from deck.handoff import receipts  # "tests pass" needs a test run after the last edit (deck/handoff/receipts.py)
                why = receipts.check(said, tp)
            if why:
                return json.dumps({"decision": "block", "reason": why})
        cyc = got.get("cycle")
        if cyc and tp and live.LOCAL is not None:  # why it bloated, by source: off the hook's path, for deck rent SID
            threading.Thread(target=_rent, args=(sid, tp, data.get("cwd") or ""), daemon=True).start()
            got["tell_max"] = got.get("tell_max", "") + f" (what the rent was: deck rent {sid[:8]})"
        if cyc and reborns:
            from deck.handoff import cycle
            said = str(data.get("last_assistant_message") or "") or (live.last_words(tp, 4000) if tp else "")
            cycle.later(sid, data.get("cwd") or "", cyc.get("model", ""), cyc.get("effort", ""), cyc.get("pid", 0),
                        live.last_words(tp) if tp else "", handoff=cycle.handoff_of(said) if cyc.get("asked") else "",
                        app=bool(cyc.get("app")))
            return json.dumps({"systemMessage": got["tell_max"]})
        if cyc:  # no window to open here (cloud): the next /clear or compaction starts from the card
            return ""
        return json.dumps({"systemMessage": got["tell_max"]}) if got.get("tell_max") else ""
    if event == "end":
        _heavy_done(sid, ended=True)
        live.hook_call("route_close", sid, transcript=data.get("transcript_path") or "")  # the task's ledger row
        last = data["_last"] if isinstance(data.get("_last"), str) else live.last_words(data.get("transcript_path") or "")
        if recorder.on():
            recorder.add(event, data, {"_last": last})
        got = live.hook_call("end", sid, last=last, reason=str(data.get("reason") or ""), cwd=data.get("cwd") or "")
        auto_handoff(sid, float(got.get("wrote") or 0), last)
        if got.get("wrote"):  # a session that did deep work leaves a state packet when the state moved
            from deck.run import packet
            packet.checkpoint(sid, f"session {sid[:8]} ended")
        try:  # which card sections this session used: the next card's layout learns from it (step 9)
            from deck.handoff import cardlearn
            cardlearn.score(sid, core.state())
        except Exception as e:  # noqa: BLE001
            errlog.note("card learning", e)
        _archive_soon()
        from deck.run import triggers
        triggers.fire("session_exit", {"sid": sid, "reason": str(data.get("reason") or ""), "cwd": data.get("cwd") or ""})
        return ""
    if event == "notify":  # Claude Code's Notification hook: a permission prompt, or Claude waits for Max (deck/fix/notify.py)
        from deck.fix import notify
        notify.send("Deck: Claude needs you", f"{sid[:8] or 'a session'}: {str(data.get('message') or 'waiting')[:160]}")
        return ""
    if event == "compact":  # PreCompact: stdout is the summary's instructions; the card's facts must survive it
        from deck.run import packet
        bank.forget(sid)
        packet.checkpoint(sid, f"session {sid[:8]} compacting")
        s = core.state(max_age=60)
        from deck.handoff import route
        keep = (_ctx_of(card_delta(s, sid, data.get("cwd") or "")) if route.value(sid, "compact_keep") == "delta"
                else "") or saved_card(s, sid, data.get("cwd") or "", live.last_words(data.get("transcript_path") or ""))
        return "Deck: carry these lines into the summary word for word; they are this session's task state:\n" + keep
    if event == "pre-tool":
        tool, inp = data.get("tool_name", ""), data.get("tool_input", {}) or {}
        cmd = inp.get("command", "") if tool in ("Bash", "PowerShell") else ""
        why = _check("freeze", freeze.gate, sid, tool, inp, data.get("cwd") or "")  # main stays still while conflicts are resolved
        if why:
            return _deny(why)
        if tool in ("Agent", "Task"):
            try:  # a subagent asking what an earlier one answered on the same code (deck/handoff/agentcache.py)
                from deck.handoff import agentcache
                why = agentcache.before(tool, inp, data.get("cwd") or "")
            except Exception as e:  # noqa: BLE001 the call goes ahead
                errlog.note("agentcache", e)
                why = ""
            if why:
                return _deny(why)
        from deck.fix import askfirst  # secrets files and Claude Code's own settings: Max says yes first
        asked = _check("askfirst", askfirst.answer, tool, inp)
        if asked:
            return asked
        paths = [p for p in _check("writes", writes, tool, inp, data.get("cwd") or "") or [] if p]
        if paths and runner.is_agent() and touches_deck_home(paths, data.get("cwd") or os.getcwd()):
            return _deny("deck: Deck's own files (DECK_HOME) are the user's; change them with deck commands.")
        if paths and runner.is_agent() and store.config().get("protect"):
            from deck.work import guard
            g = guard.protected(paths, data.get("cwd") or os.getcwd())
            if g:
                return _deny(f"deck: {g} is protected (the user's tripwire: deck protect). No session writes it.")
        if runner.is_agent() and "live_token" in json.dumps(inp):
            return _deny("deck: the live link's token is the user's; use deck commands.")
        if tool in LEAN_DENY:
            from deck.handoff import route
            if route.value(sid, "tool_set", "normal") == "lean":
                return _deny(f"deck: this task's tool set is lean; {tool} is off. Work from the card and the files.")
        name = autorun_ok(cmd, sid) if cmd and not re.search(r"--yes", cmd) else ""
        if name and _held(sid):
            name = ""
        if name:
            why = _heavy(sid, tool, inp)
            if why:
                return _deny(why)
            if live.LOCAL is not None:
                live.hook_call("beat", sid)  # an autorun string may run long: it is a running tool
            return _out("PreToolUse", permissionDecision="allow",
                        permissionDecisionReason=f"deck autorun (the user's switch): string {name}")
    if event == "prompt" and str(data.get("prompt") or "").strip() == keepalive.PING:
        live.hook_call("prompt", sid, ping=True)
        return ""  # the keep-alive's ping: no card, no word
    if event == "prompt":  # a session past its rebirth point (deck/handoff/enforce.py): the prompt is held once
        from deck.handoff import enforce
        held = enforce.prompt(sid, str(data.get("prompt") or ""))
        if held:
            return held
        held = answered() if answered else ""
        if held:
            return held
    told = live.hook_call("prompt", sid, effort=_lvl(data)).get("tell_max", "") if event == "prompt" else ""
    note = _route_prompt(sid, data) if event == "prompt" else ""  # the task's first prompt routes it (deck/handoff/route.py)
    try:
        out = _rest(event, data, sid)
    except Exception:  # noqa: BLE001 the warning still reaches Max
        if not told:
            raise
        out = ""
    if note:  # the route's one line joins whatever the prompt hook says
        out = _out("UserPromptSubmit", additionalContext="\n".join(x for x in (note, _ctx_of(out)) if x))
    if event == "pre-tool" and store.config().get("fence") and '"deny"' not in out:
        try:  # Chesterton's fence (Max's switch): why the lines being removed are there; never a refusal
            from deck.handoff import fence
            why = fence.note(core.state(max_age=60), sid, data.get("tool_name", ""), data.get("tool_input") or {},
                             data.get("cwd") or "")
        except Exception as e:  # noqa: BLE001 bookkeeping never breaks a hook
            errlog.note("fence", e)
            why = ""
        if why:
            got = json.loads(out)["hookSpecificOutput"] if out else {"hookEventName": "PreToolUse"}
            got["additionalContext"] = "\n".join(x for x in (got.get("additionalContext", ""), why) if x)
            out = json.dumps({"hookSpecificOutput": got})
    if event == "pre-tool" and '"deny"' not in out:  # last, so a call refused above never holds the lock
        why = _heavy(sid, data.get("tool_name", ""), data.get("tool_input") or {})
        if why:
            out = _deny(why)
    if told:  # shown to Max only, before the turn bills; the model is not told
        return json.dumps({**(json.loads(out) if out else {}), "systemMessage": told})
    return out


def _check(name: str, ask, *of) -> str:
    """What one check of a call says; one that breaks is noted, and those after it are still asked."""
    try:
        return ask(*of)
    except Exception as e:  # noqa: BLE001
        errlog.note(name, e)
        return ""


def _heavy(sid: str, tool: str, inp: dict) -> str:
    """One heavy job at a time on this PC (deck/run/heavy.py): '' to go ahead, else why not."""
    try:
        from deck.run import heavy
        return heavy.claim(sid, tool, inp if isinstance(inp, dict) else {})
    except Exception as e:  # noqa: BLE001 the guard never breaks a hook
        errlog.note("heavy", e)
        return ""


def _heavy_done(sid: str, ended: bool = False) -> None:
    try:
        from deck.run import heavy
        (heavy.ended if ended else heavy.done)(sid)
    except Exception as e:  # noqa: BLE001
        errlog.note("heavy", e)


def enforce_mod():
    from deck.handoff import enforce
    return enforce


def _rest(event: str, data: dict, sid: str) -> str:
    tool, inp = data.get("tool_name", ""), data.get("tool_input", {}) or {}
    s = core.state(max_age=60)
    if not s["focus"] and not core.active(s) and (s["sessions"].get(sid) or {}).get("status") != "held":
        # nothing tracked yet: only the slot (and memory recall) apply; a hold stands without a task too
        if event == "prompt":
            recalled = memory.recall_context(s, str(data.get("prompt") or ""), sid, data.get("cwd") or "")
            return _out("UserPromptSubmit", additionalContext=recalled) if recalled else ""
        return _slot(sid, tool, inp, data.get("cwd") or "") if event == "pre-tool" else ""
    if sid and (sid not in s["sessions"] or (event == "prompt" and s["sessions"][sid].get("status") == "archived")):
        s = _join(data)  # Max typed in an archived session (an old app window after a rebirth): it is back
    se = s["sessions"].get(sid, {})
    held = se.get("status") == "held"
    if event == "prompt":
        if held:
            return _out("UserPromptSubmit", additionalContext=(
                f"DECK: this session is ON HOLD ({se.get('reason')}). Do no work on the task. Say so in one line. "
                f"The user wakes it with: deck wake {sid[:8]}  (or deck start {se.get('task') or 'ID'})"))
        from deck.handoff import route
        on = route.ruled(sid, "card_delta", "card_delta", "on") in ("on", True)
        quiet = runner.sterile(sid)  # sterile cockpit: a push or release runs, so no recall and no card delta
        delta = card_delta(s, sid, data.get("cwd") or "") if on and not quiet else ""
        recalled = "" if quiet else memory.recall_context(s, str(data.get("prompt") or ""), sid, data.get("cwd") or "")
        if (s.get("mail") or {}).get(sid):  # deck tell that came through the shared state (no live link here)
            said = core.change("mail_take", sid=sid)
            recalled = "\n".join(said + ([recalled] if recalled else []))
        if not recalled:
            return delta
        if delta:
            recalled = json.loads(delta)["hookSpecificOutput"]["additionalContext"] + "\n" + recalled
        return _out("UserPromptSubmit", additionalContext=recalled)
    if event == "pre-tool":
        tool, inp = data.get("tool_name", ""), data.get("tool_input", {}) or {}
        cmd = inp.get("command", "") if tool in ("Bash", "PowerShell") else ""
        if cmd and DECK_CMD.match(cmd) and re.search(r"\brun\b.*--yes", cmd) and runner.is_agent():
            return _deny("deck: --yes is the user's button only. Run without it; a confirm string is queued for the user.")
        if held:
            if cmd and DECK_CMD.match(cmd) and not re.search(r"[;&|`$<>(){}\n]", cmd):
                return ""
            return _deny(f"deck: session on hold ({se.get('reason')}). Only deck commands run. The user: deck wake {sid[:8]}")
        from deck.handoff import route
        if store.config().get("pace_car"):  # pace car: during an incident every session slows to one call per N s
            from deck.work import crossbred
            crossbred.pace(sid)
        if tool in EDIT_TOOLS:
            task = next((t for t in s["tasks"] if t["id"] == se.get("task")), None)
            fp = inp.get("file_path") or inp.get("notebook_path") or ""
            if se.get("role") and fp and core.role_out(se, fp, data.get("cwd", "")):  # brigade: the role's paths
                return _deny(core.role_out(se, fp, data.get("cwd", "")))
            if task and fp and not core.in_scope(task, fp, data.get("cwd", "")):
                limit = route.ruled(sid, "drift_limit", "drift_limit", 2, most=2)
                res = core.change("session_drift", sid=sid, where=fp, limit=limit)
                if res == "held":
                    return _deny(f"deck: off track; {fp} is outside {task['id']} ({', '.join(task['paths'])}). "
                                 f"Session is now ON HOLD until the user wakes it.")
                return _deny(f"deck: {fp} is outside {task['id']} ({', '.join(task['paths'])}). "
                             f"Stay on the task ({res}); at {limit} this session is held.")
        return _slot(sid, tool, inp, data.get("cwd") or "")
    return ""


def auto_handoff(sid: str, wrote: float, last: str) -> str:
    """A session that did deep work and ends without a handoff leaves one anyway: its last words, marked auto.
    The next session's brief then starts from where this one stopped, not from an older handoff."""
    if not sid or not wrote or not last.strip():
        return ""
    try:
        s = core.state()
        task = core.session_task(s, sid)
        since = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(wrote))
        text = "(auto: the session ended without a handoff; its last words) " + " ".join(last.split())[-400:]
        if not task or task["status"] == "done":  # no task: the repo's handoff note, if none came since the work
            from deck.lace import common as _lc
            cwd = (s["sessions"].get(sid) or {}).get("cwd") or os.getcwd()
            key = "handoff-" + (os.path.basename(_lc.root(cwd) or cwd) or "here")
            if (s["notes"].get(key) or {}).get("t", "") >= since:
                return ""
            return core.change("note_set", key=key, text=text, tags=["handoff"], who=f"auto {sid[:8]}")
        if (task.get("handoff") or {}).get("t", "") >= since:
            return ""
        return core.change("handoff", tid=task["id"], who=f"auto {sid[:8]}", text=text)
    except Exception as e:  # noqa: BLE001 bookkeeping never breaks a hook
        errlog.note("auto handoff", e)
        return ""


def _slot(sid: str, tool: str, inp: dict, cwd: str = "") -> str:
    """Deep work needs the slot (deck/sessions/live.py), and across machines the newest git claim (deck/sessions/claims.py, config
    lock_remote). Shallow work and a live link that is down pass. Inside the live link every tool is a heartbeat."""
    if not deep_work(tool, inp):
        if live.LOCAL is not None:  # free here: the hook is already in the live link's process
            live.hook_call("beat", sid)
        return ""
    remote = store.config().get("lock_remote")
    if remote and cwd:  # the reading lives in the live link, so a one-shot hook process sees it too
        why = live.hook_call("fence", sid, cwd=cwd, remote=str(remote)).get("deny")
        if why:
            return _deny(why)
    paths = deep_work(tool, inp)
    lanes = lane_of(paths, cwd)
    scope = str(store.config().get("slot_scope") or "slot")  # "commit": edits claim files, git moves the slot
    got = live.hook_call("write", sid, paths=paths, lanes=lanes, scope=scope)
    # Park, not refuse (DECK_PARK seconds, 0 = off): a write queued for the slot waits here, in the hook, instead of
    # costing the model a refused call and a retry. Only a slot queue parks; a held or retired session is refused.
    end = time.time() + live.knob("DECK_PARK", live.PARK)
    while got.get("deny") and "You are queued" in got["deny"] and time.time() < end:
        time.sleep(1.0)
        got = live.hook_call("write", sid, paths=paths, lanes=lanes, scope=scope)
    return _deny(got["deny"]) if got.get("deny") else ""


def _deny(reason: str) -> str:
    try:  # a near miss: every refusal is counted (deck nearmiss); bookkeeping never blocks the hook
        with open(store.path("nearmiss.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"t": store.now(), "why": reason[:240]}) + "\n")
    except OSError:
        pass
    return _out("PreToolUse", permissionDecision="deny", permissionDecisionReason=reason)


TEXT_FIELDS = ("session_id", "cwd", "tool_name", "transcript_path", "agent_id", "prompt", "last_assistant_message")


def clean(data) -> dict:
    """The event as Claude Code sends it: an object whose text fields are text. Anything else is made so, never
    trusted: a hook fed garbage does nothing rather than crash."""
    if not isinstance(data, dict):
        return {}
    data = json.loads(json.dumps(data, ensure_ascii=False).encode("utf-8", "replace"))
    for k in TEXT_FIELDS:
        if k in data and not isinstance(data[k], str):
            data[k] = "" if data[k] is None else str(data[k])
        if isinstance(data.get(k), str):  # no file or socket takes a NUL or a lone surrogate (found by tests/test_robust)
            v = data[k].replace("\x00", "")
            data[k] = v.encode("utf-8", "replace").decode("utf-8")
    if "tool_input" in data and not isinstance(data["tool_input"], dict):
        data["tool_input"] = {}
    if data.get("session_id") and not SID_OK.fullmatch(data["session_id"]):  # it names files: DECK_HOME/cards/SID.md
        data["session_id"] = re.sub(r"[^\w-]", "_", data["session_id"])[:128]
    return data


SID_OK = re.compile(r"[\w-]{1,128}")


def main(event: str) -> int:
    try:
        data = clean(json.load(sys.stdin))
    except ValueError:
        data = {}
    try:
        out = handle(event, data)
    except Exception as e:  # a broken Deck must never block Max's work
        errlog.note(f"hook {event}", e)
        return 0
    if out:
        from deck import effects  # what this answer adds to or cuts from the context, counted (deck/effects.py)
        effects.note(event, data, out)
        print(out)
    return 0


# ---------------- install / uninstall ----------------

EVENTS = {"SessionStart": "session-start", "UserPromptSubmit": "prompt", "PreToolUse": "pre-tool",
          "PostToolUse": "post-tool", "PostToolUseFailure": "post-fail", "Stop": "stop", "SessionEnd": "end",
          "PreModelSwitch": "model-pre", "PostModelSwitch": "model-post", "PreCompact": "compact",
          "Notification": "notify", "SubagentStop": "subagent-stop"}
OURS = re.compile(r"hookrun\.py|deckfast|/hook/(?:" + "|".join(["pre-tool", "post-tool", "post-fail", "stop", "prompt", "end",
                                                          "model-pre", "model-post", "compact", "notify",
                                                          "subagent-stop"]) + r")\b")


def hook_entry(ev: str, arg: str, mode: str) -> dict:
    """http (default): Claude Code POSTs the event to the live link, ~1 ms, no process. SessionStart can only be a
    command; it also starts the live link. command: one Python process per event (older Claude Code)."""
    if mode == "http" and ev not in ("SessionStart", "PreCompact", "SubagentStop"):  # plain text, the link's start, or
        # the lace alone on the fast path (SubagentStop: deck/hookrun.py)
        return {"type": "http", "url": f"{live.url()}/hook/{arg}", "timeout": hook_timeout(arg, 5),
                "headers": {"X-Deck-Token": "$DECK_LIVE_TOKEN"}, "allowedEnvVars": ["DECK_LIVE_TOKEN"]}
    return {"type": "command", "command": fast_command(arg), "timeout": hook_timeout(arg, 30)}


def hook_timeout(arg: str, base: int) -> int:
    """Hook timeout: a pre-tool hook may park a write for the slot (DECK_PARK), so it gets that long and more."""
    return base + live.knob("DECK_PARK", live.PARK) if arg == "pre-tool" else base


def fast_command(event: str) -> str:
    """SessionStart and the status line: the C++ client when built (deck fast build), else the Python hook."""
    from deck import fast
    return fast.command(event, hook_command(event)) if fast.built() else hook_command(event)


def hook_command(event: str) -> str:
    py = "python" if os.name == "nt" else (shutil.which("python3") and "python3" or "python")
    script = os.path.join(runner.PKG, "hookrun.py").replace("\\", "/")
    return f'{py} -S "{script}" {event}'  # no -B: Python keeps its compiled cache, so a hook skips recompiling Deck


def mcp_entry() -> dict:
    py = "python" if os.name == "nt" else (shutil.which("python3") and "python3" or "python")
    return {"command": py, "args": ["-B", os.path.join(runner.PKG, "mcprun.py").replace("\\", "/")]}


def _own_json(p: str) -> dict:
    """A settings file of the project that is about to be changed: one that cannot be read is left as it is."""
    try:
        cfg = json.loads(pathlib.Path(p).read_text(encoding="utf-8-sig"))
    except ValueError:
        cfg = None
    if not isinstance(cfg, dict):
        raise ValueError(f"{p} is not valid JSON; fix it first")
    try:
        return _whole(cfg)
    except TypeError as e:
        raise ValueError(f"{p}: {e}; fix it first") from None


def _whole(cfg: dict) -> dict:
    """Without the parts that are null, which say nothing. A part of another kind than Claude Code reads is a TypeError."""
    kinds = {"hooks": dict, "env": dict, "permissions": dict, "mcpServers": dict, "enabledMcpjsonServers": list}
    for at, names in ((cfg, kinds), (cfg.get("permissions"), {"deny": list}), (cfg.get("hooks"), None)):
        for k in list(at) if isinstance(at, dict) else ():
            kind = list if names is None else names.get(k)
            if kind and at[k] is None:
                del at[k]
            elif kind and not isinstance(at[k], kind):
                raise TypeError(f"{k} is not {'a list' if kind is list else 'an object'}")
    return cfg


def write_own(p: str, cfg: dict) -> None:
    """A file of the project as people write it, which they may have committed: keys in their order, letters as they are."""
    store.write_text(p, json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")


def _install_mcp(folder: str) -> str:
    p = os.path.join(os.path.expanduser(folder), ".mcp.json")
    had = os.path.isfile(p)
    cfg = _own_json(p) if had else {}
    cfg.setdefault("mcpServers", {})["deck"] = mcp_entry()
    write_own(p, cfg)
    if not had:
        open(p + ".deck-created", "w").close()
    return p


def _uninstall_mcp(folder: str) -> str:
    from deck.interfaces import boot
    p, out = os.path.join(os.path.expanduser(folder), ".mcp.json"), ""
    if os.path.isfile(p):
        cfg = _own_json(p)
        servers = cfg.get("mcpServers", {})
        if servers.get("deck") and not boot.ours(servers["deck"]):
            out = f"; deck taken out of {p}"
            del servers["deck"]
            if boot.booted(folder):  # `deck boot` had put its own there, for every clone: install took its place
                servers["deck"] = boot.server()
        if os.path.isfile(p + ".deck-created") and cfg in ({}, {"mcpServers": {}}):  # deck made it, and nobody added a server
            os.remove(p)
            out = f"; removed {p}"
        elif out:
            write_own(p, cfg)
    with contextlib.suppress(FileNotFoundError):
        os.remove(p + ".deck-created")
    return out


def user_dir() -> str:
    """Claude Code's user folder: its settings apply to every session in every folder."""
    return os.path.expanduser(os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude")


def user_mcp_file() -> str:
    d = os.environ.get("CLAUDE_CONFIG_DIR")
    return os.path.join(os.path.expanduser(d), ".claude.json") if d else os.path.expanduser("~/.claude.json")


def everywhere_on() -> bool:
    cfg = store._read_json(os.path.join(user_dir(), "settings.json"), {}) or {}
    return bool(OURS.search(json.dumps(cfg.get("hooks", {}))))


def passing(p: str) -> bool:
    """A file outside the work: in a temp folder, or Claude Code's own notes and plans."""
    import tempfile
    p = p.replace("\\", "/").lower()
    return p.startswith(tuple(x.lower() for x in SCRATCH)) or any(
        p.startswith(d.replace("\\", "/").lower().rstrip("/") + "/") for d in (tempfile.gettempdir(), user_dir()))


def not_ours(groups: list, ours=OURS.search) -> list:
    """An event's hooks without Deck's: another program may have put its own in the same group."""
    out = []
    for g in groups:
        if ours(json.dumps(g)):
            g = {**g, "hooks": [h for h in g.get("hooks", []) if not ours(json.dumps(h))]} if isinstance(g, dict) else {}
            if not g.get("hooks"):
                continue
        out.append(g)
    return out


def _merge_hooks(cfg: dict, mode: str = "http") -> None:
    hooks = cfg.setdefault("hooks", {})
    for ev, arg in EVENTS.items():
        lst = not_ours(hooks.get(ev, []))
        lst.append({"hooks": [hook_entry(ev, arg, mode)]})
        hooks[ev] = lst
    if mode == "http":  # an http hook cannot restart a dead link; one cheap command hook per prompt does
        hooks["UserPromptSubmit"].append({"hooks": [{"type": "command", "command": hook_command("keep"), "timeout": 10}]})  # the header reads it; same secret as DECK_HOME/live_token, readable by the same user
        cfg.setdefault("env", {})["DECK_LIVE_TOKEN"] = live.make_token()


def _strip_hooks(cfg: dict) -> None:
    for ev in list(cfg.get("hooks", {})):
        cfg["hooks"][ev] = not_ours(cfg["hooks"][ev])
        if not cfg["hooks"][ev]:
            del cfg["hooks"][ev]
    if "DECK_LIVE_TOKEN" in cfg.get("env", {}):
        del cfg["env"]["DECK_LIVE_TOKEN"]
        if not cfg["env"]:
            del cfg["env"]


def _drop_stale_tmp(*targets: str) -> None:
    """Temp files a killed or refused write left next to Claude's settings (settings.json.PID.TID.tmp)."""
    import glob
    import time
    for t in targets:
        for x in glob.glob(glob.escape(t) + ".*.tmp"):
            try:
                if time.time() - os.path.getmtime(x) > 60:
                    os.remove(x)
            except OSError:
                pass


def install_everywhere(mode: str = "http") -> str:
    """Hooks in the user settings and the MCP server at user scope: every new session, in any folder, has Deck."""
    os.makedirs(user_dir(), exist_ok=True)
    p = os.path.join(user_dir(), "settings.json")
    _drop_stale_tmp(p, user_mcp_file())
    cfg = store._read_json(p, None)
    if cfg is None and os.path.isfile(p):
        return f"refused: {p} is not valid JSON; fix it first"
    cfg = cfg or {}
    if os.path.isfile(p) and not os.path.isfile(p + ".deck-backup"):
        shutil.copyfile(p, p + ".deck-backup")
    sk = _install_skill(user_dir(), with_hooks=runner.here() == "cloud")
    _merge_hooks(cfg, mode)
    _take_statusline(cfg)
    store._write_json(p, cfg)
    m, bad = _add_user_mcp()
    if bad:
        return f"hooks in {p}; MCP not added: {bad}"
    from deck.interfaces import connect
    apps = [x for x in connect.connect_found() if ": connected" in x]
    return (f"deck is on in every new Claude session: hooks in {p}, MCP server deck in {m}, skill in {sk}. "
            "The live link starts by itself at the first hook (or open the Deck window). No protocol is in force; "
            "deck protocol use SPARK puts one at every session start."
            + (f" Also connected: {'; '.join(apps)}." if apps else ""))


PREV_LINE = "statusline_prev.json"


def _take_statusline(cfg: dict) -> None:
    """Deck draws the status line: it is the only hook that receives the account's real meter (rate_limits). A
    status line the user already had is kept: saved to DECK_HOME and run by Deck's, its text shown first (hookrun
    _prior_line). That chained line takes the Python hook, which runs commands; without one, the fast client."""
    cur = cfg.get("statusLine")
    if cur and not re.search(r"hookrun\.py|deckfast", json.dumps(cur)):
        if isinstance(cur, dict) and cur.get("command"):
            store._write_json(store.path(PREV_LINE), cur)
    prev = store._read_json(store.path(PREV_LINE), None)
    chained = isinstance(prev, dict) and bool(prev.get("command"))
    cfg["statusLine"] = {**({k: v for k, v in prev.items() if k == "padding"} if chained else {}),
                         "type": "command", "command": hook_command("statusline") if chained
                         else fast_command("statusline")}


def _add_user_mcp() -> tuple[str, str]:
    """The deck MCP server at user scope (every session has deck_* tools). Returns (file, problem or "")."""
    m = user_mcp_file()
    mc = store._read_json(m, None)
    if mc is None and os.path.isfile(m):
        return m, f"{m} is not valid JSON"
    mc = mc or {}
    if os.path.isfile(m) and not os.path.isfile(m + ".deck-backup"):
        shutil.copyfile(m, m + ".deck-backup")
    mc.setdefault("mcpServers", {})["deck"] = {"type": "stdio", **mcp_entry()}
    store._write_json(m, mc)
    return m, ""


def install_tools() -> str:
    """Deck as a tool, not a rule (Max, 2026-12-17): the MCP server at user scope and nothing else. No hook joins,
    briefs, holds or stops a session, no status line, no skill telling it to work through Deck; a session calls a
    deck_* tool only when its task needs one. Takes out what `deck install --everywhere` added."""
    os.makedirs(user_dir(), exist_ok=True)
    p = os.path.join(user_dir(), "settings.json")
    bad = _strip_user_settings(p)
    if bad:
        return bad
    m, bad = _add_user_mcp()
    if bad:
        return f"MCP not added: {bad}"
    return (f"deck is a tool in every new Claude session: MCP server deck in {m}; no hooks, no status line, no skill "
            f"in {p}. Sessions call deck_* tools only when a task needs them. Undo: deck install --everywhere."
            + _uninstall_skill(user_dir()))


def _strip_user_settings(p: str) -> str:
    """Take Deck's hooks and status line out of the user settings (Max's own status line comes back). Returns a
    refusal, or "" when done."""
    cfg = store._read_json(p, None)
    if cfg is None and os.path.isfile(p):
        return f"refused: {p} is not valid JSON; fix it first"
    if cfg:
        _strip_hooks(cfg)
        if re.search(r"hookrun\.py|deckfast", json.dumps(cfg.get("statusLine", ""))):
            del cfg["statusLine"]
            prev = store._read_json(store.path(PREV_LINE), None)
            if isinstance(prev, dict) and prev.get("command"):  # Max's own line comes back as it was
                cfg["statusLine"] = prev
                os.remove(store.path(PREV_LINE))
        store._write_json(p, cfg)
    return ""


def uninstall_everywhere() -> str:
    p = os.path.join(user_dir(), "settings.json")
    bad = _strip_user_settings(p)
    if bad:
        return bad
    m = user_mcp_file()
    mc = store._read_json(m, None)
    if mc and mc.get("mcpServers", {}).pop("deck", None) is not None:
        store._write_json(m, mc)
    return f"deck taken out of {p} and {m}" + _uninstall_skill(user_dir())


SKILL_SRC = os.path.join(runner.PKG, "skills", "deck")


def _skill_paths(cdir: str) -> tuple[str, str]:
    """cdir: a .claude folder (a project's, or user_dir() for every session)."""
    return os.path.join(cdir, "skills", "deck"), os.path.join(cdir, ".deck-skill-created")  # marker outside the skill


def skill_hooks_yaml() -> str:
    """Deck's hooks as skill frontmatter. A Projects cloud thread runs no settings-file hooks but loads skills, and a
    skill's frontmatter hooks run from the moment the skill is invoked until /clear (code.claude.com/docs/en/hooks,
    "Hooks in skills and agents"). SessionStart is left out: it has passed by then. hookrun.py runs them only in a
    Projects thread without the deck plugin (DECK_SKILLHOOK=1), so nothing is handled twice."""
    lines = ["hooks:"]
    for ev, arg in EVENTS.items():
        if ev == "SessionStart":
            continue
        lines += [f"  {ev}:", "    - hooks:", "        - type: command",
                  f"          command: {json.dumps('DECK_SKILLHOOK=1 ' + hook_command(arg))}",
                  f"          timeout: {hook_timeout(arg, 30)}"]
    return "\n".join(lines) + "\n"


def _install_skill(cdir: str, with_hooks: bool = False) -> str:
    """Copy the deck skill (how a model works through Deck) into CDIR/skills/deck. with_hooks: the skill also carries
    Deck's hooks (a cloud container, where Projects threads run no settings-file hooks)."""
    dst, marker = _skill_paths(cdir)
    if os.path.exists(dst) and not os.path.isfile(marker):
        return f"{dst} kept (not made by deck)"
    os.makedirs(dst, exist_ok=True)
    for name in os.listdir(SKILL_SRC):
        shutil.copyfile(os.path.join(SKILL_SRC, name), os.path.join(dst, name))
    if with_hooks:
        with open(os.path.join(dst, "SKILL.md"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(skill_md(True))
    open(marker, "w").close()
    return dst


def skill_md(with_hooks: bool = False) -> str:
    """The deck skill's SKILL.md as _install_skill writes it: with_hooks puts Deck's hooks in its frontmatter."""
    with open(os.path.join(SKILL_SRC, "SKILL.md"), encoding="utf-8") as fh:
        text = fh.read()
    if not with_hooks:
        return text
    end = text.index("\n---", 3)  # the frontmatter's closing line
    return text[:end + 1] + skill_hooks_yaml() + text[end + 1:]


def _uninstall_skill(cdir: str) -> str:
    """Remove only the files deck copied; anything Max added stays."""
    dst, marker = _skill_paths(cdir)
    if not os.path.isfile(marker):
        return ""
    for name in os.listdir(SKILL_SRC):
        f = os.path.join(dst, name)
        if os.path.isfile(f):
            os.chmod(f, 0o666)
            os.remove(f)
    os.remove(marker)
    if os.path.isdir(dst) and not os.listdir(dst):
        os.rmdir(dst)
    return f"; removed the deck skill from {dst}"


def _folder(folder: str) -> str:
    """The project folder to install into; an option this Deck doesn't know, or a missing folder, is refused."""
    if folder.startswith("-"):
        raise ValueError(f"{folder} is not an option this Deck knows (git pull for newer Deck). Use: deck install FOLDER")
    if not os.path.isdir(os.path.expanduser(folder)):
        raise ValueError(f"no folder {folder}")
    return folder


def install(folder: str, lean: bool = False, mode: str = "http", save_mode: bool = False) -> str:
    """save_mode (deck install FOLDER --save): hooks plus GithubMaster's lean-bone session levers (deck/interfaces/save.py), no
    MCP server and no deck skill."""
    folder = _folder(folder)
    cdir = os.path.join(os.path.expanduser(folder), ".claude")
    os.makedirs(cdir, exist_ok=True)
    p = os.path.join(cdir, "settings.json")
    had = os.path.isfile(p)
    cfg = _own_json(p) if had else {}
    if had and not os.path.isfile(p + ".deck-backup"):
        shutil.copyfile(p, p + ".deck-backup")
    both = everywhere_on()
    if both:  # the user settings already run them in every folder; twice would hand out each instruction twice
        _strip_hooks(cfg)
    else:
        _merge_hooks(cfg, mode)
    if save_mode:
        from deck.interfaces import save
        added = save.apply(cfg, folder)
        # an earlier plain install's MCP server and skill go: their text would ride every request
        if "deck" in cfg.get("enabledMcpjsonServers", []):
            cfg["enabledMcpjsonServers"].remove("deck")
            if not cfg["enabledMcpjsonServers"]:
                del cfg["enabledMcpjsonServers"]
        _uninstall_mcp(folder)
        _uninstall_skill(cdir)
        sk, mp = "", ""
    else:
        enabled = cfg.setdefault("enabledMcpjsonServers", [])
        if "deck" not in enabled:
            enabled.append("deck")
        sk = _install_skill(os.path.join(os.path.expanduser(folder), ".claude"))  # first: if it fails, nothing else was written yet
        mp = _install_mcp(folder)
    if lean:
        deny = cfg.setdefault("permissions", {}).setdefault("deny", [])
        deny += [x for x in LEAN_DENY if x not in deny]
        cfg["autoMemoryEnabled"] = False
    write_own(p, cfg)
    if not had:
        open(p + ".deck-created", "w").close()
    if save_mode:
        save.write_mark(folder, added)
        um = (store._read_json(user_mcp_file(), {}) or {}).get("mcpServers", {})
        still = (f"; the deck MCP server is still on from {user_mcp_file()} (user scope, every folder): --save cannot "
                 "take it out of one folder") if isinstance(um, dict) and "deck" in um else ""
        return (("hooks come from the user settings (deck install --everywhere)" if both else f"installed deck hooks in {p}")
                + save.summary(added) + (" (+ lean: memory off, other-session tools denied)" if lean else "") + still)
    return (f"MCP server deck in {mp}; hooks come from the user settings (deck install --everywhere)" if both
            else f"installed deck hooks in {p}; MCP server deck in {mp}") + f"; skill in {sk}" + (
        " (+ lean: memory off, other-session tools denied)" if lean else "")


def uninstall(folder: str) -> str:
    """Take out what Deck put in, and nothing else: other programs' hooks and the user's own changes since stay, and what
    was taken out since does not come back (a hook whose file is gone refuses every call)."""
    from deck.interfaces import boot, save
    folder = _folder(folder)
    cdir = os.path.join(os.path.expanduser(folder), ".claude")
    p = os.path.join(cdir, "settings.json")
    made, back = p + ".deck-created", p + ".deck-backup"
    ours = os.path.isfile(made) or os.path.isfile(back)
    cfg = _own_json(p) if ours and os.path.isfile(p) else {}  # one that cannot be read stops it before anything is gone
    try:
        old = _own_json(back)
    except (OSError, ValueError):
        old = {}
    out = bool(save.read_mark(folder))  # --save took "deck" out of the servers that are switched on
    m = _uninstall_mcp(folder) + _uninstall_skill(cdir) + save.remove(cfg, folder)
    if not ours:
        return m[2:] or "nothing to undo"
    if not os.path.isfile(p):
        if os.path.isfile(made):
            os.remove(made)
        return f"{p} is gone already" + (f"; as it was before deck: {back}" if os.path.isfile(back) else "") + m
    _take_out(cfg, old, boot.booted(folder))
    if out and "deck" in old.get("enabledMcpjsonServers", []) and "deck" not in cfg.get("enabledMcpjsonServers", []):
        cfg.setdefault("enabledMcpjsonServers", []).append("deck")
    if os.path.isfile(back) and cfg == old:
        os.replace(back, p)  # to the letter
        return f"restored {p} as it was before deck" + m
    said = f"deck taken out of {p}; what else changed in it since stays"
    if cfg or os.path.isfile(back):
        write_own(p, cfg)
    else:
        os.remove(p)
        said = f"removed {p} (deck made it)"
    for x in (made, back):
        if os.path.isfile(x):
            os.remove(x)
    return said + m


def _take_out(cfg: dict, old: dict, booted: bool) -> None:
    """Deck's part of a project's settings (install). old: the file as it was before, whose own entries stay."""
    _strip_hooks(cfg)
    denied = cfg.get("permissions", {}).get("deny", [])
    if all(x in denied for x in LEAN_DENY):  # --lean
        had = old.get("permissions", {}).get("deny", [])
        denied[:] = [x for x in denied if x not in LEAN_DENY or x in had]
        if cfg.get("autoMemoryEnabled") is False:
            del cfg["autoMemoryEnabled"]
            cfg.update({k: v for k, v in old.items() if k == "autoMemoryEnabled"})
    if not booted and "deck" not in old.get("enabledMcpjsonServers", []) and "deck" in cfg.get("enabledMcpjsonServers", []):
        cfg["enabledMcpjsonServers"].remove("deck")
    for at, was, k in ((cfg.get("permissions"), old.get("permissions", {}), "deny"), (cfg, old, "permissions"),
                       (cfg, old, "enabledMcpjsonServers")):
        if at and k in at and not at[k] and k not in was:
            del at[k]
    if cfg.get("hooks") == {} and old.get("hooks") != {}:  # a copy from before Deck may name hooks that are all gone since
        del cfg["hooks"]
