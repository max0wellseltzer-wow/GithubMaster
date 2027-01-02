"""hands_jobs: the chores of route.hands that edit text, settings, notes and data, or answer from them. No model is asked.

Each is a function on a Desk (hands_desk.py), registered by @chore with its usage line. A chore either does exactly what
its line says or raises Refused with the reason; it never guesses between two readings. Chores that read code or git,
or move files, are in hands_code.py. Standard library only.
Lines are cut with StringIO(text, newline="\\n").readlines(): at \\n only, ends kept (str.splitlines also cuts at
characters no editor counts as a line).
"""

from __future__ import annotations

import ast
import base64
import csv
import datetime
import decimal
import hashlib
import json
import os
import re
import subprocess
import sys
import tomllib
import unicodedata
import urllib.parse
from collections import Counter
from io import StringIO
from pathlib import Path

from hands_desk import CHORES, Refused, chore, glob_pattern, parse_fault, whole_flag

RING = "workshop/bench/ringGHM.py"
FENCE = re.compile(r" {0,3}(`{3,}|~{3,})")
MARKS = ("<" * 7, "|" * 7, "=" * 7, ">" * 7)              # built, never written out: this file must not look conflicted


def line_end(text: str) -> str:
    return "\r\n" if text.count("\r\n") * 2 > text.count("\n") else "\n"


def shown_line(text: str, most: int = 110) -> str:
    text = text.strip()
    return text if len(text) <= most else text[:most] + "..."


def one_or_many(count: int, word: str) -> str:
    return f"{count:,} {word}" + ("" if count == 1 else "s")


def passed_over(desk, test) -> None:
    """Says which closed files a sweep did not touch though they match: silence would read as "none left"."""
    hit = []
    for rel in dict.fromkeys(desk.left):
        if not desk.closed(rel):                         # may be read, only not edited
            try:
                if test(desk.text(rel)):
                    hit.append(rel)
            except Refused:
                continue
    desk.left.clear()
    if hit:
        desk.say(f"  left alone (closed to edits, or in .claude/, which only its own name reaches): {', '.join(hit[:8])}" + (f" and {len(hit) - 8} more" if len(hit) > 8 else ""))


# ---- text ----------------------------------------------------------------------------------------------------------
@chore("replace", "<old> <new> [<file, folder or glob>...] [--word] [--count N]",
       "the exact text <old> becomes <new> everywhere (--word: whole words only; --count N: refused unless there are exactly N)",
       2, None, {"word": False, "count": True}, True)
def do_replace(desk, words, flags):
    if len(words) >= 3 and words[1] in ("with", "to", "by", "->") and (len(words) == 3 or (words[3] == "in" and len(words) > 4)):
        words = [words[0], words[2], *words[4:]]         # `replace a with b in src`, as a person says it
    old, new, globs = words[0], words[1], words[2:]
    if not old:
        raise Refused("the text to replace is empty")
    if old == new:
        raise Refused("the old and the new text are the same")
    shape = re.escape(old)
    find = re.compile(rf"(?<!\w){shape}(?!\w)" if "word" in flags else shape)
    total, files, samples, other_case = 0, 0, [], 0
    for rel, text in desk.texts(globs, edit=True):
        got = find.search(text)
        if not got:
            other_case += len(re.findall(find.pattern, text, re.I))
            continue
        after, n = find.subn(lambda _: new, text)
        desk.write(rel, after)
        total, files = total + n, files + 1
        if len(samples) < 4:
            row = after.count("\n", 0, got.start()) + 1
            samples.append(f"  {rel}:{row}: {shown_line(after.split(chr(10))[row - 1])}")
    if not total:
        raise Refused(f"{old!r} is not in {'those files' if globs else 'any open file'}" +
                      (f"; {other_case} place(s) hold it in other letter case" if other_case else ""))
    want = whole_flag(flags, "count")
    if want is not None and want != total:
        raise Refused(f"--count {want}, but there are {total} (in {one_or_many(files, 'file')})")
    desk.say(f"replace: {one_or_many(total, 'place')} in {one_or_many(files, 'file')}")
    for line in samples:
        desk.say(line)
    passed_over(desk, find.search)


@chore("insert", "<file> before|after <text of one line> <new line(s)>", "new lines beside the one line that holds a text", 4, 4, edits=True)
def do_insert(desk, words, flags):
    rel, side, anchor, fresh = desk.path(words[0]), words[1].lower(), words[2], words[3]
    if side not in ("before", "after"):
        raise Refused(f"say before or after, not {words[1]!r}")
    rows = StringIO(desk.text(rel), newline="\n").readlines()
    hits = [n for n, row in enumerate(rows) if anchor in row]
    if not anchor.strip() or len(hits) != 1:
        raise Refused(f"{anchor!r} must be in exactly one line of {rel}; it is in {len(hits)}" +
                      (f" (lines {', '.join(str(n + 1) for n in hits[:8])})" if hits else ""))
    at, end = hits[0], line_end("".join(rows))
    block = [row + end for row in fresh.replace("\r\n", "\n").removesuffix("\n").split("\n")]
    if not rows[at].endswith("\n"):
        rows[at] += end
    place = at + (side == "after")
    if rows[place:place + len(block)] == block or (side == "before" and rows[max(0, at - len(block)):at] == block):
        desk.say(f"insert: it is there already ({rel}:{place + 1})")
        return
    rows[place:place] = block
    desk.write(rel, "".join(rows))
    desk.say(f"insert: {one_or_many(len(block), 'line')} at {rel}:{place + 1}")


