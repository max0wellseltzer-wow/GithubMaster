"""Check the evidence lines of the notes beside this file, for 0 tokens.

    python -B quotecheck.py [--mirror <folder made by fetch_docs.py>] [--repo <GithubMaster checkout>]

    Q| <mirror>/cc/hooks.md | <quote>    the quote must occur in that mirror file (whitespace and markdown marks ignored)
    Q| <repo>/README.md | <quote>        the same, in the checkout
    <repo>/path/to/file.py:LINE          the file must exist in the checkout and have that many lines

Without --mirror the mirror quotes are counted, not checked. --repo defaults to the checkout this file is in. A quote
from another repo (/home/user/brain ...) is checked where that file exists and counted "not checked" where it does not.
Prints one line per note and every failure; exits 1 when anything checked was not found.
"""
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent


def squash(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[`*_\\]", "", text)).strip().lower()


def main(argv: list) -> int:
    mirror = pathlib.Path(argv[argv.index("--mirror") + 1]) if "--mirror" in argv else None
    repo = pathlib.Path(argv[argv.index("--repo") + 1]) if "--repo" in argv else next(p for p in HERE.parents if (p / "loadout").is_dir())
    bad, pages = 0, {}
    for note in sorted((HERE / "notes").glob("*.md")):
        text = note.read_text(encoding="utf-8", errors="replace")
        q_ok = q_bad = q_skip = p_ok = p_bad = 0
        for line in text.splitlines():
            hit = re.match(r"\s*(?:[-*>]\s*)?Q\|\s*(.+?)\s*\|\s*(.+?)\s*$", line)
            if not hit:
                continue
            name, quote = hit.group(1).strip("` "), squash(hit.group(2).strip().strip('"“”'))
            if name.startswith("<mirror>/"):
                page = mirror / name[len("<mirror>/"):] if mirror else None
            elif name.startswith("<repo>/"):
                page = repo / name[len("<repo>/"):]
            else:
                page = pathlib.Path(name) if pathlib.Path(name).is_file() else None    # another repo: only where it exists
            if page is None:
                q_skip += 1
                continue
            if name not in pages:
                pages[name] = squash(page.read_text(encoding="utf-8", errors="replace")) if page.is_file() else None
            body = pages[name]
            if body is not None and (quote in body or (len(quote) > 60 and quote[:60] in body and quote[-40:] in body)):
                q_ok += 1
            else:
                q_bad += 1
                print(f"  QUOTE NOT FOUND {note.name}: {name} | {hit.group(2)[:110]}")
        for name, number in set(re.findall(r"<repo>/([\w./ +~-]+?\.[A-Za-z]{1,5}):(\d+)", text)):
            path = repo / name
            if path.is_file() and int(number) <= sum(1 for _ in path.open(encoding="utf-8", errors="replace")) + 1:
                p_ok += 1
            else:
                p_bad += 1
                print(f"  PATH:LINE BAD {note.name}: {name}:{number}")
        bad += q_bad + p_bad
        print(f"{note.name}: quotes {q_ok} ok, {q_bad} bad, {q_skip} not checked; path:line {p_ok} ok, {p_bad} bad")
    print("QUOTECHECK", "FAIL" if bad else "PASS", f"({bad} bad)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
