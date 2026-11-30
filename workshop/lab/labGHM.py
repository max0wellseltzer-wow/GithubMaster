"""lab - test anything. A trial file says what to test, what to do to it and what must come out; the lab does
each line on a throwaway copy of the subject and writes a generated report next to the trial file.

    python <GithubMaster>/workshop/lab/labGHM.py <trials.txt>...     # run each file; writes <trials>.md beside it
    python <GithubMaster>/workshop/lab/labGHM.py --list              # the subjects, probes and judges installed

A trial line is four fields split by `|`:

    subject | probe | want | note

    subject   kind:spec        what is tested, e.g. `repo:.`, `repo:https://github.com/o/r@v1.2`, `claude:lean`
    probe     kind: text       what is done to it, e.g. `run: pytest -q`, `claude: Bash git push`
    want      judge arg; ...   what must hold, all of them, e.g. `exit 0; has passed; under ms 60000; changed none`
    note      free text        why the line exists (an incident, a claim, a promise)

Lines with the same subject share one copy, in file order, so a line can build on the one before it. Lines
starting with `#` and blank lines are skipped. A `|` inside a field is written `\\|`, a `;` inside a want `\\;`.

Plug-ins: one file per kind, found by name. Adding a kind of subject, probe or judge is one new file:
    subjects/<kind>.py   make(spec: str, into: Path) -> Path          a throwaway copy to test
    probes/<kind>.py     run(subject: Path, text: str) -> dict        what was seen (keys are the probe's own)
    judges/<kind>.py     judge(seen: dict, arg: str) -> (bool, str)   whether it holds, and the value it saw
"""
from __future__ import annotations

import argparse
import importlib.util
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
KINDS = ("subjects", "probes", "judges")


def plugin(kind: str, name: str):
    """The plug-in module `name` from the folder `kind`, or a clear error naming the ones that exist."""
    path = HERE / kind / f"{name}.py"
    if not re.fullmatch(r"[a-z][a-z0-9_]*", name) or not path.is_file():
        have = ", ".join(sorted(p.stem for p in (HERE / kind).glob("*.py") if not p.stem.startswith("_")))
        raise LookupError(f"no {kind[:-1]} called {name!r}; there are: {have}")
    spec = importlib.util.spec_from_file_location(f"lab_{kind}_{name}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fields(line: str) -> list[str]:
    """Split on `|` but not on `\\|`."""
    return [part.replace("\\|", "|").strip() for part in re.split(r"(?<!\\)\|", line, maxsplit=3)]


def parse(text: str) -> list[dict]:
    """Every trial line of a trial file, numbered as in the file."""
    lines = []
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = fields(line)
        if len(parts) < 3:
            raise ValueError(f"line {number}: needs `subject | probe | want | note`, got: {line}")
        subject, probe, want = parts[:3]
        kind, _, spec = subject.partition(":")
        pkind, _, ptext = probe.partition(":")
        lines.append({"line": number, "subject": subject, "skind": kind.strip(), "spec": spec.strip(),
                      "probe": probe, "pkind": pkind.strip(), "ptext": ptext.strip(),
                      "wants": [w.replace("\\;", ";").strip() for w in re.split(r"(?<!\\);", want) if w.strip()],
                      "note": parts[3] if len(parts) > 3 else ""})
    return lines


def trial(path: Path) -> tuple[list[dict], str]:
    """Run one trial file. Returns its rows and the report's markdown."""
    rows, copies = [], {}
    base = Path(tempfile.mkdtemp(prefix="lab-"))
    try:
        for t in parse(path.read_text(encoding="utf-8")):
            row = {**t, "results": [], "error": ""}
            try:
                if t["subject"] not in copies:
                    copies[t["subject"]] = plugin("subjects", t["skind"]).make(t["spec"], base / f"s{len(copies)}")
                seen = plugin("probes", t["pkind"]).run(copies[t["subject"]], t["ptext"])
                for want in t["wants"]:
                    jname, _, arg = want.partition(" ")
                    ok, said = plugin("judges", jname).judge(seen, arg.strip())
                    row["results"].append((want, ok, said))
            except Exception as exc:                     # a broken line is a failed line, never a stopped run
                row["error"] = f"{type(exc).__name__}: {exc}"
            row["ok"] = not row["error"] and all(ok for _, ok, _ in row["results"])
            rows.append(row)
    finally:
        shutil.rmtree(base, ignore_errors=True)
    return rows, report(path, rows)


def cell(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")[:160]


def report(path: Path, rows: list[dict]) -> str:
    held = sum(r["ok"] for r in rows)
    page = [f"# Lab: {path.stem}", "",
            f"Generated by `workshop/lab/labGHM.py` from `{path.name}`. Never edited by hand: run it again instead.",
            "", f"**{held} of {len(rows)} held.**", "",
            "| | subject | probe | want | saw | note |", "|---|---|---|---|---|---|"]
    for r in rows:
        mark = "✓ held" if r["ok"] else "✗ **open**"
        saw = ("error: " + r["error"]) if r["error"] else \
            "; ".join(("" if ok else "✗ ") + said for _, ok, said in r["results"])
        page.append(f"| {mark} | `{cell(r['subject'])}` | `{cell(r['probe'])}` | {cell('; '.join(r['wants']))} "
                    f"| {cell(saw)} | {cell(r['note'])} |")
    return "\n".join(page) + "\n"


def listing() -> str:
    out = []
    for kind in KINDS:
        for p in sorted((HERE / kind).glob("*.py")):
            if not p.stem.startswith("_"):
                doc = (plugin(kind, p.stem).__doc__ or "").strip().splitlines()
                out.append(f"{kind[:-1]:8} {p.stem:9} {doc[0] if doc else ''}")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("trials", nargs="*", type=Path, help="trial files; each writes <name>.md beside it")
    ap.add_argument("--list", action="store_true", help="the subjects, probes and judges installed")
    ap.add_argument("--print", action="store_true", help="print the report instead of writing it")
    args = ap.parse_args(argv)
    if args.list or not args.trials:
        print(listing())
        return 0
    failed = 0
    for path in args.trials:
        rows, page = trial(path)
        if args.print:
            print(page)
        else:
            path.with_suffix(".md").write_text(page, encoding="utf-8")
        held = sum(r["ok"] for r in rows)
        failed += len(rows) - held
        print(f"{path}: {held} of {len(rows)} held")
        for r in rows:
            if not r["ok"]:
                why = r["error"] or "; ".join(f"{w} (saw {s})" for w, ok, s in r["results"] if not ok)
                print(f"  open, line {r['line']}: {r['probe']} -> {why}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