@chore("append", "<file> <line>", "a line at a file's end, unless the file holds it already", 2, 2, edits=True)
def do_append(desk, words, flags):
    rel = desk.path(words[0])
    text = desk.text(rel)
    if words[1] in [row.rstrip("\r") for row in text.split("\n")]:
        desk.say(f"append: {rel} holds that line already")
        return
    end = line_end(text)
    desk.write(rel, text + ("" if not text or text.endswith("\n") else end) + words[1] + end)
    desk.say(f"append: 1 line to {rel}")


@chore("drop-lines", "<text> <file, folder or glob>...", "every line that holds a text is taken out", 2, None, edits=True)
def do_drop_lines(desk, words, flags):
    if not words[0].strip():
        raise Refused("the text is blank: every line would go")
    total, files = 0, 0
    for rel, text in desk.texts(words[1:], edit=True):
        rows = StringIO(text, newline="\n").readlines()
        stay = [row for row in rows if words[0] not in row]
        if len(stay) < len(rows):
            desk.write(rel, "".join(stay))
            total, files = total + len(rows) - len(stay), files + 1
    if not total:
        raise Refused(f"no line there holds {words[0]!r}")
    desk.say(f"drop-lines: {one_or_many(total, 'line')} out of {one_or_many(files, 'file')}")
    passed_over(desk, lambda text: words[0] in text)


@chore("header", "<text> <file, folder or glob>...", "a first line (a licence, a banner) on each file that lacks it, below a #! line or front matter",
       2, None, edits=True)
def do_header(desk, words, flags):
    done, fresh = 0, words[0].split("\n")
    for rel, text in desk.texts(words[1:], edit=True):
        if rel.endswith((".json", ".xml", ".html", ".svg", ".csv")):
            raise Refused(f"{rel}: this kind of file cannot take a first line of text")
        rows = StringIO(text, newline="\n").readlines()
        if fresh[0] in [row.strip() for row in rows[:12]]:
            continue
        at = 0
        while at < min(2, len(rows)) and (rows[at].startswith("#!") or re.match(r"#.*coding[:=]", rows[at])):
            at += 1
        if rows and rows[0].strip() == "---":            # front matter stays first
            at = next((n + 1 for n, row in enumerate(rows) if n and row.strip() == "---"), 0)
        rows[at:at] = [row + line_end(text) for row in fresh]
        desk.write(rel, "".join(rows))
        done += 1
    desk.say(f"header: added to {one_or_many(done, 'file')}")


@chore("sort-lines", "<file> [--unique] [--from N] [--to N]", "a file's lines, or lines N to N, in order (--unique: each once)", 1, 1,
       {"unique": False, "from": True, "to": True}, True)
def do_sort_lines(desk, words, flags):
    rel = desk.path(words[0])
    text = desk.text(rel)
    rows, end = StringIO(text, newline="\n").readlines(), line_end(text)
    first, last = whole_flag(flags, "from", 1) or 1, whole_flag(flags, "to", 1) or len(rows)
    if not first <= last <= len(rows):
        raise Refused(f"{rel} has {len(rows)} lines: {first} to {last} is not a part of it")
    part = [row.rstrip("\r\n") for row in rows[first - 1:last]]
    out = sorted(dict.fromkeys(part) if "unique" in flags else part)
    made = "".join(rows[:first - 1]) + "".join(row + end for row in out) + "".join(rows[last:])
    desk.write(rel, made if text.endswith("\n") or last < len(rows) else made.removesuffix(end))
    desk.say(f"sort-lines: {rel}, {one_or_many(len(part), 'line')}" + (f", {len(part) - len(out)} repeated out" if len(part) > len(out) else ""))


@chore("tidy", "[<file, folder or glob>...]", "blanks at line ends, mixed line ends and the last newline put right (no name: the files you changed)",
       0, None, edits=True)
def do_tidy(desk, words, flags):
    done, kept, globs = 0, [], words or desk.changed_names()
    for rel, text in desk.texts(globs, edit=True) if globs else []:
        if rel.endswith((".patch", ".diff", ".tsv", ".snap")) or not text:
            continue
        rows = [row.rstrip("\r") for row in text.split("\n")]
        hard = rel.lower().endswith((".md", ".markdown"))      # there two blanks at a line's end are a line break
        rows = [row.rstrip(" \t") + ("  " if hard and row.endswith("  ") and row.strip() else "") for row in rows]
        after = ("\n".join(rows).rstrip("\n") + "\n").replace("\n", line_end(text))
        if after == text:
            continue
        if rel.endswith(".py") and not same_python(text, after):
            kept.append(rel)                                   # the blanks are inside a string: they are data
            continue
        desk.write(rel, after)
        done += 1
    desk.say(f"tidy: {one_or_many(done, 'file')} put right" + (f"; left alone, a string would change: {', '.join(kept[:5])}" if kept else ""))


def same_python(before: str, after: str) -> bool:
    if parse_fault("x.py", before.encode()) or parse_fault("x.py", after.encode()):
        return False
    return ast.dump(ast.parse(before.lstrip("\ufeff"))) == ast.dump(ast.parse(after.lstrip("\ufeff")))


