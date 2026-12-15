"""Write a long session's compaction summary as an indra memory: a one-line core, decisions with reasons, details by pointer.

    python <GithubMaster>/loadout/kits/remember/compact/compact.indra/install.py <repo>
    python install.py --selftest

Adds compact_indra.py as a PreCompact hook. What it prints is the summary's form (compact_indra.py's
docstring); compact.base, when installed, says what the summary keeps, and the two print one after the other.
It costs nothing until a session compacts. It is indra forced: the skill listed is only used when Claude picks
it, and a summary is never written by a choice (ticket 20). Stacks on anything. Safe to run again.
Measured (ticket 26, a task compacting 5-9 times): without it lean-long cost 19% more, every run over every run
with it. compact.base beside it ties (twice), so both stay.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/compact_indra.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "compact_indra.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "compact_indra.py", dest)
    settings_merge.merge(repo, {"PreCompact": [{"hooks": [{"type": "command", "command": HOOK}]}]})


def selftest() -> int:
    import json
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    settings_merge.piece(settings_merge.find_piece("compact.base") / "install.py").install(repo)
    install(repo)
    install(repo)
    groups = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["PreCompact"]
    commands = [hook["command"] for group in groups for hook in group["hooks"]]
    bad += ["installed twice, the hook is there twice"] * (commands.count(HOOK) != 1)
    bad += ["compact.base's hook was dropped"] * (len(commands) != 2)
    said = subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "compact_indra.py")],
                          capture_output=True, text=True, encoding="utf-8").stdout
    bad += ["the hook does not print the form"] * ("L0:" not in said)
    bad += ["the hook script's own test fails"] * subprocess.run(
        [sys.executable, "-S", "-B", str(HERE / "compact_indra.py"), "--selftest"], capture_output=True).returncode
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    for item in bad:
        print("  " + item)
    print("COMPACT INDRA INSTALL FAILED" if bad else "COMPACT INDRA INSTALL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("compact.indra installed")
