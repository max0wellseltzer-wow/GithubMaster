"""guide.learn: Give a repo the /learn skill: the owner predicts first, then gets the smallest hint that moves them, one rung at a time, and a fixed bug ends in a six-line autopsy.

    python <GithubMaster>/loadout/kits/guide/guide/guide.learn/install.py <repo>
    python install.py --selftest

Why: every other piece here makes a session do the work well; none helps the owner come out of a session able to
do more himself. Max, 2026-12-04, handing over a learning toolkit made for another assistant (Manware's AI
Learning Toolkit, Copilot branch: 12 prompts, 4 skills): "you know what its for. use your best judgment". That
toolkit ships no licence, so none of its text is here. Its three strongest moves are, written new and in this
repo's plain words: commit to a prediction before any help; a ladder of hints, climbed one rung at a time, the
whole answer last and only when asked for; and an autopsy of a bug that taught something. Its other nine prompts
(read, explain, test, review, api, arch, explore, retrieve, learn) are that ladder aimed at one subject each, and
are one skill here, not nine.

What it adds: one file, <repo>/.claude/skills/learn/SKILL.md. No hook, no setting, no deny rule. The mode is
left by saying "ship it".

Cost every session: 0 at start. The skill is the owner's alone to call (`disable-model-invocation: true`), so its
description is not in the list a session reads at start; its body (under 2,600 bytes) is read only when he types
/learn. Where a Claude Code version lists it all the same, the cost is its description, capped at 250 bytes.

Measured: not measured. What it changes is what the owner can do afterwards, and no bench sheet here asks that.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402   repo_arg: a flag or a mistyped path is refused, nothing written
PAGE = HERE / "SKILL.md"
sys.path.insert(0, str(HERE.parents[3]))
import settings_merge  # noqa: E402  repo_folder: a repo that is no folder is refused, not made
LIMIT = 2600      # bytes: read whole each time /learn is typed
RUNGS = 7         # 0, a question ... 6, the whole answer


def install(repo: Path) -> Path:
    if not PAGE.is_file():
        raise SystemExit(f"REFUSED: {PAGE} is missing")
    target = settings_merge.repo_folder(repo).resolve() / ".claude" / "skills" / "learn" / "SKILL.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(PAGE, target)
    return target


def refuses_without_page() -> str:
    """What install says when the page is missing: it must stop with a REFUSED line and write nothing."""
    import tempfile
    global PAGE
    real, repo = PAGE, Path(tempfile.mkdtemp())
    PAGE = HERE / "no-such-page.md"
    try:
        install(repo)
        return "it installed without a page"
    except SystemExit as stop:
        return "" if "REFUSED" in str(stop) and not list(repo.rglob("*.md")) else f"wrong stop: {stop}"
    finally:
        PAGE = real


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    target = install(repo)                               # twice: one skill, the same bytes
    stopped = refuses_without_page()
    bad += [stopped] * bool(stopped)
    made = sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*") if p.is_file())
    bad += [f"it wrote more than its one file: {made}"] * (made != [".claude/skills/learn/SKILL.md"])
    bad += ["the copy is not this piece's page"] * (target.read_bytes() != PAGE.read_bytes())
    text = PAGE.read_text(encoding="utf-8")
    head = text.split("---")[1] if text.startswith("---") else ""
    bad += ["the page does not name the skill learn, so /learn would not find it"] * ('name: "learn"' not in head)
    bad += ["the skill is not the owner's alone to call, so every session would pay for its description"
            ] * ("disable-model-invocation: true" not in head)
    said = next((line for line in head.splitlines() if line.startswith("description:")), "")
    bad += [f"the description is {len(said.encode())} bytes: over the 250 a listing shows"] * (len(said.encode()) > 262)
    bad += [f"the page is {len(text.encode())} bytes, over {LIMIT}"] * (len(text.encode()) > LIMIT)
    rungs = [line.split(".")[0] for line in text.split("## 2.")[1].split("## 3.")[0].splitlines() if line[:2] in {f"{n}." for n in range(10)}]
    bad += [f"the ladder's rungs are {rungs}, not 0 to {RUNGS - 1} in order"] * (rungs != [str(n) for n in range(RUNGS)])
    bad += ["the whole answer is not the last rung, or is given unasked"] * ("Only when they ask" not in text.split(f"{RUNGS - 1}. ")[1].splitlines()[0])
    bad += ["the mode cannot be left"] * ('"ship it"' not in text)
    bad += settings_merge.unmade_repo(Path(__file__))
    for item in bad:
        print("  " + item)
    print("guide.learn FAILED" if bad else f"guide.learn OK ({len(text.encode())} bytes, {RUNGS} rungs)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    print(f"guide.learn installed: {install(settings_merge.repo_arg(sys.argv[1:], __doc__))} (type /learn)")