@chore("resolve", "ours|theirs|both <file>...", "merge-conflict blocks settled one way in the files named (both: ours, then theirs)", 2, None, edits=True)
def do_resolve(desk, words, flags):
    side = words[0].lower()
    if side not in ("ours", "theirs", "both"):
        raise Refused(f"say ours, theirs or both, not {words[0]!r}")
    steps = {(MARKS[0], ""): "ours", (MARKS[1], "ours"): "base", (MARKS[2], "ours"): "theirs", (MARKS[2], "base"): "theirs", (MARKS[3], "theirs"): "end"}
    for name in words[1:]:
        rel = desk.path(name)
        out, where, blocks, parts = [], "", 0, {}
        for n, row in enumerate(StringIO(desk.text(rel), newline="\n"), 1):
            mark = next((m for m in MARKS if row.startswith(m) and row[7:8] in (" ", "\r", "\n", "")), "")
            if mark == MARKS[2] and not where:
                mark = ""                                      # a line of = under a heading, outside any conflict
            step = steps.get((mark, where)) if mark else None
            if mark and not step:
                raise Refused(f"{rel}:{n}: the conflict marks are not in order; settle this one by hand")
            if step == "ours":
                parts, blocks = {"ours": [], "base": [], "theirs": []}, blocks + 1
            if step == "end":
                out += (parts["ours"] if side != "theirs" else []) + (parts["theirs"] if side != "ours" else [])
            if step:
                where = "" if step == "end" else step
            elif where:
                parts[where].append(row)
            else:
                out.append(row)
        if where or not blocks:
            raise Refused(f"{rel}: " + ("a conflict block never ends" if where else "there is no conflict in it"))
        desk.write(rel, "".join(out))
        desk.say(f"resolve: {rel}, {one_or_many(blocks, 'block')}, {side}")


@chore("ignore", "<pattern>...", "patterns added to .gitignore, each once; says which files they name are still tracked", 1, None, edits=True)
def do_ignore(desk, words, flags):
    text = desk.text(".gitignore") if desk.bytes(".gitignore") is not None else ""
    have, end = {row.strip() for row in text.split("\n")}, line_end(text)
    fresh = [w for w in dict.fromkeys(words) if w.strip() and w not in have]
    if any("\n" in w for w in fresh):
        raise Refused("a pattern is one line")
    if fresh:
        desk.write(".gitignore", text + ("" if not text or text.endswith("\n") else end) + "".join(w + end for w in fresh))
    desk.say(f"ignore: {len(fresh)} added" + (f", {len(words) - len(fresh)} there already" if len(words) > len(fresh) else ""))
    held = [n for n in desk.tracked() if any(not w.startswith(("!", "#")) and glob_pattern(w).fullmatch(n) for w in words)]
    if held:
        desk.say(f"  git still tracks {one_or_many(len(held), 'file')} they name ({', '.join(held[:4])}): git rm --cached <file> lets one go")


# ---- JSON ----------------------------------------------------------------------------------------------------------
def json_words(text: str) -> list:
    """The text's tokens without the space between them: two texts with the same ones say the same thing."""
    return re.findall(r'"(?:[^"\\]|\\.)*"|[^\s"\[\]{},:]+|[\[\]{},:]', text)


def loaded_json(rel: str, text: str):
    def once(pairs):
        twice = [k for k, n in Counter(k for k, _ in pairs).items() if n > 1]
        if twice:
            raise Refused(f"{rel} holds the key {twice[0]!r} twice in one object: writing it back would lose one")
        return dict(pairs)
    try:
        return json.loads(text.removeprefix("\ufeff"), object_pairs_hook=once)
    except (ValueError, RecursionError) as err:
        raise Refused(f"{rel} is not plain JSON ({str(err)[:100]})") from None


def json_style(rel: str, text: str, value, loose: bool = False) -> dict:
    """How the file is written, as json.dumps arguments: found by writing it back and getting the very same text. With
    loose, a file laid out by hand gets the nearest even layout, as long as every token stays the same."""
    near, tokens, body = None, json_words(text.removeprefix("\ufeff")), text.replace("\r\n", "\n").removeprefix("\ufeff").rstrip("\n")
    for ascii_only in (False, True):
        for indent in (2, 4, "\t", 1, 3, 8, None):
            for seps in ((",", ": "), (",", ":"), (", ", ": ")):
                how = {"indent": indent, "ensure_ascii": ascii_only, "separators": seps}
                made = json.dumps(value, **how)
                if made == body:
                    return how
                if near is None and json_words(made) == tokens:
                    first = re.search(r"\n([ \t]+)\S", body)
                    near = {**how, "indent": first.group(1) if first else 2, "separators": (",", ": ")}
    if near and loose:
        return near
    if near:
        raise Refused(f"{rel} is laid out by hand, so writing it back would change lines you did not name (--reformat lays it out evenly)")
    raise Refused(f"{rel} holds numbers or escapes that would come back written another way: change it by hand")


def json_text(text: str, value, how: dict) -> str:
    end = line_end(text)
    return ("\ufeff" if text.startswith("\ufeff") else "") + json.dumps(value, **how).replace("\n", end) + (end if text.endswith("\n") else "")


def key_steps(key: str) -> list:
    if key.startswith("/"):
        return [step.replace("~1", "/").replace("~0", "~") for step in key[1:].split("/")]
    return [step.replace("\0", ".") for step in key.replace("\\.", "\0").split(".")]


def json_at(rel: str, value, key: str, make: bool = False, there: bool = True):
    """(the holder of the key's last step, that step). Refused where the path breaks; with `there`, where it is missing."""
    steps = key_steps(key)
    for n, step in enumerate(steps):
        where = ".".join(steps[:n]) or "the top"
        if isinstance(value, list):
            if not re.fullmatch(r"\d+", step) or int(step) >= len(value):
                raise Refused(f"{rel}: {where} is a list of {len(value)}: {step!r} is no place in it")
            step = int(step)
        elif not isinstance(value, dict):
            raise Refused(f"{rel}: {where} is a plain value, it holds no {step!r}")
        last = n == len(steps) - 1
        if isinstance(value, dict) and step not in value and (there or not last):
            if not make:
                raise Refused(f"{rel} has no {'.'.join(steps[:n + 1])}; there: {', '.join(list(value)[:12])}")
            value[step] = {}
        if last:
            return value, step
        value = value[step]


@chore("json-set", "<file> <key.sub.key> <value> [--reformat]", "one value in a JSON file; the rest of the file stays letter for letter",
       3, 3, {"reformat": False}, True)
