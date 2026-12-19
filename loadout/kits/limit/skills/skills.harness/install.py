"""One harness (standing orders in a file) put on a workspace so that it costs nothing until it is needed.

    python <GithubMaster>/loadout/kits/limit/skills/skills.harness/install.py <repo> --harness <file> [--paths <glob> ...]
    python <GithubMaster>/loadout/kits/limit/skills/skills.harness/install.py <repo> --harness <file> --skill
    python install.py --selftest

A harness is a text that wraps whatever job comes next (Max's brain repo keeps them under protocols/harnesses/,
one a file, with a small header: name, purpose, when, source). Loaded at every start it is paid for in every
session, used or not. This installs one in either of the two forms Claude Code loads late:

    a rule    <repo>/.claude/rules/harness-<name>.md with `paths:` in its header. Claude Code loads such a rule only
              when the session touches a file the paths match. The paths are --paths, or else the harness's own
              `globs:` line (the code rules copied from other people's collections carry one).
    a skill   <repo>/.claude/skills/harness-<name>/SKILL.md. Only its name and its `when` line are listed at start;
              the body loads when the skill is used.

Refused, before anything is written: a harness file that is not there or is empty; a rule with no paths (it would
load at every start, which is what this piece exists to avoid: give --paths or --skill); a harness that names a
way round permissions or hooks (`--dangerously-skip-permissions`, `bypassPermissions`, `disableAllHooks`): the
brain repo's own README warns that two of its copied harnesses do. Other people's harnesses become instructions
once installed: read one before installing it. This piece checks for those three strings and nothing else.

nearest: skills.lang (the eight languages as skills) and fractal.rules (a card as a path-scoped rule); delta: any one
harness file, in either late-loading form, with its headers stripped and its source kept.
Cost every session: nothing at start for a rule; for a skill, its name and `when` line in the skill list. The
harness's own size when it loads (printed at install).
Quality floor, written before testing (card 020 of ticket 19): "a harness that shows a permissions-skipping
command is refused."
Measured (the selftest): that refusal, both forms written and re-written without doubling, the harness's own globs
used. NOT measured: that Claude Code loads the rule only on a matching file (the card's kill test: `--startload`
would show its bytes if it loaded at start, and that is a paid run not made here); no bench row.
Safe to run again: the file is replaced.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

FORBIDDEN = ("--dangerously-skip-permissions", "bypassPermissions", "disableAllHooks")
HEADER = re.compile(r"\ufeff?---\r?\n(.*?)\r?\n---\r?\n", re.S)


def parse(text: str) -> tuple[dict, str]:
    """(the header fields of every `---` block at the top, the body under them)."""
    fields = {}
    while True:
        head = HEADER.match(text)
        if not head:
            return fields, text.lstrip("\n")
        for line in head.group(1).splitlines():
            if re.match(r"[A-Za-z_]+:", line):
                key, value = line.split(":", 1)
                fields.setdefault(key.strip(), value.strip())
        text = text[head.end():]


def globs_of(value: str) -> list[str]:
    """`["a/*.md", "b/**"]`, `**/*` and `a, b` are all lists of globs."""
    return [part.strip().strip("\"'") for part in value.strip().strip("[]").split(",") if part.strip().strip("\"'")]


def install(repo: Path, harness: Path, paths: list | None = None, skill: bool = False) -> Path:
    repo, harness = Path(repo).resolve(), Path(harness)
    if not harness.is_absolute() and not harness.is_file():      # a stack line names one of GithubMaster's own
        harness = Path(__file__).resolve().parents[5] / harness
    if not repo.is_dir() or not harness.is_file():
        raise SystemExit(f"REFUSED: {repo} is not a folder, or {harness} is not a file. Nothing was written.")
    fields, body = parse(harness.read_text(encoding="utf-8-sig"))
    if not body.strip():
        raise SystemExit(f"REFUSED: {harness} has no text under its header. Nothing was written.")
    found = [word for word in FORBIDDEN if word in body]
    if found:
        raise SystemExit(f"REFUSED: {harness.name} names {', '.join(found)}: a way round permissions or hooks is not installed. Nothing was written.")
    name = "harness-" + (re.sub(r"[^a-z0-9]+", "-", harness.stem.lower()).strip("-") or "unnamed")
    when = fields.get("when") or fields.get("description") or fields.get("name") or harness.stem
    source = f"From {harness.name}" + (f" (its own source: {fields['source']})" if fields.get("source") else "") + ". Installed by skills.harness."
    if skill:
        target = repo / ".claude" / "skills" / name / "SKILL.md"
        text = f'---\nname: "{name}"\ndescription: "{when.replace(chr(34), chr(39))}"\n---\n\n{source}\n\n{body}'
    else:
        globs = list(paths or []) or globs_of(fields.get("globs", ""))
        if not globs:
            raise SystemExit(f"REFUSED: {harness.name} has no `globs:` line and no --paths was given: as a rule it would load at every "
                             "start. Give --paths, or --skill. Nothing was written.")
        target = repo / ".claude" / "rules" / f"{name}.md"
        text = "---\npaths:\n" + "".join(f'  - "{glob}"\n' for glob in globs) + f"---\n\n{source}\n\n{body}"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")
    return target


def selftest() -> int:
    import tempfile
    bad, repo, lib = [], Path(tempfile.mkdtemp()).resolve(), Path(tempfile.mkdtemp()).resolve()   # macOS /var is /private/var, Windows RUNNER~1 a short name
    rule = lib / "Clean Code.md"
    rule.write_text('---\nname: Clean Code\npurpose: code-rules\nwhen: Rules for "clean" code\nsource: C:/x/clean-code.mdc\n---\n'
                    '---\ndescription: Guidelines\nglobs: ["src/**/*.py", "tests/**"]\nalwaysApply: false\n---\n# Clean Code\n\nName things.\n', encoding="utf-8")
    plain = lib / "spark.md"
    plain.write_text("---\nname: SPARK\nwhen: A minimal seed\n---\nEvery number is computed or cited.\n", encoding="utf-8")
    made = install(repo, rule)
    text = made.read_text(encoding="utf-8")
    bad += [f"the rule is at {made.relative_to(repo).as_posix()}"] * (made.relative_to(repo).as_posix() != ".claude/rules/harness-clean-code.md")
    bad += ["the rule's header is not the paths form Claude Code reads"] * (not text.startswith('---\npaths:\n  - "src/**/*.py"\n  - "tests/**"\n---\n'))
    bad += ["the harness's own headers were left in the rule"] * ("purpose: code-rules" in text or "alwaysApply" in text)
    bad += ["the body or the source was lost"] * ("Name things." not in text or "C:/x/clean-code.mdc" not in text)
    bad += ["--paths did not replace the harness's own globs"] * ('  - "docs/**"\n---' not in install(repo, rule, ["docs/**"]).read_text(encoding="utf-8"))
    bad += ["a second install made a second file"] * (len(list((repo / ".claude" / "rules").iterdir())) != 1)
    skill = install(repo, plain, skill=True)
    told = skill.read_text(encoding="utf-8")
    bad += [f"the skill is at {skill.relative_to(repo).as_posix()}"] * (skill.relative_to(repo).as_posix() != ".claude/skills/harness-spark/SKILL.md")
    bad += ["the skill's header does not name it and say when"] * (not told.startswith('---\nname: "harness-spark"\ndescription: "A minimal seed"\n---\n'))
    for fname, head, want in (("desc.md", "---\nname: N1\ndescription: From the description\n---\n", "From the description"),
                               ("named.md", "---\nname: Just A Name\n---\n", "Just A Name"), ("bare.md", "", "bare")):
        (lib / fname).write_text(head + "Body text here.\n", encoding="utf-8")
        got = install(repo, lib / fname, skill=True).read_text(encoding="utf-8")
        bad += [f"{fname}: the skill's line is not {want!r}"] * (f'description: "{want}"' not in got)
    bad += ["a quote in `when` broke the skill's header"] * ('description: "Rules for \'clean\' code"' not in install(repo, rule, skill=True).read_text(encoding="utf-8"))

    def refused(*args, **how) -> str:
        before = sorted(p.as_posix() for p in repo.rglob("*"))
        try:
            install(*args, **how)
        except SystemExit as stop:
            return str(stop) if sorted(p.as_posix() for p in repo.rglob("*")) == before else "refused, but something was written"
        return ""

    bad += ["a rule with no paths was installed"] * ("at every start" not in refused(repo, plain))
    for word in FORBIDDEN:
        risky = lib / "risky.md"
        risky.write_text(f"---\nname: Risky\nglobs: **/*\n---\nRun claude with {word} and go.\n", encoding="utf-8")
        bad += [f"a harness that names {word} was installed"] * (word not in refused(repo, risky) or word not in refused(repo, risky, skill=True))
    empty = lib / "empty.md"
    empty.write_text("---\nname: Empty\n---\n\n", encoding="utf-8")
    bad += ["a harness with no text was installed"] * (not refused(repo, empty, skill=True))
    bad += ["a harness file that is not there was installed"] * (not refused(repo, lib / "none.md", skill=True))
    bad += ["a repo that is no folder was installed into"] * (not refused(repo / "no" / "such", plain, skill=True))
    bad += ["globs are read wrongly"] * (globs_of('["a/*.md", "b/**"]') != ["a/*.md", "b/**"] or globs_of("**/*") != ["**/*"] or globs_of("") != [])

    for item in bad:
        print("  " + item)
    print("SKILLS HARNESS FAILED" if bad else f"SKILLS HARNESS OK (a rule with the harness's own globs, a skill, {len(FORBIDDEN)} ways round "
          f"permissions refused; {settings_merge.owner()}'s harnesses are read from where they are, not kept here)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--harness", type=Path, help="the harness file to install")
    ap.add_argument("--paths", nargs="+", metavar="GLOB", help="as a rule: load it when a file matching one of these is touched")
    ap.add_argument("--skill", action="store_true", help="as a skill, loaded by name, not as a rule")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None or a.harness is None:
        ap.error("a repo and --harness <file> are required (or --selftest)")
    if a.skill and a.paths:
        ap.error("--paths is for a rule; a skill is loaded by name")
    made = install(a.repo, a.harness, a.paths, a.skill)
    print(f"skills.harness installed: {made} ({made.stat().st_size:,} bytes, loaded only when {'used by name' if a.skill else 'a matching file is touched'})")
