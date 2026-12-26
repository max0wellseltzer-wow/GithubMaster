"""lever_mult.py - what several cost levers add up to, and the ceiling they cannot pass. Levers multiply, they do
not add: each one cuts the same tokens, so a second lever finds less to cut (23-the-80-playbook.md).

    python3 -B lever_mult.py --lever NAME:SAVE:ON[:SOURCE] ... [--target 0.8] [--measured]
    python3 -B lever_mult.py --register
    python3 -B lever_mult.py --selftest

SAVE  the fraction a lever saves on the part of the bill it touches (0.30 means 30 percent).
ON    that part's share of the whole bill (0.476 means 47.6 percent).
SOURCE  the file the saving was measured in. Required with --measured; a lever without one is refused.
        A relative SOURCE is read from this skill's folder, so the answer does not depend on where you run the command.

Prints: the product (the bill left and the cut), the plain sum (what the paper says, which overstates), and the
ceiling, the most any set of non-overlapping parts can cut (the sum of the ON shares). Standard library only.
It also says how many levers have a SOURCE, so a figure with no measurement behind it is named as one.

--register counts the levers the folders show. Each file in lever-multiplier.measured/ is a measured lever with that
file as its SOURCE; each file in lever-multiplier.paper/ with no measured file of the same name is a paper-only lever.
A paper file is an idea, written before anything is measured, so it is judged by its name alone (the name rules
below, and a symbolic link by its target's name): an empty or placeholder paper file is still a paper-only lever.
One rule decides what a measurement file is, for --register and for --measured alike (measurement_problem).
A file is not a measurement, and is listed as "not counted" with the reason, when it is: hidden (name starts with a
dot); documentation (the whole name, in any letter case, is README, README.md, README.txt, README.rst or SKILL.md;
readme-latency.csv is not one); a backup or old copy (name ends in ~ or .bak, .orig, .rej, .old, .tmp, .swp, .part,
or is a backup of documentation such as SKILL.md~ or README.md.orig); an editor autosave (#name#); a symbolic link
to any of these, or a broken link; a name with a line break or other control character; a subfolder; empty
or blank: nothing but whitespace (any Unicode space), byte-order marks, NUL bytes (a zero-filled file), the DOS Ctrl-Z
end-of-file mark and format characters (zero-width spaces, word joiners and the like), read through the whole file;
or holding placeholder text (TODO, TBD, FIXME, placeholder, lorem ipsum, to be measured) in its first
1 MiB. The text is read two ways, as its byte-order mark says (UTF-8, UTF-16 or UTF-32) and as UTF-8 with NUL bytes
and a leading mark dropped; the file is refused if either reading is blank or holds placeholder text, so a stray mark
in front of plain text cannot hide the placeholder. Two files in one folder that share a lever name
(cache.txt and cache.csv, or Cafe with a different Unicode spelling) would be two levers under one name, so
--register refuses them. Names compare in NFC, casefolded.
A missing folder is refused, so a misspelled folder cannot read as zero levers.
--target is a fraction above 0 and at most 1; anything else is refused.
SAVE and ON are not read from anything: a person types them. A file's content is checked only for blankness and the
placeholder markers above; a short or unusual figure in a real measurement file is still counted, as the SKILL.md says.
Every name and path printed is shown with control characters escaped (show), so no file name can add an output line.
"""

from __future__ import annotations

import argparse
import codecs
import functools
import re
import sys
import tempfile
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
MEASURED_DIR = "lever-multiplier.measured"
PAPER_DIR = "lever-multiplier.paper"
# Whole file names (compared casefolded) that are documentation, never a measurement.
DOC_NAMES = frozenset({"readme", "readme.md", "readme.txt", "readme.rst", "skill.md"})
# Suffixes that mark an editor, patch or download leftover; stripped to find the file they were made from.
BACKUP_SUFFIXES = (".bak", ".orig", ".rej", ".old", ".tmp", ".swp", ".part")
# Words that only a stub carries. Matched as whole words, any case, in the first MEASURE_READ bytes of a file.
# A word edge is a letter, a digit or an underscore, so a real column such as todo_count is not a stub.
PLACEHOLDER = re.compile(r"(?<![A-Za-z0-9_])(todo|tbd|fixme|placeholders?|lorem\s+ipsum|to\s+be\s+measured)(?![A-Za-z0-9_])",
                         re.IGNORECASE)
