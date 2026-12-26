"""pc <folder> <step>...: one single-line PowerShell 5 command per step, each one first going to <folder> and
refusing to run anywhere that is not a git checkout. Code only, no model.

    python guide_pc.py C:\\GithubMaster "git pull" "cp a.txt b.txt && python3 x.py"
    python guide_pc.py C:\\GithubMaster -          steps from stdin, one per line (a pasted block)
    python guide_pc.py --selftest

Every line it prints starts:
    Set-Location -LiteralPath 'C:\\GithubMaster' -ErrorAction Stop; if (-not (Test-Path .git)) { throw 'wrong folder' }; ...
so a line pasted in C:\\Users\\Max (or anywhere else) goes to the repo first, and stops if that is not a repo.
-ErrorAction Stop: a mistyped folder stops the line instead of falling through to a Test-Path in the old folder.

What it fixes (34 session cards gave Max PC commands; these broke, 2026-11-19_UiupVGde, 2026-11-25_Kj9uxzQi):
  - Unix commands in PowerShell 5: cp, mv, rm -rf, mkdir -p, touch, cat, export, which, python3, /dev/null,
    `| grep`, `| head`, `| tail`, `| wc -l`, `ls -la` and `curl` (PowerShell 5 has its own, other `curl`) become their
    PowerShell forms; sed/awk/xargs/chmod/ln/source/find/heredocs and a lone `&` are refused with the reason (there is
    no one-line PowerShell 5 form worth trusting).
  - words PowerShell reads as a table (`stash@{0}`, `@{u}`) are single-quoted.
  - `&&` and `||` (PowerShell 5 has neither): `a; if (-not $?) { throw ... }; b` and `a; if (-not $?) { b }`.
  - run from the wrong folder (C:\\Users\\Max): every line goes to the folder and checks .git first; a folder that
    is a user home, relative, or not a Windows path is refused before anything is printed.
  - multi-line pastes cut: every command is ONE line; a step holding newlines is split into steps (a line ending
    in \\ ` or ^ is joined to the next); blank lines and # comments are dropped.
  - paths with spaces or quotes: the folder and every translated path are single-quoted (' doubled inside).
Refusals go to stderr with exit 2; nothing is printed to stdout then, so no half a plan is pasted.
"""

from __future__ import annotations

import re
import sys

GUARD = "if (-not (Test-Path .git)) { throw 'wrong folder' }"
REFUSED = {"sed": "use python -c or edit the file", "awk": "use python -c", "xargs": "write one step per item",
           "chmod": "Windows has no chmod; leave it out", "ln": "Windows links need admin; copy instead",
           "source": "PowerShell runs scripts by path: .\\script.ps1", "sudo": "open PowerShell as admin instead",
           "find": "use Get-ChildItem -Recurse -Filter 'NAME', or git ls-files", "wc": "only `| wc -l` is carried over",
           "apt": "not on Windows", "apt-get": "not on Windows", "brew": "not on Windows"}


class Refused(ValueError):
    pass


def q(text: str) -> str:
    """A PowerShell single-quoted string: nothing inside expands; a ' is written ''."""
    return "'" + text.replace("'", "''") + "'"


def folder_of(raw: str) -> str:
    path = raw.strip().strip('"').strip("'").replace("/", "\\").rstrip("\\")
    if re.fullmatch(r"[A-Za-z]:", path):
        path += "\\"
    if not re.match(r"([A-Za-z]:\\|\\\\[^\\]+\\)", path):
        raise Refused(f"folder {raw!r} is not a whole Windows path (C:\\GithubMaster); a relative one runs wherever "
                      "PowerShell happens to be")
    if re.fullmatch(r"[A-Za-z]:\\Users\\[^\\]+", path, re.I) or re.fullmatch(r"[A-Za-z]:\\", path):
        raise Refused(f"folder {path} is a home or drive root, not a repo: name the repo folder (C:\\GithubMaster)")
    return path


def split_steps(steps: list[str]) -> list[str]:
    """Every step to one line: joins continued lines, splits the rest, drops blanks and comments."""
    out = []
    for step in steps:
        step = re.sub(r"[ \t]*[\\`^][ \t]*\r?\n[ \t]*", " ", step)
        out += [line.strip() for line in step.splitlines() if line.strip() and not line.strip().startswith("#")]
    return out


