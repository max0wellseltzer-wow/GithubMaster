"""Cross-machine slot claims through git, for when sessions cannot reach one live link (desktop and cloud apart).

A claim is a push of a new ref refs/deck/slot/<epoch> to the shared remote. Git refuses to create a ref that already
exists without --force, so two machines claiming the same epoch race and exactly one wins: the push is the lock. The
epoch is a fencing number: work stamped with an older epoch than the newest claim is stale. Release is the next epoch
pushed as "free", and a claim nobody renewed for a day (LAPSE) counts as free: its machine went away.
Costs no tokens; one ls-remote (and one push to claim).

    deck lock [--remote origin]         take the slot (prints the epoch, or who holds it)
    deck lock who | lock release

Fencing in the hooks (config "lock_remote": "origin"): a session's deep work in a git work tree is refused while the
newest claim on that remote belongs to another session; an older epoch is stale the moment a newer one is pushed.
The newest claim is read in the background (every FENCE_TTL seconds, and at once after this machine claims or
releases), so a hook never waits on the network; before the first reading, and when git fails, work passes.
"""
import os
import subprocess
import threading
import time

PREFIX = "refs/deck/slot/"
LAPSE = 86400  # far longer than a holder works without letting go (a live link gives the slot back at the end of a turn)


def _git(cwd: str, *a, inp: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *a], cwd=cwd or None, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", input=inp, timeout=30)


def _refs(cwd: str, remote: str, prefix: str = PREFIX) -> list:
    r = _git(cwd, "ls-remote", remote, prefix + "*")
    if r.returncode:
        raise RuntimeError(r.stderr.strip()[:300] or "git ls-remote failed")
    out = []
    for ln in r.stdout.splitlines():
        sha, _, ref = ln.partition("\t")
        if ref.startswith(prefix) and ref[len(prefix):].isdigit():
            out.append((int(ref[len(prefix):]), sha))
    return sorted(out)


def message(cwd: str, remote: str, ref: str, sha: str) -> str:
    """A claim's text: the claim commit is fetched by its ref (a claim is never in an ordinary fetch). One that cannot be
    read raises: it is held by someone, not free."""
    got = _git(cwd, "fetch", "-q", remote, ref) if _git(cwd, "cat-file", "-e", sha).returncode else None
    r = _git(cwd, "log", "-1", "--format=%s", sha)
    if r.returncode:
        raise RuntimeError(f"the claim {ref} on {remote} cannot be read, try again: "
                           + ((got.stderr if got else "") or r.stderr).strip()[:300])
    return r.stdout.strip()


def who(cwd: str = "", remote: str = "origin") -> dict:
    refs = _refs(cwd, remote)
    if not refs:
        return {"epoch": 0, "sid": "", "free": True}
    epoch, sha = refs[-1]
    msg = message(cwd, remote, f"{PREFIX}{epoch}", sha)
    sid, at = (msg.split() + ["", ""])[:2]
    if sid == "free" or at.isdigit() and time.time() - int(at) > LAPSE:
        sid = ""
    return {"epoch": epoch, "sid": sid, "free": not sid, **({"at": int(at)} if sid and at.isdigit() else {})}


def _push(cwd: str, remote: str, epoch: int, text: str, prefix: str = PREFIX) -> bool:
    """False when someone else has this epoch; a push refused for another reason (no right to write) raises, with why."""
    tree = _git(cwd, "mktree", inp="").stdout.strip()
    # a claim is not anyone's work: a fixed identity, so a machine with no git user set can claim too
    sha = _git(cwd, "-c", "user.name=deck", "-c", "user.email=deck@localhost", "commit-tree", tree, "-m", text).stdout.strip()
    if not sha:
        raise RuntimeError("git commit-tree failed")
    r = _git(cwd, "push", "-q", remote, f"{sha}:{prefix}{epoch}")
    if r.returncode and epoch not in dict(_refs(cwd, remote, prefix)):
        raise RuntimeError(f"{remote} did not take the claim: {r.stderr.strip()[:300]}")
    return r.returncode == 0


def claim(sid: str, cwd: str = "", remote: str = "origin", tries: int = 3) -> dict:
    for _ in range(tries):
        cur = who(cwd, remote)
        if not cur["free"] and cur["sid"] != sid:
            return {"won": False, **cur}
        if cur["sid"] == sid and time.time() - cur.get("at", 0) < LAPSE / 3:  # older: taken again, so it does not lapse
            return {"won": True, **cur}
        if _push(cwd, remote, cur["epoch"] + 1, f"{sid} {time.time():.0f}"):
            got = {"won": True, "epoch": cur["epoch"] + 1, "sid": sid, "free": False}
            _note(cwd, remote, got)
            return got
    return {"won": False, **who(cwd, remote)}


def release(sid: str, cwd: str = "", remote: str = "origin") -> dict:
    cur = who(cwd, remote)
    if cur["sid"] != sid:
        return {"released": False, **cur}
    ok = _push(cwd, remote, cur["epoch"] + 1, f"free {time.time():.0f}")
    if ok:
        _note(cwd, remote, {"epoch": cur["epoch"] + 1, "sid": "", "free": True})
    return {"released": ok, "epoch": cur["epoch"] + 1}


FENCE_TTL = 20
_SEEN: dict = {}  # (work tree top, remote) -> [time read, who() or None, refresh started]
_TOP: dict = {}  # cwd -> its work tree's top folder ("" when not a git work tree)
_SEEN_LOCK = threading.Lock()


def _note(cwd: str, remote: str, got: dict | None, began: float = 0) -> None:
    """Keep a reading. A reading that began before the newest one is dropped: it may be older than a claim."""
    key = (_TOP.get(cwd) or cwd, remote)
    with _SEEN_LOCK:
        cur = _SEEN.get(key)
        if began and cur and cur[0] > began:
            cur[2] = 0
            return
        _SEEN[key] = [began or time.time(), got, 0]


def _look(cwd: str, remote: str) -> None:
    began = time.time()
    if not _TOP.get(cwd):  # a folder that was no work tree can have become one (git init, a clone)
        r = _git(cwd, "rev-parse", "--show-toplevel") if os.path.isdir(cwd) else None
        _TOP[cwd] = os.path.normpath(r.stdout.strip()) if r is not None and not r.returncode else ""
    if not _TOP[cwd]:  # not a git work tree: nothing to fence, and not asked again for a while
        with _SEEN_LOCK:
            _SEEN[(cwd, remote)] = [time.time() + 300, None, 0]
        return
    try:
        got = who(cwd, remote)
    except Exception:  # noqa: BLE001 expected: no remote, no network: nothing known, work passes
        got = None
    _note(cwd, remote, got, began)


def fence(sid: str, cwd: str, remote: str = "origin") -> str:
    """'' when this session may do deep work as far as the shared remote knows, else why not. Never waits: the live
    link calls it, so the reading is kept in its memory for every hook."""
    key, now = (_TOP.get(cwd) or cwd, remote), time.time()
    with _SEEN_LOCK:
        got = _SEEN.get(key)
        if not got or (now - got[0] > FENCE_TTL and not 0 < now - got[2] < 120):
            _SEEN[key] = [got[0] if got else 0, got[1] if got else None, now]
            threading.Thread(target=_look, args=(cwd, remote), daemon=True).start()
        cur = got[1] if got else None
    if not cur or cur.get("free") or cur.get("sid") == sid:
        return ""
    return (f"deck: another machine holds the slot on {remote} (epoch {cur['epoch']}, session {cur['sid'][:8]}); "
            f"an older epoch is stale. Do shallow work, or run `deck lock` to queue for it.")
