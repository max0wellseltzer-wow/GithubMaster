"""guide.brace: a prompt that matches a brace is handed its steps, so any model follows a kept route instead of deriving one.

    UserPromptSubmit hook:  python -S -B .claude/hooks/guide_brace.py --hook
    python .claude/hooks/guide_brace.py "the task in words"     the brace that fits, whole (exit 1 when none does)
    python .claude/hooks/guide_brace.py --list                  every brace: its name and its @when words
    python guide_brace.py --selftest

A brace is a small text file, <repo>/.claude/braces/<name>.brace, that a person writes and owns:

    @when bug error fail broken crash fix traceback wrong      the words that call it
    @do reproduce once > read the failing line > one hypothesis > smallest fix > rerun the same command
    @check fix touches only the cause? test output pasted, not described?
    @stop when the same command passes

At each prompt the hook counts how many of a brace's @when words are in the prompt (whole words, any case). The brace
with the most, and at least 2, is given: its @do, @check and @stop lines, under 900 bytes, with "follow unless the
task says otherwise". A prompt of four words or fewer that says a brace's own name ("fix bug", "review changes") also
calls it. Equal scores: the first name in a-z order. Silent on every other prompt, and where there is no braces
folder. A brace that cannot be read is passed over.

The same text goes to whichever model reads the prompt: nothing here names a model, so a lead, a subagent told to run
the command line form, and a headless run (leanp) all get the one route. It is the hook form of brain's
fractal-memory `fz.py brace` and prompt_brace.py (the match rule is theirs), without the packs.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

LIMIT = 900          # bytes into context, at most
NEED = 2             # @when words a prompt must hold
GIVEN = ("@do", "@check", "@stop")


def braces(top: Path) -> list[tuple[str, set, str]]:
    """(name, its @when words, its text) for each readable brace of this repo, a-z."""
    out = []
    for f in sorted((Path(top) / ".claude" / "braces").glob("*.brace")):
        try:
            text = f.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        m = re.search(r"^@when (.+)$", text, re.M)
        out.append((f.stem, set(m.group(1).lower().split()) if m else set(), text))
    return out


def named(name: str, words: list) -> bool:
    """The brace's own name, as words in a row; a plural s is let through."""
    parts = name.lower().split("-")
    return any(all(words[i + j] in (p, p + "s") for j, p in enumerate(parts))
               for i in range(len(words) - len(parts) + 1))


def best(top: Path, task: str) -> tuple[int, str, str]:
    """(score, name, text) of the brace that fits the task best; score 0 when none shares a word."""
    words = re.findall(r"[a-z]+", task.lower())
    top_score = (0, "", "")
    for name, when, text in braces(top):
        score = len(set(words) & when) + (NEED if len(words) <= 4 and named(name, words) else 0)
        if score > top_score[0]:
            top_score = (score, name, text)
    return top_score


def said(name: str, text: str) -> str:
    body = "\n".join(line for line in text.splitlines() if line.startswith(GIVEN))
    out = f"[guide.brace {name}] follow unless the task says otherwise:\n{body}"
    return out.encode("utf-8")[:LIMIT].decode("utf-8", "ignore")


def reply(ev: dict) -> dict | None:
    score, name, text = best(kit.root(ev), kit.prompt(ev))
    return kit.context("UserPromptSubmit", said(name, text)) if score >= NEED else None


def selftest() -> int:
    top = kit.sandbox()
    folder = top / ".claude" / "braces"
    ev = lambda prompt: {"hook_event_name": "UserPromptSubmit", "cwd": str(top), "prompt": prompt}  # noqa: E731
    text = lambda prompt: ((reply(ev(prompt)) or {}).get("hookSpecificOutput") or {}).get("additionalContext", "")  # noqa: E731
    bad = ["spoke with no braces folder"] * (reply(ev("fix the bug, it fails")) is not None)
    folder.mkdir(parents=True)
    (folder / "fix-bug.brace").write_text("#BRACE 1\n@when bug error fail broken fix\n@do reproduce once > smallest fix\n"
                                          "@check only the cause?\n@stop when it passes\nnotes: not given\n", encoding="utf-8")
    (folder / "review-change.brace").write_text("@when review diff pr\n@do read the diff\n", encoding="utf-8")
    (folder / "long.brace").write_text("@when zebra quagga\n@do " + "é" * 2000 + "\n", encoding="utf-8")
    (folder / "bad.brace").write_bytes(b"@when bug fix error\n@do \xff\xfe\n")
    (folder / "empty.brace").write_text("no when line\n", encoding="utf-8")
    got = text("Fix the BUG in the parser")
    bad += [f"two @when words did not call it: {got!r}"] * (not got.startswith("[guide.brace fix-bug]"))
    bad += ["@do, @check and @stop were not all given"] * any(k not in got for k in GIVEN)
    bad += ["a line that is no step was given"] * ("notes:" in got or "@when" in got or "#BRACE" in got)
    bad += ["the most words did not win"] * (not text("review the diff of the bug").startswith("[guide.brace review-change]"))
    bad += ["its name in a short prompt did not call it"] * (not text("review changes").startswith("[guide.brace review-change]"))
    bad += ["its name in a long prompt called it"] * bool(text("we may review change requests on some later day"))
    for quiet in ("fix it", "a debugger is a tool", "", "WHere do I paste this????",
                  "consider all the possibilities for githubmaster then execute your favorite",
                  "okay focus a little more on harnessing bracing and enhancing the LLM known as claude, all models"):
        bad += [f"spoke on {quiet!r}"] * bool(text(quiet))
    long = text("a zebra and a quagga")
    bad += [f"over {LIMIT} bytes: {len(long.encode('utf-8'))}"] * (not long or len(long.encode("utf-8")) > LIMIT)
    bad += ["a brace that cannot be read was not passed over"] * (not text("bug fix error").startswith("[guide.brace fix-bug]"))
    bad += ["best() gave a brace for words no brace holds"] * (best(top, "paint the fence")[0] != 0)
    return kit.report("guide.brace", bad)


def main(args: list) -> int:
    if args[:1] == ["--selftest"]:
        return selftest()
    top = kit.root({})
    if args[:1] == ["--list"]:
        for name, when, _ in braces(top):
            print(f"{name}: {' '.join(sorted(when))}")
        return 0
    score, name, text = best(top, " ".join(args))
    if score < NEED:
        print("NO BRACE: think it through, then write one in .claude/braces/ if the task comes back.")
        return 1
    print(f"# {name}.brace (score {score})\n{text.rstrip()}")
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--hook"] or not sys.argv[1:]:
        kit.run(reply)
    else:
        sys.exit(main(sys.argv[1:]))
