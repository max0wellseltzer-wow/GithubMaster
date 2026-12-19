"""index.synapse: Learns from past transcripts which files and commands a prompt's words lead to, and names them before the first tool call.

    python <GithubMaster>/loadout/kits/find/index/index.synapse/install.py <repo>
    python install.py --selftest

Copies synapse.py and kits/hookkit.py to <repo>/.claude/hooks/ (settings_merge.place: a link at that name is replaced, never
written through; a `.claude` that is a link is refused). Only adds; safe to run twice. Its docstring says how it works: a
sparse table (prompt words -> files and commands, learned by count from the Claude Code transcripts under
~/.claude/projects, no model) with `learn`, `ask`, `replay`, `reflexes`. The table is one JSON file in the git common
folder, never tracked, so nothing is added to .gitignore and no setting is written.
Why: a session that is not told where past sessions like this one went searches for it first. `replay` prints, from
real transcripts and learned only from EARLIER episodes, the share of prompts where a named file was really touched
(hit@k) and the search calls made before the first such file: the turns a right card could remove.
Cost every session: nothing at start, no hook; it runs when a rule or a person calls it.
Learned on this machine's transcripts only. Not measured on the bench: no token saving is claimed; the selftest proves
the arithmetic on made-up transcripts (decoy, one-off, deleted file, unseen words, no look at the future), not a hit rate.
"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402   place: the one way a piece's file reaches a workspace


def install(repo: Path) -> Path:
    if not Path(repo).is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder.")
    settings_merge.ready(Path(repo).resolve(), ".claude/hooks/hookkit.py", ".claude/hooks/synapse.py")   # both, before either is copied
    settings_merge.place(G / "kits", repo, "hookkit.py")     # synapse.py asks it which part of a prompt a person typed
    return settings_merge.place(HERE, repo, "synapse.py")


def selftest() -> int:
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # throwaway repos here take no machine's git config (the bench runs every selftest under a hostile one)
    sys.path.insert(0, str(G / "kits"))
    import hookkit as kit
    kit.scratch()                                        # what this makes goes when it ends (one run left 29 folders)
    bad, repo = [], Path(tempfile.mkdtemp())
    dest = install(repo)
    install(repo)                                        # twice: nothing may be added twice
    bad += ["the installed copy differs from synapse.py"] * (dest.read_bytes() != (HERE / "synapse.py").read_bytes())
    bad += ["install wrote something besides the script"] * (sorted(p.name for p in repo.rglob("*") if p.is_file()) != ["hookkit.py", "synapse.py"])
    victim = Path(tempfile.mkdtemp()) / "victim"
    victim.write_text("mine", encoding="utf-8")
    dest.unlink()
    try:
        os.symlink(victim, dest)                         # a clone can carry the tool's name as a link to any file
    except OSError:
        pass                                             # an account that may not make links
    install(repo)
    bad += ["install wrote through a link at the tool's name"] * (victim.read_text(encoding="utf-8") != "mine" or dest.is_symlink()
                                                                 or dest.read_bytes() != (HERE / "synapse.py").read_bytes())
    ran = subprocess.run([sys.executable, "-I", "-B", str(dest), "--selftest"], capture_output=True, encoding="utf-8")
    last = (ran.stdout.strip().splitlines() or [""])[-1]
    bad += [f"the installed synapse.py selftest did not pass: {last!r} {ran.stderr[-200:]!r}"] * (ran.returncode != 0 or not last.startswith("SYNAPSE OK"))
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, an empty one, a flag, no folder: refused, nothing left behind
    found = settings_merge.wrong_kinds(install, lambda: Path(tempfile.mkdtemp()))     # a folder or a pipe where it writes: whole or nothing
    bad += [f"a wrong kind of thing where install writes: {line}" for line in found[:6]]
    for item in bad:
        print("  " + item)
    bad += ["this selftest's folders are not swept when it ends (kit.scratch)"] * (not kit._ROOT or tempfile.gettempdir() != str(kit._ROOT[0]))
    print("index.synapse FAILED" if bad else "index.synapse OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    print(install(settings_merge.repo_arg(sys.argv[1:], __doc__)))
