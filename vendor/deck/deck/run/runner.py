"""Strings: named lists of commands run in one push.

A string is one TOML file in deck/strings/ (shared through the repo) or DECK_HOME/strings/ (this machine only):

    about = "Pull brain and run its tests"
    where = "desktop"          # any | desktop | cloud: where it may run; elsewhere it is queued instead
    locks = ["brain-repo"]     # two runs holding the same lock never overlap
    confirm = false            # true: only Max's button (or Max at a terminal) may run it; a Claude session queues it
    roe = { branch = ["claude/*"] }  # rules of engagement: a confirm string a session may run when every arg matches
    canary = "desktop"         # a changed string runs only on this machine until it has passed once
    sterile = true             # no recall or card delta while it runs (default: names with push/release/deploy)
    shell = "auto"             # auto | powershell | bash | cmd
    cwd = "{brain}"            # {python}, {deck}, {brain}, {forge}, {home}, {deck_home}, config vars and NAME=VALUE args are filled in
    timeout = 600              # seconds per step
    keep_going = false         # true: a failed step does not stop the rest
    steps = ["git pull --ff-only", "python -m unittest -q"]

Output goes to DECK_HOME/runs/<id>.log; the screen gets one line per step, and the tail only when a step fails.
"""
import contextlib
import functools
import json
import os
import pathlib
import posixpath
import re
import secrets
import shutil
import stat
import subprocess
import sys
import threading
import time

from deck import own
from deck.base import core, people, store
from deck.run import lang

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(PKG)  # the deck folder (repo root)


def repo_dir(name: str) -> str:
    """Where a sibling repo (brain, forge) lives: config vars, then DECK_<NAME>, then next to deck, ~/NAME, C:/NAME."""
    v = store.config().get("vars", {}).get(name) or os.environ.get(f"DECK_{name.upper()}")
    if v:
        return os.path.expanduser(v)
    for cand in (os.path.join(os.path.dirname(ROOT), name), os.path.join(os.path.expanduser("~"), name),
                 *([f"C:/{name}"] if os.name == "nt" else [])):  # elsewhere C: is a folder of whatever repo one stands in
        if os.path.isdir(cand):
            return cand
    return os.path.join(os.path.dirname(ROOT), name)
# What the owner may not write without confirm = true, wherever it stands in the line. The rest is read by _acts.
DANGER = [r"\brm\s+-[a-z]*r[a-z]*f?\s+(/|~|\*)", r"git\s+push\s+.*(--force|-f\b)", r"git\s+reset\s+--hard",
          r"\bformat\s+[a-z]:", r"Remove-Item\s+.*-Recurse", r"\bdel\s+/s", r"\brd\s+/s", r"\bshutdown\b",
          r"git\s+clean\s+-[a-z]*f", r"\bmkfs\b", r"DROP\s+TABLE"]
SOFT = ("rm -r", "rm outside", "push -d", "push +")  # the owner may write these; an argument may not bring them
QUOTES = {"sh": r"""'[^']*'|"(?:\\.|[^"\\])*"|\\.""", "cmd": r'''"(?:\\"|[^"])*"|\^.''',
          "powershell": r"""'[^']*'|"(?:`.|[^"`])*"|`."""}
# What only stands in front of a command: its options that take a value, and how many words of its own come first.
FRONT = {"sudo": ("CDghpRrTtUu", 0), "env": ("Cu", 0), "nice": ("n", 0), "time": ("fo", 0), "exec": ("a", 0), "timeout": ("ks", 1),
         "xargs": ("adEILnPs", 0), "ssh": ("BbcDEeFIiJLlmOopQRSWw", 1), "wsl": ("du", 0),
         **dict.fromkeys(("nohup", "call", "eval", "command", "then", "do", "else", "while", "until", "!", "{"), ("", 0))}
INNER = [(r"(ba|z|da)?sh|su", r"-\w*c", "sh"), (r"cmd", r"/[ck]", "cmd"), (r"powershell|pwsh", r"-c(ommand)?", "powershell")]
RUNS_A_FILE = re.compile(r"(python|py|node|deno|bun|ruby|perl|php|java|rscript|(ba|z|da)?sh|powershell|pwsh)[\d.]*w?")


def here() -> str:
    return "cloud" if os.environ.get("CLAUDE_CODE_REMOTE") == "true" else "desktop"


def project_thread() -> bool:
    """A thread of a Claude Code project (claude.ai/code Projects). Seen in one (2026-12-07), not documented:
    CLAUDE_CODE_PROJECTS_SESSION=1 and CLAUDE_CODE_ENTRYPOINT=remote_projects."""
    return (os.environ.get("CLAUDE_CODE_PROJECTS_SESSION") == "1"
            or os.environ.get("CLAUDE_CODE_ENTRYPOINT") == "remote_projects")


def plugin_synced(name: str = "deck") -> bool:
    """The plugin came from Max's claude.ai account (claude.ai/customize/plugins): Claude Code downloads such a plugin
    to ~/.claude/plugins/synced/<account>/<name> (layout seen in a cloud thread, 2026-12-07)."""
    home = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    base = os.path.join(home, "plugins", "synced")
    try:
        return any(os.path.isdir(os.path.join(base, d, name)) for d in os.listdir(base))
    except OSError:
        return False


PLUGIN_ROUTE = ("claude.ai/customize/plugins > Add > Add marketplace: max0wellseltzer-wow/deck, then add deck "
                "(code.claude.com/docs/en/plugins/install, Cloud session tab)")


def skill_hooks() -> bool:
    """The deck skill in ~/.claude/skills carries Deck's hooks (deck install in a cloud container)."""
    home = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    try:
        with open(os.path.join(home, "skills", "deck", "SKILL.md"), encoding="utf-8") as f:
            return "DECK_SKILLHOOK=1" in f.read(20000)
    except OSError:
        return False


def hooks_note(sid: str = "") -> str:
    """One line for the brief when Deck's hooks do not reach this session yet ('' when they do or may)."""
    if not project_thread() or plugin_synced():
        return ""
    if sid and os.path.exists(store.path("skillhooks_" + "".join(c for c in sid if c.isalnum() or c in "-_"))):
        return ""  # the deck skill's hooks ran in this session (deck/hookrun.py)
    if skill_hooks():
        return ("HOOKS: not running yet in this Projects thread. Invoke the deck skill once (Skill tool, skill deck): "
                "its hooks then run until /clear. Until then: deck log when something is decided, deck handoff "
                "before your last reply.")
    return ("HOOKS: none reach this session (a Projects cloud thread runs no settings-file hooks), so Deck acts only "
            "when called: deck log when something is decided or found, deck handoff before your last reply. "
            "For the hooks here: " + PLUGIN_ROUTE + " (not yet tried in a thread), or re-run deck install --everywhere "
            "in the environment's setup script so the deck skill carries them.")


FROM = threading.local()  # FROM.session is True while the live link answers a Claude session's HTTP hook


def is_agent() -> bool:
    if getattr(FROM, "session", False):
        return True
    return os.environ.get("CLAUDECODE") == "1" and os.environ.get("DECK_HUMAN") != "1"


