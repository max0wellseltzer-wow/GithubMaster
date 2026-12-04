"""synapse: what fires together. A sparse table learned from past Claude Code transcripts, no model: prompt words -> the
files and commands that sessions then used. Standard library only.

    python -I -B synapse.py learn   [paths...]                 learn from transcripts; prints episodes, terms, targets
    python -I -B synapse.py ask     "<prompt>" [-k 3] [--json]  the targets this prompt's words lead to (exit 1, no output: none; exit 2: no or broken table)
    python -I -B synapse.py replay  [paths...] [-k 3]           predict each episode from EARLIER ones only; prints hit@k
    python -I -B synapse.py reflexes [paths...]                 prompts always answered by one read-only command (printed only)
    python -I -B synapse.py --selftest

Transcript: a .jsonl under ~/.claude/projects/<folder>/ (also subagents/**); `learn` with no path reads this repo's
folder there. Episode: one real user prompt (not a tool_result, not a meta line) and every tool call up to the next one.
Targets of an episode: each file used (relative to the repo folder when under the session's cwd and the repo, else kept absolute; the repo folder
stands in for a cwd the transcript line does not give),
weight 3 if edited or written, else 1 (read or searched; a Grep/Glob `path` counts only when it ends in an extension,
which is how a file is told from a folder here: `Makefile` is missed); each Bash
command's head (its first two words, a leading `cd ...` skipped), weight 1, written "$ git status".
Terms of a prompt: lowercase words of 3 to 40 letters and path-like tokens (and a path's file name) from tokens of at
most 200 characters (a longer unbroken run is a blob, not a term), minus a small stop list, at most 40. Learning is Hebbian, by count: w[term][target] += weight, df[term] += 1, n += 1 per episode.
Score of a target for a prompt = sum over its terms of idf(term) * w[term][target], idf = log((n+1)/(df+1)), divided by
sqrt(1 + total weight of the target), so a file every prompt touches does not always win. A target is offered only when
it was seen in at least LAW_AT = 3 episodes (assay's threshold: a habit, not a one-off), `ask` only when the file still
exists (a file, not a folder), and only at a score of FLOOR or more (chosen, not tuned).
The table is one JSON file, synapse.json, in the git COMMON folder (`git rev-parse --git-common-dir`): never tracked,
shared by every worktree of the repo. `learn` rebuilds it whole from the transcripts, so it is safe to run twice.
`replay` walks episodes in time order, scores each from the table of the earlier ones, then learns it. It prints the
episodes scored, hit@k (an offered target was really touched), the same not counting targets that over half the
EARLIER episodes touched (at least LAW_AT of them; those hit anyway; counted from the past only), the share with no offer, and the search calls (Grep, Glob, ls, find, rg, grep) made
before the first hit target was touched: the turns a right card could remove. Like `ask`, it offers a file only if it exists now: an episode whose learned files are all gone counts as "no offer".
`reflexes` calls a command read-only by an ALLOW list, never a ban list: a known head (ls, cat, git log, ...), no
shell operator, at most 4,000 characters, and every option one that head is listed with; anything else is not offered.
Why: a session that is not told where past sessions like this one went searches for it first.
Learned on this machine's transcripts only; it names what was touched, not why. Cost every session: nothing at start,
no hook; it runs when a rule or a person calls it. Not measured on the bench: no token saving is claimed, and no hit@k
on real transcripts is claimed here: run `replay` and read its number.
"""

import argparse
import atexit
import json
import math
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path

LAW_AT = 3                     # assay's threshold: seen in this many episodes is a habit, fewer is a one-off
FLOOR = 0.1                    # lowest score offered by `ask`: chosen, not tuned
MAX_TERMS = 40
MAX_TOKEN, MAX_WORD = 200, 40  # a longer unbroken token or word is a blob (base64, a log line), not a term
STORE = "synapse.json"
MAX_COUNT = 10 ** 12           # no real count or weight is near this; a bigger one in the store is damage (NaN fails it too)
EDIT_TOOLS = {"Edit": "file_path", "Write": "file_path", "MultiEdit": "file_path", "NotebookEdit": "notebook_path"}
READ_TOOLS = {"Read": "file_path", "Grep": "path", "Glob": "path"}
SEARCH_BASH = {"ls", "find", "rg", "grep"}
MAX_COMMAND = 4000             # a longer Bash command is read up to here for its head and is never a reflex candidate
# What a read-only command may carry: (letters allowed in a short cluster such as -la, patterns for whole option
# words). An option that is on no list is a refusal. So a new spelling of a writing option (file --comp, tail --f,
# rg --pre) cannot slip through: three attack rounds each found one more spelling a list of BAD options had missed.
# Not date (it sets the clock) and not tree (-o writes). Words that are not options (paths, patterns) are free.
_N = r"\d+"
READ_ONLY = {
    "ls": ("1AFRSXadhlrt", ("--all", "--almost-all", "--human-readable", "--recursive", "--reverse", "--directory", r"--color(=\w+)?")),
    "cat": ("AEnbsTv", ()), "pwd": ("LP", ()), "wc": ("clmwL", ()), "which": ("a", ()), "whoami": ("", ()),
    "head": ("qv", ("-n", "-c", "-" + _N, "-n" + _N, "-c" + _N)), "tail": ("qv", ("-n", "-c", "-" + _N, r"-n\+?" + _N, r"-c\+?" + _N)),
    "df": ("HTahikm", ()), "du": ("achkms", ("-d", "-d" + _N, "--max-depth=" + _N)), "uname": ("amnoprsv", ()),
    "stat": ("Lt", ("-c", "--format=.*", "--printf=.*")), "file": ("Lbhikz", ("--brief", "--mime", "--mime-type", "--mime-encoding")),
    "echo": ("Een", ()), "ps": ("AFaeflux", ()),
    "find": ("HLP", ("-name", "-iname", "-path", "-ipath", "-type", "-maxdepth", "-mindepth", "-newer", "-mtime", "-mmin", "-size",
                     "-empty", "-not", "-o", "-a", "-print", "-print0", "-prune")),
    "grep": ("EFHIRchilnorsvwx", ("-e", "-[ABCm]" + f"({_N})?", r"--include=.*", r"--exclude=.*", r"--exclude-dir=.*", r"--color(=\w+)?")),
    "rg": ("FHNSUcilnsuvw", ("-e", "-g", "-t", "-[ABCm]" + f"({_N})?", r"--glob(=.*)?", r"--type(=\w+)?", "--files", "--hidden", "--no-ignore",
                             r"--max-count(=\d+)?")),
}
READ_ONLY_GIT = {"status", "log", "diff", "branch", "show", "remote", "rev-parse", "describe", "blame"}
GIT_OPTION = re.compile(r"-[abnprsvwM]|-vv|-n?\d+|--(stat|shortstat|numstat|oneline|short|porcelain|name-only|name-status|cached|staged|graph|all|"
                        r"decorate|abbrev-ref|show-toplevel|show-current|list|remotes|verbose|follow|tags|always|dirty|word-diff|no-color|"
                        r"since=.*|until=.*|author=.*|format=.*|pretty=.*|max-count=\d+|abbrev(=\d+)?)")
