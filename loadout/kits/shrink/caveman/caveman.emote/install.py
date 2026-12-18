"""caveman.emote: Stack an emote legend onto whatever output style a repo uses: status, actions and answers as fixed one-meaning emotes, facts still in words.

Why (Max, 2026-12-18): "say less using emotes to save on tokens ... maximizing quality", then "use the output
style as a stackable". Output styles do not stack (one `outputStyle` per workspace), and a piece may not edit
another piece's file (the bench calls that an overwrite), so this piece COMPOSES: it writes its own
.claude/output-styles/emote.md holding the rules of the style the workspace already uses (caveman.style's Max,
briefs.style, skills.skeleton: any .claude/output-styles/*.md whose `name:` matches) followed by the legend in
emote.md, and selects that. Where the style is a built-in with no file (Concise, Default) or none is set, five
lines of the Concise rules stand in. Run it AFTER the piece that sets the style; running it again rebuilds the
same file.

Adds: .claude/output-styles/emote.md; `outputStyle: "Emote"` in settings.json (and in settings.local.json only
where that file already names a style).
Cost every session: ~600 tokens in the system prompt, cached once per session (an output style is part of the
cached prefix); 0 hooks, 0 tool calls.
Measured 2026-12-18 (chain_exam.py --live, sonnet, 11 turns, 6 sessions per arm; rows in
workshop/research/2026-11-29_reply-styles/README.md round 4): a LOSS. Concise alone $0.149 (0.144-0.166), must
58/66, steps 18/18; Emote on Concise $0.171 (0.159-0.180), +15%, must 58, steps 18; Emote on Max $0.180
(0.151-0.207), +21%, must 61, steps 16. Emoji were used (61 and 64 of 66 replies) and output tokens rose 16-20%:
the emotes were added on top of the words, not in place of them. No preset uses this piece.

    python -B install.py <repo>          adds; safe to run twice; refuses before writing if something is missing
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

NAME = "Emote"
START, END = "<!-- caveman.emote: start -->", "<!-- caveman.emote: end -->"
OWN = f"""---
name: {NAME}
description: Short replies with a fixed emote legend for status and actions; facts in words. Replaces Concise.
keep-coding-instructions: true
---
# Reply style: Emote