def do_json_set(desk, words, flags):
    rel = desk.path(words[0])
    text = desk.text(rel)
    data = loaded_json(rel, text)
    how = json_style(rel, text, data, "reformat" in flags)
    try:
        value = json.loads(words[2])
    except ValueError:
        value = words[2]
    holder, step = json_at(rel, data, words[1], make=True, there=False)
    before = "NEW KEY" if isinstance(holder, dict) and step not in holder else shown_line(json.dumps(holder[step], ensure_ascii=False), 60)
    holder[step] = value
    desk.write(rel, json_text(text, data, how))
    desk.say(f"json-set: {rel} {words[1]}: {before} -> {shown_line(json.dumps(value, ensure_ascii=False), 60)}")


@chore("json-drop", "<file> <key.sub.key> [--reformat]", "one key, or one place of a list, out of a JSON file", 2, 2, {"reformat": False}, True)
def do_json_drop(desk, words, flags):
    rel = desk.path(words[0])
    text = desk.text(rel)
    data = loaded_json(rel, text)
    how = json_style(rel, text, data, "reformat" in flags)
    holder, step = json_at(rel, data, words[1])
    gone = holder.pop(step)
    desk.write(rel, json_text(text, data, how))
    desk.say(f"json-drop: {rel} {words[1]} (it was {shown_line(json.dumps(gone, ensure_ascii=False), 60)})")


@chore("json-tidy", "<file, folder or glob>...", "JSON files laid out evenly, no value touched", 1, None, edits=True)
def do_json_tidy(desk, words, flags):
    done, kept = 0, []
    for rel, text in desk.texts(words, edit=True):
        if not rel.endswith(".json"):
            continue
        try:
            data = loaded_json(rel, text)
            how = json_style(rel, text, data, loose=True)
        except Refused as why:
            kept.append(f"  left alone: {why}")
            continue
        after = json_text(text, data, {**how, "indent": 2 if how["indent"] is None else how["indent"], "separators": (",", ": ")})
        after += "" if after.endswith("\n") else line_end(text)
        if after != text:
            desk.write(rel, after)
            done += 1
    desk.say(f"json-tidy: {one_or_many(done, 'file')} laid out")
    for line in kept[:8]:
        desk.say(line)


def json_shape(value, depth: int = 0) -> str:
    if isinstance(value, dict):
        if depth > 2:
            return f"{{{len(value)} keys}}"
        inner = ", ".join(f"{k}: {json_shape(v, depth + 1)}" for k, v in list(value.items())[:20])
        return "{" + inner + (f", +{len(value) - 20} more" if len(value) > 20 else "") + "}"
    if isinstance(value, list):
        return f"[{len(value)} x {json_shape(value[0], depth + 1)}]" if value else "[]"
    return {bool: "true/false", type(None): "null", str: "text"}.get(type(value), "number")


@chore("json", "<file> [<key.sub.key>]", "one value out of a JSON or TOML file; no key: its shape", 1, 2)
def do_json(desk, words, flags):
    rel = desk.path(words[0])
    text = desk.text(rel)
    try:
        data = tomllib.loads(text) if rel.endswith(".toml") else loaded_json(rel, text)
    except tomllib.TOMLDecodeError as err:
        raise Refused(f"{rel} is not TOML ({err})") from None
    if len(words) == 1:
        desk.say(f"{rel}: {json_shape(data)}")
        return
    holder, step = json_at(rel, data, words[1])
    desk.say(json.dumps(holder[step], ensure_ascii=False, indent=1, default=str))


# ---- notes ---------------------------------------------------------------------------------------------------------
def outside_fences(rows: list):
    """(number, row) of the lines of a markdown text that are no code."""
    fence = ""
    for n, row in enumerate(rows):
        mark = FENCE.match(row)
        if fence:
            if mark and mark.group(1).startswith(fence) and not row.strip().strip(fence[0]):
                fence = ""
        elif mark:
            fence = mark.group(1)
        else:
            yield n, row


def heading_slugs(text: str) -> list:
    """[(level, title, slug)] of a markdown text, the slugs as GitHub makes them."""
    seen, out = Counter(), []
    for _, row in outside_fences(text.split("\n")):
        found = re.match(r" {0,3}(#{1,6})[ \t]+(.+?)[ \t]*#*\s*$", row)
        if not found:
            continue
        title = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", found.group(2)).strip()
        slug = re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")
        out.append((len(found.group(1)), title, slug + (f"-{seen[slug]}" if seen[slug] else "")))
        seen[slug] += 1
    return out


@chore("toc", "<file.md>", "a table of contents under the title, made or brought up to date", 1, 1, edits=True)
def do_toc(desk, words, flags):
    rel = desk.path(words[0])
    text = desk.text(rel)
    first, last, end = "<!-- toc -->", "<!-- /toc -->", line_end(text)
    rows = StringIO(text, newline="\n").readlines()
    marks = [n for n, row in enumerate(rows) if row.strip() in (first, last)]
    if marks and [rows[n].strip() for n in marks] != [first, last]:
        raise Refused(f"{rel}: the {first} and {last} lines are not one pair")
    heads = [head for head in heading_slugs(text) if head[0] in (2, 3)]
    if not heads:
        raise Refused(f"{rel} has no ## headings to list")
    top = min(level for level, _, _ in heads)
    block = [first + end] + [f"{'  ' * (level - top)}- [{re.sub(r'[`*]', '', title)}](#{slug}){end}" for level, title, slug in heads] + [last + end]
    if marks:
        rows[marks[0]:marks[1] + 1] = block
    else:
        title_at = next((n for n, row in outside_fences(rows) if re.match(r"# \S", row)), None)
        if title_at is None:
            raise Refused(f"{rel} has no # title to put it under: write the lines {first} and {last} where it goes")
        rows[title_at + 1:title_at + 1] = [end] + block
    desk.write(rel, "".join(rows))
    desk.say(f"toc: {rel}, {len(heads)} headings")


