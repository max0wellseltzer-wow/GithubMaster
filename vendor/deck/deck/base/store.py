"""Where Deck keeps its state, and how desktop and cloud sessions share it.

Local: one JSON file, DECK_HOME/state.json (DECK_HOME defaults to ~/.deck).
Shared: when a remote is set (`deck remote set OWNER/REPO`), the same JSON lives in that GitHub repo on its own
branch (default `deck-state`), read and written with `gh api` contents calls. A write carries the sha it read, so
two writers cannot overwrite each other: the loser re-reads and replays its change. Offline, changes wait in
DECK_HOME/pending.jsonl and go up at the next sync.
"""
import base64
import calendar
import contextlib
import json
import os
import pathlib
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time

EMPTY = {"rev": 0, "focus": None, "projects": {}, "tasks": [], "sessions": {}, "log": [], "notes": {},
         "queue": [], "runs": [], "next_id": 1, "decisions": [], "people": {}}


def home() -> str:
    h = os.environ.get("DECK_HOME") or os.path.join(os.path.expanduser("~"), ".deck")
    os.makedirs(h, exist_ok=True)
    return h


_knob_cfg = {"key": None, "data": {}}


def knobs_set() -> dict:
    """config.json "knobs": {NAME: value}, read again only when the file changed (hooks call knob() often)."""
    p = path("config.json")
    try:
        st = os.stat(p)
    except OSError:
        return {}
    key = (p, st.st_mtime_ns, st.st_size)
    if _knob_cfg["key"] != key:
        got = _read_json(p, {})
        _knob_cfg.update(key=key, data=dict(got.get("knobs") or {}) if isinstance(got, dict) else {})
    return _knob_cfg["data"]


def knob_source(name: str) -> str:
    """Where a knob's value comes from: env, config or default."""
    if os.environ.get(name):
        return "env"
    return "config" if name in knobs_set() else "default"


def knob(name: str, default: int) -> int:
    """An integer setting: the environment (DECK_*) first, then config.json "knobs" (`deck knobs NAME VALUE`), else
    default; a bad value is the default."""
    try:
        return int(os.environ.get(name) or knobs_set().get(name, default))
    except (TypeError, ValueError):
        return default


def kind_dirs(kind: str) -> list:
    """Where Deck finds its TOML kinds (strings, trees, flows, systems): shipped with Deck, then DECK_HOME/<kind>,
    then config "<kind-singular>_dirs" (e.g. "string_dirs"); only those that exist."""
    dirs = [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), kind), os.path.join(home(), kind)]
    dirs += [os.path.expanduser(d) for d in config().get(kind.rstrip("s") + "_dirs", [])]
    return [d for d in dirs if os.path.isdir(d)]


def path(name: str) -> str:
    return os.path.join(home(), name)


def now() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())


def _read_json(p: str, default):
    try:
        with open(p, encoding="utf-8-sig") as f:  # Notepad and PowerShell 5 put a byte order mark before the text
            return json.load(f)
    except (OSError, ValueError):
        return default


def _replace(tmp: str, p: str, text: str, tries: int = 8) -> None:
    """os.replace, waiting out Windows' sharing locks: a running Claude, an editor or Defender holding the target
    gives WinError 5/32 for a moment. Still locked after the retries: write over the file in place (it can be
    opened for writing even when it cannot be replaced), and only then give up."""
    for i in range(tries):
        try:
            os.replace(tmp, p)
            return
        except PermissionError:
            if i == tries - 1:
                break
            time.sleep(0.05 * (i + 1))
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)


def _write_json(p: str, data, pretty: bool = True) -> None:
    """Whole or not at all: a private temp file, flushed to disk, then renamed over the old one. A crash or a full
    disk mid-write leaves the old file as it was, and two writers never share a temp file. pretty: indented for a
    file Max reads or edits (config.json). The state is written compact: indenting makes json use its pure-Python
    encoder, 95% of a write's time (2 MB state: 240 ms vs 20 ms)."""
    write_text(p, json.dumps(data, indent=1, sort_keys=True) if pretty
               else json.dumps(data, sort_keys=True, separators=(",", ":")))


def write_text(p: str, text: str, mode: int = 0) -> None:
    """Whole or not at all (see _write_json): a reader never sees an empty or half-written file. The new file keeps the
    old one's rights: chmod 600 stays (Windows: a new file has its folder's). mode: 0o600 for a file that no other
    account on this machine may read, whatever rights it had."""
    tmp = f"{p}.{os.getpid()}.{threading.get_ident()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8", opener=lambda name, flags: os.open(name, flags, mode or 0o666)) as f:
            with contextlib.suppress(OSError):  # no old file, or a disk without modes
                if os.name != "nt" and not mode:  # there the mode is only the read-only mark, which would stop the next write
                    shutil.copymode(p, tmp)
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        _replace(tmp, p, text)
    finally:
        if os.path.exists(tmp):
            with contextlib.suppress(OSError):
                os.remove(tmp)


def secret(name: str, size: int) -> str:
    """The key in DECK_HOME/NAME, made at its first use and readable by the owner alone. An empty file (a start cut
    short, by an older Deck) holds no key: a new one is made."""
    p = path(name)
    with contextlib.suppress(FileNotFoundError):
        with open(p, encoding="utf-8") as f:
            key = f.read().strip()
        if key:
            with contextlib.suppress(OSError):
                os.chmod(p, 0o600)  # an older Deck wrote it for every account to read
            return key
    write_text(p, secrets.token_urlsafe(size), 0o600)
    return secret(name, size)


def save_state(s: dict) -> None:
    _write_json(path("state.json"), s, pretty=False)


class _Settings(dict):
    """config.json as it was read: text is what stood in the file, so that a save knows which settings this one changed."""
    text = ""


def _config_on_disk() -> dict:
    """config.json as it stands; {} when there is none, or nothing in it. ValueError when something is there that
    cannot be read: that is not the same as no settings."""
    p = path("config.json")
    try:
        with open(p, encoding="utf-8-sig") as f:
            text = f.read()
        cfg = json.loads(text) if text.strip() else {}
    except FileNotFoundError:
        return _Settings()
    except (OSError, ValueError) as e:
        raise ValueError(f"{p} cannot be read ({e})") from e
    if not isinstance(cfg, dict):
        raise ValueError(f"{p} is not a JSON object but {type(cfg).__name__}")
    cfg = _Settings(cfg)
    cfg.text = text
    return cfg


class _Unread(dict):
    """What config() gives while config.json cannot be read: every default. save_config never writes it back, not even
    when the file can be read again by then (on Windows a file held by an editor or a scanner is refused for a moment)."""


def config() -> dict:
    """The settings, for reading: every default while config.json cannot be read (`deck doctor` says so)."""
    try:
        return _config_on_disk()
    except ValueError:
        return _Unread()


def save_config(cfg: dict) -> None:
    """Refused while config.json cannot be read: cfg was built on config()'s defaults, so writing it would wipe every
    setting the owner's file still holds. What another command changed in the file since cfg was read stays."""
    with lock("config.lock"):
        try:
            old = _config_on_disk()
        except ValueError as e:
            raise ValueError(f"{e}. The setting was not saved: fix that file, or move it away to start from the defaults") from e
        if isinstance(cfg, _Unread):
            raise ValueError(f"{path('config.json')} could not be read a moment ago. The setting was not saved: try again")
        new = _joined(json.loads(cfg.text.strip() or "{}"), cfg, old) if isinstance(cfg, _Settings) else cfg
        _write_json(path("config.json"), new)
    if isinstance(cfg, _Settings):
        cfg.text = json.dumps(cfg)  # saved twice, it is the second change that counts
    _amend(old, new)


