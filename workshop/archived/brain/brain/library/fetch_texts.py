"""Download the legally free full texts listed in catalog.jsonl, up to a size cap.

Only items with free_text_url (public domain books, open-access papers).
Files go to texts/<source>/<id>.<ext>; texts/ is not in git.
fetched.tsv (in git) records what was saved, so a rerun skips it.

    python -I fetch_texts.py              # cap 3 GB
    python -I fetch_texts.py --cap-gb 1
    python -I fetch_texts.py --cap-gb 12 --max-mb 5

The cap counts what is already on disk, so --cap-gb 12 with 3 GB fetched downloads about 9 GB more.
--max-mb skips oversized files (Max, 2026-11-04: "No way big texts are legitness"): a 40 MB scan is one
bloated book where the same space holds a hundred real ones, so a smaller limit buys far more library.
"""
import json, os, shutil, sys, time, urllib.request
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEXTS = HERE / "texts"
LOG = HERE / "fetched.tsv"
FAILED = HERE / "failed.tsv"      # every route that yields no text, named rather than printed and lost
LOCK = HERE / ".fetch_texts.lock"
UA = {"User-Agent": "brain-library/0.1 (personal research catalog)"}
MAX_FILE = 50 * 1024 ** 2

# Never take the disk below this, whatever --cap-gb says. The cap counts what this script has written; it has no
# idea what the disk has left, which on 2026-11-05 meant TWO copies running with --cap-gb 12 each - a 24 GB
# promise against 5.1 GB of free space. The floor outranks the cap: a cap is an intention, this is the hardware.
FLOOR_BYTES = 3 * 1024 ** 3
# Small plain texts first, then PDFs.
ORDER = {"gutenberg": 0, "openlibrary": 1, "openalex": 2}

# A failed route is recorded either way; only a PERMANENT one is also skipped next run. A 403/404/410, and a file
# that is the wrong kind or the wrong size, are properties of the URL and will not change by asking again. A
# timeout, a 429 or a 5xx is a property of the night, so it stays in the queue.
PERMANENT = {"http_400", "http_401", "http_403", "http_404", "http_410", "http_451",
             "too_big", "too_small", "not_text"}


def space_problem(need: int = 0, floor: int = -1, free: int | None = None) -> str | None:
    """Why this fetch must stop, or None. `need` is the bytes about to be written, so the check happens BEFORE
    the file that would cross the floor, not after it. `free` is injectable for the tests; otherwise it is read
    from the disk holding this script."""
    if floor < 0:
        floor = FLOOR_BYTES
    f = shutil.disk_usage(HERE).free if free is None else free
    if f - need < floor:
        return (f"DISK_FLOOR: {f / 1024 ** 3:.2f} GB free, floor {floor / 1024 ** 3:.2f} GB"
                + (f", next file {need / 1024 ** 2:.1f} MB" if need else ""))
    return None


def _alive(pid: int) -> bool:
    """Is that process still running? Any error means 'assume not', so a crashed run never blocks forever."""
    try:
        os.kill(pid, 0)
    except Exception:  # noqa: BLE001
        # OSError on Linux, OSError/PermissionError on Windows, ValueError on pid 0: all mean "do not block on it".
        return False
    return True


