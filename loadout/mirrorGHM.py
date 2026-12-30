"""mirrorGHM, GithubMaster's mirror (GHM marks a tool that lives in GithubMaster): the opposite of applyGHM, its reflection, and views of it.

    python <GithubMaster>/loadout/mirrorGHM.py unapply <repo> <piece> [--yes]   take a piece out (no --yes: the plan only)
    python <GithubMaster>/loadout/mirrorGHM.py adopt <repo>                     which piece each hook of a hand-wired workspace is; changes nothing
    python <GithubMaster>/loadout/mirrorGHM.py diff <repoA> <repoB>             pieces in one only, in both, and scripts one has older
    python <GithubMaster>/loadout/mirrorGHM.py explain <repo>                   plain words: what runs, when, and why
    python <GithubMaster>/loadout/mirrorGHM.py badge <repo> [--out file.svg]    a small SVG: pieces and doctor faults
    python <GithubMaster>/loadout/mirrorGHM.py card <preset>                    a preset as a one-page markdown card
    python <GithubMaster>/loadout/mirrorGHM.py name <thing> <variant> [--kind kits --group <g>]   checks a new piece's name
    python <GithubMaster>/loadout/mirrorGHM.py catalog [--out file.json]        every piece as JSON, for tools and AIs
    python <GithubMaster>/loadout/mirrorGHM.py --selftest

A hook or gate line is matched to its piece by the script's file name: no two pieces ship a script of the same name.
Only unapply changes a workspace, and only with --yes. It removes the piece's hooks, its copied scripts (unless a hook
still runs one), its gate lines and its `with` line in config/stack.txt. A piece named by a stack stays named there:
add `without <piece>` to config/stack.txt, or the next apply puts it back. hookkit.py is shared and never removed. So is gate.base, the commit gate a check's install brings along: it
runs every other check line too, so unapply takes out the check's own line and leaves the gate in place.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import settings_merge as sm  # noqa: E402

EVENTS = {"SessionStart": "when a session begins", "UserPromptSubmit": "when you send a message",
          "PreToolUse": "just before Claude uses a tool", "PostToolUse": "just after Claude uses a tool",
          "Stop": "when Claude finishes a turn", "PreCompact": "before the chat is shortened",
          "SubagentStart": "when a helper starts", "SessionEnd": "when a session ends", "gate": "before a session ends or a commit"}
SCRIPT = re.compile(r"([\w.+-]+\.py)\b")
BORN = re.compile(r"(^|[._-])v?\d+$|_v\d|^new$|new$|^old$|copy$")


_INDEX: dict = {}      # the walk, once a run: no command here adds or removes a piece


def index() -> dict:
    """Every piece: folder name -> folder. The walk of loadout/ is made once a run (23 times in the selftest, 2026-12-13)."""
    if not _INDEX:
        _INDEX.update({f.parent.name: f.parent for f in sorted(HERE.rglob("install.py")) if "__pycache__" not in f.parts})
    return dict(_INDEX)


def shipped(folder: Path) -> list:
    """The scripts a piece's install copies: the .py files beside install.py."""
    return sorted(f.name for f in Path(folder).glob("*.py") if f.name != "install.py")


def first(path: Path) -> str:
    """First docstring line of a python file, or ''."""
    try:
        text = ast.get_docstring(ast.parse(Path(path).read_text(encoding="utf-8-sig", errors="replace"))) or ""
    except (SyntaxError, OSError):
        return ""
    return text.splitlines()[0] if text else ""


def owners() -> tuple:
    """(script: the piece that ships it, script: the piece whose start hook runs it where GithubMaster keeps it). The second
    kind copies nothing (doctor.base wires loadout/doctorGHM.py), so by shipped() alone those hooks were nobody's."""
    started = {}
    for name, folder in index().items():
        for s in re.findall(r'start_hook\([^\n]*?G / "([\w.]+\.py)"', (folder / "install.py").read_text(encoding="utf-8-sig", errors="replace")):
            started.setdefault(s, name)
    return {s: n for n, f in index().items() for s in shipped(f)}, started


