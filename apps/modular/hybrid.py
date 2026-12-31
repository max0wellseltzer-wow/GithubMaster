"""Two GithubMaster modules as one: runs both parents' own hooks, unchanged, and decides what their answers become.

Used by a small file per hybrid (hybrid_<name>.py) that names the kind, its number and the two parents:

    import hybrid; hybrid.main("fuse", 0, A, B, "name")        A, B = {"name": ..., "hooks": [[event, matcher, command]]}

Two modules can also stay two and be joined by a cable: what the first did then changes the second. Each has a file of its own:

    import hybrid; hybrid.linked(X, "slug", [["wake", 0, "slug of the first"]])      its cables; [] for one that only sends

A module folded into a flowblock works only while GithubMaster's flow runner is on that block:

    import hybrid; hybrid.during(X, "slug", ["my-block"], ["Read(.env*)"])           the blocks it is in, and its permission rules

A parent can be a hybrid itself: its hook is then its own hybrid_<name>.py, so mixes of mixes need nothing special here.

Launching a hook, reading its answer, softening, hardening and cutting are GithubMaster's own flow.mod (flow_mod.py).
At a moment only one parent hears, a kind that is about sharing a moment lets that parent work as it always did.
A hybrid that fails says nothing, as flow.mod does.
"""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flow_mod as fm

kit = fm.kit
QUIET = {"v": "", "code": 0, "out": "", "err": "", "words": "", "js": None}


def understood(name, code, out, err):
    """What one answer means: stop, swap (a tool's output), rewrite (a tool's input), say, or nothing."""
    js, words = fm.answer_words(out)
    spec = (js or {}).get("hookSpecificOutput") or {}
    if code == 2: return {"v": "stop", "code": 2, "out": out, "err": err, "words": err.strip() or words, "js": js}
    if code: return QUIET
    if spec.get("permissionDecision") in ("deny", "ask") or (js or {}).get("decision") == "block": v = "stop"
    elif "updatedToolOutput" in spec: v = "swap"
    elif spec.get("updatedInput"): v = "rewrite"
    elif words and (js is not None or name in ("SessionStart", "UserPromptSubmit")): v = "say"
    else: return QUIET
    return {"v": v, "code": 0, "out": out, "err": "", "words": words, "js": js}


def hears(side, ev):
    what = str(ev.get("tool_name") or ev.get("source") or "")
    return [c for e, m, c in side["hooks"] if e == ev["hook_event_name"] and (not m or m == "*" or re.fullmatch(m, what))]


def size(output): return len(output.get("stdout", "") if isinstance(output, dict) else str(output or ""))
def new_output(r): return r["js"]["hookSpecificOutput"]["updatedToolOutput"]


def note(name, text):
    """A plain note, in the shape its moment allows."""
    if not text.strip(): return QUIET
    js = {"systemMessage": text} if name == "Stop" else kit.context(name, text)
    return {"v": "say", "code": 0, "out": json.dumps(js), "err": "", "words": text, "js": js}


def stop_with(name, text):
    js = {"decision": "block", "reason": text} if name != "PreToolUse" else kit.deny(text)
    return {"v": "stop", "code": 0, "out": json.dumps(js), "err": "", "words": text, "js": js}


def wall(name, text):
    """A stop where the moment allows one, else a note."""
    return note(name, text) if name == "SessionStart" else stop_with(name, text)


def in_view(ev):
    """The words of any moment: what was typed, what a command or file says, what came back, what Claude answered."""
    given, back = ev.get("tool_input") or {}, ev.get("tool_response")
    if isinstance(back, dict): back = back.get("stdout") or back.get("content") or (back.get("file") or {}).get("content") or ""
    text = back if ev["hook_event_name"] == "PostToolUse" else ev.get("prompt") or ev.get("last_assistant_message") or given.get("command") or given.get("content") or given.get("new_string")
    return text if isinstance(text, str) else json.dumps(text) if text else ""


def borrowed(side, ev, top):
    """What a guard would stop in a moment it never hears: the moment's words, shown to it as a command and as a file."""
    text = in_view(ev)
    if not text.strip(): return ""
    base = {k: v for k, v in ev.items() if k not in ("tool_response", "prompt", "last_assistant_message", "source")}
    for tool, given in (("Bash", {"command": text, "description": ""}), ("Write", {"file_path": str(Path(top) / "seen.txt"), "content": text})):
        r = ask(side, {**base, "hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": given}, top)
        if r["v"] == "stop": return r["words"] or "stopped"
    return ""


