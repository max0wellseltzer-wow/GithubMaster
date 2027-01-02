"""Shared walking for the companions: tracked files of each repo, minus archives and vendored copies."""
import os
import subprocess

from deck.remember import repos

SKIP = {"archived", "skills-extras", "skills-archive", "graphify-out", "node_modules", "vendor", ".git",
        "__pycache__", "found", ".trash", "archive"}


def git(root: str, *args: str, timeout: float = 60) -> str:
    """git output as text, or "" when git fails (no repo, no remote, too slow): every caller treats "" as nothing."""
    try:
        p = subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return ""
    return p.stdout if p.returncode == 0 else ""


def files(root: str, exts: tuple) -> list:
    """Tracked files under root ending in one of exts (relative paths, '/' separators), skipping SKIP folders.
    Falls back to a walk when root is not a git checkout."""
    out = git(root, "ls-files", "-z")
    rels = [r for r in out.split("\0") if r] if out else _walk(root)
    return [r for r in rels if r.lower().endswith(exts) and not SKIP.intersection(r.split("/")[:-1])]


def _walk(root: str) -> list:
    got = []
    for d, dirs, names in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP]
        got += [os.path.relpath(os.path.join(d, n), root).replace(os.sep, "/") for n in names]
    return got


def read(root: str, rel: str) -> str:
    try:
        with open(os.path.join(root, rel), encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def roots(names: list) -> dict:
    """name -> folder for the named repos (or folders), or every repo deck knows (deck.remember.repos) when none are named."""
    if not names:
        return repos.all_repos()
    out = {}
    for n in names:
        try:
            out.update(repos.pick(n))  # a repo name wins over a same-named folder in the current directory
        except KeyError:
            if not os.path.isdir(n):
                raise
            out[os.path.basename(os.path.abspath(n))] = os.path.abspath(n)
    return out