def text_width(text: str) -> int:
    return sum(0 if unicodedata.combining(ch) else 2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in text)


def cells_of(row: str) -> list:
    body = row.strip().removeprefix("|")
    body = body[:-1] if body.endswith("|") and not body.endswith("\\|") else body
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", body)]


def table_text(rows: list, rule: list | None = None) -> list:
    """Rows of cells as an even markdown table; rule holds each column's `:---:` mark."""
    rule = rule or ["---"] * len(rows[0])
    widths = [max(3, *(text_width(row[n]) for row in rows)) for n in range(len(rows[0]))]
    line = [(":" if mark.startswith(":") else "-") + "-" * (width - 2) + (":" if mark.endswith(":") else "-") for mark, width in zip(rule, widths)]
    out = [[cell + " " * (width - text_width(cell)) for cell, width in zip(row, widths)] for row in rows]
    return ["| " + " | ".join(row) + " |" for row in [out[0], line, *out[1:]]]


@chore("tables", "<file, folder or glob>...", "the tables of markdown files lined up", 1, None, edits=True)
def do_tables(desk, words, flags):
    done, kept = 0, []
    for rel, text in desk.texts(words, edit=True):
        if not rel.lower().endswith((".md", ".markdown")):
            continue
        rows, end = StringIO(text, newline="\n").readlines(), line_end(text)
        free, n = {n for n, _ in outside_fences(rows)}, 0
        while n + 1 < len(rows):
            rule = cells_of(rows[n + 1])
            if not ({n, n + 1} <= free and "|" in rows[n] and "|" in rows[n + 1] and all(re.fullmatch(r":?-+:?", c) for c in rule)
                    and len(cells_of(rows[n])) == len(rule) and not rows[n].startswith(("    ", "\t"))):
                n += 1
                continue
            stop = n + 2
            while stop < len(rows) and stop in free and "|" in rows[stop]:
                stop += 1
            body = [cells_of(row) for row in [rows[n], *rows[n + 2:stop]]]
            if any(len(row) != len(rule) for row in body):
                kept.append(f"{rel}:{n + 1}")
            else:
                indent, ended = re.match(r" *", rows[n]).group(), rows[stop - 1].endswith("\n")
                rows[n:stop] = [indent + row + end for row in table_text(body, rule)]
                rows[stop - 1] = rows[stop - 1] if ended else rows[stop - 1].removesuffix(end)
            n = stop
        if "".join(rows) != text:
            desk.write(rel, "".join(rows))
            done += 1
    desk.say(f"tables: lined up in {one_or_many(done, 'file')}" + (f"; left alone, a row has another number of cells: {', '.join(kept[:6])}" if kept else ""))


# ---- data ----------------------------------------------------------------------------------------------------------
def data_rows(desk, name: str) -> tuple:
    """(columns, rows as dicts) of a CSV, TSV, JSON or JSON-lines file."""
    rel = desk.path(name)
    text, kind = desk.text(rel).removeprefix("\ufeff"), rel.lower().rsplit(".", 1)[-1]
    if kind in ("csv", "tsv"):
        first = text.split("\n", 1)[0]
        sign = "\t" if kind == "tsv" else ";" if ";" in first and "," not in first else ","
        try:
            grid = [row for row in csv.reader(StringIO(text, newline=""), delimiter=sign, strict=True) if row]
        except csv.Error as err:
            raise Refused(f"{rel} is not sound {kind.upper()} ({err})") from None
        if not grid:
            raise Refused(f"{rel} is empty")
        head = [cell.strip() for cell in grid[0]]
        if len(set(head)) != len(head):
            raise Refused(f"{rel} names a column twice in its first line")
        odd = next((n for n, row in enumerate(grid) if len(row) != len(head)), None)
        if odd:
            raise Refused(f"{rel}: row {odd} has {len(grid[odd])} cells, the first line has {len(head)}")
        return head, [dict(zip(head, row)) for row in grid[1:]]
    if kind in ("jsonl", "ndjson"):
        rows = [loaded_json(f"{rel}, line {n},", line) for n, line in enumerate(text.split("\n"), 1) if line.strip()]
    elif kind == "json":
        rows = loaded_json(rel, text)
    else:
        raise Refused(f"{rel}: data chores read .csv, .tsv, .json and .jsonl")
    if not isinstance(rows, list) or not rows or not all(isinstance(row, dict) for row in rows):
        raise Refused(f"{rel} is not a list of objects (json {rel} shows its shape)")
    return list(dict.fromkeys(k for row in rows for k in row)), rows


def as_number(value):
    """The value as an exact number (1,299.90 too), or None when it is none."""
    if isinstance(value, bool) or value is None:
        return None
    text = str(value).strip()
    try:
        number = decimal.Decimal(text.replace(",", "") if re.fullmatch(r"-?\d{1,3}(,\d{3})+(\.\d+)?", text) else text)
        return number if number.is_finite() else None
    except decimal.InvalidOperation:
        return None


def plain_number(number) -> str:
    text = f"{number:f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


def is_empty(value) -> bool:
    return value is None or str(value).strip() == ""


def need_columns(have: list, wanted: list) -> None:
    for name in wanted:
        if name not in have:
            raise Refused(f"there is no column {name!r}; there: {', '.join(have[:30])}")


def cell_text(value, most: int = 60) -> str:
    text = "" if value is None else value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return shown_line(text.replace("|", "\\|").replace("\n", " "), most)