MEASURE_READ = 1 << 20
# A file is read in pieces of this size to decide whether it is blank; 1 MiB is a whole number of them.
READ_CHUNK = 1 << 16
# Characters that are blank besides whitespace: a byte-order mark, NUL (a file left zero-filled by a crash), and the
# DOS Ctrl-Z end-of-file mark. Format characters (Unicode category Cf: zero-width spaces, word joiners) are blank too;
# see blank_text.
BLANK_CHARS = ("\x00", "\x1a", "\ufeff")
BLANK_TABLE = {ord(ch): None for ch in BLANK_CHARS}
# Shares are summed as floats, and 0.7 + 0.1 is a hair under 0.8; comparisons with a target allow this much slack.
TOLERANCE = 1e-9


def resolve_source(source: str) -> str:
    """A relative SOURCE is read from the skill folder, not the folder the command is run from."""
    if not source:
        return ""
    path = Path(source)
    return str(path if path.is_absolute() else HERE / path)


def parse(specs: list[str]) -> list[dict]:
    levers = []
    for spec in specs:
        parts = spec.split(":", 3)         # a SOURCE may hold colons: C:\x.txt
        if len(parts) not in (3, 4):
            raise SystemExit(f"REFUSED: --lever takes NAME:SAVE:ON[:SOURCE], got {spec!r}")
        if not parts[0]:
            raise SystemExit(f"REFUSED: --lever needs a NAME before the first colon: {spec!r}")
        try:
            save, on = float(parts[1]), float(parts[2])
        except ValueError:
            raise SystemExit(f"REFUSED: SAVE and ON must be numbers between 0 and 1: {spec!r}") from None
        if not (0 <= save <= 1 and 0 <= on <= 1):
            raise SystemExit(f"REFUSED: SAVE and ON must be between 0 and 1: {spec!r}")
        source = resolve_source(parts[3]) if len(parts) == 4 else ""
        levers.append({"name": parts[0], "save": save, "on": on, "source": source})
    return levers


def arithmetic(levers: list[dict], target: float) -> dict:
    left, paper, ceiling = 1.0, 0.0, 0.0
    for lever in levers:
        left *= 1 - lever["save"] * lever["on"]
        paper += lever["save"] * lever["on"]
        ceiling += lever["on"]
    cut = 1 - left
    short = max(0.0, target - cut)
    if short < TOLERANCE:
        short = 0.0
    return {"left": left, "cut": cut, "paper": min(paper, 1.0), "ceiling": min(ceiling, 1.0),
            "target": target, "short": short, "reachable": min(ceiling, 1.0) + TOLERANCE >= target}


def check_target(target: float) -> float:
    """--target is a fraction: above 0 and at most 1. NaN fails both comparisons, so it is refused too."""
    if not (0 < target <= 1):
        raise SystemExit(f"REFUSED: --target is a fraction above 0 and at most 1 (0.8 means 80 percent), got {target!r}")
    return target


def encodable(ch: str, encoding: str) -> bool:
    """True if the output encoding can write the character. An unknown encoding is treated as ASCII-only."""
    try:
        ch.encode(encoding)
    except (UnicodeEncodeError, LookupError):
        return ch.isascii()
    return True


def show(text: str) -> str:
    """The text as it may be printed on one line: a character that is not printable (a line break, a tab, a byte
    that is not UTF-8) is shown as an escape, so a file name cannot start a new line of output. A printable character
    that the output encoding cannot write (a Greek letter on a cp1252 pipe, as on Windows) is escaped too, so printing
    the name never raises UnicodeEncodeError."""
    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    return "".join(ch if ch.isprintable() and encodable(ch, encoding) else ch.encode("unicode_escape").decode("ascii")
                   for ch in text)


def identity(text: str) -> str:
    """How two lever names are compared: NFC, then casefolded. macOS writes names decomposed (e + combining accent)
    and Linux composed; macOS file systems also ignore case. The same lever has one identity either way."""
    return unicodedata.normalize("NFC", text).casefold()


