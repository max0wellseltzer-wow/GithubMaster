"""index.synapse: Learns from past transcripts which files and commands a prompt's words lead to, and names them before the first tool call.

    python <GithubMaster>/loadout/kits/find/index/index.synapse/install.py <repo>
    python install.py --selftest

Copies synapse.py to <repo>/.claude/hooks/synapse.py. Only adds; safe to run twice. Its docstring says how it works: a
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

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = ".claude/hooks/synapse.py"


def install(repo: Path) -> Path:
    dest = Path(repo).resolve() / TOOL
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "synapse.py", dest)
    return dest


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    dest = install(repo)
    install(repo)                                        # twice: nothing may be added twice
    bad += ["the installed copy differs from synapse.py"] * (dest.read_bytes() != (HERE / "synapse.py").read_bytes())
    bad += ["install wrote something besides the script"] * (sorted(p.name for p in repo.rglob("*") if p.is_file()) != ["synapse.py"])
    ran = subprocess.run([sys.executable, "-I", "-B", str(dest), "--selftest"], capture_output=True, encoding="utf-8")
    last = (ran.stdout.strip().splitlines() or [""])[-1]
    bad += [f"the installed synapse.py selftest did not pass: {last!r} {ran.stderr[-200:]!r}"] * (ran.returncode != 0 or not last.startswith("SYNAPSE OK"))
    for item in bad:
        print("  " + item)
    print("index.synapse FAILED" if bad else "index.synapse OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    print(install(Path(sys.argv[1])))
