"""cache.hookbytes: Adds up the bytes each hook injects into a session transcript, split into stable and changing.

    python -S -B cache_hookbytes.py <transcript.jsonl> ...     bytes per hook, and the share of them that changed
    python -S -B cache_hookbytes.py --ledger <transcript.jsonl> ...   also appends one row per hook per transcript to the
        start-text ledger ~/.githubmaster/startbytes.tsv (GHM_STARTBYTES overrides): date, transcript, hook, bytes,
        changing bytes; a transcript already in the ledger is not added twice (idea #2, 2026-12-18)
    python cache_hookbytes.py --selftest

Card 159, bred from cache.probe x budget.meter (heterosis: the probe sees the cache, the meter sees tokens; this gives
the bytes each hook adds per run). A transcript row with type "attachment" whose attachment type starts with "hook" is
one injection; its text is the attachment's content, or its stdout. Grouped by the hook's name when the row has one,
else by its attachment type. An injection whose text equals that group's previous one is stable; any other is changing.
Reads only the files named; writes nothing; prints nothing for a file that is missing or has no hook rows.
Builds the core only: the hook's name is read from a hookName field if the row has one, and the record shape is taken
from usageGHM.py (which reads the same rows); the totals are not checked against the transcript here, that check is
by hand (the card's dies-if). Cost every session: 0 at start; nothing runs unless asked. Measured: not measured.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path


def injections(path: Path) -> list:
    rows = []
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return rows
    for line in lines:
        try:
            item = json.loads(line)
        except ValueError:
            continue
        att = item.get("attachment") if isinstance(item, dict) else None
        if not isinstance(att, dict) or not str(att.get("type", "")).startswith("hook"):
            continue
        text = str(att.get("content") or att.get("stdout") or "")
        rows.append((str(att.get("hookName") or att.get("type")), text))
    return rows


def tally(rows: list) -> dict:
    """{hook: [total bytes, changing bytes]} over the injections, in order."""
    out, last = {}, {}
    for hook, text in rows:
        size = len(text.encode("utf-8"))
        total = out.setdefault(hook, [0, 0])
        total[0] += size
        if last.get(hook) != text:
            total[1] += size
        last[hook] = text
    return out


def ledger_path() -> Path:
    import os
    return Path(os.environ.get("GHM_STARTBYTES") or Path.home() / ".githubmaster" / "startbytes.tsv")


def to_ledger(names: list) -> int:
    """Append each transcript's per-hook totals to the ledger once; returns rows added."""
    import time
    path, added = ledger_path(), []
    try:
        known = {line.split("\t")[1] for line in path.read_text(encoding="utf-8").splitlines() if "\t" in line}
    except OSError:
        known = set()
    for name in names:
        key = Path(name).name
        if key in known:
            continue
        day = time.strftime("%Y-%m-%d", time.localtime(Path(name).stat().st_mtime)) if Path(name).is_file() else ""
        for hook, (total, changing) in sorted(tally(injections(Path(name))).items()):
            added.append(f"{day}\t{key}\t{hook}\t{total}\t{changing}\n")
    if added:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as out:
            out.writelines(added)
    return len(added)


def main(argv: list) -> int:
    if argv[:1] == ["--ledger"]:
        argv = argv[1:]
        print(f"startbytes ledger: {to_ledger(argv)} rows added to {ledger_path()}")
    rows = []
    for name in argv:
        rows += injections(Path(name))
    for hook, (total, changing) in sorted(tally(rows).items(), key=lambda kv: -kv[1][0]):
        print(f"{hook}: {total} bytes, {changing / total:.0%} changing" if total else f"{hook}: 0 bytes")
    return 0


def selftest() -> int:
    bad = []
    work = Path(tempfile.mkdtemp())
    def row(name, text):
        return json.dumps({"type": "attachment", "attachment": {"type": "hook_success", "hookName": name,
                                                              "content": text}})
    repeat, changing = "rules " * 10, "day "
    session = work / "s.jsonl"
    session.write_text("\n".join([row("brain", repeat), row("brain", repeat), row("brain", changing + "1"),
                                  row("meter", "x" * 40), json.dumps({"type": "user"})]) + "\n", encoding="utf-8")
    got = tally(injections(session))
    bad += [f"brain tallied {got.get('brain')}, not [125, 65]"] * (got.get("brain") != [125, 65])
    bad += [f"meter tallied {got.get('meter')}, not [40, 40]"] * (got.get("meter") != [40, 40])
    bad += ["a user row counted as a hook"] * ("user" in got)
    bad += ["a missing transcript was not silent"] * (main([str(work / "none.jsonl")]) != 0)
    import os
    os.environ["GHM_STARTBYTES"] = str(work / "ledger.tsv")
    first, again = to_ledger([str(session)]), to_ledger([str(session)])
    text = (work / "ledger.tsv").read_text(encoding="utf-8") if (work / "ledger.tsv").is_file() else ""
    bad += [f"ledger added {first} then {again}, not 2 then 0"] * ((first, again) != (2, 0))
    bad += ["ledger row for brain wrong"] * ("\ts.jsonl\tbrain\t125\t65" not in text)
    print("cache.hookbytes " + ("FAILED" if bad else "OK"))
    for item in bad:
        print("  " + item)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
