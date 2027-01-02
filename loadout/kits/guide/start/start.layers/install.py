"""Start layers: add a few measured lines to every session's start context (atlas, ledger, proof, recap).

    python <GithubMaster>/loadout/kits/guide/start/start.layers/install.py <repo> [--with atlas,ledger,proof]
    python install.py --selftest

Copies layers.py to .claude/hooks/ and adds one SessionStart hook per layer named (default atlas,ledger,proof).
A start layer is written PRESET:layer in the 2026-12-17 bench (workshop/research/2026-12-17_start-layers).
nearest: recall.ledger (files read and edited, given back after a compaction); delta: the owner's rulings, kept word
for word in .claude/LEDGER.md across /clear and new sessions. nearest: packet.state (git, tests, open lines at Stop);
delta: recap is at start, ledger holds decisions, not state.
Cost every session: about 1.5k start tokens for atlas+ledger+proof on a small repo; atlas is capped at 6,000 characters.
Measured: on lean-bone (haiku, three-session held-out exam, 3 runs) 9/9 every run against lean-bone's 9, 9, 7, and
about half the billed tokens of bare. Stacks on anything. Safe to run again.
"""

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

KNOWN = ("atlas", "ledger", "proof", "recap", "finish", "steps", "shelf")
HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/layers.py" {}'


def install(repo: Path, layers=("atlas", "ledger", "proof")) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "layers.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "layers.py", dest)
    settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": HOOK.format(name)}]}
                                                 for name in layers]})


def parse(args):
    layers = ["atlas", "ledger", "proof"]
    if "--with" in args:
        i = args.index("--with")
        layers = [x for x in (args[i + 1] if i + 1 < len(args) else "").split(",") if x]
        unknown = [x for x in layers if x not in KNOWN]
        if unknown or not layers:
            raise SystemExit(f"start.layers: unknown layer {unknown or '(none)'}; known: {', '.join(KNOWN)}")
    return layers


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q", str(repo)], capture_output=True)
    install(repo)
    install(repo)
    starts = [h["command"] for g in json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["SessionStart"]
              for h in g["hooks"]]
    bad += [f"installed twice, start hooks {starts}"] * (sorted(starts) != sorted(HOOK.format(n) for n in ("atlas", "ledger", "proof")))
    bad += ["layers.py not copied"] * (not (repo / ".claude" / "hooks" / "layers.py").is_file())
    install(repo, parse(["x", "--with", "steps,shelf"]))
    now = [h["command"] for g in json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["SessionStart"]
           for h in g["hooks"]]
    bad += ["steps and shelf were not hooked"] * (not {HOOK.format("steps"), HOOK.format("shelf")} <= set(now))
    bad += ["--with did not pick"] * (parse(["x", "--with", "recap"]) != ["recap"])
    try:
        parse(["x", "--with", "nope"])
        bad.append("an unknown layer was taken")
    except SystemExit:
        pass
    bad += ["layers.py's own test fails"] * subprocess.run([sys.executable, "-S", "-B", str(HERE / "layers.py"), "--selftest"],
                                                          capture_output=True).returncode
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    shutil.rmtree(repo, ignore_errors=True)
    for item in bad:
        print("  " + item)
    print("START.LAYERS FAILED" if bad else "START.LAYERS OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    repo = settings_merge.repo_arg(sys.argv[1:], __doc__)
    chosen = parse(sys.argv[2:])
    install(repo, chosen)
    print("start.layers installed: " + ",".join(chosen))
