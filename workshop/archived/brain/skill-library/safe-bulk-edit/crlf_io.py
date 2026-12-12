"""crlf_io - read a text file with its line endings normalised to LF, then write it back in the ORIGINAL endings.

The pattern `b = p.read_bytes(); crlf = b"\\r\\n" in b` was retyped five times in one session (2026-10-15) and missed
once (resolve_blend.py crashed on a CRLF file). This makes it one import:

    from crlf_io import read_text_lf, write_text_like
    text, style = read_text_lf(path)          # text uses "\\n" only; style = "crlf" | "lf" | "none"
    write_text_like(path, text.replace(a, b), style)

A file that MIXES CRLF and LF raises MixedEndings (a scripted edit cannot keep both). A UTF-8 BOM survives.
    python crlf_io.py FILE ...     # prints each file's style: crlf / lf / none / MIXED (n CRLF, m LF)
    python crlf_io.py --selftest
"""
from __future__ import annotations

import sys
from pathlib import Path


class MixedEndings(ValueError):
    pass


def style_of(data: bytes) -> tuple[str, int, int]:
    crlf = data.count(b"\r\n")
    lf = data.count(b"\n") - crlf
    if crlf and lf:
        return "mixed", crlf, lf
    return ("crlf" if crlf else "lf" if lf else "none"), crlf, lf


def read_text_lf(path) -> tuple[str, str]:
    data = Path(path).read_bytes()
    style, crlf, lf = style_of(data)
    if style == "mixed":
        raise MixedEndings(f"{path}: mixed line endings ({crlf} CRLF, {lf} LF)")
    return data.decode("utf-8").replace("\r\n", "\n"), style


def write_text_like(path, text: str, style: str) -> None:
    text = text.replace("\r\n", "\n")
    if style == "crlf":
        text = text.replace("\n", "\r\n")
    Path(path).write_bytes(text.encode("utf-8"))


def _selftest() -> bool:
    import shutil
    import tempfile
    ok: dict[str, bool] = {}
    d = Path(tempfile.mkdtemp(prefix="crlf_io_selftest_"))
    try:
        c, l, m, b = d / "c.txt", d / "l.txt", d / "m.txt", d / "b.txt"
        c.write_bytes(b"a\r\nb\r\n")
        l.write_bytes(b"a\nb\n")
        m.write_bytes(b"a\r\nb\n")
        b.write_bytes(b"\xef\xbb\xbfx\r\ny\r\n")
        t, s = read_text_lf(c)
        ok["CRLF file reads as LF text, style crlf"] = (t, s) == ("a\nb\n", "crlf")
        write_text_like(c, t.replace("b\n", "b\nc\n"), s)
        ok["CRLF file written back all CRLF"] = c.read_bytes() == b"a\r\nb\r\nc\r\n"
        t, s = read_text_lf(l)
        write_text_like(l, t + "z\n", s)
        ok["LF file stays LF"] = l.read_bytes() == b"a\nb\nz\n"
        try:
            read_text_lf(m)
            ok["mixed endings raise"] = False
        except MixedEndings:
            ok["mixed endings raise"] = True
        t, s = read_text_lf(b)
        write_text_like(b, t, s)
        ok["BOM + CRLF round-trip byte-identical"] = b.read_bytes() == b"\xef\xbb\xbfx\r\ny\r\n"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    if not argv:
        print(__doc__)
        return 2
    for f in argv:
        s, crlf, lf = style_of(Path(f).read_bytes())
        print(f"{f}: " + (f"MIXED ({crlf} CRLF, {lf} LF)" if s == "mixed" else s))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