def string_dirs() -> list:
    return store.kind_dirs("strings")


def all_strings() -> dict:
    import tomllib  # only callers that read strings pay for the parser
    out = {}
    for d in string_dirs():
        for f in sorted(os.listdir(d)):
            if f.endswith(".toml"):
                try:
                    with open(os.path.join(d, f), "rb") as fh:
                        spec = tomllib.load(fh)
                    if not isinstance(spec.get("steps", []), list):
                        raise ValueError(f"steps = {spec['steps']!r:.40} is no list")
                except (OSError, ValueError) as e:  # ValueError: not TOML, or not UTF-8 (a file PowerShell's > wrote)
                    spec = {"about": f"BROKEN: {e}", "steps": [], "broken": str(e)}
                spec["file"] = os.path.join(d, f)
                out[f[:-5]] = spec
    return out


def owned(args: dict, agent: bool = False, spec: dict | None = None) -> list:
    """The caller's NAMES that Deck or the owner already gives a value. {python}, {deck}, {home} and {deck_home} say
    which program runs and where: nobody passes those with a run. {brain}, {forge} and the config vars that say so in
    this string (spec; any of them, when it is not known) are the owner's: the user may pass another value for one run,
    a session may not (agent: one asked, whoever runs it now). Any other config var is a default an argument replaces."""
    fixed = {"python", "deck", "home", "deck_home"}
    if agent or is_agent():
        fixed |= {"brain", "forge"}
        fixed |= {k for k in store.config().get("vars") or {} if k in args and (not spec or _steers(k, spec))}
    return [k for k in args if k in fixed]


def _steers(k: str, spec: dict) -> bool:
    """{k} says which program or script a step runs, or in which folder."""
    here_ = "{%s}" % k
    if here_ in str(spec.get("cwd")):
        return True
    for s in spec.get("steps") or []:
        if isinstance(s, dict) and any(here_ in str(v) for f, v in s.items() if f != "args"):
            return True
        filled = re.sub(r"\{(?!%s\})\w+\}" % k, lambda m: fill(m[0], {}), str(s))
        for w in _commands(filled, _reader(spec)) if isinstance(s, str) else []:
            name, n = _name(w[0]), 0
            if RUNS_A_FILE.fullmatch(name):  # its options and the first word that is none: the script, or -m's module
                n = next((i for i, x in enumerate(w[1:], 1) if x[:1] != "-"), len(w))
            elif name in ("cd", "chdir", "pushd", "set-location"):
                n = len(w)
            if any(here_ in x for x in w[:n + 1]) or any(here_ in x for c, x in zip(w, w[1:]) if c == "-C"):
                return True
    return False


def fill(text: str, args: dict) -> str:
    vals = {"python": sys.executable, "deck": ROOT, "brain": repo_dir("brain"),
            "forge": repo_dir("forge"), "home": os.path.expanduser("~"), "deck_home": store.home()}
    vals.update(store.config().get("vars", {}))
    vals.update(args)
    return re.sub(r"\{(\w+)\}", lambda m: str(vals.get(m.group(1), m.group(0))), text)


def line(step: str, args: dict, shell: str = "auto") -> str:
    """The step filled in, as its shell gets it. In an argument that stands outside quotes a # that begins a word is
    escaped: it would start a comment, and what the owner wrote after it (a --dry-run) would be dropped."""
    if shell == "cmd" or shell == "auto" and os.name == "nt":  # cmd.exe knows no such comment
        return fill(step, args)
    out = ""
    for part in re.findall(r"""'[^']*'|"(?:\\.|[^"\\])*"|\{\w+\}|\\.|.""", step, re.S):
        v, last = fill(part, args), out[-1:] or " "
        if part[0] == "{" and part[1:-1] in args:
            v = re.sub(r"([\s;&|(])#", lambda m: m[1] + ("`#" if shell == "powershell" else "\\#"), last + v)[1:]
        out += v
    return out


def _text(spec: dict) -> str:
    """Everything of a string that takes a {NAME}, an accent in it kept as it is."""
    return json.dumps([spec.get("steps"), spec.get("cwd")], ensure_ascii=False, default=str)


def placeholders(name: str) -> set:
    """The {NAMES} string `name` (and its fallback) puts into its command lines or its folder, or matches in its roe."""
    strings, out, todo, seen = all_strings(), set(), [name], set()
    while todo:
        n = todo.pop()
        spec = strings.get(n)
        if not isinstance(n, str) or n in seen or not spec:
            continue
        seen.add(n)
        out |= set(re.findall(r"\{(\w+)\}", _text(spec)))
        out |= set(spec["roe"]) if isinstance(spec.get("roe"), dict) else set()
        todo.append(spec.get("fallback"))
    return out


# A value a caller passes (NAME=VALUE, an action's args) lands inside a shell line. Only plain words and paths may:
# no ; & | < > ` $ ( ) quotes % ! or newlines, which a shell (sh, cmd.exe or PowerShell) would treat as code.
ARG_OK = re.compile(r"^[\w .,:/\\@+=~#-]*\Z")  # not $: it lets a last newline through, and the next word is then a command


def unsafe_args(values) -> list:
    """The caller-given values that could change what a shell line does. Commands come only from Max's own files."""
    return [str(v) for v in values if not ARG_OK.match(str(v))]


def args_no(args: dict, set_by_owner=(), agent: bool = False, spec: dict | None = None) -> str:
    """'' when a run may take these arguments, otherwise why not. set_by_owner: the names whose value is in one of the
    owner's own files (a behavior tree's args), not the caller's."""
    bad = unsafe_args(args.values())
    if bad:
        return f"refused: argument {bad[0][:60]!r} holds shell characters; pass plain words and paths only"
    taken = [k for k in owned(args, agent, spec) if k not in set_by_owner]
    if taken:  # said, not dropped in silence: the run would not be the one that was asked for
        return (f"refused: {taken[0]} is not an argument: Deck or the owner's settings give {{{taken[0]}}} its value "
                f"(the user: deck config vars)")
    return ""


def enqueue(name: str, args: dict, by: str, where: str, agent: bool = False) -> str:
    """Queue string `name` with the arguments it was asked with. A key that is no NAME fills nothing: left out, and so is
    run()'s own word that this is a fallback: the user approves a run of it by its own name. An owned name still among
    them is from the owner's own file (args_no let it by), so the run may have it too."""
    given = {k: str(v) for k, v in args.items() if re.fullmatch(r"\w+", k) and k != "_fallback_of"}
    agent = (agent or is_agent()) and not owned(given, True, all_strings().get(name))
    return core.change("queue_add", string=name, by=by, where=where, **({"args": given, "agent": agent} if given else {}))


def blanks(name: str, args: dict) -> list:
    """The {NAMES} a run of string `name` here would leave as they are written: nobody gave them a value (a session
    forgot one, or an older Deck queued it, which drops them)."""
    spec = all_strings().get(name) or {}
    if spec.get("where", "any") not in ("any", here()):
        return []  # the machine it runs on may have a value for them
    names = re.findall(r"(?<![$@%])(\{\w+\})", _text(spec))  # not a shell's ${HOME}, git's @{0} or curl's %{http_code}
    return [n for n in dict.fromkeys(names) if fill(n, args) == n]