def split_outside_quotes(text: str, seps: tuple[str, ...]) -> list[str]:
    """Pieces and separators, alternating: ['a', '&&', 'b']; a separator inside quotes is text."""
    out, cur, quote, i = [], "", "", 0
    while i < len(text):
        c = text[i]
        if quote:
            quote = "" if c == quote else quote
            cur += c
        elif c in "'\"":
            quote, cur = c, cur + c
        else:
            sep = next((s for s in seps if text.startswith(s, i)), None)
            if sep:
                out += [cur.strip(), sep]
                cur, i = "", i + len(sep)
                continue
            cur += c
        i += 1
    if quote:
        raise Refused(f"an unclosed {quote} in {text!r}")
    return out + [cur.strip()]


def words(text: str) -> list[str]:
    """Shell words, quotes taken off; a backslash is a letter (Windows paths), not an escape."""
    return [a or b or c for a, b, c in re.findall(r"'([^']*)'|\"([^\"]*)\"|(\S+)", text)]


def flags_and_paths(argv: list[str]) -> tuple[str, list[str]]:
    flags = "".join(a.lstrip("-") for a in argv if a.startswith("-") and len(a) > 1)
    return flags, [a for a in argv if not (a.startswith("-") and len(a) > 1)]


def plist(paths: list[str]) -> str:
    return ",".join(q(p) for p in paths)


def command(part: str, piped: bool) -> str:
    """One simple command (no && || |) in PowerShell 5."""
    if "<<" in part or "$(" in part or "`" in part:
        raise Refused(f"{part!r}: heredocs, $( ) and backticks do not carry to one PowerShell line; "
                      "write the text to a file in its own step, or use python")
    part = re.sub(r"(\d?>>?)\s*/dev/null", r"\1$null", part)
    argv = words(part)
    if not argv:
        raise Refused("an empty command (a stray && or |)")
    env = []
    while argv and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", argv[0]) and len(argv) > 1:
        key, val = argv.pop(0).split("=", 1)
        env.append(f"$env:{key} = {q(val)}")
    lead = "; ".join(env) + ("; " if env else "")
    cmd, args = argv[0], argv[1:]
    if env:                                   # FOO=1 python x: the rest, as written, after the env lines
        part = part.split(None, len(env))[-1]
    if piped and cmd == "wc" and args == ["-l"]:
        return lead + "Measure-Object -Line"
    if split_outside_quotes(re.sub(r"\d?>&\d", "", part), ("&",))[1:]:
        raise Refused(f"{part!r}: a lone & (run in the background) is an error in PowerShell 5; run it in a second window")
    if cmd in REFUSED:
        raise Refused(f"{part!r}: {cmd} has no PowerShell 5 form here ({REFUSED[cmd]})")
    flags, paths = flags_and_paths(args)
    if cmd == "ls" and flags:
        if set(flags) - set("laAhtr1R"):
            raise Refused(f"{part!r}: only ls with -l -a -h -t -r -R is carried over (Get-ChildItem)")
        order = " | Sort-Object LastWriteTime" + ("" if "r" in flags else " -Descending") if "t" in flags else ""
        return lead + ("Get-ChildItem" + (f" -LiteralPath {plist(paths)}" if paths else "") + (" -Force" if set(flags) & set("aA") else "")
                       + (" -Recurse" if "R" in flags else "") + order)
    if cmd == "curl":
        part = "curl.exe" + part[part.index("curl") + 4:]
    if piped and cmd == "grep":
        if flags or len(paths) != 1:
            raise Refused(f"{part!r}: only a plain `| grep WORD` is carried over (Select-String)")
        return lead + f"Select-String -SimpleMatch {q(paths[0])}"
    if piped and cmd in ("head", "tail"):
        count = re.fullmatch(r"(?:-n ?|-)?(\d+)", " ".join(args) or "10")
        if not count:
            raise Refused(f"{part!r}: only `| {cmd} -N` or `| {cmd} -n N` is carried over (Select-Object)")
        return lead + f"Select-Object -{'First' if cmd == 'head' else 'Last'} {count.group(1)}"
    if cmd in ("cp", "mv"):
        if len(paths) < 2:
            raise Refused(f"{part!r}: {cmd} needs a source and a destination")
        verb = "Copy-Item" if cmd == "cp" else "Move-Item"
        recurse = " -Recurse" if cmd == "cp" and set(flags) & set("rRa") else ""
        return lead + f"{verb} -LiteralPath {plist(paths[:-1])} -Destination {q(paths[-1])}{recurse} -Force"
    if cmd == "rm":
        if not paths:
            raise Refused(f"{part!r}: rm of nothing")
        recurse = " -Recurse" if set(flags) & set("rR") else ""
        if "f" in flags:                      # rm -f: a missing path is no error
            return lead + (f"{plist(paths)} | Where-Object {{ Test-Path -LiteralPath $_ }} | "
                           f"ForEach-Object {{ Remove-Item -LiteralPath $_{recurse} -Force }}")
        return lead + f"Remove-Item -LiteralPath {plist(paths)}{recurse}"
    if cmd == "mkdir":
        return lead + f"New-Item -ItemType Directory -Force -Path {plist(paths)} | Out-Null"
    if cmd == "touch":
        return lead + "; ".join(f"if (-not (Test-Path -LiteralPath {q(p)})) {{ New-Item -ItemType File -Path {q(p)} | Out-Null }}"
                                for p in paths)
    if cmd == "cat" and paths:
        return lead + f"Get-Content -LiteralPath {plist(paths)}"
    if cmd == "cd":
        return lead + f"Set-Location -LiteralPath {q(paths[0] if paths else '..')} -ErrorAction Stop"
    if cmd == "export":
        sets = [a.split("=", 1) for a in args if "=" in a]
        if not sets:
            raise Refused(f"{part!r}: export without NAME=value")
        return lead + "; ".join(f"$env:{k} = {q(v)}" for k, v in sets)
    if cmd == "which":
        return lead + f"Get-Command {plist(paths)}"
    if cmd == "python3":
        part = "python" + part[part.index("python3") + 7:]
    return lead + quoted_tables(part)


