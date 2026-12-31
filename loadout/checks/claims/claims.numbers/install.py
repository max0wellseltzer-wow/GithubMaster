"""Install the number-claim check (claims_numbers.py): a result in the last reply that no output yields is sent back once.

    python <GithubMaster>/loadout/checks/claims/claims.numbers/install.py <repo>
    python install.py --selftest

Copies claims_numbers.py and kits/hookkit.py to .claude/hooks/ and adds it as a Stop hook. claims.tests' and
claims.files' sibling. Why: one session recomputed another's figures and refuted 41 of 186 (session card
2026-12-04_DxZa9Wnu). No model: a number is backed when any tool result, helper report, notice or word of the
person's showed it, or when it is a rounding, a sum, a share or a count of shown ones; proposals are not judged. Calibrated 2026-12-13 (exact match only) on a real session (36 replies): 32 measured-looking figures, 2 sent
back, one of them a real slip (a count worked out by hand, said before any output showed it). One process per
stop, reading the transcript once; no tokens unless it blocks, and then once. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "claims_numbers.py", {"Stop": ""})


def selftest() -> int:
    import json
    import subprocess
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as t:
        install(Path(t))
        install(Path(t))
        hooks = json.loads((Path(t) / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["Stop"]
        commands = [h["command"] for group in hooks for h in group["hooks"]]
        bad += ["the Stop hook is not there once"] * (sum("claims_numbers.py" in c for c in commands) != 1)
        bad += ["hookkit.py was not copied"] * (not (Path(t) / ".claude" / "hooks" / "hookkit.py").is_file())
    bad += settings_merge.unmade_repo(Path(__file__))
    done = subprocess.run([sys.executable, "-B", str(HERE / "claims_numbers.py"), "--selftest"], capture_output=True, text=True)
    bad += [f"claims_numbers.py selftest: {done.stdout.strip()[-300:]}"] * bool(done.returncode)
    for item in bad:
        print("  " + item)
    print("CLAIMS NUMBERS FAILED" if bad else "CLAIMS NUMBERS OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("claims.numbers installed")
