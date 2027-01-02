"""scaffold: brain's ready-made steps for a kind of task (its .brace files) reach sessions in every repo.
What it removes: the turns a session spends working out steps that brain already wrote down for that kind of task
(fix a bug, hand off, review, ...). brain injects them only in its own folder (fractal-memory/hooks/prompt_brace.py);
this brace does the same everywhere else, with brain's own matcher (fz.pick_brace: two @when words, or the brace's
name in a short prompt), so a weak match injects nothing.
At most CAP bytes, once per brace per session. Skipped inside the brain repo (its own hook already runs there) and
when brain is not on this machine. A brace whose @do lines run a script this repo does not have (search-notes names
fractal-memory/mem.py, handoff names brain/handoff.py and fz.py) is skipped too: in another repo its first step is a
call that fails, a turn spent for nothing.
Escape: start the prompt with "?". Source: brain/fractal-memory/fz.py (pick_brace), deck/remember/packs.py.
"""
import os
import re

from . import common

SCRIPT = re.compile(r"(?<![\w./-])((?:[\w.-]+/)*[\w.-]+\.py)\b")


def missing_script(txt: str, root: str) -> str:
    """The first script an @do line runs that this repo lacks ('' when every one is here, or none is named).
    A path with a folder must exist under root; a bare name (fz.py) must be some tracked file's name."""
    for line in txt.splitlines():
        if not line.startswith("@do"):
            continue
        for name in SCRIPT.findall(line):
            if "/" in name:
                if not os.path.isfile(os.path.join(root, *name.split("/"))):
                    return name
            elif not os.path.isfile(os.path.join(root, name)) and not common.git(root, "ls-files", "--", "*/" + name).strip():
                return name
    return ""

NAME = "scaffold"
ABOUT = "brain's ready steps for a kind of task (.brace files) are added to the prompt in every repo"
CAP = 900


def prompt(ev):
    p = ev.prompt.strip()
    if not p or p.startswith("?"):
        return None
    from deck.remember import packs
    from deck.run import runner
    brain = os.path.realpath(runner.repo_dir("brain"))
    if os.path.realpath(common.root(ev.cwd) or ev.cwd or ".") == brain:
        return None
    try:
        pick = getattr(packs.fz(), "pick_brace", None)
    except RuntimeError:
        return None  # expected: brain is not on this machine
    if pick is None:
        return None  # expected: this brain checkout predates pick_brace (git pull in brain brings it)
    got = pick(p)
    if not got:
        return None
    _, f, txt = got
    if missing_script(txt, common.root(ev.cwd) or ev.cwd or "."):
        return None
    seen = common.sess_load(ev.sid, NAME)
    if seen.get(f):
        return None
    seen[f] = 1
    common.sess_save(ev.sid, NAME, seen)
    return {"context": f"brain brace {f} (ready steps for this kind of task; follow them, skip what does not fit):\n"
                       + txt.strip()[:CAP]}


def cli(args: list) -> int:
    from deck.remember import packs
    try:
        pick = getattr(packs.fz(), "pick_brace", None)
    except RuntimeError as e:
        print(f"scaffold: {e}")
        return 1
    if pick is None:
        print("scaffold: this brain checkout has no fz.pick_brace; pull brain (deck run brain-update)")
        return 1
    got = pick(" ".join(args)) if args else None
    print(f"{got[1]} (score {got[0]})\n{got[2][:CAP]}" if got else "scaffold: no brace matches (deck lace scaffold TASK WORDS)")
    return 0
