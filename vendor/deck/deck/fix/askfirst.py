"""Two tool calls that need Max's yes first, from Max's SLOPOG archive (LEX-C v1):

- readstain: reading a secrets file (.env, keys, tokens) puts the secret into the context for the rest of the session,
  where every later turn, summary and handoff can carry it. To know a key is set, test for it instead
  (`grep -c '^NAME=' .env`, `test -f`), which does not print it.
- dashkey: Max's dashboard (deck serve) acts on any request that carries the key in DECK_HOME/web_token. A session
  runs as the same user, so it could read the key (readstain covers the file) or post to the dashboard's /act
  itself: pressing Max's buttons (run, approve, autorun). The same for the control server's /api/card and /api/run,
  with a surface token from DECK_HOME/control_tokens.json. Max is asked first. A speed bump, not a wall: the same OS
  user can always reach the same files.
- selfgrant: a session editing its own permission or hook settings (.claude/settings*.json, .claude/hooks/, .mcp.json,
  ~/.claude.json) can give itself more than Max gave it.

The hook answers "ask": Claude Code shows Max the call and he decides. Off: "ask_first": false in config.json.
No Deck imports: the fast hook path loads it too.
"""
import json
import os
import re

# One list of secrets files. ALSO: names a command mentions without reading the file too (`e.key` in a script, `-f
# secrets.yaml`), so in a shell they count only as the file a reader is given. live_token: hooks.py refuses it outright.
# A file named credentials is ~/.aws/credentials; src/credentials is a folder of code, so where a folder may be meant
# (grep, rg, diff, the Grep tool) it counts only below a folder with a dot.
SURE = (r"\.env(?:\.(?![\w.-]*(?:example|sample|template|dist)\b)[\w.-]+)?|\.netrc|\.pgpass|id_(?:rsa|dsa|ecdsa|ed25519)|"
        r"[\w.-]+\.(?:pem|p12|pfx)|\.?credentials\.json|(?:web|gateway)_token|control_tokens\.json")
ALSO = (r"\.npmrc|\.pypirc|\.[\w-]+[\\/](?:[\w-]+[\\/])*credentials|[\w.-]+\.key|"
        r"secrets?\.(?:json|ya?ml|toml|env)")
SECRET_NAME = re.compile(rf"(?:^|[\\/])(?:{SURE}|{ALSO}|credentials)$", re.I)
SECRET_WORD = re.compile(rf"(?:^|[\s\"'=/\\])({SURE})(?=$|[\s\"';|&)])", re.I)
GIVEN = re.compile(r"(?:^|[|(`])\s*(?:(?:sudo|do|then|else|if|while|until|!|\{|time|nohup|timeout\s+\S+|\w+=[^\s|]*)\s+|"
                   r"xargs\s+(?:-\S+\s+)*)*(?-i:(?:cat|type|less|more|head|tail|bat|nl|strings|xxd|od|base64|Get-Content|gc|"
                   r"sed|awk|jq|cut|sort|uniq|vim?|view)"
                   rf"\s[^|(]*?(?<=[\s\"'=/\\])((?i:{SURE}|{ALSO}|credentials))|"
                   rf"(?:e?grep|rg|diff)\s[^|(]*?(?<=[\s\"'=/\\])((?i:{SURE}|{ALSO})))(?=$|[\s\"';|&)])", re.I)
# These four are strings, compiled when a command calls for them: every tool call loads this file.
GIT_SHOW = r"\bgit\s+(?:-C\s+\S+\s+|-\S+\s+)*(?:show|cat-file)\s([^|]*)"
AT_COMMIT = rf"[^\s\"']:(?:[^\s\"':]{{0,200}}/)?({SURE}|{ALSO})(?=$|[\s\"')])"  # HEAD:config/.env
# `cat <.env`: a file given with <, and the program that gets it. <<, <( and <& are none; nor is a < in quotes.
INPUT = r"""\\.|<<<?|<[(&]|(?P<fd>\d?)<>?\s*(?P<file>"[^"]*"|'[^']*'|[^\s"'<>;|)]+)|"[^"]*"|'[^']*'"""
BEFORE = (r"[\s({!&]*(?:(?:sudo|do|then|else|(?:if|elseif|foreach|while)\s*\( \)|if|while|until|try|catch|finally|time|nohup|command|env|"
          r"npx(?:\s+-\S+)*|cmd(?:\.exe)?\s+/c|timeout\s+\S+|\$\w+\s*=|\w+=(?:\"[^\"]*\"|'[^']*'|\S*)(?=\s))[\s({!]+)*")
