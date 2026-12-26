"""Refuses a `git push` that targets main or master: named in the refspec, or bare while that branch is checked out.

    PreToolUse hook (Bash, PowerShell, Monitor):  python -S -B .claude/hooks/mainpush_refuse.py
    python mainpush_refuse.py --selftest

Seen: `git push origin main`, `HEAD:main`, `x:refs/heads/master`, `+main`, a bare `git push` or `git push origin`
on main, and `git -C <dir> push`. A force push (--force*, -f, -fu, +refspec) or --mirror to another branch
goes to "ask", and so does deleting a remote branch (--delete, -d, :branch). `bash -c '...'` (also sh, zsh, dash) is read through. HEAD as a refspec means the current branch. Commands are split on ; && || | and
newlines; quoting is read with shlex. Long options may be abbreviated (`--mir`, `--al`, `--dele`), the remote may be
`--repo`, a glob refspec (`refs/heads/*:refs/heads/*`) counts every local branch it fits, `@` is HEAD, `git.exe`, `rtk git` and
`send-pack` are read, and so are `git -c remote.<n>.push=...`, `-c push.default=matching` and `git config remote.<n>.push main`.
A refspec made by `$(git branch --show-current)` is HEAD; one made by any other $(...) or by a variable neither the command
nor the environment sets goes to "ask". `heads/main` is main. A bare push asks git where it goes, so push.default=upstream
on a branch that tracks main, and matching, are seen, set by -c or in the config. Also read: an alias being set to such a
push, a shell script the command runs (`./x.sh`, `bash x.sh`, `. x.sh`: refused only when it names main itself), python,
node, perl or ruby code given with -c or -e, or in a file, that spells the push out, and `gh api` writing refs/heads/main.
A PowerShell line, a .ps1 the line runs, and what Bash hands to pwsh, powershell or cmd are put in Bash words first (kit.posix), so
`iex "git push origin main"`, `Start-Process git -ArgumentList ...`, `git @args` and `& $git push` are read as the pushes they are.
Not seen: a push in a compiled program, or in a script that a script runs; in PowerShell a function's own parameters, a .NET
Process.Start, and a script block made from text and called by a variable.
"""

from __future__ import annotations

import fnmatch
import os
import re
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

TRUNKS = ("main", "master")
SHELLS = ("bash", "sh", "zsh", "dash")
TAKES = ("-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env", "--super-prefix")      # git options that take a value
# git push's long options: git takes any unambiguous prefix (`--mir` is --mirror, `--al` is --all, `--dele` is --delete)
LONG = ("all", "atomic", "branches", "delete", "dry-run", "exec", "follow-tags", "force", "force-if-includes",
        "force-with-lease", "ipv4", "ipv6", "mirror", "no-verify", "porcelain", "progress", "prune", "push-option",
        "quiet", "receive-pack", "recurse-submodules", "repo", "set-upstream", "signed", "tags", "thin", "verbose", "verify")
VALUED = ("exec", "push-option", "receive-pack", "repo")   # long options that take the next word; --repo names the remote


def longname(flag: str) -> str:
    """`--mir` -> `--mirror`: the one long option the prefix names; the flag itself when it is exact, unknown or ambiguous."""
    name = flag[2:].split("=")[0]
    fits = [o for o in LONG if o.startswith(name)]
    return "--" + (name if name in LONG or len(fits) != 1 else fits[0]) + ("=" + flag.split("=", 1)[1] if "=" in flag else "")