def dangers(spec: dict, args: dict | None = None) -> list:
    """The steps that look destructive: as the owner wrote them, or as this run's arguments make them."""
    return [s if _looks(s, spec) else fill(s, args) for s in spec.get("steps", [])
            if isinstance(s, str) and (_looks(s, spec) or args and _brought(s, args, spec))]


def _looks(step: str, spec: dict) -> bool:
    return any(re.search(p, step, re.I) for p in DANGER) or any(x not in SOFT for x in _acts(step, _reader(spec)))


def _brought(step: str, args: dict, spec: dict) -> list:
    """What the arguments make the step do that it does not do without them (its config vars filled in: the owner's
    words too)."""
    now = _acts(line(step, args, spec.get("shell", "auto")), _reader(spec))
    for x in _acts(line(step, {}, spec.get("shell", "auto")), _reader(spec)) if now else []:
        if x in now:
            now.remove(x)
    return now


def _reader(spec: dict) -> str:
    """Whose rules cut this string's lines into words."""
    sh = spec.get("shell", "auto")
    return sh if sh in QUOTES else "cmd" if sh == "auto" and os.name == "nt" else "sh"


def _words(text: str, sh: str) -> list:
    """The commands of a line, each as the list of words the shell makes of it: quotes and escapes are gone."""
    out, word, note = [[]], None, False
    for t in re.findall(QUOTES[sh] + r"|\{\w+\}|.", text.replace("\\\n", " "), re.S):
        note = note and t != "\n" or t == "#" and word is None and sh != "cmd"
        if note:
            continue
        cuts = t in ";&|()\n" or t == "`" and sh == "sh" or t in "{}" and sh == "powershell"
        if not cuts and not t.isspace():
            if len(t) > 1 and t[0] in "'\"":
                t = t[1:-1] if t[0] == "'" else re.sub({"sh": r"\\([\"\\$`])", "cmd": r'\\(")'}.get(sh, "`(.)"), r"\1", t[1:-1])
            elif len(t) == 2:
                t = t[1]
            word = (word or "") + t
            continue
        out[-1] += [] if word is None else [word]
        word = None
        out += [[]] if cuts else []
    out[-1] += [] if word is None else [word]
    return [w for w in out if w]


def _name(word: str) -> str:
    return re.sub(r"\.(exe|cmd|bat)$", "", re.split(r"[\\/]", word.lstrip("@"))[-1].lower())


def _commands(text: str, sh: str):
    """Every command a line runs, also behind sudo, ssh or `bash -c`, as its words. A text that only names one is none."""
    for w in _words(text, sh):
        yield from _command(w, sh, set())


def _command(w: list, sh: str, seen: set):
    while w and ((name := _name(w[0])) in FRONT or re.match(r"\w+=", w[0])):
        takes, own = FRONT.get(name, ("", 0))
        w = w[1:]
        while w and w[0][:1] == "-" and name in FRONT:
            w = w[2 if takes and re.fullmatch(f"-[^{takes}-]*[{takes}]", w[0]) else 1:]
        w = w[own:]
        if name in ("ssh", "wsl", "eval"):  # another shell reads the words again
            yield from _commands(" ".join(w), "sh")
            return
    if not w:
        return
    yield w
    for i in range(len(w) - 1, 0, -1):  # if exist build rmdir /s build; find . -exec rm -rf {} +
        if (name == "if" or name == "find" and w[i - 1].startswith(("-exec", "-ok"))) and len(w) - i not in seen:
            seen.add(len(w) - i)  # an if in an if: once for each place, from the last one
            yield from _command(w[i:], sh, seen)
    for i, x in enumerate(w[1:], 1):
        for shell, switch, reads in INNER:
            if re.fullmatch(shell, name) and re.fullmatch(switch, x, re.I):
                yield from _commands(w[i + 1] if reads == "sh" and w[i + 1:] else " ".join(w[i + 1:]), reads)
                return


def _acts(text: str, sh: str) -> list:
    """What in this line looks destructive, by the words each command gets: (SOFT ones too)."""
    out, sql = [], False
    try:
        found = list(_commands(text, sh))
    except RecursionError:  # ssh a ssh a ssh a ...: nobody can say what that does
        return ["too deep"]
    for name, *w in found:
        name = _name(name)
        sql = sql or any(re.fullmatch(r"\w*sql\w*|duckdb", x, re.I) for x in (name, *w))
        if name == "git":
            while w and w[0][:1] == "-":
                w = w[2 if w[0] in ("-C", "-c", "--git-dir", "--work-tree", "--namespace") else 1:]
            name, w = " ".join(["git", *w[:1]]), w[1:]
        opts = [x for x in (w[:w.index("--")] if "--" in w else w) if x[:1] == "-"]
        # its one-letter options, up to one that takes the rest as its value: -4f, not -oforce
        some = lambda takes: "".join(re.split(f"[{takes}]", x[1:])[0] for x in opts if x[1:2] != "-")  # noqa: E731
        if name == "git push":
            out += ["push -f"] if "f" in some("o") or any(x.startswith("--for") for x in opts) else []
            out += ["push -d"] if "d" in some("o") or any(re.match("--(de|m|pru)", x) for x in opts) else []
            out += ["push +" for x in w if re.match(r"[+:].", x)]
        elif name == "git reset":
            out += ["reset --hard" for x in opts if len(x) > 2 and "--hard".startswith(x)]
        elif name == "git clean":
            out += ["clean -f"] if "f" in some("e") or any(x.startswith("--f") for x in opts) else []
        elif name == "rm":
            flags = "".join("r" if len(x) > 2 and ("--recursive".startswith(x) or "-recurse".startswith(x.lower())) else
                            "f" if len(x) > 2 and ("--force".startswith(x) or "-force".startswith(x.lower())) else
                            x[1:].lower() if set(x[1:]) <= set("dfiIPrRvWx") else "" for x in opts)
            if "r" in flags:
                out += ["rm -r"] + ["rm -rf"] * ("f" in flags)
                out += ["rm outside" for x in w if x not in opts and any(map(_outside, x.split(",")))]
        elif name in ("remove-item", "ri", "del", "erase", "rd", "rmdir"):
            out += ["del /s"] if any(re.search(r"^-r|(?:^|[,;=])(?:/\w+)*?/s\b", x, re.I) for x in w) else []
        elif name == "shutdown" or name.startswith("mkfs") or name == "format" and any(re.match("[a-z]:", x, re.I) for x in w):
            out.append(name)
    return out + (["drop table"] if sql and re.search(r"\bDROP\s+TABLE\b", text, re.I) else [])


def _outside(path: str) -> bool:
    """Not in the folder the step runs in: /x, ~/x, C:x, build/../../x."""
    p = path.replace("\\", "/")
    return bool(re.match(r"/|~|[A-Za-z]:", p)) or posixpath.normpath(p).split("/")[0] == ".."


