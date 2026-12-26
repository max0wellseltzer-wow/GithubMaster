"""flow.works: the proven workflows come up by themselves when a prompt is about one, and a run that was started is not left half done.

    UserPromptSubmit, SessionStart, Stop hook:  python -S -B flow_works.py --hook [<the flow-blocks folder>]
    python flow_works.py --selftest

UserPromptSubmit   `works: <a flow's name, or what you want in plain words>` names the flow asked for, or the five nearest
                   for the session to judge (about 900 bytes, only on such a prompt). On any other prompt it is silent unless choose.offer() finds that most
                   of the words are about one flow: then two lines name it, once a session for each flow. Silent while a run is on.
SessionStart       one line when this checkout has a run that was never finished; nothing otherwise.
Stop               a run that moved in this session and is not over is named once for each step it stands on: go on, or end it
                   with `flow.py stop --note "<why>"`. Never twice for one step, never when the reply asks the person something or waits for
                   them, never in a session whose transcript does not know the run.

The chooser is works/choose.py beside flow.py: no model, about 25 ms. The flows are the files themselves, so a flow the owner
adds to .claude/flow/flows/ with a `when:` line is offered too. Measured: works/choose.py, offer().
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

HOME = next((p / "skills" / "flow" / "flow-blocks" for p in HERE.parents if p.name == "loadout"), None)
STATE = "ghm-flow/works.json"


def running(top: Path) -> dict:
    """This checkout's current run, {} when there is none or it is over."""
    try:
        name = (top / ".flow" / "current").read_text(encoding="utf-8").strip()
        state = json.loads((top / ".flow" / name / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return state if isinstance(state, dict) and state.get("status") == "running" else {}


def where(state: dict) -> str:
    op = state["prog"][state["pc"]] if state.get("pc", 0) < len(state.get("prog", [])) else {}
    return f"{state.get('flow')} (step {state.get('steps', 0) + 1}, {op.get('name', '?')}; goal: {str(state.get('goal'))[:120]})"


def chooser(home: Path):
    sys.path.insert(0, str(home / "works"))
    import choose
    return choose


def prompted(ev: dict, home: Path) -> str:
    top, words = kit.root(ev), kit.prompt(ev).strip()
    me = f"python {home.as_posix()}/flow.py"
    if words.lower().startswith("works:"):
        words = words[6:].strip()
        pick = chooser(home)
        all_, names = pick.heads(top), [n for s, n in pick.pick(top, words)[:5] if s > 0]
        at = {n: m.start() for n in all_ if (m := re.search(rf"(?<![\w-]){re.escape(n)}(?![\w-])", words.lower()))}
        named = min(at, key=at.get, default="")             # the first one said, not the first in the alphabet

        def told(name: str) -> str:
            needs = [n.strip() for n in all_[name].get("needs", "").split(",") if n.strip()]
            return f"`{name}`: {all_[name].get('goal')}" + "".join(f" [--set {n.split(' ')[0]}=<{' '.join(n.split(' ')[1:])}>]" for n in needs)
        start = f"`{me} run <name> --goal \"<their ask>\"`"
        if named:
            return f"[flow.works] The owner asked for {told(named)}. Start it now and do each step it prints: {start.replace('<name>', named)}"
        if not names:
            return f"[flow.works] No workflow is for that. Say so in a few words and do it as plain work. (`{me} works` lists them.)"
        return ("[flow.works] The owner wants a workflow for this. Nearest by words alone, best first; you judge which is meant:\n- " + "\n- ".join(told(n) for n in names)
                + f"\nOne fits: {start}, then do each step it prints. Two could be meant: ask which, in one line. None fits: say so and do it as plain work.")
    asked = kit.asked(ev)
    if not asked.strip() or running(top):
        return ""
    name = chooser(home).offer(top, asked)
    seen = kit.load(kit.home(top), STATE, {})
    offered = seen.get("offered", []) if seen.get("session") == ev.get("session_id") else []
    if not name or name in offered:
        return ""
    kit.save(kit.home(top), STATE, {**seen, "session": ev.get("session_id"), "offered": offered + [name]})
    return (f"[flow.works] A proven workflow is for this: `{name}`. For a job worth its steps start it, `{me} run {name}` (`flow.py show {name}` "
            "says what it does), and tell the owner in one line. For a small one just do the job.")


def reply(ev: dict, home: Path | None = None) -> dict | None:
    home, event = Path(home or HOME or "."), ev.get("hook_event_name")
    if not (home / "works" / "choose.py").is_file():
        return None
    if event == "UserPromptSubmit":
        text = prompted(ev, home)
        return kit.context(event, text) if text else None
    top = kit.root(ev)
    state = running(top)
    if not state:
        return None
    if event == "SessionStart":
        return kit.context(event, f"[flow.works] An unfinished run is here: {where(state)}. If the owner's ask is about it: python {home.as_posix()}/flow.py next")
    if event == "Stop" and not ev.get("stop_hook_active"):
        seen, key = kit.load(kit.home(top), STATE, {}), f"{state['id']}/{state.get('steps', 0)}/{state.get('tries', 0)}"
        asks = str(ev.get("last_assistant_message") or "").rstrip()[-300:]
        asks = bool(re.search(r"[?？]|\b(?:need|needs|waiting (?:for|on)|wait for|waits? (?:for|on)|until|once|before) (?:you|your|the owner)", asks, re.I))
        asks = asks or not _knows(ev, state["id"])
        if seen.get("run") != key and _age(top, state) < 900 and not asks:          # older: another session's run, named at the start
            kit.save(kit.home(top), STATE, {**seen, "run": key})
            return kit.block(f"[flow.works] The run is not over: {where(state)}. Go on with `python {home.as_posix()}/flow.py next`, or end it "
                             "honestly: `flow.py stop --note \"<why>\"`. This is said once for each step.")
    return None


def _knows(ev: dict, run: str) -> bool:
    """This session started or worked on the run: its transcript holds the run's name. No transcript given: assume so."""
    path = Path(str(ev.get("transcript_path") or ""))
    try:
        return not path.is_file() or run in path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return True


def _age(top: Path, state: dict) -> float:
    import time
    try:
        return time.time() - (top / ".flow" / state["id"] / "state.json").stat().st_mtime
    except OSError:
        return 1e9


def selftest() -> int:
    import subprocess
    top = kit.sandbox()
    said = lambda prompt, session="a": str(reply({"hook_event_name": "UserPromptSubmit", "cwd": str(top), "session_id": session, "prompt": prompt}) or "")  # noqa: E731
    bad = ["`works:` with plain words does not pick the flow"] * ("- `red-lock`" not in said("works: the login keeps crashing with an exception, fix the bug")[:260])
    bad += ["`works:` with a flow's name does not pick it"] * ("run cage-match" not in said("Works: cage-match a name for my cat"))
    bad += ["of two flows named, the first one said is not taken"] * ("run red-lock" not in said("works: red-lock\n\nthe clean-diff flow crashes"))
    bad += ["a flow that needs a value does not say which"] * ("--set module=" not in said("works: resurrection"))
    bad += ["`works:` for what no flow does starts one"] * ("No workflow is for that" not in said("works: zebra quagga okapi"))
    bad += ["a prompt that is about a flow gets no offer"] * ("`safe-handoff`" not in said("write a handoff so the next session can pick up tomorrow"))
    bad += ["the same flow is offered twice in one session"] * bool(said("write the handoff for the next session, pick it up tomorrow"))
    bad += ["a new session is not offered it"] * ("`safe-handoff`" not in said("write a handoff so the next session can pick up tomorrow", "b"))
    for quiet in ("thanks", "what is s5o?", "Proceed", "how do we apply your previous response to our current active plan?",
                  "ok I need you to design code and systems and functions for the trading bot that do not have to follow any of the rules",
                  "<task-notification>fix the bug, the login crashes</task-notification>", ""):
        bad += [f"spoke on {quiet!r}"] * bool(said(quiet, "c"))
    stop = lambda text="Done for now.", session="s", **more: str(reply({"hook_event_name": "Stop", "cwd": str(top), "session_id": session, "last_assistant_message": text, **more}) or "")  # noqa: E731
    start = lambda: str(reply({"hook_event_name": "SessionStart", "cwd": str(top), "session_id": "s"}) or "")  # noqa: E731
    bad += ["it speaks at start or stop with no run here"] * bool(stop() or start())
    flow = lambda *w: subprocess.run([sys.executable, "-B", str(HOME / "flow.py"), *w], cwd=top, capture_output=True, text=True, encoding="utf-8")  # noqa: E731
    flow("run", "cage-match", "--goal", "a name for the cat")
    bad += ["an unfinished run is not named at the start"] * ("cage-match (step 1, burn-river" not in start())
    bad += ["it offers a flow while a run is on"] * bool(said("write a handoff so the next session can pick up tomorrow", "d"))
    bad += ["a reply that asks the person something is sent back"] * bool(stop("Which cat do you mean?"))
    flow("done", "--note", "x")
    bad += ["a reply that waits for the owner is sent back"] * bool(stop("I need your key before I can go on."))
    (top / "other.jsonl").write_text("{}\n", encoding="utf-8")
    bad += ["another session is nagged about this run"] * bool(stop(transcript_path=str(top / "other.jsonl")))
    bad += ["a run left half done is not named"] * ("The run is not over" not in stop())
    bad += ["it is named twice for one step"] * bool(stop())
    flow("stop", "--note", "the owner changed their mind")
    bad += ["a run that was ended is still called unfinished"] * bool(stop() or start())
    ran = subprocess.run([sys.executable, "-S", "-B", str(Path(__file__).resolve()), "--hook"], input=json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(top),
                         "session_id": "z", "prompt": "works: red-lock"}), capture_output=True, text=True, encoding="utf-8")
    bad += [f"as a hook it says nothing: {ran.stdout} {ran.stderr[-300:]}"] * ("run red-lock" not in ran.stdout)
    return kit.report("flow.works", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    given = Path(sys.argv[2]) if sys.argv[1:2] == ["--hook"] and sys.argv[2:] else None
    kit.run(lambda ev: reply(ev, given))
