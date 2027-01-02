"""Helpers every brace shares: the tree key, check commands, per-session memory, error fingerprints, the call log.

Standard library only; no Deck imports (the fast hook path loads it).
"""
import hashlib
import json
import os
import re
import shlex
import subprocess
import time

from . import path

# A file or string named after a check, by a whole word of its name: run_tests, check-links, selftest; not latest, checkout.
HUMP = r"(?-i:(?<=[a-z])(?=[A-Z]))"
TESTS = (rf"(?:\S*(?:[^\sa-z]|{HUMP}))?(?:(?:self|unit|run|py|doc)?tests?|check(?:s|er|ers|up)?|lint(?:s|er)?|%s)"
         rf"(?:(?:[\d_.-]|{HUMP})[\w.-]*)?")
# A "check": a command whose result depends only on the files of the tree (tests, linters, type checkers, builds).
CHECK = (
    r"py(?:thon[\d.]*)?(?:\.exe)?\s+(?:-[A-Za-z]+\s+)*-m\s+(?:pytest|unittest|mypy|ruff|flake8|pyflakes|compileall)"
    r"|pytest|py\.test|mypy|ruff\s+check|flake8|pyflakes|tox|nox"
    rf"|py(?:thon[\d.]*)?(?:\.exe)?\s+(?:-[A-Za-z]+\s+)*{TESTS % 'surface'}\.py"
    r"|npm\s+(?:run\s+)?(?:test|lint|typecheck|build)|npx\s+(?:jest|vitest|tsc|eslint)|jest|vitest|tsc|eslint"
    r"|cargo\s+(?:test|check|clippy|build)|go\s+(?:test|vet|build)|make\s+(?:test|check|lint)"
    rf"|deck\s+run\s+(?=[\w.-]+(?:$|[\s;&|)\"])){TESTS % 'gates?'}")
CHECKS = re.compile(rf"(?:^|[\s;&|(])(?:{CHECK})(?=$|[\s;&|)])", re.I)
CHAIN = re.compile(r";|&&|\|\||`|\$\(|\n")

# ---- what only reads: the one answer to "may Deck run this by itself, or have it run again and again" ----
# Known by program, subcommand and options. What is not here is not repeated: a list of writing words had no end
# (find -delete, sort -o, git -C . clean, gh workflow run). These are strings, compiled when a command calls for them:
# every hook loads this file.
ANY = (r"cat|head|tail|wc|ls|dir|type|grep|egrep|fgrep|findstr|cut|tr|stat|du|df|pwd|which|where|whereis|basename|dirname|"
       r"realpath|readlink|nl|tac|rev|comm|diff|cmp|cksum|md5sum|sha\d+sum|uname|whoami|id|uptime|free|nproc|ps|pgrep|"
       r"tasklist|test|\[|jq|column|fold|seq|echo|printf|printenv|true|false|strings|od|hexdump|more|sleep|"
       r"Get-Content|Get-ChildItem|Select-String|Test-Path")
GH = (r"pr (?:view|list|checks|status|diff)|run (?:view|list|watch)|issue (?:view|list|status)|release (?:view|list)|"
      r"(?:workflow|repo|gist|project|ruleset) (?:view|list)|(?:label|cache|secret|variable|org) list|search \w+|"
      r"auth status|status")
DECK = (r"board|brief|status|ls|show|wait|doctor|errors|recall|find|get|notes|questions|tasks|sessions|runs|locks|queue|strings|"
        r"history|journal|repos|scale|whoami|lessons|flows|guide|help|verify|slot|mods|packs|coedit|workset|triggers|harmony|contract|"
        r"x (?:find|outline|show|map|where)|graph (?:find|near|path|fresh)|vault list|lib (?:find|get)|sys (?:status|ps)|"
        r"(?:lock|freeze) who|lace (?:census|uptake|errors|certs|fired|cells show)")
