"""Drifts `parity.py --fuzz` found, each kept as the smallest event that showed it. Written by hand.

parity.py loads CASES from here as it does every cases_*.py. Each name says the hook and "(fuzz: ...)"; the comment
above it says what the native port did that its Python script does not. Found with --fuzz 40 --seed 0, 2026-12-13.
"""

from __future__ import annotations

import json
import os

from cases_find import NO_PROJECT, aged, coupled, tool
from cases_guide import logged, start
from cases_lean import PREDICT, SILENCE, bash_out, post, said
from parity import bash, edit, say, dirty, dry_on, fail, files, graves, plain, timed, write

WIP = "kits/limit/wip/wip.cap/wip_cap.py"
BREAKER = "guards/breaker/breaker.trip/breaker_trip.py"
BIG = "guards/bigwrite/bigwrite.cap/bigwrite_cap.py"

CASES = {
    # A lone surrogate is one byte to Python (encode("utf-8", "replace") writes "?"), three to the port: 999,998
    # bytes and one went through in Python and was refused natively. A high surrogate before a \u escape that is not
    # a low one was joined with it, so the NUL after it was lost and the write went through.
    "bigwrite_cap (fuzz: lone surrogates)": (BIG, [], plain, lambda t: [
        write("a.txt", "x" * 999_998 + "\ud800"), write("a.txt", "x" * 999_999 + "\udfff\udfff"),
        write("a.txt", "x" * 999_996 + "😀"), write("a.txt", "x" * 999_997 + "😀"),
        write("a.txt", "a\ud800\u0000b"), write("a.txt", "a\ud800\ud800b"), write("a.txt", "\udc00\ud800")], {}),
    # The port wrote a lone surrogate into its state as raw bytes (not UTF-8, so Python could not read the file back)
    # where json.dumps writes \ud800.
    "coupling_git (fuzz: lone surrogate)": ("kits/find/coupling/coupling.git/coupling_git.py", [], coupled, lambda t: [
        {"session_id": "\ud800", "tool_input": {"file_path": "<"}}], {}),
    # The port read a lone surrogate in the prompt as three U+FFFD and kept those; Python keeps the surrogate.
    "prompts_log (fuzz: lone surrogate)": ("kits/remember/prompts/prompts.log/prompts_log.py", ["--hook"], logged,
                                           lambda t: [{"hook_event_name": "UserPromptSubmit", "prompt": "\ud800"},
                                                     start("compact")], {}),
    "watch_mood (fuzz: lone surrogate)": ("kits/watch/watch/watch.mood/watch_mood.py", [], plain, lambda t: [
        {"prompt": "\udfff"}, {"prompt": "ok \ud800 x"}], {}),
    # No file_path: Python reads it as Path(""), the working folder, and still caches the deleted files; the port
    # stopped before that.
    "tombstone_names (fuzz: no file_path)": ("kits/remember/tombstone/tombstone.names/tombstone_names.py", ["--hook"],
                                             graves, lambda t: [{}], {}),
    # GHM_WIP that int() refuses: the Python hook fails (no answer, the write goes on); the port read 3.5 as 3.
    "wip_cap (fuzz: GHM_WIP=3.5)": (WIP, [], dirty, lambda t: [write("f")], {"GHM_WIP": "3.5"}),
    "wip_cap (fuzz: GHM_WIP=abc)": (WIP, [], dirty, lambda t: [write("f")], {"GHM_WIP": "abc"}),
    # A prompt that is not a string: Python logs str(prompt or ""), a list's or a dict's repr, a float as repr() writes
    # it; the port logged nothing for them, and a 0 as "0". Infinity and NaN, which json.loads reads, it did not read.
    "prompts_log (fuzz: prompt not a string)": ("kits/remember/prompts/prompts.log/prompts_log.py", ["--hook"], logged,
                                                lambda t: [{"hook_event_name": "UserPromptSubmit", "prompt": p} for p in (
        {"a": 100000000000000000000}, [1.5, -0.0, 1e-5, 0.0001, 123456789012345678, 1e16, 1e15, 0.1, 2.5e-7, 1e22],
        ["it's", '"q"', "both ' \"", "\u00a0\x7f\x01\u00e9\U0001f600\ud800\u2028\ufeff\U000e0001\x85\u00ad", "\\"],
        True, 5, 0, 0.0, 1e400, -1e400, float("nan"), [float("inf")], {"": None, "k": [False, {}]}, [], {})] + [start("compact")], {}),
    # A session_id that is not a string: Python writes str() of it ([None], 1.0, {'a': 'b'}); the port wrote its JSON.
    "prompts_log (fuzz: session_id not a string)": ("kits/remember/prompts/prompts.log/prompts_log.py", ["--hook"],
                                                    logged, lambda t: [
        {"hook_event_name": "UserPromptSubmit", "prompt": "p", "session_id": s}
        for s in ([None], 5, 1.0, 1e300, {"a": "b"}, True, ["it's", "\x00"])] + [start("compact")], {}),
    # A path with a lone surrogate: on POSIX, Python's read_text() raises (only \udc80..\udcff are bytes to it), so
    # the hook fails and keeps nothing; the port kept the file. Windows hands it on as UTF-16: not run there.
    **({} if os.name == "nt" else {"loop_cycle (fuzz: lone surrogate in the path)": (
        "guards/loop/loop.cycle/loop_cycle.py", [], plain, lambda t: [
            write("\udfff"), write("a\ud800b.txt"), write(str(t / "\udc80.txt")), write("x\udcff")], {})}),
    # A NUL in the path: Python's read_text() raises ValueError (embedded null byte), on every system.
    "loop_cycle (fuzz: NUL in the path)": ("guards/loop/loop.cycle/loop_cycle.py", [], plain, lambda t: [
        write("\u0000"), write("a\u0000b.txt"), write(str(t / "a.txt"))], {}),
    # Python's \w, \d, \s and \b know every script; the port's regex knew ASCII: a letter after "push" or "rm" ended
    # the word for it, and an Arabic-Indic digit or a no-break space did not make a redirect quiet.
    "dry_switch (fuzz: letters, digits, spaces outside ASCII)": ("kits/limit/dry/dry.switch/dry_switch.py", [], dry_on,
                                                                  lambda t: [bash(c) for c in (
        "git -C sub push\u00df or", "rm\u00e9 x", "\u00e9rm x", "ls \u0663>&\u0663", "ls\u00a0>\u00a0/dev/null",
        "git\u00a0add x", "git add\u0663", "cat a \u2028> b", "touch\u0301 f")], {}),
    # A lone surrogate in the error: Python keeps it in the line and the signature; the port's strip and split read
    # it as three U+FFFD.
    "error_atlas (fuzz: lone surrogate)": ("kits/remember/memory/memory.errors/error_atlas.py", [], lambda t: None,
                                           lambda t: [tool("PostToolUseFailure", error="\ud800e"),
                                                      tool("PostToolUseFailure", error=" Error \udfff x \n", sid="s2")],
                                           NO_PROJECT),
    # scope.path: Path.resolve() drops a trailing slash, the port's resolve kept it, so every edit inside "src/app/" was
    # refused; a NUL in the path makes Python's resolve() raise (no answer); \s and \S in the prompt know every script.
    "scope_path (fuzz: trailing slash, NUL, no-break space)": ("kits/limit/scope/scope.path/scope_path.py", [], plain,
                                                                lambda t: [
        say("  scope: src/app/\n", "s3"), edit("src/app/\u00e9", session_id="s3"), edit("src/app/x.py", session_id="s3"),
        edit(str(t / "src/app/"), session_id="s3"), edit("src/other.py", session_id="s3"),
        say("SCOPE: docs", "s4"), edit("\u0000", session_id="s4"), edit("docs/a\u0000.md", session_id="s4"),
        say("scope:\u00a0docs\u00a0x", "s5"), edit("docs/a.md", session_id="s5"), edit("src/a.py", session_id="s5"),
        say("scope: d\u00e9j\u00e0\u2028x", "s6"), edit("d\u00e9j\u00e0/a.md", session_id="s6"),
        edit("x.md", session_id="s6")], {}),
    # The blur of an error line: Python's \d and \w know every script, so an Arabic-Indic digit is a number to it.
    "error_atlas (fuzz: digits and words outside ASCII)": ("kits/remember/memory/memory.errors/error_atlas.py", [],
                                                           lambda t: None, lambda t: [
        tool("PostToolUseFailure", error=e, sid=f"d{i}") for i, e in enumerate(
            ["\u0663b", "Error \u0661\u0662.\u0663 at d\u00e9j\u00e0/f\u00e9.py", "fail '\u00e9' 0x1f \u00e9abcdef1"])],
                                                           NO_PROJECT),
    # str.lower() of an error line: Python turns \u0130 into i and a combining dot; the port left it.
    "error_atlas (fuzz: capital I with dot above)": ("kits/remember/memory/memory.errors/error_atlas.py", [], lambda t: None, lambda t: [
        tool("PostToolUseFailure", error=e, sid=f"n{i}") for i, e in enumerate(
            ["\u0130", "\u00c9CHEC \u0130stanbul", "Error: \u0130\u0307 x"])], NO_PROJECT),
    # A cwd Python's Path() refuses (a number, a list, True: TypeError) or cannot resolve (a NUL, a lone surrogate on
    # POSIX: ValueError): kit.root raises and the hook says nothing. The port read the number as a path, cut the NUL.
    "recent_files (fuzz: cwd that is no path)": ("kits/find/recent/recent.files/recent_files.py", [], aged, lambda t: [
        {"hook_event_name": "SessionStart", "source": "startup", "cwd": c}
        for c in ("\u0000", str(t) + "\u0000x", 5, [str(t)], True, *([] if os.name == "nt" else ["\udfff"]))], {}),
    "undo_edit (fuzz: cwd a number)": ("kits/remember/undo/undo.edit/undo_edit.py", ["--hook"], files, lambda t: [
        {"tool_input": {"file_path": str(t / "a.txt")}, "cwd": 100000000000000000000},
        {"hook_event_name": "PreToolUse", "tool_name": "Edit", "tool_input": {"file_path": str(t / "b.txt")}, "cwd": 1.5}], {}),
    # A command with a lone surrogate: Python's command.encode("utf-8") raises before the state is saved.
    "slow_background (fuzz: lone surrogate)": ("kits/limit/slow/slow.background/slow_background.py", [], timed,
                                               lambda t: [bash("\ud800", tool_use_id="u1"), bash("pytest \udfff -q")], {}),
    # The path is a folder: Python's read_text() raises IsADirectoryError, an OSError, so the text is "" and the
    # state is kept; the port stopped.
    "loop_cycle (fuzz: a folder as the path)": ("guards/loop/loop.cycle/loop_cycle.py", [], files, lambda t: [
        {"hook_event_name": "PostToolUse", "tool_name": "Write", "tool_input": {"file_path": str(t)}},
        {"hook_event_name": "PreToolUse", "tool_name": "Write", "tool_input": {"file_path": str(t), "content": "x"}}], {}),
    # An error line with no letter in it (only digits, any script's): Python learns no signature from it.
    "error_atlas (fuzz: no letter)": ("kits/remember/memory/memory.errors/error_atlas.py", [], lambda t: None, lambda t: [
        tool("PostToolUseFailure", error=e, sid=f"n{i}") for i, e in enumerate(
            ["\u0663", "0", "12 3.4", "__ 7", "-- \u00b2", "\u00e9 1"])], NO_PROJECT),
    # GHM_BREAKER_AFTER as Python reads it: str.isdigit() and int(), so an Arabic-Indic 2 is 2, and a superscript 2
    # (a digit to isdigit, not to int) makes the hook fail and say nothing. The port knew only ASCII digits.
    "breaker_trip (fuzz: GHM_BREAKER_AFTER an Arabic-Indic digit)": (BREAKER, [], plain, lambda t: [fail(), fail(), bash("pytest -q")],
                                                    {"GHM_BREAKER_AFTER": "\u0662"}),
    "breaker_trip (fuzz: GHM_BREAKER_AFTER a superscript two)": (BREAKER, [], plain, lambda t: [fail(), fail(), bash("pytest -q")],
                                                    {"GHM_BREAKER_AFTER": "\u00b2"}),
    # A transcript_path ending in "/": Path() drops it and reads the file (and nudges); the port found no file there.
    "watch_silence (fuzz: transcript_path with a trailing slash)": (SILENCE, [], plain, lambda t: [
        lambda: (t / "a.jsonl").write_text(json.dumps(said(120.0)), encoding="utf-8"),
        dict(post(t / "a.jsonl"), transcript_path=str(t / "a.jsonl") + "/")], {"GHM_SILENCE_MINUTES": "1"}),
    # A session_id that is no str: Python keys the nudge by str() of it ({}, [1], 1e400 is inf, None); the port raised.
    "watch_silence (fuzz: session_id not a string)": (SILENCE, [], plain, lambda t: [
        lambda: (t / "a.jsonl").write_text(json.dumps(said(120.0)), encoding="utf-8")] + [
        dict(post(t / "a.jsonl"), session_id=s) for s in ({}, [1, "a"], 1e400, None, 2.50, {"k": [True]})],
        {"GHM_SILENCE_MINUTES": "1"}),
    # A lone surrogate in the output is one byte to Python's size (encode("utf-8", "replace")), three to the port: a
    # wrong count in the line, and an output two bytes under the limit was cut. (--seed 101, 2026-12-24)
    "trim_predict (fuzz: lone surrogate)": (PREDICT, [], plain, lambda t: [
        bash_out("make # expect: ok", "ok" + "." * n, stderr="\ud800") for n in (296, 295, 500)], {}),
}