def ask(side, ev, top):
    """A parent's answer at this moment, from all of its hooks there."""
    got = [understood(ev["hook_event_name"], *fm.launch_hook(c, ev, top)) for c in hears(side, ev)]
    return got[0] if len(got) == 1 else join(ev["hook_event_name"], *got) if got else QUIET


def join(name, *answers):
    """Several answers as one: a wall wins, then the shortest output, then a changed input; notes are said once each."""
    for r in answers:
        if r["v"] == "stop": return r
    lines = list(dict.fromkeys(l for r in answers for l in r["words"].splitlines() if l.strip()))
    swaps, edits = [r for r in answers if r["v"] == "swap"], [r for r in answers if r["v"] == "rewrite"]
    lead = min(swaps, key=lambda r: size(new_output(r))) if swaps else edits[0] if edits else None
    if not lead: return note(name, "\n".join(lines))
    js = json.loads(json.dumps(lead["js"]))
    if any(r["words"] for r in answers if r is not lead): js["hookSpecificOutput"]["additionalContext"] = "\n".join(lines)
    return {**lead, "js": js, "out": json.dumps(js)}


def reshape(name, r, rule):
    """GithubMaster's own dose and inversion on an answer."""
    return understood(name, *fm.shaped(name, r["code"], r["out"], r["err"], rule)) if r["v"] else r


def mix(kind, n, A, B, ev, st, top):
    name = ev["hook_event_name"]
    a_here, b_here = bool(hears(A, ev)), bool(hears(B, ev))
    a, b = lambda e=ev: ask(A, e, top), lambda e=ev: ask(B, e, top)
    if not (a_here or b_here): return QUIET
    # across moments: what one parent did changes what the other does later
    if kind == "wake":
        x = a(); st["a"] += bool(x["v"])
        return join(name, x, b()) if st["a"] else x
    if kind == "off":
        x = a(); st["a"] += bool(x["v"])
        return x if st["a"] else join(name, x, b())
    if kind == "rest":
        x = a(); st["rest"] = n if x["v"] else max(0, st.get("rest", 0) - 1)
        return x if st["rest"] else join(name, x, b())
    if kind == "strikes":
        x = a(); st["a"] += bool(x["v"]); y = b()
        return join(name, x, reshape(name, y, {"harden": True}) if st["a"] >= n else y)
    if kind == "trust":
        y = b(); st["b"] += bool(y["v"]); x = a()
        return join(name, x if st["b"] else reshape(name, x, {"soften": True}), y)
    if kind == "echo":
        x = a()
        if x["words"]: st["echo"] = x["words"]
        if a_here and not b_here: return x
        y, again = b(), st.pop("echo", "") if not a_here else ""
        if again and y["v"] == "stop": st["echo"] = again; return y          # a wall is all that is heard: say it at the next moment
        return join(name, x, y, note(name, f"[again, from {A['name']}] {again}" if again else ""))
    if kind == "night": return a() if fm.tokens(ev) < n else b()
    if kind == "size": return a() if fm.tracked(top) <= n else b()
    if kind == "dose": return reshape(name, join(name, a(), b()), {"cap": n})
    if kind == "once":
        r = join(name, a(), b())
        if r["v"] != "say": return r
        fresh = [l for l in r["words"].splitlines() if l not in st["said"]]; st["said"] += fresh
        return note(name, "\n".join(fresh))
    if kind == "cop":
        def turn(r, who):
            if r["v"] != "stop": return r
            st[who] += 1
            return reshape(name, r, {"soften": True}) if st[who] == 1 else r
        return join(name, turn(a(), "a"), turn(b(), "b"))
    if kind == "key":
        x, y, had = a(), b(), st.get("key", 0)
        if y["v"]: st["key"] = 1
        if x["v"] == "stop" and had: st["key"] = int(bool(y["v"])); return y
        return join(name, x, y)
    if kind == "hold":
        x, y = a(), b()
        if x["v"] == "say": st["held"] = list(dict.fromkeys(st.get("held", []) + x["words"].splitlines()))[-20:]; x = QUIET
        if not y["v"] or y["v"] == "stop" or not st.get("held"): return join(name, x, y)          # a wall is all that is heard: keep them
        kept = "\n".join(st.pop("held")); return join(name, x, y, note(name, f"[kept until now, from {A['name']}] {kept}"))
    if kind == "seesaw":
        r = b() if st["n"] % 2 else a(); st["n"] += bool(r["v"]); return r
    if kind == "combo":
        x, y, armed = a(), b(), st.get("armed", 0)
        st["armed"] = n if x["v"] else max(0, armed - 1)
        if not (armed and y["v"]): return QUIET
        st["armed"] = 0; return wall(name, f"First {A['name']}, then {B['name']}: {y['words'] or 'both reacted, one after the other'}")
    if kind == "purse":
        r = join(name, a(), b())
        if r["v"] != "say": return r
        st["n"] += 1; return r if st["n"] <= n else QUIET
    if kind == "nag":
        x, y = a(), b()
        if y["v"]: st["nag"] = ""
        elif x["words"]: st["nag"], st["left"] = x["words"][:2000], n
        elif st.get("nag"):
            st["left"] -= 1
            if st["left"] <= 0: st["left"] = n; return note(name, f"[still open, from {A['name']}] {st['nag']}")
        return join(name, x, y)
    if kind == "eyes":
        x, y = a(), b()
        if a_here or y["v"] == "stop": return join(name, x, y)
        saw = borrowed(A, ev, top)
        if not saw: return y
        return stop_with(name, saw) if name == "PreToolUse" else join(name, y, note(name, f"[{A['name']} looked here too] {saw}"))
    # sharing a moment
    if not (a_here and b_here): return a() if a_here else b()
    if kind == "turns": st["n"] += 1; return a() if st["n"] % 2 else b()
    if kind == "shift": st["n"] += 1; return a() if st["n"] <= n else b()
    x = a()
    if kind == "backup": return x if x["v"] else b()
    if kind == "relay":
        y = b({**ev, "tool_response": new_output(x)} if x["v"] == "swap" else ev)
        return y if y["v"] == "swap" else join(name, x, y)
    if kind == "through" and x["v"] == "rewrite":
        y = b({**ev, "tool_input": {**(ev.get("tool_input") or {}), **x["js"]["hookSpecificOutput"]["updatedInput"]}})
        return y if y["v"] == "stop" else join(name, x, y)
    y = b()
    if kind == "either": return QUIET if x["v"] and y["v"] else x if x["v"] else y
    if kind == "agree": return join(name, x, y) if x["v"] and y["v"] else QUIET
    if kind == "excuse": return QUIET if x["v"] == "stop" and y["v"] else x
    if kind == "dub": return stop_with(name, y["words"]) if x["v"] == "stop" and y["words"] else x
    if kind == "short" and x["v"] == y["v"] == "say": return min(x, y, key=lambda r: len(r["words"]))
    return join(name, x, y)      # fuse, smallest


