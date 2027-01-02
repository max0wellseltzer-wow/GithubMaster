"""The ledger of runs: one command records a test run and what was decided from it, in a file the repo keeps.

    python ledger.py add --task T --model M --arm A --verdict RIGHT --usd 0.43 [--transcript PATH] [--row JSON]
    python ledger.py decide --task T --model M --arm A --decided "cut" --because "COSTS, 3 runs a side"
    python ledger.py from-usage <usage.txt>      # every bench row not yet in the ledger
    python ledger.py show
    python ledger.py failures <transcript.jsonl>   failed tool calls counted per tool (is_error results; census rows too)
    python ledger.py --selftest

The file (config/ledger.md unless --file) is indra's codebook form. L2 is the log: one row a run or a decision,
only ever appended. L0 and L1 are rewritten from L2 at every write, so L1 holds one current line an arm on a task
and model, and a changed decision keeps the old one as `was ... until DATE because WHY`. Two writers at once
lose no row: a lock file is held for each write, and a run added by hand is stamped to the microsecond (to the second, a
loop of three equal runs kept one: 2026-12-24). A bench row read twice is still kept once. Files are read as UTF-8, with or without a byte order mark; a
file that is not UTF-8 is refused by name and nothing is written. A bench row is taken only when its t, arm and q
are plain one-line text (no `|`, no `#` in q) and its cost a finite number; any other row is skipped and counted,
never guessed at, so two runs never share a key. A row of a two-phase question has `#<phase>` after its task.
Standard library only.
Carries per-tool failure counts from receipts.census (folded 2026-12-18) as the `failures` verb, read from a transcript
rather than a PostToolUse hook: this kit writes no hook, and the transcript already holds every failed call.
"""
from __future__ import annotations

import datetime
import json
import math
import os
import statistics
import sys
import time
from pathlib import Path

HEAD = "# Ledger of runs (indra codebook form). Written by ledger.py; never edited by hand.\n"
L2 = "## L2 log (date|kind|task|model|arm|value|usd|transcript|row or reason)"


def read(path: Path) -> str:
    """The file's text, "" where there is none; a file that is not UTF-8 ends the run with one plain line."""
    try:
        return path.read_text(encoding="utf-8-sig") if path.is_file() else ""
    except UnicodeDecodeError:
        raise SystemExit(f"REFUSED: {path} is not UTF-8 text; save it as UTF-8 and run again. Nothing was written.")


def has_rows(usage: Path | None) -> bool:
    return bool(usage) and (usage.is_file() or usage.with_suffix(".d").is_dir())


def usage_text(usage: Path) -> str:
    """A bench log's rows. The bench keeps `usage.txt` as the folder `usage.d/`, one file a row, since 2026-12-18; either
    name, or the single file, will do."""
    return read(usage) if usage.is_file() else "\n".join(read(row) for row in sorted(usage.with_suffix(".d").glob("*.txt")))


def money(usd) -> float | None:
    """A cost as a finite number, or None: a bool, a word, NaN or infinity is no cost."""
    if isinstance(usd, bool):
        return None
    try:
        value = float(usd)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


def log_rows(path: Path) -> list[list[str]]:
    text = read(path)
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
            a["usd"] += [money(usd)] if money(usd) is not None else []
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


