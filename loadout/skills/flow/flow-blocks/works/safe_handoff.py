"""safe-handoff's engine: a handoff is checked by a machine that knows nothing but what it says.

    gather   GATHERED.json: branch, uncommitted files, commits on no remote, stashes; and what the last session promised
             and never showed (open-steps-sweep) when this PC holds its transcript
    walk     (one that passes is copied to the repo's handoff folder) HANDOFF.md is walked: under ## Done every line is `- what | check: command | says: text` and the command is run in
             a clean copy of what is committed, where it must say so; ## Left lines carry `first: command or place`;
             ## Watch may be `- nothing`. Everything gathered that the next session cannot see is named; no secret; short
"""

from __future__ import annotations

import os
import re
import shutil
import sys
import time
from pathlib import Path

from workkit import GHM, SKILLS, Bench, Job, copy_of, done, git, hollow, main, sh, tail

sys.path[:0] = [str(SKILLS / "staged-secret-scan"), str(SKILLS / "open-steps-sweep"), str(GHM / "loadout" / "kits")]
import staged_scan  # noqa: E402
import sweep  # noqa: E402
from handoff_dirs import HANDOFF_DIRS  # noqa: E402  the one list

LONG = 6000
PLACES = HANDOFF_DIRS      # where a next session looks


def gather(job: Job) -> None:
    repo = job.repo
    rows, dirty = iter(git(repo, "status", "--porcelain", "-uall", "-z").split("\0")), []
    for row in rows:                                   # -z: no quotes round a name with a space, and a rename's old name is a row of its own
        dirty += [row[3:]] * bool(row)
        if row[:1] in "RC" and row:
            next(rows, "")
    only_here = git(repo, "log", "--branches", "HEAD", "--not", "--remotes", "--format=%h %s").splitlines() if git(repo, "remote").strip() else []
    facts = {"branch": git(repo, "branch", "--show-current").strip(), "head": git(repo, "log", "-1", "--format=%h %s").strip(),
             "uncommitted": dirty, "unpushed": only_here, "stashes": git(repo, "stash", "list").splitlines(), "promises": []}
    transcript = sweep.find(repo)
    if transcript:
        facts["promises"] = [str(p.get("text", ""))[:200] for p in sweep.promises(transcript)][-12:]
    job.save("GATHERED.json", facts)
    done("done", f"on {facts['branch']} at {facts['head']}", *[f"uncommitted: {x}" for x in dirty[:20]], *[f"only here: {x}" for x in only_here[:20]],
         *[f"stash: {x}" for x in facts["stashes"]], *[f"promised: {x}" for x in facts["promises"]],
         f"{len(dirty)} uncommitted, {len(only_here)} commits only here, {len(facts['stashes'])} stashes, {len(facts['promises'])} open promises")


def section(text: str, name: str) -> list[str] | None:
    found = re.search(rf"^##\s+{name}\b[^\n]*\n(.*?)(?=^##\s|\Z)", text, re.M | re.S | re.I)
    return [x.strip()[2:] for x in found.group(1).splitlines() if x.strip().startswith("- ")] if found else None


