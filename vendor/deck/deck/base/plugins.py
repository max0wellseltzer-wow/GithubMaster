"""Plug-in commands: one file in deck/commands/ is one `deck` command, and nothing else needs an edit.

Before this, a new command touched four shared files (cli.py or extras.py, the help text, mcp.py, a test), and
those shared files were where merges conflicted. A plug-in is found by its file name, so two sessions adding two
commands never touch the same file. Everything around it is derived from the file:

    deck/commands/NAME.py         NAME with - written as _ (forget_topic.py is `deck forget-topic`)
      docstring, first line       "deck NAME: what it does"      -> deck help, deck help JOB, deck_tool's list
      USAGE = "[--json] ARG"      the arguments                  -> the help line
      JOB = "fix"                 one key of deck/base/jobs.py JOBS   -> deck help JOB, deck_tool's groups
      EXAMPLES = [(["--json"], '"x"')]   argv and text the output holds -> tests/test_plugins.py runs every one
      def run(a, as_json) -> int  the command                    -> deck NAME, and the MCP tool deck_NAME
      TOOL = None (optional)      no generated tool: its tools are written by hand in deck/interfaces/mcp.py

Rules a plug-in keeps (tests/test_plugins.py holds them): its name is no other command's; top-level imports are
cheap (a plug-in is imported for `deck help` and the MCP tool list); at least one example. `deck scaffold command
NAME "WHAT"` writes the file. `deck marginal` measures whether adding things is getting cheaper.
"""
import importlib
import os
import re
import shlex

DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "commands")
NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,30}")  # `deck 86` starts with a digit


def _file(name: str) -> str:
    return os.path.join(DIR, name.replace("-", "_") + ".py")


def has(name: str) -> bool:
    """Is NAME a plug-in? A file check, no import: the dispatcher asks this for every command."""
    return bool(NAME.fullmatch(name or "")) and os.path.isfile(_file(name))


def names() -> list:
    if not os.path.isdir(DIR):
        return []
    return sorted(f[:-3].replace("_", "-") for f in os.listdir(DIR)
                  if f.endswith(".py") and not f.startswith("_") and NAME.fullmatch(f[:-3].replace("_", "-")))


def load(name: str):
    return importlib.import_module("deck.commands." + name.replace("-", "_"))


def run(name: str, a: list, as_json: bool) -> int:
    return int(load(name).run(list(a), as_json) or 0)


def what(mod) -> str:
    """The docstring's first line without its "deck NAME: " head."""
    first = (mod.__doc__ or "").strip().splitlines()[0] if (mod.__doc__ or "").strip() else ""
    return first.split(": ", 1)[1] if first.startswith("deck ") and ": " in first else first


def help_line(name: str, mod=None) -> str:
    """Its help line(s) in the shape of cli.HELP, so jobs.help_for and jobs.search read it like any other."""
    import textwrap
    mod = mod or load(name)
    usage = (name + " " + getattr(mod, "USAGE", "")).strip()
    text = what(mod).rstrip(".")
    if len(usage) > 47:  # a long usage: the words go under it, as in cli.HELP
        return f" {usage}\n" + textwrap.fill(text, 118, initial_indent=" " * 49, subsequent_indent=" " * 49)
    return textwrap.fill(f" {usage:<47} {text}", 118, subsequent_indent=" " * 49)


def help_text(skip=()) -> str:
    """The plug-ins' help lines; skip: names a curated help text (cli.HELP) already lists."""
    rows = [help_line(n) for n in names() if n not in skip]
    return ("\nplug-ins (deck/commands/, one file each)\n" + "\n".join(rows) + "\n") if rows else ""


def by_job() -> dict:
    out: dict = {}
    for n in names():
        out.setdefault(getattr(load(n), "JOB", "more"), []).append(n)
    return out


def tools() -> dict:
    """An MCP tool per plug-in, in the shape of mcp.TOOLS: deck_NAME takes args, the words after `deck NAME`."""
    out = {}
    for n in names():
        mod = load(n)
        if hasattr(mod, "TOOL"):  # its own tool, or None: its tools are written by hand in deck/interfaces/mcp.py
            if mod.TOOL:
                out["deck_" + n.replace("-", "_")] = mod.TOOL
            continue
        out["deck_" + n.replace("-", "_")] = (
            what(mod)[:150],
            {"args": ("string", f"words after `deck {n}`" + (f": {mod.USAGE}" if getattr(mod, "USAGE", "") else ""), False),
             "json": ("boolean", "return JSON", False)},
            (lambda name: lambda d: [name] + _split(d.get("args")) + (["--json"] if d.get("json") else []))(n))
    return out


def split(text: str) -> list:
    """Words as a shell cuts them, but a Windows path keeps its backslashes, in quotes or not: one is an escape only
    before a quote, a space or another backslash. The two that begin \\\\server\\share are its own, and so is the one a
    path ends in: C:\\brain\\ --fast is two words, my\\ file is one."""
    def keep(m) -> str:
        x = m[0]
        if x[0] == '"':
            return re.sub(r'(?<![^\s"])\\\\' + SHARE, r"\\\\\\\\", x)
        before = text[:m.start()] or " "
        word = "" if before[-1].isspace() else before.rsplit(None, 1)[-1]  # this one, up to here
        if len(x) == 2 and (x[1].isspace() and re.search(r"""(?<!\\)\\(?![\\"'])|\b[A-Za-z]:$""", word)
                            or x == "\\\\" and not word and re.match(SHARE, text[m.end():])):
            return x.replace("\\", "\\\\")
        return "\\\\" if x == "\\" else x
    return shlex.split(re.sub(r"""'[^']*'|"(?:\\.|[^"\\])*"|\\[\s"'\\]|\\""", keep, text, flags=re.S))


SHARE = r"(?=[\w.$-]+\\[^\\])"  # what follows the two backslashes of a share: server\share


def _split(text) -> list:
    text = str(text or "")
    try:
        return split(text)
    except ValueError:  # an unclosed quote: words as they are
        return text.split()


def every_command() -> dict:
    """{name: where it lives} for every `deck` command: cli.py's dispatch, the COMMANDS tables, the plug-ins.
    Read from the source for cli.py (no run), so it is cheap enough for a test or a scaffold to ask."""
    import ast
    from deck.base import extras, kernel
    out = {n: "deck/base/extras.py COMMANDS" for n in extras.COMMANDS}
    out.update({n: "deck/base/kernel.py COMMANDS" for n in kernel.COMMANDS if n not in out})
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cli.py"), encoding="utf-8") as f:
        tree = ast.parse(f.read())
    disp = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "dispatch")
    for n in ast.walk(disp):
        if isinstance(n, ast.Compare) and isinstance(n.left, ast.Name) and n.left.id == "cmd":
            for c in n.comparators:
                for e in (c.elts if isinstance(c, ast.Tuple) else [c]):
                    if isinstance(e, ast.Constant) and isinstance(e.value, str):
                        out.setdefault(e.value, "deck/base/cli.py dispatch")
    out.update({n: "deck/commands/" + n.replace("-", "_") + ".py" for n in names()})
    return out