def _joined(was, mine, disk):
    """disk with what was changed between was and mine, down to one key of a table or one entry of a list."""
    if disk == was:
        return mine
    if isinstance(mine, dict) and isinstance(disk, dict):
        was = was if isinstance(was, dict) else {}
        out = {k: v for k, v in disk.items() if k in mine or k not in was}
        return out | {k: _joined(was.get(k), v, disk.get(k)) for k, v in mine.items() if k not in was or v != was[k]}
    if isinstance(mine, list) and isinstance(disk, list):
        was = was if isinstance(was, list) else []
        return [x for x in disk if x in mine or x not in was] + [x for x in mine if x not in was and x not in disk]
    return mine


def _amend(old: dict, new: dict) -> None:
    """The amendments log: every config change, key by key, with who made it (DECK_HOME/amendments.jsonl)."""
    from deck.base import people
    who = "claude" if os.environ.get("CLAUDECODE") == "1" and os.environ.get("DECK_HUMAN") != "1" else people.me()
    rows = [{"t": now(), "who": who, "key": k, "old": old.get(k), "new": new.get(k)}
            for k in sorted(set(old) | set(new)) if old.get(k) != new.get(k)]
    if not rows:
        return
    try:
        with open(path("amendments.jsonl"), "a", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, sort_keys=True, default=str) + "\n")
    except OSError:
        pass


@contextlib.contextmanager
def lock(name: str = "state.lock", wait: float | None = None):
    """A file lock that works on Windows and Linux. A lock not touched for 30 s is taken as left by a dead process.
    The holder touches it every few seconds while it holds it (a shared-state write can take a minute of gh/git
    calls), and on release removes it only if it is still its own, so a long holder is never robbed and never
    removes the next holder's lock."""
    p = path(name)
    if wait is None:  # 10 s, or DECK_LOCK_WAIT where a loaded machine needs longer (CI on Max's PC); a caller's own stays
        wait = max(10.0, float(os.environ.get("DECK_LOCK_WAIT") or 0))
    end = time.time() + wait
    mine = f"{os.getpid()} {threading.get_ident()} {time.time_ns()}"
    while True:
        try:
            fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, mine.encode())
            os.close(fd)
            break
        except (FileExistsError, PermissionError):  # Windows: a lock file the holder is deleting refuses access
            try:
                if time.time() - os.path.getmtime(p) > 30:
                    with lock(name + ".old", wait=0):  # one at a time, and look again: another command may have removed it
                        if time.time() - os.path.getmtime(p) > 30:  # and taken the lock since, which is not old
                            os.remove(p)
                    continue
            except OSError:
                pass  # gone, being deleted, or another command is at it: try again, but within the deadline
            if time.time() > end:
                raise TimeoutError(f"deck: {p} is held by another command")
            time.sleep(0.05)
    done = threading.Event()

    def beat():
        while not done.wait(LOCK_BEAT):
            with contextlib.suppress(OSError):
                os.utime(p)
    threading.Thread(target=beat, daemon=True).start()
    held = _held_here()
    held.add(p)
    try:
        yield
    finally:
        held.discard(p)
        done.set()
        with contextlib.suppress(OSError):
            with open(p, encoding="utf-8") as f:
                held_by = f.read()
            if held_by == mine:
                os.remove(p)


def drop_old(p: str, old) -> None:
    """Remove the lock file p that a dead command left: one at a time, and only if old() still says so then. Another
    command may have cleared it and taken the lock since it was found."""
    with contextlib.suppress(OSError):  # another is at it (TimeoutError), or it is gone: the caller looks again
        with lock(re.sub(r"[^\w.-]", "_", p)[-90:] + ".old", wait=0):
            if old():
                os.remove(p)


_HOLDS = threading.local()


def _held_here() -> set:
    """The lock files this thread holds now."""
    if not hasattr(_HOLDS, "paths"):
        _HOLDS.paths = set()
    return _HOLDS.paths


LOCK_BEAT = 5.0  # seconds between the holder's touches: well under the 30 s that marks a lock as dead


def fresh() -> dict:
    return json.loads(json.dumps(EMPTY))


READ_WAIT = 2.0  # seconds a state.json that cannot be read is tried again before it counts as broken


def _read_state(p: str, wait: float) -> tuple[dict | None, str]:
    """(state, why not). A file another command is swapping in right now refuses to open on Windows (WinError 5/32),
    and _replace's last resort writes in place, so a reader can meet half a file. Both pass within moments: try again."""
    end = time.time() + wait
    while True:
        try:
            with open(p, encoding="utf-8") as f:
                s = json.load(f)
            return (s, "") if isinstance(s, dict) else (None, f"not an object but {type(s).__name__}")
        except FileNotFoundError:
            return fresh(), ""
        except (OSError, ValueError) as e:
            if time.time() > end:
                return None, f"unreadable: {type(e).__name__}: {e}"
        time.sleep(0.05)


def load_local() -> dict:
    """The state on this machine. Most readers hold no lock. One of them used to take a state.json that was being
    swapped at that moment for a broken one, move it aside and put back the copy from before the last change: with six
    sessions writing, one log line or note was lost (CI on Max's PC, 2026-12-24). So a file is called broken only
    after READ_WAIT, and only the lock's holder may repair it, after one more look."""
    p = path("state.json")
    s, why = _read_state(p, READ_WAIT)
    if s is None:
        if path("state.lock") in _held_here():
            s = _recover(p, why)
        else:
            try:
                with lock():
                    s, why = _read_state(p, 0)
                    if s is None:
                        s = _recover(p, why)
            except TimeoutError:  # a long holder: show the newest good copy, touch nothing
                s = _newest_copy()[1] or fresh()
    return _mend(s, "state.json", "DECK_HOME/undo/")


def _mend(s: dict, name: str, old: str) -> dict:
    """A key of the wrong type (a hand edit, an old Deck) goes back to empty, said once; so does a null, which holds
    nothing to say; a key that is missing (a state an older Deck wrote) is made. next_id goes back to past the numbers
    in use, or T1 would be given out twice."""
    count = isinstance(s.get("next_id"), int)
    for k, v in EMPTY.items():
        if v is not None and not isinstance(s.get(k, v), type(v)):
            if s[k] is not None:
                from deck.base import errlog
                errlog.note("state repair", f"{name} {k} was {type(s[k]).__name__}, not {type(v).__name__}: reset "
                                            f"(the old value is in {old})", quiet=True)
            s[k] = json.loads(json.dumps(v))
        s.setdefault(k, json.loads(json.dumps(v)))
    if not count:
        s["next_id"] = 1 + max((int("0" + re.sub(r"\D", "", n)) for n in _things(s) if n.split(":")[0] in BY_NEXT), default=0)
    return s


def undo_copies() -> list:
    """The names in DECK_HOME/undo/, oldest first. A name holds the time in UTC (20261225-T013000Z-...); an older Deck
    wrote local time (20261225-013000-...), which east of UTC is ahead of it."""
    def made(name: str) -> tuple:
        try:
            if name[9:10] == "T":
                return calendar.timegm(time.strptime(name[:17], "%Y%m%d-T%H%M%SZ")), name
            t = here = calendar.timegm(time.strptime(name[:15], "%Y%m%d-%H%M%S"))
            for _ in "ab":  # how far the clock on the wall is ahead then: asked twice, for the days it changes
                t = here - (calendar.timegm(time.localtime(t)) - t)
            return t, name
        except (ValueError, OverflowError, OSError):
            return 0, name
    d = path("undo")
    return sorted((f for f in os.listdir(d) if f.endswith(".json")), key=made) if os.path.isdir(d) else []


def _newest_copy() -> tuple[str, dict | None]:
    """(name, state) of the newest good copy in DECK_HOME/undo/, or ("", None)."""
    d = path("undo")
    for name in reversed(undo_copies()):
        got = _read_json(os.path.join(d, name), None)
        if isinstance(got, dict) and isinstance(got.get("tasks", []), list):
            return name, got
    return "", None