def walk(job: Job) -> None:
    text, facts, bad, held = job.text("HANDOFF.md"), job.load("GATHERED.json"), [], 0
    parts = {name: section(text, name) for name in ("Done", "Left", "Watch")}
    bad += [f"no ## {name} section with `- ` lines" for name, lines in parts.items() if not lines]
    bad += [f"{len(text)} characters: the next session reads this before anything else, {LONG} at most"] * (len(text) > LONG)
    bad += [f"a secret or an email on line {line}: {shown}" for _, line, _, shown in staged_scan.scan_text("HANDOFF.md", text)]
    with copy_of(job.repo, "HEAD") as clean:
        for line in parts["Done"] or []:
            what, _, rest = line.partition("| check:")
            command, _, says = (x.strip().strip("`") for x in rest.partition("| says:"))
            if not command or not says:
                bad.append(f"done, by whose word? `| check: command | says: text` is missing: {what[:90]}")
                continue
            if hollow(command, says):
                bad.append(f"proves nothing: {what.strip()[:80]}: `{command}` says {says!r} in an empty folder too")
                continue
            code, said, _ = sh(command, clean)
            if code or says not in said:
                bad.append(f"does not hold in a clean copy: {what.strip()[:80]}: `{command}` said {tail(said, 1)[:120]!r}")
            held += code == 0 and says in said
    bad += [f"left, but where does it start? `first:` is missing: {x[:90]}" for x in parts["Left"] or [] if "first:" not in x and x.lower() != "nothing"]
    unseen = [*facts["uncommitted"], *[x.split()[0] for x in facts["unpushed"]], *["stash@{%d}" % i for i, _ in enumerate(facts["stashes"])]]
    bad += [f"the next session cannot see this and is not told: {x}" for x in unseen if x not in text and not any(f"{p.as_posix()}/" in text for p in Path(x).parents if p.as_posix() != ".")][:12]
    where = ""
    if not bad:                                        # .flow/ is ignored by git: left there, nobody finds it tomorrow
        folder = job.repo / (os.environ.get("GHM_HANDOFF_DIR") or next((p for p in PLACES if (job.repo / p).is_dir()), "handoffs"))
        folder.mkdir(parents=True, exist_ok=True)
        note = folder / f"{time.strftime('%Y-%m-%d_%H%M')}_walked_handoff.md"
        note.write_text(text, encoding="utf-8", newline="\n")
        where = f"; it is at {note.relative_to(job.repo).as_posix() if note.is_relative_to(job.repo) else note}: end the reply with its text in one fenced block, to paste into the next session; it needs no commit"
    done("fail" if bad else "pass", *bad, f"{held} of {len(parts['Done'] or [])} done lines hold in a clean copy; {len(bad)} faults{where}")


def selftest() -> int:
    os.environ.pop("GHM_HANDOFF_DIR", None)
    b = Bench("safe_handoff", {"app.py": "print('ready')\n"})
    b.write({"new.py": "print('only here')\n"})
    b.expect("a repo with a file nobody committed", gather, "done", "1 uncommitted")
    b.job.save("HANDOFF.md", "## Done\n- The app starts\n\n## Left\n- the docs\n\n## Watch\n- nothing\n")
    said = b.expect("claims with no check", walk, "fail", "by whose word")
    b.check("a Left line with no start got by, or the unseen file did", "where does it start" in said and "not told: new.py" in said)
    good = ("## Done\n- The app starts | check: python app.py | says: ready\n{more}\n## Left\n- the docs | first: open app.py\n\n"
            "## Watch\n- `new.py` is not committed\n")
    b.job.save("HANDOFF.md", good.format(more="- The new file works | check: python new.py | says: only here\n"))
    b.expect("a claim that only holds on this PC", walk, "fail", "clean copy: The new file")
    b.job.save("HANDOFF.md", good.format(more="- key " + "ghp_" + "a1B2" * 9 + " | check: python app.py | says: ready\n"))
    b.expect("a secret in the note", walk, "fail", "a secret")
    b.job.save("HANDOFF.md", good.format(more=""))
    b.check("a note that did not pass was put where the next session reads it", not (b.repo / "handoffs").exists())
    b.expect("a handoff that holds", walk, "pass", "1 of 1")
    b.check("a note that passed was left where git and the next session do not look", len(list((b.repo / "handoffs").glob("*_handoff.md"))) == 1)
    shutil.rmtree(b.repo / "handoffs")
    b.job.save("HANDOFF.md", good.format(more="- All green | check: echo all green | says: all green\n"))
    b.expect("a check that only says its words", walk, "fail", "proves nothing")
    b.write({f"many files/{n}.txt": "x\n" for n in range(40)})
    b.job.sh("git remote add origin nowhere && git checkout -q --detach")
    b.write({"app.py": "print('ready', 2)\n"})
    b.job.sh("git -c user.name=a -c user.email=a@example.com commit -qam 'on no branch'")
    b.expect("a folder of new files, and a commit on no branch", gather, "done", "only here:")
    head = git(b.repo, "rev-parse", "--short", "HEAD").strip()
    b.job.save("HANDOFF.md", good.format(more="").replace("- `new.py`", f"- `many files/` is not committed, nor is\n- `new.py`; {head} and {git(b.repo, 'rev-parse', '--short', 'HEAD~1').strip()} are on no remote and"))
    b.expect("a folder named once stands for its files", walk, "pass")
    return b.end()


if __name__ == "__main__":
    main({"gather": gather, "walk": walk}, selftest)
