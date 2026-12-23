"""chain, compile, console, clinic: the buttons (engine/buttons.py) as verbs."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from engine import buttons as b
from engine import ledger, place
from engine.registry import VERBS, verb


def _run_cmd(shelf: b.Shelf, rest: list) -> int:
    ap = argparse.ArgumentParser(prog="ghm chain run")
    ap.add_argument("name")
    ap.add_argument("folder", nargs="?", default=".")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--all", action="store_true", help="every workspace this PC tracks")
    given = ap.parse_args(rest)
    label, steps = shelf.get(given.name)
    if not given.folder.strip():
        raise SystemExit("REFUSED: no workspace was named. Choose one, or track a folder first.")
    if given.all:
        return _on_each(shelf, given.name, ledger.known(), given.json)
    folder = Path(given.folder).resolve()
    done = b.press(steps, folder)
    said = b.verdict(done, steps)
    shelf.note_run(given.name, folder, said)
    if given.json:
        print(json.dumps({"name": given.name, "label": label, "state": said, "steps": done, "of": len(steps)}))
    else:
        for row in done:
            print(f"--- {row['phrase']}: {row['state']}\n{row['output']}")
        print(f"=== {label}: {said.upper()}" + (f" at step {len(done)} of {len(steps)}" if said == "stopped" else ""))
    return b.STATES.index(said)


def _on_each(shelf: b.Shelf, name: str, folders: list, as_json: bool) -> int:
    if not folders:
        raise SystemExit("REFUSED: no workspace is tracked on this PC yet: ghm track <folder>")
    label, steps = shelf.get(name)
    if not any(b.WS in w for w in steps):
        raise SystemExit(f"REFUSED: {name!r} names no workspace, so it is run once, not once per workspace: ghm chain run {name}")
    rows = []
    for folder in folders:
        done = b.press(steps, folder)
        rows.append({"workspace": folder.as_posix(), "state": b.verdict(done, steps), "steps": done, "of": len(steps)})
        shelf.note_run(name, folder, rows[-1]["state"])
        if not as_json:
            print(f"{rows[-1]['state'].upper():<9}{folder}")
            print("".join(f"    {r['phrase']}: {r['state']}\n" for r in done if r["state"] != "ok"), end="")
    worst = max(b.STATES.index(r["state"]) for r in rows)
    if as_json:
        print(json.dumps({"name": name, "label": label, "state": b.STATES[worst], "workspaces": rows}))
    else:
        print(f"=== {label} on {len(rows)} workspaces: {('OK', 'FINDINGS', 'STOPPED')[worst]}")
    return worst


def _switch(shelf: b.Shelf, word: str, rest: list) -> int:
    folder = Path(rest[1] if len(rest) > 1 else ".").resolve()
    if not folder.is_dir() or (len(rest) > 1 and not rest[1].strip()):
        raise SystemExit(f"REFUSED: the folder {folder} is not there, or no workspace was named")
    if word == "on":
        shelf.trigger(rest[0], folder, True)
        from verbs.fit import apply_to
        try:
            place.sdk("settings_merge").own_repo()
            code, _ = apply_to(folder, None, [b.PIECE], [])
        except SystemExit as stop:
            if isinstance(stop.code, str):
                print(stop.code, file=sys.stderr)
            code = 1
        if code:
            shelf.trigger(rest[0], folder, False)
            raise SystemExit(f"REFUSED: the start hook could not be added to {folder} (see above), so nothing was "
                             "switched on. A folder with no stack gets one first: ghm init")
    else:
        shelf.trigger(rest[0], folder, False)
        if not any(where == folder for _, where in shelf.triggers()):
            subprocess.run([sys.executable, "-B", str(place.loadout() / "mirrorGHM.py"), "unapply", str(folder), b.PIECE, "--yes"],
                           stdin=subprocess.DEVNULL, capture_output=True)
            place.sdk("settings_merge").unhook(folder, "chainGHM.py")
    print(f"{rest[0]} is {'now run' if word == 'on' else 'no longer run'} at every session start in {folder}")
    return 0


@verb("chain", help="list|run|show|save|delete|on|off: buttons, named chains of ghm commands")
def chain(args: list) -> int:
    shelf = b.Shelf()
    word, rest = (args[0] if args else "list"), args[1:]
    if word not in b.CHAIN_WORDS:
        raise SystemExit(f"REFUSED: after `ghm chain` comes one of: {', '.join(b.CHAIN_WORDS)} (not {word!r})")
    if word == "list":
        print("".join(b.card(n, label, steps) for n, (label, steps) in shelf.all().items()), end="")
        return 0
    if word == "run":
        return _run_cmd(shelf, rest)
    if word == "show" and rest:
        print(b.sentence(*shelf.get(rest[0])))
        return 0
    if word == "save":
        ap = argparse.ArgumentParser(prog="ghm chain save")
        ap.add_argument("name")
        ap.add_argument("--label", default="")
        ap.add_argument("--step", action="append", default=[])
        given = ap.parse_args(rest)
        shelf.put(given.name, given.label, [b.wording(s) for s in given.step])
        print(f"saved\n{b.card(given.name, *shelf.mine()[given.name])}", end="")
        return 0
    if word == "delete" and rest:
        shelf.drop(rest[0])
        print(f"deleted {rest[0]}")
        return 0
    if word in ("on", "off") and rest:
        return _switch(shelf, word, rest)
    raise SystemExit(f"REFUSED: {word!r} is not one of: chain {'|'.join(b.CHAIN_WORDS)}, clinic, compile, console")


@verb("compile", help='"<label>: a, then b" [--save]: one sentence into one button')
def compile_(args: list) -> int:
    shelf = b.Shelf()
    keeping = "--save" in args
    name, label, steps = b.compiled(" ".join(p for p in args if p != "--save"))
    if keeping and name in shelf.mine():
        raise SystemExit(f"REFUSED: you have a button named {name!r} already (ghm chain show {name}); chain save replaces it on purpose")
    if keeping:
        shelf.put(name, label, steps)
    print(b.card(name, label, steps) + ("saved" if keeping else "not saved: add --save to keep it"))
    return 0


@verb("clinic", help="[<folder>] [--only a,b] [--all]: every clinician in one go")
def clinic(args: list) -> int:
    ap = argparse.ArgumentParser(prog="ghm clinic")
    ap.add_argument("folder", nargs="?", default=".")
    ap.add_argument("--only", default="")
    ap.add_argument("--all", action="store_true", help="also what a clear clinician printed")
    given = ap.parse_args(args)
    if not given.folder.strip():
        raise SystemExit("REFUSED: no workspace was named. Choose one, or track a folder first.")
    return b.clinic(Path(given.folder).resolve(), [n for n in given.only.split(",") if n], given.all)


def _attached(words: list) -> tuple:
    return subprocess.run([sys.executable, "-B", str(b.door()), *words]).returncode, ""


def _loose(words: list) -> tuple:
    name = b.LOOSE.get(words[0]) or f"{words[0]}GHM.py"
    return subprocess.run([sys.executable, "-B", str(place.loadout() / name), *words[1:]]).returncode, ""


def console_loop(shelf: b.Shelf, folder: Path, lines=None, runner=None) -> int:
    def listing() -> str:
        return "".join(f"  {n}  {name:<14}{label}\n" for n, (name, (label, _)) in enumerate(shelf.all().items(), 1))

    verbs = set(VERBS)
    if lines is None:
        try:
            import readline
            known = sorted({*verbs, *b.LOOSE, *b.WORKSHOP, *b.CLINICIANS, *shelf.all(), *(p.said for p in b.PHRASES),
                            "buttons", "help", "exit", "ws"})
            readline.set_completer(lambda text, i: ([w for w in known if w.startswith(text)] + [None])[i])
            readline.set_completer_delims("")
            readline.parse_and_bind("tab: complete")
        except ImportError:
            pass
        print(f"GithubMaster console. Workspace: {folder}\n{listing()}Type a number, a name, a phrase or a ghm command. help, exit.")

    def asked():
        try:
            while True:
                sys.stdout.flush()
                yield input("ghm> ")
        except (EOFError, KeyboardInterrupt):
            print()

    worst = 0
    for line in (lines if lines is not None else asked()):
        line = line.strip()
        if line in ("exit", "quit"):
            break
        try:
            words = b.split(line)
            first = (words or [""])[0]
            chains = shelf.all()
            if not line:
                continue
            if line in ("help", "?"):
                print(listing() + "".join(f"  {p.said:<28}{p.what}\n" for p in b.PHRASES)
                      + f"  also: any ghm command; {', '.join((*b.LOOSE, *b.WORKSHOP))}; a clinician by name "
                      f"({', '.join(b.CLINICIANS)}); ws <folder>; buttons; exit")
            elif line == "buttons":
                print(listing(), end="")
            elif first == "ws":
                folder = Path(" ".join(words[1:]) or ".").expanduser().resolve()
                print(f"workspace: {folder}" + ("" if folder.is_dir() else "  (not there yet)"))
            elif line in chains or (line.isdigit() and 0 < int(line) <= len(chains)):
                name = line if line in chains else list(chains)[int(line) - 1]
                done = b.press(chains[name][1], folder, runner or b.spoken)
                for row in done:
                    print(f"--- {row['phrase']}: {row['state']}\n{row['output']}")
                said = b.verdict(done, chains[name][1])
                worst = max(worst, b.STATES.index(said))
                print(f"=== {chains[name][0]}: {said.upper()}")
            elif first in b.LOOSE or first in b.CLINICIANS:
                code, _ = (runner or _loose)(words + ([str(folder)] if first in b.CLINICIANS and len(words) == 1 else []))
                print(f"=== exit {code}")
            else:
                words = words[1:] if words[:1] == ["ghm"] else words
                if not words:
                    raise SystemExit("REFUSED: `ghm` alone says nothing: type a ghm command, or help")
                words = ["run", *words] if words[0] in b.WORKSHOP else words
                words = words if words[0] in verbs else b.wording(line)
                if words[0] == "update" and set(words[1:]) - {"--no-apply"}:
                    raise SystemExit(f"REFUSED: {line!r} reads like a sentence; `update` takes only --no-apply (update everything is the phrase)")
                code, output = (runner or _attached)([str(folder) if w == b.WS else w for w in words])
                print(f"{output}\n=== exit {code}".lstrip())
        except SystemExit as refused:
            print(refused)
        except ValueError as error:
            print(f"REFUSED: {line!r} cannot be read: {error}")
        except KeyboardInterrupt:
            print()
    return worst


@verb("console", help="[<folder>]: a prompt to stay in")
def console(args: list) -> int:
    return console_loop(b.Shelf(), Path(args[0] if args else ".").expanduser().resolve())
