"""recipe.skill: drafts a skill from the process a session just followed.

    python -S -B .claude/hooks/recipe_skill.py <name> [transcript.jsonl] [--out <folder>]
    python recipe_skill.py --selftest

A process that worked once is worth keeping as a skill, so the next product starts at step one of a known path
instead of a blank prompt. A session asked to "turn what we did into a skill" writes from its memory of the session,
which a compaction has thinned. This writes from the transcript: the owner's prompts in order (the steps), the tools
and helpers used, the files made. The transcript is the newest for this checkout under ~/.claude/projects/ that holds
two prompts or more besides the wish for a skill (a new session opened only to ask for it is not the process), unless
one is named; the line it prints says which. The draft goes to docs/skill-drafts/<name>/SKILL.md, never to .claude/skills/: it holds this project's
names and its corrections, and it is a skill only after the owner generalizes it (its checklist says how) and moves
it. An existing draft is never overwritten.
"""

from __future__ import annotations

import datetime
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
KITS = [p for p in HERE.parents if p.name == "kits"][:1]
sys.path[:0] = [str(HERE)] + [str(p) for p in KITS] + [str(p / "remember" / "recipe" / "recipe.bash") for p in KITS]
import hookkit as kit  # noqa: E402
try:
    import recipe_bash  # noqa: E402   when recipe.bash is installed: the commands that worked, as its script
except ImportError:
    recipe_bash = None

DRAFTS = Path("docs") / "skill-drafts"
WRITERS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}


WISH = re.compile(r"\bskill\b", re.I)


def prompts_kept(rows: list) -> list:
    """The process: what the owner typed, without a last prompt that only asks for the skill."""
    said = asks(rows)
    return said[:-1] if len(said) > 1 and WISH.search(said[-1]) and len(said[-1].split()) <= 20 else said


def newest(top: Path) -> Path | None:
    """The newest transcript Claude Code kept for this checkout that holds a process; the newest of all when none does."""
    slug = re.sub(r"[^A-Za-z0-9]", "-", str(top))
    found = sorted((Path.home() / ".claude" / "projects" / slug).glob("*.jsonl"), key=lambda p: p.stat().st_mtime)
    whole = (p for p in reversed(found) if len(prompts_kept(kit.transcript({"transcript_path": str(p)}))) > 1)
    return next(whole, found[-1] if found else None)


def asks(rows: list) -> list:
    """What the owner typed, in order: no tool results, no command wrappers, no hook or system text."""
    out = []
    for row in rows:
        msg = row.get("message") or {}
        if row.get("type") != "user" or not isinstance(msg, dict) or row.get("isMeta"):
            continue
        body = msg.get("content")
        parts = [body] if isinstance(body, str) else [p.get("text", "") for p in body or []
                                                       if isinstance(p, dict) and p.get("type") == "text"]
        text = " ".join(" ".join(parts).split())
        if text and not text.startswith(("<", "[Request interrupted", "Caveat:")):
            out.append(text)
    return out


def commands(top: Path, session: str) -> str:
    """recipe.bash's replayable script for this session, or '' when it is not installed or kept nothing."""
    if not recipe_bash or not session:
        return ""
    steps = kit.load(top, recipe_bash.STATE).get("runs", {}).get(session) or []
    return recipe_bash.script(steps) if steps else ""


def draft(name: str, rows: list, top: Path, session: str = "") -> str:
    steps, tools, helpers, made = prompts_kept(rows), Counter(), Counter(), []
    for _, tool, ask in kit.tool_uses(rows):
        tools[tool] += 1
        if tool in ("Agent", "Task") or tool == "Skill":
            helpers[str(ask.get("subagent_type") or ask.get("skill") or ask.get("description") or tool)] += 1
        if tool in WRITERS and ask.get("file_path"):
            path = Path(str(ask["file_path"]))
            rel = path.relative_to(top).as_posix() if path.is_absolute() and top in path.parents else path.as_posix()
            made += [rel] * (rel not in made)
    first = re.split(r"(?<=[.!?])\s", steps[0])[0][:200] if steps else "a process"
    lines = ["---", f"name: {name}", f"description: Use when asked to {first[0].lower() + first[1:] if first else ''} "
             f"Drafted from a session on {datetime.date.today().isoformat()}; generalize before use.", "---", "",
             f"# {name}", "", "## Steps", "", "The owner's prompts in the order the session met them. Make each one general.", ""]
    lines += [f"{n}. {s[:300]}{'...' if len(s) > 300 else ''}" for n, s in enumerate(steps, 1)] or ["(no prompt found)"]
    lines += ["", "## What it used", "", "- tools: " + (", ".join(f"{t} {n}" for t, n in tools.most_common()) or "none")]
    lines += ["- helpers: " + ", ".join(f"{h} {n}" for h, n in helpers.most_common())] * bool(helpers)
    lines += ["", "## What it made", ""] + [f"- {m}" for m in made[:40]] + ["(nothing written)"] * (not made)
    worked = commands(top, session)
    lines += ["", "## Commands that worked (recipe.bash)", "", "```bash", worked.strip(), "```"] * bool(worked)
    lines += ["", "## Before this is a skill", "",
              "- [ ] Replace this project's names (product, brand, audience) with inputs the skill asks for.",
              "- [ ] Cut the steps that were corrections of a mistake, not part of the process.",
              "- [ ] Say what done looks like: the check that ends a run (live link, tests, a page that passes page.ship).",
              "- [ ] Name where it asks before it spends money or publishes.",
              f"- [ ] Move this folder to .claude/skills/{name}/ when it reads true for the next product.", ""]
    return "\n".join(lines)