def write(path: Path, new: list[list[str]], stamped: bool = False) -> int:
    """Append rows under a lock; a row already in the log (same date, kind, task, model, arm, value) is not added twice.
    `stamped`: the date is this program's own clock, so an equal row is another run (Windows' clock stands still for up
    to 16 ms: 7 of 9 runs kept, CI 2026-12-24), and the new one is dated a microsecond later."""
    lock = path.with_suffix(".lock")
    path.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(600):
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            break
        except (FileExistsError, PermissionError):               # Windows answers PermissionError, not FileExistsError, while
            try:                                                 # another writer is deleting the lock (CI, 2026-11-30: 88 of
                if time.time() - lock.stat().st_mtime > 60:      # 100 rows kept). A writer died holding it:
                    lock.unlink(missing_ok=True)
            except (FileNotFoundError, PermissionError):
                continue
            time.sleep(0.05)
    else:
        raise SystemExit(f"REFUSED: {lock} is held; nothing was written.")
    try:
        text = read(path)
        if text.strip() and L2 not in text:               # someone's file, not a ledger: writing would replace it
            raise SystemExit(f"REFUSED: {path} is not a ledger (no `{L2}` line); nothing was written.")
        rows = log_rows(path)
        have = {tuple(row[:6]) for row in rows}
        fresh = []
        for row in new:                                   # a row given twice in one batch is kept once too
            while stamped and tuple(row[:6]) in have:
                row = [(datetime.datetime.fromisoformat(row[0]) + datetime.timedelta(microseconds=1)).isoformat(timespec="microseconds"), *row[1:]]
            if tuple(row[:6]) not in have:
                have.add(tuple(row[:6]))
                fresh.append(row)
        temp = path.with_suffix(".tmp")
        temp.write_text(render(rows + fresh), encoding="utf-8", newline="\n")
        for attempt in range(40):                         # Windows: a reader holding the log open blocks the swap
            try:
                os.replace(temp, path)
                break
            except PermissionError:
                if attempt == 39:
                    raise
                time.sleep(0.05)
        return len(fresh)
    finally:
        lock.unlink(missing_ok=True)


def clean(text: str) -> str:
    return " ".join(str(text).replace("|", "/").split())


def read_usage(usage: Path) -> tuple[list[list[str]], int]:
    """A bench usage file's rows as ledger rows, and how many lines were skipped as no run. The task carries the
    sheet's label and the machine, because rows of another sheet label or another machine are another round and
    are never pooled; and the phase, because two phases of one question are two measurements."""
    out, skipped = [], 0
    for line in filter(str.strip, usage_text(usage).splitlines()):
        try:
            r = json.loads(line)
        except ValueError:                      # a line cut short is no row
            skipped += 1
            continue
        known = [r.get(k) for k in ("t", "arm", "q")] if isinstance(r, dict) else [None]
        cost = r.get("cost_list_usd") if isinstance(r, dict) else None
        usd = money(cost) if isinstance(cost, (int, float)) else None    # a cost written as text is not read as one
        if usd is None or any(not isinstance(k, str) or not k or clean(k) != k for k in known) \
                or "#" in r["q"] or r["t"].startswith("#"):
            skipped += 1                        # written unchanged or not at all: two runs must never share a key
            continue
        machine = "pc" if str(r.get("repo", ""))[1:2] == ":" else "cloud"
        phase = f"#{r['phase']}" if r.get("phase") is not None else ""
        task = clean(f"{'@'.join(str(r.get('sheet', '')).split()[:2])}:{r['q']}{phase}@{machine}")
        out.append([r["t"], "run", task, clean(r.get("model", "")), r["arm"], clean(r.get("verdict", "")),
                    repr(usd), clean(r.get("transcript", "")), clean(str(r.get("sheet", "")))])
    return out, skipped


def usage_rows(usage: Path) -> list[list[str]]:
    """read_usage's rows alone: what ledger.warm reads."""
    return read_usage(usage)[0]


def failure_counts(lines: list[str]) -> dict:
    """{tool: failed calls} from a Claude transcript (tool_use blocks matched to is_error tool_results) or from
    census rows ({"tool", "exit"|"error"})."""
    names: dict = {}
    count: dict = {}
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not isinstance(row, dict):
            continue
        if row.get("tool") and (row.get("exit") or row.get("error")):
            count[str(row["tool"])] = count.get(str(row["tool"]), 0) + 1
        body = (row.get("message") or {}).get("content") if isinstance(row.get("message"), dict) else None
        for block in body if isinstance(body, list) else []:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use":
                names[block.get("id")] = str(block.get("name"))
            elif block.get("type") == "tool_result" and block.get("is_error") is True:
                name = names.get(block.get("tool_use_id"), "?")
                count[name] = count.get(name, 0) + 1
    return count