FED_TO = BEFORE + r"(?:\S*/)?([^\s\"']*)"
FILTERS = r"tee|dd|tac|rev|fold|fmt|paste|column|expand|iconv|perl|ruby|awk|gawk"  # beside READS: these print what they are fed
OPENS = (rf"\b(?:open|readFile(?:Sync)?|Path(?=\([^()]*\)\.read_))\(\s*r?\\?['\"](?:[^'\"]*[\\/])?({SURE}|{ALSO})"
         r"\\?['\"]\s*(?:\)|,(?!\s*(?:mode\s*=\s*)?\\?['\"][wax]))")
PRINTS = re.compile(r"^\s*(?:do\s+|\{\s+)?(?:echo|printf|cat|print)\b(?!.*>)", re.I | re.S)
# what a search or filter looks for is no file: `grep -rn e.key src`
PROGRAM = re.compile(r"\b(?:e?grep|rg|jq|sed|awk)\s+(?:--?g(?:lob)?[ =]\S+\s+|--arg(?:json)?\s+\S+\s+\S+\s+|"
                     r"-\w*[ABCmtT]\s+\w+\s+|-(?![ef]\S|-regexp|-file|-expression)\S+\s+)*"
                     r"('[^']*'|\"(?:[^\"\\]|\\.)*\"|[^\s'\"|-][^\s|]*)")
# a file that is written, left out of a search or given to a program as its environment: its lines are not shown
UNSEEN = re.compile(r"\d?>>?\s*(?:\"[^\"]*\"|'[^']*'|[^\s\"'>]+)|\s--(?:exclude(?:-dir|-from)?|env-file)[= ]\S+")
READS = re.compile(r"\b(?:cat|type|less|more|head|tail|bat|nl|strings|xxd|od|base64|Get-Content|gc|cp|copy|scp|"
                   r"curl|source|python\d?|node|grep|egrep|rg|sed|awk|cut|sort|uniq|jq|tr|diff|vim?|view|Select-String|"
                   r"showmax)\b", re.I)
QUOTED = r"'[^']*'|\"(?:[^\"\\]|\\.)*\""
# How a command line falls into commands (_commands). A shell's `'`, `$'` and `"`; PowerShell escapes with ` and has @' '@.
CUT = r"(?P<cut>;+|&&|\|\||(?<![<>|])&(?![>&])|\n)|(?P<rem>(?<![^\s;&|(])\#[^\n]*)"
SIGNS = re.compile(rf"(?P<text>'[^']*'|\$'(?:[^'\\]|\\.)*')|(?P<esc>\\.)|(?P<sub>\$\(|[<>]\()|{CUT}|"
                   r"""[()`"]|[^\\'"$()`;&|\#\n<>]+|.""", re.S)
SIGNS_PS = (r"""(?P<text>@'\r?\n.*?\n'@|@"\r?\n.*?\n"@|'(?:[^']|'')*')|(?P<esc>`.)|(?P<sub>\$\()|""" + CUT +
            r"""|[()"]|[^`@'"$();&|\#\n<>]+|.""")
