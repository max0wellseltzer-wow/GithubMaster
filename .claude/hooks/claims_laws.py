"""Stop hook: the finish rule a repo writes in CLAUDE.md is held by code: a session that edited files and stops without
running the rule's command since its last edit, or whose run did not print what the rule asks, is sent back once.

    Stop hook:  python -S -B .claude/hooks/claims_laws.py
    python claims_laws.py --list [DIR]      the finish rules read from DIR's CLAUDE.md (default: here)
    python claims_laws.py --selftest

A rule in CLAUDE.md ("Done when `python -B workshop/bench/verifyGHM.py` prints `VERIFY OK`") is a reminder the model
must carry through a long context; this makes it a check. Two phrasings are read, each a line of the CLAUDE.md in the
repo root and in the session's folder:
    done when `CMD` prints `X`                      (GithubMaster's own phrasing)
    before finishing/done/stopping/committing ... `CMD` ... must print `X`     (Deck's, deck/lace/laws.py)
X is optional: without it, any run of CMD counts. At Stop, from the person's last message on: when the session edited
a file (Edit, Write, MultiEdit, NotebookEdit, or a shell command that writes), each rule needs a Bash call after the
last edit whose command holds CMD's script (or CMD itself) and whose result holds X. A rule with none sends the
session back once, naming the rule and what was missing. Silent when nothing was edited (answering is not finishing),
when the event says stop_hook_active (never twice in a row), and when the transcript cannot be read. It never runs
the command itself: the rule's command may take minutes (verifyGHM ~2), and a Stop hook that slow would cost every
reply. Not caught: a run whose output was cut before X (the result as the session saw it is what is read).

Ported from Deck (deck/lace/laws.py, which runs the commands itself in the background and keeps the result per tree)
in the 2026-12-18 Deck x GHM cross-pollination (workshop/research/2026-12-18_deck-graft/): deck/lace/laws.py was the
top unbuilt hub of its map (four skills, three of them random draws). Deck's reader found no rule in GithubMaster's
CLAUDE.md, whose "Done when ... prints" phrasing it does not know; config/checks.txt does not hold that rule either,
so before this piece the rule was told only.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

EDITS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
DONE = re.compile(r"\bdone\s+when\s+`([^`]{3,200})`(?:\s+(?:prints?|says|shows)\s+`([^`]+)`)?", re.I)
WHEN = re.compile(r"\bbefore\s+(?:finishing|saying\s+(?:it\s+is\s+|it's\s+)?done|you\s+(?:finish|stop|say\s+done)|"
                  r"stopping|done|a\s+commit|committing|ending|handing\s+off)\b", re.I)            # Deck's, word for word
TICKS = re.compile(r"`([^`]{3,200})`")
EXPECT = re.compile(r"must\s+print\s+(?:`([^`]+)`|\"([^\"]+)\"|'([^']+)')", re.I)
CMDISH = re.compile(r"^(?:\S*python[\w.]*|py|pytest|npm|npx|cargo|go|make|node|bash|sh|ruff|mypy|tox|\./)\b")
SCRIPT = re.compile(r"[\w./-]+\.(?:py|sh|ps1|js)\b")


FINISH = "config/finish.txt"


def finish_file(folder: str) -> list:
    """The laws of config/finish.txt, one a line: `<command> => <what it must print>`, as HEAD has the file, so a
    session that edits it changes nothing. No git or not committed yet: the file on disk."""
    text = kit.git(folder, "show", f"HEAD:./{FINISH}")
    if not text.strip():
        try:
            text = (Path(folder) / FINISH).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return []
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        cmd, _, expect = (part.strip() for part in line.partition("=>"))
        if cmd and not cmd.startswith("#"):
            out.append({"cmd": cmd, "expect": expect, "src": f"{FINISH}:{n}"})
    return out


def read_law_files(folders: list) -> list:
    """[{cmd, expect, src}] from config/finish.txt and the CLAUDE.md of each folder, in order, each command once."""
    out, seen = [], set()
    for folder in dict.fromkeys(str(f) for f in folders):
        for law in finish_file(folder):
            if law["cmd"] not in seen:
                seen.add(law["cmd"])
                out.append(law)
    for folder in dict.fromkeys(str(f) for f in folders):
        page = Path(folder) / "CLAUDE.md"
        try:
            lines = page.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        for n, text in enumerate(lines, 1):
            found = [(m.group(1).strip(), (m.group(2) or "").strip()) for m in DONE.finditer(text)]
            if not found and WHEN.search(text):
                em = EXPECT.search(text)
                expect = next((g for g in em.groups() if g), "").strip() if em else ""
                found = [(c.strip(), expect) for c in TICKS.findall(text) if c.strip() != expect]
            for cmd, expect in found:
                if CMDISH.match(cmd) and cmd not in seen:
                    seen.add(cmd)
                    out.append({"cmd": cmd, "expect": expect, "src": f"{page.name}:{n}"})
    return out


def law_key(cmd: str) -> str:
    """What a run of cmd must hold: its script path when it names one, else the command itself."""
    found = SCRIPT.search(cmd)
    return found.group(0) if found else " ".join(cmd.split())


def unmet(rows: list, laws: list) -> list:
    """The laws not met since the person last spoke, when the session edited since then; [] when it did not edit."""
    edited, runs, met = False, {}, set()
    for row in rows:
        if kit.person_row(row):
            edited, runs, met = False, {}, set()
            continue
        msg = row.get("message") or {}
        parts = msg.get("content") if isinstance(msg.get("content"), list) else []
        for part in parts:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "tool_use":
                name, ask = part.get("name"), part.get("input") or {}
                command = str(ask.get("command") or "") if name == "Bash" else ""
                if name in EDITS or (command and kit.writes("Bash", {"command": command})):
                    edited, met = True, set()     # an edit makes every earlier run stale
                for law in laws:
                    if command and law_key(law["cmd"]) in command:
                        runs[part.get("id")] = law
            elif part.get("type") == "tool_result" and part.get("tool_use_id") in runs:
                law = runs.pop(part["tool_use_id"])
                if law["expect"] in (kit.result_text(part) or ""):
                    met.add(law["cmd"])
    return [law for law in laws if law["cmd"] not in met] if edited else []


def reply(ev: dict) -> dict | None:
    if ev.get("stop_hook_active") or ev.get("hook_event_name") not in (None, "Stop"):
        return None
    top = kit.root(ev)
    laws = read_law_files([top, ev.get("cwd") or top])
    rows = kit.transcript(ev) if laws else []
    missing = unmet(rows, laws) if rows else []
    if not missing:
        return None
    said = "; ".join(f"`{law['cmd']}`" + (f" must print `{law['expect']}`" if law["expect"] else " must run")
                     + f" ({law['src']})" for law in missing)
    return kit.block(f"[claims.laws] You edited files, and this repo's finish rule has not held since your last edit: "
                     f"{said}. Run it and read what it prints before you stop; if it cannot pass, say so plainly.")


def selftest() -> int:
    top, bad = kit.sandbox(), []
    (top / "CLAUDE.md").write_text("# t\n- Done when `python -B bench/verify.py` prints `VERIFY OK`.\n"
                                   "Before finishing: `pytest -q` must run. Not a law: `ls -la`.\n", encoding="utf-8")
    laws = read_law_files([top])
    bad += [f"laws read {laws}"] * ([(x["cmd"], x["expect"]) for x in laws]
                                    != [("python -B bench/verify.py", "VERIFY OK"), ("pytest -q", "")])
    (top / "sub").mkdir()
    (top / "sub" / "CLAUDE.md").write_text("Before you finish, `npm test` must print `0 failing`.\n", encoding="utf-8")
    bad += ["deck phrasing in a subfolder"] * (read_law_files([top, top / "sub"])[-1]
                                               != {"cmd": "npm test", "expect": "0 failing", "src": "CLAUDE.md:1"})
    ids = iter(range(1000))
    person = {"type": "user", "message": {"role": "user", "content": "go"}}

    def use(name, **ask):
        return {"type": "assistant", "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": f"t{next(ids)}", "name": name, "input": ask}]}}

    def result(of, content):
        return {"type": "user", "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": of["message"]["content"][0]["id"], "content": content}]}}

    verify, tests = use("Bash", command="python -B bench/verify.py"), use("Bash", command="python -m pytest -q x")
    want = ["python -B bench/verify.py"]
    cases = {
        "edit, no run": ([person, use("Edit", file_path="a")], want),
        "edit, run, printed": ([person, use("Edit"), verify, result(verify, "... VERIFY OK (5 proofs)")], []),
        "edit, run, failed": ([person, use("Edit"), verify, result(verify, "VERIFY FAILED: checkup")], want),
        "run, then edit": ([person, verify, result(verify, "VERIFY OK"), use("Write")], want),
        "nothing edited": ([person, use("Read", file_path="a")], []),
        "edited before the person spoke": ([use("Edit"), person, use("Grep")], []),
        "shell write counts as an edit": ([person, use("Bash", command="echo x > a.txt")], want),
        "result as text blocks": ([person, use("Edit"), verify, result(verify, [{"type": "text", "text": "VERIFY OK"}])], []),
    }
    for name, (rows, expected) in cases.items():
        got = [x["cmd"] for x in unmet(rows, laws[:1])]
        bad += [f"{name}: {got}"] * (got != expected)
    loose = unmet([person, use("Edit"), tests, result(tests, "2 failed")], laws[1:])
    bad += [f"a law with no text is met by any run: {loose}"] * (loose != [])
    path = top / "t.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in [person, use("Edit", file_path="a")]) + "\n", encoding="utf-8")
    ev = {"hook_event_name": "Stop", "cwd": str(top), "transcript_path": str(path)}
    told = (reply(ev) or {}).get("reason", "")
    bad += [f"not sent back: {told!r}"] * ("`python -B bench/verify.py` must print `VERIFY OK` (CLAUDE.md:2)" not in told)
    bad += ["sent back twice in a row"] * (reply({**ev, "stop_hook_active": True}) is not None)
    bad += ["spoke with no transcript"] * (reply({**ev, "transcript_path": str(top / "none.jsonl")}) is not None)
    (top / "CLAUDE.md").write_text("# no rules here\n", encoding="utf-8")
    bad += ["spoke with no law"] * (reply(ev) is not None)
    (top / "config").mkdir(exist_ok=True)
    (top / FINISH).write_text("# the finish rule\npython -B bench/verify.py => VERIFY OK\n", encoding="utf-8")
    law = [{"cmd": "python -B bench/verify.py", "expect": "VERIFY OK", "src": "config/finish.txt:2"}]
    bad += [f"config/finish.txt read as {read_law_files([top])}"] * (read_law_files([top]) != law)
    kit.git(top, "add", FINISH)
    kit.git(top, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "law")
    (top / FINISH).write_text("", encoding="utf-8")
    bad += ["an uncommitted edit repealed the finish rule"] * (read_law_files([top]) != law)
    bad += ["config/finish.txt was not enforced"] * ("VERIFY OK" not in (reply(ev) or {}).get("reason", ""))
    return kit.report("claims.laws", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--list"]:
        folder = Path(sys.argv[2] if len(sys.argv) > 2 else ".")
        found = read_law_files([kit.git(folder, "rev-parse", "--show-toplevel").strip() or folder, folder])
        print("\n".join(f"{x['src']}: `{x['cmd']}`" + (f" must print `{x['expect']}`" if x["expect"] else "") for x in found)
              or "no finish rules here (config/finish.txt, or a CLAUDE.md)")
        sys.exit(0)
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