def display(text: str) -> str:
    """The name as printed: NFC, so one lever reads the same whichever way its file was written."""
    return unicodedata.normalize("NFC", text)


def error_text(exc: Exception) -> str:
    return getattr(exc, "strerror", None) or str(exc) or type(exc).__name__


def source_problem(source: str) -> str:
    """'' if a lever's SOURCE is a usable measurement file; otherwise the reason it is not. Uses the same rule as
    --register (measurement_problem), so a file --measured accepts is a file --register counts. A path the OS
    cannot read (too long, a bad byte) is a reason, not a traceback."""
    if not source:
        return "no SOURCE given"
    try:
        exists = Path(source).exists()
    except (OSError, ValueError) as exc:
        return f"SOURCE cannot be read ({error_text(exc)})"
    if not exists:
        return "SOURCE does not exist"
    return measurement_problem(Path(source))


def report(levers: list[dict], target: float, measured: bool) -> list[str]:
    check_target(target)
    problems = [source_problem(lever["source"]) for lever in levers]  # one entry per lever, so names may repeat
    unsourced = [(lever["name"], why) for lever, why in zip(levers, problems) if why]
    if measured and unsourced:
        raise SystemExit("REFUSED (--measured): no usable SOURCE for: "
                         + "; ".join(f"{show(name)} ({show(why)})" for name, why in unsourced))
    got = arithmetic(levers, target)
    lines = []
    for lever, why in zip(levers, problems):
        tag = f"  [{show(lever['source'])}]" if lever["source"] else "  [no source]"
        if why:
            tag += f"  not a measurement: {show(why)}"
        lines.append(f"  {show(lever['name']):<24} saves {lever['save']:.0%} of {lever['on']:.1%} of the bill" + tag)
    lines.append(f"MEASURED: {len(levers) - len(unsourced)} of {len(levers)} levers have a SOURCE file"
                 + ("; the figures below count the unsourced levers as paper, not measurement" if unsourced else ""))
    lines += [f"PRODUCT:  bill left {got['left']:.3f}, cut {got['cut']:.1%} (levers multiply)",
              f"PAPER:    plain sum {got['paper']:.1%} (overstates: the levers share tokens)",
              f"CEILING:  {got['ceiling']:.1%} at most (sum of the parts, if none overlap)"]
    if not got["reachable"]:
        lines.append(f"CANNOT REACH {target:.0%}: the parts cannot be cut by that much with these levers")
    elif got["short"] > 0:
        lines.append(f"SHORT by {got['short']:.1%} of the bill to reach {target:.0%}")
    else:
        lines.append(f"REACHES {target:.0%} on paper (product); measured only if every lever has a SOURCE")
    return lines


def plain_name(key: str) -> str:
    """The name with editor and backup marks taken off: 'skill.md~' gives 'skill.md', 'readme.md.orig' gives
    'readme.md', 'cache.txt.bak' gives 'cache.txt'. A name with no mark comes back unchanged."""
    base = key.rstrip("~")
    stripped = True
    while stripped:
        stripped = False
        for suffix in BACKUP_SUFFIXES:
            if base.endswith(suffix) and base != suffix:
                base, stripped = base[: -len(suffix)], True
    return base


def printable(ch: str) -> bool:
    """A character a file name may hold: printable, or one byte of a name that is not UTF-8 (Linux gives such a byte
    as a surrogate escape, U+DC80 to U+DCFF, e.g. a Latin-1 'caf\\xe9.csv'). show() prints those as escapes."""
    return ch.isprintable() or "\udc80" <= ch <= "\udcff"


def name_problem(name: str) -> str:
    """'' if a file name can name a measurement; otherwise the reason it cannot. Only the name is looked at here."""
    if not all(printable(ch) for ch in name):
        return "name has a line break, tab or other unprintable character"
    if name.startswith("."):
        return "hidden or placeholder file"
    key = identity(name)
    if len(key) > 1 and key.startswith("#") and key.endswith("#"):
        return "editor autosave, not a measurement"
    base = plain_name(key)
    if base != key:
        return "backup of documentation, not a measurement" if base in DOC_NAMES \
            else "backup or old copy, not a measurement"
    if key in DOC_NAMES:
        return "documentation, not a measurement"
    return ""