def _recover(p: str, why: str) -> dict:
    """state.json is broken. Keep it aside (state.json.broken-TIME), and bring back the newest good copy from
    DECK_HOME/undo/ (one is kept before every change). A broken file is never silently replaced by an empty state:
    that would lose every task. Said in DECK_HOME/errors.jsonl, which `deck doctor` shows."""
    from deck.base import errlog
    aside = f"{p}.broken-{time.strftime('%Y%m%d-%H%M%S')}"
    name, got = _newest_copy()
    with contextlib.suppress(OSError):  # with a copy to bring back, the broken file stays until that is in its place:
        shutil.copy(p, aside) if got is not None else os.replace(p, aside)  # none there at all would read as a new Deck
    if got is not None:
        with contextlib.suppress(OSError):
            _write_json(p, got)
        errlog.note("state recovered", f"state.json {why}; kept as {os.path.basename(aside)}, "
                                       f"restored undo/{name} (rev {got.get('rev')})")
        return got
    errlog.note("state recovered", f"state.json {why}; kept as {os.path.basename(aside)}, no good copy in undo/: "
                                   f"started empty")
    return fresh()


# ---- remote (GitHub contents API through gh) ----

def remote(cfg: dict | None = None) -> dict | None:
    r = (config() if cfg is None else cfg).get("remote")
    return r if r and r.get("repo") else None


def _gh(args: list, body: dict | None = None) -> tuple[int, str]:
    try:
        p = subprocess.run(["gh", "api", *args] + (["--input", "-"] if body is not None else []),
                           input=json.dumps(body) if body is not None else None,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    except (OSError, subprocess.TimeoutExpired) as e:
        return 99, str(e)
    return p.returncode, (p.stdout or p.stderr)


def pull_remote(r: dict) -> tuple[dict | None, str | None, str]:
    """Returns (state, sha, error). state None + error '' means the file does not exist yet."""
    if r.get("via") == "git":
        return _git_pull(r)
    code, out = _gh([f"repos/{r['repo']}/contents/{r.get('path', 'deck/state.json')}?ref={r.get('branch', 'deck-state')}"])
    if code != 0:
        if "Not Found" in out or "404" in out:
            return None, None, ""
        return None, None, out.strip()[:200] or f"gh exit {code}"
    try:
        meta = json.loads(out)
        raw = meta.get("content") or ""
        if meta.get("encoding") == "none" or not raw:  # over 1 MB the contents API leaves content out: read the blob
            code, out = _gh([f"repos/{r['repo']}/git/blobs/{meta['sha']}"])
            if code != 0:
                return None, None, out.strip()[:200] or f"gh exit {code}"
            raw = json.loads(out).get("content") or ""
        state = json.loads(base64.b64decode(raw).decode("utf-8"))
    except (ValueError, KeyError, AttributeError) as e:
        return None, None, _unreadable(e)
    if not isinstance(state, dict):
        return None, None, _unreadable(f"not an object but {type(state).__name__}")
    return state, meta["sha"], ""


def _unreadable(why) -> str:
    """The shared copy cannot be read (a bad hand edit, a cut push). Said once in errors.jsonl; the caller keeps
    changes local and pending, as when offline, so one bad file never blocks every change."""
    from deck.base import errlog
    msg = f"shared state unreadable: {type(why).__name__ + ': ' if isinstance(why, Exception) else ''}{why}"[:200]
    errlog.note("shared state", msg + " (changes stay local until it is fixed; deck sync retries)", quiet=True)
    return msg


HANDOFF_DIR = "handoffs"  # next to the state file on the state branch: deck/handoffs/


def archive_handoff(text: str, who: str = "", ref: str = "") -> str:
    """Every handoff, kept for good: one markdown file each in DECK_HOME/handoffs-all/ and, with a remote, committed
    to the state branch as deck/handoffs/NAME.md with the next push (one file each: two machines never conflict).
    Returns the file name."""
    slug = re.sub(r"[^\w-]+", "-", ref or "deck").strip("-")[:40] or "deck"
    name = time.strftime("%Y-%m-%d-%H%M%S", time.gmtime()) + f"-{slug}-{secrets.token_hex(2)}.md"
    body = f"# Handoff: {ref or '-'}\n\nwhen: {now()} UTC\nwho: {who or '-'}\n\n{text.strip()}\n"
    for d in ("handoffs-all",) + (("handoffs-out",) if remote() else ()):
        os.makedirs(path(d), exist_ok=True)
        with open(os.path.join(path(d), name), "w", encoding="utf-8") as f:
            f.write(body)
    return name


def _outbox() -> list:
    d = path("handoffs-out")
    out = []
    for n in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        try:
            with open(os.path.join(d, n), encoding="utf-8") as f:
                out.append((n, f.read()))
        except OSError:
            continue
    return out


def _sent(names: list) -> None:
    for n in names:
        try:
            os.remove(os.path.join(path("handoffs-out"), n))
        except OSError:
            pass


def _hand_path(r: dict, name: str) -> str:
    base = os.path.dirname(r.get("path", "deck/state.json"))
    return (base + "/" if base else "") + HANDOFF_DIR + "/" + name


def push_remote(r: dict, state: dict, sha: str | None) -> tuple[bool, str]:
    if r.get("via") == "git":
        return _git_push(r, state, sha)
    body = {"message": f"deck rev {state['rev']}", "branch": r.get("branch", "deck-state"),
            "content": base64.b64encode(json.dumps(state, indent=1, sort_keys=True).encode()).decode()}
    if sha:
        body["sha"] = sha
    code, out = _gh(["-X", "PUT", f"repos/{r['repo']}/contents/{r.get('path', 'deck/state.json')}"], body)
    if code == 0:
        done = []
        for name, text in _outbox():  # the handoff archive: new files only, so no sha and no race
            c2, _ = _gh(["-X", "PUT", f"repos/{r['repo']}/contents/{_hand_path(r, name)}"],
                        {"message": f"deck handoff {name}", "branch": r.get("branch", "deck-state"),
                         "content": base64.b64encode(text.encode()).decode()})
            if c2 == 0:
                done.append(name)
        _sent(done)
        return True, ""
    if "not permitted through this proxy" in out:  # cloud proxies refuse API writes but allow git push
        ok, err = _git_push(r, state, sha)
        if ok:  # from now on read and write by git: an API read right after a git push can still be the old copy
            cfg = config()
            if (cfg.get("remote") or {}).get("repo") == r["repo"]:
                cfg["remote"] = dict(cfg["remote"], via="git")
                save_config(cfg)
        return ok, err
    return False, out.strip()[:200]


# what git tells its hooks about the repo they run for: with GIT_DIR set, git -C FOLDER is still that repo, not FOLDER
HOOK_ENV = ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
            "GIT_ALTERNATE_OBJECT_DIRECTORIES")


def _git(d: str, args: list, inp: str | None = None, env: dict | None = None) -> tuple[int, str]:
    """git in the folder d, also when a git hook (deck gatehook) started this Deck."""
    try:
        p = subprocess.run(["git", "-C", d, *args], input=inp, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60,
                           env={**{k: v for k, v in os.environ.items() if k not in HOOK_ENV}, **(env or {})})
    except (OSError, subprocess.TimeoutExpired) as e:
        return 99, str(e)
    return p.returncode, (p.stdout if p.returncode == 0 else p.stderr or p.stdout).strip()