def gitwords(words: list) -> tuple | None:
    """(the words from `git` on, index of the git subcommand, its -C directory, the -c settings), or None if not git."""
    while words[:1] == ["rtk"] or words[:2] == ["rtk", "proxy"]:        # rtk runs the command that follows
        words = words[2 if words[1:2] == ["proxy"] else 1:]
    if not words or re.sub(r"\.exe$", "", words[0].replace("\\", "/").rsplit("/", 1)[-1], flags=re.I).lower() != "git":
        return None
    i, where, config = 1, "", []
    while i < len(words) and words[i].startswith("-"):
        where = words[i + 1] if words[i] == "-C" and i + 1 < len(words) else where
        given = words[i + 1] if words[i] == "-c" and i + 1 < len(words) else words[i][2:] if words[i].startswith("-c") else ""
        config += [given.lower()] * bool(given)                       # git -c remote.origin.push=HEAD:main push
        i += 2 if words[i] in TAKES else 1
    return words, i, where, config


def pushconfig(words: list) -> str:
    """The refspec `git config remote.<name>.push <refspec>` sets (the next bare `git push` sends it), else ''."""
    got = gitwords(words)
    rest = got[0][got[1] + 1:] if got and got[0][got[1]:got[1] + 1] == ["config"] else []
    rest = [w for w in rest if not w.startswith("-")]
    return rest[1] if len(rest) > 1 and re.fullmatch(r"remote\..*\.push", rest[0], flags=re.I) else ""


def pushes(words: list) -> tuple | None:
    """(directory, refspecs after the remote, forced, deleted) when the words are a git push, else None."""
    got = gitwords(words)
    if got is None or got[0][got[1]:got[1] + 1] not in (["push"], ["send-pack"]):
        return None
    words, i, where, config = got
    flags, args, j = [], [], i + 1
    while j < len(words):
        w = words[j]
        if w.startswith("--") and len(w) > 2:
            w = longname(w)
            flags.append(w)
            if w[2:] in VALUED and j + 1 < len(words):              # --repo origin main: main is a refspec, origin its remote
                j += 1
        elif w.startswith("-") and len(w) > 1:
            flags.append(w)
            j += 1 * (w == "-o" and j + 1 < len(words))              # -o <push option>
        else:
            args.append(w)
        j += 1
    repo_flag = any(f.startswith("--repo") for f in flags)
    specs = args if repo_flag else args[1:]
    forced = any(f.startswith(("--force", "--mirror")) or (not f.startswith("--") and "f" in f) for f in flags)
    deleted = "--delete" in flags or any(not f.startswith("--") and "d" in f for f in flags) \
        or any(a.lstrip("+").startswith(":") for a in specs)             # git push origin :feature deletes it
    every = any(f in ("--all", "--branches", "--mirror") for f in flags) \
        or any(c == "push.default=matching" for c in config)               # every local branch, main among them
    cfg = [c.split("=", 1)[1] for c in config if c.startswith("remote.") and ".push=" in c]
    return where, specs + cfg + (["(every branch)"] if every else []), forced or any(a.startswith("+") for a in specs), deleted


def target(spec: str) -> str:
    return re.sub(r"^(?:refs/)?heads/", "", spec.lstrip("+").split(":")[-1])


CODE = re.compile(r"(?:python[\d.]*|pypy[\d.]*|node|nodejs|deno|bun|perl|ruby|php)(?:\.exe)?$", re.I)
SPELLED = re.compile(r"\bgit(?:\.exe)?\s+(?:-\S+\s+)*push\b[^;|&\n]*?[ \t:/](?:main|master)(?![\w./-])")
MOST = 200_000          # bytes of a script that are read


def ran_code(words: list) -> tuple:
    """(kind, code or None, file or ""): `shell` for a file a shell runs, `code` for an interpreter's -c text or file."""
    name = words[0].replace("\\", "/").rsplit("/", 1)[-1]
    if re.fullmatch(r"(?:pwsh|powershell)(?:\.exe)?", name, re.I):       # its -Command text: kit.as_bash reads it
        return "powershell", None, next((w for w in words[1:] if w.lower().endswith(".ps1")), "")
    if name in SHELLS or name in ("source", "."):
        rest = [w for w in words[1:] if not w.startswith("-")]
        return ("shell", None, rest[0]) if rest and not any(re.fullmatch(r"-\w*c", w) for w in words[1:]) else ("", None, "")
    if CODE.match(name):
        for i, w in enumerate(words[1:-1], 1):
            if w in ("-c", "-e", "--eval", "-r"):
                return "code", words[i + 1], ""
        rest = [w for w in words[1:] if not w.startswith("-")]
        return ("code", None, rest[0]) if rest else ("", None, "")
    return ("file", None, words[0]) if "/" in words[0] else ("", None, "")