# A program with its subcommand, what each option must be in full ("" for any), how many plain words may stand there.
READERS = [
    (ANY, "", 99),
    (r"(?:rg|ripgrep)", r"(?!--(?:pre|hostname-bin)\b).*", 99),
    (r"file", r"-[bikLNrsz0]+|--(?:brief|mime\S*|dereference)", 99),
    (r"sort", r"-[bdfghiMnrRsuVzcCm]*(?:[kt].*)?|--(?:key|field-separator)(?:=.*)?|--(?:reverse|unique|numeric-sort|"
              r"human-numeric-sort|general-numeric-sort|version-sort|ignore-case|stable|zero-terminated|check\S*)", 99),
    (r"uniq", r"-[cdDuiz]*(?:[fsw]\d+)?|--(?:count|repeated|unique|ignore-case|all-repeated\S*)", 1),  # the 2nd is written
    (r"less", r"-[NRSFXeEinMmrsQ]+", 99),
    (r"tree", r"-(?!o|-o)\S+", 99),
    (r"date", r"\+.*|-(?:u|R|I\w*|d.+)|--(?:utc|iso-8601\S*|rfc-\S+|date=.*)", 0),
    (r"hostname", r"-[fsiIdA]", 0),
    (r"find", r"-(?:i?name|i?path|i?wholename|i?lname|i?regex|regextype|type|xtype|(?:max|min)depth|[acm](?:time|min)|"
              r"newer\w*|[ac]newer|size|not|a|o|and|or|print0?|printf|prune|empty|ls|quit|H|L|P|xdev|mount|follow|depth|"
              r"daystart|perm|user|group|links|inum|samefile|executable|readable|writable|true|false|\d.*|[ugoa]*[-+=][rwxst]+)", 99),
    (r"git (?:status|rev-parse|rev-list|describe|ls-files|ls-tree|cat-file|blame|merge-base|name-rev|for-each-ref|show-ref|"
     r"count-objects|check-ignore|check-attr|cherry|version|verify-commit)", "", 99),
    (r"git (?:log|show|diff|shortlog|whatchanged|range-diff|diff-(?:tree|index|files)|reflog show)", r"(?!--ou(?!tput-ind)).*", 99),
    (r"git grep", r"(?!-[a-zA-Z]*O|--op).*", 99),
    (r"git ls-remote", r"-[htq]|--(?:heads|tags|branches|refs|symref|exit-code|quiet|get-url|sort=.*)", 99),
    (r"git remote (?:show|get-url)", "", 99),
    (r"git remote", r"-v|--verbose", 0),
    (r"git (?:stash|worktree|notes) list|git stash show|git (?:submodule status|bisect log)|git lfs ls-files", r"-(?!-ou).*", 99),
    (r"git reflog", r"-.*", 0),
    (r"git (?:branch|tag)(?=.* (?:-l|-n\d*|--(?:list|contains|no-contains|merged|no-merged|points-at))(?:=\S*)?(?: |$))",
     r"-[arvqil]+|-n\d*|--(?:list|contains|no-contains|merged|no-merged|points-at|sort|format|all|remotes|verbose|no-color)(?:=.*)?", 99),
    (r"git branch", r"-[arvqi]+|--(?:show-current|all|remotes|verbose|no-color|color.*|column.*|sort=.*|format=.*)", 0),
    (r"git tag", r"-i|--(?:sort=.*|format=.*|column.*|color.*)", 0),  # a name alone makes one; after a filter it is looked for
    (r"git config (?:--\w[\w-]* )*(?:--get(?:-all|-regexp)?|--list|-l|get|list)", r"-.*", 2),
    (r"git config", r"--(?:global|local|system|show-origin|show-scope|type=.*|bool|int|path)", 1),
    (rf"gh (?:{GH})", r"(?!-w|--web).*", 99),
    (r"docker (?:compose )?(?:ps|logs|images|top|port|version|info|ls)|docker (?:inspect|stats|diff|history)|"
     r"docker (?:container|image|network|volume|context) (?:ls|list|inspect|logs)", "", 99),
    (r"kubectl (?:get|describe|logs|top|version|explain|api-resources)|kubectl config (?:view|current-context|get-contexts)", "", 99),
    (r"systemctl (?:status|is-active|is-enabled|is-failed|show|cat|list-\w+)", "", 99),
    (r"journalctl", r"-[uneofxrbkpgSUqa].*|--(?:unit|user|system|lines|since|until|no-pager|output|follow|boot|grep|priority)(?:=.*)?", 99),
    (r"nvidia-smi", r"-[Lqlid]|--(?:query|format|list-gpus|id|loop).*", 99),
    (r"npm (?:ls|list|view|outdated)|(?:pip3?|\S*python[\d.]*(?:\.exe)? -m pip) (?:list|show|freeze|check)|cargo (?:tree|metadata)|"
     r"go (?:list|version)", "", 99),
    # checks that CHECK does not name (their results are not kept per tree): run once more as asked, never to mend files
    (r"(?:mvn|(?:\./)?gradlew?) (?:-\S+ )*(?:test|check|build|compile)(?!.* \S*(?:deploy|publish|release|install|upload|push))", "", 99),
    (r"(?:deno|dotnet|bazel|swift|mix) test|dotnet build|(?:npm|yarn|pnpm|bun) (?:(?:-r|--recursive) )?(?:run )?"
     r"(?:test|lint|typecheck|build|check)(?:(?<!build):(?!\S*(?:fix|write|update))[\w:-]+)?|(?:bundle exec )?rspec|(?:\S*/)?phpunit|"
     r"ctest|shellcheck|hadolint|yamllint|actionlint|pylint|pyright|bandit|golangci-lint run|staticcheck|terraform validate|"
     r"(?:black|isort|prettier|ruff format|cargo fmt|clang-format)(?=.* --(?:check(?:-only)?|diff|dry-run)(?: |$))|gofmt(?=.* -[ld](?: |$))|"
     rf"(?:(?:ba|z|da)?sh )?(?!-){TESTS % 'verify'}\.(?:sh|bat|cmd|ps1)", r"(?!--(?:fix|write|update|in-place|apply|auto-?correct)|-[wiaA]\b).*", 99),
    (r"(?:ba|z|da)?sh -n|node --check|php -l|\S*py(?:thon[\d.]*)?(?:\.exe)? -m py_compile", r"(?!)", 1),
    (r"\S*py(?:thon[\d.]*)?(?:\.exe)? -m json\.tool", r"--(?:sort-keys|compact|indent|json-lines)", 1),
    (rf"(?:deck|\S*py(?:thon[\d.]*)?(?:\.exe)?(?: -[BP])* -m deck) (?:{DECK})", "", 99)]
