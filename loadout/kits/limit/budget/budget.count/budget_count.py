"""How many real tokens is this text? Asked of Anthropic's own counter, once a text, and kept.
Installed by budget.count as .claude/hooks/budget_count.py. Standard library only.

    python budget_count.py <file> [<file> ...] [--model <model id>] [--cache <file>]
    python budget_count.py --text "<text>" [--model <model id>]
    python budget_count.py --split <skill-folder | SKILL.md | file | folder of skills>

A count comes from POST https://api.anthropic.com/v1/messages/count_tokens (the text as one user message, so the
number includes the few tokens that frame a message) and from nowhere else. It needs ANTHROPIC_API_KEY and a
network that reaches that host (a machine that reaches the API another way, a login profile or an auth token,
reads "not counted" here). Counts differ by model, so the model is part of what is asked and of what is kept;
it is claude-fable-5-2 unless --model says otherwise.

Each answer is kept in <repo>/scratch/token-counts.jsonl under the SHA-256 of the model and the text, so a text is
counted once however often it is asked about, and a kept count is given with no key and no network. A kept line
that is damaged, or whose count is not a whole number above zero, is passed over and the counter is asked again.
A file is counted as its exact bytes read as UTF-8: CRLF line ends are not turned into LF first.

With no key, or when the counter cannot be reached, a text that was never counted is "not counted": the line says
why, the exit code is 3, and no number is printed. This tool never estimates. A proxy tokenizer read 43% saved where
the real counter read 38% (Max's cowork tests, ticket 18, finding 11): an estimate here would be that mistake again.

--split (no key, no network, no estimate of tokens): the bytes that load at start versus on call. A skill's name and
description lines load at start; the rest of SKILL.md and every other file in its folder load on call. A folder of
skills is split skill by skill (it once read 0 bytes on call); any other file or folder loads all at start.
Carries start-versus-call bytes from spend.myth (folded 2026-12-18); fixes its 0 bytes on call for a folder of skills.
"""

from __future__ import annotations

import re

import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL = "claude-fable-5-2"
URL = "https://api.anthropic.com/v1/messages/count_tokens"
API_VERSION = "2026-10-21"


class NotCounted(Exception):
    pass


def split(target: Path) -> tuple[int, int]:
    """(bytes at start, bytes on call). Skill folders anywhere under `target` (or the SKILL.md itself) are split by
    skill: only the frontmatter's name and description lines load at start. Everything else is at start."""
    target = Path(target)
    if target.is_file() and target.name != "SKILL.md":
        return target.stat().st_size, 0
    skills = [target] if target.is_file() else [p for p in sorted(target.rglob("SKILL.md")) if p.is_file()]
    skills = [p.parent for p in skills]
    start = call = 0
    for folder in skills:
        text = (folder / "SKILL.md").read_bytes()
        head = re.match(rb"---\r?\n(.*?)\r?\n---\r?\n?", text, re.S)
        front = 0
        if head:
            block = text[head.start(1):head.end(1)] + re.match(rb"\r?\n", text[head.end(1):]).group()
            front = sum(len(l) for l in block.splitlines(keepends=True)
                        if re.match(rb"(name|description):", l) or l.startswith((b" ", b"\t")))
        whole = sum(f.stat().st_size for f in folder.rglob("*") if f.is_file())
        start, call = start + front, call + whole - front
    if target.is_dir():
        inside = [f for f in target.rglob("*") if f.is_file() and not any(s in f.parents for s in skills)]
        start += sum(f.stat().st_size for f in inside)
    return start, call


def default_cache() -> Path:
    root = HERE.parents[1] if HERE.parent.name == ".claude" else Path.cwd()
    return root / "scratch" / "token-counts.jsonl"


def ask_counter(text: str, model: str) -> int:
    """The real counter. Raises NotCounted with the reason when it cannot be asked or does not answer with a count."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise NotCounted("no ANTHROPIC_API_KEY in the environment")
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": text}]}).encode("utf-8")
    request = urllib.request.Request(URL, data=body, method="POST", headers={
        "x-api-key": key, "anthropic-version": API_VERSION, "content-type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=60) as reply:
            found = json.loads(reply.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        raise NotCounted(f"the counter answered HTTP {error.code}: {error.read().decode('utf-8', 'replace')[:200]}") from None
    except Exception as error:                # unreachable, cut short, not JSON: whatever it is, there is no count
        raise NotCounted(f"the counter could not be reached or read: {type(error).__name__}: {error}") from None
    if not isinstance(found, dict) or not isinstance(found.get("input_tokens"), int):
        raise NotCounted(f"the counter's answer has no input_tokens: {str(found)[:200]}")
    return found["input_tokens"]


def count(text: str, model: str = MODEL, cache: Path | None = None, ask=None) -> tuple[int, bool]:
    """(tokens, whether the answer was already kept). Raises NotCounted; never returns an estimate."""
    if not text:
        raise NotCounted("the text is empty: the counter takes no empty message")
    cache = Path(cache or default_cache())
    sha = hashlib.sha256(json.dumps([model, text]).encode("utf-8")).hexdigest()
    kept = cache.read_text(encoding="utf-8", errors="replace") if cache.is_file() else ""
    for line in kept.split("\n"):
        if sha in line:
            try:
                tokens = json.loads(line).get("tokens")
            except (ValueError, AttributeError):
                continue                              # a damaged line is no count: ask again
            if isinstance(tokens, int) and not isinstance(tokens, bool) and tokens > 0:
                return tokens, True
    tokens = (ask or ask_counter)(text, model)
    if not isinstance(tokens, int) or isinstance(tokens, bool) or tokens < 1:
        raise NotCounted(f"the counter gave {tokens!r}, which is no count")
    cache.parent.mkdir(parents=True, exist_ok=True)
    with cache.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(("" if not kept or kept.endswith("\n") else "\n") + json.dumps({"sha": sha, "model": model, "tokens": tokens, "chars": len(text)}) + "\n")
    return tokens, False


def main(argv: list) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="how many real tokens is this text?")
    ap.add_argument("file", nargs="*", type=Path)
    ap.add_argument("--text")
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--cache", type=Path, default=None)
    ap.add_argument("--split", type=Path, help="bytes at start versus on call of a skill or folder (no counter asked)")
    a = ap.parse_args(argv)
    if a.split is not None:
        if not a.split.exists():
            print(f"REFUSED: not found: {a.split}")
            return 2
        start, call = split(a.split)
        print(f"at start: {start} bytes\non call: {call} bytes")
        return 0
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    if bool(a.file) == (a.text is not None):
        ap.error("give files, or --text, not both and not neither")
    missing = [str(p) for p in a.file if not p.is_file()]
    if missing:
        print("REFUSED: not a file: " + ", ".join(missing))
        return 2
    code = 0
    for name, source in ([("--text", a.text)] if a.text is not None else [(str(p), p) for p in a.file]):
        try:
            try:
                text = source if isinstance(source, str) else source.read_bytes().decode("utf-8")
            except UnicodeDecodeError:
                raise NotCounted("the file is not UTF-8 text") from None
            tokens, kept = count(text, a.model, a.cache)
            print(f"{tokens}\t{name}\t{a.model}" + ("\t(kept)" if kept else ""))
        except NotCounted as why:
            print(f"not counted\t{name}\t{why}")
            code = 3
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
