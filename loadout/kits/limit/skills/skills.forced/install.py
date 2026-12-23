"""Max's saving languages made constant in a repo: a hook applies them, Claude does not choose them.

    python <GithubMaster>/loadout/kits/limit/skills/skills.forced/install.py <repo> --skill <name> [--skill <name> ...]
    python install.py --selftest

skills.lang lists a language; a listed skill is used only when Claude picks it (race-indra, listed: +2% against
bare). This piece forces it (ticket 20): each named language's vault page (workshop/vaults/languages/<name>.md),
without its front matter, goes to <repo>/.claude/forced/<name>.md, and one SessionStart hook,
.claude/hooks/forced_rules.py, gives all of them to Claude at every start, /clear, resume and compaction. A
language must be named: forcing all eight at once is never the default. Cost: the pages' bytes at every start
(sutra about 3,600; longrun about 14,900, cut to 6,000). One hook for any number of languages, so it stacks
with itself and with skills.lang. A name the vault does not have is refused before anything is written. Safe to
run again: a page that changed in the vault replaces the copy. Not yet measured on the bench (ticket 20).
It forced rule texts too (--rule, ticket 22) until 2026-12-23, when Max ruled that a rule is code or it goes.
"""
from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

LANG = settings_merge.piece(settings_merge.find_piece("skills.lang") / "install.py")   # one list of languages
VAULT, languages = LANG.VAULT, LANG.languages
HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/forced_rules.py"'


def body(page: Path) -> str:
    """The page without its front matter: the description is for a listing, the rules are what is forced."""
    return re.sub(r"\A---\n.*?\n---\n+", "", page.read_text(encoding="utf-8"), flags=re.S)


def install(repo: Path, skills: list[str]) -> list[str]:
    if not skills:
        raise SystemExit("REFUSED: name each language to force with --skill; forcing all is never the default.")
    missing = [name for name in skills if name not in languages()]
    if missing:
        raise SystemExit(f"REFUSED: not in {VAULT}: {', '.join(missing)}. Languages: {', '.join(languages())}.")
    repo = Path(repo).resolve()
    for name, page in [(n, VAULT / f"{n}.md") for n in skills]:
        target = repo / ".claude" / "forced" / f"{name}.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body(page), encoding="utf-8", newline="\n")
    dest = repo / ".claude" / "hooks" / "forced_rules.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "forced_rules.py", dest)
    settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": HOOK}]}]})
    return skills


def selftest() -> int:
    import json
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    for wrong in ([], ["no-such-language"]):
        try:
            install(repo, wrong)
            bad.append(f"{wrong or 'no language'} was accepted")
        except SystemExit:
            pass
    bad += ["a refusal wrote something"] * (repo / ".claude").exists()
    install(repo, ["sutra"])
    install(repo, ["sutra", "indra"])
    hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["SessionStart"]
    bad += ["installed twice, the hook is there twice"] * (len(hooks) != 1)
    forced = sorted(p.name for p in (repo / ".claude" / "forced").iterdir())
    bad += [f"forced {forced}, not indra and sutra"] * (forced != ["indra.md", "sutra.md"])
    bad += ["the front matter was forced too"] * ((repo / ".claude" / "forced" / "sutra.md").read_text(encoding="utf-8").startswith("---"))
    said = subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "forced_rules.py")],
                          capture_output=True, text=True, encoding="utf-8").stdout
    context = json.loads(said)["hookSpecificOutput"]["additionalContext"] if said.strip() else ""
    bad += ["the hook does not give both languages"] * ("## sutra (forced)" not in context or "## indra (forced)" not in context)
    bad += ["the hook script's own test fails"] * subprocess.run(
        [sys.executable, "-S", "-B", str(HERE / "forced_rules.py"), "--selftest"], capture_output=True).returncode
    for item in bad:
        print("  " + item)
    print("SKILLS FORCED FAILED" if bad else f"SKILLS FORCED OK ({len(context):,} bytes forced for sutra and indra)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--skill", action="append", default=[], metavar="NAME", help="one language to force; again for more")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    print("skills.forced: " + ", ".join(install(a.repo, a.skill)))
