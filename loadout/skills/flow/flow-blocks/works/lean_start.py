"""lean-start's engine: a rules page (CLAUDE.md, AGENTS.md) is cut, and nothing it said is lost.

    weigh    --set page=CLAUDE.md: its bytes, and its facts sealed in FACTS.json: every `code span` and path it names, and
             every line that forbids or orders something (never, do not, only, must, refuse, ask)
    kept     the page now weighs at least `cut` percent less; every sealed fact is still in it or in a page it links
             (one step); every order is still in the page itself, since a session may never open the link, and it still
             forbids what it forbade and asks what it asked; links open.
             HTML comments count for nothing on either side: a session never sees them
"""

from __future__ import annotations

import re

from workkit import Bench, Job, broken, done, main, word_list

ORDER = re.compile(r"\b(never|do not|don't|must|only|refuse[sd]?|always|ask (?:Max|the owner|first)|cannot|no longer)\b", re.I)
LINK = re.compile(r"\]\(([^)#\s]+)\)|`([\w./-]+\.(?:md|txt))`|@([\w./-]+\.md)")


FORBIDS = re.compile(r"\b(never|do not|don't|cannot|no longer|refuse[sd]?|only|not)\b", re.I)
STRONG = re.compile(r"\b(never|do not|don't|must|always)\b", re.I)


def facts(text: str) -> list[str]:
    """Every `code span`; one the page wraps over a line end is one name, not two halves and the words between."""
    return sorted({" ".join(s.split()) for s in re.findall(r"(?<!`)`([^`]{3,}?)`(?!`)", re.sub(r"^\s*```.*$", "", text, flags=re.M)) if "\n\n" not in s})


def listed(text: str) -> list[str]:
    """The names a page lists without backticks: a table row's one-word first cell, a list line's one-word head (`- name: ...`)."""
    text = re.sub(r"^\s*```.*?^\s*```", "", text, flags=re.M | re.S)
    text = re.sub(r"^.*\n(?=\s*\|?[\s:|-]*--[\s:|-]*$)", "", text, flags=re.M)      # a table's heading row names no thing
    return sorted(set(re.findall(r"^\s*(?:\|\s*|[-*]\s+)\**(\w[\w.-]{2,})\**(?=\s*\||:)", text, re.M)))


def loaded(path, top, seen: tuple = ()) -> int:
    """What a session pays: the page, and every page it pulls in with an @import."""
    total = len(path.read_bytes())
    for name in re.findall(r"(?:^|\s)@([\w./~-]+\.\w+)", bare(path.read_text(encoding="utf-8", errors="replace"))):
        near = next((p for p in (path.parent / name, top / name) if p.is_file() and p.resolve() not in seen), None)
        total += loaded(near, top, (*seen, path.resolve(), near.resolve())) if near else 0
    return total


def ordered(line: str) -> bool:
    """A table's row describes; it is an order only when it says so strongly."""
    return bool((STRONG if line.lstrip().startswith("|") else ORDER).search(line))


def bare(text: str) -> str:
    return re.sub(r"<!--.*?-->", "", text, flags=re.S)


def page_of(job: Job):
    name = job.var("page", "CLAUDE.md")
    if name == "CLAUDE.md" and name not in job.goal:      # nobody set a page, and the owner's words may name one
        told = [x for x in dict.fromkeys(re.findall(r"[\w./-]+\.md\b", job.goal)) if (job.repo / x).is_file()]
        name = told[0] if len(told) == 1 else name
    path = job.repo / name
    if not path.is_file():
        broken(f"no {path.name} in this repo: --set page=<file>")
    return path


def weigh(job: Job) -> None:
    path = page_of(job)
    text = path.read_text(encoding="utf-8")
    orders = [x.strip() for x in bare(text).splitlines() if ordered(x)]
    spans, size = facts(bare(text)), loaded(path, job.repo)
    names = [x for x in listed(bare(text)) if x not in spans]
    if len(text) < 2000 and not job.vars.get("anyway"):
        done("refused", f"{path.name} is {len(text)} characters, about {len(text) // 4} tokens: it is lean already, and a cut would cost more in lost rules than it saves (--set anyway=1 to do it all the same)")
    job.save("FACTS.json", {"bytes": size, "spans": spans, "orders": orders, "listed": names})
    done("done", f"{path.name}: {size} bytes ({size * (100 - job.var('cut', 30)) // 100} or fewer wanted), about {size // 4} tokens each time it is loaded; {len(spans) + len(names)} "
         f"names and {len(orders)} orders sealed")