def whose_hook(cmd: str, owned: tuple) -> str | None:
    """The piece a hook command belongs to, or None. `owned`: owners()."""
    shipped_by, started = owned
    if cmd.split()[:2] == ["rtk", "hook"]:           # the one hook of a piece that runs a program and no script
        return shipped_by.get("rtk_guard.py")
    for s in SCRIPT.findall(cmd):
        if s in shipped_by and (sm.runs({"command": cmd}, s) or f"$CLAUDE_PROJECT_DIR/.claude/bin/{s}" in cmd):
            return shipped_by[s]
        if s in started and re.search(r"loadout/" + re.escape(s), cmd):
            return started[s]
    return None


def reads(repo: Path) -> list:
    """What a workspace runs: (event, matcher, command, piece or None), hooks in file order then gate lines."""
    owned, rows = owners(), []
    owner = owned[0]
    sys.path[:0] = [p for p in [str(HERE / "kits")] if p not in sys.path]
    import hookkit
    # settings.json, and what its switchboard and startpack lines run: read alone it showed those two lines and no
    # piece behind them (2026-12-18). settings.local.json stays out, as before
    for hook in hookkit.hooks_in_force(repo):
        if hook["source"] != "settings.local.json":
            cmd = hook["command"]
            rows.append((hook["event"], hook["matcher"], cmd, whose_hook(cmd, owned)))
    checks = Path(repo) / sm.CHECKS
    for line in checks.read_text(encoding="utf-8").splitlines() if checks.is_file() else []:
        if line.strip() and not line.startswith("#"):
            rows.append(("gate", "", line.strip(), next((owner[s] for s in SCRIPT.findall(line) if s in owner), None)))
    return rows


def lines(repo: Path) -> list:
    """The `--with <piece>` lines that would record a workspace's pieces."""
    return sorted({"--with " + r[3] for r in reads(repo) if r[3]})


def unapply(repo: Path, name: str, yes: bool) -> int:
    repo, folder = Path(repo).resolve(), sm.find_piece(name)
    name, scripts, did = folder.name, shipped(folder), []
    record, checks = repo / "config" / "stack.txt", repo / sm.CHECKS
    rows = reads(repo)
    for s in scripts:
        n = sum(1 for r in rows if r[0] != "gate" and sm.runs({"command": r[2]}, s))
        did.append(f"hooks      remove {n} hook(s) that run {s}" if n else f"hooks      none run {s}")
    gate = [r[2] for r in rows if r[0] == "gate" and any(s in r[2] for s in scripts)]
    did += [f"gate       remove line: {g}" for g in gate]
    stack = [l for l in (record.read_text(encoding="utf-8").splitlines() if record.is_file() else [])
             if l.startswith("with ") and l.split()[1:2] and l.split()[1].replace("\\", "/").split("/")[-1] == name]
    did += [f"stack      remove line: {l}" for l in stack]
    did += [f"files      delete .claude/hooks/{s} unless a hook still runs it" for s in scripts]
    print(("unapply " if yes else "PLAN (nothing changed; add --yes) unapply ") + f"{name}\n  " + "\n  ".join(did))
    if not yes:
        return 0
    for s in scripts:
        sm.unhook(repo, s, script=True)          # the hooks that run the piece's script, not every line that holds its name: a person's
                                                 # `python tools/<name>` and `python my_<name>` went too (the lace's attack round 16)
    if gate:
        keep = [l for l in checks.read_text(encoding="utf-8").splitlines() if l.strip() not in gate]
        checks.write_text("\n".join(keep) + "\n", encoding="utf-8", newline="\n")
    if stack:
        keep = [l for l in record.read_text(encoding="utf-8").splitlines() if l not in stack]
        record.write_text("\n".join(keep) + "\n", encoding="utf-8", newline="\n")
    live = [r[2] for r in reads(repo) if r[0] != "gate"]
    for s in scripts:
        if not any(sm.runs({"command": cmd}, s) for cmd in live):
            (repo / ".claude" / "hooks" / s).unlink(missing_ok=True)
    print("done.")
    return 0


def adopt(repo: Path) -> int:
    rows = reads(repo)
    by = {}
    for event, matcher, cmd, piece in rows:
        by.setdefault(piece, []).append(f"{event}{'/' + matcher if matcher else ''}")
    for piece, where in sorted(by.items(), key=lambda kv: (kv[0] is None, kv[0] or "")):
        print(f"{piece or 'UNKNOWN':28} {', '.join(sorted(set(where)))}")
    for event, matcher, cmd, piece in rows:
        if not piece:
            print(f"unknown hook: {event}: {cmd[:100]}")
    print("# config/stack.txt would hold:\n" + "\n".join(lines(repo)))
    return 0


