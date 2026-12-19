"""One subtree out, one card back: what a herdr helper is given and what its lead reads when it ends.

    python fractal_helper.py brief <card id> "<task>" [repo] [--name NAME]   -> scratch/briefs/NAME.md, prints the hc line
    python fractal_helper.py fold  <report file> [--budget BYTES]            -> the report, held to one card
    python fractal_helper.py --selftest

The lead never reads the brief or the helper's work. `brief` writes a file holding the task, the card
asked for and its children's cards (the helper's whole map, about 4 to 14 KB), and prints one line to start
a plain `claude` helper through hc, which is the only thing the herdr.verbs guard lets a lead start. The
helper is told to write its full report to scratch/reports/NAME.md and to end with a reply of at most
one card. `fold` gives the lead that report cut to a card: its RESULT / FILES / OPEN lines first, then a
pointer to the whole file. So a lead pays about 300 tokens per helper, whatever the helper read.
Where hc is not installed (a cloud session, Linux) the line starts the same helper with `claude -p`: it runs in
the workspace under the workspace's own hooks, and its reply is the card.
Standard library only; fractal.py is beside this file once installed.
"""
from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(1, str(Path(__file__).resolve().parents[1] / "fractal.base"))    # in GithubMaster itself
import fractal  # noqa: E402

REPLY = """When you are done or stuck, write the full report to `{report}` and end with at most these lines:
RESULT: <one sentence: what is true now>
FILES: <path:line, path:line>  (what you changed or what proves it)
OPEN: <what is not done or not checked; `none` if nothing>
Stay inside the card below and its children. For anything outside it, say so under OPEN; do not go looking.
To go deeper: python .claude/hooks/fractal.py open "<child id>"."""


def brief(repo: Path, cid: str, task: str, name: str, hc: bool | None = None) -> tuple[Path, str]:
    repo = Path(repo).resolve()
    db = fractal.connect(repo)
    if not db:
        raise SystemExit(f"fractal: no {fractal.OUT} in {repo}. Run: python .claude/hooks/fractal.py build")
    top = fractal.card(db, cid)
    if top.startswith("no card"):
        raise SystemExit(top)
    children = [line[2:].split("\t")[0] for line in top.split("\n") if line.startswith("> ") and not line.startswith("> +")]
    parts = [f"# Task for helper `{name}`", task.strip(), "", REPLY.format(report=f"scratch/reports/{name}.md"), "",
             "## Your card", top, "", "## Its children"] + [fractal.card(db, child) + "\n" for child in children]
    path = repo / "scratch" / "briefs" / f"{name}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    (repo / "scratch" / "reports").mkdir(exist_ok=True)
    path.write_text("\n".join(parts), encoding="utf-8")
    ask = f'--model haiku "Read scratch/briefs/{name}.md and do the task in it. Reply as it says."'
    line = (f'hc run --bg --name {name} --cwd "{repo.as_posix()}" claude {ask}'
            if (shutil.which("hc") if hc is None else hc) else f"claude -p --allowedTools Read Grep Glob Bash Write Edit {ask}")
    return path, line


def fold(text: str, budget: int = fractal.CAP, where: str = "") -> str:
    keep = [line.strip() for line in text.splitlines() if re.match(r"\s*(RESULT|FILES|OPEN)\s*:", line)]
    tail = f"(whole report: {where}, {len(text.encode())} bytes)" if where else ""
    if not keep:                                             # a helper that ignored the shape: its last lines, marked
        keep = ["UNSHAPED: the helper did not answer in RESULT/FILES/OPEN; its last lines:"] + \
               [line.strip() for line in text.strip().splitlines()[-6:]]
    out = []
    for line in keep:
        room = budget - len("\n".join(out + [tail]).encode()) - 1
        if room < 40:
            break
        out.append(fractal.clip(line, min(room, 500)))
    return "\n".join(out + [tail]).strip()