FIELDS = r"-[fF].*|--(?:raw-)?field\b.*"
GH_API = r"-i|-[qtpH].*|--(?:jq|paginate|slurp|header|include|template|cache|hostname|silent|verbose|preview)\b.*"
CURL = (r"-[sSfLiIkvgN46G#]*(?:[mHAwe].*|o)?|--(?:silent|show-error|fail\S*|location|include|head|insecure|verbose|"
        r"compressed|max-time|connect-timeout|retry\S*|header|user-agent|write-out|url|get|http\S+|ipv[46]|globoff)(?:=.*)?")
WGET = r"-(?:q|nv|S|T.*|t.*|q?O-?)|--(?:spider|quiet|no-verbose|timeout=.*|tries=.*|header=.*|output-document=-)"
SED_AT = r"(?:\d+|\$|/(?:[^/\\]|\\.)*/I?)(?:~\d+)?"
SED = (rf"(?:\s*(?:{SED_AT}(?:,[+~]?{SED_AT})?)?\s*!?\s*(?:[pdqQ=lDPnN]\s*\d*|"
       r"s(?P<a>[/|#,:@!])(?:(?!(?P=a))[^\\]|\\.)*(?P=a)(?:(?!(?P=a))[^\\]|\\.)*(?P=a)[gpiI\d]*)\s*(?:;|$))+")
AWK_ACTS = r"\bsystem\b|(?<!\|)\|(?!\|)|@|\bprintf?\b[^;}\n]*>|\bgetline\b"
PY_LOOKS = r"(?:\s*(?:import [\w., ]+|from [\w.]+ import [\w, ]+|print\([^()]*\))\s*(?:;|$))+"
HARMLESS_ENV = (r"(?:LC_\w+|LANG|TZ|NO_COLOR|COLUMNS|TERM|GH_REPO|GH_PROMPT_DISABLED|KUBECONFIG|GIT_OPTIONAL_LOCKS|CI|"
                r"PYTHON(?!STARTUP|PATH|HOME|BREAKPOINT|INSPECT)\w+)=.*|(?:GIT_|GH_|MAN)?PAGER=(?:cat)?")
