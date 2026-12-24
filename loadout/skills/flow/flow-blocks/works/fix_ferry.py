"""fix-ferry's engine (one repo's fixes, carried to its siblings): the bug fixed here was often typed there too.

    load      --set others="<folder>;<folder>" (default: every clone beside this repo): the edits not committed yet and the
              last `n` fix commits here (subject says fix, bug, wrong, crash, ...). Each
              line of code a fix took out is looked for in the siblings, where the line that replaced it is not beside it.
              CARGO.json: fix, sibling, file:line, the old line and the new
    unload    gate: PROVED.json, a row for every piece of cargo: {"id", "repro": command run in that sibling, "shows": text the
              fault prints}, or {"id", "not": why it is no fault there}, or {"id", "unsure": what was tried}; every repro is run
              in a copy of the sibling and must show it, and must show it no more with this repo's line put in ("more": why,
              when the cure is more than that line). FERRY.md: what is broken there, proved, with the fix that exists here
"""

from __future__ import annotations

import re
from pathlib import Path

from workkit import Bench, Job, beside, broken, copy_of, done, known_files, git, main, proves, reason, sh

NOT_A_BUG = re.compile(r"(?i)\b(warnings?|lint|typos?|style|format(ting)?|rename[sd]?|comments?|docs?)\b")
OLD_COPY = re.compile(r"(?i)(^|/)[^/]*(\d{4}-\d\d-\d\d|archive|backup|snapshot|before-)[^/]*/")
PROSE = re.compile(r"^[^\"'=]*\b[a-z]{2,} [a-z]{2,} [a-z]{2,} [a-z]{2,}\b")
FIXES = re.compile(r"(?i)\b(fix(e[sd])?|bugs?|wrong|crash(es)?|broke|broken|fails?|silent(ly)?|leaks?|lost|hang(s)?)\b")
CODE = (".py", ".js", ".ts", ".sh", ".ps1")


def flat(line: str) -> str:
    return re.sub(r"\s+", "", line.split("  # ")[0])


def telling(line: str) -> bool:
    """A line long and odd enough that finding it elsewhere means something."""
    text = line.strip()
    return len(flat(text)) >= 28 and not PROSE.search(text) and bool(re.search(r"[(\[=]", text)) and not re.match(r"(#|//|import |from |def |class |\"\"\"|'|\"|return$|print\()", text)


def cures(repo: Path, most: int) -> list[dict]:
    """[{sha, subject, file, old, new}] for each line of code a fix commit took out."""
    found, taken = [], 0
    for row in ["\x02a fix not committed yet", *git(repo, "log", "--no-merges", "-2000", "--format=%h%x02%s").splitlines()]:
        sha, subject = row.split("\x02", 1)
        if sha and (not FIXES.search(subject) or NOT_A_BUG.search(subject)):
            continue
        taken += 1
        if taken > most:
            break
        name, gone, came = "", [], []
        for line in [*(git(repo, "show", "-U0", "--format=", "--no-color", sha) if sha else git(repo, "diff", "-U0", "--no-color", "HEAD")).splitlines(), "@@"]:
            if line.startswith(("@@", "diff ")):
                if len(gone) <= 6 and len(came) <= 12:                # a small change is a cure; a big one is a rewrite
                    now = {flat(x) for x in came}
                    found += [{"sha": sha or "the working tree", "subject": subject[:100], "file": name, "old": x.strip(), "new": " / ".join(y.strip() for y in came)[:240], "cure": came, "took": len(gone)}
                              for x in gone if telling(x) and flat(x) not in now]
                gone, came = [], []
            elif line.startswith("+++ "):
                name = line[6:]
            elif name.endswith(CODE) and line[:1] in "+-" and not line.startswith("---"):
                (came if line[0] == "+" else gone).append(line[1:])
    return found