@chore("data", "<file.csv|tsv|json|jsonl>", "what a data file holds: rows, and each column's kind, empty cells, distinct values and range", 1, 1)
def do_data(desk, words, flags):
    head, rows = data_rows(desk, words[0])
    out = [["column", "kind", "empty", "distinct", "lowest", "highest"]]
    for name in head:
        full = [row.get(name) for row in rows if not is_empty(row.get(name))]
        numbers = [as_number(v) for v in full]
        numeric = bool(full) and None not in numbers
        texts = sorted({v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) for v in full})
        low, high = (plain_number(min(numbers)), plain_number(max(numbers))) if numeric else (texts[0], texts[-1]) if texts else ("", "")
        out.append([cell_text(name), "number" if numeric else "text" if full else "empty", str(len(rows) - len(full)), str(len(texts)),
                    cell_text(low, 24), cell_text(high, 24)])
    desk.say(f"{words[0]}: {one_or_many(len(rows), 'row')}, {one_or_many(len(head), 'column')}")
    for line in table_text(out):
        desk.say(line)


def row_test(text: str, have: list):
    found = re.fullmatch(r"\s*(.+?)\s*(!=|>=|<=|=|>|<|~)\s*(.*?)\s*", text, re.S)
    if not found:
        raise Refused(f"--where reads <column><sign><value> with = != > < >= <= or ~ (holds), not {text!r}")
    name, sign, want = found.groups()
    need_columns(have, [name])
    number = as_number(want)

    def test(row) -> bool:
        value = row.get(name)
        mine, text = as_number(value), str("" if value is None else value)
        if sign == "~":
            return want.lower() in text.lower()
        if sign in ("=", "!="):
            same = mine == number if mine is not None and number is not None else text == want
            return same == (sign == "=")
        a, b = (mine, number) if number is not None else (text or None, want)
        if a is None:
            return False                                       # an empty cell, or no number beside one, is on neither side
        return {">": a > b, "<": a < b, ">=": a >= b, "<=": a <= b}[sign]
    return test


@chore("rows", "<file> <column,column|*> [--where <column=value>] [--sort <column>] [--desc] [--top N]",
       "rows of a data file as a table: chosen columns, filtered, sorted", 2, 2, {"where": True, "sort": True, "desc": False, "top": True})
def do_rows(desk, words, flags):
    head, rows = data_rows(desk, words[0])
    names = head if words[1] == "*" else [name.strip() for name in words[1].split(",")]
    need_columns(head, names + ([flags["sort"]] if "sort" in flags else []))
    if "where" in flags:
        rows = list(filter(row_test(flags["where"], head), rows))
    if "sort" in flags:
        key = flags["sort"]
        full, empty = [r for r in rows if not is_empty(r.get(key))], [r for r in rows if is_empty(r.get(key))]
        numeric = all(as_number(r[key]) is not None for r in full)
        rows = sorted(full, key=lambda r: as_number(r[key]) if numeric else str(r[key]), reverse="desc" in flags) + empty
    top = whole_flag(flags, "top", 1) or 30
    desk.say(f"rows: {len(rows)} found" + (f", the first {top} shown" if len(rows) > top else ""))
    for line in table_text([names] + [[cell_text(row.get(name)) for name in names] for row in rows[:top]]) if rows else []:
        desk.say(line)


@chore("sum", "<file> <column> [--by <column>] [--where <column=value>]", "count, total, mean, lowest and highest of a column, exact (--by: for each value of another)",
       2, 2, {"by": True, "where": True})
def do_sum(desk, words, flags):
    head, rows = data_rows(desk, words[0])
    need_columns(head, [words[1]] + ([flags["by"]] if "by" in flags else []))
    test, groups, empty = row_test(flags["where"], head) if "where" in flags else None, {}, 0
    for n, row in enumerate(rows, 1):
        if test and not test(row):
            continue
        value = row.get(words[1])
        if is_empty(value):
            empty += 1
            continue
        number = as_number(value)
        if number is None:
            raise Refused(f"row {n} holds {value!r} in {words[1]!r}, which is no number")
        groups.setdefault(cell_text(row.get(flags["by"])) if "by" in flags else "all", []).append(number)
    if not groups:
        raise Refused("no row there holds a number")
    out = [[flags.get("by", " "), "count", "total", "mean", "lowest", "highest"]]
    for name, got in sorted(groups.items(), key=lambda pair: -sum(pair[1])):
        out.append([name, str(len(got)), *(plain_number(v) for v in (sum(got), round(sum(got) / len(got), 4), min(got), max(got)))])
    desk.say(f"sum of {words[1]}: {plain_number(sum(sum(g) for g in groups.values()))}" + (f" ({empty} empty left out)" if empty else ""))
    for line in table_text(out[:41]):
        desk.say(line)


def number_like(value):
    """A number only where writing it gives the very same text back: 007, 1.10 and +4 stay text."""
    if isinstance(value, str) and re.fullmatch(r"-?(0|[1-9]\d{0,14})(\.\d{1,12})?", value) and value != "-0":
        number = float(value) if "." in value else int(value)
        return number if str(number) == value else value
    return value


def ring_at() -> Path | None:
    """ringGHM.py, which grows code from examples: in the clone this file sits in, $GHM_HOME, or where `ghm` lives."""
    spots = [*Path(__file__).resolve().parents, *map(Path, filter(None, [os.environ.get("GHM_HOME")]))]
    found = next((s for s in spots if (s / RING).is_file()), None)
    if not found:
        try:
            said = subprocess.run(["ghm", "where"], capture_output=True, text=True, timeout=20).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            said = ""
        found = Path(said) if said and (Path(said) / RING).is_file() else None
    return found and found / RING


@chore("fill", "<file.csv|tsv> <column[,column]> <column to fill>",
       "the rest of a half-filled column, worked out from the two or more rows you filled (no model: code grown from them, and shown)", 3, 3, edits=True)