IN_TEXT = {False: r"""\\.|\$\(|[`"]|[^\\$`"]+|.""", True: r"""`.|""|\$\(|"|[^`$"]+|."""}
HERE = re.compile(r"(?<!<)<<-?[ \t]*(\\|[\"']?)([A-Za-z_][\w.-]*)[\"']?(?!<)")
SHELL = r"(?:^|[\s/])(?:(?:ba|z|da|k|fi)?sh|pwsh|powershell|cmd|su)(?:\.exe)?(?=\s|$)"
HOSTS = r"(?:^|[\s/])(?:eval|ssh|wsl|tmux|screen|watch|adb|iex|Invoke-Expression)(?:\.exe)?\s"
# a quoted text that is a command itself: bash -c '...', ssh host '...'
SCRIPT = re.compile(rf"{SHELL}(?:.*\s)?[-/]\w*c(?:ommand)?\s+$|{HOSTS}", re.I | re.S)
PROGRAMS = re.compile(r"(?:^|[\s/\\(])(?:python[\d.]*|py|node)(?:\.exe)?(?=\s|$)", re.I)
RUNS = r"\b(?:system|popen|run|call|check_output|exec\w*|spawn\w*)\([^\n;]*"
IN_PLACE = rf"\b(?:sed|perl)\s+(?:(?:-|{QUOTED})(?:{QUOTED}|[^\s'\"|])*\s+)*-(?:i|[\dacdelnprstuwz]+i(?![a-z])|-in-place)"
OWN = r"\.claude[\\/]settings(?:\.local)?\.json|\.claude\.json|\.mcp\.json|managed-settings\.json"
SETTINGS = re.compile(rf"(?:^|[\\/])(?:{OWN}|\.claude[\\/]hooks[\\/][^\\/]+)$", re.I)
# looked for in one word at a time: a pattern that also asked for the path before it took a second on a long word
WORD = re.compile(r"[^\s\"'>]+")
SETTINGS_WORD = re.compile(rf"(?:^|[=/\\])(?:{OWN}|\.claude[\\/]hooks(?:[\\/](?!__pycache__)[^\\/;|&)]*)?)(?=$|[;|&)])", re.I)
WRITE_TO = re.compile(r">>?\s*[\"']?$|(?<![=-])>\s*(?:\"[^\"]*|'[^']*)$|(?:^|[|(])\s*(?:sudo\s+)?"
                      r"(?:tee|truncate|rm|del|Remove-Item|Set-Content|Add-Content|Out-File)\b[^|]*$"
                      rf"|{IN_PLACE}|\btee\s+(?:-a\s+)?$", re.I)
MOVE_INTO = re.compile(r"^\s*(?:(?:if|elif|while|until|then|else|do|!|\( \)|[({])\s*)*(?:sudo\s+)?(?:cp|mv|install|ln|copy|move|Copy-Item|Move-Item)\b", re.I)
# what may follow the target of a copy: 2>/dev/null, -Force, a pipe, a remark
AFTER = re.compile(r"[&\d]?>>?\s*(?:&\d|\S+)|\s-(?:ErrorAction|ea)\s+\w+|\s-[\w-]+|[|#].*", re.S | re.I)
# `cd .claude && ... > settings.json`
MOVES = re.compile(r"^\s*(?:(?:if|then|elif|else|while|until|do|!|\{)\s+)*(?:(cd|Set-Location|sl)|(pushd|Push-Location)|(popd|Pop-Location))"
                   r"(?:\s+(?:\"([^\"]*)\"|'([^']*)'|([^\s\"']*)))?", re.I)
BARE = re.compile(r"(^|[\s\"'>=])(?:\./)?(?=settings(?:\.local)?\.json|hooks[\\/]|"
                  r"[\w.-]+\.(?:sh|py|m?js|ts|ps1|cmd|bat)\b)", re.I)
# commands that write those files without naming them: `forge remove . --yes`, `deck uninstall .`, `claude mcp add ...`
PATH_TO = r"""(?:"[^"]*[\\/]|'[^']*[\\/]|[^\s"']*[\\/]|["'])?"""
SWITCHES = (rf"{BEFORE}(?:uvx?\s+(?:run\s+)?)?(?:{PATH_TO}(?:python[\d.]*|py)(?:\.exe)?[\"']?(?:\s+-(?![mX])\S*|\s+-X\s*\S+)*\s+"
            rf"(?:-m\s*(?=(?:deck|dechch|forge)\s)|(?={PATH_TO}(?:applyGHM|install)\.py)))?"
            rf"{PATH_TO}(?:(?:deck|dechch|forge|ghm)(?:\.exe|\.cmd|\.ps1)?[\"']?(?:\s+--?\w\S*)*\s+"
            r"(?:install(?:-memory)?|uninstall|apply|remove|boot|unboot|update)(?![\w-])|"
            r"claude(?:\.exe|\.cmd)?[\"']?(?:\s+--?\w\S*)*\s+(?:mcp\s+(?:add|remove)|config\s+(?:set|add|remove)|"
            r"plugins?\s+(?:(?:un)?install|enable|disable|marketplace\s+(?:add|remove)))(?![a-z])|applyGHM\.py|install\.py)")