def _git_fetch(r: dict) -> tuple[str, str, str | None, str]:
    """Fetch the state branch into DECK_HOME/remote-git. Returns (dir, head commit, file blob sha or None, error)."""
    d, br, fp = path("remote-git"), r.get("branch", "deck-state"), r.get("path", "deck/state.json")
    url = r.get("git_url") or f"https://github.com/{r['repo']}.git"
    if not os.path.isdir(os.path.join(d, ".git")):
        os.makedirs(d, exist_ok=True)
        _git(d, ["init", "-q"])
    _git(d, ["remote", "remove", "origin"])
    _git(d, ["remote", "add", "origin", url])
    code, out = _git(d, ["fetch", "-q", "--depth", "1", "origin", f"refs/heads/{br}"])
    if code != 0:
        return d, "", None, f"git fetch: {out[:180]}"
    _, head = _git(d, ["rev-parse", "FETCH_HEAD"])
    code, cur = _git(d, ["rev-parse", f"{head}:{fp}"])
    return d, head, (cur if code == 0 else None), ""


def _git_pull(r: dict) -> tuple[dict | None, str | None, str]:
    d, head, cur, err = _git_fetch(r)
    if err:
        return None, None, err
    if not cur:
        return None, None, ""
    code, out = _git(d, ["cat-file", "blob", cur])
    if code != 0:
        return None, None, f"git: {out[:180]}"
    try:
        state = json.loads(out)
    except ValueError as e:
        return None, None, _unreadable(e)
    if not isinstance(state, dict):
        return None, None, _unreadable(f"not an object but {type(state).__name__}")
    return state, cur, ""


def _git_push(r: dict, state: dict, sha: str | None) -> tuple[bool, str]:
    """The same write as push_remote, by git: one commit on the state branch, only if the file is still at `sha`
    (a contents-API sha is the file's git blob sha). A race reads as a 409, so mutate re-reads and replays."""
    br, fp = r.get("branch", "deck-state"), r.get("path", "deck/state.json")
    d, head, cur, err = _git_fetch(r)
    if err:
        return False, err
    if cur != sha:
        return False, "409 does not match (git)"
    _, blob = _git(d, ["hash-object", "-w", "--stdin"], json.dumps(state, indent=1, sort_keys=True))
    env = {"GIT_INDEX_FILE": os.path.join(d, ".git", "deck-index"), "GIT_AUTHOR_NAME": "deck",
           "GIT_AUTHOR_EMAIL": "deck@localhost", "GIT_COMMITTER_NAME": "deck", "GIT_COMMITTER_EMAIL": "deck@localhost"}
    box = _outbox()
    adds = []
    for name, text in box:  # the handoff archive rides in the same commit
        _, hb = _git(d, ["hash-object", "-w", "--stdin"], text)
        adds.append(["update-index", "--add", "--cacheinfo", f"100644,{hb},{_hand_path(r, name)}"])
    for args in (["read-tree", head], ["update-index", "--add", "--cacheinfo", f"100644,{blob},{fp}"], *adds):
        code, out = _git(d, args, env=env)
        if code != 0:
            return False, f"git: {out[:180]}"
    _, tree = _git(d, ["write-tree"], env=env)
    code, commit = _git(d, ["commit-tree", tree, "-p", head, "-m", f"deck rev {state['rev']}"], env=env)
    if code != 0:
        return False, f"git: {commit[:180]}"
    code, out = _git(d, ["push", "-q", "origin", f"{commit}:refs/heads/{br}"])
    if code == 0:
        _sent([n for n, _ in box])
        return True, ""
    if "rejected" in out or "non-fast-forward" in out or "fetch first" in out:
        return False, "409 does not match (git push raced)"
    return False, f"git push: {out[:180]}"


def ensure_branch(r: dict) -> str:
    """Create the state branch from the default branch if it is missing. Returns '' or an error. When gh cannot
    reach GitHub (not signed in, or it hangs: Max's PC, 2026-12-07) but git can see the branch, r is switched to
    git for reads and writes (r["via"] = "git") and that is no error."""
    code, out = _gh([f"repos/{r['repo']}/branches/{r.get('branch', 'deck-state')}"])
    if code == 0:
        return ""
    if code == 99 or "auth" in out.lower() or "timed out" in out.lower():
        url = r.get("git_url") or f"https://github.com/{r['repo']}.git"
        gcode, gout = _git(os.getcwd(), ["ls-remote", "--heads", url, r.get("branch", "deck-state")])
        if gcode == 0 and gout.strip():
            r["via"] = "git"
            return ""
    code, out = _gh([f"repos/{r['repo']}"])
    if code != 0:
        return out.strip()[:200]
    default = json.loads(out)["default_branch"]
    code, out = _gh([f"repos/{r['repo']}/git/ref/heads/{default}"])
    if code != 0:
        return out.strip()[:200]
    sha = json.loads(out)["object"]["sha"]
    code, out = _gh(["-X", "POST", f"repos/{r['repo']}/git/refs"],
                    {"ref": f"refs/heads/{r.get('branch', 'deck-state')}", "sha": sha})
    return "" if code == 0 else out.strip()[:200]


# ---- pending ops: changes made offline, replayed on the newest state ----

# What an op takes that an older Deck's does not. It waits beside the args ("also"), as that Deck may be the one that sends
# the change up: it then makes it as it always did, and does not drop it for a word it does not know. Not andon_clear's:
# without them an undo would lift a stop that is not its own, so there it is better dropped.
NEWER = {"step_done": ("sid",), "andon_pull": ("by",), "person_del": ("alone",), "note_set": ("was",), "note_del": ("was",),
         "queue_set": ("was", "mark", "at"), "ask_default": ("given",), "step_undo": ("was",), "plan_add": ("by",)}


def _waits(op: str, args: dict) -> dict:
    """The change as it stands in the pending file."""
    new = {k: v for k, v in args.items() if k in NEWER.get(op, ())}
    return {"op": op, "args": {k: v for k, v in args.items() if k not in new}, **({"also": new} if new else {}),
            "key": secrets.token_hex(6)}


def pending() -> list:
    """A line that is no JSON (an older Deck was cut off while it wrote) must not stop every later change: the lock's
    holder leaves it out for good and says so."""
    held = path("state.lock") in _held_here()
    try:
        with open(path("pending.jsonl"), encoding="utf-8", errors="replace") as f:
            lines = [x for x in f if x.strip()]
    except OSError as e:
        if held and not isinstance(e, FileNotFoundError):  # not the same as nothing waiting: the next write would lose it
            raise
        return []
    ops, cut = [], []
    for x in lines:
        try:
            ops.append(json.loads(x))
        except ValueError:
            cut.append(x)
    if cut and held:
        from deck.base import errlog
        errlog.note("waiting changes", f"{len(cut)} half-written line(s) in pending.jsonl left out: {cut[0].strip()}")
        _set_pending(ops)
    return ops


def _set_pending(ops: list) -> None:
    write_text(path("pending.jsonl"), "".join(json.dumps(o) + "\n" for o in ops))


# A number (T2, Q5, A3, step 2) is only good in the copy that gave it out: two machines that both work offline both make
# a T2. So a waiting change remembers what it made here ("made"), and the changes after it follow when it gets another
# number at the sync. Names are "kind:number", because letters repeat (S5 is a seed or a shown page, F1 a draft or a fork).
BY_NEXT = ("tasks", "queue", "notams", "seeds", "debts", "promises", "drafts")  # numbered from next_id
BY_SEQ = ("cards", "asks", "shows", "mail", "plans")  # numbered from control.seq
KIND_OF = {"tid": "tasks", "task": "tasks", "before": "tasks", "src": "tasks", "dst": "tasks", "qid": "queue",
           "nid": "notams", "aid": "asks", "cid": "cards", "ids": "mail", "key": "notes", "seed_drop.sid": "seeds",
           "show_seen.sid": "shows", "put_back.start": "tasks", "put_back.stop": "tasks",
           "debt_pay.did": "debts", "decision_revoke.did": "decisions", "promise_keep.pid": "promises",
           "plan_fired.pid": "plans", "plan_drop.pid": "plans", "draft_drop.fid": "drafts", "fork_set.fid": "forks",
           "approve.id": "queue", "drop.id": "queue", "reply.id": "asks", "seen.id": "shows", "undo.id": "cards"}  # verbs