def do_fill(desk, words, flags):
    head, rows = data_rows(desk, words[0])
    rel, given, want = desk.path(words[0]), [name.strip() for name in words[1].split(",")], words[2]
    need_columns(head, [*given, want])
    if rel.lower().rsplit(".", 1)[-1] not in ("csv", "tsv"):
        raise Refused(f"{rel}: fill works on .csv and .tsv")
    done, todo = [r for r in rows if r[want]], [r for r in rows if not r[want] and all(r[g] for g in given)]
    if len({r[want] for r in done}) < 2:
        raise Refused(f"fill {want!r} by hand in two rows or more, each another answer: they are the examples")
    if not todo:
        raise Refused(f"no row has {' and '.join(given)} and an empty {want!r}")
    ring = ring_at()
    if not ring:
        raise Refused("fill needs GithubMaster on this computer (ghm where)")
    whole = all(re.fullmatch(r"-?(0|[1-9]\d{0,14})", r[c]) for r in done for c in [*given, want]) and all(re.fullmatch(r"-?(0|[1-9]\d{0,14})", r[g]) for r in todo for g in given)
    kind = int if whole else str
    asked = {"rows": [[kind(r[g]) for g in given] for r in done], "wants": [kind(r[want]) for r in done], "values": [[kind(r[g]) for g in given] for r in todo]}
    run = subprocess.run([sys.executable, "-B", str(ring), "_like"], input=json.dumps(asked), capture_output=True, text=True, encoding="utf-8", timeout=60)
    got = json.loads(run.stdout) if run.returncode == 0 and run.stdout.startswith("{") else {}
    if not got.get("code"):
        raise Refused(f"no short rule turns {' and '.join(given)} into {want!r} in all {len(done)} rows you filled")
    odd = next((n for n, v in enumerate(got["values"]) if v is None), None)
    if odd is not None:
        raise Refused(f"the rule from your rows ({got['code']}) has no answer for {', '.join(todo[odd][g] for g in given)!r}: fill that row by hand")
    for row, value in zip(todo, got["values"]):
        row[want] = str(value)
    text, out = desk.text(rel), StringIO()
    sign = "\t" if rel.lower().endswith(".tsv") else ";" if ";" in text.split("\n", 1)[0] and "," not in text.split("\n", 1)[0] else ","
    csv.writer(out, delimiter=sign, lineterminator=line_end(text)).writerows([head, *([r[h] for h in head] for r in rows)])
    desk.write(rel, ("\ufeff" if text[:1] == "\ufeff" else "") + out.getvalue())
    desk.say(f"fill: {one_or_many(len(todo), 'row')} of {want} worked out from the {len(done)} you filled, by {got['code']}")
    for row in todo[:5]:
        desk.say(f"  {', '.join(row[g] for g in given)} -> {row[want]}")


@chore("convert", "<from> <to> [--types] [--over]", "a data file as .csv, .tsv, .json, .jsonl or .md (--types: number-like text becomes numbers; --over: replace <to>)",
       2, 2, {"types": False, "over": False}, True)
def do_convert(desk, words, flags):
    source, target = desk.path(words[0]), desk.path(words[1])
    kind = target.lower().rsplit(".", 1)[-1]
    if source == target:
        raise Refused("from and to are the same file")
    if desk.bytes(target) is not None and "over" not in flags:
        raise Refused(f"{target} is there already (--over replaces it)")
    if source.endswith(".toml") and kind == "json":
        try:
            desk.write(target, json.dumps(tomllib.loads(desk.text(source)), indent=2, ensure_ascii=False, default=str) + "\n")
        except tomllib.TOMLDecodeError as err:
            raise Refused(f"{source} is not TOML ({err})") from None
        desk.say(f"convert: {source} -> {target}")
        return
    head, rows = data_rows(desk, source)
    if "types" in flags:
        rows = [{k: number_like(v) for k, v in row.items()} for row in rows]
    if kind == "json":
        made = json.dumps(rows, indent=2, ensure_ascii=False) + "\n"
    elif kind in ("jsonl", "ndjson"):
        made = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    elif kind in ("csv", "tsv", "md"):
        grid = [head]
        for n, row in enumerate(rows, 1):
            held = next((name for name, value in row.items() if isinstance(value, (dict, list))), None)
            if held is not None:
                raise Refused(f"row {n} holds a list or an object in {held!r}, which has no place in .{kind}")
            grid.append(["" if row.get(name) is None else row[name] if isinstance(row[name], str) else json.dumps(row[name]) for name in head])
        if kind == "md":
            made = "\n".join(table_text([[c.replace("|", "\\|").replace("\n", "<br>") for c in row] for row in grid])) + "\n"
        else:
            out = StringIO()
            csv.writer(out, delimiter="\t" if kind == "tsv" else ",", lineterminator="\n").writerows(grid)
            made = out.getvalue()
    else:
        raise Refused(f"{target}: convert writes .csv, .tsv, .json, .jsonl and .md")
    desk.write(target, made)
    desk.say(f"convert: {source} -> {target}, {one_or_many(len(rows), 'row')}, {one_or_many(len(head), 'column')}")