def load(job: Job) -> None:
    named = str(job.var("others", "beside"))
    others = beside(job.repo) if named == "beside" else [Path(p.strip()) for p in named.split(";") if p.strip()]
    if not others:
        done("empty", "no other clone sits beside this one: name them with --set others=\"<folder>;<folder>\"")
    for there in others:
        if not (there / ".git").exists():
            broken(f"{there} is not a git clone")
    fixes, cargo = cures(job.repo, job.var("n", 200)), []
    here = "\n".join(flat(x) for name in known_files(job.repo) if name.endswith(CODE) for x in (job.repo / name).read_text(encoding="utf-8", errors="replace").splitlines())
    by = {}
    for f in fixes:
        if flat(f["old"]) not in here:                              # still typed here somewhere: then it was not the fault
            by.setdefault(flat(f["old"]), f)
    for there in others:
        for name in known_files(there):
            if not name.endswith(CODE) or OLD_COPY.search(name):
                continue
            rows = (there / name).read_text(encoding="utf-8", errors="replace").splitlines()
            for at, line in enumerate(rows):
                f = by.get(flat(line)) if telling(line) else None
                near = {flat(x) for x in rows[max(0, at - 6):at + 7]}
                if f and not any(flat(x) in near for x in f["new"].split(" / ") if telling(x)):
                    cargo.append({"id": f"{there.name}/{name}:{at + 1}", "repo": there.as_posix(), "at": f"{name}:{at + 1}", **f})
    found, turn = len(cargo), {}                                    # one from each file in turn, so no one old copy takes every place
    for c in cargo:
        c["turn"] = turn[(c["repo"], c["at"].rsplit(":", 1)[0])] = turn.get((c["repo"], c["at"].rsplit(":", 1)[0]), 0) + 1
    cargo = [{k: v for k, v in c.items() if k != "turn"} for c in sorted(cargo, key=lambda c: c["turn"])][:job.var("most", 20)]
    job.save("CARGO.json", cargo)
    done("done" if cargo else "empty", *[f"{c['id']}\n    there:  {c['old'][:130]}\n    fixed here in {c['sha']} ({c['subject']}): {c['new'][:130]}" for c in cargo],
         f"{len(fixes)} lines cured by fixes here, {len(by)} gone from this repo since; {found} still typed, word for word, in a sibling" + " (the same mistake in other words is not looked for)" * (not cargo)
         + (f", in {len(turn)} files; only {len(cargo)} are in CARGO.json (--set most=N for more)" if found > len(cargo) else ""))


def still(top: Path, c: dict, r: dict) -> str:
    """"" when this repo's own line, put in the sibling's place, takes the symptom away: a right answer does not go away."""
    name, _, at = c["at"].rpartition(":")
    path, n = top / name, int(at) - 1
    text = path.read_bytes().decode("utf-8", "replace")
    lines = text.splitlines(keepends=True)
    end = "\r\n" if lines[n].endswith("\r\n") else "\n"
    lead = lambda x: x[:len(x) - len(x.lstrip())]  # noqa: E731
    base = min((lead(x) for x in c["cure"] if x.strip()), key=len, default="")
    lines[n] = "".join(lead(lines[n]) + x[len(base):] + end for x in c["cure"] if x.strip())
    path.write_bytes("".join(lines).encode("utf-8"))
    try:
        said = sh(r["repro"], top)[1]
    finally:
        path.write_bytes(text.encode("utf-8"))
    return f"{r['shows']!r} is still shown with this repo's line put in, so that line is not what is wrong (or say what `more` the cure needs)" if str(r["shows"]) in said else ""