SKIP_PROMPT = ("<local-command", "[Request interrupted", "Caveat:", "<system-reminder")
STOP = set("the and for that this with you your are was were has have had not but all can any from into out our its what "
           "when how why who they them then than there here will would should could just also now get got let use using "
           "please make made want need like see look about over under more some one two".split())
WORD = re.compile(r"[a-z]{3,}")
PATHLIKE = re.compile(r"[\w\-]+(?:[/.][\w\-]+)+")


# ---------------------------------------------------------------- reading transcripts

def git(*args, cwd=None) -> str:
    done = subprocess.run(["git", *args], cwd=cwd, capture_output=True, encoding="utf-8")
    return done.stdout.strip() if done.returncode == 0 else ""


def repo_root(cwd=None) -> Path:
    return Path(git("rev-parse", "--show-toplevel", cwd=cwd) or cwd or Path.cwd()).resolve()


def store_path(cwd=None) -> Path:
    common = git("rev-parse", "--git-common-dir", cwd=cwd)
    if not common:
        raise SystemExit("synapse: not in a git repo; pass --store FILE")
    return (Path(cwd or Path.cwd()) / common).resolve() / STORE


def default_folder(root: Path) -> Path:
    """Claude Code names a project's folder after its path, every character that is not a letter or digit as '-'."""
    return Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(root))


def transcripts_in(paths) -> list:
    found = []
    for p in map(Path, paths):
        found += sorted(f for f in p.rglob("*.jsonl") if f.is_file()) if p.is_dir() else [p] * p.is_file()
    return found            # regular files only: a pipe would hang the read, a device would never end


def terms_of(prompt: str) -> list:
    text, out = prompt.lower(), []
    for token in text.split():               # token by token: the path pattern backtracks quadratically on one long run
        if len(token) <= MAX_TOKEN and ("/" in token or "." in token):
            for m in PATHLIKE.finditer(token):
                if re.search("[a-z]", m.group()):
                    out += [m.group()] + [m.group().rsplit("/", 1)[-1]] * ("/" in m.group())
    out += [w for w in WORD.findall(text) if len(w) <= MAX_WORD]
    seen, kept = set(), []
    for t in out:
        if t not in STOP and t not in seen:
            seen.add(t)
            kept.append(t)
    return kept[:MAX_TERMS]


def bash_head(command: str) -> str:
    """First two words of the first command that is not a `cd`, skipping leading NAME=value words. Only the first
    MAX_COMMAND characters are read; a head that holds a control character (a terminal escape) is no head."""
    for part in re.split(r"&&|\|\||;|\||\n", command[:MAX_COMMAND]):
        words = part.split()
        skip = 0
        while skip < len(words) and re.match(r"^\w+=", words[skip]):
            skip += 1
        if skip < len(words) and words[skip] != "cd":
            head = " ".join(words[skip:skip + 2])
            return head if head.isprintable() else ""
    return ""


def is_search(name: str, inp: dict) -> bool:
    if name in ("Grep", "Glob"):
        return True
    command = inp.get("command")
    head = bash_head(command) if name == "Bash" and isinstance(command, str) else ""
    return bool(head) and head.split()[0] in SEARCH_BASH


GIT_PLAIN = {"branch": {"-a", "-r", "-v", "-vv", "--all", "--remotes", "--list", "--show-current"}, "remote": {"-v", "--verbose"}}


def _option_ok(head: str, word: str) -> bool:
    letters, patterns = READ_ONLY[head]
    if len(word) > 1 and not word.startswith("--") and all(c in letters for c in word[1:]):
        return True
    return any(re.fullmatch(pat, word) for pat in patterns)


def read_only_head(command: str) -> str:
    """The head of a command that is read-only as a WHOLE, else ''. Refused: a redirect, a substitution ($ or backtick or
    <( )), a background `&`, a NAME=value prefix, a command over MAX_COMMAND characters, a command that is not in
    READ_ONLY, and any option word that is not on that command's list (so a writing option is refused in every
    spelling); `git branch NAME`, `git remote add`. Quotes and backslashes are dropped from words first, as the
    shell would."""
    if len(command) > MAX_COMMAND or re.search(r"[>$`]|<\(", command):
        return ""
    parts = [[re.sub(r"['\"\\]", "", w) for w in p.split()] for p in re.split(r"&|\|\||;|\||\n", command) if p.split()]
    parts = [p for p in parts if p[0] != "cd"]
    if not parts:
        return ""
    for words in parts:
        head, rest = words[0], words[1:]
        if head == "git":
            ok = bool(rest) and rest[0] in READ_ONLY_GIT and all(GIT_OPTION.fullmatch(w) for w in rest[1:] if w.startswith("-"))
            ok = ok and (rest[0] not in GIT_PLAIN or all(w in GIT_PLAIN[rest[0]] for w in rest[1:]))
        else:
            ok = head in READ_ONLY and all(_option_ok(head, w) for w in rest if w.startswith("-"))
        if not ok:
            return ""
    return bash_head(command)



def relative(path: str, bases: tuple) -> str:
    """bases = (cwd, root). Repo-relative (to root) only when the path is under the session's cwd and under the repo; else
    the normalised absolute path, unchanged."""
    path = posixpath.normpath(path)
    cwd, root = (posixpath.normpath(str(b)) for b in bases)
    under = lambda p, base: p == base or p.startswith(base.rstrip("/") + "/")  # noqa: E731
    return posixpath.relpath(path, root) if under(path, cwd) and under(path, root) else path


def prompt_of(event: dict):
    """The text of a real user prompt, else None (assistant lines, tool results, meta lines, empty ones)."""
    if event.get("type") != "user" or event.get("isMeta"):
        return None
    message = event.get("message")
    body = message.get("content") if isinstance(message, dict) else None
    if isinstance(body, list):
        if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in body):
            return None
        body = "\n".join(str(b.get("text", "")) for b in body if isinstance(b, dict) and b.get("type") == "text")
    if not isinstance(body, str) or not body.strip() or body.lstrip().startswith(SKIP_PROMPT):
        return None
    return body


def when_of(event: dict, fallback: float) -> float:
    try:
        return datetime.fromisoformat(str(event["timestamp"]).replace("Z", "+00:00")).timestamp()
    except (KeyError, ValueError):
        return fallback