SWITCH_WORDS = ("install", "remove", "apply", "boot", "update", "mcp", "config", "able")
ONLY_SHOWS = r"\s(?:--(?:plan|check|help|dry-run)|-h)(?=\s|$)"


def _switches(st: str) -> str:
    """The words of this shell statement that change the settings by another program's hand, or ''."""
    for part in st.split("|"):
        m = re.match(SWITCHES, part, re.I)
        if m and not re.search(ONLY_SHOWS, re.split(r"\s--(?=\s)", part)[0]) and not (
                m[0].lower().endswith("install.py") and not re.search(r"[\\/]guards[\\/]\S*install\.py$", m[0], re.I)):
            return " ".join(m[0].split())[-60:].lstrip("& ")
    return ""


PRESENCE = re.compile(r"(?-i:\bgrep\s+-[a-zA-Z]*[cqlL])|\btest\s+-[efs]\b|\[\s+-[efs]\b|\bTest-Path\b|\bls\b|\bwc\s+-l\b", re.I)
HOST_PORT = re.compile(r"(?<![\w.-])(\[[0-9a-f:.]+\]|[\w.-]+):\d+/", re.I)
DASH_ACT = re.compile(HOST_PORT.pattern + r"[/.]*act\b", re.I)
CARD = re.compile(r"/api/(?:card|run)\b")  # deck control serve; many a dev server has such a path too, hence:
SURFACE = re.compile(r":8767/|X-Deck-Control", re.I)
EDITS = {"Edit": "file_path", "Write": "file_path", "MultiEdit": "file_path", "NotebookEdit": "notebook_path"}


def _loopback(host: str) -> bool:
    """The host of an address is this machine, however it is written: localhost, 127.1, 0.0.0.0, 2130706433, [::1]."""
    import ipaddress
    import socket
    h = host.strip("[]").rstrip(".").lower()
    if h == "localhost" or h.endswith(".localhost"):
        return True
    try:
        ip = ipaddress.ip_address(h if ":" in h else socket.inet_aton(h))  # it reads numbers as curl and a browser do
    except (ValueError, OSError):
        return False
    ip = getattr(ip, "ipv4_mapped", None) or ip
    return ip.is_loopback or ip.is_unspecified


def on() -> bool:
    home = os.environ.get("DECK_HOME") or os.path.join(os.path.expanduser("~"), ".deck")
    try:
        with open(os.path.join(home, "config.json"), encoding="utf-8-sig") as f:
            return json.load(f).get("ask_first", True) is not False
    except (OSError, ValueError, AttributeError):
        return True


def _without_bodies(cmd: str) -> tuple:
    """(the command without its heredocs, [(the command that gets it, the text, whether the shell fills it in)])."""
    lines = re.sub(r"\\\r?\n", " ", cmd).split("\n")
    ends = {ln.rstrip("\r").lstrip("\t"): i for i, ln in enumerate(lines)}
    kept, bodies, i = [], [], 0
    while i < len(lines):
        ln = lines[i]
        kept.append(ln)
        i += 1
        for m in HERE.finditer(ln):
            if ends.get(m[2], -1) < i:  # no such end: `$((1 <<n))`, or a word about it
                continue
            j = i
            while lines[j].rstrip("\r").lstrip("\t") != m[2]:
                j += 1
            piped = re.match(r"[^;&|]*\|(?!\|)([^;&|]*)", ln[m.end():])
            bodies.append((re.split(r"[;&|(]", ln[:m.start()])[-1] + " " + (piped[1] if piped else ""), "\n".join(lines[i:j]), not m[1]))
            i = j + 1
    return "\n".join(kept), bodies