def unload(job: Job) -> None:
    cargo, rows = job.load("CARGO.json"), {r["id"]: r for r in job.rows("PROVED.json", "id")}
    bad, real, cleared, unsure = [f"no verdict on {c['id']}" for c in cargo if c["id"] not in rows], [], [], []
    for repo in {c["repo"] for c in cargo}:
        with copy_of(Path(repo)) as top:
            for c in (c for c in cargo if c["repo"] == repo and c["id"] in rows):
                r = rows[c["id"]]
                if r.get("not") and not reason(r["not"]):
                    bad.append(f"{c['id']}: `not` says {r['not']!r}: four words or more, what there makes it safe")
                elif r.get("not"):
                    cleared.append((c, r["not"]))
                elif r.get("unsure"):
                    bad += [f"{c['id']}: `unsure` says {r['unsure']!r}: four words or more, what was tried"] * (not reason(r["unsure"]))
                    unsure.append((c, r["unsure"]))
                elif not r.get("repro") or not r.get("shows"):
                    bad.append(f"{c['id']}: a `repro` that `shows` the fault, or `not` and why, or `unsure` and what was tried")
                else:
                    why = proves(r["repro"], str(r["shows"]), top, top / c["at"].rsplit(":", 1)[0]) or ("" if reason(r.get("more")) else still(top, c, r))
                    bad += [f"{c['id']}: {why}"] * bool(why)
                    real += [(c, r)] * (not why)
    if bad:
        done("refused", *bad)
    job.save("FERRY.md", "# Fixed here, still broken there\n\n" + "".join(
        f"## {c['id']}\n\nShown by `{r['repro']}`: {r['shows']}\n\n    {c['old']}\n\nThe fix, from {c['sha']} ({c['subject']}):\n\n    {c['new']}\n\n" for c, r in real)
        + ("## Looked at, no fault\n\n" + "".join(f"- {c['id']}: {why}\n" for c, why in cleared) if cleared else "")
        + ("## Not settled\n\n" + "".join(f"- {c['id']}: {why}\n" for c, why in unsure) if unsure else ""))
    files = {}
    for c, r in real:
        files.setdefault((c["repo"], c["at"].rsplit(":", 1)[0]), []).append((c, r))
    for (repo, name), rows_ in files.items():                             # one job a file: many old lines in one file are one old copy
        c, r = rows_[0]
        old = f"; {len(rows_)} old lines in it: refresh the file from {job.repo.name} if it is a copy" if len(rows_) > 2 else ""
        job.hand("red-lock", f"{name} line {c['at'].rsplit(':', 1)[1]} shows {str(r['shows'])[:90]!r}{old}; the command is in {job.dir.as_posix()}/FERRY.md: `{r['repro']}`", f"fixed in {job.repo.name} by {c['sha']}, still broken there", repo=repo)
    done("done", *[f"BROKEN THERE  {c['id']}: {r['shows']}" for c, r in real], f"{len(real)} old lines proved faulty in {len(files)} files of siblings, {len(cleared)} cleared by reading, not by a run" + f", {len(unsure)} not settled" * bool(unsure))


def selftest() -> int:
    bad = "def half(x):\n    total = sum(int(v) for v in x.split(','))\n    return total\n"
    good = bad.replace("int(v) for v in x.split(',')", "int(v) for v in x.split(',') if v.strip()")
    b = Bench("fix_ferry", {"sums.py": bad, "b.py": "y = 1\n"})
    kin = b.top / "kin"
    sh(f'git clone -q "{b.repo.as_posix()}" "{kin.as_posix()}"', b.top)
    b.job.vars["others"] = kin.as_posix()
    b.write({"sums.py": good})
    b.commit("sums: fix a trailing comma that crashed it")
    b.expect("a fix the sibling never got", load, "done", "kin/sums.py:2")
    b.job.save("PROVED.json", [])
    b.expect("cargo nobody looked at", unload, "refused", "no verdict")
    where = "kin/sums.py:2"
    b.job.save("PROVED.json", [{"id": where, "repro": "python -c \"import sums; print(sums.half('1,2'))\"", "shows": "ValueError"}])
    b.expect("a repro that shows nothing", unload, "refused", "does not show")
    b.job.save("PROVED.json", [{"id": where, "repro": "echo boom", "shows": "boom"}])
    b.expect("a repro that never ran the code", unload, "refused", "empty folder")
    b.job.save("PROVED.json", [{"id": where, "repro": "python -c \"import sums; print('sum', sums.half('1,2'))\"", "shows": "sum 3"}])
    b.expect("a right answer called a fault", unload, "refused", "still shown")
    b.job.save("PROVED.json", [{"id": where, "unsure": "ran it on three inputs, no crash"}])
    b.expect("a line nobody could settle", unload, "done", "1 not settled")
    b.job.save("PROVED.json", [{"id": where, "repro": "python -c \"import sums; print(sums.half('1,2,'))\"", "shows": "ValueError"}])
    b.expect("the same crash, there", unload, "done", "1 old lines proved faulty in 1 files")
    b.job.save("PROVED.json", [{"id": where, "not": "its callers never send a trailing comma"}])
    b.expect("cleared with a reason", unload, "done", "1 cleared")
    (kin / "sums.py").write_text(good, encoding="utf-8")
    b.expect("a sibling that has the fix", load, "empty", "0 still typed")
    b.job.vars["others"] = (b.top / "none").as_posix()
    b.expect("no such sibling", load, "", "not a git clone")
    return b.end()


if __name__ == "__main__":
    main({"load": load, "unload": unload}, selftest)
