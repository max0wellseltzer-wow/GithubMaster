"""Lint a shell or Python snippet for the Windows traps in the windows-gotchas skill, before it runs on Max's PC.

Each rule is an incident from the skill: Windows device names (CON, PRN, AUX, NUL, COM1-9, LPT1-9) used as file names,
including a ticker interpolated straight into a file name; backslashes inside a heredoc or a `python -c` string (the
shell layer halves them); `2>NUL` / `>NUL` in a bash command (use /dev/null); MSYS paths like `/c/...` handed to
Python (creates C:\\c\\...); unquoted drive paths containing spaces; a bare `name.bat` in PowerShell (needs `.\\`);
two `! python` on one line; `sed -i 'Ns/...'` by line number with no `sed -n` print in the same command; `setx` (only
programs started afterwards see it); a hand-built `env={...}` for subprocess (loses SYSTEMROOT); `write_text` (stores
CRLF on Windows). Findings are warnings with line numbers; exit 1 when any are found.

Usage:
    python winlint.py snippet.sh [more files ...]
    python winlint.py -            # read the snippet from stdin
    python winlint.py --selftest
Library:
    from winlint import lint
    for line, code, msg in lint(text): ...
"""
import re
import sys

_DEV = r"(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])"
RULES = [
    ("W01", re.compile(r"(?i)(?:^|[\\/\s\"'=(])" + _DEV + r"\.[a-z0-9]{1,5}\b"),
     "Windows device name used as a file name (PRN.csv is the printer); add a suffix like PRN_.csv"),
    ("W02", re.compile(r"\{(?:ticker|symbol|sym|tkr)\}\.(?:csv|json|parquet|part|txt)\b", re.IGNORECASE),
     "file named straight after a ticker: PRN/CON/AUX/NUL tickers are devices; pass it through a safe stem"),
    ("W04", re.compile(r"(?<![\w>])\d?>\s*NUL\b(?![.\w])"),
     "`>NUL` in a bash command: use /dev/null (NUL is cmd.exe syntax)"),
    ("W05", re.compile(r"\bpython[0-9.]*(?:\.exe)?\b[^\n|;&]*\s[\"']?/[a-z]/\w"),
     "MSYS path like /c/... given to Python; Windows Python makes C:\\c\\...; use C:/... or a relative path"),
    ("W06", re.compile(r"(?<![\"'\w])[A-Za-z]:[\\/](?:[^\s\"'|;&]+[\\/])*[^\s\"'|;&\\/]+ [^\s\"'|;&]*[\\/]"),
     "unquoted drive path containing a space; quote it"),
    ("W07", re.compile(r"(?m)^\s*(?:&\s*)?([\w-]+\.bat)\b"),
     "bare .bat call: in PowerShell write .\\name.bat (and clear NoDefaultCurrentDirectoryInExePath for check_all)"),
    ("W08", re.compile(r"!\s*python\b.*!\s*python\b"),
     "two `! python` on one line: the second is glued to the first"),
    ("W10", re.compile(r"(?i)^\s*setx\b", re.MULTILINE),
     "setx is read only by programs started afterwards: restart Claude Code"),
    ("W11", re.compile(r"\benv\s*=\s*\{"),
     "hand-built env= for subprocess loses SYSTEMROOT on Windows; start from dict(os.environ)"),
    ("W12", re.compile(r"\.write_text\("),
     "write_text writes CRLF on Windows; hashes/diffs see every line changed (use newline='' or bytes)"),
]


def _heredoc_findings(lines):
    out, i = [], 0
    while i < len(lines):
        m = re.search(r"<<-?\s*['\"]?(\w+)['\"]?", lines[i])
        if m:
            tag, start = m.group(1), i
            i += 1
            while i < len(lines) and lines[i].strip() != tag:
                if "\\" in lines[i]:
                    out.append((i + 1, "W03", "backslash inside a heredoc (started line %d): the shell layer halves "
                                              "backslashes; write the file with the Write/Edit tool" % (start + 1)))
                i += 1
        i += 1
    return out


def lint(text):
    lines = text.splitlines()
    found = _heredoc_findings(lines)
    for n, line in enumerate(lines, 1):
        for code, rx, msg in RULES:
            if code == "W07" and re.match(r"\s*(?:&\s*)?\.[\\/]", line):
                continue
            if rx.search(line):
                found.append((n, code, msg))
        if re.search(r"\bpython[0-9.]*(?:\.exe)?\s+(?:-\w+\s+)*-c\s", line) and "\\" in line:
            found.append((n, "W03", "backslash inside a `python -c` string: put multi-line/escaped Python in a file"))
        if re.search(r"\bsed\s+-i\S*\s+['\"]?\d+\s*s", line) and not re.search(r"\bsed\s+-n\s+['\"]?\d+p", line):
            found.append((n, "W09", "sed -i by line number without printing the line first (sed -n 'Np') in the "
                                    "same command"))
    return sorted(set(found))


def _selftest():
    ok = True

    def check(cond, desc):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + desc)
        ok = ok and bool(cond)

    def codes(t):
        return {c for _, c, _ in lint(t)}

    clean = 'python tools/x.py --out data/PRN_.csv 2>/dev/null\n.\\check.bat\n"C:/Program Files/x/y.exe" --v\n'
    check(lint(clean) == [], "a clean snippet has no findings")
    check("W01" in codes('open("data/PRN.csv", "w")'), "flags PRN.csv as a device file name")
    check("W02" in codes('path = f"cache/{ticker}.csv"'), "flags a ticker interpolated into a file name")
    hd = "cat > gen.py <<'EOF'\nprint('a\\nb')\nEOF\necho ok\n"
    check([(l, c) for l, c, _ in lint(hd)] == [(2, "W03")], "flags the backslash line inside a heredoc, only that one")
    check("W03" in codes('python -c "print(\'x\\\\y\')"'), "flags backslashes in python -c")
    check("W04" in codes("ls missing 2>NUL"), "flags 2>NUL in bash")
    check("W05" in codes("python run.py /c/proj/data"), "flags an MSYS /c/ path given to python")
    check("W06" in codes("cd C:\\Program Files\\Git\\bin"), "flags an unquoted drive path with a space")
    check("W07" in codes("check.bat") and "W07" not in codes(".\\check.bat"), "bare .bat flagged, .\\ form not")
    check("W08" in codes("! python a.py ! python b.py"), "flags two ! python on one line")
    check("W09" in codes("sed -i '12s/.*/x/' f.py") and "W09" not in codes("sed -n '12p' f.py && sed -i '12s/a/b/' f.py"),
          "flags sed -i by line number unless the line is printed first")
    check({"W10", "W11", "W12"} <= codes("setx FOO bar\nsubprocess.run(c, env={'A': '1'})\np.write_text(s)\n"),
          "flags setx, hand-built env= and write_text")
    return ok


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    total = 0
    for path in argv:
        text = sys.stdin.read() if path == "-" else open(path, encoding="utf-8", errors="replace").read()
        for line, code, msg in lint(text):
            print("%s:%d %s %s" % (path, line, code, msg))
            total += 1
    print("%d finding(s)" % total)
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