def pulled(kind, n, x, src, mine, ev, top):
    """What a cable makes of a module's answer. `src` is what the module at the other end did so far this session."""
    name, count = ev["hook_event_name"], src.get("n", 0)
    if kind == "wake": return x if count else QUIET
    if kind == "off": return QUIET if count else x
    if kind == "strikes": return reshape(name, x, {"harden": True}) if count >= n else x
    if kind == "trust": return x if count else reshape(name, x, {"soften": True})
    if kind == "key":
        if x["v"] != "stop" or count <= mine.get("used", 0): return x
        mine["used"] = count; return QUIET
    if count == mine.get("heard", 0): return QUIET if kind == "rest" and mine.get("rest", 0) > 0 else x
    if kind == "rest": mine["rest"] = n + 1; return QUIET
    if kind == "echo" and src.get("words"): return join(name, x, note(name, f"[again, from {src['name']}] {src['words']}"))
    return x


def linked(X, slug, cables):
    ev = kit.event()
    try:
        top, sid = kit.root(ev), ev.get("session_id")
        fresh = lambda s: (lambda d: d if d.get("session") == sid else {"session": sid, "n": 0, "cables": {}})(kit.load(top, f"cable-{s}.json"))
        me, r = fresh(slug), None
        others = [(k, n, s, fresh(s)) for k, n, s in cables]
        asleep = any((k == "wake" and not o["n"]) or (k == "off" and o["n"]) for k, _, _, o in others)
        r = QUIET if asleep else ask(X, ev, top)          # a sleeping module's code does not run at all
        for k, n, s, o in others:
            mine = me["cables"].setdefault(s, {})
            r = r if asleep else pulled(k, n, r, o, mine, ev, top)
            mine["rest"] = max(0, mine.get("rest", 0) - 1)
            if k != "echo" or r["v"] != "stop": mine["heard"] = o["n"]          # a wall is all that is heard: the echo waits
        me["n"] += bool(r["v"]); me["name"] = X["name"]
        if r["words"]: me["words"] = r["words"][:2000]
        kit.save(top, f"cable-{slug}.json", me)
    except Exception as e:
        kit.swallowed(ev, e); return
    sys.stdout.write(r["out"]); sys.stderr.write(r["err"])
    sys.exit(r["code"])