# An option that may stand before the subcommand, with its value; and those with none.
GLOBAL = {"git": r"-C|--git-dir|--work-tree|--namespace", "kubectl": r"-n|--namespace|--context|--kubeconfig|--cluster",
          "gh": r"-R|--repo", "docker": r"-H|--host|--context|-f|--file|-p|--project-name|--profile"}
FLAGS = r"--no-(?:pager|optional-locks|replace-objects)|-P|--literal-pathspecs|--user|--system"
GIT_SET = r"(?i:color\.[\w.]+|core\.quotepath|safe\.directory)=.*|core\.pager=(?:cat)?"
QUIET = re.compile(r"\d?(?:&>|>&|>>?)\s*(?:/dev/null|NUL)(?=[\s|)]|$)|\s2>&1(?=[\s|]|$)", re.I)
ACTS = (r"(?!\S*(?<![a-z])(?:setup|manage|deploy|release|publish|install|upload|push|send|migrate|delete|remove|reset)"
        r"(?![a-z])[\w.-]*\.(?:py|[cm]?js)(?:\s|$))")  # what a script is called may say that it acts
SCRIPT = (rf"\S*py(?:thon[\d.]*)?(?:\.exe)?(?: -[BIEsSuPO]+)* {ACTS}[^-\s]\S*\.py(?=\s|$)|"
          rf"node {ACTS}[^-\s]\S*\.[cm]?js(?=\s|$)")
SCRIPT_OPT = r"-[qv]+|--(?:json|check|dry-run|list|quiet|verbose|status|brief|stats|summary|count|version|help)"
NAMED = r"""(?:"[^"]*"|[^\s"]*)"""
OPTS = r"(?:\s+-\S+(?:\s+[^\s-]\S*)?)*?"
CHECK_AT = (  # a check is what the command starts, not a word in it (`git clean -fd tests pytest`)
    rf"\s*(?:(?:\w+=\S*|time|nohup|(?:timeout|nice|stdbuf|xvfb-run|npx|bunx|env){OPTS}(?:\s+[\d.]+[smh]?)?|"
    rf"(?:uv|poetry|pipenv|pdm|hatch|rye|conda|mise|pnpm|yarn|bun|bundle|coverage)\s+(?:run|exec|x|dlx){OPTS}|"
    rf"docker\S*\s+(?:compose\s+)?(?:exec|run){OPTS}\s+[^\s-]\S*|"
    rf"{NAMED}py(?:thon[\d.]*)?(?:\.exe)?\"?{OPTS}\s+-m(?:\s+coverage\s+run{OPTS}(?:\s+-m)?)?)\s+)*"
    rf"(?=(?:{NAMED}[/\\])?(?:{CHECK})(?:$|[\s\"]))")
# A check is a program of the project's own, as is `python3 count.py a.txt`: what it does inside, Deck does not see.
# It counts by what it is called with; these change files (--fix, eslint -w), so with them it is no check.
WRITES = re.compile(r"(?:^|[^\d&>])>{1,2}\s*(?!&)(?!/dev/null)\S|\btee\b|\brm\s|\bmv\s|\bcp\s|\bsed\s+-i|\bgit\s+(?:commit|push|"
                    r"reset|checkout|merge|rebase|stash|apply|tag)\b|--fix\b|--write\b|-w\b|\bformat\b|--update", re.I)
NOISE = re.compile(r"(?:^|/)(?:__pycache__|\.pytest_cache|\.mypy_cache|\.ruff_cache|\.tox|node_modules|\.coverage|"
                   r"htmlcov|\.deck)(?:/|$)|\.py[co]$")
FRESH = re.compile(r"(?:^|\s)DECK_FRESH=1\s")