def roe_ok(spec: dict, args: dict | None) -> bool:
    """Rules of engagement (#97): a confirm string's `roe = {ARG = ["glob", ...]}` lists the argument values a session
    may run it with, no ask. Every named argument must be given and match, and so must each part of it: the shell cuts
    an unquoted value at its spaces (PowerShell at a comma) and git at a colon, and claude/* alone would let
    "claude/x main" and "claude/x:main" push main too. A text in quotes (a commit message) is one part. An argument a
    step takes that the roe does not name: ask."""
    roe = spec.get("roe")
    if not isinstance(roe, dict) or not roe or args is None:
        return False
    import fnmatch
    if any(k in args and k not in roe for k in re.findall(r"\{(\w+)\}", _text(spec))):
        return False
    cut = r"[^\s:,]+" if spec.get("shell") == "powershell" else r"[^\s:]+"

    def fits(v: str, g: str, text: bool) -> bool:
        if not fnmatch.fnmatchcase(v, g) or " " in g:
            return fnmatch.fnmatchcase(v, g)
        up = ".." in re.split(r"[\\/]" if text else r"[\\/\s]", v)
        if up and ".." not in g and g[:1] != "*":  # build/* is not build/../src
            return False
        if text:
            return True
        v = v if ":" in g else re.sub(r"(?<!\S)[A-Za-z]:(?=[\\/])", "", v)  # the drive of C:/x is no part of its own
        return all(fnmatch.fnmatchcase(w, g) for w in re.findall(cut.replace(":", "") if ":" in g else cut, v))

    return all(k in args and any(fits(str(args[k]), g, _is_text(k, spec)) for g in (v if isinstance(v, list) else [v]))
               for k, v in roe.items())


def _is_text(k: str, spec: dict) -> bool:
    """Every step that takes {k} is seen to get it as one word, and git reads no branch in it."""
    for s in spec.get("steps", []):
        if "{%s}" % k in str(s):
            got = [(w, x) for w in _commands(fill(s, {k: "Qa Qb"}), _reader(spec)) for x in w if "Qa" in x or "Qb" in x] \
                if isinstance(s, str) else []
            if not got or any("Qa Qb" not in x or _name(w[0]) == "git" and {"push", "fetch", "pull"} & set(w) for w, x in got):
                return False
    return True


def canary(name: str, spec: dict) -> str:
    """Canary (#55): a new version of a string (its sku has no ok run yet) runs only on the canary machine
    (`canary = "HOST"` in the string, or config canary_host). '' when it may run here."""
    host = spec.get("canary") or store.config().get("canary_host") or ""
    if not host or host == here():
        return ""
    v = sku(spec)
    if not v or (core.state().get("passed") or {}).get(name) == v or any(r.get("sku") == v and r.get("ok") for r in core.state().get("runs", []) if r.get("string") == name):
        return ""
    return f"queue:{name} is a new version ({v}): it runs on the canary {host} first"


def check(name: str, spec: dict, yes: bool, args: dict | None = None) -> str:
    """'' when the run may go here and now; otherwise why not."""
    if not spec.get("steps"):  # a run of nothing would end ok, and pass the gate that asked for it
        return f"refused: {name} cannot run: " + (f"its file does not read: {spec['broken']} ({spec['file']})"
                                                  if spec.get("broken") else "it has no steps")
    where = spec.get("where", "any")
    if where != "any" and where != here():
        return f"queue:{name} runs on {where}, this is {here()}"
    why = canary(name, spec)
    if why:
        return why
    risky = dangers(spec, args)
    if risky and not spec.get("confirm"):
        return f"refused: step looks destructive and the string lacks confirm = true: {risky[0][:80]}"
    # an argument that makes a step destructive is outside any roe: its globs (claude/*) match "claude/x --force" too.
    # Which folder an rm -r takes is no such thing: the roe says which
    engaged = roe_ok(spec, args) and not any(set(_brought(s, args, spec)) - {"rm outside"} for s in spec["steps"]
                                             if isinstance(s, str) and not _looks(s, spec))
    if spec.get("confirm") and is_agent() and not engaged:
        return f"queue:{name} needs the user's confirm" + (" (these arguments are outside its roe)" if spec.get("roe") else "")
    if spec.get("confirm") and not yes and not (is_agent() and engaged):
        return f"refused: {name} needs --yes (the user only)"
    if spec.get("two_key"):  # two-key turn: Max's --yes and the active task's gate passing at its last run
        if is_agent():
            return f"queue:{name} needs two keys: the user and a passing gate"
        if not yes:
            return f"refused: {name} needs two keys; the first is --yes (the user only)"
        missing = second_key()
        if missing:
            return f"refused: {name} needs two keys; the second is missing: {missing}"
    return ""


def second_key() -> str:
    """'' when the active task's gate passed at its last run; else what is missing."""
    s = core.state()
    task = core.active(s)
    gate = (task or {}).get("gate")
    if not gate:
        return "no active task with a gate (deck gate ID STRING)"
    last = [r for r in s.get("runs", []) if r.get("string") == gate]
    if not last:
        return f"the gate {gate} has not run (deck run {gate})"
    return "" if last[-1].get("ok") else f"the gate {gate} failed at its last run"


def effect(spec: dict, args: dict) -> list:
    """Informed consent: where it runs, on which branch, what is uncommitted there, what it locks and asks."""
    cwd = os.path.expanduser(fill(spec.get("cwd", "{deck}"), args))
    out = []
    try:
        br = subprocess.run(["git", "-C", cwd, "branch", "--show-current"], capture_output=True, text=True,
                            encoding="utf-8", timeout=10)
        dirty = subprocess.run(["git", "-C", cwd, "status", "--porcelain"], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=10)
        if br.returncode == 0:
            files = [ln[3:] for ln in dirty.stdout.splitlines() if ln.strip()]
            out.append(f"effect: git branch {br.stdout.strip() or '(detached)'}; {len(files)} uncommitted file(s)"
                       + (f": {', '.join(files[:6])}" if files else ""))
    except (OSError, subprocess.TimeoutExpired):
        pass
    if spec.get("locks"):
        out.append(f"locks: {', '.join(spec['locks'])}")
    flags = [k for k in ("confirm", "two_key") if spec.get(k)]
    if flags:
        out.append("needs: " + ", ".join({"confirm": "The user's --yes", "two_key": "The user's --yes and a passing gate"}[k]
                                         for k in flags))
    risky = dangers(spec, args)
    if risky:
        out.append(f"destructive-looking: {risky[0][:80]}")
    return out


def _shell_cmd(cmd: str, shell: str):
    if shell == "auto":
        return cmd, True
    if shell == "powershell":
        exe = shutil.which("powershell") or shutil.which("pwsh") or "powershell"
        if re.search(r"&&|\|\|", cmd) and shutil.which("pwsh"):  # Windows PowerShell 5 rejects && and ||; 7 runs them
            exe = shutil.which("pwsh")
        return [exe, "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", cmd], False
    if shell == "bash":
        return [shutil.which("bash") or "bash", "-c", cmd], False
    if shell == "cmd":
        return ["cmd", "/c", cmd], False
    raise ValueError(f"unknown shell {shell}")


# ---------------- locks ----------------

def _lock_path(name: str) -> str:
    d = os.path.join(store.home(), "locks")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, re.sub(r"[^\w.-]", "_", name) + ".lock")