STEP_OPS = ("step_done", "step_undo", "step_boss", "step_sha", "task_cue")  # their n is a step's place in the task
MADE = {"task_add": "tasks", "task_split": "tasks", "step_add": "steps", "queue_add": "queue", "notam_add": "notams",
        "seed_add": "seeds", "debt_add": "debts", "promise_add": "promises", "draft_add": "drafts", "fork_add": "forks",
        "decide": "decisions", "question_ask": "notes", "control_card": "cards", "ask_max": "asks", "show_add": "shows",
        "mail_send": "mail", "plan_add": "plans"}
BY_TASK = ("waits.json", "task_stashes.json", "forecasts.json", "bounties.json", "confidence.json",
           "widened.json")  # this machine's files that are {task id: ...}


def _things(s: dict) -> dict:
    """{name: thing}: all that the ops number, in the order it was made."""
    c = s.get("control") or {}
    rows = [(k, x.get("id"), x) for k in BY_NEXT + ("forks", "decisions") for x in s.get(k) or []]
    rows += [(k, x.get("id"), x) for k in ("cards", "mail") for x in c.get(k) or []]
    rows += [(k, i, x) for k in ("asks", "shows", "plans") for i, x in (c.get(k) or {}).items()]
    rows += [("notes", k, n) for k, n in (s.get("notes") or {}).items() if k.startswith("q-")]
    rows += [("steps", f"{t.get('id')}.{n}", x) for t in s.get("tasks") or [] for n, x in enumerate(t.get("steps") or [], 1)]
    return {f"{k}:{i}": x for k, i, x in rows}


def _count_made(s: dict) -> tuple:
    """What changes with every new name in _things, and costs next to nothing to read: most changes (a log line, a tick)
    make nothing, and to list all names of a large state before and after each of them took a second for 120 changes."""
    return (s["next_id"], _next(s, BY_SEQ), len(s.get("decisions") or []), len(s.get("forks") or []), len(s.get("notes") or {}),
            sum(len(t.get("steps") or []) for t in s["tasks"]))


def _words(x: dict) -> str:
    return next((str(x[k]) for k in ("title", "text", "string", "when", "ref", "verb") if x.get(k)), "")


def _guess(o: dict, s: dict, taken: set) -> list:
    """What a change made, for one that was written down without it (an older Deck): the thing of its kind with its time
    stamp, best the one with its words too."""
    a, kind = o["args"], MADE.get(o["op"], "-")
    if kind == "steps":
        kind += f":{_task_name(a.get('tid'))}."
    mine = [(n, x) for n, x in _things(s).items() if n.startswith(kind) and n not in taken and a.get("t") in
            (x.get("created"), x.get("t", a.get("t") if "." in kind else None), *(h.get("t") for h in x.get("history") or []))]
    if o["op"] == "task_split":
        return [n for n, x in mine if x.get("split_of")]
    words = [a[k] for k in ("title", "text", "string") if a.get(k)]
    same = [n for n, x in mine if any(_words(y) in words for y in (x, *(x.get("history") or [])))]
    return (same or [n for n, _ in mine if kind[:5] != "steps"])[:1]


def _task_name(tid) -> str:
    """As core._task reads it: 2, t2 and T2 are one task."""
    return re.sub(r"^(\d+)$", r"T\1", str(tid).upper())


def _renamed(op: str, args: dict, to: dict) -> dict:
    """args with every number in them as `to` ({old name: new name}) has it."""
    if not to:
        return args

    def new(kind, v):
        if isinstance(v, list):
            return [new(kind, x) for x in v]
        name = _task_name(v) if kind == "tasks" else str(v) if kind == "notes" else str(v).upper()
        if kind == "notes":  # what is kept under a task's own key moves with the task
            name = re.sub(r"^(episode-|hindsight-|q-)(T\d+)", lambda m: m.group(1) + new("tasks", m.group(2)), name) \
                if f"notes:{name}" not in to else name
            v = name
        return to.get(f"{kind}:{name}", f":{v}").split(":", 1)[1] if isinstance(v, str) else v
    out = dict(args)
    for k, v in args.items():
        kind = KIND_OF.get(f"{op}.{k}") or KIND_OF.get(k)
        if kind and v:
            out[k] = new(kind, v)
        elif k == "n" and op in STEP_OPS:
            at = to.get(f"steps:{_task_name(args.get('tid') or args.get('task'))}.{str(v).lstrip('+0')}")
            out[k] = type(v)(at.rsplit(".", 1)[1]) if at else v
    if op == "control_card":  # what the card did, and what would undo it
        out["params"] = _renamed(args["verb"], args.get("params") or {}, to)
        if args.get("undo"):
            out["undo"] = {**args["undo"], "args": _renamed(args["undo"]["op"], args["undo"]["args"], to)}
            if "back" in args["undo"]:
                out["undo"]["back"] = _renamed("put_back", args["undo"]["back"], to)
    if op == "plan_add":  # a plan's words are orders, not prose: "start T2" must start the same task
        def word(m):
            return next((to[k].split(":", 1)[1] for k in (f"{x}:{m.group(0).upper()}" for x in ("tasks", "queue", "asks"))
                         if k in to), m.group(0))
        out.update({k: re.sub(r"\b[TQAtqa]\d+\b", word, args[k]) for k in ("when", "then")},
                   cond={k: re.sub(r"^[TA]\d+$", word, v) if isinstance(v, str) else v for k, v in args["cond"].items()})
    return out


def _next(s: dict, kinds: tuple, n: int = 0) -> int:
    """The next number of these kinds; with n, set to it."""
    if kinds is BY_NEXT:
        s["next_id"] = n or s["next_id"]
        return s["next_id"]
    if n:
        s.setdefault("control", {})["seq"] = n - 1
    return (s.get("control") or {}).get("seq", 0) + 1


def _numbers(made: list, kinds: tuple) -> list:
    return [int(re.sub(r"\D", "", n)) for n in made if n.split(":")[0] in kinds]


def _replay(state: dict, ops: list, registry: dict, strict_last: bool = True, to: dict | None = None,
            here: dict | None = None) -> list:
    """Apply ops in order. The last one (the change being made now) raises on error, so nothing is saved;
    older pending ops that no longer fit (task gone) are dropped instead of blocking every later change.
    to: given when these ops were first applied to another copy (here, this machine's). A thing they made keeps its number
    unless another machine has given that out since; to is then filled with {old name: new name}."""
    _mend(state, "the shared state's", "the state branch's history")  # one from this machine is whole by now
    old = to is not None
    if old:
        taken = {n for o in ops for n in o.get("made") or []}
        for o in ops[:-1] if strict_last else ops:
            if "made" not in o:
                o["made"] = _guess(o, here or {}, taken)
                taken.update(o["made"])
    free = {k: _next(state, k) for k in (BY_NEXT, BY_SEQ)}  # from here on no number was given out by anyone else
    past = {k: 1 + max(_numbers([n for o in ops for n in o.get("made") or []], k), default=0) for k in free}
    out, names = [], None
    for i, o in enumerate(ops):
        key, made = o.get("key"), o.get("made") or []
        if key and key in state.get("applied", []):  # idempotency key (#58): a replayed op that already landed
            out.append("already applied")
            if old:
                _pair(made, (state.get("landed") or {}).get(key) or _guess(o, state, set()), "", to)
            continue
        if key:
            keys = state.get("applied", []) + [key]
            state["applied"] = keys[-max(APPLIED_KEEP + len(ops), len(keys) - 2):]
        if key and names is None:
            names = set(_things(state))
        high = {}
        for k in free if old else ():
            want, now_ = min(_numbers(made, k), default=0), _next(state, k)
            if want and want >= free[k] and (o["op"] != "task_split" or now_ == free[k]):  # a split may make more than here
                high[k] = now_
                _next(state, k, want)
            elif want:
                _next(state, k, max(now_, past[k]))
        args, count = _renamed(o["op"], {**o["args"], **(o.get("also") or {})}, to or {}), _count_made(state)
        if strict_last and i == len(ops) - 1:
            out.append(registry[o["op"]](state, **args))
        else:
            try:
                out.append(registry[o["op"]](state, **args))
            except Exception as e:
                out.append(f"error: {e}")
                if key:  # it did nothing here: were it sent again (an answer that got lost), it must say so again
                    state["applied"].pop()
        same = _count_made(state) == count
        for k, was in high.items():
            free[k] = _next(state, k)
            _next(state, k, max(was, free[k]))
        if key:
            now = {} if same else _things(state)
            new = [n for n in now if n not in names]
            names = names if same else set(now)
            if old:
                _pair(made, new, str(out[-1]), to)
            else:
                o["made"] = new
            landed = dict(state.get("landed") or {}, **({key: new} if new else {}))
            if landed:  # for a change whose answer got lost: what it made there (applied stays a plain list for older Decks)
                state["landed"] = {k: landed[k] for k in state["applied"] if k in landed}
        state["rev"] += 1
    return out