def main(argv: list) -> int:
    names = [a for a in argv if not a.startswith("--") and (argv.index(a) == 0 or argv[argv.index(a) - 1] != "--out")]
    if not names or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", names[0]):
        print("Name the skill in lowercase words joined by hyphens: recipe_skill.py launch-site [transcript.jsonl]")
        return 2
    top = kit.root({})
    source = Path(names[1]) if len(names) > 1 else newest(top)
    rows = kit.transcript({"transcript_path": str(source or "")})
    if not rows:
        print(f"No transcript rows in {source or '~/.claude/projects/ for ' + str(top)}. Name one: recipe_skill.py {names[0]} <file>")
        return 1
    folder = Path(argv[argv.index("--out") + 1]) if "--out" in argv[:-1] else top / DRAFTS / names[0]
    if (folder / "SKILL.md").exists():
        print(f"REFUSED: {folder / 'SKILL.md'} exists; a draft is never overwritten. Pick another name or --out.")
        return 1
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "SKILL.md").write_text(draft(names[0], rows, top, source.stem if source else ""), encoding="utf-8")
    print(f"drafted: {folder / 'SKILL.md'} ({len(prompts_kept(rows))} step(s) of session {source.stem if source else '?'}). Generalize it with its checklist, then move it.")
    return 0


def selftest() -> int:
    import contextlib
    import io
    import json
    import os
    import subprocess
    # no project of the session's: with one named, the draft by hand below was looked for in that project's transcripts
    os.environ.pop("CLAUDE_PROJECT_DIR", None)
    top = kit.sandbox()
    rows = [{"type": "user", "message": {"role": "user", "content": "Research the audience for a running band. Then plan."}},
            {"type": "user", "message": {"role": "user", "content": "<command-name>/clear</command-name>"}},
            {"type": "assistant", "message": {"role": "assistant", "content": [
                {"type": "tool_use", "name": "Agent", "input": {"subagent_type": "Explore", "prompt": "refs"}},
                {"type": "tool_use", "name": "Write", "input": {"file_path": str(top / "site" / "index.html"), "content": "x"}},
                {"type": "tool_use", "name": "Edit", "input": {"file_path": str(top / "site" / "index.html")}}]}},
            {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "content": "ok"}]}},
            {"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": "Deploy it to a host."}]}}]
    source = top / "t.jsonl"
    source.write_text("\n".join(json.dumps(r) for r in rows) + "\nnot json\n", encoding="utf-8")
    text = draft("launch-site", kit.transcript({"transcript_path": str(source)}), top)
    bad = ["steps wrong"] * (not ("1. Research the audience" in text and "2. Deploy it to a host." in text and "3." not in text))
    bad += ["description wrong"] * ("description: Use when asked to research the audience for a running band." not in text)
    bad += ["tools wrong"] * ("Write 1" not in text or "helpers: Explore 1" not in text)
    bad += ["made wrong"] * (text.count("- site/index.html") != 1)
    if recipe_bash:
        kit.save(top, recipe_bash.STATE, {"order": ["t"], "runs": {"t": [{"cwd": str(top), "cmd": "npm run build"}]}})
        with_bash = draft("launch-site", kit.transcript({"transcript_path": str(source)}), top, "t")
        bad += ["recipe.bash commands left out"] * ("npm run build" not in with_bash)
    bad += ["recipe.bash missing in GithubMaster"] * (recipe_bash is None and bool(KITS))
    with contextlib.redirect_stdout(io.StringIO()):
        out = top / "drafts"
        first = main(["launch-site", str(source), "--out", str(out)])
        again = main(["launch-site", str(source), "--out", str(out)])
        named = main(["Launch Site"])
    bad += ["did not write"] * (first != 0 or not (out / "SKILL.md").is_file())
    bad += ["overwrote a draft"] * (again != 1)
    bad += ["took a bad name"] * (named != 2)
    # the command itself: a refusal has its exit code; the session that only asks for the skill is not the one drafted
    home = top / "home"
    kept = home / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(top.resolve()))
    kept.mkdir(parents=True)
    (kept / "work.jsonl").write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
    (kept / "asking.jsonl").write_text(json.dumps({"type": "user", "message": {"role": "user", "content": "save it as a skill"}}) + "\n", encoding="utf-8")
    os.utime(kept / "work.jsonl", (1, 1))
    env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home)}
    run = lambda: subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "band-site"], cwd=str(top), env=env, capture_output=True, text=True)  # noqa: E731
    one, two = run(), run()
    bad += [f"drafted from the wrong session: {one.stdout.strip()}"] * (one.returncode != 0 or "2 step(s) of session work" not in one.stdout)
    bad += [f"a refused draft exited {two.returncode}, not 1"] * (two.returncode != 1 or "REFUSED" not in two.stdout)
    last = rows + [{"type": "user", "message": {"role": "user", "content": "Now save this as a skill"}}]
    bad += ["the wish for a skill became a step of it"] * (len(prompts_kept(last)) != 2)
    return kit.report("recipe.skill", bad)


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
