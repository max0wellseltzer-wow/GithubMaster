"""lab - test anything. A trial file says what to test, what to do to it and what must come out; the lab does
each line on a throwaway copy of the subject and writes a generated report next to the trial file.

    python <GithubMaster>/workshop/lab/labGHM.py <trials.txt>...     # run each file; writes <trials>.md beside it
    python <GithubMaster>/workshop/lab/labGHM.py --list              # the subjects, probes and judges installed

A trial line is four fields split by `|`:

    subject | probe | want | note

    subject   kind:spec        what is tested, e.g. `repo:.`, `repo:https://github.com/o/r@v1.2`, `claude:lean`
    probe     kind: text       what is done to it, e.g. `run: pytest -q`, `claude: Bash git push`
    want      judge arg; ...   what must hold, all of them, e.g. `exit 0; has passed; under ms 60000; changed none`;
                               `times 20` runs the probe 20 times and every want must hold on every run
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


LOADED: dict = {}


def plugin(kind: str, name: str):
    """The plug-in module `name` from the folder `kind`, or a clear error naming the ones that exist.
    Loaded once per run: a trial of a thousand lines imports each plug-in once."""
    if (kind, name) in LOADED:
        return LOADED[kind, name]
    path = HERE / kind / f"{name}.py"
    if not re.fullmatch(r"[a-z][a-z0-9_]*", name) or not path.is_file():
        have = ", ".join(sorted(p.stem for p in (HERE / kind).glob("*.py") if not p.stem.startswith("_")))
        raise LookupError(f"no {kind[:-1]} called {name!r}; there are: {have}")
    spec = importlib.util.spec_from_file_location(f"lab_{kind}_{name}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    LOADED[kind, name] = module
    return module


def fields(line: str) -> list[str]:
    """Split on `|` but not on `\\|`."""
    return [part.replace("\\|", "|").strip() for part in re.split(r"(?<!\\)\|", line, maxsplit=3)]


WORDS = {"refused", "asked", "allowed", "held", "told", "kept"}       # what an incidents.txt line may want


def from_incidents(text: str) -> str | None:
    """workshop/bench/incidents.txt read as a trial file, so the lab runs the bench's real mistakes without a second
    copy of them: `want | where | tool | typed | what happened` becomes
    `bench:project alone` (or `repo:<where>`) | `claude: <tool> <typed>` | `is <want>` | what happened.
    None when the text is not in that shape (every line five fields, the first a word above)."""
    lines, out = [line for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")], []
    for line in lines:
        parts = [part.strip() for part in line.split("|", 4)]
        if len(parts) != 5 or parts[0] not in WORDS:
            return None
        want, where, tool, typed, story = parts
        subject = "bench:project alone" if where == "project" else f"repo:{where}"
        out.append(" | ".join([subject, f"claude: {tool} {typed}".replace("|", "\\|"), f"is {want}",
                               story.replace("|", "\\|")]))
    return "\n".join(out) if out else None


def parse(text: str) -> list[dict]:
    """Every trial line of a trial file, numbered as in the file. A line that cannot be read is kept, with
    `error` set, so it is reported as an open line and the lines after it still run."""
    lines = []
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = fields(line)
        if len(parts) < 3:
            lines.append({"line": number, "subject": line, "skind": "", "spec": "", "probe": "", "pkind": "",
                          "ptext": "", "wants": [], "note": "",
                          "error": "not a trial line: needs `subject | probe | want | note`"})
            continue
        subject, probe, want = parts[:3]
        kind, _, spec = subject.partition(":")
        pkind, _, ptext = probe.partition(":")
        lines.append({"line": number, "subject": subject, "skind": kind.strip(), "spec": spec.strip(),
                      "probe": probe, "pkind": pkind.strip(), "ptext": ptext.strip(),
                      "wants": [w.replace("\\;", ";").strip() for w in re.split(r"(?<!\\);", want) if w.strip()],
                      "note": parts[3] if len(parts) > 3 else ""})
    return lines


def repeats(wants: list[str]) -> tuple[int, list[str]]:
    """`times N` among the wants: run the probe N times (a flaky line shows as held k of N). The rest judge."""
    times, rest = 1, []
    for want in wants:
        word, _, arg = want.partition(" ")
        if word == "times":
            times = int(arg)
            if not 1 <= times <= 1000:
                raise ValueError(f"times {arg}: must be 1 to 1000")
        else:
            rest.append(want)
    if not rest:
        raise ValueError("`times` alone judges nothing: add a want such as `exit 0`")
    return times, rest


def trial(path: Path) -> tuple[list[dict], str]:
    """Run one trial file. Returns its rows and the report's markdown."""
    rows, copies = [], {}
    base = Path(tempfile.mkdtemp(prefix="lab-"))
    try:
        text = path.read_text(encoding="utf-8")
        for t in parse(from_incidents(text) or text):
            row = {"error": "", **t, "results": []}
            if not row["error"] and not row["wants"]:
                row["error"] = "no want: a line must say what must hold, or it proves nothing"
            if row["error"]:
                row["ok"] = False
                rows.append(row)
                continue
            try:
                if t["subject"] not in copies:
                    try:
                        copies[t["subject"]] = plugin("subjects", t["skind"]).make(t["spec"], base / f"s{len(copies)}")
                    except Exception as exc:             # made once: the subject's other lines fail fast, same reason
                        copies[t["subject"]] = exc
                if isinstance(copies[t["subject"]], Exception):
                    exc = copies[t["subject"]]
                    raise RuntimeError(f"subject not made: {type(exc).__name__}: {exc}")
                times, wants = repeats(t["wants"])
                probe, judged = plugin("probes", t["pkind"]), [plugin("judges", w.partition(" ")[0]) for w in wants]
                runs = []                                # per run: [(want, ok, said)]
                for _ in range(times):
                    seen = probe.run(copies[t["subject"]], t["ptext"])
                    runs.append([(w, *j.judge(seen, w.partition(" ")[2].strip())) for w, j in zip(wants, judged)])
                for i, want in enumerate(wants):         # a want holds only if it held on every run
                    bad = [run[i] for run in runs if not run[i][1]]
                    row["results"].append(bad[0] if bad else runs[-1][i])
                if times > 1:
                    held = sum(all(ok for _, ok, _ in run) for run in runs)
                    row["results"].append((f"times {times}", held == times, f"held {held} of {times}"))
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


def report_path(path: Path) -> Path:
    """<trials>.md beside a trial file. A file read through from_incidents gets <name>-lab.md: it is not the lab's
    own file, and incidents.md would be INCIDENTS.md on a Windows disk."""
    if from_incidents(path.read_text(encoding="utf-8")):
        return path.with_name(f"{path.stem}-lab.md")
    return path.with_suffix(".md")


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
        if not path.is_file():
            print(f"{path}: no such trial file", file=sys.stderr)
            return 2
        rows, page = trial(path)
        if args.print:
            print(page)
        else:
            report_path(path).write_text(page, encoding="utf-8")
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
