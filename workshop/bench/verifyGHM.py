"""verifyGHM: changed GithubMaster? One command for the eight proofs a change must pass, run side by side.

    gate     config/checks.txt, as the pre-commit hook runs it (check_gate.py --run)
    checkup  workshop/bench/checkupGHM.py: GithubMaster's own parts and whole, `0 faults`
    surface  workshop/bench/surfaceGHM.py: every `ghm` command still prints what CONTRACT.md promises
    noargs   workshop/bench/noargsGHM.py: every *GHM.py and install.py run bare says how to use it, no traceback
    speed    workshop/bench/speedGHM.py: no selftest (timed by the gate's run) and no hook far past its budget in
             workshop/bench/speed/budget.json, the machine's speed calibrated under the same load
    start    benchGHM.py --startgate --budgeted: each preset with a `start_bytes` budget that this machine can apply
             stays within it (hooks, skill and agent descriptions, rules, CLAUDE.md), and its start hooks print the
             same bytes at every start; its line counts the presets measured and the ones it could not apply
    blocks   workshop/bench/blocksGHM.py check: no installed hook reads a file no piece writes when a close name is
             written (a wire cut by a rename or a typo)
    strain   workshop/bench/strainGHM.py: no piece this branch changed is asleep (a tool's old name) or breaks on a huge
             input. Run last and alone: it times hooks

    python -B workshop/bench/verifyGHM.py           one line per proof, then VERIFY OK or VERIFY FAILED: <names>
    python -B workshop/bench/verifyGHM.py --json    the same as one JSON object: {"ok", "proofs": [{"name", "ok",
                                                    "exit", "last", "next", "tail"}], "informs": [{"name", "lines", "next"}]}
    python -B workshop/bench/verifyGHM.py --selftest

Beside the proofs it informs, and never fails, on what manual.py finds: commands and paths GithubMaster's own documents
give that are not there (`note` lines, before the verdict).

It runs at a lower CPU priority (nice 10; GHM_VERIFY_NICE=0 for none), so a commit's gate beside it is served first.
Each proof that failed gets the tail of its output and a `next:` line, what to do about it. Exit 0 all held, 1 not.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROOFS = (
    ("gate", [sys.executable, "-S", "-B", "loadout/checks/gate/gate.base/check_gate.py", "--run"]),
    ("checkup", [sys.executable, "-B", "workshop/bench/checkupGHM.py"]),
    ("surface", [sys.executable, "-B", "workshop/bench/surfaceGHM.py"]),
    ("noargs", [sys.executable, "-B", "workshop/bench/noargsGHM.py"]),
    ("speed", [sys.executable, "-B", "workshop/bench/speedGHM.py", "check"]),   # main() adds --since and --done
    ("start", [sys.executable, "-B", "workshop/bench/benchGHM.py", "--startgate", "--budgeted"]),
    ("blocks", [sys.executable, "-B", "workshop/bench/blocksGHM.py", "check"]),
    ("strain", [sys.executable, "-B", "workshop/bench/strainGHM.py"]),      # last: main() runs it after the others
)
TAIL = 15   # lines of a failed proof's output shown
NEXT = {    # what to do when a proof fails
    "gate": "each `FAILED` line above names a config/checks.txt command: run that one alone, fix what it says "
            "(a selftest: provenGHM.py --quick checks each fix in seconds)",
    "checkup": "each fault line names the file and what is untrue there: fix that file (or the page that says it)",
    "surface": "a ghm command prints something new: on purpose, run surfaceGHM.py update <case> and fix CONTRACT.md; "
               "else fix the code",
    "noargs": "each line names a script that tracebacks, hangs or is silent with no arguments: print its usage lines "
              "and a next step, exit 2",
    "speed": "each SLOW line names a selftest or hook far past its budget: profile it (.claude/skills/profile-first) and "
             "make it fast again; slower on purpose, run speedGHM.py update and say why in the commit",
    "start": "a preset is over its start_bytes, or a start hook prints new bytes at every start: cut what the named "
             "hook or description says, or move a counter or clock out of start text; raise a budget only on purpose",
    "blocks": "each `unfed` or `loose` line names a file one piece reads and nothing writes: put the piece that writes it in "
              "that stack, or mend the name",
    "strain": "EMPTY: make the installer bring its file; ASLEEP: name the tool as Claude Code does today, beside the old name; BREAKS: feed the named hook that shape "
              "(strainGHM.py <piece>) and make it answer within ten seconds",
}

INFORMS = (("manual", [sys.executable, "-B", "workshop/research/2026-12-26_wave-system/manual.py", "gone"],
            "each line is a command or a path a document gives that is not there: mend the document"),)


def run(command: list[str]) -> tuple[int, list[str]]:
    # the gate's checks side by side: GithubMaster's own share nothing (the bench's selftests each use their own temp folders)
    env = {**os.environ, "GHM_GATE_JOBS": os.environ.get("GHM_GATE_JOBS") or "8"}
    done = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    return done.returncode, (done.stdout + done.stderr).strip().splitlines() or ["(no output)"]


def informed(run=run) -> list[dict]:
    """What the tools in INFORMS found, each line one finding. One that breaks says so in a line: never a failed proof."""
    out = []
    for name, command, todo in INFORMS:
        try:
            code, lines = run(command)
        except OSError as gone:
            code, lines = 1, [str(gone)]
        lines = [f"could not look (exit {code}): {lines[-1]}"] if code else [x for x in lines if x != "(no output)"]
        out.append({"name": name, "lines": lines, "next": todo if lines and not code else ""})
    return out


def main(argv: list[str], run=run) -> int:
    # speed reads the selftest times the gate's `benchGHM --selftests` writes during this run, and stops waiting for
    # them once the gate is done (a gate that never ran them leaves speed a note, not a hang)
    since = time.time() - 1
    # yield the CPU, never skip: a commit's gate that a session waits on runs at full priority beside a verify (the two
    # slowed each other into a timeout on 2026-12-18); every proof still runs whole. GHM_VERIFY_NICE=0 turns it off
    if hasattr(os, "nice"):                             # no os.nice on Windows
        try:
            os.nice(int(os.environ.get("GHM_VERIFY_NICE") or "10"))
        except (OSError, ValueError):
            pass
    with tempfile.TemporaryDirectory(prefix="verify-") as tmp:
        done = Path(tmp) / "gate-done"

        def one(proof):
            name, command = proof
            if name == "speed":
                command = command + ["--since", str(since), "--done", str(done)]
            try:
                return run(command)
            finally:
                if name == "gate":
                    done.touch()
        with ThreadPoolExecutor(len(PROOFS)) as pool:
            notes = pool.submit(informed, run)
            results = list(pool.map(one, PROOFS[:-1]))
        results.append(run(PROOFS[-1][1]))
    proofs = [{"name": name, "ok": code == 0, "exit": code, "last": lines[-1],
               "next": "" if code == 0 else NEXT[name], "tail": [] if code == 0 else lines[-TAIL:]}
              for (name, _), (code, lines) in zip(PROOFS, results)]
    failed = [proof["name"] for proof in proofs if not proof["ok"]]
    if "--json" in argv:
        print(json.dumps({"ok": not failed, "proofs": proofs, "informs": notes.result()}, indent=1))
        return 1 if failed else 0
    for proof in proofs:
        print(f"{'ok  ' if proof['ok'] else 'FAIL'}  {proof['name']:8} {proof['last']}")
    for proof in proofs:
        if not proof["ok"]:
            print(f"\n--- {proof['name']} (exit {proof['exit']}), last {len(proof['tail'])} lines:")
            print("\n".join(proof["tail"]))
            print(f"next: {proof['next']}")
    for note in notes.result():
        print(f"note  {note['name']:8} {len(note['lines'])} to look at (informs, fails nothing)")
        print("".join(f"      {line}\n" for line in note["lines"]) + (f"      next: {note['next']}\n" if note["next"] else ""), end="")
    print(f"\nVERIFY FAILED: {', '.join(failed)}" if failed else f"VERIFY OK ({len(PROOFS)} proofs)")
    return 1 if failed else 0


def selftest() -> int:
    """main() with stand-in proofs: what manual.py says is shown and moves no verdict; a failed proof still does."""
    os.environ["GHM_VERIFY_NICE"] = "0"
    bad = []

    def told(argv, manual, gate=0):
        def fake(command):
            words = " ".join(command)
            return manual if "manual.py gone" in words else (gate if "check_gate.py" in words else 0, ["said"])
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = main(argv, fake)
        return code, out.getvalue()
    found = "a.md:3: no x.py   [python x.py]"
    code, text = told([], (0, [found]))
    bad += ["a dead reference is not shown, or changed the verdict"] * (code != 0 or found not in text or not text.endswith(f"\nVERIFY OK ({len(PROOFS)} proofs)\n"))
    code, text = told([], (1, ["Traceback", "broke"]))
    bad += ["a manual.py that broke is not named, or failed verify"] * (code != 0 or "could not look (exit 1): broke" not in text)
    code, text = told([], (0, ["(no output)"]), gate=1)
    bad += ["a failed proof did not fail verify"] * (code != 1 or "VERIFY FAILED: gate" not in text or "0 to look at" not in text)
    code, text = told(["--json"], (0, [found]))
    bad += ["--json lacks the finding"] * (code != 0 or [x["lines"] for x in json.loads(text)["informs"]] != [[found]])
    for item in bad:
        print("  " + item)
    print("VERIFYGHM SELFTEST " + ("FAILED" if bad else "OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else main(sys.argv[1:]))