def calls_of(event: dict, bases: tuple) -> list:
    """[(is_search, {target: weight})] for each tool_use block of an assistant line."""
    message = event.get("message")
    body = message.get("content") if isinstance(message, dict) else None
    out = []
    for block in body if event.get("type") == "assistant" and isinstance(body, list) else []:
        if not (isinstance(block, dict) and block.get("type") == "tool_use" and isinstance(block.get("input"), dict)):
            continue
        name, inp, got = str(block.get("name", "")), block["input"], {}
        key, weight = (EDIT_TOOLS.get(name), 3) if name in EDIT_TOOLS else (READ_TOOLS.get(name), 1)
        path = inp.get(key) if key else None
        if isinstance(path, str) and path and (name not in ("Grep", "Glob") or posixpath.splitext(path)[1]):
            got[relative(path, bases)] = weight
        if name == "Bash" and isinstance(inp.get("command"), str) and bash_head(inp["command"]):
            got["$ " + bash_head(inp["command"])] = 1
        out.append((is_search(name, inp), got))
    return out


def commands_of(event: dict) -> list:
    """The Bash command strings of an assistant line's tool_use blocks (the whole command, not its head)."""
    message = event.get("message")
    body = message.get("content") if isinstance(message, dict) else None
    return [b["input"]["command"] for b in (body if event.get("type") == "assistant" and isinstance(body, list) else [])
            if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Bash" and isinstance(b.get("input"), dict)
            and isinstance(b["input"].get("command"), str)]


MAX_LINE = 8 * 1024 * 1024     # a longer transcript line is skipped whole (a pasted file, an image); memory stays bounded


def _lines(fh):
    """The file's lines as text, cut at "\n" only. A line over MAX_LINE is dropped, however long it is."""
    with fh:
        while True:
            raw = fh.readline(MAX_LINE + 1)
            if not raw:
                return
            if len(raw) > MAX_LINE and not raw.endswith(b"\n"):
                while raw and not raw.endswith(b"\n"):       # read on to the end of this line, keeping nothing
                    raw = fh.readline(MAX_LINE)
                continue
            yield raw.decode("utf-8", errors="replace")


def episodes_of(paths, root: Path) -> list:
    """Episodes in time order: dicts with prompt, terms, targets {target: weight}, calls [(is_search, {target: w})]."""
    eps = []
    for order, path in enumerate(paths):
        try:
            mtime = Path(path).stat().st_mtime
            fh = open(path, "rb")                 # line by line, split on "\n" ONLY: str.splitlines() also cuts at U+2028,
        except OSError:                           # U+2029 and U+0085, which Claude Code writes raw inside a prompt
            continue
        cur = None
        for i, raw in enumerate(_lines(fh)):
            try:
                event = json.loads(raw)
            except (ValueError, RecursionError):  # not JSON, or nested too deep to read: not a row
                continue
            if not isinstance(event, dict):
                continue
            text = prompt_of(event)
            if text is not None:
                cwd = event.get("cwd")
                cur = {"prompt": text, "terms": terms_of(text), "targets": {}, "calls": [], "cmds": [], "key": (when_of(event, mtime), order, i),
                       "bases": (Path(cwd) if isinstance(cwd, str) and cwd else root, root)}
                eps.append(cur)
            elif cur is not None:
                cur["cmds"] += commands_of(event)
                for search, got in calls_of(event, cur["bases"]):
                    cur["calls"].append((search, got))
                    for target, weight in got.items():
                        cur["targets"][target] = max(cur["targets"].get(target, 0), weight)
    return sorted(eps, key=lambda e: e["key"])


# ---------------------------------------------------------------- the table

def _is_file(path: Path) -> bool:
    try:
        return path.is_file()
    except (OSError, ValueError):          # a name too long for the system, a NUL in it: not a file
        return False


class Table:
    def __init__(self, data=None):
        data = data or {}
        self.n = data.get("n", 0)
        self.df = Counter(data.get("df", {}))
        self.w = {t: Counter(c) for t, c in data.get("w", {}).items()}
        self.tw = Counter(data.get("tw", {}))
        self.seen = Counter(data.get("seen", {}))

    def learn(self, ep: dict) -> None:
        self.n += 1
        for term in ep["terms"]:
            self.df[term] += 1
        for target, weight in ep["targets"].items():
            self.tw[target] += weight
            self.seen[target] += 1
            for term in ep["terms"]:
                self.w.setdefault(term, Counter())[target] += weight

    def ask(self, terms: list, k: int, root=None, floor=FLOOR) -> list:
        """[(score, target)] best first. root: offer a file only when it still exists there (None: do not check)."""
        scores = Counter()
        for term in dict.fromkeys(terms):
            idf = math.log((self.n + 1) / (self.df[term] + 1))
            for target, weight in self.w.get(term, {}).items():
                scores[target] += idf * weight
        out = []
        for target, raw in scores.items():
            score = raw / math.sqrt(1 + self.tw[target])
            if self.seen[target] < LAW_AT or score < floor or not target.isprintable():   # a name with a terminal escape is never printed
                continue
            if root is not None and not target.startswith("$ ") and not _is_file(Path(root) / target):
                continue
            out.append((score, target))
        return sorted(out, key=lambda x: (-x[0], x[1]))[:k]

    def dump(self) -> dict:
        """Only targets seen LAW_AT times are kept: a one-off can never be offered."""
        keep = {t for t, c in self.seen.items() if c >= LAW_AT}
        w = {t: {g: v for g, v in c.items() if g in keep} for t, c in self.w.items()}
        return {"version": 1, "law_at": LAW_AT, "n": self.n, "df": dict(self.df), "w": {t: c for t, c in w.items() if c},
                "tw": {t: v for t, v in self.tw.items() if t in keep}, "seen": {t: v for t, v in self.seen.items() if t in keep}}


def save(table: Table, path: Path) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        handle, name = tempfile.mkstemp(dir=path.parent, prefix="synapse-", suffix=".tmp")     # a new file, never through a link
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as out:
                out.write(json.dumps(table.dump(), sort_keys=True))
            os.replace(name, path)
        except OSError:
            Path(name).unlink(missing_ok=True)
            raise
    except OSError as err:
        raise SystemExit(f"synapse: cannot write the table at {path} ({err})")


def load(path: Path) -> Table:
    if not path.is_file():
        raise SystemExit(f"synapse: no table at {path}; run: synapse.py learn")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        num = lambda m: isinstance(m, dict) and all(type(v) in (int, float) and 0 <= v <= MAX_COUNT for v in m.values())  # noqa: E731
        if not (isinstance(data, dict) and type(data.get("n", 0)) is int and 0 <= data.get("n", 0) <= MAX_COUNT and all(num(data.get(k, {})) for k in ("df", "tw", "seen"))
                and isinstance(data.get("w", {}), dict) and all(num(c) for c in data.get("w", {}).values())):
            raise ValueError("not a synapse table")
        return Table(data)
    except (OSError, ValueError, RecursionError) as err:
        raise SystemExit(f"synapse: the table at {path} is unreadable ({str(err)[:80]}); run: synapse.py learn")