def quoted_tables(part: str) -> str:
    """A bare word that holds `@{` single-quoted: PowerShell reads it as the start of a table (`git stash pop stash@{0}`)."""
    return "".join(q(x) if i % 2 == 0 and "@{" in x else x for i, x in enumerate(re.split(r"(\s+|'[^']*'|\"[^\"]*\")", part)))


def line(folder: str, step: str) -> str:
    """One step to one PowerShell 5 line that first goes to `folder` and checks it is a git checkout."""
    body, glue = "", ""
    for i, chunk in enumerate(split_outside_quotes(step, ("&&", "||"))):
        if i % 2:
            glue = chunk
            continue
        if not chunk:
            raise Refused(f"{step!r}: a stray {glue or '&&'} with nothing beside it")
        segs = split_outside_quotes(chunk, ("|",))[::2]
        ps = " | ".join(command(seg, piped=n > 0) for n, seg in enumerate(segs))
        if not body:
            body = ps
        elif glue == "&&":
            body += f"; if (-not $?) {{ throw 'stopped: the command before failed' }}; {ps}"
        else:
            body += f"; if (-not $?) {{ {ps} }}"
    return f"Set-Location -LiteralPath {q(folder)} -ErrorAction Stop; {GUARD}; {body}"


def build(folder: str, steps: list[str]) -> list[str]:
    """All the lines, or Refused before any is made."""
    where = folder_of(folder)
    steps = split_steps(steps)
    if not steps:
        raise Refused("no steps given")
    return [line(where, s) for s in steps]


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if len(argv) < 2:
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    steps = sys.stdin.read().split("\n") if argv[1:] == ["-"] else argv[1:]
    try:
        print("\n".join(build(argv[0], steps)))
    except Refused as why:
        print(f"REFUSED: {why}. Nothing printed.", file=sys.stderr)
        return 2
    return 0