def main(argv: list[str]) -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("verb", choices=["add", "decide", "from-usage", "show", "failures", "selftest"])
    ap.add_argument("usage", nargs="?", type=Path)
    ap.add_argument("--file", type=Path, default=Path("config/ledger.md"))
    for name in ("task", "model", "arm", "verdict", "usd", "transcript", "row", "decided", "because", "date"):
        ap.add_argument("--" + name, default="")
    a = ap.parse_args(argv)
    now = a.date or datetime.datetime.now().isoformat(timespec="microseconds" if a.verb == "add" else "seconds")
    if a.verb == "selftest":
        return selftest()
    if a.verb == "show":
        print(read(a.file).split(L2)[0] if a.file.is_file() else "no ledger yet")
        return 0
    if a.verb == "failures":
        if not (a.usage and a.usage.is_file()):
            ap.error("failures needs a transcript (or census.jsonl) file")
        got = failure_counts(read(a.usage).splitlines())
        print("\n".join(f"{n} failed {tool}" for tool, n in sorted(got.items(), key=lambda x: (-x[1], x[0]))) or "no failed tool calls")
        return 0
    if a.verb == "from-usage":
        if not has_rows(a.usage):
            ap.error("from-usage needs the usage file")
        rows, skipped = read_usage(a.usage)
        print(f"ledger: {write(a.file, rows)} rows added, {skipped} malformed skipped")
        return 0
    if not (a.task and a.model and a.arm):
        ap.error("--task, --model and --arm are required")
    key = [clean(a.task), clean(a.model), clean(a.arm)]
    if a.verb == "add":
        if a.verdict not in ("RIGHT", "WRONG"):
            ap.error("--verdict is RIGHT or WRONG")
        if a.usd and money(a.usd) is None:
            ap.error("--usd is a finite number")
        row = [now, "run", *key, a.verdict, a.usd, clean(a.transcript), clean(a.row)]
    else:
        if not a.decided:
            ap.error("--decided is required")
        last = [r for r in log_rows(a.file) if r[1] == "decided" and r[2:5] == key]
        if last and last[-1][5] != clean(a.decided) and not a.because:
            raise SystemExit(f"REFUSED: this arm was decided '{last[-1][5]}'. A changed decision needs --because.")
        row = [now, "decided", *key, clean(a.decided), "", "", clean(a.because) or "first decision"]
    added = write(a.file, [row], stamped=a.verb == "add" and not a.date)
    print(f"ledger: {added} row added")
    return 0


