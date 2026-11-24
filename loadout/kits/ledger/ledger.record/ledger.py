"""The ledger of runs: one command records a test run and what was decided from it, in a file the repo keeps.

    python ledger.py add --task T --model M --arm A --verdict RIGHT --usd 0.43 [--transcript PATH] [--row JSON]
    python ledger.py decide --task T --model M --arm A --decided "cut" --because "COSTS, 3 runs a side"
    python ledger.py from-usage <usage.txt>      # every bench row not yet in the ledger
    python ledger.py show

The file (config/ledger.md unless --file) is indra's codebook form. L2 is the log: one row a run or a decision,
only ever appended. L0 and L1 are rewritten from L2 at every write, so L1 holds one current line an arm on a task
and model, and a changed decision keeps the old one as `was ... until DATE because WHY`. Two writers at once
lose no row: a lock file is held for each write. Standard library only.
"""

import json
import os
import statistics
import sys
import time
from pathlib import Path

HEAD = "# Ledger of runs (indra codebook form). Written by ledger.py; never edited by hand.\n"
L2 = "## L2 log (date|kind|task|model|arm|value|usd|transcript|row or reason)"


def log_rows(path: Path) -> list[list[str]]:
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    body = text.split(L2, 1)[1] if L2 in text else ""
    return [line.split("|", 8) for line in body.splitlines() if line.count("|") >= 8]


def render(rows: list[list[str]]) -> str:
    """L0 and L1 from the log alone: the log is the only thing ever stored."""
    arms: dict[tuple, dict] = {}
    for date, kind, task, model, arm, value, usd, _path, rest in rows:
        a = arms.setdefault((task, model, arm), {"runs": 0, "right": 0, "usd": [], "decided": "", "since": "", "was": ""})
        if kind == "run":
            a["runs"] += 1
            a["right"] += value == "RIGHT"
            a["usd"] += [float(usd)] if usd else []
        elif a["decided"] != value:
            a["was"] = f"; was {a['decided']} until {date[:10]} because {rest}" if a["decided"] else ""
            a["decided"], a["since"] = value, date[:10]
    lines = []
    for (task, model, arm), a in sorted(arms.items()):
        cost = f"usd {min(a['usd']):.3f}-{statistics.median(a['usd']):.3f}-{max(a['usd']):.3f}" if a["usd"] else "usd not recorded"
        decided = f"decided {a['decided']} since {a['since']}{a['was']}" if a["decided"] else "nothing decided"
        lines.append(f"[{task}|{model}|{arm}] runs {a['runs']}; right {a['right']}; {cost} (low-median-high); {decided}")
    runs = sum(a["runs"] for a in arms.values())
    last = max((row[0] for row in rows), default="never")
    return (HEAD + f"\n## L0\n{runs} runs, {len(arms)} arms, last {last}\n\n## L1 current (one line an arm on a task and model)\n"
            + "\n".join(lines) + f"\n\n{L2}\n" + "\n".join("|".join(row) for row in rows) + "\n")


def write(path: Path, new: list[list[str]]) -> int:
    """Append rows under a lock; a row already in the log (same date, kind, task, model, arm, value) is not added twice."""
    lock = path.with_suffix(".lock")
    path.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(600):
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            break
        except FileExistsError:
            try:
                if time.time() - lock.stat().st_mtime > 60:      # a writer died holding it
                    lock.unlink(missing_ok=True)
            except FileNotFoundError:
                continue
            time.sleep(0.05)
    else:
        raise SystemExit(f"REFUSED: {lock} is held; nothing was written.")
    try:
        rows = log_rows(path)
        have = {tuple(row[:6]) for row in rows}
        fresh = [row for row in new if tuple(row[:6]) not in have]
        temp = path.with_suffix(".tmp")
        temp.write_text(render(rows + fresh), encoding="utf-8", newline="\n")
        os.replace(temp, path)
        return len(fresh)
    finally:
        lock.unlink(missing_ok=True)


def clean(text: str) -> str:
    return " ".join(str(text).replace("|", "/").split())


def usage_rows(usage: Path) -> list[list[str]]:
    """A bench usage file's rows as ledger rows. The task carries the sheet's label and the machine, because rows
    of another sheet label or another machine are another round and are never pooled."""
    out = []
    for line in usage.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            r = json.loads(line) if line.startswith("{") else {}
        except ValueError:                      # a line cut short is no row
            continue
        if r.get("t"):                          # a row with no time cannot be named: skipped, never a KeyError
            machine = "pc" if str(r.get("repo", ""))[1:2] == ":" else "cloud"
            task = clean(f"{'@'.join(str(r.get('sheet', '')).split()[:2])}:{r.get('q', '')}@{machine}")
            out.append([r["t"], "run", task, clean(r.get("model", "")), clean(r.get("arm", "")), r.get("verdict", ""),
                        str(r.get("cost_list_usd", "")), clean(r.get("transcript", "")), clean(str(r.get("sheet", "")))])
    return out


def main(argv: list[str]) -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("verb", choices=["add", "decide", "from-usage", "show"])
    ap.add_argument("usage", nargs="?", type=Path)
    ap.add_argument("--file", type=Path, default=Path("config/ledger.md"))
    for name in ("task", "model", "arm", "verdict", "usd", "transcript", "row", "decided", "because", "date"):
        ap.add_argument("--" + name, default="")
    a = ap.parse_args(argv)
    now = a.date or time.strftime("%Y-%m-%dT%H:%M:%S")
    if a.verb == "show":
        print(a.file.read_text(encoding="utf-8").split(L2)[0] if a.file.is_file() else "no ledger yet")
        return 0
    if a.verb == "from-usage":
        if not (a.usage and a.usage.is_file()):
            ap.error("from-usage needs the usage file")
        print(f"ledger: {write(a.file, usage_rows(a.usage))} rows added")
        return 0
    if not (a.task and a.model and a.arm):
        ap.error("--task, --model and --arm are required")
    key = [clean(a.task), clean(a.model), clean(a.arm)]
    if a.verb == "add":
        if a.verdict not in ("RIGHT", "WRONG"):
            ap.error("--verdict is RIGHT or WRONG")
        float(a.usd or 0)
        row = [now, "run", *key, a.verdict, a.usd, clean(a.transcript), clean(a.row)]
    else:
        if not a.decided:
            ap.error("--decided is required")
        last = [r for r in log_rows(a.file) if r[1] == "decided" and r[2:5] == key]
        if last and last[-1][5] != clean(a.decided) and not a.because:
            raise SystemExit(f"REFUSED: this arm was decided '{last[-1][5]}'. A changed decision needs --because.")
        row = [now, "decided", *key, clean(a.decided), "", "", clean(a.because) or "first decision"]
    print(f"ledger: {write(a.file, [row])} row added")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