def _left(p: str) -> bool:
    """Whether the lock file p is a dead run's: its Deck is gone, or it is empty for longer than it takes to write it."""
    info = store._read_json(p, None)
    return not lock_held(info) if info else os.path.exists(p) and time.time() - os.path.getmtime(p) > 30


def take_locks(names: list, run_id: str, hold_for: float, wait: float) -> str:
    """Take every lock or none. Returns '' or the name of the lock that stayed busy."""
    end, look = time.time() + wait, 0
    while True:
        got, busy, look = [], "", look + 1
        for n in names:
            p = _lock_path(n)
            try:
                fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, json.dumps({"run": run_id, "pid": os.getpid(), "proc": True, "until": time.time() + hold_for}).encode())
                os.close(fd)
                got.append(n)
            except FileExistsError:
                info = store._read_json(p, None)
                if info and lock_held(info, look % 10 == 1):  # on Windows that question takes a program of its own
                    busy = f"{n} (held by {info.get('run')})"
                else:
                    store.drop_old(p, lambda: _left(p))
                    busy = "retry"
                break
            except PermissionError:  # Windows: so it answers while the holder is deleting it, as in store.lock
                if look > 25:  # five seconds on, it is a folder nobody here may write in
                    release(got)
                    raise
                busy = "retry"
                break
        if not busy:
            return ""
        release(got)
        if busy != "retry" and time.time() > end:
            return busy
        time.sleep(0.2)


def lock_held(info: dict, ask: bool = True) -> bool:
    """Its time is not over, nor (ask) both the Deck that took it and the step it started: a Deck ended from outside
    releases nothing, and the step it left behind may work on."""
    from deck.run import heavy
    if info.get("until", 0) < time.time() or not (ask and info.get("proc")):
        return info.get("until", 0) >= time.time()
    return any(heavy.alive(int(info.get(k) or 0)) for k in ("pid", "step"))


def _sign(names: list, run_id: str, until: float, **who) -> None:
    """Write anew who holds these locks, and until when."""
    for n in names:
        pathlib.Path(_lock_path(n)).write_text(json.dumps({"run": run_id, **who, "until": until}), encoding="utf-8")


def release(names: list) -> None:
    for n in names:
        unlock(_lock_path(n))


def unlock(p: str) -> bool:
    """Remove the lock file p. Windows refuses that while another Deck, which waits for the lock, reads who holds it; given
    up at once, the lock stayed taken until its time ran out, as the Deck that took it lives on."""
    for _ in range(20):
        try:
            os.remove(p)
            return True
        except FileNotFoundError:
            return False
        except OSError:
            time.sleep(0.05)
    return False


def locks_now() -> list:
    d = os.path.join(store.home(), "locks")
    out = []
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        try:
            info = store._read_json(os.path.join(d, f), None) or {}
            out += [f"{f[:-5]} by {info.get('run')}"] if lock_held(info) else []
        except (OSError, ValueError):
            pass
    return out


# ---------------- run ----------------

def switched_off(name: str, spec: dict, yes: bool, dry: bool = False) -> str:
    """'' when nothing holds back a run that check() lets go; otherwise what does. dry: a rehearsal asks."""
    off = (store.config().get("eighty_six") or {}).get(name)
    if off and not yes:  # the 86 board: Max marked this string unavailable
        return f"86'd: {name} is off the menu ({off}). The user: deck 86 {name} --off, or run it with --yes"
    why = lent_or_sabbath(name, yes, count=not dry)
    if not why and is_agent() and store.config().get("circuit_after"):
        from deck.work import guard
        why = guard.tripped(name)
    lacking = missing_tools(spec)
    if not why and lacking:  # minimum equipment list: the string names the tools it needs
        why = f"{name} cannot run here: missing {', '.join(lacking)} (its needs = [...])"
    return why


def _always_a_code(f):
    """What cannot be run (timeout = "10m", a folder that is no text) ends with a word and code 2, by any door: a queue
    row, a window's button or the next string in the line waits for that."""
    @functools.wraps(f)
    def run(name, *a, echo=print, **k):
        try:
            return f(name, *a, echo=echo, **k)
        except Exception as e:  # noqa: BLE001
            echo(f"{name} could not run, or not to its end: {type(e).__name__}: {e}")
            return 2
    return run


