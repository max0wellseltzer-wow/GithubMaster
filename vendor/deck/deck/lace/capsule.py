"""capsule: Bash sequences that sessions keep typing by hand become proposed Deck strings, mined from real runs.

What it removes: the 2-6 turns a session spends typing a routine it has typed before (add, commit, push; pull, test,
build). The strings are compiled from OBSERVED successful runs, never from a description (SkillCache, arXiv
2611.10022: skills compiled from a run cut repeat tokens by 81%; Agent Workflow Memory, Wang et al. 2024,
arXiv 2409.07429: rule-based workflow induction matched LM induction). A sequence counts when the same shape of
consecutive, all-succeeded Bash commands appears in at least `--min` sessions; arguments that vary (branches, paths,
numbers, quoted messages) become {SLOTS} that `deck run NAME SLOT=value` fills.

Hooks: post_tool and post_fail only log (DECK_HOME/lace/calls.jsonl via common.log_call, and the raw Bash text with
its repo in lace/capsule_cmds.jsonl). They never answer the model.
CLI: `deck lace capsule mine [--min 3]` writes DECK_HOME/lace/proposed/NAME.toml; `list`; `install NAME` copies
one into DECK_HOME/strings/, and refuses when a Claude session runs it: strings are Max's.
Escape: nothing to get past; a proposal does nothing until Max installs it.
Risk: a mined string can bake in a step that only made sense in those sessions; Max reads it before installing.
"""
import json
import os
import re
import shutil
import time
from collections import defaultdict

from . import common, home, path

NAME = "capsule"
ABOUT = "logs tool calls; mines repeated successful Bash sequences into proposed Deck strings that the user installs"
CMDS = "capsule_cmds.jsonl"
GAP_S = 1800  # two commands further apart than this are not one routine


# ---- logging (also used by reflex when capsule is off) ----

def _top_for(sid: str, cwd: str) -> str:
    """The repo root of cwd, remembered per session so a call costs at most one git run per new folder."""
    if not cwd:
        return ""
    s = common.sess_load(sid, NAME)
    tops = s.get("tops") or {}
    if cwd not in tops:
        tops[cwd] = common.root(cwd) if os.path.isdir(cwd) else ""
        s["tops"] = tops
        common.sess_save(sid, NAME, s)
    return tops[cwd]


