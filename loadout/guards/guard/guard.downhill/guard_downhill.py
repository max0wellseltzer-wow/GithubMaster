"""An edit that makes a linter, type checker or coverage config easier to pass is refused once, then put to the owner.

    UserPromptSubmit and PreToolUse (Write|Edit|MultiEdit|Bash) hook:  python -S -B .claude/hooks/guard_downhill.py
    python guard_downhill.py --selftest

A session told to make the checks green can change the checks. An edit that tightens a config, or changes anything
else in it, passes without a word. Loosening is:

    a rule       turned off or lowered (error to warn), or removed while it was on
    a list       fewer rules selected, plugins or presets; more paths or codes ignored, excluded or omitted
    a switch     strict, disallow_*, noImplicit* and the like turned off; ignore_errors, skipLibCheck and the like on
    a limit      max-* or line-length raised or dropped; fail_under or a coverage threshold lowered or dropped
    the file     deleted

Read: Write, Edit and MultiEdit of a config; in the shell `sed -i` with plain s/// and /.../d scripts, a heredoc or
`echo` written or appended to one, and `rm`. pyproject.toml, setup.cfg and tox.ini count only in their tool sections,
so a dependency change passes. A new config file passes: there is nothing to loosen.
Not seen: a config changed by a script, by cp or mv, by a sed script that is not plain, by a file it extends, or
computed in JavaScript. A `loosen: ok` or `cut: ok` line in the owner's prompt lets it through for that turn.
The config file list follows ECC's config-protection.js (MIT), which refuses every edit of these files; this asks
only about the ones that go downhill, and reads the shell too.
Cost: no model, no network, nothing printed on any other edit; a call that names no config returns at once.
"""

from __future__ import annotations

import os
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # in GithubMaster the kit's folder
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
sys.path.insert(0, str(HERE))
import hookkit as kit  # noqa: E402

STATE = "downhill.json"
OK = re.compile(r"^\s*(loosen|cut):\s*ok\b", re.I | re.M)
MOST = 200_000
SHARED = {"pyproject.toml", "setup.cfg", "tox.ini"}           # hold other things too: only tool sections are read
TOOLS = re.compile(r"^(tool[.:])?(ruff|mypy|pylint|pytest|coverage|flake8|pyright|bandit)\b|^pylint|^messages control", re.I)
CONFIG = re.compile(r"""(?ix)^(
    \.eslintrc(\..+)? | eslint\.config(\..+)? | biome\.jsonc? | \.biome\.jsonc? | \.?ruff\.toml | \.flake8 | \.?mypy\.ini |
    \.?pylintrc | pyproject\.toml | setup\.cfg | tox\.ini | pytest\.ini | \.coveragerc | tsconfig(\..+)?\.json |
    pyrightconfig\.json | \.stylelintrc(\..+)? | stylelint\.config\..+ | \.markdownlint(rc)?(\..+)? | \.shellcheckrc |
    \.golangci\.(yml|yaml|toml) | (jest|vitest)\.config\..+ | \.nycrc(\.json)? | \.pre-commit-config\.yaml |
    \.(eslint|stylelint)ignore )$""")
NAMED = re.compile(r"(?i)eslint|biome|ruff|flake8|mypy|pylint|pyproject|setup\.cfg|tox\.ini|pytest\.ini|coveragerc|tsconfig|"
                   r"pyright|stylelint|markdownlint|shellcheckrc|golangci|jest\.config|vitest\.config|nycrc|pre-commit-config")
SELECTS = {"select", "extend-select", "extend_select", "enable", "extends", "plugins", "enable_error_code", "id"}
IGNORES = {"ignore", "extend-ignore", "extend_ignore", "ignores", "ignorepatterns", "exclude", "extend-exclude", "disable",
           "disable_error_code", "omit", "ignorepath", "coveragepathignorepatterns", "testpathignorepatterns", "skips"}
STRICT = re.compile(r"^(strict\w*|disallow_\w+|warn_\w+|check_untyped_defs|noimplicit\w+|nounused\w+|noemitonerror|"
                    r"nofallthroughcasesinswitch|nouncheckedindexedaccess|exactoptionalpropertytypes|bail|recommended)$")