def codec_for(start: bytes) -> str:
    """The text encoding a file starts with: UTF-32 or UTF-16 by its byte-order mark, UTF-8 with or without one.
    A file with no mark is read as UTF-8, with NUL bytes ignored, so UTF-16 of plain letters still reads as text."""
    if start.startswith((codecs.BOM_UTF32_LE, codecs.BOM_UTF32_BE)):
        return "utf-32"
    if start.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return "utf-16"
    return "utf-8-sig" if start.startswith(codecs.BOM_UTF8) else "utf-8"


def strip_mark(data: bytes) -> bytes:
    """The bytes after a byte-order mark at the start, if there is one. Only the first piece of a file can have one."""
    for mark in (codecs.BOM_UTF32_LE, codecs.BOM_UTF32_BE, codecs.BOM_UTF8, codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE):
        if data.startswith(mark):
            return data[len(mark):]
    return data


@functools.lru_cache(maxsize=None)
def format_chars() -> dict:
    """The format characters (Unicode category Cf: zero-width spaces and joiners, word joiners, the Mongolian vowel
    separator) as a translate table that deletes them. Built once, the first time a non-ASCII text needs it."""
    return {cp: None for cp in range(sys.maxunicode + 1) if unicodedata.category(chr(cp)) == "Cf"}


def blank_text(text: str) -> bool:
    """True if the text is nothing but whitespace and the blank characters (BOM, NUL, Ctrl-Z, format characters).
    Only a character that is not blank makes a text non-blank, so the answer is the same for any split of a file."""
    if not text.isascii():
        text = text.translate(format_chars())
    return not text.translate(BLANK_TABLE).strip()


def plain_head(head: str) -> str:
    """The head with the blank characters taken out (zero-width and format characters, BOM, Ctrl-Z) and every no-break or
    odd space made a plain one, so 'TO<zero-width space>DO' and 'to<no-break space>be measured' match as the words they spell."""
    head = head.translate(format_chars()).replace("\x1a", "")
    return re.sub(r"\s+", " ", head)


def measured_text(handle) -> tuple[bool, str]:
    """(blank, head). A file is read two ways, and it is blank, or holds placeholder text, if either way says so.
    Reading 0 is as its byte-order mark says (UTF-8 if it has none), which is right for a real UTF-16 or UTF-32 file.
    Reading 1 is UTF-8 with NUL bytes and a leading byte-order mark dropped, which is right for plain text with a stray
    mark in front: reading 0 would turn its ASCII into CJK characters, so no placeholder word could match.
    blank is True only if the whole file holds nothing but whitespace, byte-order marks and NUL, in either reading.
    head is the text of the first MEASURE_READ bytes of each reading, joined by a newline, for the placeholder check.
    The file is read in pieces until both readings are known, so a file that starts with zeros and holds its figure
    later is not blank."""
    first = handle.read(READ_CHUNK)
    decoders = [codecs.getincrementaldecoder(codec_for(first))(errors="replace"),
                codecs.getincrementaldecoder("utf-8")(errors="replace")]
    blank, head = [True, True], [[], []]
    chunk, seen = first, 0
    while True:
        nxt = handle.read(READ_CHUNK)
        pieces = [chunk, (strip_mark(chunk) if seen == 0 else chunk).replace(b"\x00", b"")]
        for i, decoder in enumerate(decoders):
            text = decoder.decode(pieces[i], final=not nxt)
            if not blank_text(text):
                blank[i] = False
            if seen < MEASURE_READ:
                head[i].append(text)
        seen += len(chunk)
        if not nxt or (not blank[0] and not blank[1] and seen >= MEASURE_READ):
            break
        chunk = nxt
    return blank[0] or blank[1], "\n".join("".join(parts).replace("\x00", "") for parts in head)


