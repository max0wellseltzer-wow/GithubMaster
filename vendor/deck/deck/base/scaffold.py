"""deck scaffold command NAME "WHAT": a new Deck command is one new file, written by code, not by the model.

It writes deck/commands/NAME.py (a plug-in, see deck/base/plugins.py) with its help, job, one example and a run() whose
body is marked TODO. Nothing else needs an edit: `deck help`, `deck help JOB`, the MCP tool deck_NAME and the test
of every example (tests/test_plugins.py) all come from that file, so two sessions adding two commands touch no
file in common. Refuses a name any command has. --dry prints what it would write; --job sets the job (default more).
Source: idea 7 of the offload doc (output scaffolds); since the plug-in folder, one file instead of five edits.
"""
import os
import re

from deck.base import plugins

JOBS_OK = ("see", "work", "step", "pass", "remember", "run", "sessions", "fix", "brace", "more")


def _cut(text: str, n: int) -> str:
    """At most n characters, cut at a word, so a help line never ends mid-word."""
    return text if len(text) <= n else text[:n + 1].rsplit(" ", 1)[0].rstrip(" ,;:(")


def plan(name: str, help_text: str, job: str = "more") -> str:
    return (f'"""deck {name}: {_cut(help_text, 100)}"""\n'
            "from deck.base import args\n\n"
            'USAGE = ""\n'
            f'JOB = "{job}"\n'
            f'EXAMPLES = [([], "deck {name}")]  # (argv, text the output holds): tests/test_plugins.py runs each\n\n\n'
            "def run(a: list, as_json: bool) -> int:\n"
            f'    print("deck {name}: TODO")  # TODO: the body\n'
            "    return 0\n")


def write(name: str, help_text: str, dry: bool = False, job: str = "more") -> list:
    if not re.fullmatch(r"[a-z][a-z0-9-]{1,30}", name):
        raise ValueError("deck scaffold: NAME is lower case letters, digits and -")
    if job not in JOBS_OK:
        raise ValueError(f"deck scaffold: --job is one of {', '.join(JOBS_OK)}")
    where = plugins.every_command().get(name)
    if where:
        raise ValueError(f"deck scaffold: `deck {name}` exists ({where})")
    path = os.path.join(plugins.DIR, name.replace("-", "_") + ".py")
    if not dry:
        with open(path, "w", encoding="utf-8") as f:
            f.write(plan(name, help_text, job))
    return ["deck/commands/" + os.path.basename(path)]


def main(a: list, as_json: bool = False) -> int:
    from deck.base import args
    a = list(a)
    dry, job = args.boolean(a, "--dry"), args.flag(a, "--job", "more")
    if len(a) < 3 or a[0] != "command":
        print('deck scaffold command NAME "WHAT IT DOES" [--job JOB] [--dry]')
        return 2
    try:
        done = write(a[1], " ".join(a[2:]), dry=dry, job=job)
    except ValueError as e:
        print(e)
        return 2
    print(("would write: " if dry else "wrote: ") + "; ".join(done))
    print("left for you: run()'s body (marked TODO), USAGE and EXAMPLES. Nothing else: help, MCP tool and test follow")
    return 0