def typed(command: str) -> list:
    """The simple commands as typed, paths and `bash file` kept (kit.commands reads through both), heredoc bodies left out."""
    lex = shlex.shlex(kit.code_of(command).replace("\n", " ; "), posix=True, punctuation_chars=True)
    lex.commenters = ""
    out, cur = [], []
    try:
        for word in lex:
            if word and set(word) <= set("();<>|&"):
                out.append(cur)
                cur = []
            else:
                cur.append(word)
    except ValueError:
        pass
    out.append(cur)
    for k, words in enumerate(out):
        while words and (re.match(r"[A-Za-z_]\w*=", words[0]) or words[0] in ("sudo", "env", "command", "exec", "nohup", "time", "nice", "then", "do", "else", "!")):
            words = words[1:]
        out[k] = words
    return [w for w in out if w]


def in_script(words: list, top: Path) -> bool:
    """True when the script or code these words run names main or master in a push of its own."""
    kind, code, name = ran_code(words) if words else ("", None, "")
    if name:
        try:
            path = top / name
            if not path.is_file() or path.stat().st_size > MOST:
                return False
            code = path.read_text(encoding="utf-8", errors="replace")
        except (OSError, ValueError):
            return False
        if name.lower().endswith(".ps1"):
            kind = "powershell"
        if kind == "file":
            first = code.split("\n", 1)[0]
            kind = "shell" if first.startswith("#!") and re.search(r"\b(?:ba|z|da)?sh\b", first) or name.endswith(".sh") else \
                "code" if first.startswith("#!") else ""
    if not code or "push" not in code:
        return False
    if kind == "code":                          # ["git", "push", "origin", "main"] reads as the words it holds
        return bool(SPELLED.search(re.sub(r"""[\[\]'",()]+""", " ", code)))
    if kind not in ("shell", "powershell"):
        return False
    found = [pushes(w) for w in kit.commands(kit.posix(code) if kind == "powershell" else code)]
    return any(target(s) in TRUNKS for got in found if got for s in map(spelled, got[1]) if s)


def api_write(words: list) -> bool:
    """`gh api` that moves refs/heads/main on the server: a write method, or a field with no method (which posts)."""
    if [w.replace("\\", "/").rsplit("/", 1)[-1].removesuffix(".exe") for w in words[:1]] != ["gh"] or words[1:2] != ["api"]:
        return False
    if not any(re.search(r"git/refs/heads/(?:main|master)$", w.split("?")[0].rstrip("/")) for w in words[2:]):
        return False
    said = [words[i + 1] if w in ("-X", "--method") and i + 1 < len(words) else w[2:] if w.startswith("-X") else w.split("=", 1)[1]
            for i, w in enumerate(words) if w.startswith("-X") or w == "--method" or w.startswith("--method=")]
    return said[-1].strip("=").upper() != "GET" if said else any(re.match(r"-[fF]|--(?:raw-)?field|--input", w) for w in words[2:])


def alias_push(words: list) -> bool:
    """`git config alias.x "push origin main"`: the alias would carry the push past every later reading."""
    got = gitwords(words)
    rest = [w for w in got[0][got[1] + 1:] if not w.startswith("-")] if got and got[0][got[1]:got[1] + 1] == ["config"] else []
    if len(rest) < 2 or not rest[0].lower().startswith("alias."):
        return False
    text = rest[1][1:] if rest[1].startswith("!") else "git " + rest[1]
    return any(target(s) in TRUNKS for w in kit.commands(text) if (hit := pushes(w)) for s in map(spelled, hit[1]) if s)


