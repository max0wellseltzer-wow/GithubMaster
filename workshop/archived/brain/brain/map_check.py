"""Proves the brain's map (brain/CLAUDE.md) still tells the truth: every path and command in backticks exists, and the
map still fits one screen. Reads only. Run: python -I -B brain/map_check.py [MAP.md]   (--selftest checks the checker)

Prints MAP OK with the size, or one MISSING line per path that is gone, one EMPTY line per named file of 0 bytes (a
backup that backs up nothing) and one LONG line when the map outgrew a screen, then exits 2. Paths under ~ are Max's PC and are skipped; so are flags, placeholders, the gh command and paths git ignores."""
import pathlib
import re
import subprocess
import sys
import tempfile

BRAIN = pathlib.Path(__file__).resolve().parent
# 50 lines and 5,000 bytes until 2026-11-06, when Max raised both: "raise the brain map budget over 9550-bytes", then
# "the line limit can get an increase to as you recommend" (100: the map averages about 100 bytes a line).
LINES, BYTES = 100, 10000
RUNNERS = re.compile(r"^(?:python(?:\s+-[IBX]\w*)*|powershell\s+-File)\s+")
SKIP = re.compile(r"^(?:-|~|<|gh\b|[A-Z]+\.\.\.|[A-Z][A-Z._]*$)")
EXT = (".md", ".py", ".ps1", ".tsv", ".json", ".jsonl", ".txt", ".html", "/")


def targets(text):
    """The checkable path in each backticked span: its first word after any runner, if it looks like a file."""
    for span in re.findall(r"`([^`]+)`", text):
        word = RUNNERS.sub("", span.strip()).split()[0]
        if SKIP.match(word) or ("/" not in word and not word.endswith(EXT)):
            continue
        if "*" in word:
            word = word[: word.index("*")].rsplit("/", 1)[0] + "/"
        yield word


def ignored(brain, word):
    """True when git ignores the path: a clone lacks it on purpose (library/texts/ and the caches)."""
    try:
        return subprocess.run(["git", "-C", str(brain), "check-ignore", "-q", word], capture_output=True, check=False).returncode == 0
    except OSError:
        return False


def check(map_path, brain=BRAIN):
    text = map_path.read_text(encoding="utf-8", errors="replace")
    out = []
    for word in dict.fromkeys(targets(text)):
        here = brain / word
        root = brain.parent / word
        hit = here if here.exists() else root
        if not (hit.exists() or ignored(brain, word)):
            out.append(f"MISSING {word}")
        elif hit.is_file() and hit.stat().st_size == 0:
            out.append(f"EMPTY {word}")
    n_lines, n_bytes = len(text.splitlines()), len(text.encode("utf-8"))
    if n_lines > LINES or n_bytes > BYTES:
        out.append(f"LONG {n_lines} lines, {n_bytes} bytes; a screen is {LINES} lines and {BYTES} bytes")
    return out, n_lines, n_bytes


def selftest():
    with tempfile.TemporaryDirectory() as d:
        b = pathlib.Path(d) / "brain"
        (b / "ideas").mkdir(parents=True)
        (b / "ask.py").write_text("x", encoding="utf-8")
        (b / "void.md").write_text("", encoding="utf-8")
        (pathlib.Path(d) / "DECISIONS.md").write_text("x", encoding="utf-8")
        m = b / "CLAUDE.md"
        m.write_text("- `python -I brain/ask.py WORDS...` and `ideas/` and `../DECISIONS.md` and `-n N` and `~/x.md` `void.md`\n"
                     "- `powershell -File brain/pulse.ps1` and `_sleep/REVIEW-*.md`\n", encoding="utf-8")
        out, _, _ = check(m, b)
        assert out == ["EMPTY void.md", "MISSING brain/pulse.ps1", "MISSING _sleep/"], out
        m.write_text("x\n" * (LINES + 1), encoding="utf-8")
        out, _, _ = check(m, b)
        assert len(out) == 1 and out[0].startswith("LONG "), out
    print("SELFTEST OK")


def main(argv):
    if "--selftest" in argv:
        selftest()
        return 0
    map_path = pathlib.Path(argv[0]) if argv else BRAIN / "CLAUDE.md"
    out, n_lines, n_bytes = check(map_path)
    for line in out:
        print(line)
    if out:
        return 2
    print(f"MAP OK  {n_lines} lines, {n_bytes} bytes, every path on it exists")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
