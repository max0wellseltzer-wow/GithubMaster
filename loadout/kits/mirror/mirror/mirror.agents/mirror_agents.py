"""The rules this workspace's Claude obeys, printed as a block other agents (Codex, Cursor, Gemini) can read.

    python .claude/hooks/mirror_agents.py [repo]          prints the block; writes nothing
    python mirror_agents.py --selftest

Claude Code reads .claude/settings.json; other agents read AGENTS.md and never see its deny and ask rules or the
gate's checks. This prints one block between `<!-- mirror.agents:start -->` and `<!-- mirror.agents:end -->`: the
rule files Claude reads (CLAUDE.md, .claude/rules/), named to be read, not copied; the deny rules (what must never
be done), the ask rules (what needs the owner first) and every command in config/checks.txt (what must pass before
finishing). A `Bash(...)` rule is shown as its command; the PowerShell and `git -C <folder>` copies settings_merge
writes for each are left out. With no rule anywhere it says so and prints no block. It only prints: rules.base
counts AGENTS.md as a rule file no session may write, so the owner pastes the block into AGENTS.md (or replaces the
old block) by hand.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]   # installed, then in GithubMaster
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

START, END = "<!-- mirror.agents:start -->", "<!-- mirror.agents:end -->"
TOOL = re.compile(r"^(\w+)\((.*)\)$")


def shown(rules: list) -> list:
    """Each rule once, as a person would say it: `Bash(git push -f*)` -> `git push -f...`."""
    out = []
    for rule in rules:
        found = TOOL.match(str(rule))
        tool, arg = (found.group(1), found.group(2)) if found else (str(rule), "")
        if tool == "PowerShell" or arg.startswith("git -C *"):
            continue
        text = f"run `{arg.replace('*', '...')}`" if tool == "Bash" else f"{tool} {arg.replace('*', '...')}".strip()
        if text not in out:
            out.append(text)
    return out


STOPS = ("pre-commit", "pre-merge-commit", "commit-msg", "pre-push", "pre-rebase")   # the git hooks that can refuse


def held(top: Path, folder: str | None = None) -> list:
    """The git hooks of this repo (its own setting, not the machine's) that can refuse a commit or a push: git runs them for whoever types the command,
    so they hold an agent that never read a rule. Everything else in the block is asked, not enforced, outside
    Claude Code; the block says which is which."""
    if folder is None:
        import subprocess
        try:
            folder = subprocess.run(["git", "-C", str(top), "config", "--local", "--get", "core.hooksPath"], capture_output=True,
                                    text=True, timeout=20).stdout.strip() or ".git/hooks"
        except (OSError, subprocess.SubprocessError):
            folder = ".git/hooks"
    return [f"{folder.rstrip('/')}/{name}" for name in STOPS if (top / folder / name).is_file()]


def rules_found(top: Path) -> list:
    """The rule files Claude Code reads by itself and no other agent does; one that only passes on AGENTS.md is none."""
    found = [top / "CLAUDE.md", top / ".claude" / "CLAUDE.md", *sorted((top / ".claude" / "rules").rglob("*.md"))]
    out = []
    for path in found:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
            same = (top / "AGENTS.md").is_file() and path.samefile(top / "AGENTS.md")
        except OSError:
            continue
        if not same and any(line.strip() and line.strip() not in ("@AGENTS.md", "@./AGENTS.md", "@../AGENTS.md") for line in text.splitlines()):
            out.append(path.relative_to(top).as_posix())
    return out


def block(top: Path) -> str:
    """The block, or "" when the workspace holds no rule at all."""
    try:
        perms = json.loads((top / ".claude" / "settings.json").read_text(encoding="utf-8")).get("permissions", {})
    except (OSError, ValueError):
        perms = {}
    try:
        checks = [line.strip() for line in (top / "config" / "checks.txt").read_text(encoding="utf-8").splitlines()
                  if line.strip() and not line.lstrip().startswith("#")]
    except OSError:
        checks = []
    lines = [START, "## Rules every agent here follows (the same ones Claude Code is held to)", ""]
    files = rules_found(top)
    if files:
        lines += ["**Read first, and follow** (Claude Code loads these by itself): " + ", ".join(f"`{f}`" for f in files), ""]
    for title, rules in (("Never", shown(perms.get("deny", []))), ("Ask the owner first", shown(perms.get("ask", [])))):
        if rules:
            lines += [f"**{title}:**", *[f"- {r}" for r in rules], ""]
    if checks:
        lines += ["**Before you finish, each of these must exit 0** (run from the repo root):",
                  *[f"- `{c}`" for c in checks], ""]
    hooks = held(top)
    if hooks:
        lines += ["**Enforced for every agent** (git runs these and refuses the commit or push; the rules above are "
                  "enforced in Claude Code only, so an agent that does not read `.claude/` is trusted to follow them):",
                  *[f"- `{h}`" for h in hooks], ""]
    return "\n".join(lines + [END]) if lines[3:] else ""


def selftest() -> int:
    top = kit.sandbox()
    (top / ".claude").mkdir()
    (top / ".claude" / "settings.json").write_text(json.dumps({"permissions": {
        "deny": ["Bash(git push --force*)", "PowerShell(git push --force*)", "Bash(git -C * push --force*)",
                 "Read(./.env)"],
        "ask": ["Bash(git commit*)"]}}), encoding="utf-8")
    (top / "config").mkdir()
    (top / "config" / "checks.txt").write_text("# a comment\npytest -q\n", encoding="utf-8")
    text = block(top)
    bad = ["the deny rule is missing"] * ("run `git push --force...`" not in text)
    bad += ["a PowerShell or git -C copy was shown"] * (text.count("push --force") != 1)
    bad += ["a non-Bash rule is missing"] * ("Read ./.env" not in text)
    bad += ["the ask rule is missing"] * ("run `git commit...`" not in text)
    bad += ["the check is missing or the comment shown"] * ("`pytest -q`" not in text or "a comment" in text)
    bad += ["the block is not fenced"] * (not (text.startswith(START) and text.endswith(END)))
    bad += ["a bare repo gave more than the fence"] * (len(block(kit.sandbox()).splitlines()) > 4)
    bare = kit.sandbox()
    bad += [f"a repo with no rules got a block: {block(bare)!r}"] * (block(bare) != "")
    (bare / "CLAUDE.md").write_text("# app\n\n- never edit data/ by hand\n", encoding="utf-8")
    bad += [f"the rules file was left out: {block(bare)!r}"] * ("`CLAUDE.md`" not in block(bare) or "never edit" in block(bare))
    (bare / "AGENTS.md").write_text("# app\n", encoding="utf-8")
    (bare / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
    bad += ["a CLAUDE.md that only reads AGENTS.md was pointed to from AGENTS.md"] * (block(bare) != "")
    (bare / ".claude" / "rules").mkdir(parents=True)
    (bare / ".claude" / "rules" / "api.md").write_text("- no floats for money\n", encoding="utf-8")
    bad += ["a file in .claude/rules was left out"] * ("`.claude/rules/api.md`" not in block(bare))
    (top / "gh").mkdir()
    for name in ("pre-push", "post-commit", "pre-commit"):
        (top / "gh" / name).write_text("#!/bin/sh\n", encoding="utf-8")
    bad += ["the git hooks that refuse were not the ones named"] * (held(top, "gh") != ["gh/pre-commit", "gh/pre-push"])
    bad += ["a folder with no hooks named some"] * (held(top, "none-here") != [])
    bad += ["it wrote a file"] * (top / "AGENTS.md").exists()
    bad += ["a rule with no parentheses was lost or broken"] * (shown(["WebFetch"]) != ["WebFetch"] or shown(["Read()"]) != ["Read"])
    bad += ["the same rule twice was shown twice"] * (shown(["Bash(rm -rf*)", "Bash(rm -rf*)"]) != ["run `rm -rf...`"])
    bad += ["Never / Ask / checks headings missing"] * any(h not in text for h in ("**Never:**", "**Ask the owner first:**", "**Before you finish, each of these must exit 0**"))
    import subprocess
    me = [sys.executable, "-S", "-B", str(Path(__file__).resolve())]
    cli = subprocess.run([*me, str(top)], capture_output=True, text=True, timeout=60)
    bad += [f"cli on a repo: {cli.returncode}"] * (cli.returncode != 0 or cli.stdout.strip() != text.strip())
    cli = subprocess.run([*me, str(kit.sandbox())], capture_output=True, text=True, timeout=60)
    bad += [f"no rules: the reason was not said: {cli.stdout!r}"] * ("no rules to mirror" not in cli.stdout or START in cli.stdout or cli.returncode != 0)
    home = HERE / "install.py"       # in GithubMaster: the installer copies the tool and hookkit
    if home.is_file():
        import tempfile
        repo = Path(tempfile.mkdtemp())
        subprocess.run([sys.executable, "-B", str(home), str(repo)], capture_output=True, timeout=60)
        bad += [f"install did not place {n}" for n in ("mirror_agents.py", "hookkit.py") if not (repo / ".claude" / "hooks" / n).is_file()]
    return kit.report("MIRROR AGENTS", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(block(kit.root({"cwd": sys.argv[1] if sys.argv[1:] else "."})) or
          "[mirror.agents] no rules to mirror: no CLAUDE.md, no .claude/rules, no deny or ask rule in .claude/settings.json, "
          "no config/checks.txt, no git hook that refuses")
