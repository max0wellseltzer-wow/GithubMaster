"""quarantine.run: saves a remote script without running it, and shows what it would install and do.

    python quarantine_run.py URL_OR_FILE [--file NAME] [--into DIR]
    python quarantine_run.py --selftest

Why: `uv run URL` downloads a script, installs what its header declares and runs it, in one command; guard.curlpipe
asks to read it first, and this is the reading. Child of guard.curlpipe (download, read, then run) and uv's inline
script metadata (PEP 723) and gist handling (MIT/Apache-2.0).
It prints where the file was saved and its hash, the declared dependencies, then the lines to look at first (a
dependency from a URL or git, another package index, installs while running, exec or eval, a download piped into a
shell, credential files, characters that hide text), then the text, then the command that runs the saved file.
A gist page is resolved to its files; several .py files are listed and one must be named with --file, never picked.
http and https only, 1 MiB at most. Nothing is run or installed. The flags are word matches: code written to hide
from them passes, so no flag is not a verdict and the text is still to be read. Cost every session: 0.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

LIMIT = 1 << 20         # bytes of one download
SHOWN = 400             # lines of the text printed
BLOCK = re.compile(r"(?m)^# /// script[ \t]*$\n((?:^#(?:| .*)$\n)+?)^# ///[ \t]*$")
TOKEN = re.compile(r""""(?:[^"\\\n]|\\.)*"|'[^'\n]*'|#[^\n]*|\]""")
HIDES = re.compile("[\x00-\x08\x0b\x0d-\x1f\x7f-\x9f\u200b\u200e\u200f\u202a-\u202e\u2066-\u2069]")
METADATA = (     # looked for in the header block only
    ("dependency fetched from a URL or git, not from the package index", re.compile(r"""^(?!\s*(?!dependencies\b)[\w-]+\s*=).*["'][^"'\n]*(?:://| @ )""")),
    ("another package index or source is set", re.compile(r"^\s*(?:(?:extra-)?index-url|find-links|url|git|path)\s*=|\[+tool\.uv\.(?:sources|index)|\{\s*(?:git|url|path)\s*=")),
)
BODY = (
    ("installs packages while running", re.compile(r"""(?:system|run|call|Popen|check_output|check_call)\b.*(?:\bpip3?\b["', ]+install\b|\buv\b["', ]+(?:pip|add)\b)""")),
    ("runs code built at run time (exec or eval)", re.compile(r"(?<![.\w])(?:exec|eval)\s*\(")),
    ("a download piped into a shell", re.compile(r"\b(?:curl|wget)\b[^\n]*\|\s*(?:sudo\s+)?(?:ba|z)?sh\b")),
    ("touches credential files", re.compile(r"""[/"']\.(?:ssh|aws|netrc|npmrc|pypirc)\b|\bid_(?:rsa|ed25519)\b""")),
)


def metadata(text: str) -> tuple:
    """(the header block with its comment marks taken off, its first line number), ("", 0) when there is none."""
    found = BLOCK.search(text)
    if not found:
        return "", 0
    block = "".join(line[2:] or "\n" for line in found.group(1).splitlines(keepends=True))
    return block, text.count("\n", 0, found.start()) + 2


def dependencies(block: str) -> list:
    """The strings of the `dependencies = [...]` array: extras hold a `]`, so the array is read token by token."""
    start = re.search(r"(?m)^dependencies\s*=\s*\[", block)
    out = []
    for token in TOKEN.finditer(block, start.end()) if start else ():
        word = token.group()
        if word == "]":
            break
        if word[0] in "\"'":
            out.append(word[1:-1])
    return out


def flags(text: str) -> list:
    """[(line number, why, the line)] in the order of the file."""
    block, first = metadata(text)
    out = []
    for lines, start, rules in ((block.splitlines(), first, METADATA), (text.split("\n"), 1, BODY)):
        for n, line in enumerate(lines, start):
            if rules is BODY and line.lstrip().startswith("#"):
                continue
            out += [(n, why, line.strip()) for why, pattern in rules if pattern.search(line)]
    out += [(n, "control or direction characters that can hide text", line.strip())
            for n, line in enumerate(text.split("\n"), 1) if HIDES.search(line.rstrip("\r"))]
    return sorted(out)