def diff(one: Path, two: Path) -> int:
    a, b = {r[3] for r in reads(one) if r[3]}, {r[3] for r in reads(two) if r[3]}
    print("only in A: " + (", ".join(sorted(a - b)) or "-") + "\nonly in B: " + (", ".join(sorted(b - a)) or "-")
          + "\nin both:   " + (", ".join(sorted(a & b)) or "-"))
    old = [f.name for f in sorted((Path(one) / ".claude" / "hooks").glob("*.py")) if (Path(two) / ".claude" / "hooks" / f.name).is_file()
           and f.read_bytes() != (Path(two) / ".claude" / "hooks" / f.name).read_bytes()] if (Path(one) / ".claude" / "hooks").is_dir() else []
    print("scripts that differ (one is older): " + (", ".join(old) or "-"))
    return 1 if (a ^ b) or old else 0


def explain(repo: Path) -> int:
    rows = reads(repo)
    for event in [e for e in EVENTS if any(r[0] == e for r in rows)] + sorted({r[0] for r in rows} - set(EVENTS)):
        print(f"{event}: {EVENTS.get(event, 'at its own time')}.")
        for _, matcher, cmd, piece in (r for r in rows if r[0] == event):
            names = SCRIPT.findall(cmd)
            where = [Path(repo) / ".claude" / "hooks"] + ([index()[piece]] if piece else [])
            said = next((first(d / s) for s in names for d in where if (d / s).is_file() and first(d / s)), "")
            print(f"  {piece or 'unknown'}{' on ' + matcher if matcher else ''}: {said or 'runs ' + cmd[:70]}")
    return 0


def badge(repo: Path, out: str | None) -> int:
    import doctorGHM

    repo, left = Path(repo).resolve(), f"pieces | {len({r[3] for r in reads(repo) if r[3]})}"
    bad = len(doctorGHM.faults(repo))
    right, color = f"faults {bad}", "#4c1" if not bad else "#fe7d37"
    a, b = 7 * len(left) + 10, 7 * len(right) + 10
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{a + b}" height="20" role="img" aria-label="{left} · {right}">'
           f'<rect width="{a}" height="20" fill="#555"/><rect x="{a}" width="{b}" height="20" fill="{color}"/>'
           f'<g fill="#fff" font-family="Verdana,sans-serif" font-size="11" text-anchor="middle">'
           f'<text x="{a / 2}" y="14">{left}</text><text x="{a + b / 2}" y="14">{right}</text></g></svg>\n')
    path = Path(out) if out else repo / ".claude" / "ghm-badge.svg"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(svg, encoding="utf-8", newline="\n")
    print(f"![GHM]({path.name if out else '.claude/ghm-badge.svg'})")
    return 0


def card(preset: str) -> int:
    hits = sorted((HERE / "presets").rglob(f"{preset}.json"))
    if not hits:
        raise SystemExit(f"REFUSED: no preset {preset}.json under loadout/presets/")
    data, folders = json.loads(hits[0].read_text(encoding="utf-8")), index()
    print(f"# {data.get('name', preset)}\n\n{data.get('for', '')}\n\n## Pieces")
    for piece in data.get("pieces", []):
        folder = folders.get(piece.split("/")[-1]) or folders.get(piece.split("+")[0])
        main = next((f for f in shipped(folder)), "") if folder else ""
        print(f"- {piece}: {first(folder / main) if main else (first(folder / 'install.py') if folder else 'not found')}")
    print("\n## Limits")
    print("\n".join(f"- {k} = {v}" for k, v in data.get("env", {}).items()) or "- none")
    print("\n## Steps")
    print("\n".join(f"{i}. {step if isinstance(step, str) else json.dumps(step)}" for i, step in enumerate(data.get("workflow", []), 1)) or "- none")
    return 0


