"""firstlook.refs: lists a references folder (images with their shape, notes, links) so design starts from it.

    python -S -B .claude/hooks/firstlook_refs.py [folder] [--write]    the board; --write also saves <folder>/BOARD.md
    SessionStart hook:  python -S -B .claude/hooks/firstlook_refs.py --hook       startup|clear: one line, or silence
    python firstlook_refs.py --selftest

Claude designs best from references someone chose (screenshots, saved pins, copy they like), and worst from a
folder it never opened. The board says what is there in one screen: each image's width x height, shape (wide,
tall, square) and size; each note's first line; each link in a links file. Image sizes are read from the file's
first bytes (PNG, JPEG, GIF, WebP): standard library only, no image is decoded. The hook says, at start, how many
references wait in REFS and how to see them; it is silent when the folder is missing or empty.
"""

from __future__ import annotations

import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

REFS = "references"
PICTURES = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
NOTES = {".md", ".txt"}


def dimensions(path: Path) -> tuple | None:
    """(width, height) from an image's header, or None when the format is not one this reads."""
    try:
        head = path.read_bytes()[:65536]
    except OSError:
        return None
    if head[:8] == b"\x89PNG\r\n\x1a\n" and len(head) >= 24:
        return struct.unpack(">II", head[16:24])
    if head[:6] in (b"GIF87a", b"GIF89a"):
        return struct.unpack("<HH", head[6:10])
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        kind = head[12:16]
        if kind == b"VP8 ":
            w, h = struct.unpack("<HH", head[26:30])
            return w & 0x3FFF, h & 0x3FFF
        if kind == b"VP8L":
            bits = int.from_bytes(head[21:25], "little")
            return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
        if kind == b"VP8X":
            return int.from_bytes(head[24:27], "little") + 1, int.from_bytes(head[27:30], "little") + 1
    if head[:2] == b"\xff\xd8":
        at = 2
        while at + 9 < len(head):
            if head[at] != 0xFF:
                at += 1
                continue
            mark, size = head[at + 1], int.from_bytes(head[at + 2:at + 4], "big")
            if 0xC0 <= mark <= 0xCF and mark not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", head[at + 5:at + 9])
                return w, h
            at += 2 + size
    return None


def board(folder: Path) -> list:
    """One line per reference, pictures first."""
    rows, rest = [], []
    for path in sorted(p for p in folder.rglob("*") if p.is_file() and p.name != "BOARD.md"):
        rel, kb = path.relative_to(folder).as_posix(), max(1, path.stat().st_size // 1024)
        ext = path.suffix.lower()
        if ext in PICTURES:
            size = dimensions(path)
            if size:
                w, h = size
                shape = "square" if abs(w - h) <= max(w, h) * 0.05 else ("wide" if w > h else "tall")
                rows.append(f"- {rel}: {w}x{h} {shape}, {kb} KB")
            else:
                rows.append(f"- {rel}: image, size unread, {kb} KB")
        elif ext in NOTES:
            text = path.read_text(encoding="utf-8", errors="replace")
            links = re.findall(r"https?://\S+", text)
            first = next((x.strip("# ").strip() for x in text.splitlines() if x.strip()), "(empty)")
            rest.append(f"- {rel}: note, \"{first[:90]}\"" + (f", {len(links)} link(s)" if links else ""))
        else:
            rest.append(f"- {rel}: {ext or 'file'}, {kb} KB")
    return rows + rest


def reply(ev: dict) -> dict | None:
    folder = kit.root(ev) / REFS
    found = board(folder) if folder.is_dir() else []
    if not found:
        return None
    pictures = sum(p.suffix.lower() in PICTURES for p in folder.rglob("*") if p.is_file())
    return kit.context("SessionStart", f"[firstlook.refs] {len(found)} reference(s) in {REFS}/ ({pictures} image(s)). "
                       f"Before design work, look at them: python -S -B .claude/hooks/firstlook_refs.py")


def main(argv: list) -> int:
    names = [a for a in argv if not a.startswith("--")]
    folder = Path(names[0] if names else REFS)
    if not folder.is_dir():
        print(f"No folder {folder}. Save the references you like there (screenshots, pins, notes) and run again.")
        return 1
    lines = [f"# References in {folder.name}/", "", *board(folder)]
    print("\n".join(lines))
    if "--write" in argv:
        (folder / "BOARD.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"\nwritten: {folder / 'BOARD.md'}")
    return 0


def selftest() -> int:
    top = kit.sandbox()
    ev = {"hook_event_name": "SessionStart", "cwd": str(top)}
    bad = ["spoke with no folder"] * (reply(ev) is not None)
    refs = top / REFS
    refs.mkdir()
    (refs / "a.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"\0\0\0\rIHDR" + struct.pack(">II", 1600, 900) + b"\0" * 20)
    (refs / "b.gif").write_bytes(b"GIF89a" + struct.pack("<HH", 400, 400) + b"\0" * 20)
    jpeg = b"\xff\xd8" + b"\xff\xe0\x00\x04ab" + b"\xff\xc0\x00\x11\x08" + struct.pack(">HH", 800, 1200) + b"\0" * 20
    (refs / "c.jpg").write_bytes(jpeg)
    (refs / "copy.md").write_text("# Headlines I like\nhttps://x.example/a\n", encoding="utf-8")
    rows = board(refs)
    want = ["a.png: 1600x900 wide", "b.gif: 400x400 square", "c.jpg: 1200x800 wide", "\"Headlines I like\", 1 link(s)"]
    bad += [f"board lacks {w}" for w in want if not any(w in r for r in rows)]
    bad += ["notes not after pictures"] * (not rows[-1].startswith("- copy.md"))
    said = str(reply(ev))
    bad += ["start line wrong"] * ("4 reference(s)" not in said or "3 image(s)" not in said)
    return kit.report("firstlook.refs", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(kit.run(reply) if sys.argv[1:2] == ["--hook"] else main(sys.argv[1:]))