@_always_a_code
def run(name: str, args: dict | None = None, yes: bool = False, wait: float = 0, by: str = "",
        echo=print, record: bool = True, spec: dict | None = None, set_by_owner=(), agent: bool = False) -> int:
    """agent: a session asked for this run, with these args, though the user's button or worker runs it."""
    args = args or {}
    if spec is None and name.startswith("sys:"):  # an action of an operated system (deck/run/operate.py)
        from deck.run import operate
        return operate.run_named(name, args, yes=yes, by=by, echo=echo, wait=wait)
    if spec is None:
        strings = all_strings()
        if name not in strings:
            echo(f"no string {name!r}. Have: {', '.join(strings) or 'none'}")
            return 2
        spec = strings[name]
    why = args_no(args, set_by_owner, agent, spec) or people.may_change(core.state(), "run_record")  # a viewer runs nothing
    if why:
        echo(why)
        return 2
    why = check(name, spec, yes, args)
    if not why:
        from deck.work import crossbred
        stop = crossbred.jidoka(core.state().get("runs", []), name)
        if stop:
            echo(stop)
    if why.startswith("queue:"):
        res = enqueue(name, args, by or ("claude" if is_agent() else people.me()), spec.get("where", "any"), agent)
        echo(f"{why[6:]} -> {res}")
        return 3
    if why:
        echo(why)
        return 2
    why = switched_off(name, spec, yes)
    if why:
        echo(why)
        return 2
    now = time.time()
    start = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(now))
    run_id = time.strftime("%Y%m%d-%H%M%S", time.localtime(now)) + f"{int(now * 1000) % 1000:03d}-" + re.sub(r"[^\w.-]", "_", name)
    steps = [line(s, args, spec.get("shell", "auto")) if isinstance(s, str) else s for s in spec.get("steps", [])]
    cwd0 = os.path.expanduser(fill(spec.get("cwd", "{deck}"), args))
    insured, left = "", {}
    if spec.get("insure"):
        try:
            insured = _insure(cwd0, left)
        except RuntimeError as e:
            if "safe.directory" not in str(e):
                echo(f"refused: {name} is insured, and git could not save the uncommitted work in {cwd0}: {e}")
                return 2
            # another user owns the folder: git works on nothing there, for Deck or for a step, as if it were no repo
            echo(f"NOT insured: git does not trust {cwd0}. To trust it: {str(e).splitlines()[-1].strip()}")
            insured = left = None
        if insured or left == {}:
            echo(f"insured: uncommitted work saved as {insured[:12]} ({_bring_back(cwd0, insured)})" if insured else
                 "insured: nothing uncommitted to save" if insured == "" else f"not insured: git knows no repo at {cwd0}")
        for why, files in (left or {}).items():
            echo(f"NOT saved, {why}: {', '.join(files[:6])}" + (f" and {len(files) - 6} more" if files[6:] else ""))
    pause = float(spec.get("pause", 0) or 0)
    timeout = float(spec.get("timeout", 600))
    locks = spec.get("locks", [])
    # the longest it can take: a compiled or cmake step is up to three commands, each with its own timeout and its end
    longest = sum((timeout + 10) * (3 if isinstance(x, dict) else 1) + pause for x in steps)
    busy = take_locks(locks, run_id, longest + 60, wait)
    if busy:
        echo(f"busy: lock {busy}. Try --wait 300, or later.")
        return 4
    logdir = os.path.join(store.home(), "runs")
    os.makedirs(logdir, exist_ok=True)
    logp = os.path.join(logdir, run_id + ".log")
    cwd = os.path.expanduser(fill(spec.get("cwd", "{deck}"), args))
    shell = spec.get("shell", "auto")
    t0, failed, rows, loose = time.time(), 0, [], False
    quiet = _sterile_on(name, spec)

    def tell(pid: int) -> None:
        with contextlib.suppress(OSError):  # Windows: another Deck reads it now
            _sign(locks, run_id, t0 + longest + 60, pid=os.getpid(), proc=True, step=pid)
    lang.told.pid = tell
    try:
        with open(logp, "w", encoding="utf-8", errors="replace") as log:
            for i, step in enumerate(steps, 1):
                if pause and i > 1:  # slow mode: let the last step settle (migrations, deploys, rate limits)
                    time.sleep(pause)
                label = step if isinstance(step, str) else str(step)
                log.write(f"\n=== step {i}: {label}\n")
                log.flush()
                s0 = time.time()
                if isinstance(step, dict):
                    code, out, label = lang.step(step, lambda x: fill(x, args), cwd, timeout)
                else:
                    cmd, use_shell = _shell_cmd(step, shell)
                    code, out = lang._run(cmd, cwd, timeout, use_shell)
                loose = loose or (code == 124 and out.endswith(lang.STILL))
                step = label
                log.write(out)
                log.write(f"\n=== exit {code}\n")
                tag = "ok" if code == 0 else f"FAIL {code}"
                echo(f"[{tag} {time.time() - s0:.0f}s] {step[:90]}")
                rows.append({"step": step[:120], "code": code})
                if code:
                    failed += 1
                    tail = [x for x in out.splitlines() if x.strip()][-12:]
                    for x in tail:
                        echo("   | " + x[:200])
                    if loose or not spec.get("keep_going"):
                        break
    finally:
        del lang.told.pid
        if loose and locks:  # a step that would not end may still write: its lock is not free yet, nor when Deck ends
            _sign(locks, run_id, t0 + longest + 60)
            echo(f"kept: lock {', '.join(locks)}, until {time.strftime('%H:%M', time.localtime(t0 + longest + 60))}: "
                 "the step that timed out still runs")
        else:
            release(locks)
        if quiet:
            pathlib.Path(quiet).unlink(missing_ok=True)
    took = time.time() - t0
    ok = failed == 0 and len(rows) == len(steps)
    echo(f"{name}: {'ok' if ok else 'FAILED'} {len(rows)}/{len(steps)} steps, {took:.0f}s, log {logp}")
    if record:
        given = {k: v for k, v in args.items() if k != "_fallback_of"}
        try:
            core.change("run_record", summary={"id": run_id, "string": name, "ok": ok, "steps": rows, "start": start,
                                               "secs": round(took), "host": here(), "by": by or
                                               ("claude" if is_agent() else people.me()), "log": logp,
                                               "sku": sku(spec), **({"args": given} if given else {}), **({"insured": insured} if insured else {}),
                                               **({"sid": _sid8()} if is_agent() and _sid8() else {})})
        except Exception as e:  # the run happened; a failed record must not hide that
            echo(f"(not recorded: {e})")
        if not ok:
            msg = quorum_check(name)
            if msg:
                echo(msg)
    fb = spec.get("fallback")
    if not ok and fb and fb != name and not args.get("_fallback_of"):  # PACE: the alternate plan, one level deep
        echo(f"{name} failed; its fallback {fb} runs now")
        return run(fb, {**args, "_fallback_of": name}, yes=yes, wait=wait, by=by, echo=echo, record=record,
                   set_by_owner=set_by_owner, agent=agent)
    return 0 if ok else 1


def missing_tools(spec: dict) -> list:
    return [t for t in spec.get("needs") or [] if not shutil.which(t)]


def sku(spec: dict) -> str:
    """The string's version: a short hash of its file, so runs of different versions are told apart. Line ends aside: git
    gives Windows \\r\\n for the same file, and a pass there counts elsewhere."""
    import hashlib
    try:
        with open(spec.get("file", ""), "rb") as f:
            return hashlib.sha1(f.read().replace(b"\r\n", b"\n")).hexdigest()[:8]
    except OSError:
        return ""


INSURE_MB = 100  # of new files are saved before a run, the smallest first: git takes about three seconds for that