def _dropped(ops: list, results: list) -> str:
    """The waiting changes that no longer fitted the shared copy, for the message; "" when all went up. What each of them
    said is nowhere else by now, so it is kept whole in errors.jsonl (deck errors)."""
    from deck.base import errlog
    lost = [(o, x[7:].strip("'\"")) for o, x in zip(ops, results) if str(x).startswith("error: ")]
    for o, why in lost:
        said = json.dumps({k: v for k, v in o["args"].items() if v and k != "t"}, ensure_ascii=False)
        row = f"dropped, for {why}: {o['op']} {said}"
        for i in range(0, len(row), 300):  # what one line of errors.jsonl holds
            errlog.note("sync", row[i:i + 300], quiet=True)
    return f"{len(lost)} change(s) made offline no longer fit and were dropped (what they said: deck errors): " + \
        ", ".join(f"{o['op']} ({why})" for o, why in lost[:5]) if lost else ""


def _pair(made: list, there: list, said: str, to: dict) -> None:
    """What a change made here is, one by one, what it made there. When it made nothing there, what its answer names ("D3
    already says that"), else a name nothing has: the changes after it are then dropped, never done to something else."""
    for n in made:
        kind = n.split(":")[0]
        got = next((x for x in there if x.split(":")[0] == kind), "")
        there = [x for x in there if x != got]
        if not got and said:
            got = f"{kind}:{re.match(r'[^ :;]*', said).group(0)}"
        if got and got != n:
            to[n] = got


def _moved(to: dict, here: dict, there: dict) -> str:
    """After a sync that gave things made here another number: this machine's own files follow, and the old numbers are
    kept in DECK_HOME/moved.json so that one typed from memory is asked about once (mistaken). Returns the news."""
    tasks = {a.split(":")[1]: b.split(":")[1] for a, b in to.items() if a.startswith("tasks:")}
    for name in BY_TASK if tasks else ():
        rows = _read_json(path(name), None)
        if isinstance(rows, dict) and set(rows) & set(tasks):
            _write_json(path(name), {tasks.get(k, k): v for k, v in rows.items()})
    have, mine = _things(there), _things(here)
    news = {}
    for a, b in to.items():
        task = a.split(":")[1].split(".")[0]
        if b in have and not a.startswith("mail:") and not (a.startswith("steps:") and task in tasks):
            news[a] = [b, _words(mine.get(a) or {})[:60]]
    if not news:
        return ""
    _write_json(path("moved.json"), {**(_read_json(path("moved.json"), None) or {}), **news})
    rows = [f"{_say(a)} ({w}) is now {_say(b)}" for a, (b, w) in sorted(news.items(), key=lambda x: x[0][:6] == "cards:")]
    return "; ".join(rows[:10]) + (f" and {len(rows) - 10} more" if rows[10:] else "") + \
        ": another machine had given out the same number"


def _say(name: str) -> str:
    kind, num = name.split(":", 1)
    return num.replace(".", " step ") if kind == "steps" else num


_typed = threading.local()


def typed(words) -> set:
    """The words a person or a session gave for what this thread does now (a command line, a button's form). Returns the
    ones before."""
    was = getattr(_typed, "words", set())
    _typed.words = {x.upper() for w in words for x in re.findall(r"[\w-]+", str(w))}
    return was


def mistaken(op: str, args: dict) -> str:
    """Why a change must not go on yet, or "": a number in it was typed, and on this machine it was something else until a
    sync gave it to another machine's thing. Asked once per number."""
    gone, words = _read_json(path("moved.json"), None) or {}, getattr(_typed, "words", set())
    for old, (new, what) in gone.items():
        num = old.split(":", 1)[1].upper()
        said = {num.rsplit(".", 1)[1]} if old.startswith("steps:") else {num, num[1:]}  # "tick 2" names no task
        if _renamed(op, args, {old: new}) != args and words & said:
            _write_json(path("moved.json"), {k: v for k, v in gone.items() if k != old})
            now_is = _words(_things(load_local()).get(old) or {})
            return (f"since the last sync {_say(old)} is another machine's ({now_is[:60]}); yours ({what}) is now "
                    f"{_say(new)}. Nothing was done: say it again with the number you mean")
    return ""


APPLIED_KEEP = 200  # idempotency keys kept in the state, and as many more as wait at once: after a long stretch offline
# the answer may get lost, and each must be known when all are sent again. Then every change lets go of one of them.
due = {"sync": False}  # a change here waits only for the sync that gives out new numbers (core.command runs it)


def mutate(op: str, args: dict, registry: dict, sure: bool = False):
    """Apply one named change. Shared state: read newest, apply, write with sha check, retry on a race. sure: a claim
    that another machine may make too counts only once the shared copy holds it, so it never waits here as pending."""
    with lock():
        cfg = config()  # read once: a file that is held for a moment must not count as "no remote" now and as read after it
        r = remote(cfg)
        cut_off = isinstance(cfg, _Unread) and os.path.exists(path("pulled"))  # it was shared, and where
        # is in the file that cannot be read: as when offline, or the next sync would put the shared copy over this change
        if not r and not cut_off:
            s = load_local()
            res = _replay(s, [{"op": op, "args": args}], registry)[0]
            _keep_undo(op)
            save_state(s)
            return res
        ops = pending() + [_waits(op, args)]

        def later():  # apply locally, keep the op for the next sync
            s = load_local()
            res = _replay(s, ops[-2:], registry)[-1]  # the one before too: not in the state yet if it was cut off here
            _keep_undo(op)
            _set_pending(ops)  # first: cut off after it, the change comes with the next one; after save_state alone, the
            try:  # next sync would take it away again
                save_state(s)
            except OSError:
                _set_pending(ops[:-1])  # said to have failed, so it must not go up
                raise
            return res
        if cut_off:
            return later()
        for _ in range(4):
            base, sha, err = pull_remote(r)
            if err and sure:
                raise RuntimeError(f"the shared copy cannot be read ({err})")
            if err:  # offline
                return later()
            s, to = base or load_local(), {}
            results = _replay(s, ops, registry, to=to, here=load_local() if ops[1:] else None)
            if to:  # numbers change at a sync, never under a command that still holds the old ones
                due["sync"] = True
                if sure:
                    raise RuntimeError("changes made here offline must be sent first (deck sync)")
                return later()
            ok, perr = push_remote(r, s, sha)
            if ok:
                _keep_undo(op)  # shared mode keeps undo copies too: a broken state.json is restored from them
                save_state(s)
                _set_pending([])
                _touch_pulled()
                lost = _dropped(ops[:-1], results)
                if lost:
                    print(f"deck: {lost}", file=sys.stderr)
                return results[-1]
            if sure:  # refused, or its answer was lost: read again, and the change's key says whether it landed
                continue
            if "409" not in perr and "422" not in perr and "does not match" not in perr:
                return later()
        raise RuntimeError("deck: shared state kept changing under this write; try again" if not sure else
                           f"the shared copy did not take the change ({perr})")