# ---- small answers -------------------------------------------------------------------------------------------------
def worked_out(asked: str) -> decimal.Decimal:
    text = asked.replace("\u00d7", "*").replace("\u00f7", "/").replace("^", "**")
    text = re.sub(r"(?<![\w.])\d{1,3}(?:,\d{3})+(?![\d,])", lambda m: m.group().replace(",", ""), text)
    text = re.sub(r"(\d[\d.]*)\s*%\s*of\s+", r"(\1/100)*", text).strip()
    calls = {"min": min, "max": max, "abs": abs, "sum": lambda *v: sum(v), "sqrt": lambda v: v.sqrt(), "round": lambda v, n=0: round(v, int(n))}
    floor = lambda v: v.to_integral_value(decimal.ROUND_FLOOR)   # noqa: E731
    signs = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b, ast.Div: lambda a, b: a / b,
             ast.FloorDiv: lambda a, b: floor(a / b), ast.Mod: lambda a, b: a - b * floor(a / b), ast.Pow: lambda a, b: a ** b}

    def value(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return decimal.Decimal(ast.get_source_segment(text, node).replace("_", ""))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            return -value(node.operand) if isinstance(node.op, ast.USub) else value(node.operand)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in calls and not node.keywords:
            return decimal.Decimal(calls[node.func.id](*map(value, node.args)))
        if isinstance(node, ast.BinOp) and type(node.op) in signs:
            a, b = value(node.left), value(node.right)
            if isinstance(node.op, ast.Pow) and (abs(b) > 1000 or abs(a) > 10 ** 12):
                raise Refused("that power is too big")
            return signs[type(node.op)](a, b)
        raise Refused(f"calc reads numbers, + - * / // % ^ ( ), `x% of y`, and {', '.join(calls)}: not {asked!r}")
    try:
        with decimal.localcontext(prec=50):
            return value(ast.parse(text, mode="eval").body)
    except (SyntaxError, decimal.DecimalException, TypeError, ValueError, RecursionError) as err:
        raise Refused(f"{asked!r} has no answer ({type(err).__name__})") from None


@chore("calc", "<sum>", "arithmetic, exact to 28 digits: `calc 15% of 1,299.90`, `calc (3+4)*2^10`", 1, None)
def do_calc(desk, words, flags):
    answer = worked_out(" ".join(words))
    with decimal.localcontext(prec=28):
        desk.say(f"{' '.join(words)} = {plain_number(+answer)}")


def as_date(text: str) -> datetime.date:
    if text.lower() == "today":
        return datetime.date.today()
    try:
        if re.fullmatch(r"\d{4}-\d\d-\d\d", text):
            return datetime.date.fromisoformat(text)
    except ValueError:
        pass
    raise Refused(f"{text!r} is no date: write it as 2026-12-25, or today")


@chore("days", "<date> [<date> | +N | -N]", "days between two dates, or the date N days on (dates: 2026-12-25 or today)", 1, 2)
def do_days(desk, words, flags):
    first = as_date(words[0])
    if len(words) == 1:
        gap = (first - datetime.date.today()).days
        desk.say(f"{first} is a {first:%A}, " + (f"{one_or_many(abs(gap), 'day')} {'from now' if gap > 0 else 'ago'}" if gap else "today"))
    elif re.fullmatch(r"[+-]\d{1,6}", words[1]):
        try:
            then = first + datetime.timedelta(int(words[1]))
        except OverflowError:
            raise Refused("that date is outside the calendar") from None
        desk.say(f"{first} {words[1]} days = {then}, a {then:%A}")
    else:
        second = as_date(words[1])
        desk.say(f"{first} to {second}: {one_or_many((second - first).days, 'day')}")


@chore("hash", "<file>...", "the SHA-256 of files", 1, None)
def do_hash(desk, words, flags):
    for name in words:
        rel = desk.path(name)
        why, data = desk.closed(rel), desk.bytes(rel)
        if why or data is None:
            raise Refused(f"{rel}: {why or 'there is no such file'}")
        desk.say(f"{hashlib.sha256(data).hexdigest()}  {rel}")


CODES = {"base64": (lambda t: base64.b64encode(t.encode()).decode(),
                    lambda t: base64.b64decode(t.translate(str.maketrans("-_", "+/")) + "=" * (-len(t) % 4), validate=True).decode()),
         "url": (lambda t: urllib.parse.quote(t, safe=""), lambda t: urllib.parse.unquote(t, errors="strict")),
         "hex": (lambda t: t.encode().hex(), lambda t: bytes.fromhex(t).decode()),
         "json": (lambda t: json.dumps(t, ensure_ascii=False), lambda t: str(json.loads(t)))}


def coded(desk, words: list, way: int) -> None:
    if words[0] not in CODES:
        raise Refused(f"the codes are {', '.join(CODES)}, not {words[0]!r}")
    try:
        desk.say(CODES[words[0]][way](words[1]))
    except ValueError:                                         # binascii.Error and UnicodeDecodeError are ValueErrors
        raise Refused(f"that is not {words[0]} of a text") from None


@chore("encode", "base64|url|hex|json <text>", "a text encoded", 2, 2)
def do_encode(desk, words, flags):
    coded(desk, words, 0)


@chore("decode", "base64|url|hex|json <text>", "a text decoded", 2, 2)
def do_decode(desk, words, flags):
    coded(desk, words, 1)


@chore("count", "<text> [<file, folder or glob>...] [--word]", "how often a text occurs, by file", 1, None, {"word": False})
def do_count(desk, words, flags):
    if not words[0]:
        raise Refused("the text is empty")
    shape = re.escape(words[0])
    find = re.compile(rf"(?<!\w){shape}(?!\w)" if "word" in flags else shape)
    got = {rel: n for rel, text in desk.texts(words[1:]) if (n := len(find.findall(text)))}
    desk.say(f"{words[0]!r}: {one_or_many(sum(got.values()), 'place')} in {one_or_many(len(got), 'file')}")
    for rel, n in sorted(got.items(), key=lambda pair: (-pair[1], pair[0]))[:25]:
        desk.say(f"  {n:>6}  {rel}")
    if len(got) > 25:
        desk.say(f"  and {len(got) - 25} more files")


if __name__ == "__main__":
    sys.exit(f"hands_jobs.py is a part of route.hands ({len(CHORES)} chores): run route_hands.py")