1. Lead with the result. No preamble, no recap, no narration of steps.
2. Short by default; full detail when asked.
3. No hedging boilerplate; a caveat only when it changes the next step.
4. Never trade correctness for brevity: errors, security warnings and confirmations keep full content.
5. Commands the reader runs go in their own ```bash block.
"""


def active(repo: Path) -> str | None:
    """The style the workspace runs: settings.local.json wins over settings.json."""
    for name in ("settings.local.json", "settings.json"):
        path = repo / ".claude" / name
        if path.is_file():
            style = json.loads(path.read_text(encoding="utf-8-sig")).get("outputStyle")
            if style:
                return style
    return None


def style_file(repo: Path, style: str) -> Path | None:
    """The .claude/output-styles/*.md whose front matter names `style` (case-insensitive), if any."""
    for path in sorted((repo / ".claude" / "output-styles").glob("*.md")):
        head = path.read_text(encoding="utf-8").split("---", 2)
        found = re.search(r"^name:\s*(.+?)\s*$", head[1], re.M) if len(head) == 3 else None
        if found and found.group(1).strip("'\"").lower() == style.lower():
            return path
    return None


def body(text: str) -> str:
    """A style file's rules: the text after its front matter, without an emote block."""
    parts = text.split("---", 2)
    rules = parts[2] if text.startswith("---") and len(parts) == 3 else text
    return rules.split(START)[0].strip("\n")


def install(repo: Path) -> Path:
    repo = settings_merge.repo_folder(repo).resolve()
    target = repo / ".claude" / "output-styles" / "emote.md"
    style = active(repo)
    source = style_file(repo, style) if style else None
    if source is not None:                               # our own file when we are the style: its base, kept
        base, under = body(source.read_text(encoding="utf-8")), style
    else:
        base, under = body(OWN), "Concise"
    block = (HERE / "emote.md").read_text(encoding="utf-8").strip("\n")
    if source == target:
        under = re.search(r"Rules under the legend: (.+?)\.", target.read_text(encoding="utf-8")).group(1)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(f"""---
name: {NAME}
description: Rules under the legend: {under}. Status and actions as fixed emotes; facts in words.
keep-coding-instructions: true
---
{base}

{START}
{block}
{END}
""", encoding="utf-8")
    for name in ("settings.json", "settings.local.json"):
        path = repo / ".claude" / name
        settings = json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else None
        if (name == "settings.json" or (settings and "outputStyle" in settings)) and (settings or {}).get("outputStyle") != NAME:
            settings = settings or {}
            settings["outputStyle"] = NAME
            settings_merge.save(path, settings)
    return target


def selftest() -> int:
    import tempfile
    bad = []
    # 1. a bare repo: our own style, selected, one block after two runs
    bare = Path(tempfile.mkdtemp())
    install(bare)
    made = install(bare)
    text = made.read_text(encoding="utf-8")
    bad += ["bare: our style was not made"] * (made.name != "emote.md")
    bad += ["bare: outputStyle is not Emote"] * (
        json.loads((bare / ".claude" / "settings.json").read_text(encoding="utf-8")).get("outputStyle") != NAME)
    bad += ["bare: two runs left two blocks"] * (text.count(START) != 1)
    bad += ["bare: a local file was made"] * (bare / ".claude" / "settings.local.json").exists()
    # 2. stacked on a file style (caveman.style's Max): the block goes into max.md, the style stays Max
    max_repo = Path(tempfile.mkdtemp())
    (max_repo / ".claude" / "output-styles").mkdir(parents=True)
    (max_repo / ".claude" / "output-styles" / "max.md").write_text(
        "---\nname: Max\ndescription: x\n---\n# Max rules\n", encoding="utf-8")
    (max_repo / ".claude" / "settings.json").write_text('{"outputStyle": "Max"}', encoding="utf-8")
    install(max_repo)
    got = install(max_repo)
    body = got.read_text(encoding="utf-8")
    max_file = (max_repo / ".claude" / "output-styles" / "max.md").read_text(encoding="utf-8")
    bad += ["max: max.md was edited"] * (max_file != "---\nname: Max\ndescription: x\n---\n# Max rules\n")
    bad += ["max: Max's rules were not carried over"] * ("# Max rules" not in body)
    bad += ["max: block missing or doubled"] * (body.count(START) != 1 or body.count(END) != 1)
    bad += ["max: Emote was not selected"] * (active(max_repo) != NAME)
    bad += ["max: the base was not named Max"] * ("legend: Max." not in body)
    # 3. a built-in style named in settings.local.json: ours is selected there too
    local = Path(tempfile.mkdtemp())
    (local / ".claude").mkdir()
    (local / ".claude" / "settings.local.json").write_text('{"outputStyle": "Concise"}', encoding="utf-8")
    install(local)
    bad += ["local: Concise was not replaced"] * (active(local) != NAME)
    # 4. the legend's rules survived into the block
    for must in ("never facts", "full error", "not checked", "normal prose"):
        bad += [f"the layer lost the rule: {must}"] * (must not in text)
    # 5. a missing folder is refused
    try:
        install(bare / "absent")
        bad.append("a missing folder was not refused")
    except SystemExit as stop:
        bad += ["the refusal did not say REFUSED"] * ("REFUSED" not in str(stop))
    for item in bad:
        print("  " + item)
    print("caveman.emote FAILED" if bad else "caveman.emote OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    print(f"caveman.emote installed: {install(settings_merge.repo_arg(sys.argv[1:], __doc__))}")