UNDO_KEEP = 20


def _keep_undo(op: str) -> None:
    """Before a local write: the state as it was goes to DECK_HOME/undo/ (newest UNDO_KEEP kept). Never raises."""
    src = path("state.json")
    if not os.path.isfile(src):
        return
    try:
        d = path("undo")
        os.makedirs(d, exist_ok=True)
        now = time.time()  # one reading: two could straddle a second and sort the newest copy before an older one
        # in UTC, since the names give the order: in local time an hour comes twice when the clocks go back
        name = time.strftime("%Y%m%d-T%H%M%SZ", time.gmtime(now)) + f"-{int(now * 1e6) % 1000000:06d}-{op}.json"
        try:  # the next write swaps in a new file, so the old one can be kept as a second name: no copy. Not on Windows:
            if os.name == "nt":  # there _replace's last resort writes over the file itself, and so over its second name
                raise OSError
            os.link(src, os.path.join(d, name))
        except OSError:
            with open(src, "rb") as a, open(os.path.join(d, name), "wb") as b:
                b.write(a.read())
        for old in undo_copies()[:-UNDO_KEEP]:
            os.remove(os.path.join(d, old))
    except OSError:
        pass


def _touch_pulled() -> None:
    with open(path("pulled"), "w") as f:
        f.write(str(time.time()))


def sync(registry: dict) -> str:
    r = remote()
    if not r:
        return "local only (no remote set)"
    with lock():
        ops = pending()
        base, sha, err = pull_remote(r)
        if err:
            return f"offline: {err}; {len(ops)} change(s) waiting"
        s, news, lost, sent = base or load_local(), "", "", 0
        if ops or base is None:
            here, to = load_local(), {}
            results = _replay(s, ops, registry, strict_last=False, to=to, here=here)
            ok, perr = push_remote(r, s, sha)
            if not ok:
                return f"push failed: {perr}"
            news = _moved(to, here, s)
            _set_pending([])
            due["sync"] = False
            lost = _dropped(ops, results)
            sent = sum(not str(x).startswith("error: ") for x in results)
        save_state(s)
        _touch_pulled()
        return f"synced rev {s['rev']} with {r['repo']}@{r.get('branch', 'deck-state')} ({sent} sent)" + \
            "".join(f"; {x}" for x in (news, lost) if x)


