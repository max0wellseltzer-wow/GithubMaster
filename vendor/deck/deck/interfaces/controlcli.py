"""The `deck` commands of deck/interfaces/control.py (one action grammar for every screen). Wired in through extras.COMMANDS."""
import json
import sys

from deck.base import args, core, people
from deck.interfaces import control
from deck.run import runner


_flag, _bool, _json, _sid = args.flag, args.boolean, args.out_json, args.sid


def _kv(a: list) -> dict:
    return dict(x.split("=", 1) for x in a if "=" in x)


def inbox(a, as_json):
    items = control.needs_you(core.state())
    _json(items) if as_json else print(control.inbox_text(items))
    return 0


def do(a, as_json):
    pre, surf = _bool(a, "--preview"), _flag(a, "--from", "cli")
    if not a:
        print("deck do VERB key=value ... [--preview] [--from phone|web|desktop]\nverbs: "
              + ", ".join(sorted(control.MAX_VERBS)))
        return 2
    p = _kv(a[1:])
    names = [x[5:] for x in a[1:] if x.startswith("name=")]
    if a[0] in ("run", "queue") and names[1:]:  # as in deck run: the string first, then its arguments
        p.update({"name": names[0], "args.name": names[-1]})
    r = control.act(a[0], p, surface=surf, do_preview=pre)
    _json(r) if as_json else print(control.act_text(r))
    return 0 if r["ok"] else 2


def words(a, as_json):
    go = _bool(a, "--go")
    print(control.run_words(" ".join(a), surface=_flag(a, "--from", "cli") or "cli", go=go))
    return 0


def ask_max(a, as_json):
    if a and a[0] == "status":
        st = control.ask_status(core.state(), a[1])
        if st["status"] != "open" and st.get("sid") and st["sid"] == _sid() and not st.get("read"):
            core.change("ask_read", aid=st["id"])
        _json(st) if as_json else print(f"{st['id']} {st['status']}: {st['text']}" + (
            f"\n  answer: {st['answer']}" + (" (the default: the user did not answer in time)" if st["status"] == "defaulted"
                                              else "") if st.get("answer") else f"\n  waiting; default {st['default']!r}"))
        return 0
    opts, dflt = _flag(a, "--option", many=True), _flag(a, "--default", "")
    mins, tid = _flag(a, "--minutes", 30), _flag(a, "--task", "")
    r = control.act("ask_max", {"text": " ".join(a), "options": opts, "default": dflt, "minutes": mins, "task": tid},
                    surface="agent" if runner.is_agent() else "cli")
    print(control.act_text(r))
    return 0 if r["ok"] else 2


def asks(a, as_json):
    s = core.state()
    rows = [control.ask_status(s, k, write=False) for k in control._c(s)["asks"]]
    if not _bool(a, "--all"):
        rows = [r for r in rows if r["status"] == "open"]
    _json(rows) if as_json else print("\n".join(
        f"{r['id']} {r['status']:<9} {r['text']}  options: {' | '.join(r['options']) or 'free text'}"
        + (f"  -> {r['answer']}" if r.get("answer") else "") for r in rows) or "no open asks")
    return 0


def reply(a, as_json):
    if len(a) < 1:
        print("deck reply AID CHOICE")
        return 2
    r = control.act("reply", {"id": a[0], "choice": " ".join(a[1:])}, surface="cli")
    print(control.act_text(r))
    return 0 if r["ok"] else 2


def undo_card(a, as_json):
    if not a:
        return cards(a, as_json)
    r = control.act("undo", {"id": a[0]}, surface="cli") if not runner.is_agent() else \
        {"ok": True, "text": control.undo_card(a[0], surface="agent")}
    print(control.act_text(r))
    return 0 if r["ok"] else 2


def cards(a, as_json):
    cs = control._c(core.state())["cards"][-int(a[0] if a and a[0].isdigit() else 15):]
    _json(cs) if as_json else print("\n".join(
        f"{c['id']:<5} {c['t'][11:16]} {c['from']:<7} {c['by']:<16} {c['verb']:<11} {'ok ' if c['ok'] else 'NO '}"
        f"{c['result'][:70]}" + (" (undone)" if c.get("undone") else " [undo]" if c.get("undo") else "")
        for c in cs) or "no cards yet")
    return 0


def now(a, as_json):
    s = core.state()
    items = control.now_for(s, _sid(), control.role(_flag(a, "--as", "") or ""))
    _json(items) if as_json else print(control.now_text(items))
    return 0


def selfcheck(a, as_json):
    left = control.self_check(core.state(), _flag(a, "--session", "") or _sid())
    _json(left) if as_json else print("clean to stop" if not left else "still open:\n" + "\n".join(f"  - {x}" for x in left))
    return 3 if left else 0  # 3: open items (not an error to an MCP client)


