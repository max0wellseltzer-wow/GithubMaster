"""Max's saving languages become skills of a repo: any session there can use one by name, on any machine.

    python <GithubMaster>/loadout/kits/limit/skills/skills.lang/install.py <repo> [--skill <name> ...]
    python install.py --selftest

The languages (sutra, sutra-glyph, longrun, ops-lean, indra, indra-corpus, braid, receipt-cage) are pages of the
vault workshop/vaults/languages, one each; its VAULT.md says what each is for. This copies the chosen ones (all,
when none is named) to <repo>/.claude/skills/<name>/SKILL.md, which is where Claude Code looks for a repo's own
skills. They were copied on 2026-11-24 from the skills of Max's claude.ai account, so a fresh clone on any
machine carries them. Cost: each skill's name and description are listed at every session start (the eight
descriptions are about 2,200 bytes together); a skill's body loads only when it is used. Where the
account's skills are loaded too (a cloud session), a language is listed twice. No hook, no setting. A name
the vault does not have is refused before anything is written. Safe to run again: a page that changed in the
vault replaces the copy. Bench, 2027-01-01 (recall exam, haiku, 5 runs an arm, `--skill sutra` on x): 25 of 25
answers right against bare's 25 of 25, $0.0168 a run against $0.0169. Short where-is questions only: what it does on
a long session is not known.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

G = next(p for p in Path(__file__).resolve().parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

VAULT = G.parent / "workshop" / "vaults" / "languages"


def languages() -> list[str]:
    return sorted(page.stem for page in VAULT.glob("*.md") if page.name != "VAULT.md")


def install(repo: Path, skills: list[str] | None = None) -> list[str]:
    chosen = skills or languages()
    missing = [name for name in chosen if name not in languages()]
    if missing:
        raise SystemExit(f"REFUSED: not in {VAULT}: {', '.join(missing)}. It has: {', '.join(languages())}.")
    for name in chosen:
        target = settings_merge.repo_folder(repo).resolve() / ".claude" / "skills" / name / "SKILL.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(VAULT / f"{name}.md", target)
    return chosen


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo, ["sutra"])
    bad += ["naming one language installed others too"] * ([p.name for p in (repo / ".claude" / "skills").iterdir()] != ["sutra"])
    made = install(repo)
    pages = {name: (repo / ".claude" / "skills" / name / "SKILL.md") for name in made}
    bad += ["fewer than eight languages in the vault"] * (len(made) < 8)
    bad += [f"{name}: the copy is not the vault's page" for name, page in pages.items()
            if not page.is_file() or page.read_bytes() != (VAULT / f"{name}.md").read_bytes()]
    bad += [f"{name}: its page does not name it, so Claude Code would not list it" for name, page in pages.items()
            if f'name: "{name}"' not in page.read_text(encoding="utf-8")[:200]]
    try:
        install(repo, ["no-such-language"])
        bad.append("a language the vault does not have was accepted")
    except SystemExit:
        pass
    for item in bad:
        print("  " + item)
    print("SKILLS LANG FAILED" if bad else f"SKILLS LANG OK ({len(made)} languages, {settings_merge.owner()}'s)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--skill", action="append", metavar="NAME", help="one language; give it again for more. None: all")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()                      # a misspelled option is refused here, never read as "all eight"
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    print("skills.lang: " + ", ".join(install(a.repo, a.skill)))