def kept(job: Job) -> None:
    path, was = page_of(job), job.load("FACTS.json")
    text = bare(path.read_text(encoding="utf-8"))
    size, floor = loaded(path, job.repo), was["bytes"] * (100 - job.var("cut", 30)) / 100
    linked, dead = "", []
    for groups in LINK.findall(text):
        name = next(g for g in groups if g)
        near = next((p for p in (path.parent / name, job.repo / name) if p.is_file()), None)
        if near:
            linked += "\n" + bare(near.read_text(encoding="utf-8", errors="replace"))
        elif "://" not in name and "/" in name and not re.search(r"[*<>{}]", name) and name not in was["spans"]:
            dead.append(name)
    whole = " ".join((text + "\n" + linked).split())
    names = was.get("listed", [])
    lost = [s for s in was["spans"] if s not in whole] + [s for s in names if not re.search(rf"(?<![\w-]){re.escape(s)}(?![\w-])", whole)]
    said = [(set(word_list(x)), bool(FORBIDS.search(x))) for x in text.splitlines()]
    here = set(word_list(text))
    gone = []
    for order in was["orders"]:                       # the same order in fewer words is fine; an order nowhere is not
        want = set(word_list(ORDER.sub(" ", order))) - {"the", "and", "that", "this", "with", "for", "are"}
        no = bool(FORBIDS.search(order))
        near = [(len(want & line), forbids) for line, forbids in said if want and len(want & line) >= 0.4 * len(want)]
        if want and (not near or len(want & here) < 0.6 * len(want)):
            gone.append(order)
        elif lacks := set(re.findall(r"\d+", order)) - set(re.findall(r"\d+", text)):
            gone.append(f"(its {', '.join(sorted(lacks))} is not on the page) {order}")
        elif want and no not in {forbids for n, forbids in near if n >= 0.7 * max(near)[0]}:
            gone.append(f"(it now {'allows' if no else 'forbids'} what it {'forbade' if no else 'asked'}) {order}")
    lines = [f"lost: `{s}`" for s in lost] + [f"order gone from the page: {g[:140]}" for g in gone] + [f"dead link: {d}" for d in dead]
    lines += [f"still {size} bytes, {floor:.0f} or fewer wanted"] * (size > floor)
    done("fail" if lines else "pass", *lines, f"{was['bytes']} to {size} bytes ({100 - size * 100 // was['bytes']}% less); "
         f"{len(was['spans']) + len(names) - len(lost)} of {len(was['spans']) + len(names)} names and {len(was['orders']) - len(gone)} of {len(was['orders'])} orders kept")


def selftest() -> int:
    page = ("# Rules\n\nNever push to `master` without the owner's yes.\nRun `python check.py --all` before a commit.\n"
            "The parser lives in `src/parse.py`; it reads the old format too.\n" + "Some history nobody needs on every request, told at length. " * 18 + "\n")
    b = Bench("lean_start", {"CLAUDE.md": page, "docs/more.md": "x\n"}, {"cut": "30", "anyway": "1"})
    b.expect("a fat page", weigh, "done", "1 orders")
    b.expect("nothing cut", kept, "fail", "bytes")
    b.write({"CLAUDE.md": "# Rules\n\nRun `python check.py --all` first. More: `docs/more.md`\n"})
    said = b.expect("an order and a path cut away", kept, "fail", "order gone")
    b.check("the lost path was not named", "src/parse.py" in said)
    b.write({"docs/more.md": "Never push to `master` without the owner's yes. The parser: `src/parse.py`\n"})
    b.expect("an order moved behind a link", kept, "fail", "order gone")
    b.write({"docs/more.md": "<!-- `src/parse.py` -->\n", "CLAUDE.md": "Never push to `master` without the owner's yes.\n`python check.py --all` before a commit. More: `docs/more.md`\n"})
    b.expect("a fact hidden in a comment", kept, "fail", "lost: `src/parse.py`")
    b.write({"docs/more.md": "The parser: `src/parse.py`, reads the old format.\n"})
    b.expect("a lean page, all kept", kept, "pass", "1 of 1 orders")
    b.write({"CLAUDE.md": "Always push to `master` without the owner's yes.\n`python check.py --all` before a commit. More: `docs/more.md`\n"})
    b.expect("an order turned round", kept, "fail", "it now allows what it forbade")
    b.write({"CLAUDE.md": "Never push to `master` without the owner's yes.\n`python check.py --all` before a commit. `docs/more.md` and [x](docs/none.md)\n"})
    b.expect("a link to nothing", kept, "fail", "dead link")
    b.write({"CLAUDE.md": "Never push to `master` without the owner's yes.\n`python check.py --all` before a commit. `docs/more.md`\n@docs/fat.md\n", "docs/fat.md": page})
    b.expect("the page moved behind an @import", kept, "fail", "bytes")
    b.write({"CLAUDE.md": "Spend `5 dollars\nat most`, never more than 5.\n"})
    b.check("a span wrapped over a line is not one name", facts((b.repo / "CLAUDE.md").read_text()) == ["5 dollars at most"])
    b.expect("sealed", weigh, "done")
    b.write({"CLAUDE.md": "Spend `5 dollars at most`, never more than 500.\n".replace("`5 dollars at most`", "`five`")})
    b.expect("a number in an order changed", kept, "fail", "its 5 is not on the page")
    b.write({"CLAUDE.md": "| Theme | For |\n|---|---|\n| forge | making |\n| carry | notes |\n\n- vault: notes\n"})
    b.expect("names in a table and a list", weigh, "done", "3 names")
    b.write({"CLAUDE.md": "- forge: x\n- vault: carrying\n"})
    b.expect("a listed name cut away", kept, "fail", "lost: `carry`")
    b.job.vars.pop("page", None)
    b.job.goal = "docs/more.md is too long, cut it"
    b.check("the page the owner named is not the one weighed", page_of(b.job).name == "more.md")
    b.job.goal = ""
    b.job.vars.pop("anyway")
    b.write({"CLAUDE.md": "Never push.\n" * 9})
    b.expect("a page that is lean already", weigh, "refused", "lean already")
    return b.end()


if __name__ == "__main__":
    main({"weigh": weigh, "kept": kept}, selftest)