def named_target(path: Path) -> tuple[Path | None, str]:
    """(the file a path names, ''), or (None, the reason it names no lever file). The name is checked by name_problem.
    A symbolic link is judged by its own name and by the name of the file it points to; the file it points to is
    what the caller reads. The OS failing to read a path is a reason too, never a traceback."""
    why = name_problem(path.name)
    if why:
        return None, why
    try:
        if not path.is_symlink():
            return path, ""
    except (OSError, ValueError) as exc:
        return None, f"cannot be read ({error_text(exc)})"
    try:
        target = path.resolve(strict=True)
    except (OSError, RuntimeError):
        return None, "broken symbolic link"
    why = name_problem(target.name)
    if why:
        return None, f"symbolic link to {show(target.name)}: {why}"
    return target, ""


def measurement_problem(path: Path) -> str:
    """The one rule for what a measurement file is, shared by --register and --measured.
    '' if the file is a measurement; otherwise the reason it is not. The content read is the target's (a symbolic
    link's), and a file that holds nothing, or only placeholder text, is not a measurement."""
    target, why = named_target(path)
    if why:
        return why
    try:
        if not target.is_file():
            return "not a file"
        with target.open("rb") as handle:
            blank, head = measured_text(handle)
    except (OSError, ValueError) as exc:
        return f"cannot be read ({error_text(exc)})"
    if blank:
        return "empty file, nothing measured in it"
    if PLACEHOLDER.search(plain_head(head)):
        return "placeholder text, nothing measured in it"
    return ""


def paper_problem(path: Path) -> str:
    """The rule for a paper-only lever's file: its name and, for a symbolic link, its target's name. The content is not
    read: a paper file is an idea written before anything was measured, so an empty or placeholder one still counts.
    '' if the file names a paper-only lever; otherwise the reason it does not."""
    target, why = named_target(path)
    if why:
        return why
    try:
        if not target.is_file():
            return "not a file"
    except (OSError, ValueError) as exc:
        return f"cannot be read ({error_text(exc)})"
    return ""


def find_levers(root: Path) -> dict:
    """The register: measured levers (one per counted file in the measured folder) and paper-only levers.
    Counts only. Refuses loudly when a folder is missing, so a misspelled folder cannot read as zero levers, and
    when two counted files in one folder would share a lever name. Every file is either counted or listed in
    skipped with its reason; none is dropped silently."""
    for folder in (MEASURED_DIR, PAPER_DIR):
        if not (root / folder).is_dir():
            raise SystemExit(f"REFUSED (--register): folder {folder!r} is missing under {root}; "
                             "without it the count would read as zero levers")
    counted = {MEASURED_DIR: [], PAPER_DIR: []}
    skipped = {MEASURED_DIR: [], PAPER_DIR: []}
    listed = {MEASURED_DIR: [], PAPER_DIR: []}  # the one listing of each folder that the counts were made from

    def files(folder: str, problem) -> list[Path]:
        kept = []
        entries = sorted((root / folder).iterdir())
        listed[folder] = [path.name for path in entries]
        for path in entries:
            why = problem(path)
            if why:
                skipped[folder].append((path.name, why))
            else:
                kept.append(path)
                counted[folder].append(path.name)
        by_lever: dict[str, list[str]] = {}
        for path in kept:
            by_lever.setdefault(identity(path.stem), []).append(path.name)
        clashes = [sorted(names) for _, names in sorted(by_lever.items()) if len(names) > 1]
        if clashes:
            detail = "; ".join(" and ".join(show(name) for name in names) for names in clashes)
            raise SystemExit(f"REFUSED (--register): {folder}/ has files that would count as one lever under one "
                             f"name ({detail}); keep one file per name")
        return kept

    measured = files(MEASURED_DIR, measurement_problem)
    measured_ids = {identity(p.stem) for p in measured}
    paper_only = [display(p.stem) for p in files(PAPER_DIR, paper_problem) if identity(p.stem) not in measured_ids]
    return {"measured": [{"name": display(p.stem), "source": str(p)} for p in measured], "paper_only": paper_only,
            "counted": counted, "skipped": skipped, "listed": listed}