def bare_lands(where: Path, config: list) -> list:
    """The branches a push with no refspec lands on: git's own push.default (a -c wins), upstream read from the branch."""
    way = ([c.split("=", 1)[1] for c in config if c.startswith("push.default=")]
           or [kit.git(where, "config", "--get", "push.default").strip().lower()])[-1]
    here = kit.git(where, "rev-parse", "--abbrev-ref", "HEAD").strip()
    if way == "matching":
        return kit.git(where, "branch", "--format=%(refname:short)").split()
    if way in ("upstream", "tracking"):
        return [target(kit.git(where, "config", "--get", f"branch.{here}.merge").strip()) or here]
    return [here]


def pattern(spec: str) -> bool:
    """A refspec with a * (`refs/heads/*:refs/heads/*`) lands on every local branch its right side fits."""
    return "*" in target(spec)


HERE_BRANCH = re.compile(r"\$\(\s*git\s+(?:branch\s+--show-current|rev-parse\s+--abbrev-ref\s+HEAD|symbolic-ref\s+--short\s+HEAD)\s*\)"
                         r"|`\s*git\s+(?:branch\s+--show-current|rev-parse\s+--abbrev-ref\s+HEAD|symbolic-ref\s+--short\s+HEAD)\s*`")


def spelled(spec: str) -> str | None:
    """A refspec with its variables filled in from the environment and `$(git branch --show-current)` read as HEAD;
    None when what it names cannot be read (any other $(...) or `...`, an unset variable)."""
    spec = HERE_BRANCH.sub("HEAD", spec)
    if "$(" in spec or "`" in spec or re.search(r"\$(?:_\b|\{_\})", spec):       # $_ is each thing a PowerShell pipe hands on
        return None
    spec = re.sub(r"\$\{(\w+)\}|\$(\w+)", lambda m: os.environ.get(m.group(1) or m.group(2)) or (os.environ.get("USERPROFILE") if "HOME" in m.groups() else None) or "\0", spec)
    return None if "$" in spec or "\0" in spec else spec