def _insure(cwd: str, left: dict | None = None) -> str | None:
    """A commit of the uncommitted work that touches nothing (no stash entry, no checkout, not the index), in the form
    `git stash -u` gives it: the new files, which `git stash create` leaves out unsaid, are its third parent, so that
    `git stash apply` puts the changed files back also where the new ones still lie. '' when nothing is uncommitted, None
    when cwd is in no git repo. RuntimeError when there is work and git cannot save it. What is not saved goes into left,
    {why: files}: a file nothing can read now (Windows: held open by another program, or named nul), and new files past
    INSURE_MB (a video, a model), which would cost more time than the step. Files git is told to ignore are not saved."""
    import tempfile
    env = {**os.environ, "LC_ALL": "C", **{f"GIT_{who}_{k}": v for who in ("AUTHOR", "COMMITTER")
                                           for k, v in (("NAME", "deck"), ("EMAIL", "deck@localhost"))}}

    def git(*args, at="", inp=None, must=True) -> str:
        p = subprocess.run(["git", "-C", at or cwd, "-c", "core.safecrlf=false", *args], input=inp, capture_output=True,
                           env=env, timeout=120)  # 30 s ran out on a loaded Windows runner: the run went on uninsured
        if p.returncode and must:
            raise RuntimeError(p.stderr.decode("utf-8", "replace").strip()[-300:] or f"git {args[0]} exit {p.returncode}")
        return "" if p.returncode else os.fsdecode(p.stdout)

    def listed(kind: str) -> list:  # NAME/ is a repo inside this one: its files are its own to keep
        return [f for f in git("ls-files", kind, "--exclude-standard", "-z", at=top).split("\0") if f and not f.endswith("/")]

    def leave(why: str, names: list) -> None:
        if left is not None and names:
            left.setdefault(why, []).extend(f.encode("utf-8", "replace").decode() for f in names)

    def small(names: list) -> list:
        """The new files that are saved."""
        size, room = {}, INSURE_MB * 1000000
        for f in names:
            with contextlib.suppress(OSError):
                size[f] = os.lstat(os.path.join(top, f)).st_size
        big = set()
        for f in sorted(size, key=size.get):
            room -= size[f]
            big |= {f} if room < 0 else set()
        leave(f"new and too big (over {INSURE_MB} MB together)", sorted(big))
        return [f for f in names if f not in big]

    def tree(names: list) -> str:
        """The index, with these files in it as they are now, as a tree."""
        while True:
            try:
                git("update-index", "--add", "--remove", "--replace", "-z", "--stdin", at=top,
                    inp=os.fsencode("".join(f + "\0" for f in names)))
                return git("write-tree", at=top).strip()
            except RuntimeError:
                lost = [f for f in names if _unreadable(os.path.join(top, f))]
                if not lost or left is None:
                    raise
                leave("cannot be read now", lost)
                names = [f for f in names if f not in lost]
    try:
        top = git("rev-parse", "--show-toplevel").rstrip("\n")
        index = os.path.join(os.path.abspath(cwd), git("rev-parse", "--git-path", "index").rstrip("\n"))
        head = git("rev-parse", "--verify", "-q", "HEAD", must=False).strip()  # '' in a repo with no commit yet
        with tempfile.TemporaryDirectory() as tmp:
            env["GIT_INDEX_FILE"] = os.path.join(tmp, "index")
            if os.path.isfile(index):
                shutil.copy2(index, env["GIT_INDEX_FILE"])
            was = git("rev-parse", "HEAD^{tree}").strip() if head else ""
            staged = git("write-tree", at=top, must=False).strip() or was  # none in the middle of a merge
            changed, new = listed("--modified"), small(listed("--others"))
            work = tree(changed if head else changed + new)
            env["GIT_INDEX_FILE"] = os.path.join(tmp, "new")
            extra = tree(new) if head and new else ""
        if not (extra and git("ls-tree", extra, at=top)):  # no new file, or none that can be read
            extra = ""
            if {work, staged} == {was} if head else not git("ls-tree", work, at=top):
                return ""
        save = lambda t, name, *parents: git("commit-tree", t, *(x for p in parents for x in ("-p", p)), "-m", name).strip()  # noqa: E731
        sha = save(work, "deck insurance", *([head, save(staged, "deck insurance: index", head)] if head else []),
                   *([save(extra, "deck insurance: new files")] if extra else []))
        git("update-ref", "-m", "deck insurance", f"refs/deck/insurance/{sha[:12]}", sha)
        return sha
    except FileNotFoundError:
        return None  # no git here, or no such folder: the step itself says so
    except (OSError, subprocess.SubprocessError) as e:
        raise RuntimeError(str(e)) from e
    except RuntimeError as e:
        if any(x in str(e) for x in ("not a git repository", "cannot change to", "must be run in a work tree")):
            return None
        raise


def _unreadable(path: str) -> bool:
    """Nothing can read this file now, git no more than Deck: held open, no right to, or not a file (Windows: nul)."""
    try:
        if not os.path.islink(path) and stat.S_ISREG(os.stat(path).st_mode):
            with open(path, "rb") as f:
                f.read(1)
            return False
        return not os.path.islink(path)
    except OSError as e:
        return not isinstance(e, FileNotFoundError)


def _bring_back(cwd: str, sha: str) -> str:
    """The command that puts insured work back: git stash apply, or, saved before the repo's first commit, a checkout."""
    stash = subprocess.run(["git", "-C", cwd, "rev-parse", "-q", "--verify", f"{sha}^2"], capture_output=True, timeout=30)
    return f"git stash apply {sha}" if stash.returncode == 0 else f"git checkout {sha} -- :/"


def run_background(name: str, args: dict, yes: bool, wait: float = 0) -> str:
    cmd = own("deck", "run", name) + [f"{k}={v}" for k, v in args.items()] + (["--yes"] if yes else [])
    cmd += ["--wait", str(wait)] if wait else []
    logdir = os.path.join(store.home(), "runs")
    os.makedirs(logdir, exist_ok=True)
    import tempfile  # it gives a file no other run has, also one started in the same second
    fd, out = tempfile.mkstemp(".screen", time.strftime("%Y%m%d-%H%M%S-") + re.sub(r"[^\w.-]", "_", name) + "-", logdir)
    kw = {}
    if os.name == "nt":
        kw["creationflags"] = 0x08000000 | 0x00000200  # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP
    else:
        kw["start_new_session"] = True
    with open(fd, "w") as screen:  # the child keeps its own copy of the handle
        subprocess.Popen(cmd, cwd=ROOT, stdout=screen, stderr=subprocess.STDOUT, **kw)
    return out


def _held(p: str, keep: bool = False) -> bool:
    """Whether a process that still runs has locked the file p. The system lets go of it when that process ends, however
    it ends, which a pid does not tell: another process gets it. keep: lock it for as long as this process runs."""
    fd = os.open(p, os.O_RDWR | (os.O_CREAT if keep else 0))
    try:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return True
    else:
        return keep
    finally:
        if not keep:
            os.close(fd)


@functools.lru_cache(maxsize=None)
def _at(home: str) -> str:
    """A name for this process of this Deck: a file in home that it holds. Two cloud containers have one host name, one
    folder name and the same pids, so what tells them apart is who has the file."""
    name = secrets.token_hex(8)
    os.makedirs(os.path.join(home, "running"), exist_ok=True)
    _held(os.path.join(home, "running", name), keep=True)
    return name


def gone(q: dict) -> bool:
    """The row says running, but the process of this machine that ran it is over: its window was closed, the PC restarted.
    What another machine or an older Deck runs, nobody here can tell."""
    p = os.path.join(store.home(), "running", str(q.get("at") or ""))
    try:
        return q["status"] == "running" and re.fullmatch(r"[0-9a-f]{16}", q.get("at") or "") is not None and not _held(p)
    except OSError:  # no such file: not of this machine
        return False


def end_cut_off() -> None:
    """End the rows whose run is gone, as nothing else will. Not run again by itself: nobody knows how far it got."""
    with contextlib.suppress(KeyError, ValueError, RuntimeError, OSError):  # another Deck ended it, or the next look will
        for q in filter(gone, core.state()["queue"]):
            core.change("queue_set", qid=q["id"], status="failed", was="running", mark=core.queue_mark(q),
                        result="cut off: the Deck that ran it was closed. See how far it got, then: "
                               f"deck run {q['string']}")
        d, named = os.path.join(store.home(), "running"), {q.get("at") for q in core.state()["queue"]}
        for f in os.listdir(d) if os.path.isdir(d) else []:
            if f not in named and not _held(os.path.join(d, f)):
                os.remove(os.path.join(d, f))


def _not_yet(q: dict) -> str:
    """Why the row cannot run here now though it may later: another machine comes first (its canary), or a lock is taken.
    Asked before the claim, so that the row keeps its place and its yes, and run() does not queue it a second time."""
    name, args = core.queued(q)
    spec = all_strings().get(name) or {}
    with contextlib.suppress(Exception):  # a setting that cannot be read: run() says it, and the row ends
        why = check(name, spec, True, args)
        if why.startswith("queue:"):
            return why[6:]
        for n in spec.get("locks", []):
            info = store._read_json(_lock_path(n), None) or {}
            if lock_held(info):
                return f"lock {n} is held by {info.get('run')}"
    return ""