def name(thing: str, variant: str, kind: str, group: str) -> int:
    full, bad = f"{thing}.{variant}", []
    if not re.fullmatch(r"[a-z][a-z0-9]*", thing) or not re.fullmatch(r"[a-z][a-z0-9+]*", variant):
        bad.append("lowercase letters and digits only (+ allowed in a variant)")
    if BORN.search(thing) or BORN.search(variant):
        bad.append("no version suffix or 'new'/'old'/'copy': name what it is")
    try:
        bad.append(f"already a piece: {sm.find_piece(full).relative_to(HERE).as_posix()}")
    except LookupError as error:
        if "no piece" not in str(error):
            bad.append(str(error))
    if kind == "kits" and not group:
        bad.append("a kit needs --group <g>")
    near = sorted(n for n in index() if {thing, variant} & set(re.split(r"[.+_-]", n)) and n != full)
    print(("REFUSED: " if bad else "ok: ") + "; ".join(bad) if bad else f"ok: {full}")
    print("shares words with: " + (", ".join(near) or "-"))
    print("create: loadout/" + "/".join(([kind, group or "<group>"] if kind == "kits" else [kind]) + [thing, full]))
    return 1 if bad else 0


def catalog(out: str | None) -> int:
    rows = []
    for piece, folder in sorted(index().items()):
        parts = folder.relative_to(HERE).parts
        source = (folder / "install.py").read_text(encoding="utf-8-sig", errors="replace")
        hooks = [{"event": e, "matcher": m} for e in EVENTS if e != "gate" for m in re.findall(rf'"{e}"\s*:\s*"([^"]*)"', source)]
        for e in EVENTS:
            for tail in re.findall(rf'"{e}"\s*:\s*\[(.{{0,500}})', source, re.S):
                hooks += [{"event": e, "matcher": m} for m in re.findall(r'"matcher"\s*:\s*"([^"]*)"', tail)[:3]] or [{"event": e, "matcher": ""}]
        rows.append({"piece": piece, "path": folder.relative_to(HERE.parent).as_posix(), "kind": parts[0],
                     "group": parts[1] if parts[0] == "kits" and len(parts) > 3 else "", "thing": piece.split(".")[0],
                     "variant": piece.partition(".")[2], "hooks": hooks, "scripts": shipped(folder), "does": first(folder / "install.py")})
    text = json.dumps(rows, indent=1, ensure_ascii=False) + "\n"
    if out:
        Path(out).write_text(text, encoding="utf-8", newline="\n")
        print(f"{len(rows)} pieces -> {out}")
    else:
        sys.stdout.write(text)
    return 0