def selftest() -> int:
    bad = []
    lead = "Set-Location -LiteralPath 'C:\\GithubMaster' -ErrorAction Stop; if (-not (Test-Path .git)) { throw 'wrong folder' }; "

    def one(step, want, folder="C:\\GithubMaster"):
        got = build(folder, [step])
        if got != [lead + want] if folder == "C:\\GithubMaster" else not got[0].endswith(want):
            bad.append(f"{step!r}: got {got!r}, wanted ...{want!r}")

    def refused(folder, steps, why):
        try:
            build(folder, steps)
            bad.append(f"not refused: {folder!r} {steps!r} ({why})")
        except Refused as r:
            if why not in str(r):
                bad.append(f"refused for another reason: {r} (wanted {why!r})")

    # Unix commands Max pasted into PowerShell 5
    one("cp a.txt b.txt", "Copy-Item -LiteralPath 'a.txt' -Destination 'b.txt' -Force")
    one("cp -r src dst/", "Copy-Item -LiteralPath 'src' -Destination 'dst/' -Recurse -Force")
    one("rm -rf build dist", "'build','dist' | Where-Object { Test-Path -LiteralPath $_ } | "
                             "ForEach-Object { Remove-Item -LiteralPath $_ -Recurse -Force }")
    one("rm old.log", "Remove-Item -LiteralPath 'old.log'")
    one("mkdir -p out/x", "New-Item -ItemType Directory -Force -Path 'out/x' | Out-Null")
    one("mv a b", "Move-Item -LiteralPath 'a' -Destination 'b' -Force")
    one("export GHM_X=1", "$env:GHM_X = '1'")
    one("GHM_X=1 python -B x.py", "$env:GHM_X = '1'; python -B x.py")
    one("python3 -B workshop/bench/trimGHM.py . --plan", "python -B workshop/bench/trimGHM.py . --plan")
    one("git log 2>/dev/null | grep fix", "git log 2>$null | Select-String -SimpleMatch 'fix'")
    one("git log --oneline | head -5", "git log --oneline | Select-Object -First 5")
    one("git log | tail -n 3", "git log | Select-Object -Last 3")
    one("git log | head", "git log | Select-Object -First 10")
    # passed on unchanged until 2026-12-24, and none of them runs in PowerShell 5
    one("ls -la", "Get-ChildItem -Force")
    one("ls -lt src", "Get-ChildItem -LiteralPath 'src' | Sort-Object LastWriteTime -Descending")
    one("ls src", "ls src")
    one("curl -s https://x.example/a -o a.txt", "curl.exe -s https://x.example/a -o a.txt")
    one("git stash pop stash@{0}", "git stash pop 'stash@{0}'")
    one("git log '@{u}..HEAD' --oneline", "git log '@{u}..HEAD' --oneline")
    one("git log @{u}..HEAD", "git log '@{u}..HEAD'")
    one("git ls-files | wc -l", "git ls-files | Measure-Object -Line")
    one("git log 2>&1 | grep fix", "git log 2>&1 | Select-String -SimpleMatch 'fix'")
    one("git commit -m 'a & b'", "git commit -m 'a & b'")
    refused("C:\\GithubMaster", ["find . -name '*.py'"], "no PowerShell 5 form")
    refused("C:\\GithubMaster", ["wc -c a.txt"], "no PowerShell 5 form")
    refused("C:\\GithubMaster", ["python server.py &"], "a lone &")
    # && and || (PowerShell 5 has neither)
    one("git checkout master && git pull", "git checkout master; if (-not $?) { throw 'stopped: the command before failed' }; git pull")
    one("git pull || git fetch", "git pull; if (-not $?) { git fetch }")
    one("git commit -m 'a && b'", "git commit -m 'a && b'")
    # paths with spaces and quotes
    one("cp 'my file.txt' \"C:\\Max's Stuff\\x.txt\"",
        "Copy-Item -LiteralPath 'my file.txt' -Destination 'C:\\Max''s Stuff\\x.txt' -Force")
    got = build("C:/My Repos/Github Master/", ["git status"])[0]
    bad += [f"a folder with spaces was not quoted: {got}"] * (not got.startswith("Set-Location -LiteralPath 'C:\\My Repos\\Github Master' "))
    got = build("C:\\Max's", ["git status"])[0]
    bad += [f"a ' in the folder was not doubled: {got}"] * ("'C:\\Max''s'" not in got)
    # run from C:\Users\Max: every line goes to the folder and checks .git first; home and relative refused
    refused("C:\\Users\\Max", ["git pull"], "home")
    refused("c:/users/max/", ["git pull"], "home")
    refused("GithubMaster", ["git pull"], "not a whole Windows path")
    refused("~/GithubMaster", ["git pull"], "not a whole Windows path")
    got = build("C:\\GithubMaster", ["git pull", "cd sub && dir"])
    bad += ["a line does not start with the folder and the .git check"] * (not all(x.startswith(lead) for x in got))
    # multi-line pastes: every command one line; a block becomes steps, continuations joined
    got = build("C:\\GithubMaster", ["git checkout master\n\n# then\ngit pull\npython -B x.py \\\n  --plan"])
    bad += [f"a pasted block did not become 3 one-line steps: {got}"] * (
        [g[len(lead):] for g in got] != ["git checkout master", "git pull", "python -B x.py --plan"])
    bad += ["a printed command holds a newline"] * any("\n" in g for g in got)
    # refused, with the reason, before anything is printed
    refused("C:\\GithubMaster", ["sed -i s/a/b/ f.txt"], "no PowerShell 5 form")
    refused("C:\\GithubMaster", ["cat <<EOF > f.txt"], "heredocs")
    refused("C:\\GithubMaster", ["git pull &&"], "stray")
    refused("C:\\GithubMaster", ["echo 'open"], "unclosed")
    refused("C:\\GithubMaster", ["", "  "], "no steps")
    # the CLI: exit 2 and nothing on stdout when refused
    import io
    from contextlib import redirect_stderr, redirect_stdout
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(["C:\\Users\\Max", "git pull"])
    bad += ["a refusal printed a command or exited 0"] * (code != 2 or out.getvalue() or "REFUSED" not in err.getvalue())
    for item in bad:
        print("  " + item)
    print("GUIDE PC FAILED" if bad else "GUIDE PC OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