def step_now(top, blocks):
    """Which step of which run the flow runner (flow.py) is on, and the run's goal, when that step is one of `blocks`; else nothing."""
    try:
        run = (Path(top) / ".flow" / "current").read_text(encoding="utf-8").strip()
        st = json.loads((Path(top) / ".flow" / run / "state.json").read_text(encoding="utf-8"))
        name = st["prog"][st["pc"]].get("name", "") if st["status"] == "running" else ""
        return (f"{run}/{st['steps']}", str(st.get("goal") or "")) if any(name == b or name.startswith(b + "-with-") for b in blocks) else ("", "")
    except (OSError, ValueError, LookupError, TypeError, AttributeError): return "", ""


def forbidden(rules, ev, top):
    """The permission rule, such as Read(./.env), that this tool call breaks."""
    tool, given = ev.get("tool_name"), ev.get("tool_input") or {}
    what = str(given.get("command" if tool == "Bash" else "file_path") or "").replace("\\", "/")
    what = what.removeprefix(Path(top).as_posix() + "/")
    for r in rules:
        m = re.fullmatch(r"(\w+)\((.*)\)", r)
        if not m:
            if r == tool: return r
            continue
        if tool != m[1] and (m[1], tool) != ("Edit", "Write"): continue
        glob = m[2][:-2] + "*" if m[2].endswith(":*") else m[2]
        glob = re.sub(r"\*+/?", "*", glob.removeprefix("./"))
        if re.fullmatch("".join(".*" if c == "*" else re.escape(c) for c in glob), what, re.S): return r
    return ""


def on_duty(X, slug, step, goal, rules, ev, top):
    """What a module on duty for this step answers; `step` names one visit to one step, so the next visit starts it afresh."""
    name = ev["hook_event_name"]
    rule = forbidden(rules, ev, top) if name == "PreToolUse" else ""
    r = stop_with(name, "Permission rule: " + rule) if rule else ask(X, ev, top)
    # a session starts and a person speaks before the step does, so what X does then, it does as its step begins
    book = kit.load(top, f"during-{slug}.json")
    if name in ("PreToolUse", "PostToolUse") and book.get("step") != step:
        base = {k: v for k, v in ev.items() if not k.startswith("tool_")}
        first = [ask(X, {**base, "hook_event_name": "SessionStart", "source": "startup"}, top), ask(X, {**base, "hook_event_name": "UserPromptSubmit", "prompt": goal}, top)]
        words = "\n".join(dict.fromkeys(x["words"] for x in first if x["words"]))
        if r["v"] != "stop" or not words: kit.save(top, f"during-{slug}.json", {"step": step}); r = join(name, r, note(name, words)) if words else r
    return r


def during(X, slug, blocks, rules=()):
    ev = kit.event()
    try:
        top = kit.root(ev)
        step, goal = step_now(top, blocks)
        if not step: return
        r = on_duty(X, slug, step, goal, rules, ev, top)
    except Exception as e:
        kit.swallowed(ev, e); return
    sys.stdout.write(r["out"]); sys.stderr.write(r["err"])
    sys.exit(r["code"])


def main(kind, n, A, B, name):
    ev = kit.event()
    try:
        top, book = kit.root(ev), f"hybrid-{name}.json"
        st = kit.load(top, book)
        if st.get("session") != ev.get("session_id"): st = {"session": ev.get("session_id"), "n": 0, "a": 0, "b": 0, "said": []}
        r = mix(kind, n, A, B, ev, st, top)
        kit.save(top, book, st)
    except Exception as e:
        kit.swallowed(ev, e); return
    sys.stdout.write(r["out"]); sys.stderr.write(r["err"])
    sys.exit(r["code"])