def selftest() -> int:
    bad, root = [], Path(tempfile.mkdtemp())
    one, two = root / "one", root / "two"
    for r in (one, two):
        subprocess.run(["git", "init", "-q", str(r)], check=True)
    for r, kinds in ((one, ("kits/watch/watch/watch.since", "checks/conflict/conflict.markers")), (two, ("kits/watch/watch/watch.since",))):
        for k in kinds:
            subprocess.run([sys.executable, "-B", str(HERE / k / "install.py"), str(r)], check=True, capture_output=True)
    (two / "config").mkdir(exist_ok=True)
    (two / "config" / "stack.txt").write_text("handoff\nwith watch.since\n", encoding="utf-8")
    (two / ".claude" / "hooks" / "watch_since.py").write_text("# older\n", encoding="utf-8")
    import contextlib
    import io

    def said(fn, *a) -> str:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            fn(*a)
        return buf.getvalue()

    if lines(one) != ["--with conflict.markers", "--with gate.base", "--with watch.since"]:
        bad.append(f"adopt lines {lines(one)}")
    hand = root / "hand"
    (hand / ".claude").mkdir(parents=True)
    (hand / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "python x.py"}]}]}}), encoding="utf-8")
    if "unknown hook: Stop" not in said(adopt, hand):
        bad.append("adopt must name an unknown hook")
    owned = owners()
    for cmd, piece in (('python -B "$CLAUDE_PROJECT_DIR/loadout/doctorGHM.py" --start "$CLAUDE_PROJECT_DIR"', "doctor.base"), ("rtk hook claude", "rtk.base"),
                       ('python -S -B "$CLAUDE_PROJECT_DIR/.claude/bin/ship.py" --stop', "breath.ship"), ("python tools/doctorGHM.py", None), ("python tools/ship.py", None)):
        if whose_hook(cmd, owned) != piece:
            bad.append(f"whose_hook {cmd}: {whose_hook(cmd, owned)}, not {piece}")
    out = said(diff, one, two)
    if "only in A: conflict.markers" not in out or "watch_since.py" not in out:
        bad.append("diff: " + out)
    if "SessionStart: when a session begins" not in said(explain, one):
        bad.append("explain")
    said(badge, one, None)
    svg = (one / ".claude" / "ghm-badge.svg").read_text(encoding="utf-8")
    if "pieces | 3" not in svg or "faults" not in svg:
        bad.append("badge")
    plan = said(unapply, two, "watch.since", False)
    if "PLAN" not in plan or not (two / ".claude" / "hooks" / "watch_since.py").is_file() or "SessionStart" not in (two / ".claude" / "settings.json").read_text(encoding="utf-8"):
        bad.append("unapply without --yes must change nothing")
    theirs = [{"type": "command", "command": c} for c in ("python tools/watch_since.py", "python my_watch_since.py")]      # a person's own, of that name
    held = json.loads((two / ".claude" / "settings.json").read_text(encoding="utf-8"))
    held["hooks"].setdefault("Stop", []).append({"hooks": theirs})
    (two / ".claude" / "settings.json").write_text(json.dumps(held), encoding="utf-8")
    said(unapply, two, "watch.since", True)
    said(unapply, one, "conflict.markers", True)
    if json.loads((two / ".claude" / "settings.json").read_text(encoding="utf-8")).get("hooks", {}).get("Stop") != [{"hooks": theirs}]:
        bad.append("unapply --yes removed a person's hook that has the piece's script name in another folder, or in a longer name")
    if (two / ".claude" / "hooks" / "watch_since.py").exists() or lines(two) or "with watch" in (two / "config" / "stack.txt").read_text(encoding="utf-8"):
        bad.append("unapply --yes left the piece")
    if (one / ".claude" / "hooks" / "conflict_markers.py").exists() or "conflict_markers" in (one / sm.CHECKS).read_text(encoding="utf-8"):
        bad.append("unapply --yes left the gate line")
    if lines(one) != ["--with gate.base", "--with watch.since"] or not (one / ".claude" / "hooks" / "hookkit.py").is_file():
        bad.append("unapply took too much")
    presets = [p for p in (HERE / "presets").rglob("*.json")]
    if presets and "## Pieces" not in said(card, presets[0].stem):
        bad.append("card")
    if sorted(0 if "ok:" in said(name, *a) else 1 for a in (("watch", "since", "kits", "w"), ("fresh", "v2", "kits", "g"), ("zebra", "plain", "kits", "g"))) != [0, 1, 1]:
        bad.append("name verdicts")
    cat = json.loads(said(catalog, None))
    mine = next((c for c in cat if c["piece"] == "watch.since"), {})
    if mine.get("scripts") != ["watch_since.py"] or {"event": "Stop", "matcher": ""} not in mine.get("hooks", []):
        bad.append(f"catalog {mine}")
    print("MIRROR OK" if not bad else "\n".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for cmd, args in (("unapply", ["repo", "piece"]), ("adopt", ["repo"]), ("diff", ["one", "two"]), ("explain", ["repo"]),
                      ("badge", ["repo"]), ("card", ["preset"]), ("name", ["thing", "variant"]), ("catalog", [])):
        p = sub.add_parser(cmd)
        for a in args:
            p.add_argument(a)
    sub.choices["unapply"].add_argument("--yes", action="store_true")
    sub.choices["name"].add_argument("--kind", default="kits")
    sub.choices["name"].add_argument("--group", default="")
    for c in ("badge", "catalog"):
        sub.choices[c].add_argument("--out")
    a = ap.parse_args()
    sys.exit({"unapply": lambda: unapply(a.repo, a.piece, a.yes), "adopt": lambda: adopt(a.repo), "diff": lambda: diff(a.one, a.two),
              "explain": lambda: explain(a.repo), "badge": lambda: badge(a.repo, a.out), "card": lambda: card(a.preset),
              "name": lambda: name(a.thing, a.variant, a.kind, a.group), "catalog": lambda: catalog(a.out)}[a.cmd]())
