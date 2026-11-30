"""A wax seal for hand-written notes. `wax.py seal` ends a note with `<!-- wax: <sha256 of everything above> -->`; any
later edit that does not reseal shows as BROKEN. The seal says one thing only: unchanged since it was pressed. It is not
the project's sealed tests (factory.toml), which are Max's to reseal; until now a note had no seal at all, so an edit that
nobody recorded looked the same as the original.

Usage: python -I -B brain/wax.py seal FILE...      press or refresh the seal
       python -I -B brain/wax.py check [FILE...]   OK, BROKEN or UNWAXED per file; default: every sealed .md under brain/
       python -I -B brain/wax.py --selftest
Exit 1 if anything is BROKEN.
"""
import hashlib
import pathlib
import re
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent
SEAL = re.compile(r"^<!-- wax: ([0-9a-f]{64}) -->$")
SKIP = ("_archive/", "library/texts/")


def split(text):
    """The body (no trailing blank lines) and the seal's digest, or None."""
    lines = text.replace("\r\n", "\n").split("\n")
    while lines and not lines[-1].strip():
        lines.pop()
    h = None
    if lines:
        m = SEAL.match(lines[-1].strip())
        if m:
            h = m.group(1)
            lines.pop()
            while lines and not lines[-1].strip():
                lines.pop()
    return "\n".join(lines), h


def digest(body):
    return hashlib.sha256(body.encode("utf8")).hexdigest()


def seal(p):
    body, _ = split(p.read_text(encoding="utf8"))
    p.write_text(body + f"\n\n<!-- wax: {digest(body)} -->\n", encoding="utf8", newline="\n")


def check(p):
    body, h = split(p.read_text(encoding="utf8", errors="replace"))
    return "UNWAXED" if h is None else ("OK" if h == digest(body) else "BROKEN")


def sealed_notes(root):
    for p in sorted(root.rglob("*.md")):
        rel = p.relative_to(root).as_posix()
        if not rel.startswith(SKIP) and check(p) != "UNWAXED":
            yield p


def selftest():
    fails = []
    with tempfile.TemporaryDirectory() as tmp:
        p = pathlib.Path(tmp) / "n.md"
        p.write_text("# title\n\nbody line\n", encoding="utf8")
        if check(p) != "UNWAXED":
            fails.append("a note without a seal is UNWAXED")
        seal(p)
        if check(p) != "OK":
            fails.append("a freshly sealed note is OK")
        seal(p)
        if check(p) != "OK" or p.read_text(encoding="utf8").count("wax:") != 1:
            fails.append("sealing twice keeps one seal and stays OK")
        crlf = p.read_text(encoding="utf8").replace("\n", "\r\n")
        p.write_bytes(crlf.encode("utf8"))
        if check(p) != "OK":
            fails.append("Windows line endings do not break the seal")
        p.write_text(p.read_text(encoding="utf8").replace("body line", "body line edited"), encoding="utf8")
        if check(p) != "BROKEN":
            fails.append("an edit under the seal is BROKEN")
        seal(p)
        if check(p) != "OK":
            fails.append("resealing after the edit is OK again")
    for f in fails:
        print("FAIL", f)
    print("selftest", "OK 6/6" if not fails else f"FAIL {6 - len(fails)}/6")
    return 1 if fails else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    if a[:1] == ["seal"] and len(a) > 1:
        for f in a[1:]:
            seal(pathlib.Path(f))
            print("sealed", f)
        sys.exit(0)
    if a[:1] == ["check"]:
        files = [pathlib.Path(f) for f in a[1:]] or list(sealed_notes(ROOT))
        broken = 0
        for p in files:
            v = check(p)
            broken += v == "BROKEN"
            print(f"{v:8} {p.as_posix() if p.is_absolute() else p}")
        print(f"{len(files)} checked, {broken} broken")
        sys.exit(1 if broken else 0)
    print(__doc__)
    sys.exit(2)
