"""ghpush.py: publish a GHM night-shift change as a draft pull request through GitHub's REST API, with no git credential.

The night-shift agent runs in a Claude Managed Agents sandbox. There GITHUB_TOKEN is a placeholder: Anthropic swaps in
the real token only in request headers to api.github.com, so `git push` cannot use it. This script builds the branch
from the API instead: one blob per changed file, one tree, one commit on the merge base, a `nightshift/` ref, a draft PR.

    python3 ghpush.py claimed                       open night-shift PRs (number, branch, title), one a line
    python3 ghpush.py publish --repo DIR --branch nightshift/NAME --title TEXT --body-file FILE [--base master] [--dry-run]
    python3 ghpush.py --selftest

`publish` sends every file that differs between the merge base with origin/<base> and HEAD (commit your change first).
It refuses a branch outside `nightshift/`, a base other than the one named, and more than MAX_FILES files.
Standard library only.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

API = "https://api.github.com"
OWNER_REPO = "max0wellseltzer-wow/GithubMaster"
PREFIX = "nightshift/"
MAX_FILES = 3


def git(repo: str, *args: str) -> str:
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, check=True).stdout


def call(method: str, path: str, body: dict | None = None) -> dict | list:
    """One REST call. The Authorization header carries the placeholder; the sandbox's egress puts the token in."""
    token = os.environ.get("GITHUB_TOKEN", "")
    if not token:
        sys.exit("ghpush: GITHUB_TOKEN is not set (the vault credential is missing from this session)")
    request = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body else None,
                                     headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                                              "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "ghm-nightshift",
                                              "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.loads(response.read() or b"{}")
    except urllib.error.HTTPError as error:
        sys.exit(f"ghpush: {method} {path} -> {error.code}: {error.read().decode(errors='replace')[:400]}")


def plan(repo: str, base: str) -> tuple[str, list[dict]]:
    """The merge base with origin/<base>, and one entry a changed file: path, mode, and content or None (deleted)."""
    parent = git(repo, "merge-base", "HEAD", f"origin/{base}").strip()
    entries = []
    for line in git(repo, "diff", "--name-status", "--no-renames", parent, "HEAD").splitlines():
        status, path = line.split("\t", 1)
        if status == "D":
            entries.append({"path": path, "mode": "100644", "content": None})
            continue
        mode = git(repo, "ls-tree", "HEAD", "--", path).split()[0]
        entries.append({"path": path, "mode": mode, "content": (Path(repo) / path).read_bytes()})
    return parent, entries


def refuse(branch: str, entries: list) -> str | None:
    if not branch.startswith(PREFIX) or ".." in branch:
        return f"branch must start with {PREFIX}"
    if not entries:
        return "nothing differs from the base: commit the change first"
    if len(entries) > MAX_FILES:
        return f"{len(entries)} files changed; the night shift publishes at most {MAX_FILES}"
    return None


def publish(args) -> None:
    parent, entries = plan(args.repo, args.base)
    problem = refuse(args.branch, entries)
    if problem:
        sys.exit(f"ghpush: {problem}")
    for entry in entries:
        print(f"{'delete' if entry['content'] is None else entry['mode']}  {entry['path']}")
    if args.dry_run:
        print(f"dry run: would commit on {parent[:12]} as {args.branch}")
        return
    tree = []
    for entry in entries:
        if entry["content"] is None:
            tree.append({"path": entry["path"], "mode": entry["mode"], "type": "blob", "sha": None})
            continue
        blob = call("POST", f"/repos/{OWNER_REPO}/git/blobs",
                    {"content": base64.b64encode(entry["content"]).decode(), "encoding": "base64"})
        tree.append({"path": entry["path"], "mode": entry["mode"], "type": "blob", "sha": blob["sha"]})
    base_tree = git(args.repo, "rev-parse", f"{parent}^{{tree}}").strip()
    new_tree = call("POST", f"/repos/{OWNER_REPO}/git/trees", {"base_tree": base_tree, "tree": tree})
    commit = call("POST", f"/repos/{OWNER_REPO}/git/commits",
                  {"message": args.title, "tree": new_tree["sha"], "parents": [parent]})
    call("POST", f"/repos/{OWNER_REPO}/git/refs", {"ref": f"refs/heads/{args.branch}", "sha": commit["sha"]})
    body = Path(args.body_file).read_text(encoding="utf-8")
    pr = call("POST", f"/repos/{OWNER_REPO}/pulls",
              {"title": args.title, "head": args.branch, "base": args.base, "body": body, "draft": True})
    print(pr["html_url"])


def claimed() -> None:
    for pr in call("GET", f"/repos/{OWNER_REPO}/pulls?state=open&per_page=100"):
        if pr["head"]["ref"].startswith(PREFIX):
            print(f"#{pr['number']}  {pr['head']['ref']}  {pr['title']}")


def selftest() -> bool:
    """A throwaway repo with an origin: plan sees an add, an edit and a delete with their modes; refuse holds its lines."""
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # fixtures answer to no machine's git config (2026-12-24)
    with tempfile.TemporaryDirectory() as tmp:
        origin, work = Path(tmp, "origin"), Path(tmp, "work")
        quiet = {"capture_output": True, "check": True}
        subprocess.run(["git", "init", "-q", "-b", "master", str(origin)], **quiet)
        for name, text in (("keep.txt", "a\n"), ("gone.txt", "b\n"), ("run.sh", "echo\n")):
            (origin / name).write_text(text, newline="\n")
        (origin / "run.sh").chmod(0o755)
        ident = ["-c", "user.name=t", "-c", "user.email=t@t"]
        subprocess.run(["git", "-C", str(origin), "add", "."], **quiet)
        subprocess.run(["git", "-C", str(origin), *ident, "commit", "-qm", "one"], **quiet)
        subprocess.run(["git", "clone", "-q", str(origin), str(work)], **quiet)
        (work / "keep.txt").write_text("a2\n", newline="\n")
        (work / "gone.txt").unlink()
        (work / "new.txt").write_text("c\n", newline="\n")
        subprocess.run(["git", "-C", str(work), "add", "-A"], **quiet)
        subprocess.run(["git", "-C", str(work), *ident, "commit", "-qm", "two"], **quiet)
        parent, entries = plan(str(work), "master")
        seen = {e["path"]: (e["mode"], e["content"]) for e in entries}
        ok = (parent == git(str(origin), "rev-parse", "HEAD").strip()
              and seen == {"keep.txt": ("100644", b"a2\n"), "gone.txt": ("100644", None), "new.txt": ("100644", b"c\n")}
              and refuse("nightshift/x", entries) is None
              and refuse("master", entries) is not None
              and refuse("nightshift/../master", entries) is not None
              and refuse("nightshift/x", []) is not None
              and refuse("nightshift/x", entries * 2) is not None)
    print("ghpush selftest:", "ok" if ok else "FAILED")
    return ok


def main() -> None:
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(0 if selftest() else 1)
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("claimed")
    p = sub.add_parser("publish")
    p.add_argument("--repo", required=True)
    p.add_argument("--branch", required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--body-file", required=True)
    p.add_argument("--base", default="master")
    p.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    claimed() if args.command == "claimed" else publish(args)


if __name__ == "__main__":
    main()
