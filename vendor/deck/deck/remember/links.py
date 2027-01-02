"""Links between notes (Zettelkasten): [[key]] in a note's text points at another note. `deck get` shows a note's
links and backlinks; a [[key]] in a handoff is a citation and counts as a use of that note."""
import re

LINK = re.compile(r"\[\[([\w.:/-]+)\]\]")


def of(text: str) -> list:
    return list(dict.fromkeys(LINK.findall(text or "")))


def backlinks(s: dict, key: str) -> list:
    return sorted(k for k, v in s["notes"].items() if k != key and key in of(v.get("text", "")))
