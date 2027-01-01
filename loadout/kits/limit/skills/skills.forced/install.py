"""Max's saving languages made constant in a repo: a hook applies them, Claude does not choose them.

    python <GithubMaster>/loadout/kits/limit/skills/skills.forced/install.py <repo> --skill <name> [--skill <name> ...]
    python <GithubMaster>/loadout/kits/limit/skills/skills.forced/install.py <repo> --rule <name> [--rule <name> ...]
    python install.py --selftest

skills.lang lists a language; a listed skill is used only when Claude picks it (race-indra, listed: +2% against
bare). This piece forces it (ticket 20): each named language's vault page (workshop/vaults/languages/<name>.md),
without its front matter, goes to <repo>/.claude/forced/<name>.md, and one SessionStart hook,
.claude/hooks/forced_rules.py, gives all of them to Claude at every start, /clear, resume and compaction. A
language must be named: forcing all eight at once is never the default. Cost: the pages' bytes at every start
(sutra about 3,600; longrun about 14,900, cut to 6,000). One hook for any number of languages, so it stacks
with itself and with skills.lang. A name the vault does not have is refused before anything is written. Safe to
run again: a page that changed in the vault replaces the copy. Bench, 2027-01-01 (recall exam, haiku, 5 runs an arm,
`--skill sutra` on x): 25 of 25 answers right against bare's 25 of 25, $0.0161 a run against $0.0169 (five runs: too
few to call that a saving). Short where-is questions only: what it does on a long session is not known.
--rule forces a page of workshop/vaults/rules/ the same way (ticket 22): one rule a file, written for a cost the
deep mine found, or a copy of one of Max's harnesses. --skill and --rule may be given together.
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
RULES = VAULT.parent / "rules"


def rules() -> list[str]:
    return sorted(page.stem for page in RULES.glob("*.md") if page.name != "VAULT.md")
HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/forced_rules.py"'


def body(page: Path) -> str:
    """The page without its front matter: the description is for a listing, the rules are what is forced."""
    return re.sub(r"\A---\n.*?\n---\n+", "", page.read_text(encoding="utf-8"), flags=re.S)


def install(repo: Path, skills: list[str], rules_named: list[str] | None = None) -> list[str]:
    rules_named = rules_named or []
    if not skills and not rules_named:
        raise SystemExit("REFUSED: name each language to force with --skill (or a rule with --rule); forcing all is never the default.")
    missing = [name for name in skills if name not in languages()] + [f"rule {name}" for name in rules_named if name not in rules()]
    if missing:
        raise SystemExit(f"REFUSED: not in {VAULT} or {RULES}: {', '.join(missing)}. Languages: {', '.join(languages())}. "
                         f"Rules: {', '.join(rules())}.")
    repo = Path(repo).resolve()
    for name, page in [(n, VAULT / f"{n}.md") for n in skills] + [(f"rule-{n}", RULES / f"{n}.md") for n in rules_named]:
        target = repo / ".claude" / "forced" / f"{name}.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body(page), encoding="utf-8", newline="\n")
    dest = repo / ".claude" / "hooks" / "forced_rules.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "forced_rules.py", dest)
    settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": HOOK}]}]})
    return skills + [f"rule {n}" for n in rules_named]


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
    install(repo, [], ["batch"])
    bad += ["a rule was not forced"] * (not (repo / ".claude" / "forced" / "rule-batch.md").is_file())
    try:
        install(repo, [], ["no-such-rule"])
        bad.append("a rule the folder does not have was accepted")
    except SystemExit:
        pass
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
    ap.add_argument("--rule", action="append", default=[], metavar="NAME", help="one rule of workshop/vaults/rules to force")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    print("skills.forced: " + ", ".join(install(a.repo, a.skill, a.rule)))