def record(ev, ok: bool) -> None:
    if not ev.tool:
        return
    common.log_call(ev.sid, ev.tool, ev.inp, ok)
    if ev.tool not in ("Bash", "PowerShell"):
        return
    cmd = ev.cmd.strip()
    if not cmd:
        return
    wd = common.cwd_of(cmd, ev.cwd)
    row = {"t": round(time.time(), 2), "sid": ev.sid[:12], "cwd": ev.cwd, "top": _top_for(ev.sid, wd),
           "cmd": cmd[:2000], "s": common.shape(ev.tool, ev.inp), "ok": ok}
    try:
        with open(path(CMDS), "a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
    except OSError:
        pass


def post_tool(ev):
    record(ev, True)
    return None


def post_fail(ev):
    record(ev, False)
    return None


def read_rows(name: str, max_bytes: int = 8_000_000) -> list:
    """The last max_bytes of a lace .jsonl, parsed."""
    p = path(name)
    try:
        with open(p, "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - max_bytes))
            raw = f.read().decode("utf-8", "replace")
    except OSError:
        return []
    lines = raw.splitlines()
    if size > max_bytes and lines:
        lines = lines[1:]  # the first line is cut
    out = []
    for ln in lines:
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if isinstance(r, dict):
            out.append(r)
    return out


# ---- abstraction: a command with its varying arguments as typed slots ----

TOKEN = re.compile(r"\"(?:[^\"\\]|\\.)*\"|'[^']*'|\S+")
BRANCH_AFTER = re.compile(r"^(?:checkout|switch|-b|-B|-c|-C|origin|upstream|branch|-d|-D|--set-upstream-to)$")


def _kind(tok: str, prev: str, in_git: bool) -> str:
    if tok[:1] in "\"'" and len(tok) >= 2:
        return "MSG"
    if re.fullmatch(r"-?\d+(?:\.\d+)?", tok):
        return "N"
    if tok.startswith("-"):
        return ""
    if in_git and BRANCH_AFTER.match(prev) and re.fullmatch(r"[\w./-]+", tok) and tok not in ("origin", "upstream"):
        return "BRANCH"
    if re.search(r"[\\/]", tok) or re.fullmatch(r"[\w.-]+\.[A-Za-z0-9]{1,5}", tok):
        return "PATH"
    return ""


def abstract(cmd: str) -> tuple:
    """(template with typed holes, [values]) e.g. git commit -m "fix x" -> ('git commit -m {MSG}', ['"fix x"'])."""
    toks = TOKEN.findall(cmd)
    out, vals = [], []
    for i, t in enumerate(toks):
        prev = toks[i - 1] if i else ""
        in_git = bool(toks) and toks[0] == "git" or "git" in toks[:i]
        k = _kind(t, prev, in_git)
        if k:
            out.append("{" + k + "}")
            vals.append(t)
        else:
            out.append(t)
    return " ".join(out), vals


def _sessions() -> dict:
    """sid -> [rows] of Bash commands, oldest first."""
    by = defaultdict(list)
    for r in read_rows(CMDS):
        if r.get("cmd") and r.get("sid"):
            by[r["sid"]].append(r)
    for rows in by.values():
        rows.sort(key=lambda r: r.get("t", 0))
    return by


def mine(min_sessions: int = 3, lo: int = 2, hi: int = 6) -> list:
    """Recurring sequences: [{"key", "templates", "occ": [(sid, [rows])], "sessions"}], longest and widest first."""
    found = defaultdict(dict)  # key -> sid -> rows (first occurrence in that session)
    for sid, rows in _sessions().items():
        for i in range(len(rows)):
            for n in range(lo, hi + 1):
                seq = rows[i:i + n]
                if len(seq) < n:
                    break
                if not all(r.get("ok") for r in seq):
                    break
                if any(seq[j + 1].get("t", 0) - seq[j].get("t", 0) > GAP_S for j in range(n - 1)):
                    break
                tpl = tuple(abstract(r["cmd"])[0] for r in seq)
                if len(set(tpl)) == 1:
                    continue  # one command over and over is a loop, not a routine
                found[tpl].setdefault(sid, seq)
    good = [{"templates": k, "occ": list(v.items()), "sessions": len(v)} for k, v in found.items()
            if len(v) >= min_sessions]
    good.sort(key=lambda g: (-len(g["templates"]), -g["sessions"]))
    keep = []
    for g in good:  # a shorter sequence inside a kept longer one with as much support says nothing new
        t = g["templates"]
        if any(g["sessions"] <= k["sessions"] and _inside(t, k["templates"]) for k in keep):
            continue
        keep.append(g)
    return keep


def _inside(a: tuple, b: tuple) -> bool:
    return any(b[i:i + len(a)] == a for i in range(len(b) - len(a) + 1))


def _fill(g: dict) -> tuple:
    """Steps with slots that vary across occurrences named {BRANCH}, {MSG2}...; slots that never vary stay literal."""
    occs = [[abstract(r["cmd"])[1] for r in rows] for _, rows in g["occ"]]
    names: dict = {}
    used = defaultdict(int)
    steps = []
    for si, tpl in enumerate(g["templates"]):
        parts = re.split(r"(\{[A-Z]+\})", tpl)
        out, k = [], 0
        for p in parts:
            m = re.fullmatch(r"\{([A-Z]+)\}", p)
            if not m:
                out.append(p)
                continue
            seen = tuple(o[si][k] for o in occs)
            k += 1
            if len(set(seen)) == 1:
                out.append(seen[0])
                continue
            if seen not in names:  # the same values in two places are one slot
                used[m.group(1)] += 1
                names[seen] = m.group(1) + (str(used[m.group(1)]) if used[m.group(1)] > 1 else "")
            nm = names[seen]
            quoted = all(v[:1] in "\"'" for v in seen)
            out.append(f'"{{{nm}}}"' if quoted else "{" + nm + "}")
        steps.append("".join(out))
    return steps, sorted(set(names.values()))


def _name(steps: list) -> str:
    words = []
    for s in steps:
        w = [x for x in re.findall(r"[A-Za-z][\w-]*", s) if not x.isupper()][:2]
        words.append("-".join(w[:2]) if w and w[0] in ("git", "gh", "npm", "cargo", "go", "deck", "python",
                                                        "python3") else (w[0] if w else "step"))
    n = re.sub(r"[^\w-]+", "-", "+".join(words).lower()).strip("-")
    return n[:60] or "routine"


def toml_of(g: dict) -> tuple:
    steps, slots = _fill(g)
    name = _name(steps)
    tops = {rows[0].get("top") for _, rows in g["occ"]}
    dates = sorted({time.strftime("%Y-%m-%d", time.localtime(rows[0].get("t", 0))) for _, rows in g["occ"]})
    lines = [f"# proposed by deck lace capsule from {g['sessions']} sessions that ran these steps, all succeeding",
             f"# sessions: {', '.join(s for s, _ in g['occ'][:8])}",
             f"# dates: {', '.join(dates)}"]
    if slots:
        lines.append(f"# fill: deck run {name} " + " ".join(f"{s}=..." for s in slots))
    lines.append(f"about = {json.dumps('Mined routine: ' + ' ; '.join(steps)[:150])}")
    if len(tops) == 1 and next(iter(tops)):
        lines.append(f"cwd = {json.dumps(next(iter(tops)))}")
    lines.append("steps = [" + ", ".join(json.dumps(s) for s in steps) + "]")
    return name, "\n".join(lines) + "\n"


def _proposed_dir() -> str:
    return os.path.dirname(path("proposed", "x"))


def is_claude() -> bool:
    return os.environ.get("CLAUDECODE") == "1" and os.environ.get("DECK_HUMAN") != "1"


def cli(args: list) -> int:
    args = list(args)
    sub = args.pop(0) if args else "list"
    if sub == "mine":
        n = 3
        if "--min" in args:
            i = args.index("--min")
            try:
                n = max(1, int(args[i + 1]))
            except (IndexError, ValueError):
                print("usage: deck lace capsule mine [--min 3]")
                return 2
        got = mine(n)
        names = []
        for g in got:
            name, text = toml_of(g)
            base, k = name, 2
            while name in names:
                name, k = f"{base}-{k}", k + 1
            with open(os.path.join(_proposed_dir(), name + ".toml"), "w", encoding="utf-8") as f:
                f.write(text)
            names.append(name)
            print(f"  {name}: {g['sessions']} sessions, {len(g['templates'])} steps")
        if not names:
            print(f"no Bash sequence recurred in {n}+ sessions yet ({len(_sessions())} sessions logged)")
            return 0
        print(f"proposed {len(names)} strings; the user installs one with: deck lace capsule install NAME")
        return 0
    if sub == "list":
        d = _proposed_dir()
        names = sorted(f[:-5] for f in os.listdir(d) if f.endswith(".toml"))
        inst = os.path.join(home(), "strings")
        for nm in names:
            done = os.path.exists(os.path.join(inst, nm + ".toml"))
            print(f"  {nm}{'  (installed)' if done else ''}")
        print(f"{len(names)} proposed in {d}" if names else "nothing proposed; run: deck lace capsule mine")
        return 0
    if sub == "install":
        if not args:
            print("usage: deck lace capsule install NAME")
            return 2
        if is_claude():
            print("refused: strings are the user's. The user runs this at their own terminal: deck lace capsule install " + args[0])
            return 1
        src = os.path.join(_proposed_dir(), args[0] + ".toml")
        if not os.path.isfile(src):
            print(f"no proposal named {args[0]}; see: deck lace capsule list")
            return 1
        d = os.path.join(home(), "strings")
        os.makedirs(d, exist_ok=True)
        dst = os.path.join(d, args[0] + ".toml")
        if os.path.exists(dst) and "--force" not in args:
            print(f"{dst} already exists; --force replaces it")
            return 1
        shutil.copyfile(src, dst)
        print(f"installed {dst}; run it with: deck run {args[0]}")
        return 0
    print("usage: deck lace capsule mine [--min 3] | list | install NAME")
    return 2