def load(max_age: float | None = None, registry: dict | None = None) -> dict:
    """Read state. With a remote and max_age, pull first when the local copy is older than max_age seconds."""
    if max_age is not None and registry is not None and remote():
        try:
            age = time.time() - float(pathlib.Path(path("pulled")).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            age = 1e9
        if not 0 <= age <= max_age:  # below 0: the clock was ahead at the last pull and has been put right
            with contextlib.suppress(Exception):
                sync(registry)
    return load_local()


# ---- joining two stores (a PC's local state and a shared one) without losing either ----

def _row_key(x) -> str:
    return json.dumps(x, sort_keys=True) if not isinstance(x, dict) or "t" not in x else \
        json.dumps({k: x[k] for k in sorted(x) if k in ("t", "text", "who", "id", "string")}, sort_keys=True)


def _stamps(x) -> list:
    """Every time stamp in a thing, newest first."""
    return sorted(re.findall(r'(?<!\\)"(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)', json.dumps(x)), reverse=True)


def _newer(a, b):
    """Of two copies of one thing, the one changed last (a when nothing tells)."""
    return b if _stamps(b) > _stamps(a) else a


def _one_task(a: dict, b: dict) -> dict:
    """Two copies of one task: the one changed last, with the steps, ticks, handoffs and notes only the other has. A
    done mark stays, whichever side set it, until a reopen on the other."""
    new = _newer(a, b)
    old = a if new is b else b
    out = {**old, **new}
    reached = [(int(x.get("reopened") or 0), x.get("status") == "done", bool(x.get("started"))) for x in (new, old)]
    end = old if reached[1] > reached[0] else new
    for k in ("status", "finished", "reopened"):
        out.pop(k, None)
        if k in end:
            out[k] = end[k]
    left, out["steps"] = list(old.get("steps") or []), []
    for x in new.get("steps") or []:
        y = next((y for y in left if y.get("text") == x.get("text")), None)
        if y:
            left.remove(y)
            x = {**y, **x, "done": bool(x.get("done") or y.get("done"))}
        out["steps"].append(x)
    out["steps"] += left
    if new.get("split_into") != old.get("split_into"):  # split on one side: its open steps are tasks of their own there
        out["steps"] = (new if new.get("split_into") else old)["steps"]
    hands = {_row_key(h): h for x in (old, new) for h in x.get("handoffs") or [x.get("handoff")] if h}
    if hands:
        out["handoffs"] = sorted(hands.values(), key=lambda h: h.get("t") or "")[-5:]  # core.HANDOFFS_KEEP
        out["handoff"] = out["handoffs"][-1]
    out["notes"] = sorted(dict.fromkeys((old.get("notes") or []) + (new.get("notes") or [])), key=lambda n: n[:19])
    return out


def _born(x: dict) -> tuple:
    """What a numbered thing was when it was made: two things under one number are the same when this is."""
    first = (x.get("history") or [x])[0]
    return first.get("created") or first.get("t"), _words(first)


def _renumber(mine: dict, theirs: dict) -> dict:
    """In mine, a new number for all but tasks that has a number the shared store gave to something else, there and
    wherever mine names it. The other machines go on with their numbers. Returns {old name: new name}."""
    here, there, to, top = _things(mine), _things(theirs), {}, {}

    def group(name):
        kind = name.split(":")[0]
        return next((k for k in (BY_NEXT, BY_SEQ) if kind in k), re.sub(r"\d+$", "", name))
    for name in [*here, *there]:
        top[group(name)] = max(top.get(group(name), 0), int((re.findall(r"\d+$", name) or [0])[0]))
    for s in (mine, theirs):
        s.setdefault("next_id", 1)
        for k in (BY_NEXT, BY_SEQ):
            top[k] = max(top.get(k, 0), _next(s, k) - 1)
    for name in sorted(here, key=lambda n: int((re.findall(r"\d+$", n) or [0])[0])):
        if name in there and not re.match(r"tasks:|steps:|notes:(?!q-(x|T\d+)-\d+$)", name) and \
                _born(here[name]) != _born(there[name]):
            top[group(name)] += 1
            to[name] = re.sub(r"\d+$", str(top[group(name)]), name)
    c = mine.get("control") or {}
    for box, kind in [(mine, "notes"), *((c, k) for k in ("asks", "shows", "plans"))]:
        if box.get(kind):
            box[kind] = {to.get(f"{kind}:{k}", f":{k}").split(":", 1)[1]: v for k, v in box[kind].items()}
    for name, new in to.items():
        if "id" in here[name]:
            here[name]["id"] = new.split(":", 1)[1]
    for x in c.get("cards") or []:
        x.update(_renamed("control_card", x, to))
    for x in (c.get("plans") or {}).values():
        x.update(_renamed("plan_add", x, to))
    for s in (mine, theirs):
        s["next_id"] = top[BY_NEXT] + 1
        if s.get("control"):
            s["control"]["seq"] = top[BY_SEQ]
    return to


def _one_active(out: dict, mine: dict, theirs: dict) -> list:
    """Core's rule holds after a join too: one active task per project, the one started last. The sessions on a task that is
    no longer active are held, as by deck start. Returns the parked."""
    was = {t["id"] for s in (mine, theirs) for t in s.get("tasks") or [] if t.get("status") == "active"}
    on, parked = {}, []
    for t in out.get("tasks") or []:
        if t.get("status") == "active":
            a = on.setdefault(t.get("project"), t)
            if a is not t:
                late, gone = (t, a) if (t.get("started") or "") > (a.get("started") or "") else (a, t)
                on[t.get("project")], gone["status"] = late, "todo"
                parked.append(gone["id"])
    for se in (out.get("sessions") or {}).values():
        if se.get("status") == "working" and se.get("task") in was - {t["id"] for t in on.values()}:
            se.update(status="held", reason=f"{se['task']} is not the active task", since=now())
    return parked


def merge_states(mine: dict, theirs: dict, news: dict | None = None) -> tuple:
    """(merged, clashes): every task, note, session and log line of both, and all else either has. What both have (the same
    number, made at the same time with the same words) is one thing, as it was changed last; of a project this machine's
    entry stays, and in a note the newer text wins and the older goes into its history. A number that names two different
    things stays the shared one's; this machine's thing gets a new number (news, when given, gets {"to": {old: new},
    "parked": tasks}). Two different tasks under one id are a clash: nothing is merged then (the caller says which ids),
    because renumbering would break every reference to them."""
    given, (mine, theirs) = mine, (json.loads(json.dumps(x)) for x in (mine, theirs))
    mt = {t["id"]: t for t in mine.get("tasks") or []}
    clashes = [t["id"] for t in theirs.get("tasks") or [] if t["id"] in mt and mt[t["id"]].get("title") != t.get("title")]
    if clashes:
        return given, clashes
    to = _renumber(mine, theirs)
    out = json.loads(json.dumps(mine))
    _merge(out, theirs)
    parked = _one_active(out, mine, theirs)
    out["rev"] = max(int(mine.get("rev") or 0), int(theirs.get("rev") or 0)) + 1
    if news is not None:
        news.update(to=to, parked=parked)
    return out, []


def _merge(out: dict, theirs: dict) -> None:
    for k, v in theirs.items():
        have = out.get(k)
        if k == "notes" and isinstance(v, dict):
            notes = out.setdefault("notes", {})
            for key, n in v.items():
                a = notes.get(key)
                if a is None:
                    notes[key] = n
                elif a.get("text") != n.get("text"):
                    new, old = (n, a) if (n.get("t") or "") > (a.get("t") or "") else (a, n)
                    hist = ((new.get("history") or []) + (old.get("history") or [])
                            + [{"t": old.get("t", ""), "text": old.get("text", ""), "why": "joined"}])
                    seen, keep = set(), []
                    for h in sorted(hist, key=lambda h: h.get("t") or ""):  # oldest first, as core keeps it
                        if h.get("text") not in seen and h.get("text") != new.get("text"):
                            seen.add(h.get("text"))
                            keep.append(h)
                    notes[key] = dict(new, history=keep[-5:])  # core.HISTORY_KEEP
        elif k == "control" and isinstance(have, dict):
            _merge(have, v)
        elif isinstance(v, dict) and isinstance(have, dict):
            for kk, vv in v.items():
                a = have.setdefault(kk, vv)
                if isinstance(a, list) and isinstance(vv, list):  # a session's mail
                    a.extend(x for x in vv if x not in a)
                elif k == "projects":
                    have[kk] = {**vv, **{x: y + [z for z in vv.get(x) or [] if z not in y] if isinstance(y, list) else y
                                         for x, y in a.items() if y}}
                elif isinstance(a, dict):
                    have[kk] = _newer(a, vv)
        elif isinstance(v, list) and isinstance(have, list):
            ids = {x["id"]: i for i, x in enumerate(have) if k != "runs" and isinstance(x, dict) and x.get("id")}
            seen = {_row_key(x) for x in have}
            for x in v:
                i = ids.get(x.get("id")) if isinstance(x, dict) else None
                if i is not None:
                    have[i] = (_one_task if k == "tasks" else _newer)(have[i], x)
                elif _row_key(x) not in seen:
                    have.append(x)
            if have and all(isinstance(x, dict) and "t" in x for x in have):
                have.sort(key=lambda x: str(x.get("t") or ""))
        elif have in (None, "", [], {}):
            out[k] = v


def _only_in(s: dict, other: dict) -> bool:
    """Whether s holds work that other lacks: anything but what every machine makes by itself."""
    def rows(x):
        return [(k, x[k]) for k in x] if isinstance(x, dict) else x if isinstance(x, list) else [x]
    by_itself = ("rev", "next_id", "focus", "sessions", "runs", "passed", "applied", "landed", "memstats", "control")
    pairs = [(v, other.get(k)) for k, v in s.items() if k not in by_itself and not (k == "log" and len(v or []) <= 3)]
    there = other.get("control") or {}
    pairs += [(v, there.get(k)) for k, v in (s.get("control") or {}).items() if k != "seq"]
    return any(x not in rows(have or []) for v, have in pairs if v for x in rows(v))


def _count(s: dict) -> str:
    c = s.get("control") or {}
    more = [(k, s.get(k)) for k in ("projects", "queue", "decisions", "seeds", "debts", "promises", "drafts", "people")]
    return ", ".join(f"{len(v or [])} {k}" for k, v in [("tasks", s.get("tasks")), ("notes", s.get("notes")), *(
        (k, v) for k, v in [*more, *((k, c.get(k)) for k in ("asks", "plans"))] if v)])


def join_remote(r: dict, do: bool = False) -> tuple:
    """Point this machine at a shared store without losing what either side has. (code, message).
    Plain `deck remote set` used to pull the shared copy over this machine's state.json: its tasks and notes gone.
    Now, when both sides hold work, nothing changes until --merge: then this machine's state.json is copied to
    DECK_HOME/state.before-join-<time>.json, both are merged (merge_states), pushed, and saved here. When only this
    machine holds work there is nothing to ask, and it is joined the same way."""
    with lock():
        base, sha, err = pull_remote(r)
        if err:
            return 2, f"cannot read {r['repo']}@{r.get('branch', 'deck-state')}: {err}"
        mine = load_local()
        if base is None or not _only_in(mine, base):
            return 0, ""  # nothing to lose here: the usual sync is right
        news: dict = {}
        merged, clashes = merge_states(mine, base, news)
        if clashes:
            return 2, (f"both stores have different tasks under {', '.join(clashes)}; nothing changed. "
                       "Rename one side's tasks first (or deck remote off).")
        said = (f"this machine: {_count(mine)}; shared: {_count(base)}; "
                f"merged: {_count(merged)}, {len(merged.get('log') or [])} log lines")
        if not do and _only_in(base, {}):
            return 3, f"both stores hold work ({said}). Nothing changed. Join them: deck remote set {r['repo']} --merge"
        backup = path(f"state.before-join-{time.strftime('%Y%m%d-%H%M%S')}.json")
        _write_json(backup, mine)
        ok, perr = push_remote(r, merged, sha)
        if not ok:
            return 2, f"push failed ({perr}); nothing changed here (backup kept: {backup})"
        save_state(merged)
        _touch_pulled()
        moved = _moved(news["to"], mine, merged)
        return 0, f"joined ({said}); this machine's old state: {backup}" + (f"; {moved}" if moved else "") + \
            (f"; parked: {', '.join(news['parked'])} (one active task per project)" if news["parked"] else "")
