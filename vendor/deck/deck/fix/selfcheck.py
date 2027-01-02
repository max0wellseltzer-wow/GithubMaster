"""Self-check: what around Deck changed or went missing, in plain words, and what still works without it.

Deck leans on things it does not own: Python, the OS, git, gh, the network, sibling repos (brain), Claude Code's
settings. Each check here asks what is really there (a file, a function, a program) instead of assuming it, and says
what Deck does without it. `quick()` is files only (no network, no subprocess); the session-start brace
(lace/selfcheck.py) runs it when anything it depends on changed and tells Max in one line. `deck doctor` adds
`extra()` (network, gh, PowerShell strings).
"""
import glob
import json
import os
import shutil
import sys
import time

from deck.run import runner
from deck.base import store

# What Deck calls in brain's fractal-memory/fz.py. An older brain lacks some: the features that need them are skipped.
BRAIN_NEEDS = {"load": "brain packs", "node": "brain packs", "pick_brace": "brain's ready steps (scaffold brace)",
               "brace": "deck packs brace"}


def _shadows() -> list:
    """Files in Deck's import folders named like a standard-library module: Python loads Deck's file instead and
    hooks and the MCP server stop starting (deck/bisect.py hid Python's bisect)."""
    names = set(getattr(sys, "stdlib_module_names", ()))
    hit = []
    for d in (runner.ROOT, runner.PKG):
        for p in glob.glob(os.path.join(d, "*.py")):
            n = os.path.basename(p)[:-3]
            if n in names and not n.startswith("__"):
                hit.append(os.path.relpath(p, runner.ROOT).replace(os.sep, "/"))
    return sorted(hit)


def _crlf() -> list:
    """Shell scripts saved with Windows line endings: bash reads `\\r` as part of each command and fails."""
    bad = []
    for p in glob.glob(os.path.join(runner.ROOT, "*.sh")) + glob.glob(os.path.join(runner.PKG, "**", "*.sh"), recursive=True):
        try:
            with open(p, "rb") as f:
                if b"\r\n" in f.read(65536):
                    bad.append(os.path.relpath(p, runner.ROOT).replace(os.sep, "/"))
        except OSError:
            pass
    return sorted(bad)


def on_path() -> list:
    """`deck` installed by pip but its Scripts folder not on PATH (pip --user on Windows): `deck` is not recognized,
    `python -m deck` works."""
    import sysconfig
    if shutil.which("deck"):
        return []
    schemes = [None] + [f"{os.name}_user"]
    for sc in schemes:
        try:
            d = sysconfig.get_path("scripts", sc) if sc else sysconfig.get_path("scripts")
        except KeyError:
            continue
        if d and any(os.path.isfile(os.path.join(d, n)) for n in ("deck", "deck.exe")):
            fix = (f"$p=[Environment]::GetEnvironmentVariable('Path','User'); [Environment]::SetEnvironmentVariable('Path',"
                   f" \"$p;{d}\", 'User'); then open a new terminal") if os.name == "nt" else f"add {d} to PATH"
            return [("warn", f"the deck command is installed in {d}, which is not on PATH: use python -m deck until then", fix)]
    return []


def lock_ages() -> list:
    """[(repo, lock path, age in s)]: .git/index.lock files in deck, brain, forge and GithubMaster."""
    out, seen = [], set()
    for name in ("deck", "brain", "forge", "GithubMaster"):
        root = runner.ROOT if name == "deck" else runner.repo_dir(name)
        lock = os.path.join(root, ".git", "index.lock")
        key = os.path.normcase(os.path.realpath(lock))
        if key in seen:
            continue
        seen.add(key)
        try:
            out.append((name, lock, time.time() - os.path.getmtime(lock)))
        except OSError:
            pass
    return out


def git_locks(older_s: float = 600) -> list:
    """A .git/index.lock left by a git that was stopped: every pull, switch and commit in that repo fails."""
    out = []
    for name, lock, age in lock_ages():
        if age > older_s:
            rm = f"Remove-Item {lock}" if os.name == "nt" else f"rm {lock}"
            out.append(("warn", f"{name}: a git lock {age / 60:.0f} min old blocks pull, switch and commit there",
                        f"if no git is running: {rm}"))
    return out


def brain() -> list:
    where = runner.repo_dir("brain")
    if not os.path.isdir(where):
        return [("ok", "brain not on this machine: its features are skipped, the rest works", "")]
    from deck.remember import packs
    try:
        fz = packs.fz()
    except RuntimeError as e:
        return [("warn", f"brain is here but not usable: {e}", "git pull in brain; Deck skips brain until then")]
    miss = [f"fz.{k} ({v})" for k, v in BRAIN_NEEDS.items() if not callable(getattr(fz, k, None))]
    if miss:
        return [("warn", f"brain is older than this Deck: missing {', '.join(miss)}; those are skipped",
                 f"git pull in {where}")]
    return [("ok", "brain has everything Deck calls", "")]