def take_lock(path: Path = LOCK, alive=_alive) -> str | None:
    """Refuse a second copy, or None and the lock is ours. main() already warns about "a torn append (two runs
    writing at once)" leaving fragments in fetched.tsv, so this is a log-integrity guard as much as a disk one.
    A lock whose pid is dead or unreadable is taken over rather than respected."""
    try:
        pid = int(path.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        pid = 0
    if pid and pid != os.getpid() and alive(pid):
        return f"ALREADY_RUNNING: pid {pid} holds {path.name}; one copy at a time"
    path.write_text(str(os.getpid()), encoding="utf-8")
    return None


def release_lock(path: Path = LOCK) -> None:
    """Never raises: a lock that cannot be removed is stale, and take_lock steps over a stale one."""
    try:
        path.unlink()
    except OSError:
        pass


def _reason(e: BaseException) -> str:
    """One stable token per failure kind, so failed.tsv can be counted with sort | uniq -c."""
    code = getattr(e, "code", None)
    if isinstance(code, int):
        return "http_" + str(code)
    return "net_" + type(e).__name__.lower()


def _record_failure(item: dict, reason: str, detail: str = "") -> None:
    """Append the route that failed. Never raises: a log that cannot take the row must not lose the fetch run."""
    try:
        new = not FAILED.exists()
        with open(FAILED, "a", encoding="utf-8") as f:
            if new:
                f.write("id\treason\tdetail\turl\tutc\n")
            f.write(item["id"] + "\t" + reason + "\t" + detail + "\t" + item["free_text_url"]
                    + "\t" + datetime.now(UTC).isoformat() + "\n")
    except OSError as e:
        print("WARNING could not record the failure of " + item["id"] + ": " + str(e), flush=True)


def _blocked() -> set:
    """Ids whose recorded failure was permanent: asking again spends a request and a sleep for a known answer."""
    out = set()
    if not FAILED.exists():
        return out
    for line in FAILED.read_text(encoding="utf-8").splitlines()[1:]:
        parts = line.split("\t")
        if len(parts) >= 2 and parts[1] in PERMANENT:
            out.add(parts[0])
    return out


def main():
    global MAX_FILE
    cap = float(sys.argv[sys.argv.index("--cap-gb") + 1]) if "--cap-gb" in sys.argv else 3.0
    cap_bytes = int(cap * 1024 ** 3)
    if "--max-mb" in sys.argv:
        MAX_FILE = int(float(sys.argv[sys.argv.index("--max-mb") + 1]) * 1024 ** 2)
    if why := take_lock():
        print(why, flush=True)
        return 1
    if why := space_problem():
        print(f"{why} - nothing fetched. Free space or lower --cap-gb.", flush=True)
        release_lock()
        return 1
    done = {}
    torn = []
    if LOG.exists():
        for n, line in enumerate(LOG.read_text(encoding="utf-8").splitlines()[1:], start=2):
            parts = line.split("\t")
            # A torn append (two runs writing at once) leaves a fragment with no id and no byte count. One such
            # row used to raise IndexError here and stop every future fetch; it is now named and stepped over,
            # because the rest of the file is 22,000 good records.
            if len(parts) < 4 or not parts[2].isdigit():
                torn.append(n)
                continue
            done[parts[0]] = int(parts[2])
        if torn:
            print(f"WARNING {LOG.name}: {len(torn)} torn row(s) skipped, at line(s) "
                  f"{torn[:10]}{' ...' if len(torn) > 10 else ''}", flush=True)
    else:
        LOG.write_text("id\tfile\tbytes\turl\n", encoding="utf-8")
    used = sum(done.values())
    items = [json.loads(l) for l in open(HERE / "catalog.jsonl", encoding="utf-8")]
    blocked = _blocked()
    todo = sorted((it for it in items if it["free_text_url"] and it["id"] not in done and it["id"] not in blocked),
                  key=lambda it: ORDER.get(it["source"], 9))
    print(f"{len(todo)} to fetch, {used / 1024 ** 2:.0f} MB already, cap {cap} GB, "
          f"{len(blocked)} permanently failed and skipped (failed.tsv)", flush=True)
    for it in todo:
        if used >= cap_bytes:
            print("cap reached", flush=True)
            break
        # The floor is checked every item, not once at the start: a long run outlives the disk reading it began
        # with, and anything else on the machine is writing too.
        if why := space_problem(need=MAX_FILE):
            print(f"{why} - stopping. Rerun after freeing space; fetched.tsv resumes.", flush=True)
            break
        try:
            req = urllib.request.Request(it["free_text_url"], headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                ctype = r.headers.get("Content-Type", "")
                data = r.read(MAX_FILE + 1)
        except Exception as e:
            reason = _reason(e)
            _record_failure(it, reason, str(e)[:200])
            print(f"skip {it['id']}: {reason}: {e}", flush=True)
            time.sleep(1)
            continue
        time.sleep(1)
        if len(data) > MAX_FILE or len(data) < 2000:
            _record_failure(it, "too_big" if len(data) > MAX_FILE else "too_small", str(len(data)) + " bytes")
            continue
        if data[:5] == b"%PDF-":
            ext = "pdf"
        elif "text/plain" in ctype:
            ext = "txt"
        else:  # HTML landing pages and the like: not a full text
            _record_failure(it, "not_text", ctype[:100])
            continue
        path = TEXTS / it["source"] / f"{it['id']}.{ext}"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        used += len(data)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"{it['id']}\t{path.relative_to(HERE).as_posix()}\t{len(data)}\t{it['free_text_url']}\n")
    print(f"done, {used / 1024 ** 2:.0f} MB on disk", flush=True)
    return 0


if __name__ == "__main__":
    try:
        code = main()
    finally:
        release_lock()      # a lock outliving the run would need a human; a stale one is stepped over anyway
    sys.exit(code or 0)
