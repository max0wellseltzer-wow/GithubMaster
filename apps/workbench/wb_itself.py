"""The workbench aimed at itself: the bugs planted in its own code that its own tests let through, for its own front page.

missed.json beside this file is that list, one bug to a line. `workbench.py itself` digs in the workbench and writes it, so whoever
opens the page sees it without digging first. A bug whose line has changed since is left out: it says nothing about the new code.
"""
from __future__ import annotations

import hashlib
import json
import time

from wb_core import GHM, HERE, Repo, load, plain_text

OWN = HERE.relative_to(GHM).as_posix()
RECORD = HERE / "missed.json"
KINDS = ("failing", "flaky", "blind")


def mark(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()[:12]


def is_own(path: str) -> bool:
    return path.startswith(OWN + "/")


def sums(dug: dict) -> dict:
    rows = [d for p, d in dug.items() if is_own(p)]
    return {"tried": sum(d["tried"] for d in rows), "caught": sum(d["caught"] for d in rows), "of": sum(d["of"] for d in rows),
            "when": max((d["when"] for d in rows), default=0)}


def write(book) -> dict:
    """What the dig knows of the workbench, saved where the page finds it. What a person set aside stays set aside."""
    found = sorted((f for f in book.found.values() if is_own(f["path"]) and f["kind"] in KINDS), key=lambda f: (f["path"], f["line"], f["id"]))
    slim = [{k: v for k, v in f.items() if k not in ("do", "output")} for f in found]
    dug = {p: d for p, d in sorted(book.dug.items()) if is_own(p)}
    said = {f["id"]: book.said[f["id"]] for f in found if f["id"] in book.said}
    rows = ",\n".join(json.dumps(f, ensure_ascii=False) for f in slim)
    text = f'{{"dug": {json.dumps(dug)},\n"said": {json.dumps(said)},\n"found": [\n{rows}\n]}}\n'
    RECORD.write_text(text, encoding="utf-8", newline="\n")
    return {"found": len(slim) - len(said), **sums(dug)}


def record() -> dict:
    got = load(RECORD, {})
    return {"dug": got.get("dug", {}), "said": got.get("said", {}), "found": got.get("found", [])}


def take_in(book, repo: Repo) -> None:
    """GHM's own repo was opened: what the record says of a part joins the notebook, unless the part has changed or was dug here."""
    got, new = record(), False
    for path, dug in got["dug"].items():
        try:
            same = mark(plain_text(repo.draft / path)[0]) == dug["mark"]
        except (OSError, UnicodeDecodeError):
            same = False
        if not same or path in book.dug:
            continue
        new = True
        book.dug[path] = dug
        for f in got["found"]:
            if f["path"] == path:
                book.found.setdefault(f["id"], {"do": "", **f})
                if f["id"] in got["said"]:
                    book.said.setdefault(f["id"], got["said"][f["id"]])
    if new:
        book.save()


def still_there(f: dict) -> bool:
    try:
        return f["kind"] != "blind" or f["code"] in {row.strip()[:300] for row in plain_text(GHM / f["path"])[0].split("\n")}
    except (OSError, UnicodeDecodeError):
        return False


def told(book, parts: dict) -> dict:
    """For the front page: what got past the workbench's own tests. `here`: its repo is the one open, so each can be worked on."""
    here = any(is_own(p) for p in parts) and any(is_own(p) for p in book.dug)
    if here:
        rows = [f for f in book.rows(parts) if is_own(f["path"]) and f["kind"] in KINDS and not f["said"]]
        dug = book.dug
    else:
        got = record()
        dug = got["dug"]
        rows = [{**f, "label": "", "said": "", "part": f["path"].rsplit("/", 1)[-1]} for f in got["found"] if f["id"] not in got["said"] and still_there(f)]
    return {**sums(dug), "rows": rows, "here": here, "own": OWN, "home": str(GHM), "days": round((time.time() - sums(dug)["when"]) / 86400) if dug else None}
