"""Any git repo or folder, local or a URL, optionally `@rev`; cloned with no remote, so nothing can push.

    repo:.                                  this repo (GithubMaster), as committed
    repo:/some/folder                       any folder; not a git repo: copied, then made one
    repo:https://github.com/owner/name@v1   a public repo at a tag, branch or commit
"""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

GHM = Path(__file__).resolve().parents[3]


def git(*args: str, cwd: Path | None = None) -> str:
    done = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {done.stderr.strip()[-300:]}")
    return done.stdout


def make(spec: str, into: Path) -> Path:
    source, rev = spec, ""
    m = re.match(r"^(.+)@([^/@:]+)$", spec)
    if m and not spec.startswith("git@"):
        source, rev = m.group(1), m.group(2)
    if source in ("", "."):
        source = str(GHM)
    local = Path(source).expanduser()
    if local.is_dir() and not (local / ".git").exists():
        shutil.copytree(local, into, ignore=shutil.ignore_patterns(".venv", "node_modules", "__pycache__"))
        git("init", "-q", "--template=", cwd=into)   # 2026-12-04: the lab copy ignores the machine's signer, hooks, templates, line endings
        git("add", "-A", cwd=into)
        git("-c", "user.name=lab", "-c", "user.email=lab@localhost", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false",
            "-c", "core.safecrlf=false", "commit", "--no-verify", "-qm", "lab copy", cwd=into)
        return into
    git("clone", "-q", "--template=", "--no-hardlinks", "-c", "core.longpaths=true", str(local.resolve()) if local.is_dir() else source, str(into))
    if rev:
        try:
            git("checkout", "-q", rev, cwd=into)
        except RuntimeError:
            git("fetch", "-q", "--depth", "1", "origin", rev, cwd=into)
            git("checkout", "-q", "FETCH_HEAD", cwd=into)
    git("remote", "remove", "origin", cwd=into)
    return into
