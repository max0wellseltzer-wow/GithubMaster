"""Counts ledger rows whose file has changed since the row was written; names the first 3 ids.

    SessionStart (startup), Stop, UserPromptSubmit hook:  python -S -B .claude/hooks/ledger_drift.py --hook
    python ledger_drift.py add ID FILE [CLAIM...]   write the row (or write it again after a re-check): FILE's sha as it is now
    python ledger_drift.py --compare OLD NEW     DROPPED id / CHANGED id fields between two ledger copies; exit 1 on any
    python ledger_drift.py --selftest

Card 109, bred from `ledger.asof` x `drift-anchor-math-session` (symbiogenesis). Reads config/ledger.jsonl (JSON
lines with id, path, sha: the sha1 of the file when the row was written), hashes each path under the checkout,
and says "[drift] N ledger rows rest on changed files: id1, id2, id3". Silent when the ledger is missing, no row
has path and sha, or nothing is stale. A row whose file is gone counts as stale.
Carries the open drifted claims from drift.carry (folded 2026-12-18): a ledger row with claim, file and verdict `drifted`
is appended by the Stop hook to HANDOFF.md under `## Open drift` (once each; nothing if HANDOFF.md is absent) and shown at the
next startup, 300 bytes at most, for as long as the ledger's own row still says `drifted` (until 2026-12-24 a claim marked
ok was shown for ever, because only HANDOFF.md was read). Adds a Stop hook run.
A prompt that asks to be told when a file changes, or to pin a fact, gets one line naming `add`: nothing else writes the rows.
Also counts claims.md pins (`- id=X file=Y sha=8hex`, sha256 prefix) whose file changed or is gone.
Carries dropped/changed rows (--compare) from ledger.refusal and the claims.md pin from lift.stale (folded 2026-12-18).
Cost every session: 0 at start when nothing is stale, about 200 bytes when rows are stale, up to 300 more for carried claims; one run a session and one at Stop.
Measured: not measured. Standard library only; helpers in loadout/kits/hookkit.py.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

LEDGER, HANDOFF = Path("config") / "ledger.jsonl", Path("HANDOFF.md")
HEADING, CAP = "## Open drift", 300
PINS = re.compile(r"\b(?:tell|warn|remind|alert) (?:me|us) (?:if|when|once|whenever) [^.\n]{0,60}(?:[\w-]\.\w+|\b(?:file|code|module))\b[^.\n]{0,20}\bchange[sd]?\b"
                  r"|\bpin (?:this|that|the) (?:fact|claim|number|result|finding)\b", re.I)
PIN = re.compile(r"^- id=(\S+) file=(\S+) sha=([0-9a-f]{8})\s*$", re.M)


def sha(path: Path) -> str:
    try:
        return hashlib.sha1(path.read_bytes()).hexdigest()
    except OSError:
        return ""


def claim_pins(top: Path) -> list:
    """Ids of claims.md pins (`- id=X file=Y sha=8hex`, sha256 prefix) whose file changed or is gone."""
    try:
        text = (top / "claims.md").read_text(encoding="utf-8")
    except OSError:
        return []
    out = []
    for ident, name, pinned in PIN.findall(text):
        try:
            now = hashlib.sha256((top / name).read_bytes()).hexdigest()[:8]
        except OSError:
            now = "missing"
        out += [ident] * (now != pinned)
    return out


def compare(old: list, new: list) -> list:
    """`DROPPED id` / `CHANGED id fields` between two copies of a ledger (JSON lines with an id); order is ignored."""
    def keyed(lines):
        rows = {}
        for text in lines:
            try:
                row = json.loads(text)
                rows[str(row["id"])] = row
            except (ValueError, KeyError, TypeError):
                continue
        return rows
    was, now = keyed(old), keyed(new)
    report = ["DROPPED " + rid for rid in was if rid not in now]
    for rid in was:
        if rid in now and now[rid] != was[rid]:
            diff = sorted(k for k in set(was[rid]) | set(now[rid]) if was[rid].get(k) != now[rid].get(k))
            report.append("CHANGED " + rid + " " + ",".join(diff))
    return report


def stale(top: Path) -> list:
    out = claim_pins(top)
    try:
        lines = (top / LEDGER).read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return out
    for line in lines:
        try:
            row = json.loads(line)
            rel, want, ident = row["path"], row["sha"], row.get("id", "?")
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
        target = (top / str(rel)).resolve()
        if top.resolve() not in target.parents:
            continue                                   # a path outside the checkout is not judged
        out += [str(ident)] * (sha(target) != want)
    return out


def add(top: Path, ident: str, name: str, claim: str = "") -> str:
    """Write the row ID -> FILE with the file's sha as it is now, in place of an older row with that id."""
    target = (top / name).resolve()
    if top.resolve() not in target.parents or not target.is_file():
        raise SystemExit(f"REFUSED: {name} is not a file of this checkout. Nothing was written.")
    row = {"id": ident, "path": target.relative_to(top.resolve()).as_posix(), "sha": sha(target), **({"text": claim} if claim else {})}
    ledger = top / LEDGER
    lines = ledger.read_text(encoding="utf-8-sig").splitlines() if ledger.is_file() else []
    def other(line: str) -> bool:
        try:
            return str(json.loads(line).get("id")) != ident
        except (ValueError, AttributeError):
            return True
    ledger.parent.mkdir(parents=True, exist_ok=True)
    ledger.write_text("\n".join([x for x in lines if x.strip() and other(x)] + [json.dumps(row, ensure_ascii=False)]) + "\n", encoding="utf-8")
    return f"{ident} rests on {row['path']} as it is now; the next session after it changes is told."