def git(cwd: str, *args: str, timeout: float = 5.0) -> str:
    """git's stdout, '' on any failure. DECK_GIT_TIMEOUT raises the limit on a slower machine (CI on Max's busy PC,
    where a timed-out `git status` read as a changed tree and marked a fresh cell stale)."""
    try:
        timeout = max(timeout, float(os.environ.get("DECK_GIT_TIMEOUT") or 0))
    except ValueError:
        pass
    try:
        p = subprocess.run(["git", "-C", cwd or ".", *args], capture_output=True, text=True, timeout=timeout,
                           encoding="utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError):
        return ""
    return p.stdout if p.returncode == 0 else ""


_roots: dict = {}


def _walk_up(cwd: str):
    """The folder holding .git (a repo, a worktree or a submodule), found without starting git: a hook is a new
    process each tool call, so a per-process cache never hits, and starting git costs 100+ ms on Windows.
    None when no .git is on the way up."""
    try:
        d = os.path.realpath(cwd or ".")
    except (OSError, ValueError):
        return None
    while True:
        if os.path.exists(os.path.join(d, ".git")):
            return d
        up = os.path.dirname(d)
        if up == d:
            return None
        d = up


def root(cwd: str) -> str:
    """The git root of cwd ("" outside git), remembered for a minute: a folder's repo does not move."""
    hit = _roots.get(cwd)
    if hit and time.time() - hit[1] < 60:
        return hit[0]
    top = _walk_up(cwd)
    if top is None:  # no .git on the way up: not a repo, unless GIT_DIR points elsewhere (then ask git)
        top = git(cwd, "rev-parse", "--show-toplevel").strip() if os.environ.get("GIT_DIR") else ""
    top = os.path.normpath(top) if top else ""  # git says C:/x on Windows; a path Python built says C:\\x: one key
    if len(_roots) > 256:
        _roots.clear()
    _roots[cwd] = (top, time.time())
    return top


def _gitdir(top: str) -> str:
    g = os.path.join(top, ".git")
    if os.path.isfile(g):  # a worktree or submodule: "gitdir: PATH"
        try:
            with open(g, encoding="utf-8") as f:
                line = f.read().strip()
            if line.startswith("gitdir:"):
                d = line[7:].strip()
                return d if os.path.isabs(d) else os.path.normpath(os.path.join(top, d))
        except OSError:
            return ""
    return g if os.path.isdir(g) else ""


def head(top: str) -> str:
    """HEAD's commit, read from .git without starting git (100+ ms on Windows; A5 2026-12-07: session-start and prompt
    hooks were the slowest). Falls back to git for anything unusual."""
    d = _gitdir(top)
    try:
        with open(os.path.join(d, "HEAD"), encoding="utf-8") as f:
            ref = f.read().strip()
        if not ref.startswith("ref:"):
            return ref if re.fullmatch(r"[0-9a-f]{40,64}", ref) else ""
        name = ref[4:].strip()
        common_dir = d
        if os.path.isfile(os.path.join(d, "commondir")):
            with open(os.path.join(d, "commondir"), encoding="utf-8") as f:
                common_dir = os.path.normpath(os.path.join(d, f.read().strip()))
        for base in (d, common_dir):
            p = os.path.join(base, *name.split("/"))
            if os.path.isfile(p):
                with open(p, encoding="utf-8") as f:
                    sha = f.read().strip()
                if re.fullmatch(r"[0-9a-f]{40,64}", sha):
                    return sha
        with open(os.path.join(common_dir, "packed-refs"), encoding="utf-8") as f:
            for line in f:
                if line.rstrip().endswith(" " + name):
                    return line.split()[0]
    except (OSError, ValueError):
        pass
    return git(top, "rev-parse", "HEAD").strip()


def tracked(top: str, pattern: str = "") -> list:
    """git ls-files [pattern], cached until .git/index changes (a new process per hook: no per-process cache)."""
    d = _gitdir(top)
    try:
        st = os.stat(os.path.join(d, "index"))
        stamp = [st.st_mtime_ns, st.st_size]
    except OSError:
        stamp = None
    key = "tracked_" + digest(top, pattern)
    hit = load(key) if stamp else None
    if isinstance(hit, dict) and hit.get("s") == stamp:
        return hit.get("f") or []
    files = git(top, "ls-files", *([pattern] if pattern else [])).splitlines()
    if stamp:
        save(key, {"s": stamp, "f": files})
    return files


def tree_key(cwd: str) -> str:
    """One hash for the exact contents of the work tree: HEAD plus every changed, staged or untracked file's bytes.
    "" outside git. Two runs of a check with the same key saw the same files."""
    top = root(cwd)
    if not top:
        return ""
    head = git(top, "rev-parse", "HEAD").strip() or "nohead"
    status = git(top, "status", "--porcelain=v1", "-z", "--untracked-files=all")
    h = hashlib.sha1(head.encode())
    for entry in sorted(e for e in status.split("\0") if e):
        rel = entry[3:]
        if NOISE.search(rel):  # files a run itself makes (bytecode, caches) are not part of what was checked
            continue
        h.update(entry.encode("utf-8", "replace"))
        fp = os.path.join(top, rel)
        try:
            if os.path.isfile(fp) and os.path.getsize(fp) < 20_000_000:
                with open(fp, "rb") as f:
                    h.update(hashlib.sha1(f.read()).digest())
        except OSError:
            h.update(b"?")
    return h.hexdigest()[:16]


def strip_cd(cmd: str) -> tuple:
    """`cd DIR && CMD` -> (DIR, CMD). Else ("", cmd)."""
    m = re.match(r"\s*cd\s+(\"[^\"]+\"|'[^']+'|\S+)\s*&&\s*(.*)$", cmd, re.S)
    return (m.group(1).strip("\"'"), m.group(2)) if m else ("", cmd)


def _stages(rest: str):
    """The words of each command of a pipe, or None when it does more than that: a chain, a file written, a shell in it."""
    rest = QUIET.sub(" ", rest).strip()
    if len(rest) > 4000 or re.search(r"\$\(|`|\n", rest) or not re.fullmatch(  # $'..' and $".." change what they hold
            r"""(?:[^'"\\$]|\\.|'[^']*'|"(?:[^"\\]|\\.)*"|\$(?!['"]))*\\?""", rest):
        return None
    rest = re.sub(r"(?<=\s)\\[()](?=\s|$)", "-a", rest)  # find's own \( \): words of it, as its -a is
    if os.name == "nt" and re.search(r"'[^']*[&|<>^][^']*'|\\\"", rest):  # cmd.exe knows neither of these quotes
        return None
    out, lex = [[]], shlex.shlex(rest, posix=True, punctuation_chars=True)
    lex.whitespace_split, lex.commenters = True, ""
    try:
        for w in lex:
            if w == "|":
                out.append([])
            elif w and not w.strip("();<>|&") and w != "<":  # that one reads: it and its file stand as words
                return None
            else:
                out[-1].append(w)
    except ValueError:  # a quote with no end
        return None
    return out if all(out) else None


def _reads(words: list) -> bool:
    """Whether this one command is known to read only."""
    words = list(words)
    while len(words) > 1 and (re.fullmatch(HARMLESS_ENV, words[0]) or words[0] in ("time", "timeout")):
        words = words[2 if words[0] == "timeout" else 1:]
    prog = re.sub(r"^/(?:usr/)?(?:local/)?s?bin/|\.exe$", "", words[0])
    rest, takes = [], GLOBAL.get(prog, "(?!)")
    if re.fullmatch(r"[\w.+-]+", prog) and words[1:] in (["--version"], ["--help"]):
        return True
    todo = iter(words[1:])
    for w in todo:
        if prog == "git" and w == "-c" and not rest:
            if not re.fullmatch(GIT_SET, next(todo, "")):
                return False
        elif prog == "git" and rest:
            rest.append(w)
        elif re.fullmatch(takes, w):
            next(todo, "")
        elif not (re.fullmatch(takes, w.split("=", 1)[0]) or prog in ("git", "systemctl") and re.fullmatch(FLAGS, w)):
            rest.append(w)
    if prog == "find" and "+" in rest:  # find ... -exec grep -l X {} +
        i, j = next((i for i, w in enumerate(rest) if w in ("-exec", "-execdir")), 0), rest.index("+")
        if not 0 < i < j - 1 or not _reads(rest[i + 1:j]):
            return False
        rest[i:j + 1] = []
    options = [w for w in rest if (w[:1] in "-{" or w[:1] == "+" and prog in ("date", "less")) and w not in ("-", "{}", "")]
    plain = [w for w in rest if w not in options]
    line = " ".join([prog, *(w or "''" for w in rest)])
    called = re.sub(r"^.*[/\\]", "", line, count=1) if words[0] != prog and "py" in prog else line
    if re.match(CHECK_AT, called, re.I) and not WRITES.search(called):  # "C:/Program Files/Python/python.exe" -m unittest
        return True
    if prog == "sed":
        return all(re.fullmatch(r"-[nErsuz]*e?|--(?:quiet|silent|regexp-extended)", w) for w in options) and any(
            re.fullmatch(SED, " ".join(x.split())) for x in plain[:1]) and all(
            re.fullmatch(SED, " ".join(b.split())) for a, b in zip(rest, rest[1:]) if re.fullmatch(r"-\w*e", a))
    if re.fullmatch(r"[gmn]?awk", prog):
        files = [b for a, b in zip(["", *rest], rest) if a not in ("-F", "-v") and b[:1] != "-"]
        return all(w[:2] in ("-F", "-v") for w in options if w not in files) and bool(files) and not re.search(AWK_ACTS, files[0])
    if prog == "curl":
        get = [b for a, b in zip(rest, [*rest[1:], ""]) if a in ("-X", "--request")] + [w[2:] for w in rest if re.match("-X.", w)]
        to = [b for a, b in zip(rest, [*rest[1:], ""]) if re.fullmatch(r"-\w*o|--output", a)]
        asked = any(w == "--get" or re.fullmatch(r"-[sSfLk]*G", w) for w in options)
        return (all(x in ("GET", "HEAD") for x in get) and all(x in ("/dev/null", "-", "NUL") for x in to)  # winlint: ok
                and not re.search(r"%output|method-override", line, re.I)
                and all(re.fullmatch(CURL, w) or re.fullmatch(r"-X\w*|--request|--output", w) or asked and re.match("-d|--data", w)
                        for w in options))
    if prog == "wget":
        return all(re.fullmatch(WGET, w) for w in options) and bool(re.search(r" --spider| -q?O|document=-", line)) and not re.search(
            r"-q?O (?!- |-$)", line)
    if line.startswith("gh api "):
        said = set(re.findall(r" (?:-X ?|--method[ =])(\S*)", line))
        left = [w for w in options if not re.match(r"-X|--method\b", w)]
        return said <= {"GET"} and not re.search("method-override", line, re.I) and all(
            re.fullmatch(GH_API, w) or said and re.fullmatch(FIELDS, w) for w in left)
    if re.fullmatch(r"\S*py(?:thon[\d.]*)?", prog, re.I) and rest[:1] == ["-c"]:
        return len(rest) > 1 and bool(re.fullmatch(PY_LOOKS, rest[1]))
    if m := re.match(SCRIPT, line, re.I):
        return all(re.fullmatch(SCRIPT_OPT, w) for w in rest[len(m[0].split()) - 1:] if w in options)
    for head, option, most in READERS:
        if m := re.match(rf"(?:{head})(?=\s|$)", line, re.I):
            left = rest[len(m[0].split()) - 1:]
            return len([w for w in left if w in plain]) <= most and (not option or all(
                re.fullmatch(option, w) for w in left if w in options))
    return False


def reads(cmd: str) -> str:
    """"" when cmd is known to read only, by program, subcommand and options; else why Deck does not repeat it."""
    stages = _stages(strip_cd(cmd)[1])
    if stages is None:
        return "it chains commands, or writes a file (; && $( ` > or a line break)"
    odd = next((w for w in stages if not _reads(w)), None)
    return f"Deck does not know `{' '.join(odd)[:60]}` as a command that only reads" if odd else ""


def check_core(cmd: str) -> str:
    """The check a command runs, normalised (no cd prefix, no trailing pipes, single spaces); "" if not a pure check.
    Pure: it starts a recognised check, chains and writes nothing, and pipes only into readers (tail, grep...)."""
    if not cmd or not CHECKS.search(" " + cmd) or FRESH.search(" " + cmd):
        return ""
    _, rest = strip_cd(cmd)
    parts, stages = rest.split("|"), _stages(rest)
    head = parts[0]
    if not stages or len(stages) != len(parts) or CHAIN.search(head) or WRITES.search(head) or not re.match(CHECK_AT, head, re.I):
        return ""
    if not all(_reads(w) for w in stages[1:]):
        return ""
    head = re.sub(r"\s+2>&1\s*$|\s+2>&1(?=\s)", "", head)
    return " ".join(head.split())


def cwd_of(cmd: str, cwd: str) -> str:
    d, _ = strip_cd(cmd)
    if not d:
        return cwd
    d = os.path.expanduser(d)
    return d if os.path.isabs(d) else os.path.join(cwd or ".", d)


def digest(*parts: str) -> str:
    return hashlib.sha1("\0".join(parts).encode("utf-8", "replace")).hexdigest()[:16]


# ---- per-session memory (small JSON, one file per session) ----

def sess_load(sid: str, name: str) -> dict:
    try:
        with open(path("sess", f"{(sid or 'none')[:36]}.{name}.json"), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def sess_save(sid: str, name: str, d: dict) -> None:
    p = path("sess", f"{(sid or 'none')[:36]}.{name}.json")
    tmp = p + f".{os.getpid()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f)
        os.replace(tmp, p)
    except OSError:
        pass


def sess_forget(sid: str) -> None:
    """A compaction or /clear emptied the context: what a brace believed the session holds is gone."""
    d = os.path.dirname(path("sess", "x"))
    pre = f"{(sid or 'none')[:36]}."
    try:
        for n in os.listdir(d):
            if n.startswith(pre):
                os.remove(os.path.join(d, n))
    except OSError:
        pass


def load(name: str, default=None):
    try:
        with open(path(name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {} if default is None else default


def save(name: str, d) -> None:
    p = path(name)
    tmp = p + f".{os.getpid()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f, indent=0)
        os.replace(tmp, p)
    except OSError:
        pass


# ---- error fingerprints ----

def fingerprint(text: str) -> str:
    """The shape of an error with the noise out (paths, numbers, hex, quotes), hashed. "" when no error line."""
    lines = [ln for ln in text.splitlines() if re.search(
        r"\b(?:Error|Exception|FAIL(?:ED)?|error\[|error:|Traceback|panicked|AssertionError|not found|No such)\b", ln)]
    if not lines:
        return ""
    core = "\n".join(lines[-3:])
    core = re.sub(r"(?:[A-Za-z]:)?[\w.~-]*[\\/][\w./\\-]+", "<path>", core)
    core = re.sub(r"0x[0-9a-fA-F]+|\b\d+(?:\.\d+)?\b", "<n>", core)
    core = re.sub(r"'[^']*'|\"[^\"]*\"", "<q>", core)
    return digest(" ".join(core.split()))


def error_line(text: str) -> str:
    for ln in reversed(text.splitlines()):
        if re.search(r"\b(?:Error|Exception|FAIL(?:ED)?|error:|panicked)\b", ln):
            return ln.strip()[:200]
    return ""


# ---- the call log: every tool call, abstracted, for predictors and the census ----

def shape(tool: str, inp: dict) -> str:
    """A call with its specifics turned into slots: Read:py, Bash:pytest, Edit:tests/*.py, Grep, mcp__deck__deck_log."""
    if tool in ("Bash", "PowerShell"):
        cmd = str(inp.get("command") or "")
        c = check_core(cmd)
        if c:
            return f"{tool}:check:" + re.sub(r"\s.*", "", c.replace("python -m ", "").replace("python3 -m ", ""))
        _, rest = strip_cd(cmd)
        w = rest.split()
        return f"{tool}:" + " ".join(w[:2] if w and w[0] in ("git", "gh", "deck", "npm", "cargo", "go") else w[:1])
    f = str(inp.get("file_path") or inp.get("notebook_path") or inp.get("path") or "")
    if f:
        ext = os.path.splitext(f)[1].lstrip(".") or "x"
        test = "test" if re.search(r"(?:^|[\\/])tests?[\\/]|test_|_test\.", f) else ""
        return f"{tool}:{test}{':' if test else ''}{ext}"
    return tool


def log_call(sid: str, tool: str, inp: dict, ok: bool = True) -> None:
    try:
        with open(path("calls.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"t": round(time.time(), 2), "sid": sid[:12], "s": shape(tool, inp),
                                "ok": ok}) + "\n")
    except OSError:
        pass


def tail(text: str, lines: int = 25, chars: int = 2500) -> str:
    t = "\n".join(text.rstrip().splitlines()[-lines:])
    return t[-chars:]
