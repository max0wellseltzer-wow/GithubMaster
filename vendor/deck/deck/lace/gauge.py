"""gauge: an edit that would leave a Python, JSON or TOML file unparsable is refused before it lands.

A go/no-go gauge (a fixed limit gauge passes or rejects a part without measuring it): before Edit, MultiEdit or
Write runs, Deck builds the file as it would be and parses it (ast, json, tomllib). A broken result is refused with
the exact line and message, while the file is still whole. Without it the break lands, a test run or import fails a
turn or two later, and the model reads a traceback to find a typo it made itself.
Files that were already unparsable before the edit are not judged. Escape: the same call again goes through.
Source: SWE-agent ACI (arXiv 2405.15793): a linter on edit raised solve rate 15.0% -> 18.0%.
"""
import ast
import hashlib
import json
import os

from . import common

NAME = "gauge"
ABOUT = "an edit that would leave a .py, .json or .toml file unparsable is refused, with the line"
KINDS = (".py", ".pyw", ".json", ".toml")


def problem(path: str, text: str) -> str:
    """'' when text parses as the file's kind; else 'line N: message'."""
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext in (".py", ".pyw"):
            ast.parse(text, filename=path)
        elif ext == ".json":
            json.loads(text) if text.strip() else None
        elif ext == ".toml":
            import tomllib
            tomllib.loads(text)
    except SyntaxError as e:
        return f"line {e.lineno}: {e.msg}" + (f"\n    {e.text.rstrip()}" if e.text else "")
    except ValueError as e:  # json.JSONDecodeError and tomllib.TOMLDecodeError are ValueErrors
        return str(e)
    except (ImportError, RecursionError, MemoryError):
        return ""
    return ""


def after(ev) -> tuple:
    """(path, text the file would hold after this call) or ("", None)."""
    fp = str(ev.inp.get("file_path") or "")
    if not fp.lower().endswith(KINDS):
        return "", None
    if ev.tool == "Write":
        return fp, str(ev.inp.get("content") or "")
    try:
        with open(fp, encoding="utf-8") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError):
        return "", None
    edits = ev.inp.get("edits") if ev.tool == "MultiEdit" else [ev.inp]
    if not isinstance(edits, list):
        return "", None
    for e in edits:
        old, new = str(e.get("old_string") or ""), str(e.get("new_string") or "")
        if not old or old not in text:
            return "", None  # Claude Code refuses this edit itself
        text = text.replace(old, new) if e.get("replace_all") else text.replace(old, new, 1)
    return fp, text


def pre_tool(ev):
    if ev.tool not in ("Edit", "MultiEdit", "Write"):
        return None
    fp, text = after(ev)
    if text is None:
        return None
    bad = problem(fp, text)
    if not bad:
        return None
    try:
        with open(fp, encoding="utf-8") as f:
            if problem(fp, f.read()):
                return None  # it was broken before this edit: not this gauge's to judge
    except (OSError, UnicodeDecodeError):
        pass
    key = hashlib.sha1((fp + "\0" + text).encode("utf-8", "replace")).hexdigest()[:12]
    seen = common.sess_load(ev.sid, NAME)
    if seen.get(key):
        return None
    seen[key] = 1
    common.sess_save(ev.sid, NAME, seen)
    return {"deny": (f"this {ev.tool} would leave {os.path.basename(fp)} unparsable ({bad}). The file is unchanged. "
                     "Fix the edit; the same call again is let through as it is.")}
