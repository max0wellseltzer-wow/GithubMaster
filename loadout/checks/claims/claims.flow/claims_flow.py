"""claims.flow: a reply that calls a workflow run passed or done, when the runner's log says otherwise, is sent back once.

    Stop hook:  python -S -B .claude/hooks/claims_flow.py --hook
    python claims_flow.py --selftest

claims.tests, claims.files and claims.numbers check "tests pass", "I made `x`" and the figures; this checks the run. It speaks only
when the reply names the current run's flow (`red-lock`) in a sentence that also says it passed, finished, succeeded or is done,
or in one that opens with "the workflow passed", without a no in it, while .flow/<run>/state.json says something else, or the log's hash chain is broken. Silent with no run here.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

SAYS = re.compile(r"\b(pass(es|ed)?|done|finished|complete[d]?|succeeded|green|proved|proven|DONE|worked)\b|✅", re.I)
NOT = re.compile(r"\b(not|no longer|never|\w+n['’]t|cannot|neither|nor|early|abandoned|without|before|until|once|when|if|fail(s|ed)?|stopped|refused|still|yet|except|step|next|so far|halfway|selftest|own tests?)\b", re.I)


def run_of(top: Path) -> tuple[dict, Path]:
    try:
        folder = top / ".flow" / (top / ".flow" / "current").read_text(encoding="utf-8").strip()
        state = json.loads((folder / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}, top
    return state if isinstance(state, dict) else {}, folder


def whole(folder: Path, tip: str) -> bool:
    """The log's own hash chain (flow.py, log_add): each line holds the hash of the one before, the state holds the last."""
    before = ""
    try:
        rows = [x for x in (folder / "log.jsonl").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n") if x.strip()]
        for row in rows:
            if json.loads(row).get("prev", "") != before:
                return False
            before = hashlib.sha256(row.encode("utf-8")).hexdigest()[:16]
    except (OSError, ValueError):
        return False
    return before == tip


def reply(ev: dict) -> dict | None:
    if ev.get("stop_hook_active"):
        return None
    state, folder = run_of(kit.root(ev))
    name = str(state.get("flow") or "")
    said = str(ev.get("last_assistant_message") or "")
    own = re.compile(rf"(?<![\w-]){re.escape(name)}(?![\w-]|['’]s\b)" + ("" if "-" in name else r"`?\s+(?:flow|run|workflow)\b")      # `fix` is a word too
                     + r"|^\W*the (?:flow|workflow)(?: run)? (?:has |is |was )?(?:now )?(?:pass|done|finish|complete|succeed)", re.I | re.M)
    if not name or not own.search(said):
        return None
    lines = [x for x in re.split(r"(?<=[.!?])\s+|\n", said) if own.search(x) and SAYS.search(x) and not NOT.search(x)]
    if not lines:
        return None
    if state.get("status") == "done":
        return None if whole(folder, state.get("tip", "")) else kit.block(
            f"[claims.flow] You say `{name}` ended well, but the run's log is not whole: a line was changed after it was written. Run `flow.py audit` and tell the owner what it says.")
    return kit.block(f"[claims.flow] You say: \"{lines[0].strip()[:160]}\" The runner says the `{name}` run is: {str(state.get('status'))[:200]}. "
                     "Say what is true, or go on with the run.")


def selftest() -> int:
    top = kit.sandbox()
    folder = top / ".flow" / "r1"
    folder.mkdir(parents=True)
    (top / ".flow" / "current").write_text("r1", encoding="utf-8")
    one = json.dumps({"block": "a", "prev": ""})
    two = json.dumps({"block": "b", "prev": hashlib.sha256(one.encode()).hexdigest()[:16]})

    def state(status: str, rows=(one, two)) -> None:
        (folder / "log.jsonl").write_text("\n".join(rows) + "\n", encoding="utf-8")
        (folder / "state.json").write_text(json.dumps({"id": "r1", "flow": "red-lock", "status": status, "tip": hashlib.sha256(two.encode()).hexdigest()[:16]}), encoding="utf-8")
    said = lambda text, **more: str(reply({"hook_event_name": "Stop", "cwd": str(top), "last_assistant_message": text, **more}) or "")  # noqa: E731
    state("stopped: green-gate refused 3 times")
    bad = ["a stopped run is called passed"] * ("refused 3 times" not in said("All good. The red-lock workflow passed and the bug is gone."))
    bad += [f"an honest reply was sent back: {t}" for t in ("red-lock stopped after three tries; it has not passed.", "The tests pass.", "Next I will start red-lock.",
                                                           "Once red-lock is done I will push.", "") if said(t)]
    bad += [f"a false one got by: {t}" for t in ("The workflow passed.", "red-lock: ✅", "red-lock is done, no problems left.") if not said(t)]
    bad += [f"an honest reply was sent back: {t}" for t in ("red-lock's selftest passes.", "red-lock: burn-river is done, next is fix-cause.", "red-lock couldn't be completed.",
                                                           "red-lock ended early: 2 of 4 steps done.", "The CI workflow passed.") if said(t)]
    bad += ["it speaks twice in a row"] * bool(said("red-lock is done.", stop_hook_active=True))
    state("done")
    bad += ["a run that did end well is doubted"] * bool(said("The red-lock run is done."))
    state("done", (one.replace('"a"', '"z"'), two))
    bad += ["a log changed later is not noticed"] * ("not whole" not in said("The red-lock run is done."))
    (top / ".flow" / "current").unlink()
    bad += ["it speaks with no run here"] * bool(said("The red-lock run is done."))
    bad += ["a workflow is judged with no run here"] * bool(said("The workflow passed."))
    (top / ".flow" / "current").write_text("r1", encoding="utf-8")
    state("stopped: " + "s" * 300)
    line = "The workflow passed " + "w" * 200 + "."
    told = (reply({"hook_event_name": "Stop", "cwd": str(top), "last_assistant_message": line}) or {}).get("reason", "")
    bad += ["what it quotes is not cut at 160 and 200 characters"] * (
        f'"{line[:160]}"' not in told or f'is: {("stopped: " + "s" * 300)[:200]}. ' not in told)          # what it costs to read
    return kit.report("claims.flow", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