def _commands(cmd: str, ps: bool = False, words: bool = False) -> tuple:
    """([(one command, the folder a `cd` before it went to)], [program text given to python or node]).
    words: for a reader that takes commands apart word by word (deck/sessions/freeze.py): quoted text stays as it is
    written, and what stands before and after a | are two commands.

    What stands in quotes, in a heredoc or after a # is text, not a command: it is left out where it holds a separator,
    and judged by itself where a shell gets it (bash -c, ssh host, bash <<E) or fills it in ("$(cat .env)"). A `cd` in ( )
    ends with them."""
    out, programs, todo = [], [], [(cmd, "", 0)]
    while todo:
        text, start, deep = todo.pop()
        if not ps:
            text, bodies = _without_bodies(text)
            for who, body, filled in bodies if deep < 5 else ():
                if re.search(rf"{SHELL}|{HOSTS}", who, re.I):
                    todo.append((body, start, deep + 1))
                elif PROGRAMS.search(who):
                    programs.append(body)
                elif filled and re.search(r"\$\(|`", body):
                    todo.append(('"' + body.replace('"', "") + '"', start, deep + 1))
        stack = [_Open("", [start], words)]
        signs, in_text = re.compile(SIGNS_PS, re.S) if ps else SIGNS, re.compile(IN_TEXT[ps], re.S)
        pos = 0
        while pos < len(text):
            top = stack[-1]
            m = (in_text if top.kind == '"' else signs).match(text, pos)
            t, pos = m[0], m.end()
            if top.kind == '"':
                if t == '"' or t in ("$(", "`"):
                    m = None
                else:
                    top.add(t)
                    continue
            if m and m["text"]:
                if t[0] == "$":  # $'It\'s': one text; the ' in it is left out, as no reader after this knows the \'
                    t = "'" + t[2:-1].replace("\\'", "") + "'"
                top.quoted(t, t.strip("@'\""), todo, programs, deep)
            elif m and (m["cut"] or words and t == "|"):
                top.end(out)
            elif m and m["rem"]:
                pass
            elif t == '"' and top.kind == '"':
                stack.pop()
                whole = "".join(top.now)
                stack[-1].quoted(f'"{whole}"', re.sub(r'\\(["$`\\])', r"\1", whole), todo, programs, deep, top.text)
            elif t == ")" and top.kind in ("(", "$(") or t == "`" and any(x.kind == "`" for x in stack):
                while True:
                    done = stack.pop()
                    done.end(out)
                    if done.kind in ("`" if t == "`" else ("(", "$(")):
                        break
                stack[-1].now.append(done.whole(t))
            elif t in ("(", "`", '"') or m is None or m["sub"]:
                stack.append(_Open("$(" if t in ("<(", ">(") else t, list(top.here), words))
            elif t == ")":  # `a) cat .env;;` in a case
                top.end(out)
            else:
                top.now.append(t)
        for left in reversed(stack):  # a quote or bracket with no end: judged as if there were none
            for part in re.split(r"[;\n]|&&", "".join(left.now)) if left.kind == '"' else ():
                out += [(part.strip(), left.here[-1])] if part.strip() else []
            left.end(out)
    return out, programs


class _Open:
    """A bracket, a "text" or the command line itself, while _commands reads on in it."""

    def __init__(self, kind: str, here: list, words: bool = False):
        self.kind, self.here, self.words = kind, here, words
        self.now, self.all, self.text, self.was = [], [], False, ""

    def add(self, t: str) -> None:
        self.now.append(t)
        self.text = self.text or bool(re.search(r"[;|\n]|&&", t))

    def quoted(self, t: str, inner: str, todo: list, programs: list, deep: int, text=None) -> None:
        before = "".join(self.now[-40:])
        if deep < 5 and SCRIPT.search(before):
            todo.append((inner, self.here[-1], deep + 1))
        elif PROGRAMS.search(before):
            programs.append(inner)
        if self.words:
            return self.now.append(t)
        text = re.search(r"[;|\n]|&&", t) if text is None else text
        self.now.append(t[0] + "x" + t[0] if text else t if self.kind == '"' else re.sub(r"\(|`" if t[0] == "'" else r"(?<!\$)\(", "_", t))

    def end(self, out: list) -> None:
        """The command read so far is whole."""
        st, self.now = "".join(self.now).strip(), []
        if not st:
            return
        out.append((st, self.here[-1]))
        self.all.append(st)
        m = MOVES.match(st)
        if m and m[3]:
            self.here = self.here[:-1] or [""]
        elif m:
            to, now = m[4] or m[5] or m[6] or "", self.here[-1]
            now, self.was = (self.was if to == "-" else _into(now, to)), now
            self.here = [*self.here[-40:], now] if m[2] else [*self.here[:-1], now]

    def whole(self, close: str) -> str:
        """What stands for it in the command around it: `head $(find . -name .env)` is judged whole as well."""
        if self.kind == "(":
            return "( )"
        inner = " ; ".join(self.all)
        return self.kind + (inner if len(inner) < 2000 else "") + close