def claim(q: dict, pressed: bool = False) -> str:
    """Take queue row `q` to run it: '' when it is this worker's now, otherwise why not. Another worker, on this
    machine or another, may have taken it since the row was read; one yes is one run. pressed: the user's own Run now,
    which does not wait for the link."""
    why = _not_yet(q)
    if why:
        return f"{q['id']} not run yet: {why}"
    try:  # queued or approved here while offline: that waits here too, so it needs no link. (An item that was shared and
        # got a yes on two machines, one of them offline, runs on both: each yes was given where the other was not seen.)
        ours = any((o["args"].get("string"), o["args"].get("t")) == (core.queued(q)[0], q.get("t"))
                   if o["op"] == "queue_add" else (o["op"], o["args"].get("qid")) == ("queue_set", q["id"])
                   for o in store.pending())
        core.change("queue_set", _sure=not ours and not pressed, qid=q["id"], status="running",
                    was="approved" if q["status"] == "approved" else "", mark=core.queue_mark(q), at=_at(store.home()))
    except (KeyError, ValueError, RuntimeError, OSError) as e:
        return f"{q['id']} not run: {str(e).strip(chr(39))}"
    return ""


def run_queued(q: dict, by: str, echo=print) -> int:
    """Run the queue row `q` that claim() took, and write down in that row how it ended. A lock taken since the claim
    puts it back in line as it was."""
    name, args = core.queued(q)
    lines, code = [], None
    try:
        code = run(name, args, yes=True, by=by, agent=bool(q.get("agent")), echo=lambda x: (lines.append(x), echo(x)))
    finally:  # Ctrl+C in the worker's window too
        busy = code == 4 and not any(x.startswith("[") for x in lines)  # with a step run, it was the fallback's lock
        try:
            core.change("queue_set", qid=q["id"], mark=core.queue_mark(q), was="running" if busy else "",
                        status=q["status"] if busy else "done" if code == 0 else "failed",
                        result="\n".join((lines + ["cut off: the worker was stopped"] * (code is None))[-6:]))
        except (KeyError, ValueError, RuntimeError, OSError) as e:  # undone meanwhile, or the state is held: the worker goes on
            echo(f"{q['id']}: how it ended is not written down: {e}")
    return code


def users_own(name: str) -> bool:
    """Only the user's own yes may run it from the queue, not auto_approve and not a session's deck approve: it says
    confirm or two_key, the user took it off the menu (86, Lent), or it is not on this machine, so nobody can tell."""
    spec, cfg = all_strings().get(name) or {"confirm": True}, store.config()
    return bool(spec.get("confirm") or spec.get("two_key") or (cfg.get("eighty_six") or {}).get(name)
                or store.now()[:10] <= ((cfg.get("lent") or {}).get(name) or ""))


def worker(once: bool = False, every: float = 20, echo=print) -> None:
    """Run approved queue items that may run on this host. Max's desktop runs this (or the dashboard does it)."""
    told = set()
    while True:
        auto = store.config().get("auto_approve", [])
        core.sync()
        end_cut_off()
        s = core.state()
        strings = all_strings()
        for q in list(s["queue"]):
            name = core.queued(q)[0]
            spec = strings.get(name)
            if not spec:
                continue
            go = q["status"] == "approved" or (q["status"] == "waiting" and name in auto and not users_own(name))
            if not go or spec.get("where", "any") not in ("any", here()):
                continue
            why = claim(q)  # the list is as old as the strings already run from it: a drop since then stands
            if why:
                if why not in told:  # one that waits (a lock, a canary) is looked at every time, and said once
                    echo(why)
                told.add(why)
                continue
            run_queued(q, f"queue {q['id']}", echo)
        if once:
            return
        time.sleep(every)


DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


STERILE = re.compile(r"push|release|deploy|publish|ship", re.I)


def _sterile_file(sid8: str) -> str:
    return os.path.join(store.home(), "sterile", re.sub(r"[^\w-]", "_", sid8))


def sterile(sid: str) -> bool:
    """Sterile cockpit (#13): this session runs a push or release string now, so Deck sends it no recall or card
    deltas. A marker older than an hour is a crash's leftover, not a run."""
    try:
        return bool(sid) and time.time() - os.path.getmtime(_sterile_file(sid[:8])) < 3600
    except OSError:
        return False


def _sterile_on(name: str, spec: dict) -> str:
    """The marker for a sterile string (`sterile = true`, or a push/release name unless `sterile = false`)."""
    sid8 = _sid8()
    if not sid8 or not spec.get("sterile", bool(STERILE.search(name))):
        return ""
    p = _sterile_file(sid8)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    pathlib.Path(p).touch()
    return p


def _sid8() -> str:
    return (os.environ.get("CLAUDE_CODE_SESSION_ID") or os.environ.get("DECK_SESSION") or "")[:8]


def lent_or_sabbath(name: str, yes: bool, count: bool = True) -> str:
    """Lent: a string given up until a date (asks are counted, to see if anyone needs it). Sabbath: a day of the
    week no session runs strings. Both are Max's switches; Max runs through them with --yes (Lent) or at all
    (Sabbath). count: this is an ask, not a rehearsal."""
    cfg = store.config()
    until = (cfg.get("lent") or {}).get(name)
    if until and store.now()[:10] <= until and not yes:
        if not count:
            return f"{name} is given up for Lent until {until}. The user: --yes runs it"
        try:
            with open(os.path.join(store.home(), "lent.jsonl"), "a", encoding="utf-8") as f:
                f.write(json.dumps({"t": store.now(), "string": name, "by": "claude " + _sid8() if is_agent() else "max"}) + "\n")
        except OSError:
            pass
        return f"{name} is given up for Lent until {until}; this ask is counted (deck lent). The user: --yes runs it"
    day = str(cfg.get("sabbath") or "").lower()
    if day and is_agent() and DAYS[time.localtime().tm_wday] == day:
        return f"sabbath: no session runs strings on {day.title()}; read, take notes, or ask the user"
    return ""


def lent_asks() -> dict:
    out: dict = {}
    try:
        with open(os.path.join(store.home(), "lent.jsonl"), encoding="utf-8") as f:
            for ln in f:
                try:
                    n = json.loads(ln)["string"]
                except (ValueError, KeyError):
                    continue
                out[n] = out.get(n, 0) + 1
    except OSError:
        pass
    return out


def quorum_check(name: str) -> str:
    """Quorum sensing: when N different sessions failed this string since its last pass, pull the andon."""
    n = int(store.config().get("quorum", 0) or 0)
    if n < 2:
        return ""
    s = core.state()
    if s.get("andon") and not s["andon"].get("by"):  # one that its puller may take back is not yet the user's to clear
        return ""
    who = set()
    for r in reversed([r for r in s.get("runs", []) if r.get("string") == name]):
        if r.get("ok"):
            break
        if r.get("sid"):
            who.add(r["sid"])
    if len(who) < n:
        return ""
    core.change("andon_pull", who="deck quorum", text=f"{len(who)} sessions failed {name} since its last pass")
    return f"quorum: {len(who)} sessions failed {name}; the andon is pulled (the user: deck andon clear)"