def selftest() -> int:
    """Bad input planted one fault at a time: each is skipped and counted or refused, none loses or repeats a run."""
    import contextlib
    import io
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as folder:
        usage, ledger = Path(folder) / "usage.txt", Path(folder) / "kept" / "ledger.md"
        row = lambda t, usd, **more: json.dumps({"t": t, "repo": "C:/Shop/x", "arm": "bare", "model": "haiku",
                                                 "sheet": "s.toml 1", "q": "find", "verdict": "RIGHT", "cost_list_usd": usd, **more})
        good = [row("d1", 0.10), row("d2", 0.30, verdict="WRONG"), row("d3", 0.20), row("d4", 1.0, phase=1), row("d4", 2.0, phase=2)]
        malformed = ["{not json", "[1, 2]", json.dumps({"t": "d5", "arm": "bare"}), row("d6", None), row("d6", float("nan")),
                     row("d6", float("inf")), row("d6", True), row("d6", "0.5"), row(None, 0.1), row("#d6", 0.1),
                     row("d6", 0.1, q="a#1"), row("d6", 0.1, q="a|b"), row("d6", 0.1, q="a\x0cb"), row("d6", 0.1, arm=" bare")]
        usage.write_text("\ufeff" + "\n".join(good + malformed + [good[0]]), encoding="utf-8")   # a mark, no last line end
        rows, skipped = read_usage(usage)
        bad += [f"{skipped} lines skipped of the {len(malformed)} malformed"] * (skipped != len(malformed))
        first = write(ledger, rows)
        bad += [f"{first} runs kept of the 5 good ones (one given twice)"] * (first != 5)
        bad += ["the same usage file added rows the second time"] * (write(ledger, usage_rows(usage)) != 0)
        text = read(ledger)
        bad += ["the two phases of one question were pooled"] * (
            "[s.toml@1:find#1@pc|haiku|bare] runs 1" not in text or "[s.toml@1:find#2@pc|haiku|bare] runs 1" not in text)
        bad += ["the three plain runs are not summed as one arm"] * (
            "[s.toml@1:find@pc|haiku|bare] runs 3; right 2; usd 0.100-0.200-0.300" not in text)
        ledger.write_text("\ufeff" + text.replace("|run|s.toml@1:find@pc|haiku|bare|RIGHT|0.2|", "|run|s.toml@1:find@pc|haiku|bare|RIGHT|nan|"),
                          encoding="utf-8")       # a mark and a hand-made bad cost in the ledger itself
        bad += ["a ledger with a byte order mark lost its rows"] * (write(ledger, []) != 0 or len(log_rows(ledger)) != 5)
        bad += ["a NaN cost in the log was counted as a cost"] * ("usd 0.100-0.200-0.300" not in read(ledger))
        for word in ("nan", "inf", "abc"):
            try:
                with contextlib.redirect_stderr(io.StringIO()):
                    main(["add", "--file", str(ledger), "--task", "t", "--model", "m", "--arm", "a", "--verdict", "RIGHT", "--usd", word])
                bad.append(f"--usd {word} was accepted")
            except SystemExit:
                pass
        usage.write_text(row("d8", 0.10) + "\n", encoding="utf-16")
        try:
            usage_rows(usage)
            bad.append("a usage file that is not UTF-8 was read")
        except SystemExit as refusal:
            bad += ["the refusal of a non-UTF-8 file does not name it"] * (str(usage) not in str(refusal))
        bad += ["a refused file changed the ledger"] * (len(log_rows(ledger)) != 5)
    with tempfile.TemporaryDirectory() as folder:
        mine = Path(folder) / "ledger.md"
        mine.write_text("# my money\nrent 900\n", encoding="utf-8")
        try:
            write(mine, [["d1", "run", "t", "m", "a", "RIGHT", "", "", ""]])
            bad.append("a file that is no ledger was written over")
        except SystemExit as refusal:
            bad += ["the refusal does not name the file"] * (str(mine) not in str(refusal))
        bad += ["a file that is no ledger lost its text"] * ("rent 900" not in mine.read_text(encoding="utf-8"))
        mine.write_text("\n", encoding="utf-8")
        bad += ["an empty file was refused"] * (write(mine, [["d1", "run", "t", "m", "a", "RIGHT", "", "", ""]]) != 1)
    with tempfile.TemporaryDirectory() as folder:                # the lock as Windows gives it while it is being deleted
        real, refusals = os.open, [PermissionError(13, "Permission denied"), PermissionError(13, "Permission denied")]
        def busy(path, flags, *more):
            if str(path).endswith(".lock") and refusals:
                raise refusals.pop()
            return real(path, flags, *more)
        os.open = busy
        try:
            added = write(Path(folder) / "config" / "ledger.md", [["d1", "run", "task", "haiku", "bare", "RIGHT", "0.1", "t", ""]])
        except PermissionError:
            added = -1
        finally:
            os.open = real
        bad += [f"a lock another writer was deleting stopped the write ({added} rows added, {len(refusals)} refusals left)"] * (added != 1 or bool(refusals))
    import subprocess
    work = Path(tempfile.mkdtemp())
    stale = work / "old.md"
    stale.with_suffix(".lock").write_text("", encoding="utf-8")
    os.utime(stale.with_suffix(".lock"), (time.time() - 3600, time.time() - 3600))
    began = time.time()
    got = write(stale, [["2026-01-01", "run", "t", "m", "a", "RIGHT", "", "", ""]])
    bad += [f"a lock left by a dead writer an hour ago was not cleared ({got} rows, {time.time() - began:.0f}s)"] * (got != 1 or time.time() - began > 10)
    me = [sys.executable, "-B", str(Path(__file__).resolve())]
    cli = lambda *w: subprocess.run([*me, *w, "--file", str(work / "cli.md")], capture_output=True, text=True, timeout=60)  # noqa: E731
    shown = cli("show")
    bad += [f"show with no file: {shown.returncode} {shown.stdout!r}"] * (shown.returncode != 0 or shown.stdout.strip() != "no ledger yet")
    short = cli("add", "--verdict", "RIGHT")
    bad += [f"add with no task, model, arm: exit {short.returncode}"] * (short.returncode != 2 or "--task, --model and --arm are required" not in short.stderr)
    nofile = cli("from-usage")
    bad += [f"from-usage with no file: exit {nofile.returncode}"] * (nofile.returncode != 2 or "needs the usage file" not in nofile.stderr)
    nowhere = cli("from-usage", str(work / "nope.txt"))
    bad += [f"from-usage with a file that is not there: exit {nowhere.returncode}"] * (nowhere.returncode != 2)
    added = cli("add", "--task", "t", "--model", "m", "--arm", "a", "--verdict", "RIGHT", "--usd", "0.5")
    bad += [f"add: {added.returncode} {added.stdout!r}"] * (added.returncode != 0 or added.stdout.strip() != "ledger: 1 row added")
    seen = cli("show")
    bad += [f"show after an add: {seen.stdout[-80:]!r}"] * (seen.returncode != 0 or "t|m|a" not in seen.stdout.replace(" ", ""))
    nine = [subprocess.Popen([*me, "add", "--task", "loop", "--model", "m", "--arm", "a", "--verdict", "RIGHT", "--usd", f"0.{n + 1}",
                                "--file", str(work / "loop.md")], stdout=subprocess.PIPE, stderr=subprocess.PIPE) for n in range(9)]
    told = [p.communicate(timeout=60)[0].decode() for p in nine]
    kept = len(log_rows(work / "loop.md"))
    bad += [f"9 equal runs added in the same second: {kept} kept, {sum('1 row' in t for t in told)} said to be"] * (kept != 9 or any("1 row" not in t for t in told))
    still = [["2026-01-01T00:00:00.999999", "run", "t", "m", "a", "RIGHT", "", "", ""]]
    bad += ["two runs in one tick of the clock were one"] * (sum(write(work / "tick.md", still, stamped=True) for _ in range(3)) != 3
                                                             or len(log_rows(work / "tick.md")) != 3)
    calls = [{"message": {"role": "assistant", "content": [{"type": "tool_use", "id": "a", "name": "Bash"},
                                                          {"type": "tool_use", "id": "b", "name": "Edit"}, {"type": "tool_use", "id": "c", "name": "Bash"}]}},
             {"message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "a", "is_error": True},
                                                      {"type": "tool_result", "tool_use_id": "b"}, {"type": "tool_result", "tool_use_id": "c", "is_error": True}]}},
             {"tool": "Write", "exit": 1, "error": "x"}]
    got = failure_counts([json.dumps(c) for c in calls] + ["not json"])
    bad += [f"failure counts {got}"] * (got != {"Bash": 2, "Write": 1})
    bad += ["a clean run counted failures"] * bool(failure_counts([json.dumps(calls[0])]))
    for item in bad:
        print("  " + item)
    print("LEDGER FAILED" if bad else f"LEDGER OK (5 runs kept, {len(malformed)} malformed skipped, second read added 0)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(["selftest"] if sys.argv[1:] == ["--selftest"] else sys.argv[1:]))   # the bench asks every piece this way