def _into(here: str, to: str) -> str:
    if not to or re.match(r"[~/\\$%]|[A-Za-z]:", to):
        return to.rstrip("\\/")
    parts = [x for x in here.split("/") if x]
    for x in re.split(r"[\\/]", to):
        if x == ".." and parts and parts[-1] != "..":
            parts.pop()
        elif x not in ("", "."):
            parts.append(x)
    return ("/" if here.startswith("/") else "") + "/".join(parts[-40:])


def _fed(st: str) -> list:
    """[(the program, the secrets file that a `<` gives it, the program's words)]; the program is "" in `$(<.env)`."""
    out = []
    for part in st.split("|") if "<" in st else ():
        for m in re.finditer(INPUT, part):
            f = (m["file"] or "").strip("\"'").rstrip(" ")
            if any(SECRET_NAME.search(x) for x in (f, f.replace("*", ""))):
                rest = part[:m.start()] + " " + part[m.end():]
                out.append((re.match(FED_TO, rest)[1], re.split(r"[\\/]", f)[-1], rest + (f" <&{m['fd']}" if m["fd"] else "")))
    return out


def _reads(st: str) -> str:
    """The secrets file whose lines this shell statement prints, or ''. What xargs starts is judged by itself: the
    harmless `grep -l KEY .env` hands the name on to it. A file it writes (sed -i, `> .env`) it does not print."""
    if re.search(IN_PLACE, st) and "|" not in st:
        return ""
    for prog, name, words in _fed(st):
        if (not prog or READS.fullmatch(prog) or re.fullmatch(FILTERS, prog)) and not PRESENCE.search(words):
            return name
    files = UNSEEN.sub(" ", PROGRAM.sub(lambda m: m[0][:m.start(1) - m.start()], st))
    if MOVE_INTO.search(st) and "|" not in files:
        files = re.sub(r"\s\S+[\s}]*$", "", files)  # `cp .env.example .env`, also in { }
    m = READS.search(st) and SECRET_WORD.search(files) or GIVEN.search(files)
    shown = not m and "git" in files and re.search(GIT_SHOW, files, re.I)
    if shown:
        m = re.search(AT_COMMIT, shown[1], re.I)
    if not (m or shown) and "*" in files:  # what `.env*` and `*.key` may stand for
        m = GIVEN.search(files.replace("*", "")) or GIVEN.search(files.replace("*", "x"))
    prints = m and (shown or any(READS.search(x) and not PRESENCE.search(x) for x in st.split("xargs")))
    return re.split(r"[\\/]", next(x for x in m.groups() if x))[-1] if prints else ""


def _shell_reads(commands: list, programs: list) -> str:
    """The first secrets file that a command prints, a loop prints line by line, or a program opens to read."""
    loop, last, held = False, "", {}  # held: what stands for a file's lines from here on ($x, or <&3) -> the file
    for st, _ in commands:
        for prog, name, words in _fed(st):
            if loop and prog in ("done", "}") or prog == ")" and PRINTS.search(last):
                return name
            if prog in ("read", "mapfile", "readarray"):
                got = re.findall(r"\s([A-Za-z_]\w*)(?=\s|$)", words.split(prog, 1)[1]) or ["REPLY", "MAPFILE"]
                held.update({rf"\$\{{?{v}\b": name for v in got})
            elif prog == "exec":
                held[re.escape(words.split()[-1]) + r"\b"] = name
        if held and (PRINTS.search(st) or READS.match(st.strip())):
            for how, name in held.items():
                if re.search(how, st):
                    return name
        loop = not re.match(r"\s*(?:while|for|until)\b", st) and (loop and not st.startswith("{") or bool(PRINTS.search(st)))
        last = st
        name = _reads(st)
        if name:
            return name
    for text in programs:  # python and node must open the file to read, or start a command that does
        m = re.search(OPENS, text, re.I)
        name = m[1] if m else next((x for x in (_reads(r[0]) for r in re.finditer(RUNS, text, re.I)) if x), "")
        if name:
            return name
    return ""