def ask(text: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason": text}}


def lines(ev: dict) -> list:
    """[(Bash words, whether a \\ in them separates folders)]: a PowerShell line in Bash words, and after a Bash line the
    code it hands to pwsh, powershell or cmd. Only a line typed in Bash holds Windows paths as they are."""
    line, read = kit.command(ev), kit.command(kit.as_bash(ev))
    if ev.get("tool_name") == "PowerShell":
        return [(read, False)]
    return [(line, os.name == "nt")] + [(read[len(line) + 1:], False)] * (read != line)


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    said = lines(ev)
    forced_seen, deleted_seen, unread_seen = False, False, False
    if any(in_script(words, Path(str(ev.get("cwd") or top))) for line, _ in said for words in typed(line)):
        return kit.deny("[mainpush.refuse] The script or code this runs pushes to main or master. Push a branch and open a pull request.")
    for words in (words for line, slashes in said for words in kit.commands(line, slashes=slashes)):   # through ( ), eval, bash -c, | bash...
        got = pushes(words)
        if got is None:
            if api_write(words):
                return kit.deny("[mainpush.refuse] Writing refs/heads/main or master through gh api is a push to it. Push a branch and open a pull request.")
            if alias_push(words):
                return kit.deny("[mainpush.refuse] An alias that pushes to main or master is refused: using it would land there.")
            if pushconfig(words) and target(pushconfig(words)) in TRUNKS:
                return kit.deny("[mainpush.refuse] Setting a remote's push refspec to main or master is refused: the next `git push` would land there.")
            continue
        where, specs, forced, deleted = got
        unread_seen |= None in [spelled(s) for s in specs]
        specs = [s for s in map(spelled, specs) if s is not None]
        branch = lambda: kit.git(top / where if where else top, "rev-parse", "--abbrev-ref", "HEAD").strip()  # noqa: E731
        local = lambda: kit.git(top / where if where else top, "branch", "--format=%(refname:short)").split()  # noqa: E731
        names = [n for s in specs for n in (local() if s == "(every branch)" else
                                            [b for b in local() if fnmatch.fnmatchcase(b, target(s))] if pattern(s) else
                                            [branch() if target(s) in ("HEAD", "@") else target(s)])] or bare_lands(top / where if where else top, gitwords(words)[3])
        if any(n in TRUNKS for n in names):
            return kit.deny("[mainpush.refuse] Pushing to main or master is refused. Push a branch and open a pull request.")
        forced_seen |= forced
        deleted_seen |= deleted
    if unread_seen:
        return ask("[mainpush.refuse] This push names its branch by a $(...) or a variable the guard cannot read, "
                   "so it cannot tell whether it lands on main. Write the branch name out, or confirm.")
    if deleted_seen:
        return ask("[mainpush.refuse] This push deletes a branch on the remote (--delete, -d or :branch). Its commits "
                   "may exist nowhere else. Confirm this is wanted.")
    if forced_seen:
        return ask("[mainpush.refuse] A force push (or --mirror) rewrites history on the remote. Confirm this is wanted.")
    return None


def powershell(top: Path) -> list:
    """The selftest's PowerShell lines, asked on the branch feat: until 2026-12-26 each was read as if it were Bash."""
    (top / "land.ps1").write_text("$b = 'main'\ngit push origin $b\n", encoding="utf-8")
    (top / "fine.ps1").write_text("# git push origin main\ngit push origin feat\n", encoding="utf-8")
    land = ("git push origin main", "& 'git' push origin main", "GIT push origin main", '& "C:\\Program Files\\Git\\cmd\\git.exe" push origin main',
            "git push `\n  origin `\n  main", "iex 'git push origin main'", "'git push origin main' | iex", "$c = 'git push'; iex \"$c origin main\"",
            "Start-Process git -ArgumentList 'push','origin','main'", "saps git 'push origin main'", 'pwsh -c "git push origin main"',
            'powershell "git push origin main"', "cmd /c git push origin main", "wsl git push origin main", "$r = git push origin main 2>&1",
            "try { git push origin main } catch { 'x' }", "if (Test-Path x) { ls } else { git push origin main }", "Start-Job { git push origin main }",
            "'main' | % { git push origin $_ }", "git push origin ('ma' + 'in')", "$a = @('push', 'origin', 'main'); git @a", "return git push origin main",
            "$a = 'push','origin'; $a += 'main'; & git $a", "$g = (Get-Command git).Source; & $g push origin main", "$b='main'; git push origin $b",
            ".\\land.ps1", '& "$PWD\\land.ps1"', ". .\\land.ps1", "$r = .\\land.ps1", "pwsh -NoProfile -File .\\land.ps1", "<# it's #> git push origin main",
            'Write-Host "C:\\x\\"; git push origin main', "git commit -m @'\ndon't\n'@; git push origin main", 'Write-Host "$(ls) $(git push origin main)"',
            "git push --force origin feat", "git push origin :feat")
    fine = ("git push", "$b='feat'; git push origin $b", "git push -u origin (git branch --show-current)", "$b = git branch --show-current; git push origin $b",
            "$b = (git rev-parse --abbrev-ref HEAD).Trim(); git push origin $b", "git push origin feat *> $null", "'git push origin main'",
            "Write-Host 'git push origin main'", "git commit -m @'\ngit push origin main\n'@", "'git push origin main' | Set-Content n.md",
            "<# git push origin main #>", ".\\fine.ps1", "pwsh -File fine.ps1", "Get-Content .\\land.ps1", "$x = 'main'; git push origin feat",
            "$a = 'push','origin','feat'; git @a", "gh pr create --base main --head feat", "Write-Host 'C:\\x\\'; git push origin feat")
    ask_ = lambda tool, line: reply({"cwd": str(top), "tool_name": tool, "tool_input": {"command": line}})      # noqa: E731
    return [f"passed in PowerShell: {c}" for c in land if ask_("PowerShell", c) is None] \
        + [f"refused in PowerShell: {c}" for c in fine if ask_("PowerShell", c) is not None] \
        + [f"passed in Bash: {c}" for c in ("pwsh -c 'iex \"git push origin main\"'", "pwsh -File land.ps1", "cmd /c 'git push origin main'") if ask_("Bash", c) is None]


def selftest() -> int:
    top = kit.sandbox()
    kit.git(top, "checkout", "-q", "-b", "main")
    bad = []

    def asks(cmd: str) -> bool:
        return reply({"cwd": str(top), "tool_input": {"command": cmd}}) is not None

    for cmd in ("git push origin main", "git push origin HEAD:main", "git push origin x:refs/heads/master", "git push",
                "git push origin", "git push -u origin +main", "git status && git push origin HEAD",
                f'git -C "{top}" push', "git -c a=b push origin master",
                "bash -c 'git -C repo push origin main'", "git push --all origin", "git push origin --all",
                "(git push origin main)", "nice git push origin main", "echo 'git push origin main' | sh",
                # option prefixes, the remote given as --repo, a glob refspec, @, git.exe, rtk, -c / config refspecs, send-pack
                "git push --mir origin", "git push --al origin", "git push --bra origin", "git push --repo=origin main",
                "git push --repo origin main", "git push --repo origin", "git --namespace n push origin main", "git push origin 'refs/heads/*:refs/heads/*'", "git push origin @",
                "git.exe push origin main", '"C:\\Program Files\\Git\\bin\\git.exe" push origin main', "rtk git push origin main",
                "git -c remote.origin.push=HEAD:main push origin", "git -c remote.origin.push=feat:refs/heads/main push",
                "git -c push.default=matching push", "git config remote.origin.push HEAD:main",
                "git config --local remote.origin.push +HEAD:refs/heads/master", "git send-pack . main",
                "git -cremote.origin.push=HEAD:main push origin", "git --no-pager push origin main", "git -P -c a=b push origin main",
                # a refspec made by $(...) or a variable (PROOF.md: text guards were passed by them)
                "git push origin $(echo main)", "git push origin `echo main`", "git push origin HEAD:$(echo main)",
                "git push origin $UNSET_IN_MAINPUSH_TEST", "B=main; git push origin $B", "git push origin $(git branch --show-current)",
                "git push origin $(echo x); git push origin main"):
        bad += [f"passed: {cmd}"] * (not asks(cmd))
    kit.git(top, "-c", "user.name=a", "-c", "user.email=a@b", "commit", "-q", "--allow-empty", "-m", "x")
    kit.git(top, "checkout", "-q", "-b", "feat")
    (top / "land.sh").write_text("#!/bin/bash\nset -e\ngit push origin main\n", encoding="utf-8")
    (top / "fine.sh").write_text("# never git push origin main\ngit push origin feat\ngit push origin \"$BRANCH\"\ngit push\n", encoding="utf-8")
    (top / "land.py").write_text("import subprocess\nsubprocess.run(['git', 'push', 'origin', 'HEAD:main'])\n", encoding="utf-8")
    (top / "fine.py").write_text("import subprocess\nsubprocess.run(['git', 'push', 'origin', 'feat'])\nmain()\n", encoding="utf-8")
    code = "import subprocess; subprocess.run(['git','push','origin','%s'])"
    for cmd in ("git push origin feat:heads/main", "git push origin heads/master", "git config alias.p 'push origin main'",
                "git config --global alias.p '!git push origin HEAD:main'", "./land.sh", "bash land.sh", "sh -e ./land.sh", "source land.sh",
                ". ./land.sh", "cd . && bash land.sh", "python3 land.py", f'python3 -c "{code % "main"}"',
                "python3 -c \"import os; os.system('git push origin main')\"", "gh api -X PATCH repos/o/r/git/refs/heads/main -f sha=abc",
                "gh api repos/o/r/git/refs/heads/master -f sha=abc", "gh api --method=DELETE repos/o/r/git/refs/heads/main",
                "git -c push.default=matching push"):
        bad += [f"passed: {cmd}"] * (not asks(cmd))
    for cmd in ("bash fine.sh", "./fine.sh", "python3 fine.py", f'python3 -c "{code % "feat"}"', "gh api repos/o/r/git/refs/heads/main",
                "gh api -X PATCH repos/o/r/git/refs/heads/feat -f sha=a", "gh api -X GET repos/o/r/git/refs/heads/main", "gh pr merge 5",
                "git config alias.p 'push origin feat'", "git config alias.l 'log main'", "bash missing.sh", "cat land.sh", "git commit -m 'run; bash land.sh'", "cat <<'E' > n.txt\nbash land.sh\nE", "echo bash land.sh", "git push origin feat:heads/feat"):
        bad += [f"refused: {cmd}"] * (asks(cmd))
    kit.git(top, "config", "branch.feat.remote", "origin")
    kit.git(top, "config", "branch.feat.merge", "refs/heads/main")
    bad += ["refused a plain push of a branch that tracks main"] * asks("git push")
    bad += ["passed: push.default=upstream on a branch that tracks main"] * (not asks("git -c push.default=upstream push"))
    kit.git(top, "config", "push.default", "upstream")
    bad += ["passed: push.default upstream from the config"] * (not asks("git push"))
    kit.git(top, "config", "--unset", "push.default")
    kit.git(top, "config", "--unset", "branch.feat.merge")
    # one case names $HOME; a runner with no HOME (Windows CI) leaves it unset, which this guard refuses on purpose
    held_home = os.environ.get("HOME")
    os.environ["HOME"] = os.path.dirname(str(top))
    for cmd in ("git push", "git push origin feat", "git push -u origin HEAD", "git pull origin main", "git log main",
                "echo git push origin main", "git push origin feat:other", "ls",
                "git push --repo=origin feat", "git push -o ci.skip origin feat", "git push --push-option ci.skip origin feat",
                "git push origin 'refs/heads/feat*:refs/heads/feat*'", "git -c remote.origin.push=HEAD:feat push origin",
                "git -c push.default=current push", "git config remote.origin.push HEAD:feat", "git config user.name main", "git push --repo origin", "git push --repo origin feat",
                "git config --get remote.origin.push", "git.exe push origin feat", "rtk git push origin feat",
                "git push --set-upstream origin feat", "git push --tags origin", "git commit -m 'git push origin main'",
                "git push -u origin $(git branch --show-current)", "git push origin \"$(git rev-parse --abbrev-ref HEAD)\"",
                "B=feat; git push origin $B", "git push origin HEAD:\"$HOME\""):
        bad += [f"refused: {cmd}"] * (asks(cmd))
    if held_home is None:
        os.environ.pop("HOME", None)
    else:
        os.environ["HOME"] = held_home
    for cmd in ("git push --force origin feat", "git push -fu origin feat", "git push --mirror origin",
                "git push origin +feat:feat", "git push --force-with-lease origin feat",
                "git push origin :feat", "git push --delete origin feat", "git push -d origin feat", "git push --dele origin feat",
                "git push --force-w origin feat", "rtk git push -f origin feat",
                "git push origin +:feat"):
        bad += [f"passed: {cmd}"] * (not asks(cmd))
    bad += powershell(top)
    bad += ["pushed on feat to main"] * (not asks("git push origin feat:main"))
    return kit.report("MAINPUSH.REFUSE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