def showmax(a, as_json):
    why = _flag(a, "--why", "")
    if len(a) < 1:
        print("deck showmax diff|file|run|text REF [--why W]")
        return 2
    kind, ref = a[0], " ".join(a[1:])
    if kind == "diff":
        body = control.diff_body(ref or ".")
    elif kind == "file":
        try:
            with open(ref, encoding="utf-8", errors="replace") as f:
                body = f.read(control.SHOW_BYTES)
        except OSError as e:
            print(f"deck showmax: {e}")
            return 2
    elif kind == "run":
        runs = core.state()["runs"]
        r = next((x for x in reversed(runs) if not ref or x["string"] == ref), None)
        body = json.dumps(r, ensure_ascii=False)[:control.SHOW_BYTES] if r else "no run"
    else:
        body = ref
    r = control.act("showmax", {"kind": kind, "ref": ref, "why": why, "body": body},
                    surface="agent" if runner.is_agent() else "cli")
    print(control.act_text(r))
    return 0 if r["ok"] else 2


def seen(a, as_json):
    if not a:
        print("deck seen ID   (mark a thing pinned on the user's inbox as seen; ids: deck inbox)")
        return 2
    r = control.act("seen", {"id": a[0]}, surface="cli")
    print(control.act_text(r))
    return 0 if r["ok"] else 2


def mail(a, as_json):
    s = core.state()
    if len(a) >= 2:
        r = control.act("mail", {"to": a[0], "text": " ".join(a[1:])},
                        surface="agent" if runner.is_agent() else "cli")
        print(control.act_text(r))
        return 0 if r["ok"] else 2
    sid = _sid() or people.me()
    ms = control.mail_for(s, sid) if _sid() else control.mail_max(s)
    # not marked: what a session with no id of its own reads (it is the user's), and what a viewer reads (no mark is theirs)
    if ms and (_sid() or not runner.is_agent()) and not people.may_change(s, "mail_read"):
        core.change("mail_read", sid=sid, ids=[m["id"] for m in ms])
    _json(ms) if as_json else print("\n".join(f"{m['id']} from {m['from']} ({m['t'][11:16]}): {m['text']}" for m in ms)
                                    or "no new mail")
    return 0


def digest(a, as_json):
    items = control.digest(clear=not _bool(a, "--keep") and not runner.is_agent())  # kept until the user has read it
    _json(items) if as_json else print("\n".join(f"- {x['text']}" for x in items) or "digest empty")
    return 0


def unblock(a, as_json):
    print(control.unblock(" ".join(a)))
    return 0


def taskfrom(a, as_json):
    title = _flag(a, "--title", "")
    globs = control.paths_to_globs(a)
    if not globs:
        print("deck taskfrom PATH... [--title T]: a task whose paths are these files/folders")
        return 2
    r = control.act("task_add", {"title": title or "work on " + ", ".join(globs)[:60], "paths": globs},
                    surface="agent" if runner.is_agent() else "cli")
    print(control.act_text(r))
    return 0 if r["ok"] else 2


def pasteback(a, as_json):
    go, text, tid = _bool(a, "--go"), _flag(a, "--text", None), _flag(a, "--task", "")
    if text is None:
        text = sys.stdin.read()
    got = control.classify_paste(text)
    if not got:
        print("nothing to file")
        return 2
    if not go:
        print("would file (add --go):\n" + "\n".join(f"  {k}: {json.dumps(v, ensure_ascii=False)[:120]}" for k, v in got))
        return 0
    s = core.state()
    t = core._task(s, tid) if tid else core.session_task(s, _sid())
    for kind, p in got:
        if kind == "step":
            if not t:
                print("  steps need a task: --task T")
                continue
            print(core.change("step_add", tid=t["id"], text=p["text"]))
        elif kind == "decide":
            print(core.change("decide", text=p["text"], who=control._who_now("cli")))
        else:
            r = control.act(kind, {**p, **({"task": t["id"]} if t and kind == "handoff" else {})}, surface="cli")
            print(control.act_text(r))
    return 0


def phone(a, as_json):
    from deck.interfaces import phone as ph
    sub = a[0] if a else ""
    if sub == "token":
        print(control.make_token(a[1] if len(a) > 1 else "phone"))
        return 0
    if sub == "sync":
        every = float(_flag(a, "--every", 0) or 0)
        print(ph.sync_loop(every) if every else ph.sync_once())
        return 0
    if sub == "page":
        print(ph.PAGE)
        return 0
    print("deck phone token        a phone token (keep it secret; the phone pastes it once)\n"
          "deck phone sync [--every 30]   publish the inbox to the deck-state branch and apply the phone's cards\n"
          "deck phone page         where the phone page lives (open it from deck control serve, or host it)\n"
          "The phone talks to Deck two ways: over GitHub (deck remote set first; works with the PC asleep) or on the\n"
          "same Wi-Fi through deck control serve --lan.")
    return 0


def control_cmd(a, as_json):
    sub = a[0] if a else ""
    if sub == "serve":
        from deck.interfaces import controlweb
        port = int(_flag(a, "--port", 8767))
        return controlweb.serve(port, lan=_bool(a, "--lan"))
    print(control.__doc__)
    return 0


