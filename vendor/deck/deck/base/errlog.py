"""One place for errors Deck catches so they never break Max's work: DECK_HOME/errors.jsonl.

A caught error used to go to a hook's stderr, which nobody reads, or to `pass`. Now it is one line here, and
`deck doctor` and `deck errors` show it. Imports nothing from Deck, so the hot path (hookrun.py) can use it.
Never raises: a full disk or a read-only home loses the line, not the hook.
"""
import json
import os
import sys
import time
import traceback

NAME = "errors.jsonl"
KEEP = 256 * 1024  # bytes; past this the file is cut to its newest half


def home() -> str:
    return os.environ.get("DECK_HOME") or os.path.join(os.path.expanduser("~"), ".deck")


def path() -> str:
    return os.path.join(home(), NAME)


def note(where: str, err: BaseException | str, quiet: bool = False) -> None:
    """Record one caught error: where it happened, its type and message, and the innermost frame."""
    try:
        if isinstance(err, BaseException):
            tb = traceback.extract_tb(err.__traceback__)[-1:] if err.__traceback__ else []
            at = f"{os.path.basename(tb[0].filename)}:{tb[0].lineno}" if tb else ""
            row = {"t": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()), "where": where,
                   "type": type(err).__name__, "msg": str(err)[:300], "at": at}
        else:
            row = {"t": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()), "where": where, "type": "note",
                   "msg": str(err)[:300], "at": ""}
        p = path()
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
        if os.path.getsize(p) > KEEP:
            _cut(p)
        if not quiet:
            sys.stderr.write(f"deck {where}: {row['msg']}\n")
    except Exception:  # noqa: BLE001 expected: the logger of last resort has nowhere left to report
        pass


def _cut(p: str) -> None:
    with open(p, "rb") as f:
        data = f.read()
    keep = data[len(data) // 2:]
    keep = keep[keep.find(b"\n") + 1:]
    tmp = f"{p}.{os.getpid()}.tmp"
    with open(tmp, "wb") as f:
        f.write(keep)
    os.replace(tmp, p)


def recent(n: int = 20) -> list:
    try:
        with open(path(), encoding="utf-8") as f:
            rows = []
            for line in f:
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    continue
            return rows[-n:]
    except OSError:
        return []


def summary(since_s: float = 86400) -> tuple[int, dict]:
    """How many errors in the last since_s seconds, and the count per place."""
    cut = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(max(0.0, time.time() - since_s)))
    by: dict = {}
    for r in recent(10 ** 6):
        if str(r.get("t", "")) >= cut:
            by[r.get("where", "?")] = by.get(r.get("where", "?"), 0) + 1
    return sum(by.values()), by


def clear() -> None:
    try:
        os.remove(path())
    except OSError:
        pass