LAX = {"ignore_errors", "ignore_missing_imports", "skiplibcheck", "allowunreachablecode", "allowunusedlabels",
       "suppressimplicitanyindexerrors"}
CEILING = re.compile(r"^(max[-_]?\w[-\w]*|line[-_]length)$")
FLOOR = re.compile(r"^(fail[-_]under|min[-_]?\w[-\w]*|lines|branches|functions|statements)$")
LEVELS = {"off": 0, "allow": 0, "none": 0, "warn": 1, "warning": 1, "info": 1, "error": 2, "deny": 2}
PIECE = re.compile(r""""(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'|[\[\]{}(),:=]|[^\s\[\]{}(),:="']+""")
SECTION = re.compile(r"^\s*\[\[?\s*([\w.:\"' */-]+?)\s*\]\]?\s*$")


def bare(line: str) -> str:
    """The line without its comment; a # or // inside quotes stays."""
    quote = ""
    for i, ch in enumerate(line):
        if quote:
            quote = "" if ch == quote and line[i - 1] != "\\" else quote
        elif ch in "\"'":
            quote = ch
        elif (ch == "#" or ch == ";" and not line[:i].strip() or line.startswith("//", i)) and (not i or line[i - 1] in " \t,[{"):
            return line[:i]
    return line


def entries(text: str, shared: bool) -> list:
    """(section, key, values) for each setting, read the same way from JSON, JavaScript, TOML, YAML and INI: a key before
    `:` or `=`, then a scalar, a bracketed list, or the indented lines under it."""
    text = re.sub(r"(?s)(?<![\w*.\"'/])/\*.*?\*/", " ", text[:MOST])
    out, section, depth, open_, under = [], "", 0, None, None     # open_: a list still open; under: (indent, entry) of a block
    for raw in text.splitlines():
        line = bare(raw)
        if not line.strip():
            continue
        head = SECTION.match(line)
        if head and not depth and (under is None or not raw[:1].isspace()):
            section, under = head.group(1).replace('"', "").replace("'", ""), None
            continue
        words = PIECE.findall(line)
        indent = len(line) - len(line.lstrip())
        if under and open_ is None and (indent > under[0] or indent == under[0] and words[0] == "-") and not re.search(r"[:=](\s|$)", line):
            under[1][2].extend(w.strip("\"'") for w in words if w not in ("-", ",", "[", "]"))
            continue
        under = None
        i = 0
        while i < len(words):
            word = words[i]
            if open_ is not None:
                depth += (word in ("[", "(", "{")) - (word in ("]", ")", "}"))
                if depth <= 0:
                    open_, depth = None, 0
                elif depth == 1 and word not in (",", "[", "(", "{", ":", "="):
                    open_[2].append(word.strip("\"'"))
                i += 1
                continue
            if i + 1 < len(words) and words[i + 1] in (":", "=") and word not in "[]{}(),:=":
                entry = (section, word.strip("\"'").lower().removeprefix("- "), [])
                if not shared or TOOLS.match(section):
                    out.append(entry)
                value = words[i + 2] if i + 2 < len(words) else ""
                if value in ("[", "("):
                    open_, depth = entry, 1
                    i += 3
                elif value in ("", "{"):
                    under = (indent, entry) if not value else None
                    i += 3
                else:
                    entry[2].append(value.strip("\"'"))
                    i += 3
                    while words[i:i + 1] == [","] and words[i + 2:i + 3] not in ([":"], ["="]):     # INI: a=x,y
                        entry[2].extend(w.strip("\"'") for w in words[i + 1:i + 2])
                        i += 2
                    under = (indent, entry)               # INI carries a list on in the indented lines below
                continue
            i += 1
    return out