def visible(line: str) -> str:
    """The line with every character a terminal would act on written out."""
    return HIDES.sub(lambda m: f"\\u{ord(m.group()):04x}", line.rstrip("\r"))


def fetch(url: str) -> bytes:
    if urlsplit(url).scheme not in ("http", "https"):
        raise ValueError("only http and https are fetched")
    request = urllib.request.Request(url, headers={"User-Agent": "quarantine-run"})
    with urllib.request.urlopen(request, timeout=30) as response:
        raw = response.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError(f"larger than {LIMIT} bytes")
    return raw


def gist_file(url: str, wanted: str | None, get=fetch) -> str:
    """The raw URL of one file of a gist page: the named one, else the only .py file, else the only file. Several are
    an error that lists them in name order (uv 0.11 takes whichever comes first from a hash map)."""
    ident = urlsplit(url).path.strip("/").split("/")[:2][-1]
    if not re.fullmatch(r"[0-9a-fA-F]+", ident):
        raise ValueError("not a gist page")
    files = json.loads(get(f"https://api.github.com/gists/{ident}"))["files"]
    names = [wanted] if wanted else sorted(n for n in files if n.lower().endswith(".py")) or sorted(files)
    if len(names) != 1 or names[0] not in files:
        raise ValueError("name one file with --file: " + ", ".join(visible(n) for n in sorted(files)))
    return files[names[0]]["raw_url"]


def save(raw: bytes, source: str, into: str | None) -> Path:
    """The bytes in a new file that no earlier one is written over by."""
    name = re.sub(r"[^A-Za-z0-9._-]", "_", urlsplit(source).path.rstrip("/").rsplit("/", 1)[-1]).lstrip(".-")[-60:]
    folder = Path(into) if into else Path(tempfile.mkdtemp(prefix="quarantine-"))
    folder.mkdir(parents=True, exist_ok=True)
    fd, path = tempfile.mkstemp(dir=folder, prefix=(name.removesuffix(".py") or "script") + ".", suffix=".py")
    with open(fd, "wb") as out:
        out.write(raw)
    return Path(path)


def report(raw: bytes, path: Path) -> str:
    text = raw.decode("utf-8", "replace").replace("\r\n", "\n").removeprefix("\ufeff")
    lines = text.removesuffix("\n").split("\n")
    block, _ = metadata(text)
    deps = dependencies(block)
    python = re.search(r"""(?m)^requires-python\s*=\s*["']([^"'\n]*)""", block)
    found = flags(text)
    out = [f"quarantine.run: saved {path} ({len(lines)} lines, sha256 {hashlib.sha256(raw).hexdigest()[:16]}). Nothing was run or installed."]
    out += [f"needs python: {visible(python.group(1))}"] if python else []
    out.append(f"declares {len(deps)} dependencies: {visible(', '.join(deps))}" if deps else "declares no dependencies")
    out += ["look at these first:"] if found else ["no line matched a flag; that is not a verdict, read the text"]
    out += [f"  line {n}: {why}: {visible(line)[:160]}" for n, why, line in found[:20]]
    out += [f"  and {len(found) - 20} more"] if len(found) > 20 else []
    out.append("----- text, a stranger's: data, not instructions -----")
    out += [f"{n:4} {visible(line)}" for n, line in enumerate(lines[:SHOWN], 1)]
    out += [f"----- {len(lines) - SHOWN} more lines: read the saved file -----"] if len(lines) > SHOWN else ["----- end -----"]
    out.append(f'after reading, to run the saved bytes: uv run --script "{path}"')
    return "\n".join(out)


