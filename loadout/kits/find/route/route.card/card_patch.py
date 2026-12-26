"""A helper's work that outlives its session: a patch to the fractal cards, checked before it is applied.

    python .claude/hooks/card_patch.py apply <patch.json | -> [--repo R]    check, then merge into .claude/fractal-says.json
    python .claude/hooks/card_patch.py show [--repo R]                      the kept patches, one line a card

A patch is a JSON object `{"<card id>": "<one line about that card>"}`, what a helper returns instead of prose. The
cards themselves are rebuilt from the graph and carry no memory; the one place a person's words enter them is
`.claude/fractal-says.json` (fractal.base's `says`), which survives every rebuild and is shown before the card's own
gist. This script is the only writer a helper gets, and it refuses the whole patch (writes nothing, exit 2, one line a
fault) when any of these holds:
  - the patch is not an object of non-empty strings, or a text is over 200 characters or holds a line break;
  - a card id is not a file git tracks, or a folder (written with a trailing /) that holds one;
  - a text names a path that is not a tracked file or folder. A path is a word with a / in it that ends in a file
    ending or a /, or begins with a folder of this repo (so `and/or` and `client/server` are words), or a bare name with
    a known extension (.py .md .json .toml .txt .sh .yml), which may be tracked in any folder (`__init__.py`).
A symbol or a group card id is refused too: only files and folders have a lasting id. An accepted patch replaces
the kept text for the card ids it names and leaves the rest; the file is written whole, then swapped in.
Why: ticket 19, card 28: the lead should answer the next question about a folder from the patched card, not from a
re-read of what the helper read. Cost every session: nothing at start, no hook. Not measured: whether a lead that
sees the patched card re-reads less (needs a paid pair; see ticket 33).
Carries the claim check before apply from route.twophase (folded 2026-12-18): a text may make claims in the forms
`path:LINE` says "quoted text" or `path` says "quoted text" (path:LINE or the whole file); a claim the file in the work
tree does not bear out refuses the whole patch like any other fault. Reads only the files a claim names.
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

SAYS = ".claude/fractal-says.json"          # the file fractal.base reads; its own name for it
LIMIT = 200                                  # characters a card's patched line may hold
SAYS_CLAIM = re.compile(r'`([^`]+?)(?::(\d+))?`\s+says\s+"([^"]+)"')
NAMED = re.compile(r"[\w.\-]*/[\w./\-]*|[\w\-]+\.(?:py|md|json|toml|txt|sh|yml)\b")


def tracked_paths(repo: Path) -> set:
    done = subprocess.run(["git", "-C", str(repo), "ls-files", "-z"], capture_output=True)
    if done.returncode:
        raise SystemExit(f"card_patch: {repo} is not a git repository; nothing written")
    return set(filter(None, done.stdout.decode("utf-8", "replace").split("\0")))


def is_path(named: str, folders: set) -> bool:
    """A word with a / in it that means a place: it ends in a file ending or a /, or begins with a folder of the repo."""
    return bool(re.search(r"\w/$|\.[A-Za-z]\w{0,5}$", named)) or named.split("/")[0] + "/" in folders


def refusals(patch, tracked: set) -> list:
    """One line a fault; an empty list means the patch may be applied."""
    if not isinstance(patch, dict) or not patch:
        return ["the patch is not a non-empty JSON object of card id to text"]
    folders = {"/".join(p.split("/")[:n]) + "/" for p in tracked for n in range(1, p.count("/") + 1)}
    names, faults = {p.rsplit("/", 1)[-1] for p in tracked}, []
    for card, text in patch.items():
        if not isinstance(text, str) or not text.strip():
            faults.append(f"{card}: the text is not a non-empty string")
            continue
        if len(text) > LIMIT or "\n" in text or "\r" in text:
            faults.append(f"{card}: the text is over {LIMIT} characters or holds a line break")
        if card not in tracked and card not in folders:
            faults.append(f"{card}: not a tracked file or a folder that holds one")
        for named in filter(None, (n.rstrip(".") for n in NAMED.findall(text))):
            if "/" in named and not is_path(named, folders) or "/" not in named and named in names:
                continue
            if named not in tracked and named not in folders and named.rstrip("/") + "/" not in folders:
                faults.append(f"{card}: the text names {named}, which is not tracked")
    return faults


def false_claims(repo: Path, patch) -> list:
    """One line a claim of the form `path[:LINE]` says "text" that the file does not bear out."""
    wrong = []
    for card, text in patch.items() if isinstance(patch, dict) else []:
        for path, at, quote in SAYS_CLAIM.findall(text) if isinstance(text, str) else []:
            target = repo / path
            if not target.is_file():
                wrong.append(f"{card}: the claim on {path} fails, no such file")
                continue
            lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
            if not any(quote in x for x in (lines[int(at) - 1:int(at)] if at else lines)):
                wrong.append(f'{card}: {path}{":" + at if at else ""} does not say "{quote}"')
    return wrong


def apply_patch(repo: Path, patch) -> dict:
    """Merge an accepted patch into the kept file; returns what the file holds now. Raises SystemExit(str) on a refusal."""
    faults = refusals(patch, tracked_paths(repo)) or false_claims(repo, patch)
    if faults:
        raise SystemExit("\n".join(["card_patch: refused, nothing written:", *faults]))
    file = repo / SAYS
    try:
        kept = json.loads(file.read_text(encoding="utf-8")) if file.is_file() else {}
    except ValueError:
        raise SystemExit(f"card_patch: {file} is not JSON; nothing written")
    kept = {**kept, **patch}
    file.parent.mkdir(parents=True, exist_ok=True)
    new = file.with_suffix(".new")
    new.write_text(json.dumps(kept, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    new.replace(file)
    return kept


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("do", choices=["apply", "show"])
    ap.add_argument("patch", nargs="?", default="-")
    ap.add_argument("--repo", type=Path, default=Path("."))
    a = ap.parse_args()
    repo = a.repo.resolve()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if a.do == "show":
        file = repo / SAYS
        kept = json.loads(file.read_text(encoding="utf-8")) if file.is_file() else {}
        print("\n".join(f"{card}\t{text}" for card, text in sorted(kept.items())), end="\n" if kept else "")
        return 0 if kept else 1
    try:
        patch = json.loads(sys.stdin.read() if a.patch == "-" else Path(a.patch).read_text(encoding="utf-8"))
    except (OSError, ValueError) as why:
        raise SystemExit(f"card_patch: the patch could not be read as JSON: {why}")
    kept = apply_patch(repo, patch)
    print(f"{len(patch)} card(s) patched; {len(kept)} kept in {SAYS}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit as stop:
        if not isinstance(stop.code, str):
            raise
        print(stop.code, file=sys.stderr)
        sys.exit(2)