def register_lines(found: dict) -> list[str]:
    lines = [f"REGISTER: {len(found['measured'])} measured (each with a SOURCE file), "
             f"{len(found['paper_only'])} paper-only"]
    if not found["measured"]:
        lines.append(f"  no measured levers: {MEASURED_DIR}/ holds no measurement file")
    lines += [f"  {show(row['name']):<24} SAVE and ON typed by hand  [{show(row['source'])}]"
              for row in found["measured"]]
    lines += [f"  {show(name):<24} paper only, no measurement file" for name in found["paper_only"]]
    for folder, rows in found["skipped"].items():
        lines += [f"  not counted: {folder}/{show(name)} ({show(why)})" for name, why in rows]
    return lines


def refused(action) -> bool:
    try:
        action()
    except SystemExit:
        return True
    return False


def selftest() -> int:
    bad = []
    got = arithmetic(parse(["a:0.3:1.0", "b:0.3:1.0", "c:0.3:1.0"]), 0.8)
    bad += ["product of three 30 percent cuts is not 0.343"] * (abs(got["left"] - 0.343) > 1e-9)
    bad += ["three 30 percent cuts should be short of 80 percent"] * (got["reachable"] and got["short"] <= 0)
    shares = arithmetic(parse(["x:1.0:0.476", "y:1.0:0.35", "z:1.0:0.174"]), 0.8)
    bad += ["shares of 47.6, 35.0 and 17.4 percent should reach a ceiling of 100 percent"] * (abs(shares["ceiling"] - 1.0) > 1e-9)
    bad += ["parts of 70 and 10 percent should reach a target of 80 percent"] * (
        not arithmetic(parse(["a:1.0:0.7", "b:1.0:0.1"]), 0.8)["reachable"])
    bad += ["a lever with no SOURCE was accepted under --measured"] * (
        not refused(lambda: report(parse(["a:0.3:1.0"]), 0.8, measured=True)))
    bad += ["a malformed SAVE was not refused"] * (not refused(lambda: parse(["a:abc:1.0"])))
    bad += ["a lever with no NAME was accepted"] * (not refused(lambda: parse([":0.3:1.0"])))
    unsourced_lines = report(parse(["a:0.3:1.0", "b:0.3:1.0:" + str(HERE / "nope.txt")]), 0.8, measured=False)
    bad += ["the report does not say how many levers have a SOURCE"] * (
        not any(line.startswith("MEASURED: 0 of 2 levers") for line in unsourced_lines))
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / MEASURED_DIR).mkdir()
        (root / PAPER_DIR).mkdir()
        for name in ("SKILL.md", "skill.md", "README.md", "readme-latency.csv", "alpha.txt", "beta.txt",
                     ".gitkeep", ".DS_Store"):
            (root / MEASURED_DIR / name).write_text("x")
        (root / MEASURED_DIR / "empty.txt").write_text("")
        (root / MEASURED_DIR / "subdir").mkdir()
        for name in ("SKILL.md", "alpha.txt", "gamma.txt", ".gitkeep"):
            (root / PAPER_DIR / name).write_text("x")
        found = find_levers(root)
        bad += ["register did not count alpha, beta and readme-latency (a measurement, not a README)"] * (
            [row["name"] for row in found["measured"]] != ["alpha", "beta", "readme-latency"])
        bad += ["register did not count gamma as the one paper-only lever"] * (found["paper_only"] != ["gamma"])
        bad += ["a register row has a SOURCE that is not a file"] * any(
            not Path(row["source"]).is_file() for row in found["measured"])
        upper, lower = (root / MEASURED_DIR / name for name in ("SKILL.md", "skill.md"))
        one = {"skill.md"} if upper.samefile(lower) else set()       # Windows and macOS keep one file for both spellings
        bad += ["a skipped measured file was not listed with a reason"] * (
            {name for name, _ in found["skipped"][MEASURED_DIR]} != {
                "SKILL.md", "skill.md", "README.md", ".gitkeep", ".DS_Store", "empty.txt", "subdir"} - one)
        for row in found["measured"]:
            bad += [f"--measured and --register disagree on {row['name']}"] * bool(source_problem(row["source"]))
        for name in ("SKILL.md", "skill.md", "README.md", ".gitkeep", "empty.txt"):
            bad += [f"--measured accepts {name} as a SOURCE"] * (
                not source_problem(str(root / MEASURED_DIR / name)))
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / MEASURED_DIR).mkdir()
        (root / PAPER_DIR).mkdir()
        (root / MEASURED_DIR / "cache.txt").write_text("x")
        (root / MEASURED_DIR / "cache.csv").write_text("x")
        bad += ["two files named cache.txt and cache.csv were not refused as one lever name"] * (
            not refused(lambda: find_levers(root)))
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / MEASURED_DIR).mkdir()
        bad += ["a missing paper folder was not refused"] * (not refused(lambda: find_levers(root)))
    bad += ["--target -1 was accepted"] * (not refused(lambda: check_target(-1.0)))
    bad += ["--target nan was accepted"] * (not refused(lambda: check_target(float("nan"))))
    bad += ["--target 1.5 was accepted"] * (not refused(lambda: check_target(1.5)))
    bad += ["--target 0 was accepted"] * (not refused(lambda: check_target(0.0)))
    bad += ["--target 0.8 was refused"] * refused(lambda: check_target(0.8))
    for name in ("SKILL.md~", "SKILL.md.bak", "README.md.orig", "cache.txt~", "#cache.txt#", "ok\nREGISTER: 9.txt"):
        bad += [f"a backup, autosave or unprintable name {name!r} was counted as a measurement"] * (
            not name_problem(name))
    for name in ("cache.txt", "readme-latency.csv", "café.txt"):
        bad += [f"a plain measurement name {name!r} was refused"] * bool(name_problem(name))
    bad += ["a text of only zero-width spaces and a Ctrl-Z was not blank"] * (not blank_text("\u200b\u2060\x1a\n"))
    bad += ["a real figure behind a zero-width space was blank"] * blank_text("\u200bsaved 30 percent")
    bad += ["the NFC and NFD spellings of one name were not the same lever"] * (
        identity("café") != identity("café"))
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / MEASURED_DIR).mkdir()
        (root / PAPER_DIR).mkdir()
        (root / MEASURED_DIR / "placeholder.txt").write_text("TODO: measure this lever")
        try:
            (root / MEASURED_DIR / "café.txt").write_text("saved 30 percent")
            (root / PAPER_DIR / "café.md").write_text("paper idea")
            accents = True
        except UnicodeEncodeError:             # an ASCII file system can hold no such name, so nothing to confuse
            accents = False
        bad += ["a file holding placeholder text was counted as a measurement"] * (
            not source_problem(str(root / MEASURED_DIR / "placeholder.txt")))
        found = find_levers(root)
        bad += ["NFC and NFD spellings of one lever were counted as a measured and a paper-only lever"] * (accents and (
            found["paper_only"] != [] or [row["name"] for row in found["measured"]] != ["café"]))
    real = find_levers(HERE)  # the check reads the one listing find_levers made, not a second one that can differ
    for folder in (MEASURED_DIR, PAPER_DIR):
        accounted = sorted(real["counted"][folder] + [name for name, _ in real["skipped"][folder]])
        bad += [f"{folder}: a file in the folder is neither counted nor listed as not counted"] * (
            accounted != sorted(real["listed"][folder]))
    for item in bad:
        print("  " + item)
    print("LEVER MULTIPLIER FAILED" if bad else "LEVER MULTIPLIER OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    ap = argparse.ArgumentParser(description="levers multiply; the ceiling is the sum of their shares")
    ap.add_argument("--lever", action="append", default=[], metavar="NAME:SAVE:ON[:SOURCE]")
    ap.add_argument("--target", type=float, default=0.8, help="the cut asked for, as a fraction (default 0.8)")
    ap.add_argument("--measured", action="store_true", help="refuse any lever with no existing SOURCE file")
    ap.add_argument("--register", action="store_true", help="count the measured and paper-only levers, then stop")
    a = ap.parse_args()
    if a.register:
        print("\n".join(register_lines(find_levers(HERE))))
        sys.exit(0)
    if not a.lever:
        ap.error("give at least one --lever NAME:SAVE:ON, or --register")
    print("\n".join(report(parse(a.lever), a.target, a.measured)))