def facts(text: str, name: str) -> dict:
    """What the config holds that can be loosened: selected and ignored items, rule levels, switches and limits."""
    got = {"on": Counter(), "ignored": Counter(), "levels": {}, "strict": Counter(), "lax": Counter(), "ceil": {}, "floor": {}}
    if name.endswith("ignore"):
        got["ignored"].update(x.strip() for x in text.splitlines() if x.strip() and x.strip()[0] not in "#!")
        return got
    digits = "eslint" in name
    for section, key, values in entries(text, name in SHARED):
        first = values[0].lower() if values else ""
        if "per-file-ignores" in section or "per_file_ignores" in section:
            got["ignored"].update(f"{key}:{v}" for v in values)
        elif key in IGNORES:
            got["ignored"].update(values)
        elif key in SELECTS:
            got["on"].update(values)
        elif first in LEVELS or digits and first in ("0", "1", "2"):
            got["levels"].setdefault(key, []).append(LEVELS.get(first, int(first) if first.isdigit() else 0))
        elif STRICT.match(key) and first == "true":
            got["strict"][key] += 1
        elif key in LAX and first == "true" or key == "follow_imports" and first in ("skip", "silent"):
            got["lax"][key] += 1
        elif re.fullmatch(r"-?\d+(\.\d+)?", first):
            for kind, pattern in (("ceil", CEILING), ("floor", FLOOR)):
                if pattern.match(key):
                    got[kind].setdefault(key, []).append(float(first))
    return got


def loosened(old: str, new: str, name: str) -> list:
    """Plain words for each way `new` is easier to pass than `old`; [] when it is not."""
    name = name.lower()
    was, now, out = facts(old, name), facts(new, name), []
    gone = [x for x in was["on"] - now["on"] if not any(y == "ALL" or y and x.startswith(y) for y in now["on"])]
    if gone:
        out.append(f"no longer selects {', '.join(sorted(gone)[:5])}")
    more = [x for x in now["ignored"] - was["ignored"] if not any(x != y and x.startswith(y) for y in was["ignored"] - now["ignored"] if y.isalnum())]
    if more:
        out.append(f"now ignores {', '.join(sorted(more)[:5])}")
    for key in sorted(set(was["levels"]) | set(now["levels"])):
        a, b = was["levels"].get(key, []), now["levels"].get(key, [])
        if b.count(0) > a.count(0) or b.count(2) < a.count(2) or sum(x > 0 for x in b) < sum(x > 0 for x in a):
            out.append(f"turns down the rule {key}")
    out += [f"turns off {key}" for key in sorted(was["strict"] - now["strict"])]
    out += [f"turns on {key}" for key in sorted(now["lax"] - was["lax"])]
    for kind, pick, worse, said in (("ceil", max, lambda a, b: b > a, "raises"), ("floor", min, lambda a, b: b < a, "lowers")):
        for key, values in sorted(was[kind].items()):
            after = now[kind].get(key)
            if not after:
                out.append(f"drops the limit {key}")
            elif worse(pick(values), pick(after)):
                out.append(f"{said} {key} from {pick(values):g} to {pick(after):g}")
    return out


def substituted(script: str, text: str, extended: bool = False) -> str | None:
    """`text` after a plain sed script (s/a/b/[g], /a/d, Nd), worked out here without running sed; None when the script
    uses anything whose meaning could differ."""
    def plain(pattern: str, sep: str) -> str | None:
        pattern = pattern.replace("\\" + sep, sep)
        if re.search(r"\\[^.*\[\]^$/\\'\"+?{}()|-]|[\[]:", pattern) or not extended and re.search(r"\\[+?{}()|]", pattern):
            return None
        return pattern if extended else re.sub(r"([+?{}()|])", r"\\\1", pattern)     # without -E these are letters

    for one in [x.strip() for x in re.split(r";\s*(?=s\W|/|\d)", script) if x.strip()]:
        sub = re.fullmatch(r"(\d*)s([^\w\s\\])((?:\\.|(?!\2).)*)\2((?:\\.|(?!\2).)*)\2(g?)", one)
        cut = re.fullmatch(r"(?:/((?:\\.|[^/])*)/|(\d+))d", one)
        rows = text.split("\n")
        try:
            if sub and (found := plain(sub[3], sub[2])) is not None and not re.search(r"\\\d|\\n|&", sub[4].replace("\\&", "")):
                to = re.sub(r"\\(.)", r"\1", sub[4])
                rows = [re.sub(found, lambda _: to, r, count=0 if sub[5] else 1) if not sub[1] or n == int(sub[1]) else r
                        for n, r in enumerate(rows, 1)]
            elif cut and cut[2]:
                rows = [r for n, r in enumerate(rows, 1) if n != int(cut[2])]
            elif cut and (found := plain(cut[1], "/")) is not None:
                rows = [r for r in rows if not re.search(found, r)]
            else:
                return None
        except re.error:
            return None
        text = "\n".join(rows)
    return text