def why(tool: str, inp) -> str:
    """'' when the call may go; else the reason Max is asked first."""
    if not isinstance(inp, dict):
        return ""
    paths = []
    if tool == "Read":
        paths = [inp.get("file_path")]
    elif tool == "Grep" and inp.get("output_mode") == "content":  # its other modes print names and counts
        glob = str(inp.get("glob") or "")
        at = str(inp.get("path") or "")
        folder = re.search(r"(?:^|[\\/])credentials$", at, re.I) and not re.search(rf"(?:^|[\\/])(?:{ALSO})$", at, re.I)
        paths = ["" if folder and not os.path.isfile(at) else at, glob.replace("*", ""), glob.replace("*", "x")]
    elif tool.startswith("mcp__") and "showmax" in f"{tool} {inp.get('name')}":  # Deck puts the file into the shared state
        args = inp.get("args") or inp
        try:
            args = json.loads(args) if isinstance(args, str) else args
            paths = [args.get("ref")] if args.get("kind") == "file" else []
        except (ValueError, AttributeError):  # deck_tool refuses such args itself
            pass
    for p in paths:
        if SECRET_NAME.search(str(p or "")):
            return (f"deck (readstain): {os.path.basename(str(p))} looks like a secrets file; reading it puts its values in "
                    "this session's context for good. To check a key is set, use grep -c '^NAME=' FILE instead.")
    if tool in ("Bash", "PowerShell"):
        cmd = str(inp.get("command") or "")
        commands, programs = _commands(cmd, tool == "PowerShell")
        name = _shell_reads(commands, programs)
        if name:
            return (f"deck (readstain): this command reads {name}, which looks like a secrets file; its values "
                    "would stay in this session's context. To check a key is set, use grep -c '^NAME=' FILE instead.")
        if any(x in cmd.lower() for x in SWITCH_WORDS):  # its pattern is not compiled for every call
            said = next(filter(None, (_switches(st) for st, _ in commands)), "")
            if said:
                return (f"deck (selfgrant): `{said}` changes Claude Code's permissions, hooks or MCP servers; a session changing "
                        "them can give itself more than the user gave it.")
        for st, here in commands:
            inside = re.search(r"\.claude(?:[\\/]hooks)?$", here)
            if inside:
                st = BARE.sub(lambda m: f"{m.group(1)}{inside[0]}/", st)
            own = [(w.start(), w[0][:x.end()]) for w in WORD.finditer(st) for x in [SETTINGS_WORD.search(w[0])] if x]
            for at, name in own[-50:]:  # each reads all that stands before it: a bound, so no text stalls the hook
                before = st[:at]
                if WRITE_TO.search(before) and not before.rstrip().endswith("<") or (
                        MOVE_INTO.search(st) and not AFTER.sub("", st[at + len(name):]).strip(" \t\"')&}")):
                    return (f"deck (selfgrant): this command writes {name}, which holds Claude Code's permissions, "
                            "hooks or MCP servers; a session changing it can give itself more than the user gave it.")
        if any(map(_loopback, DASH_ACT.findall(cmd))):
            return ("deck (dashkey): this command posts to a Deck dashboard's /act, which presses the user's buttons "
                    "(run, approve, autorun). The user decides.")
        if CARD.search(cmd) and (SURFACE.search(cmd) or "token" in cmd.lower() and
                                 any(map(_loopback, HOST_PORT.findall(cmd)))):
            return ("deck (dashkey): this command posts to Deck's control server (/api/card, /api/run), which presses the "
                    "user's buttons (run, approve). The user decides.")
    if tool.startswith("mcp__") and re.search(r"deck_(?:un)?boot\b", f"{tool} {inp.get('name')}"):
        return "deck (selfgrant): this writes hooks and an MCP server into the folder's settings, which every session there gets."
    if tool in EDITS:
        p = str(inp.get(EDITS[tool]) or "")
        if SETTINGS.search(p.replace("\\", "/")):
            return (f"deck (selfgrant): {p} holds Claude Code's permissions, hooks or MCP servers; a session changing "
                    "it can give itself more than the user gave it.")
    return ""


def answer(tool: str, inp) -> str:
    """The PreToolUse hook output (ask Max) or ''."""
    w = why(tool, inp) if on() else ""
    if not w:
        return ""
    return json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                                              "permissionDecisionReason": w}})