def env() -> list:
    out = []
    v = sys.version_info
    out.append(("ok" if v >= (3, 11) else "FAIL", f"python {v[0]}.{v[1]} on {sys.platform}",
                "" if v >= (3, 11) else "install Python 3.11+ and run deck install --everywhere again"))
    sh = _shadows()
    out.append(("FAIL", f"Deck files hide Python's own modules: {', '.join(sh)}", "rename them (git mv)") if sh
               else ("ok", "no Deck file hides a Python module", ""))
    cr = _crlf()
    if cr:
        out.append(("warn", f"shell scripts have Windows line endings, bash will fail on them: {', '.join(cr)}",
                    "delete each and run git checkout -- FILE (the repo's .gitattributes checks .sh out with LF)"))
    out += brain() + on_path() + git_locks()
    out.append(("ok", "git found", "") if shutil.which("git")
               else ("warn", "git not found: history, freeze and update commands are skipped", "install git"))
    try:
        from deck import lace
        for name, b in sorted(lace.benched().items()):
            if isinstance(b, dict) and b.get("n", 0) >= lace.BENCH_AFTER:
                out.append(("warn", f"brace {name} is benched after {b['n']} errors in a row: {b.get('last', '')}",
                            "it is tried again by itself within the hour or when its file changes; deck lace errors"))
    except Exception as e:  # noqa: BLE001 a broken check is a finding, not a crash
        out.append(("warn", f"lace bench not read: {e}", ""))
    return out


def quick() -> list:
    """Files only: env() plus what `deck install` wrote (hook scripts, interpreters, brace imports)."""
    from deck.fix import doctor
    out = env()
    for fn in (doctor.installed, doctor.interpreters):
        try:
            out += fn()
        except Exception as e:  # noqa: BLE001
            out.append(("warn", f"{fn.__name__} not checked: {type(e).__name__}: {e}", ""))
    return out


def network(timeout: float = 3) -> list:
    import urllib.request
    try:
        urllib.request.urlopen(urllib.request.Request("https://api.github.com", method="HEAD"), timeout=timeout).close()
        return [("ok", "network reaches GitHub", "")]
    except Exception as e:  # noqa: BLE001 HTTPError, URLError, timeout: all mean "not reachable now"
        if getattr(e, "code", None):
            return [("ok", "network reaches GitHub", "")]
        return [("warn", f"no network to GitHub ({type(e).__name__}): shared mode, deck sync and gh wait; local work goes on",
                 "check the connection; deck sync when it is back")]


def ps_strings() -> list:
    """Strings run by PowerShell with && or ||: Windows PowerShell 5 refuses them (Deck uses pwsh 7 when it is there)."""
    if shutil.which("pwsh"):
        return []
    import re
    bad = [k for k, v in runner.all_strings().items() if v.get("shell") == "powershell"
           and any(isinstance(s, str) and re.search(r"&&|\|\|", s) for s in v.get("steps") or [])]
    return [("warn", f"strings use && or || under PowerShell 5, which refuses them: {', '.join(sorted(bad))}",
             "split the step in two, or use ; (or install PowerShell 7)")] if bad else []


def extra() -> list:
    return network() + ps_strings()


def fingerprint() -> str:
    """Changes when anything quick() looks at may have changed: Python, OS, Deck's code, brain, Claude settings."""
    from deck.handoff import hooks
    parts = [sys.version, sys.platform, sys.executable]
    for p in (glob.glob(os.path.join(runner.PKG, "*.py")) + glob.glob(os.path.join(runner.PKG, "lace", "*.py"))
              + [os.path.join(runner.repo_dir("brain"), "fractal-memory", "fz.py"),
                 os.path.join(hooks.user_dir(), "settings.json"), hooks.user_mcp_file(), store.path("config.json"),
                 os.path.join(store.home(), "lace", "benched.json")]):
        try:
            parts.append(f"{p}:{os.stat(p).st_mtime_ns}")
        except OSError:
            parts.append(f"{p}:-")
    import hashlib
    return hashlib.sha1("\n".join(parts).encode("utf-8", "replace")).hexdigest()[:16]


def at_start() -> dict:
    """Session start: re-check only when the fingerprint moved. Problems go to Max every time (a line, no model
    tokens) and to the model only when they are new."""
    from deck.fix import safe
    resumed = safe.resume_note()
    p = store.path("selfcheck.json")
    fp = fingerprint()
    last = store._read_json(p, {}) or {}
    new = last.get("fp") != fp
    if new:
        rows = [list(r) for r in quick() if r[0] != "ok"]
        try:
            with open(p, "w", encoding="utf-8") as f:
                json.dump({"fp": fp, "t": time.time(), "rows": rows}, f)
        except OSError:
            pass
    else:
        rows = last.get("rows") or []
    if not rows:
        return {"message": resumed, "context": resumed} if resumed else {}
    said = "; ".join(f"{w}" + (f" (fix: {x})" if x else "") for _, w, x in rows[:4])
    out = {"message": f"deck self-check, {len(rows)} problem(s): {said}. Full list: deck doctor"}
    if resumed:
        out["message"] = resumed + " " + out["message"]
    if new or resumed:
        out["context"] = ((resumed + "\n") if resumed else "") + ("Deck self-check found what changed around it (work goes on; these parts are skipped):\n"
                          + "\n".join(f"- {w}" for _, w, _ in rows[:6]))
    return out
