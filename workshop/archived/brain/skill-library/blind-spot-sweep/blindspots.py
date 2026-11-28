"""blindspots - a fixed "what did I miss?" sweep with receipts (backs the blind-spot-sweep skill, candidate #59).

Five sections, each a list of findings with file:line receipts:
  1 ASKS      ledger lines still marked NOT DONE / OPEN / PARTIAL / pending / TODO (--ledger, repeatable)
  2 LOOSE     TODO / FIXME / queued / parked / UNVERIFIED / not yet / untested / NEEDS_MAX lines in the session's files
              (--files, files or folders; --since YYYY-MM-DD keeps only files modified on/after that day)
  3 UNRUN     command families listed in a commands file (--commands, e.g. COMMANDS.md: `python -m pkg.mod sub`,
              `python tools/x.py`) that no Bash/PowerShell call in the session transcript ever ran (--transcript)
  4 UNTOUCHED data sources (--sources: a sources.toml `id = "..."` list, or one name per line) never mentioned in
              the transcript or the session files
  5 UNKNOWNS  30 numbered unknowns: one per finding above (with its cheapest probe), padded with blank rows
              you must fill by hand - the sweep is not done until all 30 have a probe or a "no probe: why"

    python blindspots.py --ledger L.md --files DIR --since 2026-10-16 --commands COMMANDS.md --transcript T.jsonl
                         --sources sources.toml [--json] [--unknowns 30]
    python blindspots.py --selftest
Exit 0 nothing found, 1 findings listed, 2 bad args. Reads only. Stdlib only.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
import tempfile
from pathlib import Path

OPEN_ASK = re.compile(r"\b(NOT DONE|OPEN\b|PARTIAL|pending|TODO|NOT STARTED|UNVERIFIED)", re.I)
DONE_WORD = re.compile(r"\bDONE\b(?! *except)")
LOOSE = re.compile(r"\b(TODO|FIXME|XXX|queued|parked|UNVERIFIED|not yet|untested|NEEDS[_ ]MAX|unbuilt|stub)\b", re.I)
CMD = re.compile(r"python3? +(-m +[A-Za-z_][\w.]*(?: +[a-z][a-z-]+)?|[\w./\\-]+\.py(?: +[a-z][a-z-]+)?)")
TEXT_EXT = {".md", ".txt", ".py", ".json", ".toml", ".ps1", ".bat", ".yaml", ".yml"}


def _lines(p: Path):
    try:
        return p.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def _walk(paths: list, since: dt.date | None) -> list:
    out = []
    for s in paths:
        p = Path(s)
        cands = [p] if p.is_file() else [q for q in p.rglob("*") if q.is_file() and q.suffix.lower() in TEXT_EXT
                                         and not any(part in {".git", "__pycache__", "node_modules"} for part in q.parts)]
        for q in cands:
            if since and dt.date.fromtimestamp(q.stat().st_mtime) < since:
                continue
            out.append(q)
    return sorted(set(out))


def open_asks(ledgers: list) -> list:
    out = []
    for led in ledgers:
        for i, line in enumerate(_lines(Path(led)), 1):
            if OPEN_ASK.search(line) and not DONE_WORD.search(line.replace("NOT DONE", "")):
                out.append((f"{led}:{i}", line.strip()[:200]))
    return out


def loose_ends(files: list) -> list:
    out = []
    for q in files:
        for i, line in enumerate(_lines(q), 1):
            if LOOSE.search(line):
                out.append((f"{q}:{i}", line.strip()[:200]))
    return out


def _norm_cmd(c: str) -> str:
    c = re.sub(r"\s+", " ", c.replace("\\", "/")).strip()
    c = re.sub(r"^-m ", "", c)
    return c


def command_families(commands_file: str) -> list:
    fams = []
    for line in _lines(Path(commands_file)):
        for m in CMD.finditer(line):
            f = _norm_cmd(m.group(1))
            if f not in fams:
                fams.append(f)
    return fams


def transcript_commands(transcript: str) -> list:
    """Every command string a Bash/PowerShell tool call ran in a Claude Code transcript (.jsonl)."""
    out = []

    def walk(o):
        if isinstance(o, dict):
            if o.get("type") == "tool_use" and isinstance(o.get("input"), dict) and "command" in o["input"]:
                out.append(str(o["input"]["command"]))
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    for line in _lines(Path(transcript)):
        try:
            walk(json.loads(line))
        except ValueError:
            continue
    return out


def unrun(fams: list, ran: list) -> list:
    blob = _norm_cmd(" \n ".join(ran))
    out = []
    for f in fams:
        mod = f.split(" ")[0]
        tail = " ".join(f.split(" ")[1:])
        base = Path(mod).name if mod.endswith(".py") else mod
        hit = re.search(re.escape(base) + (r"\S*\s+" + re.escape(tail) if tail else ""), blob)
        if not hit:
            out.append(f)
    return out


def source_names(src: str) -> list:
    text = "\n".join(_lines(Path(src)))
    ids = re.findall(r'^\s*id\s*=\s*"([^"]+)"', text, re.M)
    if ids:
        return ids
    return [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("#")]


def untouched(names: list, haystacks: list) -> list:
    blob = "\n".join(haystacks).lower()
    return [n for n in names if n.lower() not in blob]


def sweep(ledgers=(), files=(), since=None, commands=None, transcript=None, sources=None, n_unknowns=30) -> dict:
    fl = _walk(list(files), since)
    ran = transcript_commands(transcript) if transcript else []
    r = {"asks": open_asks(list(ledgers)), "loose": loose_ends(fl), "unrun": [], "untouched": []}
    if commands and transcript:
        r["unrun"] = unrun(command_families(commands), ran)
    if sources:
        hay = ran + ["\n".join(_lines(q)) for q in fl]
        if transcript:
            hay.append("\n".join(_lines(Path(transcript))))
        r["untouched"] = untouched(source_names(sources), hay)
    unk = [f"does `{c}` still work, and would it have helped? probe: run it with --help, then once for real"
           for c in r["unrun"]]
    unk += [f"why was source {s} never used this session? probe: read its terms row and the data rules (D71, D74(c)) - never fetch a disabled source" for s in r["untouched"]]
    unk += [f"is this still open: {t[:90]}? probe: open {where} and check the evidence" for where, t in r["asks"]]
    unk = unk[:n_unknowns]
    r["unknowns"] = unk + ["(fill by hand: an unknown you cannot see in the files, and its cheapest probe)"] * (n_unknowns - len(unk))
    r["findings"] = sum(len(r[k]) for k in ("asks", "loose", "unrun", "untouched"))
    return r


def _print(r: dict) -> None:
    names = {"asks": "1 ASKS still open", "loose": "2 LOOSE ends in session files", "unrun": "3 UNRUN command families",
             "untouched": "4 UNTOUCHED sources"}
    for k, title in names.items():
        print(f"== {title}: {len(r[k])}")
        for item in r[k]:
            print(f"  {item[0]}  {item[1]}" if isinstance(item, tuple) else f"  {item}")
    print(f"== 5 UNKNOWNS ({len(r['unknowns'])})")
    for i, u in enumerate(r["unknowns"], 1):
        print(f"  U{i:02d} {u}")
    print(f"{r['findings']} finding(s)")


def _selftest() -> bool:
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        led = t / "SESSION_LEDGER.md"
        led.write_text("## 8. P17 keep going - DONE\n- task 9 survivorship census: NOT DONE\n- task 10: DONE (7015e9c)\n"
                       "- W3 tests: OPEN (needs E77)\n- C10 failure modes: DONE, the open question answered\n",
                       encoding="utf-8")
        work = t / "work"
        work.mkdir()
        (work / "a.py").write_text("x = 1  # TODO: wire into nightly\ny = 2\n", encoding="utf-8")
        (work / "plan.md").write_text("live streams: parked until Alpaca terms\nfine line\n", encoding="utf-8")
        cmds = t / "COMMANDS.md"
        cmds.write_text("`python -m tv_core.writer status`\n`python -m screener report`\n`python tools/doctor.py`\n",
                        encoding="utf-8")
        tr = t / "t.jsonl"
        call = {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash",
                                                              "input": {"command": "cd C:/A && python -m tv_core.writer status"}}]}}
        tr.write_text(json.dumps(call) + "\nnot json\n", encoding="utf-8")
        src = t / "sources.toml"
        src.write_text('[[source]]\nid = "alpaca"\n[[source]]\nid = "fred"\n', encoding="utf-8")
        (work / "notes.md").write_text("pulled alpaca bars today\n", encoding="utf-8")
        r = sweep([str(led)], [str(work)], None, str(cmds), str(tr), str(src), 30)
        ok["asks: NOT DONE and OPEN lines found, DONE lines skipped"] = [x[1] for x in r["asks"]] == [
            "- task 9 survivorship census: NOT DONE", "- W3 tests: OPEN (needs E77)"]
        ok["loose: TODO and parked lines found with file:line"] = sorted(x[0].rsplit(":", 1)[1] for x in r["loose"]) == ["1", "1"] \
            and len(r["loose"]) == 2
        ok["unrun: the command run in the transcript is not listed, the others are"] = r["unrun"] == ["screener report",
                                                                                                    "tools/doctor.py"]
        ok["untouched: fred never mentioned, alpaca mentioned"] = r["untouched"] == ["fred"]
        ok["unknowns: exactly 30 rows, findings first"] = len(r["unknowns"]) == 30 and "screener report" in r["unknowns"][0]
        old = t / "old"
        old.mkdir()
        f = old / "o.md"
        f.write_text("TODO old\n", encoding="utf-8")
        import os
        os.utime(f, (0, 86400 * 400))
        r2 = sweep([], [str(old)], dt.date(2026, 10, 16))
        ok["--since drops files last modified before the day"] = r2["loose"] == []
        clean = sweep([], [], None)
        ok["nothing given -> zero findings"] = clean["findings"] == 0
        ok["main exit codes: findings 1, bad arg 2"] = main(["--ledger", str(led)]) == 1 and main(["--bogus"]) == 2
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    a = {"ledger": [], "files": [], "since": None, "commands": None, "transcript": None, "sources": None,
         "unknowns": 30, "json": False}
    it = iter(argv)
    for x in it:
        if x in ("--ledger", "--files"):
            a[x[2:]].append(next(it, ""))
        elif x in ("--commands", "--transcript", "--sources", "--since", "--unknowns"):
            a[x[2:]] = next(it, "")
        elif x == "--json":
            a["json"] = True
        else:
            print(f"unknown argument {x}", file=sys.stderr)
            return 2
    since = dt.date.fromisoformat(a["since"]) if a["since"] else None
    r = sweep(a["ledger"], a["files"], since, a["commands"], a["transcript"], a["sources"], int(a["unknowns"]))
    if a["json"]:
        print(json.dumps(r, indent=1))
    else:
        _print(r)
    return 1 if r["findings"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
