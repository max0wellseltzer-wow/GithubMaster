"""The git pre-push hook that refuses a push to main or master: the mainpush guard's decision, for a plain `git push`.

    git pre-push hook:  python -S -B <git folder>/ghm-githooks/mainpush_githook.py <remote> <url>   (git feeds stdin)
    python mainpush_githook.py --selftest

Git hands a pre-push hook one line per ref being pushed: `<local ref> <local sha> <remote ref> <remote sha>`. The remote
ref is where the push lands, whatever the command line said (HEAD, a bare `git push`, `+x:main`, a delete `:main`), so
this reads the one place the refspec reading in mainpush_refuse.py can only guess at. It asks that guard's own
`target` and `TRUNKS`: one list of trunks, one way to read a ref, nothing copied. Refused: exit 1, one line on stderr.
Not seen: `git push --no-verify`, which skips every git hook; a person who must push to main does it that way, knowing.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next((p for p in HERE.parents if p.name == "loadout"), None)       # in the repo; beside the copies once installed
sys.path[:0] = [str(HERE)] + ([str(LOADOUT / "kits"), str(HERE.parent / "mainpush.refuse")] if LOADOUT else [])
import mainpush_refuse as trunk  # noqa: E402


def githook_trunks(stdin_text: str) -> list:
    """The remote refs a pre-push hook's stdin says are pushed to main or master."""
    out = []
    for line in stdin_text.splitlines():
        words = line.split()
        if len(words) >= 3 and trunk.target(words[2]) in trunk.TRUNKS:
            out.append(words[2])
    return out


def trunk_githook_main() -> int:
    hit = githook_trunks(sys.stdin.read())
    if hit:
        print(f"[mainpush.githook] A push to {', '.join(sorted(set(hit)))} is refused. Push a branch and open a pull request.",
              file=sys.stderr)
    return 1 if hit else 0


def selftest() -> int:
    import os
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # fixtures answer to no machine's git config (2026-12-05)
    import subprocess
    import tempfile
    zero = "0" * 40
    bad = []
    for text, want in ((f"refs/heads/x {'a' * 40} refs/heads/main {zero}", ["refs/heads/main"]),
                       (f"(delete) {zero} refs/heads/master {'a' * 40}", ["refs/heads/master"]),
                       (f"refs/heads/main {'a' * 40} refs/heads/feat {zero}", []),
                       (f"refs/heads/x {'a' * 40} refs/heads/mainline {zero}", []), ("", []),
                       ("junk", []), (f"refs/heads/x {'a' * 40} refs/heads/main", ["refs/heads/main"])):
        bad += [f"read {text!r} as {githook_trunks(text)}"] * (githook_trunks(text) != want)
    with tempfile.TemporaryDirectory() as tmp:               # end to end: a real pre-push hook, a real push
        import importlib.util
        spec = importlib.util.spec_from_file_location("githook_install", HERE / "install.py")   # not `import install`: another piece's
        install = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(install)
        top, remote = Path(tmp) / "work", Path(tmp) / "remote.git"
        top.mkdir()
        run = lambda *a, cwd=top: subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True)  # noqa: E731
        run("init", "-q", "--bare", str(remote), cwd=Path(tmp))
        run("init", "-q"), run("config", "user.email", "t@t"), run("config", "user.name", "t"), run("config", "commit.gpgsign", "false")
        (top / "a").write_text("a", encoding="utf-8")
        run("add", "a"), run("commit", "-qm", "a"), run("remote", "add", "origin", str(remote))
        said = install.install(top)
        bad += [f"not written: {said}"] * ("pre-push written" not in said)
        bad += [f"push to main passed: {run('push', 'origin', 'HEAD:main').returncode}"] * (run("push", "origin", "HEAD:main").returncode == 0)
        bad += ["push of a branch refused"] * (run("push", "origin", "HEAD:feat").returncode != 0)
        bad += ["--no-verify did not skip it"] * (run("push", "--no-verify", "origin", "HEAD:main").returncode != 0)
        again = install.install(top)
        bad += [f"a second install changed it: {again}"] * ("pre-push written" not in again)
        (top / ".git/hooks/pre-push").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8", newline="\n")
        bad += ["replaced a hook that was not ours"] * ("left alone" not in install.install(top))
    for item in bad:
        print("  " + item)
    print("MAINPUSH.GITHOOK FAILED" if bad else "MAINPUSH.GITHOOK OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(trunk_githook_main())