def share(a, as_json):
    from deck.interfaces import controlweb
    if _bool(a, "--off"):
        print(controlweb.share_off())
    else:
        print(controlweb.share_on(float(_flag(a, "--hours", 24))))
    return 0


def _tk(name):
    def go(a, as_json):
        if runner.is_agent():
            print(f"deck {name}: a window for the user")
            return 2
        try:  # by sys.modules, not `from deck.interfaces import controlapp`: that returns the package attribute left
            # by an earlier import even when Tk is gone since (the no-Tk test failed so on the Windows runner)
            import importlib
            controlapp = importlib.import_module("deck.interfaces.controlapp")
        except ImportError as e:  # Python built without Tk (most Linux and cloud images)
            print(f"deck {name}: this Python has no Tk window toolkit ({e}); use deck serve for the browser dashboard")
            return 2
        getattr(controlapp, name)()
        return 0
    return go


from deck.work import autopilot  # noqa: E402

COMMANDS = {**autopilot.COMMANDS, "inbox": inbox, "do": do, "words": words, "ask-max": ask_max, "asks": asks, "reply": reply,
            "undo-card": undo_card, "cards": cards, "now": now, "selfcheck": selfcheck, "showmax": showmax,
            "seen": seen, "mail": mail, "digest": digest, "unblock": unblock, "taskfrom": taskfrom,
            "pasteback": pasteback, "phone": phone, "control": control_cmd, "share": share,
            "light": _tk("light"), "palette": _tk("palette"), "wall": _tk("wall")}


S, I, B, A, O = "string", "integer", "boolean", "array", "object"


def _opt(flag, v):
    return [flag, str(v)] if v not in (None, "", []) else []


MCP_TOOLS = {
    "deck_do": ("One action card: any Deck action by verb (note, log, handoff, step_done, ask_max, showmax, mail, "
                "andon, words, queue, task_add). preview=true says what it would touch. A refusal names its unblock.",
                {"verb": (S, "the verb", True), "params": (O, "the verb's params, e.g. {\"key\": \"k\", \"text\": \"t\"}", False),
                 "preview": (B, "only say what it would do", False)},
                lambda d: ["do", d["verb"]] + [f"{k}={control.flat(v)}" for k, v in (d.get("params") or {}).items()
                                               if v is not None]
                + (["--preview"] if d.get("preview") else []) + ["--from", "agent"]),
    "deck_now": ("The 3 best things you may do now, each with the exact tool call. Use it when unsure what next.", {},
                 lambda d: ["now"]),
    "deck_selfcheck": ("Before you stop: what you would leave open (steps, handoff, asks, mail). Empty = clean.", {},
                       lambda d: ["selfcheck"]),
    "deck_ask_max": ("Ask the user a question with options, a default and a deadline. Go on with other work; past the "
                     "deadline the default holds. The user answers from phone, window or web.",
                     {"text": (S, "the question", True), "options": (A, "2-4 options", False),
                      "default": (S, "what you do if the user does not answer", False),
                      "minutes": (I, "deadline in minutes (default 30)", False)},
                     lambda d: ["ask-max", d["text"]] + sum((["--option", o] for o in d.get("options") or []), [])
                     + _opt("--default", d.get("default")) + _opt("--minutes", d.get("minutes"))),
    "deck_ask_status": ("The user's answer to your ask (or the default, once the deadline passed).",
                        {"id": (S, "ask id, A1", True)}, lambda d: ["ask-max", "status", d["id"]]),
    "deck_showmax": ("Pin something on the user's inbox instead of pasting it: kind diff (ref = folder), file (ref = path), "
                     "run (ref = string), text.", {"kind": (S, "diff, file, run or text", True),
                                                   "ref": (S, "what", False), "why": (S, "one line: why the user should look", True)},
                     lambda d: ["showmax", d["kind"]] + ([d["ref"]] if d.get("ref") else []) + ["--why", d["why"]]),
    "deck_mail": ("Send a line to another session (label or id) or 'all'; read yours with deck_mail_read.",
                  {"to": (S, "session label, id or all", True), "text": (S, "the message", True)},
                  lambda d: ["mail", d["to"], d["text"]]),
    "deck_mail_read": ("Your unread messages from other sessions.", {}, lambda d: ["mail"]),
    "deck_inbox": ("What waits on the user now (asks, queue, holds, verify steps, shows, mail to them).", {"json": (B, "JSON", False)},
                   lambda d: ["inbox"] + (["--json"] if d.get("json") else [])),
    "deck_words": ("Plain words to Deck actions, shown first (go=true runs those you may do): e.g. 'log tests pass and "
                   "note api-port: 8767'.", {"text": (S, "the words", True), "go": (B, "run them", False)},
                   lambda d: ["words", d["text"]] + (["--go"] if d.get("go") else [])),
    **autopilot.MCP_TOOLS,
    "deck_unblock": ("Given an error or refusal from Deck, the one command that unblocks it.",
                     {"text": (S, "the error text", True)}, lambda d: ["unblock", d["text"]]),
}