def selftest() -> int:
    import json
    import tempfile
    bad, tmp = [], Path(tempfile.mkdtemp())
    nodes = [{"id": f"n{i}", "label": f"fn{i}", "source_file": f"src/m{i % 5}.py", "source_location": f"L{i}"} for i in range(40)]
    (tmp / "graphify-out").mkdir()
    (tmp / fractal.GRAPH).write_text(json.dumps({"nodes": nodes, "links": []}), encoding="utf-8")
    fractal.build(tmp)
    path, line = brief(tmp, "src/", "Find what calls fn3.", "probe", hc=True)
    bare = brief(tmp, "src/", "Find what calls fn3.", "probe", hc=False)[1]
    bad += ["without hc the line is not a headless claude helper"] * (not bare.startswith("claude -p ") or "hc " in bare)
    bad += ["without hc the line holds a substitution"] * bool(re.search(r"[$`;|&]", bare))
    text = path.read_text(encoding="utf-8")
    bad += ["the brief lacks the task"] * ("Find what calls fn3." not in text)
    bad += ["the brief lacks the card"] * ("@ src/  dir" not in text)
    bad += ["the brief lacks a child's card"] * ("@ src/m0.py  file" not in text)
    bad += [f"the brief is {len(text.encode())} bytes, over 16 KB"] * (len(text.encode()) > 16000)
    bad += ["the hc line is not a plain claude helper"] * (" claude --model haiku \"Read scratch/briefs/probe.md" not in line)
    bad += ["the hc line holds a substitution the guard would refuse"] * bool(re.search(r"[$`;|&]", line))
    long = "noise\n" * 4000 + "RESULT: fn3 is called from m1.py\nFILES: src/m1.py:12\nOPEN: none\n"
    got = fold(long, where="scratch/reports/probe.md")
    bad += ["fold lost the result"] * ("RESULT: fn3 is called from m1.py" not in got)
    bad += [f"fold is {len(got.encode())} bytes, over a card"] * (len(got.encode()) > fractal.CAP)
    bad += ["fold let noise through"] * ("noise" in got)
    bad += ["fold does not mark an unshaped report"] * (not fold("I looked around.\nIt seems fine.").startswith("UNSHAPED"))
    bad += ["fold of a huge RESULT line is over a card"] * (len(fold("RESULT: " + "x" * 9000).encode()) > fractal.CAP)
    for item in bad:
        print("  " + item)
    print("FRACTAL HELPER FAILED" if bad else f"FRACTAL HELPER OK (brief {len(text.encode())} bytes, fold {len(got.encode())} bytes)")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    opts = {}
    for flag in ("--name", "--budget"):
        if flag in argv:
            at = argv.index(flag)
            opts[flag], argv = argv[at + 1], argv[:at] + argv[at + 2:]
    if argv[:1] == ["brief"] and len(argv) >= 3:
        name = opts.get("--name") or re.sub(r"[^a-z0-9_-]+", "-", fractal.name_of(argv[1]).lower()).strip("-")[:24] or "helper"
        path, line = brief(Path(argv[3] if len(argv) > 3 else "."), argv[1], argv[2], name)
        then = (f"hc wait --children any ; python .claude/hooks/fractal_helper.py fold scratch/reports/{name}.md"
                if line.startswith("hc ") else f"its reply is the card; the whole report is scratch/reports/{name}.md")
        print(f"brief: {path.as_posix()} ({path.stat().st_size} bytes; do not read it)\nstart: {line}\nthen:  {then}")
        return 0
    if argv[:1] == ["fold"] and len(argv) >= 2:
        file = Path(argv[1])
        if not file.is_file():
            print(f"fold: no report at {argv[1]}; the helper wrote none. Read its last lines: hc read <name> --lines 20")
            return 2
        print(fold(file.read_text(encoding="utf-8", errors="replace"), int(opts.get("--budget", fractal.CAP)), argv[1]))
        return 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