def open_claims(top: Path) -> list:
    """`- claim | file | verdict` for each ledger row with claim, file and verdict `drifted` (from drift.carry)."""
    out = []
    try:
        lines = (top / LEDGER).read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return out
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and {"claim", "file", "verdict"} <= row.keys() and row["verdict"] == "drifted":
            out.append(f"- {row['claim']} | {row['file']} | {row['verdict']}")
    return out


def carry(ev: dict) -> None:
    """Stop: append the open drifted claims to HANDOFF.md under `## Open drift`, once each; nothing if HANDOFF.md is absent."""
    where = kit.root(ev) / HANDOFF
    if not where.is_file():
        return
    text = where.read_text(encoding="utf-8", errors="replace")
    fresh = [row for row in open_claims(kit.root(ev)) if row not in text]
    if fresh:
        head = "" if HEADING in text else f"\n{HEADING}\n"
        where.write_text(text.rstrip("\n") + "\n" + head + "\n".join(fresh) + "\n", encoding="utf-8")


def carried(top: Path) -> str:
    """The claims in HANDOFF.md that the ledger still calls drifted, CAP bytes at most."""
    where = top / HANDOFF
    text = where.read_text(encoding="utf-8", errors="replace") if where.is_file() else ""
    rows = [x for x in (text.split(HEADING, 1)[1].split("\n## ", 1)[0].splitlines() if HEADING in text else []) if x.startswith("- ")]
    still = open_claims(top)
    rows = [x for x in rows if x in still]
    shown, size = [], 0
    for row in rows:
        if size + len(row) + 1 > CAP:
            break
        shown.append(row)
        size += len(row) + 1
    return "[drift: claims found drifted last session]\n" + "\n".join(shown) if shown else ""


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") == "Stop":
        carry(ev)
        return None
    if ev.get("hook_event_name") == "UserPromptSubmit" and PINS.search(kit.prompt(ev)):
        return kit.context("UserPromptSubmit", "[drift] To have later sessions told when that file changes: "
                           "python3 .claude/hooks/ledger_drift.py add <short-id> <file> \"<the fact that rests on it>\"")
    if ev.get("hook_event_name") != "SessionStart":
        return None
    top, old = kit.root(ev), stale(kit.root(ev))
    said = [f"[drift] {len(old)} ledger rows rest on changed files: {', '.join(old[:3])}. "
            "Check one before you rely on it; still true: ledger_drift.py add <id> <file>"] * bool(old)
    said += [carried(top)] * (carried(top) != "" and ev.get("source") == "startup")
    return kit.context("SessionStart", "\n".join(said)) if said else None


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda name, **kw: {"hook_event_name": name, "cwd": str(top), **kw}
    bad = ["spoke with no ledger"] * (reply(ev("SessionStart")) is not None)
    for name in ("a.txt", "b.txt", "c.txt", "d.txt"):
        (top / name).write_text(name, encoding="utf-8")
    (top / "config").mkdir()
    rows = [{"id": f"r{i}", "path": n, "sha": sha(top / n)} for i, n in enumerate(("a.txt", "b.txt", "c.txt", "d.txt"))]
    (top / LEDGER).write_text("\n".join(json.dumps(r) for r in rows) + "\nnot json\n", encoding="utf-8")
    bad += ["spoke with nothing changed"] * (reply(ev("SessionStart")) is not None)
    bad += ["spoke on another event"] * (reply(ev("UserPromptSubmit", prompt="x")) is not None)
    for name in ("b.txt", "c.txt", "d.txt"):
        (top / name).write_text("changed " + name, encoding="utf-8")
    (top / "a.txt").unlink()
    said = reply(ev("SessionStart"))
    text = said["hookSpecificOutput"]["additionalContext"] if said else ""
    bad += ["did not count 4 stale rows with 3 ids"] * ("4 ledger rows" not in text or "r0, r1, r2" not in text or "r3" in text)
    claims = [{"claim": "cache is 30s", "file": "src/cache.py", "verdict": "drifted"}, {"claim": "port is 80", "file": "app.py", "verdict": "held"}]
    (top / LEDGER).write_text("\n".join(json.dumps(r) for r in claims) + "\nnot json\n", encoding="utf-8")
    stop = ev("Stop")
    carry(stop)
    bad += ["a Stop created a handoff that was not there (from drift.carry)"] * (top / HANDOFF).exists()
    (top / HANDOFF).write_text("# Handoff\n", encoding="utf-8")
    carry(stop)
    carry(stop)
    text = (top / HANDOFF).read_text(encoding="utf-8")
    bad += ["the open drifted claim did not reach the handoff"] * ("- cache is 30s | src/cache.py | drifted" not in text)
    bad += ["a held claim was carried"] * ("port is 80" in text)
    bad += ["a claim was written twice"] * (text.count("cache is 30s") != 1)
    shown = ((reply(ev("SessionStart", source="startup")) or {}).get("hookSpecificOutput") or {}).get("additionalContext", "")
    bad += ["the next start did not show the carried claim"] * ("cache is 30s" not in shown)
    (top / LEDGER).write_text(json.dumps({**claims[0], "verdict": "ok"}) + "\n", encoding="utf-8")
    bad += ["a claim marked ok in the ledger was still shown as drifted"] * (reply(ev("SessionStart", source="startup")) is not None)
    (top / LEDGER).write_text(json.dumps(claims[0]) + "\n", encoding="utf-8")
    bad += ["a resumed session was shown the carried claims"] * (reply(ev("SessionStart", source="resume")) is not None)
    old = ['{"id":"1","v":1}', '{"id":"2","v":2}', '{"id":"3","v":3,"w":1}', '{"id":"4"}']
    new = ['{"id":"4"}', '{"id":"1","v":1}', '{"id":"3","v":3,"w":2}', '{"id":"9"}']
    bad += [f"compare wrong {compare(old, new)}"] * (compare(old, new) != ["DROPPED 2", "CHANGED 3 w"])
    bad += ["compare: same copy differs"] * bool(compare(old, old[::-1]))
    top2 = kit.sandbox()
    (top2 / "a.py").write_text("x = 1\n", encoding="utf-8", newline="\n")
    pin = hashlib.sha256(b"x = 1\n").hexdigest()[:8]
    (top2 / "claims.md").write_text(f"- id=held file=a.py sha={pin}\n- id=gone file=nope.py sha={pin}\n", encoding="utf-8")
    bad += [f"claims pin wrong {stale(top2)}"] * (stale(top2) != ["gone"])
    (top2 / "a.py").write_text("x = 2\n", encoding="utf-8", newline="\n")
    bad += [f"changed claim pin missed {stale(top2)}"] * (stale(top2) != ["held", "gone"])
    top3 = kit.sandbox()
    (top3 / "a.py").write_text("x = 1\n", encoding="utf-8")
    add(top3, "limit", "a.py", "the batch limit is 1")
    add(top3, "other", "a.py")
    bad += ["a row just added is stale"] * bool(stale(top3))
    (top3 / "a.py").write_text("x = 2\n", encoding="utf-8")
    bad += [f"added rows whose file changed: {stale(top3)}"] * (stale(top3) != ["limit", "other"])
    add(top3, "limit", "a.py")
    bad += [f"a row added again after a re-check: {stale(top3)}"] * (stale(top3) != ["other"])
    try:
        add(top3, "x", "../outside.py")
        bad.append("a file outside the checkout was taken")
    except SystemExit:
        pass
    say = lambda text: reply({"hook_event_name": "UserPromptSubmit", "cwd": str(top3), "prompt": text})  # noqa: E731
    bad += ["a wish to be told of a change got no command"] * ("ledger_drift.py add" not in str(say("tell me when src/store.py changes")))
    bad += ["an ordinary prompt was answered"] * (say("tell me what changed in store.py") is not None or say("change the file name") is not None)
    return kit.report("LEDGER DRIFT", bad)


def cli_compare(a: list) -> int:
    try:
        old, new = (Path(x).read_text(encoding="utf-8").splitlines() for x in a)
    except OSError as err:
        print(f"cannot read: {err}")
        return 1
    found = compare(old, new)
    print("\n".join(found) or "no row dropped or changed")
    return 1 if found else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["add"]:
        if len(sys.argv) < 4:
            sys.exit("usage: ledger_drift.py add <id> <file> [the fact that rests on it]")
        print(add(kit.root({}), sys.argv[2], sys.argv[3], " ".join(sys.argv[4:])))
        sys.exit(0)
    if sys.argv[1:2] == ["--compare"] and len(sys.argv) == 4:
        sys.exit(cli_compare(sys.argv[2:]))
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