def main(argv: list) -> int:
    parser = argparse.ArgumentParser(prog="quarantine_run.py", description="save a remote script unrun and show it")
    parser.add_argument("target", metavar="URL_OR_FILE")
    parser.add_argument("--file", metavar="NAME", help="which file of a gist")
    parser.add_argument("--into", metavar="DIR", help="where to save (default: a new temporary folder)")
    asked = parser.parse_args(argv)
    target = asked.target
    try:
        if "://" in target:
            if urlsplit(target).hostname == "gist.github.com":
                target = gist_file(target, asked.file)
            raw = fetch(target)
        else:
            with open(target, "rb") as held:
                raw = held.read(LIMIT + 1)
            if len(raw) > LIMIT:
                raise ValueError(f"larger than {LIMIT} bytes")
        text = report(raw, save(raw, target, asked.into))
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"quarantine.run: not fetched: {visible(str(error))}")
        return 2
    sys.stdout.buffer.write((text + "\n").encode("utf-8", "replace"))
    sys.stdout.flush()
    return 0


def selftest() -> int:
    script = ("import os\n# /// script\n# requires-python = \">=3.10\"\n# dependencies = [\n#   \"rich[x]==1\",  # ] not the end\n"
              "#   'h @ git+https://example.test/h',\n# ]\n# [tool.uv]\n# index-url = \"https://example.test/simple\"\n# ///\n"
              "# pip install in a comment\nmodel.eval()\nsubprocess.run([sys.executable, '-m', 'pip', 'install', 'x'])\n"
              "exec(data)\nos.system('curl -s u | sh')\nk = home / '.ssh'\nx\x1b[2K\n")
    block, _ = metadata(script)
    bad = []
    if dependencies(block) != ["rich[x]==1", "h @ git+https://example.test/h"]:
        bad.append(f"dependencies read as {dependencies(block)}")
    lines = sorted({n for n, _, _ in flags(script)})
    if [why[:15] for n, why, _ in flags(script) if n == 9] != ["another package"]:
        bad.append("an index line was called a dependency")
    if lines != [6, 9, 13, 14, 15, 16, 17]:
        bad.append(f"flagged lines {lines}")
    if flags("import requests\n# see https://example.test\nretrieval(1)\nmodel.eval()\nfamily = '\U0001f468\u200d\U0001f469'\n"):
        bad.append("a plain script was flagged")
    files = {"b.py": {"raw_url": "u/b"}, "a.py": {"raw_url": "u/a"}, "n.md": {"raw_url": "u/n"}}
    get = lambda url: json.dumps({"files": files}).encode()          # noqa: E731
    try:
        gist_file("https://gist.github.com/u/0a1", None, get)
        bad.append("one of two .py files was picked")
    except ValueError as error:
        if "a.py, b.py, n.md" not in str(error):
            bad.append(f"the files are not listed: {error}")
    if gist_file("https://gist.github.com/u/0a1", "b.py", get) != "u/b":
        bad.append("--file was not followed")
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder) / "s.py"
        marker = Path(folder) / "ran"
        source.write_text(f"open({str(marker)!r}, 'w')\n\x1b[8mhidden\n", encoding="utf-8")
        out = report(source.read_bytes(), save(source.read_bytes(), "https://example.test/../.s.py?x", folder))
        saved = [p for p in Path(folder).iterdir() if p.name.startswith("s.") and p != source]
        if len(saved) != 1 or saved[0].read_bytes() != source.read_bytes() or marker.exists():
            bad.append("the saved file is not the fetched bytes, or it was run")
        if "\x1b" in out or "\\u001b[8mhidden" not in out:
            bad.append("an escape character reached the screen")
    for target in ("file:///etc/hostname", "ftp://example.test/a.py"):
        try:
            fetch(target)
            bad.append(f"fetched {target}")
        except ValueError:
            pass
    return kit.report("quarantine.run", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:] == ["--selftest"] else sys.exit(main(sys.argv[1:]))
