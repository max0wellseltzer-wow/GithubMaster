"""skill-loan's engine (brain x skill-maestro x GHM): a skill is borrowed from the big library for one job and goes home after,
unless it earned its place in the listing every session pays for.

    shortlist   the library's best matches for the goal (brain's own finder, skill-library/librarian/find.py), what each
                costs per request, and which are here already. brain is found by loadout/brainpath.py; --set brain=<folder>
                names it and nothing else is tried
    lend        gate: LOAN.json {"name", "why", "instead_of": what would be done without it}: its folder is copied to
                .claude/skills/<name>, typed only (0 bytes on other requests), after its scripts' selftests pass here and every
                file its page names came along; .claude/skill-loans.json holds the loan
    settle      USED.md says what it did, with `helped: yes` and `shown: <command> | says: <text>`: `kept` only when it helped, that
                holds and the skill was really opened for it; else `returned`, and the folder and the loan are gone
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

from workkit import GHM, Bench, Job, broken, done, hollow, main, tail

sys.path.insert(0, str(GHM / "loadout"))
import brainpath  # noqa: E402  the one place brain is looked for

LOANS = ".claude/skill-loans.json"
ASKING = set("borrow lend loan skill skills library brain shelf find use used using give gives back return help helps can could please want need good best nice right "
             "the that this and for with from into here there one some someone was were not out our your have has when then else about which already ready made".split())


def library(job: Job) -> Path:
    named = job.vars.get("brain", "")
    shelf = Path(named) / "skill-library" if named else brainpath.library(job.repo)   # library(): SKILL_LIBRARY as it is, whatever its name
    if shelf is not None and shelf.is_dir():
        return shelf
    broken("no brain clone with a skill-library: --set brain=<folder>")


def described(page: Path) -> tuple[str, str]:
    text = page.read_text(encoding="utf-8", errors="replace")
    head = (re.match(r"---\r?\n(.*?)\r?\n---", text, re.S) or [None, ""])[1]
    found = re.search(r"^description:\s*(.+(?:\r?\n[ \t]+.+)*)", head, re.M)
    return re.sub(r"\s+", " ", found.group(1)).strip("\"' >|-") if found else "", text


def shortlist(job: Job) -> None:
    shelf = library(job)
    finder = (shelf / "librarian" / "find.py").as_posix()               # brain's finder; GithubMaster keeps none of its own
    if not Path(finder).is_file():
        broken(f"brain's skill-library has no librarian/find.py: {shelf}")
    asked = re.sub(r"\S*[/\\]\S*", " ", job.goal).lower()               # a path is where to look, not what for
    said = [w for w in dict.fromkeys(re.findall(r"[^\W_][\w-]{2,}", asked)) if w not in ASKING]
    words = " ".join(said or re.findall(r"[\w-]{3,}", job.goal))[:300]
    code, found, _ = job.sh(f'python -B "{finder}" --ours -n 10 {words}', env={"BRAIN": shelf.parent.as_posix(), "SKILL_LIBRARY": shelf.as_posix()})
    names = [n for n in re.findall(r"^\s*[\d.]+\s+([\w-]+)\s", found, re.M) if (shelf / n / "SKILL.md").is_file()]
    every = [p.parent.name for p in shelf.glob("*/SKILL.md")]
    named = sorted(([n for n in every if w in n.split("-")] for w in said if len(w) > 4), key=len)      # the rarest word says most
    names = list(dict.fromkeys([*[n for some in named if len(some) <= 5 for n in some][:4], *names]))
    if not names:
        done("refused", tail(found), "nothing in the library fits these words: say the job in other words")
    here, rows = {p.parent.name for p in (job.repo / ".claude" / "skills").glob("*/SKILL.md")}, []
    for name in names:
        line, text = described(shelf / name / "SKILL.md")
        rows.append({"name": name, "bytes_listed": len(f"{name}{line}".encode()), "bytes_when_used": len(text.encode()), "here": name in here,
                     "scripts": sorted(p.relative_to(shelf / name).as_posix() for p in (shelf / name).rglob("*.py")), "says": line[:200]})
    job.save("SHELF.json", rows)
    done("done", *[f"{r['name']}{' (here already)' if r['here'] else ''}: {r['says'][:110]} [{r['bytes_when_used']} B when used, scripts: {', '.join(r['scripts']) or 'none'}]" for r in rows], f"{len(rows)} candidates")


def lend(job: Job) -> None:
    loan, shelf = job.load("LOAN.json"), library(job)
    name = str(loan.get("name", ""))
    source, home = shelf / name, job.repo / ".claude" / "skills" / name
    rows = {r["name"]: r for r in job.load("SHELF.json")}
    bad = [f"LOAN.json lacks {k}" for k in ("name", "why", "instead_of") if not loan.get(k)]
    bad += [f"{name} was not on the shortlist"] * (bool(name) and name not in rows)
    left = json.loads((job.repo / LOANS).read_text(encoding="utf-8")).get(name, {}) if (job.repo / LOANS).is_file() else {}
    if left and not left.get("kept") and left.get("run") != job.dir.name:      # a run that stopped half way never took it home
        shutil.rmtree(home, ignore_errors=True)
        rows.get(name, {})["here"] = False
    bad += [f"{name} is here already: use it, there is nothing to borrow"] * bool(rows.get(name, {}).get("here") or home.exists())
    if bad:
        done("refused", *bad)
    _, text = described(source / "SKILL.md")
    lost = [n for n in re.findall(r"`([\w-]+\.py)`", text) if not any(source.rglob(n))]
    bad = [f"its page names {n}, which did not come with it" for n in dict.fromkeys(lost)]
    for script in sorted(source.rglob("*.py")):
        if "--selftest" in script.read_text(encoding="utf-8", errors="replace"):
            code, said, _ = job.sh(f'python -B "{script.as_posix()}" --selftest', timeout=180)
            bad += [f"{script.name} fails its own selftest here: {tail(said, 1)[:160]}"] * bool(code)
    if bad:
        done("refused", *bad)
    shutil.copytree(source, home, ignore=shutil.ignore_patterns("__pycache__", "evals"))
    page = (home / "SKILL.md").read_text(encoding="utf-8")
    if "disable-model-invocation" not in page:
        (home / "SKILL.md").write_text(page.replace("---\n", "---\ndisable-model-invocation: true\n", 1), encoding="utf-8", newline="\n")
    book = job.repo / LOANS
    held = json.loads(book.read_text(encoding="utf-8")) if book.is_file() else {}
    held[name] = {"run": job.dir.name, "why": loan["why"], "bytes_listed": rows[name]["bytes_listed"]}
    job.save("LENT.json", {"name": name, "page": f".claude/skills/{name}/SKILL.md"})
    book.write_text(json.dumps(held, indent=1) + "\n", encoding="utf-8")
    done("done", f"{name} is lent to .claude/skills/{name}, typed only; open its SKILL.md, do the job with it, then write USED.md")


def settle(job: Job) -> None:
    name, text = job.load("LENT.json")["name"], job.text("USED.md")
    shown = re.search(r"^shown:\s*(.+?)\s*\|\s*says:\s*(.+)$", text, re.M)
    helped = (re.search(r"^helped:\s*(\w+)", text, re.M | re.I) or [0, ""])[1].lower()
    why = {"yes": "", "no": "USED.md says it did not help", "": "USED.md does not say `helped: yes`"}.get(helped, f"helped: {helped}, not yes")
    why = why or ("" if shown else "USED.md has no `shown: command | says: text`")
    if shown and not why:
        code, said, _ = job.sh(shown.group(1).strip().strip("`"))
        if hollow(shown.group(1).strip().strip("`"), shown.group(2).strip().strip("`")):
            code, said = 1, "it shows the same in an empty folder: a command that only says words proves nothing"
        why = "" if not code and shown.group(2).strip().strip("`") in said else f"what it says it did does not show: {tail(said, 1)[:140]}"
    steps = {w for w in re.findall(r"`([^`\n]{4,60})`", (job.repo / ".claude" / "skills" / name / "SKILL.md").read_text(encoding="utf-8"))}
    if not why and not any(s in text for s in steps) and name not in text:
        why = "USED.md names nothing from the skill's own page: it was borrowed and not opened"
    book = job.repo / LOANS
    held = json.loads(book.read_text(encoding="utf-8"))
    if not why:
        held[name]["kept"] = True
        book.write_text(json.dumps(held, indent=1) + "\n", encoding="utf-8")
        done("kept", f"{name} did the job and stays, typed only; listing it for every session would cost {held[name]['bytes_listed']} bytes a request, which is the owner's call")
    shutil.rmtree(job.repo / ".claude" / "skills" / name)
    held.pop(name)
    if held:
        book.write_text(json.dumps(held, indent=1) + "\n", encoding="utf-8")
    else:
        book.unlink()
    done("returned", why, f"{name} went home")


def selftest() -> int:
    page = "---\nname: {n}\ndescription: {d}\n---\n# {n}\nRun `{n}.py --count` on the file.\n"
    b = Bench("skill_loan", {"notes.txt": "a\nb\n"}, goal="count the zebra stripes")
    shelf = b.top / "brain" / "skill-library"
    for n, d, code in (("zebra-count", "Count zebra stripes in a picture or a file of stripes.", "print('selftest ok')\n"),
                       ("zebra-broken", "Count zebra stripes, badly.", "import sys\nsys.exit('--selftest' in sys.argv)\n")):
        (shelf / n).mkdir(parents=True)
        (shelf / n / "SKILL.md").write_text(page.format(n=n, d=d), encoding="utf-8")
        (shelf / n / f"{n}.py").write_text("# --selftest\n" + code, encoding="utf-8")
    (shelf / "librarian").mkdir()            # a stand-in for brain's finder: skills by words shared with the query
    (shelf / "librarian" / "find.py").write_text(
        "import os, re, sys\nfrom pathlib import Path\nlib = Path(os.environ['SKILL_LIBRARY'])\n"
        "words = set(w.lower() for w in sys.argv[1:] if not w.startswith('-') and not w.isdigit())\n"
        "for page in sorted(lib.glob('*/SKILL.md')):\n"
        "    hit = len(words & set(re.findall(r'[a-z]+', page.read_text().lower())))\n"
        "    print(f'{hit:5.1f}  {page.parent.name}  {page.as_posix()}  - x') if hit else None\n", encoding="utf-8")
    rows = [{"name": n, "bytes_listed": 60, "here": False} for n in ("zebra-count", "zebra-broken")]
    b.job.goal = "Borrow a skill from the library in ../brain that can count the zebra stripes, and give it back"
    b.expect("the owner's own words, asking and all", shortlist, "done", "zebra-count")
    b.check("the shelf is led by the words that ask", b.job.load("SHELF.json")[0]["name"].startswith("zebra"))
    b.check("a description is not read", described(shelf / "zebra-count" / "SKILL.md")[0].startswith("Count zebra"))
    (shelf / "zebra-deep" / "scripts").mkdir(parents=True)
    (shelf / "zebra-deep" / "SKILL.md").write_text(page.format(n="zebra-deep", d="Count zebra stripes.").replace("`zebra-deep.py --count`", "it"), encoding="utf-8")
    (shelf / "zebra-deep" / "scripts" / "z.py").write_text("# --selftest\nimport sys\nsys.exit('--selftest' in sys.argv)\n", encoding="utf-8")
    b.job.save("SHELF.json", rows + [{"name": "zebra-deep", "bytes_listed": 60, "here": False}])
    b.job.save("LOAN.json", {"name": "zebra-deep", "why": "stripes", "instead_of": "by eye"})
    b.expect("one whose script in scripts/ fails its own test", lend, "refused", "z.py fails its own selftest")
    b.job.save("SHELF.json", rows)
    loan = {"name": "zebra-broken", "why": "stripes", "instead_of": "by eye"}
    b.job.save("LOAN.json", {**loan, "name": "lion"})
    b.expect("one that was not found", lend, "refused", "not on the shortlist")
    b.job.save("LOAN.json", loan)
    b.expect("one whose own test fails here", lend, "refused", "fails its own selftest")
    b.job.save("LOAN.json", {**loan, "name": "zebra-count"})
    b.expect("a sound one", lend, "done", "typed only")
    home = b.repo / ".claude" / "skills" / "zebra-count" / "SKILL.md"
    b.check("the lent copy is listed for every session", "disable-model-invocation: true" in home.read_text())
    b.expect("the same one twice", lend, "refused", "here already")
    b.job.save("USED.md", "It was great.\nhelped: yes\nshown: python -c \"print(2)\" | says: 3\n")
    b.expect("a use that does not show", settle, "returned", "does not show")
    b.check("it did not go home", not home.exists() and not (b.repo / LOANS).exists())
    b.expect("lent again", lend, "done")
    b.job.save("USED.md", "Ran `zebra-count.py --count`. It did not help.\nhelped: no\nshown: python -c \"print(2)\" | says: 2\n")
    b.expect("a use that shows, by one it did not help", settle, "returned", "did not help")
    b.expect("lent a third time", lend, "done")
    b.job.save("USED.md", "Ran `zebra-count.py --count` on notes.txt.\nhelped: yes\nshown: python -c \"print(len(open('notes.txt').readlines()))\" | says: 2\n")
    b.expect("a use that shows", settle, "kept", "owner's call")
    import os
    shelf.rename(b.top / "brain" / "shelf")             # SKILL_LIBRARY names it whatever its folder is called
    before, os.environ["SKILL_LIBRARY"] = os.environ.get("SKILL_LIBRARY"), (b.top / "brain" / "shelf").as_posix()
    try:
        got = library(b.job)
    except SystemExit:                                  # broken(): "no brain clone"
        got = None
    finally:
        os.environ.pop("SKILL_LIBRARY") if before is None else os.environ.update(SKILL_LIBRARY=before)
    b.check("SKILL_LIBRARY is used as it is, whatever its name", got == (b.top / "brain" / "shelf").resolve())
    b.job.vars["brain"] = (b.top / "nowhere").as_posix()
    shutil.rmtree(b.top / "brain")
    b.expect("no library", shortlist, "", "no brain clone")
    return b.end()


if __name__ == "__main__":
    main({"shortlist": shortlist, "lend": lend, "settle": settle}, selftest)
