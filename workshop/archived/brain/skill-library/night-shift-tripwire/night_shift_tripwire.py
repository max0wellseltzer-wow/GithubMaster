"""night_shift_tripwire - an error budget for unsupervised "keep going" runs (backs the night-shift-tripwire skill).

Mining layer 11 (2026-10-16): the tool-error rate during long autonomous stretches is about twice the supervised rate
(07-10 UTC 6.4-8.3% vs 0.5-1.5% while Max is typing). Retrying costs little directly. The cost comes later: follow-up
commits, errata and "keep going" nudges. The tripwire keeps a per-session budget (default 5 tool errors in 30
minutes) that only counts once no Max prompt has arrived for 30+ minutes. When the budget is spent it blocks once
(exit 2, message to Claude): stop the chain step, write the triage note, and resume with the fix instead of the
same shape.

Hook use (NOT installed by this tool; see SKILL.md):
    UserPromptSubmit:  python night_shift_tripwire.py hook --state-dir DIR      (marks Max present)
    PostToolUse / PostToolUseFailure:  python night_shift_tripwire.py hook --state-dir DIR
Offline use:
    python night_shift_tripwire.py triage --state-dir DIR --session ID           # one-screen note of recent errors
    python night_shift_tripwire.py replay errors.tsv [--prompts maxonly.tsv] [--budget 5 --window 30]
    python night_shift_tripwire.py --selftest
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

BUDGET, WINDOW_MIN, QUIET_MIN = 5, 30, 30

# cause class -> (regex over the error text, skill that answers it). First match wins. From the layer 9 table.
CAUSES = [
    ("guard: destructive delete", r"destructive command|recursive or forced delete", "guard-respect"),
    ("guard: secret-looking write", r"secret|credential|api[_ ]?key", "guard-respect / fake-secret-sentinels"),
    ("guard: protected path or checkout", r"protected path|checkout .* --|discard", "guard-respect / branch-file-copy"),
    ("escape-proof: backslashes in heredoc", r"escape-proof|backslash sequence", "escape-proof (use Write)"),
    ("harness: foreground sleep", r"sleep.*(block|not allowed)|use Monitor", "long-job"),
    ("classifier denial", r"classifier|auto mode|permission denied by", "question-not-ruling (ask, do not reroute)"),
    ("guard: other block", r"tv-guard|hook error", "guard-respect"),
    ("Max declined the tool call", r"doesn't want to proceed", "stop and ask - never retry a declined call"),
    ("edit protocol: read first / stale read", r"not been read yet|modified since read|No changes to make",
     "Read the file again, then Edit"),
    ("lint before check", r"fixable with the `--fix`|Import block is un-sorted|ruff", "land-a-change (ruff first)"),
    ("windows path / cwd", r"cannot find path|no such file|not recognized|filename .* too long|WinError",
     "windows-gotchas"),
    ("timeout", r"timed out|timeout", "long-job / measure-first"),
    ("test or check failed", r"FAILED|AssertionError|CHECK_ALL FAILED|Traceback", "doubt-mind / plant-the-bug"),
]


def classify(text: str) -> tuple:
    for name, pat, skill in CAUSES:
        if re.search(pat, text or "", re.I):
            return name, skill
    return "unclassified", "triage by hand"


def is_error(event: dict) -> bool:
    if event.get("hook_event_name") == "PostToolUseFailure":
        return True
    resp = event.get("tool_response")
    if isinstance(resp, dict):
        return bool(resp.get("is_error") or resp.get("error") or resp.get("interrupted"))
    if isinstance(resp, str):
        return resp.lstrip().startswith(("Error", "<tool_use_error>")) or "hook error" in resp[:200]
    return False


def _state_path(state_dir: Path, session: str) -> Path:
    safe = re.sub(r"[^A-Za-z0-9_-]", "_", session or "nosession")[:80]
    return Path(state_dir) / f"tripwire_{safe}.json"


def load_state(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"last_prompt": None, "errors": [], "tripped_at": None}


def step(state: dict, event: dict, now: float, budget=BUDGET, window=WINDOW_MIN, quiet=QUIET_MIN) -> tuple:
    """Pure core: (new_state, exit_code, message). exit 2 = block once and tell Claude to triage."""
    st = {"last_prompt": state.get("last_prompt"), "errors": list(state.get("errors", [])),
          "tripped_at": state.get("tripped_at")}
    if event.get("hook_event_name") == "UserPromptSubmit":
        st["last_prompt"] = now
        st["errors"], st["tripped_at"] = [], None
        return st, 0, ""
    if not is_error(event):
        return st, 0, ""
    resp = event.get("tool_response") or event.get("error") or ""
    text = resp if isinstance(resp, str) else json.dumps(resp)[:400]
    st["errors"].append({"t": now, "tool": event.get("tool_name", "?"), "text": text[:300]})
    st["errors"] = [e for e in st["errors"] if now - e["t"] <= window * 60]
    unsupervised = st["last_prompt"] is None or now - st["last_prompt"] >= quiet * 60
    recently_tripped = st["tripped_at"] is not None and now - st["tripped_at"] < window * 60
    if unsupervised and len(st["errors"]) >= budget and not recently_tripped:
        st["tripped_at"] = now
        return st, 2, ("night-shift-tripwire: error budget spent - " f"{len(st['errors'])} tool errors in "
                       f"{window} min with no Max prompt for {quiet}+ min. Stop this chain step. Run "
                       "`night_shift_tripwire.py triage`, append its note to the session ledger, fix the cause "
                       "named there, then resume - do not retry the same shape.\n" + triage_note(st["errors"]))
    return st, 0, ""


def triage_note(errors: list) -> str:
    lines = ["| time | tool | cause | answer with |", "|---|---|---|---|"]
    for e in errors[-10:]:
        cause, skill = classify(e["text"])
        when = datetime.fromtimestamp(e["t"]).strftime("%H:%M")
        lines.append(f"| {when} | {e['tool']} | {cause} | {skill} |")
    return "\n".join(lines)


def hook(argv) -> int:
    sd = Path(argv[argv.index("--state-dir") + 1]) if "--state-dir" in argv else Path(tempfile.gettempdir())
    try:
        event = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        return 0                                   # never break the session on a malformed event
    path = _state_path(sd, event.get("session_id", ""))
    st, code, msg = step(load_state(path), event, time.time())
    try:
        sd.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(st), encoding="utf-8")
    except OSError:
        return 0
    if code:
        sys.stderr.write(msg + "\n")
    return code


def replay(rows: list, budget=BUDGET, window=WINDOW_MIN) -> list:
    """rows: (session, epoch seconds, text) sorted by time; text None = a Max prompt (UserPromptSubmit).
    Without prompt rows every stretch counts as unsupervised (an upper bound)."""
    trips, states = [], {}
    for sess, t, text in rows:
        ev = ({"hook_event_name": "UserPromptSubmit"} if text is None
              else {"tool_response": {"is_error": True, "error": text}})
        st, code, _ = step(states.get(sess, {}), ev, t, budget, window)
        states[sess] = st
        if code:
            trips.append((sess, t))
    return trips


def _selftest() -> bool:
    ok = {}
    t0 = 1_000_000.0
    err = {"hook_event_name": "PostToolUse", "tool_name": "Bash",
           "tool_response": {"is_error": True, "error": "blocked: destructive command (recursive or forced delete)"}}
    good = {"hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_response": {"stdout": "ok"}}
    st, code, _ = step({}, good, t0)
    ok["a benign tool result exits 0 and records nothing"] = code == 0 and st["errors"] == []
    st, codes = {}, []
    for i in range(5):
        st, c, msg = step(st, err, t0 + i * 60)
        codes.append(c)
    ok["the 5th error in 30 min with no Max prompt exits 2 (blocks once)"] = codes == [0, 0, 0, 0, 2]
    ok["the block message carries the triage table and the answering skill"] = "guard-respect" in msg
    st2, c2, _ = step(st, err, t0 + 6 * 60)
    ok["it does not block again inside the same window"] = c2 == 0
    sp = {"last_prompt": t0 - 5 * 60, "errors": [], "tripped_at": None}
    cs = []
    for i in range(8):
        sp, c, _ = step(sp, err, t0 + i * 30)
        cs.append(c)
    ok["while Max is present (prompt 5 min ago) it never trips"] = cs == [0] * 8
    sw = {}
    cw = []
    for i in range(6):
        sw, c, _ = step(sw, err, t0 + i * 20 * 60)      # one error every 20 min: never 5 inside 30 min
        cw.append(c)
    ok["errors spread wider than the window do not trip"] = cw == [0] * 6
    sp2, c, _ = step(st, {"hook_event_name": "UserPromptSubmit"}, t0 + 7 * 60)
    ok["a Max prompt resets the count"] = c == 0 and sp2["errors"] == [] and sp2["last_prompt"] == t0 + 7 * 60
    ok["PostToolUseFailure counts as an error"] = is_error({"hook_event_name": "PostToolUseFailure"})
    ok["a string result starting with Error counts; plain output does not"] = (
        is_error({"tool_response": "Error: no such file"}) and not is_error({"tool_response": "all good"}))
    ok["classify maps the layer-9 causes to their skills"] = (
        classify("PreToolUse:Bash hook error: blocked: destructive command")[1] == "guard-respect"
        and classify("escape-proof: heredoc carries a backslash sequence")[0].startswith("escape-proof")
        and classify("Blocked: foreground sleep. Use Monitor")[1] == "long-job"
        and classify("something odd")[0] == "unclassified")
    trips = replay([("s", t0 + i * 60, "x") for i in range(12)])
    ok["replay: 12 errors one per minute trip once per 30-min window"] = len(trips) == 1
    sup = replay([("s", t0, None)] + [("s", t0 + 60 + i * 60, "x") for i in range(12)])
    ok["replay: a Max prompt just before the burst means no trip"] = sup == []
    import io
    d = Path(tempfile.mkdtemp(prefix="tripwire_"))
    old_in, old_err = sys.stdin, sys.stderr
    try:
        codes = []
        for _ in range(5):
            sys.stdin = io.StringIO(json.dumps(dict(err, session_id="abc")))
            sys.stderr = io.StringIO()
            codes.append(hook(["hook", "--state-dir", str(d)]))
        sys.stdin = io.StringIO("not json")
        bad = hook(["hook", "--state-dir", str(d)])
    finally:
        sys.stdin, sys.stderr = old_in, old_err
    ok["hook end to end: state persists across calls, 5th exits 2"] = codes == [0, 0, 0, 0, 2]
    ok["a malformed event exits 0 (never breaks the session)"] = bad == 0
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] == "hook":
        return hook(argv)
    if argv[0] == "triage":
        sd = Path(argv[argv.index("--state-dir") + 1]) if "--state-dir" in argv else Path(tempfile.gettempdir())
        sess = argv[argv.index("--session") + 1] if "--session" in argv else ""
        st = load_state(_state_path(sd, sess))
        print(triage_note(st["errors"]) if st["errors"] else "no recent errors recorded")
        return 0
    if argv[0] == "replay":
        budget = int(argv[argv.index("--budget") + 1]) if "--budget" in argv else BUDGET
        window = int(argv[argv.index("--window") + 1]) if "--window" in argv else WINDOW_MIN
        rows, classes = [], {}
        for line in Path(argv[1]).read_text(encoding="utf-8", errors="replace").splitlines():
            p = line.split("\t")
            if len(p) < 6 or not p[3][:4].isdigit():
                continue
            t = datetime.fromisoformat(p[3][:19]).timestamp()
            rows.append((p[1], t, p[5]))
            c = classify(p[5])[0]
            classes[c] = classes.get(c, 0) + 1
        n_err = len(rows)
        if "--prompts" in argv:                    # session TAB idx TAB iso-time TAB kind TAB prompt text
            for line in Path(argv[argv.index("--prompts") + 1]).read_text(encoding="utf-8",
                                                                          errors="replace").splitlines():
                p = line.split("\t")
                if len(p) >= 3 and p[2][:4].isdigit():
                    rows.append((p[0], datetime.fromisoformat(p[2][:19]).timestamp(), None))
        rows.sort(key=lambda r: (r[1], r[2] is not None))
        trips = replay(rows, budget, window)
        mode = "Max prompts mark supervision" if "--prompts" in argv else "unsupervised assumed"
        print(f"{n_err} errors, {len(trips)} trips at budget {budget}/{window} min ({mode})")
        for s, t in trips[:20]:
            print(f"  {s} {datetime.fromtimestamp(t).isoformat(timespec='minutes')}")
        print("causes: " + ", ".join(f"{k} {v}" for k, v in sorted(classes.items(), key=lambda x: -x[1])))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