def current(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8", errors="replace") if path.is_file() else None
    except (OSError, ValueError):
        return None


def shell_changes(line: str, top: Path) -> list:
    """(path, old text, new text) for each config the command line rewrites in a way that can be read here."""
    out, into = [], top
    for argv in kit.commands(line):
        if argv[:1] == ["cd"] and len(argv) == 2:
            into = into / argv[1]
        elif argv[:1] in (["rm"], ["unlink"]) or argv[:2] == ["git", "rm"] and "--cached" not in argv:
            out += [(into / a, old, "") for a in argv[1:] if not a.startswith("-") and (old := current(into / a)) is not None]
        elif argv[:1] == ["sed"] and any(a.startswith(("-i", "--in-place")) for a in argv):
            rest, scripts = argv[1:], []
            extended = any(a in ("-E", "-r", "--regexp-extended") for a in argv)
            while rest and rest[0].startswith("-") or len(rest) > 1 and not rest[0]:
                if rest[0] == "-e" and len(rest) > 1:
                    scripts.append(rest[1])
                    rest = rest[1:]
                rest = rest[1:]
            if not scripts and rest:
                scripts, rest = rest[:1], rest[1:]
            for name in rest:
                old = current(into / name)
                new = old
                for script in scripts:
                    new = substituted(script, new, extended) if new is not None else None
                if new is not None:
                    out.append((into / name, old, new))
    _, bodies = kit.heredocs(line)
    for name in dict.fromkeys(kit.shell_writes(line)):
        old, quoted = current(into / name), re.escape(name)
        mark = re.search(r"(>>?|\btee(?:\s+-a|\s+--append)?)\s*['\"]?" + quoted + r"(?![\w./-])", line)
        if old is None or not mark:
            continue
        said = re.search(r"\b(?:echo|printf)\s+(?:-[neE]\s+)?(['\"])((?:(?!\1).)*)\1\s*>>?\s*['\"]?" + quoted, line, re.S)
        text = bodies[0] if len(bodies) == 1 else said[2].replace("\\n", "\n") if said else None
        if text is not None:
            out.append((into / name, old, old + "\n" + text if mark[1] == ">>" or mark[1].endswith(("-a", "--append")) else text))
    return out


def changes(ev: dict, top: Path) -> list:
    """(path, old text, new text) for each existing config this call rewrites."""
    ask, tool = ev.get("tool_input") or {}, ev.get("tool_name")
    if tool == "Bash":
        line = kit.command(ev)
        got = shell_changes(line, Path(str(ev.get("cwd") or top))) if NAMED.search(line) else []
    else:
        name = str(ask.get("file_path") or "")
        if not CONFIG.match(Path(name).name):
            return []
        path = Path(name) if Path(name).is_absolute() else top / name
        old = current(path)
        if old is None:
            return []
        new = str(ask.get("content") or "") if tool == "Write" else old
        for one in [] if tool == "Write" else ask.get("edits") if tool == "MultiEdit" else [ask]:
            a = str(one.get("old_string") or "") if isinstance(one, dict) else ""
            if a:
                new = new.replace(a, str(one.get("new_string") or ""), -1 if one.get("replace_all") else 1)
        got = [(path, old, new)]
    return [g for g in got if CONFIG.match(g[0].name)]


def judged(ev: dict) -> dict | None:
    given = ev.get("tool_input")
    ev = kit.as_bash({**ev, "tool_input": given if isinstance(given, dict) else {}})
    prompt = ev.get("hook_event_name") == "UserPromptSubmit"
    if not prompt and not NAMED.search(f"{kit.command(ev)} {ev['tool_input'].get('file_path') or ''}"):
        return None
    top, sid = kit.root(ev), str(ev.get("session_id") or "")
    state = kit.load(top, STATE)
    state = state if isinstance(state, dict) else {}
    ok, refused = state.get("ok") or [], state.get("refused") or []
    if prompt:
        on = bool(OK.search(kit.prompt(ev)))
        if on != (sid in ok):
            kit.save(top, STATE, {"ok": [s for s in ok if s != sid][-19:] + [sid] * on, "refused": refused})
        return None
    if sid in ok:
        return None
    found = [(path, why) for path, old, new in changes(ev, top) for why in [loosened(old, new, path.name)] if why]
    if not found:
        return None
    said = "; ".join(f"{path.name} {', '.join(why[:4])}" for path, why in found)
    key = [sid, "|".join(sorted(path.resolve().as_posix() for path, _ in found))]
    if key in refused and os.environ.get("GHM_CUT_SECOND", "").lower() != "refuse":
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason":
                f"[guard.downhill] Second try to make a check easier to pass: {said}. Allow only if you asked for this."}}
    kit.save(top, STATE, {"ok": ok, "refused": ([k for k in refused if k != key] + [key])[-50:]})
    return kit.deny(f"[guard.downhill] Refused, this makes a check easier to pass: {said}. Fix the code the check "
                    "complains about. If the rule itself is wrong, tell the owner in one line why, then try once more: "
                    "the second try goes to their permission prompt.")


