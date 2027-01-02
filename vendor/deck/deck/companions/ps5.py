"""ps5: commands in docs that break when Max pastes them into Windows PowerShell 5.

Companion to the Windows bug checker: that one reads code; this reads the commands people are told to type, in every
repo's markdown, and names what PowerShell 5 does not do (it has no `&&`, `export`, `2>/dev/null`, `rm -rf`...).

  python -m deck.companions ps5 [REPO|FOLDER ...] [--all-blocks] [--strict] [--json]

Read: fenced blocks marked powershell, ps1, pwsh, cmd, bat or console, and unmarked blocks. A block marked sh, bash
or shell is left alone (it says it is for a POSIX shell) unless --all-blocks. Each finding names a PowerShell 5 form.
--strict exits 1 when anything is found.
"""
import json
import re
import sys

from deck.companions import _scan

RULES = [
    (re.compile(r"\s&&\s"), "&& is PowerShell 7 only: put each command on its own line, or `; if ($?) { ... }`"),
    (re.compile(r"\s\|\|\s"), "|| is PowerShell 7 only: `if (-not $?) { ... }`"),
    (re.compile(r"^\s*export\s+\w+="), "export: `$env:NAME = \"value\"`"),
    (re.compile(r"^\s*[A-Z_][A-Z0-9_]*=\S+\s+\w"), "VAR=x cmd: `$env:VAR = \"x\"; cmd`"),
    (re.compile(r"/dev/null"), "/dev/null: `$null` (`2>$null`, `> $null`)"),  # winlint: ok, the pattern it finds in docs
    (re.compile(r"\brm\s+-(?:rf|fr|r)\b"), "rm -rf: `Remove-Item -Recurse -Force PATH`"),
    (re.compile(r"\\\s*$"), "a trailing \\ does not continue a line: use a backtick ` or one long line"),
    (re.compile(r"<<\s*['\"]?\w+"), "heredoc: use a here-string @' ... '@ or a file"),
    (re.compile(r"^\s*source\s"), "source: `. .\\script.ps1`"),
    (re.compile(r"\|\s*(?:grep|head|tail|sed|awk|xargs|wc)\b"), "Unix filter: `Select-String`, `Select-Object -First N`"),
    (re.compile(r"^\s*(?:which|touch|chmod)\s"), "not a PowerShell 5 command: `Get-Command`, `New-Item`, (no chmod)"),
    (re.compile(r"^\s*python3\b"), "python3 opens the Microsoft Store stub on many PCs: `python` or `py`"),
]
FENCE = re.compile(r"^\s*(```+|~~~+)\s*([\w+-]*)")
PS_LANGS = {"", "powershell", "ps1", "ps", "pwsh", "cmd", "bat", "console", "text"}


def blocks(text: str, all_blocks: bool = False):
    """(line number, line) for each line of each block a Windows user may paste."""
    fence, keep = None, False
    for n, line in enumerate(text.splitlines(), 1):
        m = FENCE.match(line)
        if fence is None and m:
            fence, keep = m.group(1), all_blocks or m.group(2).lower() in PS_LANGS
        elif fence is not None and line.strip().startswith(fence):
            fence = None
        elif fence is not None and keep:
            yield n, line


def scan(root: str, all_blocks: bool = False) -> list:
    rows = []
    for rel in _scan.files(root, (".md",)):
        for n, line in blocks(_scan.read(root, rel), all_blocks):
            code = re.sub(r"\s+#\s.*$", "", line)  # a trailing comment is prose
            for rx, fix in RULES:
                if rx.search(code):
                    rows.append({"file": rel, "line": n, "text": line.strip()[:90], "fix": fix})
    return rows


def main(argv: list) -> int:
    every = {name: scan(root, "--all-blocks" in argv)
             for name, root in _scan.roots([a for a in argv if not a.startswith("--")]).items()}
    if "--json" in argv:
        print(json.dumps(every, indent=1))
    else:
        for name, rows in every.items():
            if rows:
                print(f"{name}: {len(rows)} lines PowerShell 5 will not run as written")
                for r in rows[:25]:
                    print(f"  {r['file']}:{r['line']}  {r['text']}\n      -> {r['fix']}")
                if len(rows) > 25:
                    print(f"  ... {len(rows) - 25} more (--json for all)")
    return 1 if "--strict" in argv and any(every.values()) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