# ---------------------------------------------------------------- the commands

def do_learn(paths: list, root: Path, store: Path) -> str:
    files = transcripts_in(paths or [default_folder(root)])
    if not files:
        raise SystemExit(f"synapse: no transcripts under {paths or [default_folder(root)]}")
    table = Table()
    for ep in episodes_of(files, root):
        table.learn(ep)
    save(table, store)
    kept = sum(1 for c in table.seen.values() if c >= LAW_AT)
    return (f"{table.n} episodes, {len(table.df)} terms, {len(table.seen)} targets seen, {kept} kept "
            f"(seen in {LAW_AT}+ episodes), from {len(files)} transcripts: {store}")


def do_replay(paths: list, root: Path, k: int) -> list:
    files = transcripts_in(paths or [default_folder(root)])
    scored = [e for e in episodes_of(files, root)]
    if not scored:
        raise SystemExit("synapse: no episodes to replay")
    total = sum(1 for e in scored if e["targets"])
    touched, before = Counter(), 0                           # counted from EARLIER episodes only, like the prediction
    table, hit, hit_rare, none, calls, hit_eps = Table(), 0, 0, 0, 0, 0
    for ep in scored:
        if ep["targets"]:
            common = {t for t, c in touched.items() if c >= LAW_AT and 2 * c > before}
            offered = [t for _, t in table.ask(ep["terms"], k, root)]
            right = [t for t in offered if t in ep["targets"]]
            hit += bool(right)
            hit_rare += any(t not in common for t in right)
            none += not offered
            if right:
                hit_eps += 1
                first = next(i for i, (_, got) in enumerate(ep["calls"]) if any(t in got for t in right))
                calls += sum(1 for search, _ in ep["calls"][:first] if search)
            touched.update(list(ep["targets"]))            # a list: one per episode, not the weights
            before += 1
        table.learn(ep)
    pct = lambda x: f"{x / total:.3f}" if total else "n/a"  # noqa: E731
    return [f"episodes scored: {total} (of {len(scored)} with a prompt; {len(scored) - total} touched no file or command)",
            f"hit@{k}: {pct(hit)} ({hit}/{total})",
            f"hit@{k} not counting targets that over half the earlier episodes touched: {pct(hit_rare)} ({hit_rare}/{total}; {sum(1 for c in touched.values() if c >= LAW_AT and 2 * c > before)} such targets by the end)",
            f"no offer: {pct(none)} ({none}/{total})",
            f"search calls before the first hit target was touched: {calls} in {hit_eps} hit episodes"]


def do_reflexes(paths: list, root: Path) -> list:
    groups = Counter()
    for ep in episodes_of(transcripts_in(paths or [default_folder(root)]), root):
        if len(ep["calls"]) == 1 and len(ep["calls"][0][1]) == 1:
            (target,) = ep["calls"][0][1]
            if target.startswith("$ ") and len(ep["cmds"]) == 1 and read_only_head(ep["cmds"][0]) == target[2:]:   # the WHOLE command
                groups[(" ".join(ep["prompt"].lower().split())[:80], target)] += 1
    return [f"{c} x  {p!r} -> {t}" for (p, t), c in groups.most_common() if c >= LAW_AT]