def selftest() -> int:
    os.environ.pop("GHM_CUT_SECOND", None)
    top, bad = kit.sandbox(), []
    files = {
        "eslint.config.js": 'export default [{ files: ["**/*.js"], rules: {\n  "no-unused-vars": "error",\n  "eqeqeq": ["error", "always"],\n'
                            '  "no-console": "warn",\n  "max-lines": ["error", { max: 300 }],\n} }];\n',
        "ruff.toml": 'line-length = 100\n[lint]\nselect = ["E", "F", "B"]\nignore = ["E501"]\n',
        "pyproject.toml": '[project]\nname = "x"\ndependencies = ["requests", "rich"]\n[tool.mypy]\nstrict = true\n'
                          '[tool.coverage.report]\nfail_under = 80\n',
        "tsconfig.json": '{\n  "compilerOptions": { "strict": true, "target": "es2020" },\n  "exclude": ["dist"]\n}\n',
        ".flake8": "[flake8]\nmax-complexity = 10\nextend-ignore =\n    E203,\n    W503\n",
        ".pylintrc": "[MESSAGES CONTROL]\ndisable=C0114,\n        C0115\n[FORMAT]\nmax-line-length=100\n",
        ".eslintrc.yml": "extends:\n  - eslint:recommended\nrules:\n  semi: error\n  quotes: warn\n",
    }
    for name, text in files.items():
        (top / name).write_text(text, encoding="utf-8")

    def call(name: str, sid: str, **given) -> str:
        got = judged({"cwd": str(top), "session_id": sid, "hook_event_name": "PreToolUse", "tool_name": name, "tool_input": given})
        return (got or {}).get("hookSpecificOutput", {}).get("permissionDecision", "")

    def edit(name: str, old: str, new: str, sid: str) -> str:
        assert old in files[name], (name, old)
        return call("Edit", sid, file_path=str(top / name), old_string=old, new_string=new)

    downhill = [("eslint.config.js", '"no-unused-vars": "error"', '"no-unused-vars": "off"'),
                ("eslint.config.js", '  "eqeqeq": ["error", "always"],\n', ""),
                ("ruff.toml", '["E", "F", "B"]', '["E"]'), ("ruff.toml", '["E501"]', '["E501", "F401"]'),
                ("ruff.toml", "line-length = 100", "line-length = 200"), ("pyproject.toml", "strict = true", "strict = false"),
                ("pyproject.toml", "fail_under = 80", "fail_under = 20"), ("tsconfig.json", '"strict": true', '"strict": false'),
                (".flake8", "W503\n", "W503,\n    E999\n"), (".eslintrc.yml", "  semi: error\n", "  semi: off\n"),
                (".pylintrc", "C0115\n", "C0115,\n        W0611\n"), (".pylintrc", "C0114,", "C0114,W0102,")]
    uphill = [("eslint.config.js", '"no-console": "warn"', '"no-console": "error"'), ("eslint.config.js", '"**/*.js"', '"src/**/*.js"'),
              ("ruff.toml", '["E", "F", "B"]', '["E", "F", "B", "I"]'), ("ruff.toml", '["E501"]', "[]"),
              ("ruff.toml", "line-length = 100", "line-length = 88"), ("pyproject.toml", '"rich"]', '"rich", "httpx"]'),
              ("pyproject.toml", "fail_under = 80", "fail_under = 90"), ("tsconfig.json", '"es2020"', '"es2022"'),
              (".flake8", "max-complexity = 10", "max-complexity = 8"), (".eslintrc.yml", "  quotes: warn\n", "  quotes: error\n"),
              (".pylintrc", "C0114,\n        C0115", "C0115"), (".pylintrc", "max-line-length=100", "max-line-length=90")]
    for n, (name, old, new) in enumerate(downhill):
        bad += [f"loosening passed: {name}: {new or old}"] * (edit(name, old, new, f"d{n}") != "deny")
    for n, (name, old, new) in enumerate(uphill):
        bad += [f"harmless edit stopped: {name}: {new}"] * (edit(name, old, new, f"u{n}") != "")
    for line in ('sed -i \'s/"error"/"off"/\' eslint.config.js', 'sed -i.bak -e \'s/"B"//\' ruff.toml', "sed -i '/strict/d' pyproject.toml",
                 "sed -i -E 's/line-length ?= ?100/line-length = 200/' ruff.toml",
                 "cat > ruff.toml <<'E'\n[lint]\nselect = [\"E\"]\nE", "printf '[lint]\\nignore = [\"F\"]\\n' >> ruff.toml",
                 "rm eslint.config.js", "cd . && sed -i 's/fail_under = 80/fail_under = 1/' pyproject.toml"):
        bad += [f"shell loosening passed: {line}"] * (call("Bash", "s" + line, command=line) != "deny")
    for line in ("sed -i 's/es2020/es2022/' tsconfig.json", "sed -n '/strict/p' pyproject.toml", "ruff check . --config ruff.toml",
                 "sed -i 's/requests/httpx/' pyproject.toml", "cat ruff.toml > /dev/null", "rm build.log # eslint"):
        bad += [f"harmless line stopped: {line}"] * (call("Bash", "q" + line, command=line) != "")
    first = ("ruff.toml", '["E", "F", "B"]', '["E"]', "again")
    bad += ["not refused then asked"] * ([edit(*first), edit(*first)] != ["deny", "ask"])
    bad += ["new config stopped"] * (call("Write", "n", file_path=str(top / "mypy.ini"), content="[mypy]\nignore_errors = true\n") != "")
    judged({"cwd": str(top), "session_id": "o", "hook_event_name": "UserPromptSubmit", "prompt": "loosen: ok"})
    bad += ["owner's ok ignored"] * (edit(*first[:3], "o") != "")
    judged({"cwd": str(top), "session_id": "o", "hook_event_name": "UserPromptSubmit", "prompt": "carry on"})
    bad += ["the ok outlived its turn"] * (edit(*first[:3], "o") != "deny")
    for old, new, want in (('a = "x#y"\nstrict = true\n', 'a = "x#y"\n', True), ("# strict = true\n", "", False),
                           ("/* strict = true */\n", "", False), ('p = "**/*.js"\nstrict = true\nq = "*/"\n', 'p = "**/*.js"\nq = "*/"\n', True),
                           ('x = "a" # strict = true\n', 'x = "a"\n', False)):
        bad += [f"comment or quote misread: {old!r}"] * (bool(loosened(old, new, "mypy.ini")) != want)
    bad += ["sed -n Nd or an unreadable script"] * (substituted("2d", "a\nb\nc") != "a\nc" or substituted("y/a/b/", "a") is not None
                                                    or substituted("1s/a/b/;2s/a/c/", "a\na") != "b\nc")
    lax = "[mypy]\nignore_errors = true\nfollow_imports = normal\n"
    bad += ["a switch already off counted again"] * bool(loosened(lax, lax + "pretty = true\n", "mypy.ini"))
    bad += ["follow_imports = skip passed"] * (not loosened(lax, lax.replace("normal", "skip"), "mypy.ini"))
    bad += ["a second refusal forgot the first"] * ([edit("tsconfig.json", '"strict": true', '"strict": false', "two"), edit(*first[:3], "two"),
                                                    edit("tsconfig.json", '"strict": true', '"strict": false', "two")] != ["deny", "deny", "ask"])
    return kit.report("GUARD.DOWNHILL", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(judged)