def _count(text: str) -> int:
    if not text.isdigit() or int(text) < 1:
        raise argparse.ArgumentTypeError("-k is a whole number, 1 or more")
    return int(text)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--store", type=Path, help="the table file (default: synapse.json in the git common folder)")
    ap.add_argument("--root", type=Path, help="the repo folder (default: the git top level of the cwd)")
    sub = ap.add_subparsers(dest="do", required=True)
    for name in ("learn", "replay", "reflexes"):
        p = sub.add_parser(name)
        p.add_argument("paths", nargs="*")
        if name == "replay":
            p.add_argument("-k", type=_count, default=3)
    a_ = sub.add_parser("ask")
    a_.add_argument("prompt")
    a_.add_argument("-k", type=_count, default=3)
    a_.add_argument("--json", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    root = (a.root or repo_root()).resolve()
    if a.do == "learn":
        print(do_learn(a.paths, root, a.store or store_path()))
    elif a.do == "replay":
        print("\n".join(do_replay(a.paths, root, a.k)))
    elif a.do == "reflexes":
        out = do_reflexes(a.paths, root)
        print("\n".join(out) if out else f"no prompt was answered by one read-only command {LAW_AT}+ times")
    else:
        got = load(a.store or store_path()).ask(terms_of(a.prompt), a.k, root)
        if a.json:
            print(json.dumps([{"target": t, "score": round(s, 4)} for s, t in got])) if got else None
        else:
            for score, target in got:
                print(f"{score:.2f} {target}")
        return 0 if got else 1
    return 0


# ---------------------------------------------------------------- selftest

def selftest() -> int:
    bad = []
    tmp = Path(tempfile.mkdtemp()).resolve()
    atexit.register(shutil.rmtree, tmp, True)
    repo = tmp / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True, capture_output=True)
    for name in ("billing.py", "auth.py", "aaa_decoy.py", "rare.py"):         # ghost.py is never created: it "no longer exists"
        (repo / name).write_text("x = 1\n", encoding="utf-8")
    clock = [1_700_000_000]

    def episode(prompt, calls, as_blocks=False, meta=False, cwd=None):
        clock[0] += 60
        stamp = datetime.fromtimestamp(clock[0]).astimezone().isoformat()
        content = [{"type": "text", "text": prompt}] if as_blocks else prompt
        out = [{"type": "user", "timestamp": stamp, "cwd": str(cwd or repo), "message": {"content": content}}]
        if meta:
            out.append({"type": "user", "isMeta": True, "message": {"content": "meta line, not a prompt"}})
        for n, (name, inp) in enumerate(calls):
            out.append({"type": "assistant", "message": {"content": [{"type": "text", "text": "ok"}, {"type": "tool_use", "name": name, "input": inp}]}})
            out.append({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": str(n), "content": "fine"}]}})
        return out

    def write(folder: Path, name: str, events: list, junk=False) -> None:
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        text = "\n".join(json.dumps(e) for e in events) + "\n"
        (folder / name).write_text(text + "this line is not json\n" * junk + '{"type": "assist', encoding="utf-8")

    def edit(name, prompt, i):   # one Grep first, the decoy read, then the real edit
        return episode(prompt, [("Grep", {"pattern": "x", "path": str(repo)}), ("Edit", {"file_path": str(repo / "aaa_decoy.py"), "old_string": "a", "new_string": "b"}),
                                ("Edit", {"file_path": str(repo / name), "old_string": "a", "new_string": "b"})], as_blocks=i % 2, meta=i % 5 == 0)

    inv = ["fix the invoice total", "the invoice total is wrong", "invoice rounding bug", "recalculate invoice tax"]
    log = ["login redirect loop", "login fails after password reset", "login session expires early"]
    main_events, sub_events = [], []
    for i in range(50):                      # interleaved in time, split over two files (one under subagents/)
        (main_events if i % 2 else sub_events).extend(edit("billing.py", inv[i % 4], i))
        (sub_events if i % 2 else main_events).extend(edit("auth.py", log[i % 3], i))
    for i in range(2):
        main_events += episode("zebrafish migration notes", [("Edit", {"file_path": str(repo / "rare.py")})])
    for i in range(4):
        sub_events += episode("ghost cleanup", [("Grep", {"pattern": "x", "path": str(repo)}), ("Edit", {"file_path": str(repo / "ghost.py")})])
    corpus = tmp / "projects" / "folder"
    write(corpus, "a.jsonl", main_events, junk=True)
    write(corpus, "subagents/b.jsonl", sub_events)
    store = tmp / "table.json"
    base = [sys.executable, "-I", "-B", __file__]
    cli = lambda *args, cwd=repo: subprocess.run([*base, *args], cwd=cwd, capture_output=True, encoding="utf-8")  # noqa: E731
    with_store = lambda *args: cli("--store", str(store), "--root", str(repo), *args)  # noqa: E731

    learned = with_store("learn", str(corpus))
    bad += [f"learn failed: {learned.stderr.strip()}"] * (learned.returncode != 0)
    bad += [f"learn did not count 106 episodes (meta lines and tool results are not prompts): {learned.stdout!r}"] * (not learned.stdout.startswith("106 episodes,"))
    got = with_store("ask", "fix the invoice total").stdout.splitlines()
    bad += [f"fix the invoice total did not put billing.py first: {got}"] * (not got or not got[0].endswith(" billing.py"))
    bad += [f"auth.py was offered for an invoice prompt: {got}"] * any(g.endswith(" auth.py") for g in got)
    bad += [f"the decoy aaa_decoy.py (touched by every episode) ranked first: {got}"] * bool(got and got[0].endswith(" aaa_decoy.py"))
    both = with_store("ask", "login redirect loop", "-k", "1").stdout.splitlines()
    bad += [f"login redirect loop did not put auth.py first: {both}"] * (not both or not both[0].endswith(" auth.py"))
    as_json = json.loads(with_store("ask", "fix the invoice total", "--json").stdout or "[]")
    bad += [f"--json did not give billing.py first with a score: {as_json}"] * (not as_json or as_json[0].get("target") != "billing.py" or not as_json[0].get("score"))
    unseen = with_store("ask", "quokka xylophone zeppelin")
    bad += [f"a prompt of unseen words did not exit 1 with no output: {unseen.returncode} {unseen.stdout!r}"] * ((unseen.returncode, unseen.stdout) != (1, ""))
    rare = with_store("ask", "zebrafish migration notes")
    bad += [f"rare.py, seen in only 2 episodes, was offered: {rare.stdout!r}"] * ("rare.py" in rare.stdout)
    ghost = with_store("ask", "ghost cleanup")
    bad += [f"ghost.py, seen 4 times but deleted, was offered: {ghost.stdout!r}"] * ("ghost.py" in ghost.stdout)
    bad += ["a missing table did not exit 2"] * (cli("--store", str(tmp / "none.json"), "ask", "invoice").returncode != 2)

    replay = with_store("replay", str(corpus), "-k", "1").stdout
    num = lambda pattern: float((re.search(pattern, replay) or [0, -1])[1])  # noqa: E731
    bad += [f"replay: episodes scored is not 106: {replay!r}"] * (num(r"episodes scored: (\d+)") != 106)
    bad += [f"replay: hit@1 is not above 0.8: {replay!r}"] * (not num(r"hit@1: ([\d.]+)") > 0.8)
    bad += [f"replay: hit@1 not counting the decoy is not above 0.8: {replay!r}"] * (not num(r"hit@1 not counting targets that over half the earlier episodes touched: ([\d.]+)") > 0.8)
    bad += [f"replay: the decoy was not named the one target over half the episodes touch: {replay!r}"] * ("; 1 such targets by the end" not in replay)
    sc = re.search(r"search calls before the first hit target was touched: (\d+) in (\d+) hit episodes", replay)
    bad += [f"replay: one Grep before every hit should count as 1 each: {replay!r}"] * (not sc or int(sc[1]) != int(sc[2]) or int(sc[2]) == 0)

    def habit(folder: Path, times: int) -> Path:   # two habits, interleaved; each needs LAW_AT episodes before it can be offered
        ev = []
        for _ in range(times):
            ev += episode("fix the invoice total", [("Edit", {"file_path": str(repo / "billing.py")})])
            ev += episode("login redirect loop", [("Edit", {"file_path": str(repo / "auth.py")})])
        write(folder, "e.jsonl", ev)
        return folder
    three = with_store("replay", str(habit(tmp / "early", 3)), "-k", "1").stdout
    bad += [f"replay leaked the future: 3 episodes of each habit must give hit@1 0.000 and no offer 1.000: {three!r}"] * ("hit@1: 0.000 (0/6)" not in three or "no offer: 1.000 (6/6)" not in three)
    four = with_store("replay", str(habit(tmp / "four", 4)), "-k", "1").stdout
    bad += [f"replay: only the 4th episode of each habit should be a hit (2 of 8): {four!r}"] * ("hit@1: 0.250 (2/8)" not in four)

    reflex = tmp / "reflex"                  # reflexes: one read-only command, same prompt, 3+ times
    ev = []
    for _ in range(3):
        ev += episode(("where am i", "Where  am I", " WHERE AM I ")[_], [("Bash", {"command": "cd /x && pwd"})])
        ev += episode("what changed", [("Bash", {"command": "git status"}), ("Read", {"file_path": str(repo / "billing.py")})])
        ev += episode("tidy up", [("Bash", {"command": "rm -f junk.txt"})])
    for _ in range(2):
        ev += episode("show status", [("Bash", {"command": "git status"})])
    for prompt, command in [("clean the scratch dir", "find . -name '*.tmp' -delete"), ("run the finder", "find . -name x -exec rm {} ;"),
                            ("quoted flag", "find . '-delete'"), ("subst", "echo $(rm -f x)"), ("tick", "echo `rm -f x`"),
                            ("background", "ls & rm -f x"), ("make branch", "git branch newbranch"), ("write diff", "git diff --output=x"),
                            ("assign", "FOO=1 git status"), ("redirect", "ls > out.txt"), ("set clock", "date -s now"),
                            ("identify the blob", "file --comp magic"), ("watch the log", "tail --f app.log")]:
        for _ in range(3):
            ev += episode(prompt, [("Bash", {"command": command})])
    for _ in range(3):
        ev += episode("list the py files", [("Bash", {"command": "cd /x && find . -name '*.py' | wc -l"})])
    write(reflex, "r.jsonl", ev)
    refl = with_store("reflexes", str(reflex)).stdout
    bad += [f"reflexes did not list 'where am i' -> $ pwd: {refl!r}"] * ("3 x  'where am i' -> $ pwd" not in refl)
    bad += [f"reflexes did not list the read-only find: {refl!r}"] * ("3 x  'list the py files' -> $ find ." not in refl)
    bad += [f"reflexes listed more than the two read-only reflexes (a command that writes, deletes or runs something is no reflex): {refl!r}"] * (len(refl.splitlines()) != 2)
    bad += [f"read_only_head accepts {c!r}" for c in ("find . -delete", "echo $(rm)", "ls & rm x", "git branch x", "git remote add a b", "rg --pre=sh x", "ls\nrm x",
                                                    "date -us 2020-01-01", "date 010112002020", "date", "tree -ofoo", "tree", "tail -f x", "tail -fn 5 x",
                                                    "tail --follow=name x", "rg --hostname-bin=X y", "rg --pre-glob=a --pre b c", "file -C x", "file -bC x", "tail -F x", "tail --retry x",
                                                    "file --compile x", "file --comp x", "file --co x", "tail --f x", "tail --fol x", "rg --pr sh x", "find . -fprint x",
                                                    "find . -exec rm {} +", "find . -okdir rm {} ;", "git log --output=x", "git log --outp=x", "git diff --ext-diff",
                                                    "git show --textconv", "ls --unknown", "sort -o x y", "cat --anything x", "grep --devices=x y", "ls -", "ls --",
                                                    "ls " + "x" * MAX_COMMAND, "git status -uno --output=x")
                                                    if read_only_head(c)]
    bad += [f"read_only_head refuses {c!r}" for c in ("pwd", "git status", "git branch", "git branch -a", "cd a && ls -la | wc -l", "find . -name x", "git log --oneline")
                                                     if not read_only_head(c)]
    bad += [f"read_only_head refuses {c!r}" for c in ("tail -n 5 x", "rg foo src", "file x", "grep -rn foo .", "ls -la --color=auto", "head -20 x", "tail -n +3 x",
                                                     "file -b --mime-type x", "rg -n -g *.py foo", "grep -A3 -rn foo .", "find . -type f -name *.py -maxdepth 2",
                                                     "git log --oneline -5", "git diff --stat HEAD~1", "git show --stat HEAD", "du -sh .", "wc -l x", "stat -c %s x")
            if not read_only_head(c)]
    bad += [f"bash_head({c!r}) is {bash_head(c)!r}, wanted {want!r}" for c, want in (("A=1 B=2 git status", "git status"), ("cd x && ls -la", "ls -la"),
            ("ls", "ls"), ("A=1", ""), ("printf \x1b[31m", ""), ("", ""), ("a=1 " * (MAX_COMMAND // 4) + "ls", ""), ("a=1 " * 900 + "ls -la", "ls -la"))
            if bash_head(c) != want]

    slow = tmp / "slow"                      # long input of every kind an attacker timed: the whole learn stays quick
    write(slow, "s.jsonl", episode("x", [("Bash", {"command": "a=1 " * 250_000 + "ls"})]) + episode("word " * 200_000, [("Read", {"file_path": str(repo / "auth.py")})])
          + episode("a/" * 300_000 + " " + "." * 500_000, [("Bash", {"command": ";" * 500_000}), ("Bash", {"command": "ls " + "| wc " * 100_000})]))
    began = datetime.now().timestamp()
    got = cli("--store", str(tmp / "slow.json"), "--root", str(repo), "learn", str(slow))
    bad += [f"learn took {datetime.now().timestamp() - began:.1f} s on 4 MB of long commands and prompts (a loop grows faster than its input): {got.stdout[:60]!r}"] * (
        datetime.now().timestamp() - began > 20 or not got.stdout.startswith("3 episodes,"))

    # promises of the spec that no case could fail before (each was a planted bug that passed)
    row = lambda name, inp: {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": inp}]}}  # noqa: E731
    f = str(repo / "billing.py")
    for name, inp, want in (("Edit", {"file_path": f}, {"billing.py": 3}), ("Write", {"file_path": f}, {"billing.py": 3}),
                            ("MultiEdit", {"file_path": f}, {"billing.py": 3}), ("NotebookEdit", {"notebook_path": f}, {"billing.py": 3}),
                            ("Read", {"file_path": f}, {"billing.py": 1}), ("Grep", {"path": f, "pattern": "x"}, {"billing.py": 1}),
                            ("Glob", {"path": f, "pattern": "*"}, {"billing.py": 1}), ("Grep", {"path": str(repo), "pattern": "x"}, {}),
                            ("Bash", {"command": "cd x && git status"}, {"$ git status": 1})):
        got = calls_of(row(name, inp), (repo, repo))
        bad += [f"calls_of: {name} gave {got[0][1] if got else got}, the spec says {want}"] * (not got or got[0][1] != want)
    weigh = tmp / "weigh"
    write(weigh, "w.jsonl", episode("read then edit", [("Read", {"file_path": f}), ("Edit", {"file_path": f}), ("Read", {"file_path": f})])
          + episode("<local-command-stdout>not a prompt</local-command-stdout>", [("Read", {"file_path": f})]) + episode("no tools at all", []))
    eps = episodes_of(transcripts_in([weigh]), repo)
    bad += [f"episodes: {[(e['prompt'][:14], e['targets']) for e in eps]}; wanted 2 episodes, the first with billing.py at 3 (the highest weight, not the sum)"] * (
        len(eps) != 2 or eps[0]["targets"] != {"billing.py": 3} or eps[1]["targets"] != {})
    t = Table()
    for e in eps:
        t.learn(e)
    bad += [f"the table counted {t.n} episodes, wanted 2 (one without a target counts too)"] * (t.n != 2)
    t = Table()                              # idf: a word every episode holds says nothing; the rare word decides
    for i in range(12):
        t.learn({"terms": ["common"], "targets": {"always.py": 3}})
    for i in range(3):
        t.learn({"terms": ["common", "rare"], "targets": {"seldom.py": 1}})
    got = [x for _, x in t.ask(["common", "rare"], 3)]
    bad += [f"a word in every episode outranked a rare one (idf is not applied): {got}"] * (got != ["seldom.py"])
    t = Table()                              # the floor: a link that is real but weak is not offered
    for i in range(30):
        t.learn({"terms": ["shared"], "targets": {}})
    for i in range(3):
        t.learn({"terms": ["shared"], "targets": {"weak.py": 1}})
    bad += [f"a score under the floor was offered: {t.ask(['shared'], 3)}"] * bool(t.ask(["shared"], 3))
    bad += ["the floor case has no weak link to refuse (the case cannot fail)"] * (not t.ask(["shared"], 3, None, 0.0))
    t = Table()                              # equal scores: by name, so the answer does not depend on dict order
    for i in range(3):
        t.learn({"terms": ["tie"], "targets": {"b.py": 1, "a.py": 1, "c.py": 1, "d.py": 1, "e.py": 1}})
        t.learn({"terms": ["other"], "targets": {}})
    bad += [f"equal scores are not ordered by name: {[x for _, x in t.ask(['tie'], 5)]}"] * ([x for _, x in t.ask(["tie"], 5)] != ["a.py", "b.py", "c.py", "d.py", "e.py"])
    for name in ("a.py", "b.py", "c.py", "d.py", "e.py"):
        (repo / name).write_text("x = 1\n", encoding="utf-8")
    (repo / "pkg").mkdir()
    for i in range(3):                       # a folder, and a command name that carries a terminal escape (a damaged store)
        t.learn({"terms": ["tie"], "targets": {"pkg": 9, "$ bad\x1b[31m": 9}})
    save(t, tmp / "tie.json")
    got = cli("--store", str(tmp / "tie.json"), "--root", str(repo), "ask", "tie").stdout.splitlines()
    bad += [f"ask without -k printed {len(got)} lines, the spec says 3: {got}"] * (len(got) != 3)
    got = cli("--store", str(tmp / "tie.json"), "--root", str(repo), "ask", "tie", "-k", "9").stdout
    bad += [f"ask offered a folder or a name with a control character: {got!r}"] * ("pkg" in got or "bad" in got or got.count("\n") != 5)
    got = cli("--root", str(repo), "replay", str(weigh)).stdout
    bad += [f"replay without -k, 2 episodes (1 with a target): {got!r}"] * (
        "episodes scored: 1 (of 2 with a prompt; 1 touched no file or command)" not in got or "hit@3: 0.000 (0/1)" not in got)
    victim_dir = tmp / "store-is-a-folder"
    (victim_dir / "table.json").mkdir(parents=True)
    got = cli("--store", str(victim_dir / "table.json"), "--root", str(repo), "learn", str(weigh))
    bad += [f"a store that cannot be written left a temporary file or a traceback: {sorted(x.name for x in victim_dir.iterdir())} {got.stderr[-80:]!r}"] * (
        got.returncode == 0 or "Traceback" in got.stderr or len(list(victim_dir.iterdir())) != 1)

    away = tmp / "away"                      # targets: repo-relative only under the session's cwd, else kept absolute (spec)
    (repo / "sub").mkdir(exist_ok=True)
    (repo / "sub" / "inner.py").write_text("x = 1\n", encoding="utf-8")
    ev = []
    for _ in range(3):
        ev += episode("outside the cwd please", [("Edit", {"file_path": str(repo / "auth.py")}), ("Edit", {"file_path": str(repo / "sub" / "inner.py")})], cwd=repo / "sub")
    for _ in range(3):                       # other prompts, so that the words above are not in every episode (idf 0)
        ev += episode("something else entirely", [("Edit", {"file_path": str(repo / "billing.py")})], cwd=repo / "sub")
    write(away, "w.jsonl", ev)
    far = tmp / "away.json"
    cli("--store", str(far), "--root", str(repo), "learn", str(away))
    asked = cli("--store", str(far), "--root", str(repo), "ask", "outside the cwd please", "-k", "5").stdout.split()
    bad += [f"a file outside the cwd must stay absolute and one under it must be repo-relative: {asked}"] * (str(repo / "auth.py") not in asked or "sub/inner.py" not in asked or "auth.py" in asked)

    gone = tmp / "gone"                      # replay offers a file only if it still exists (ghost.py was never created)
    write(gone, "g.jsonl", [e for _ in range(5) for e in episode("ghost cleanup", [("Edit", {"file_path": str(repo / "ghost.py")})])
                            + episode("something else entirely", [("Edit", {"file_path": str(repo / "billing.py")})])])
    shown = with_store("replay", str(gone), "-k", "1").stdout
    bad += [f"replay offered or counted a deleted file: {shown!r}"] * ("hit@1: 0.200 (2/10)" not in shown or "no offer: 0.800 (8/10)" not in shown)

    for label, body in (("text", "this is not json"), ("a list", "[1, 2]"), ("wrong types", '{"n": "x", "df": 3}'),
                        ("a negative weight", '{"n": 9, "df": {"invoice": 1}, "w": {"invoice": {"billing.py": 9}}, "tw": {"billing.py": -5}, "seen": {"billing.py": 9}}'),
                        ("weight -1", '{"n": 9, "df": {"invoice": 1}, "w": {"invoice": {"billing.py": 9}}, "tw": {"billing.py": -1}, "seen": {"billing.py": 9}}'),
                        ("NaN", '{"n": 9, "df": {"invoice": NaN}, "w": {}, "tw": {}, "seen": {}}'), ("n below zero", '{"n": -3}'),
                        ("a number of 400 digits", '{"n": 1' + "0" * 400 + '}'), ("a weight of 1e308", '{"n": 9, "df": {}, "w": {"invoice": {"billing.py": 1e308}}, "tw": {}, "seen": {"billing.py": 9}}'),
                        ("100,000 open brackets", "[" * 100_000)):
        broken = tmp / "broken.json"
        broken.write_text(body, encoding="utf-8")
        run = cli("--store", str(broken), "--root", str(repo), "ask", "invoice")
        bad += [f"a broken table ({label}) must exit 2 with a one-line message and no traceback: {run.returncode} {run.stderr!r}"] * (
            run.returncode != 2 or "Traceback" in run.stderr or not run.stderr.startswith("synapse: ") or run.stdout != "")

    bad += [f"terms: {terms_of('Fix the invoice total in src/app/billing.py now')}"] * (terms_of("Fix the invoice total in src/app/billing.py now")
           != ["src/app/billing.py", "billing.py", "fix", "invoice", "total", "src", "app", "billing"])
    import time
    began = time.perf_counter()
    blob = terms_of("a" * 100_000) + terms_of("a/" * 50_000) + terms_of("x" * 300 + ".py")
    bad += [f"terms: a 100,000-character unbroken run took {time.perf_counter() - began:.1f} s or gave terms: {blob[:3]}"] * (time.perf_counter() - began > 2 or bool(blob))
    odd = tmp / "odd"                        # a Bash call whose command is null or a number is not a command
    write(odd, "o.jsonl", [e for _ in range(4) for e in episode("weird types here", [("Bash", {"command": None}), ("Bash", {"command": 7}), ("Edit", {"file_path": str(repo / "billing.py")})])
                           + episode("something else entirely", [("Edit", {"file_path": str(repo / "auth.py")})])])
    cli("--store", str(tmp / "odd.json"), "--root", str(repo), "learn", str(odd))
    weird = cli("--store", str(tmp / "odd.json"), "--root", str(repo), "ask", "weird types here", "-k", "5").stdout
    bad += [f"a non-string Bash command became a target: {weird!r}"] * ("$" in weird or "billing.py" not in weird)
    raw = tmp / "rawsep"                     # Claude Code writes U+2028 and U+0085 raw inside a prompt: the line must stay one line
    (raw / "p").mkdir(parents=True)
    rows = [e for _ in range(4) for e in episode("fix invoice\u2028total\u0085now", [("Edit", {"file_path": str(repo / "billing.py")})])
            + episode("something else entirely", [("Edit", {"file_path": str(repo / "auth.py")})])]
    rows.insert(2, {"type": "user", "message": {"content": [{"type": "tool_result", "content": "fine"}, {"type": "text", "text": "a tool result that also carries text is no prompt"}]}})
    (raw / "p" / "r.jsonl").write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in rows) + "\n" + "[" * 200_000 + "\n", encoding="utf-8")
    if hasattr(os, "mkfifo"):
        os.mkfifo(raw / "p" / "pipe.jsonl")                                # a pipe named like a transcript must not hang learn
    got = cli("--store", str(tmp / "raw.json"), "--root", str(repo), "learn", str(raw))
    bad += [f"learn lost prompts holding U+2028/U+0085, counted a tool result as a prompt, or died on a deep line: {got.stdout!r} {got.stderr[-200:]!r}"] * (not got.stdout.startswith("8 episodes,"))
    bad += ["a prompt with U+2028 in it was not learned"] * ("billing.py" not in cli("--store", str(tmp / "raw.json"), "--root", str(repo), "ask", "invoice total").stdout)
    global MAX_LINE
    kept, MAX_LINE = MAX_LINE, 2000                                          # a line over the cap is skipped whole, the next one is read
    (raw / "long.jsonl").write_text(json.dumps({"type": "user", "message": {"content": "x" * 5000}}) + "\n" + json.dumps({"type": "user", "message": {"content": "short prompt"}}) + "\n", encoding="utf-8")
    with open(raw / "long.jsonl", "a", encoding="utf-8") as fh:                # a row hidden far inside an over-long line is not a row
        fh.write("y" * 2001 + json.dumps({"type": "user", "message": {"content": "smuggled"}}) + "\n")
    seen = [e["prompt"] for e in episodes_of([raw / "long.jsonl"], repo)]
    MAX_LINE = kept
    bad += [f"a line over the cap was not skipped whole: {[x[:20] for x in seen]}"] * (seen != ["short prompt"])
    longname = tmp / "longname.json"                                         # a learned name the system cannot even look up
    longname.write_text(json.dumps({"n": 9, "df": {"invoice": 1}, "w": {"invoice": {"x" * 300 + ".py": 9, "billing.py": 9}}, "tw": {"x" * 300 + ".py": 9, "billing.py": 9},
                                    "seen": {"x" * 300 + ".py": 9, "billing.py": 9}}), encoding="utf-8")
    got = cli("--store", str(longname), "--root", str(repo), "ask", "invoice", "-k", "5")
    bad += [f"a 300-character file name in the table broke ask: {got.returncode} {got.stderr[-120:]!r}"] * (got.returncode != 0 or "billing.py" not in got.stdout or "Traceback" in got.stderr)
    for k in ("0", "-1", "x"):
        got = cli("--store", str(longname), "--root", str(repo), "ask", "invoice", "-k", k)
        bad += [f"-k {k} was accepted: {got.returncode} {got.stdout!r}"] * (got.returncode != 2 or "Traceback" in got.stderr)
    victim = tmp / "victim.txt"
    victim.write_text("mine", encoding="utf-8")
    os.symlink(victim, tmp / "linked.tmp") if hasattr(os, "symlink") else None
    cli("--store", str(tmp / "linked.json"), "--root", str(repo), "learn", str(tmp / "four"))
    bad += ["learn wrote through a planted link beside the store"] * (victim.read_text(encoding="utf-8") != "mine")
    lead = tmp / "lead"                      # the "common" set must come from earlier episodes only: late.py is in every LATER episode
    ev = []
    for _ in range(4):
        ev += episode("early habit words", [("Edit", {"file_path": str(repo / "billing.py")})])
        ev += episode("other early words", [("Edit", {"file_path": str(repo / "auth.py")})])
    for _ in range(30):
        ev += episode("late habit words", [("Edit", {"file_path": str(repo / "rare.py")})])
    write(lead, "l.jsonl", ev)
    led = with_store("replay", str(lead), "-k", "1").stdout
    first_hits = re.search(r"touched: ([\d.]+) \((\d+)/38; (\d+) such", led)       # with the future known, only billing.py and auth.py (2) would count
    bad += [f"replay: the common-target count used the future (rare.py's first hits came before it was common, so more than 2 must count): {led!r}"] * (not first_hits or int(first_hits[2]) <= 2)
    many = " ".join("".join(chr(97 + j) for j in (i // 676, i // 26 % 26, i % 26)) for i in range(200))
    bad += [f"terms: {len(terms_of(many))} terms from 200 words, not 40"] * (len(terms_of(many)) != MAX_TERMS)
    bad += ["bash_head"] * (bash_head("cd /a && FOO=1 git status -s") != "git status")
    bad += ["is_search: ls, find, rg, grep, Grep, Glob are searches, git status and Read are not"] * (
        not all(is_search(n, i) for n, i in [("Grep", {}), ("Glob", {}), ("Bash", {"command": "ls -la"}), ("Bash", {"command": "cd x && rg foo"}),
                                             ("Bash", {"command": "find . -name a"}), ("Bash", {"command": "grep -r x ."})])
        or any(is_search(n, i) for n, i in [("Read", {}), ("Bash", {"command": "git status"}), ("Edit", {})]))

    work = tmp / "git_store"                 # the default store: git COMMON folder, so a worktree shares it, and untracked
    subprocess.run(["git", "init", "-q", str(work)], check=True, capture_output=True)
    stray = cli("--root", str(repo), "learn", str(tmp / "four"), cwd=work)
    bad += [f"learn in a git repo failed: {stray.stderr.strip()}"] * (stray.returncode != 0)
    bad += ["the table was not written to .git/synapse.json"] * (not (work / ".git" / STORE).is_file())
    bad += ["the table shows up as an untracked file"] * (STORE in subprocess.run(["git", "status", "--short"], cwd=work, capture_output=True, encoding="utf-8").stdout)

    for item in bad:
        print("  " + item)
    print("SYNAPSE FAILED" if bad else "SYNAPSE OK (106 made-up episodes: billing.py first, auth.py and the decoy not, unseen/rare/deleted offered nothing, "
          "no future leaked, replay hit@1 above 0.8, store in .git)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    try:
        sys.exit(main())
    except SystemExit as stop:
        if not isinstance(stop.code, str):
            raise
        print(stop.code, file=sys.stderr)
        sys.exit(2)
