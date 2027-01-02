"""law-gate's engine (Assay x GHM): a repo's own unwritten laws, read from its history, and proved to bite before they are
trusted as a gate.

    mine    --set assay=<clone of the assay repo>: Assay reads every version of `target` (default: this repo) into {dir}/laws/.
            LAWS.json: each file's laws and how many versions they held, `held` (10) or more
    choose  gate: CHOSEN.json [{"path", "law", "why"}]: at most 12, each one Assay found, on files whose break would hurt
    bite    for each chosen law Assay writes the smallest edit that breaks it, in a throwaway clone: the check must be
            silent before and must name that law after. Laws that never bite are named; GATE.md is the line to add to a
            repo's check list (the owner adds it: sessions do not edit that list)
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from workkit import GHM, Bench, Job, broken, done, git, main, tail


OWN = [(up / "vendor" / "assay").as_posix() for up in (GHM, *Path(__file__).resolve().parents)]      # GithubMaster's own copy


def assay_of(job: Job) -> Path:
    given = [job.vars.get("assay", ""), (job.repo.parent / "assay").as_posix(), "C:/assay", *OWN]
    for folder in filter(None, given):
        for at in (Path(folder) / "assay" / "assay.py", Path(folder) / "assay.py"):
            if at.is_file():
                return at
    broken("no Assay clone found: --set assay=<folder>")


def mined_repo(job: Job) -> Path:
    return Path(job.vars.get("target") or job.repo)


def ask(tool: Path, *args) -> tuple[int, str]:
    ran = subprocess.run([sys.executable, "-I", "-B", str(tool), *map(str, args)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
    return ran.returncode, (ran.stdout + ran.stderr).strip()


def mine(job: Job) -> None:
    tool, repo, out = assay_of(job), mined_repo(job), job.dir / "laws"
    code, said = ask(tool, "run", "--repo", repo, "--out", out)
    if code or not (out / "laws.json").is_file():
        broken("assay run: " + tail(said, 3))
    native = json.loads((out / "laws.json").read_text(encoding="utf-8")).get("native") or {}
    floor = job.var("held", 10)
    laws = [{"path": p, "law": law, "held": n} for p, all_ in native.items() for law, n in all_.items() if n >= floor]
    laws.sort(key=lambda r: (-r["held"], r["path"], r["law"]))
    job.save("LAWS.json", laws)
    if not laws:
        done("refused", f"no law held {floor} versions or more: too young a history, or a shallow clone")
    done("done", *[f"{r['held']:>4} versions  {r['law']:<22} {r['path']}" for r in laws[:40]], *[f"and {len(laws) - 40} more in LAWS.json"] * (len(laws) > 40), f"{len(laws)} laws on {len({r['path'] for r in laws})} files")


def choose(job: Job) -> None:
    known = {(r["path"], r["law"]) for r in job.load("LAWS.json")}
    rows = job.rows("CHOSEN.json", "path", "law", "why")
    young = json.loads(job.text("laws/laws.json")).get("native") or {}
    bad = []
    for r in rows:
        held = young.get(r["path"], {}).get(r["law"])
        if (r["path"], r["law"]) in known:
            why = unbreakable(job, r)
            bad += [f"{r['law']} on {r['path']}: {why}, so it could never be shown to bite; choose another"] * bool(why)
        elif held:
            bad += [f"{r['law']} on {r['path']} held {held} versions, under held={job.var('held', 10)}: start again with --set held={held}"]
        else:
            bad += [f"Assay never found {r['law']} on {r['path']}"]
    bad += [f"{len(rows)} laws: 12 at most, the ones whose break would hurt"] * (not 0 < len(rows) <= 12)
    done("refused" if bad else "done", *bad, f"{len(rows)} laws chosen")


def column_break(text: str, law: str) -> str | None:
    """The smallest edit that breaks a law about one field, which Assay judges but writes no break of (2026-12-24: it had
    none for `name` is unique, never empty, a known word, a kept key: the laws of a table that matter). None: not such a law."""
    kind, _, key = law.partition(":")
    try:
        whole = json.loads(text)
        if kind == "keeps_its_keys" and isinstance(whole, dict) and len(whole) > 1:
            whole.pop(list(whole)[-1])
            return json.dumps(whole, indent=2, ensure_ascii=False) + "\n"
    except ValueError:
        pass
    try:
        rows = [json.loads(line) for line in text.splitlines() if line.strip()]
    except ValueError:
        return None
    if not rows or not all(isinstance(r, dict) for r in rows):
        return None
    has = [r for r in rows if key in r]
    if kind == "unique" and len(has) > 1:
        has[1][key] = has[0][key]
    elif kind == "never_empty" and has:
        has[0][key] = ""
    elif kind == "vocabulary" and has:
        has[0][key] = "a-word-never-seen-here"
    elif kind == "keeps_its_keys" and len(rows[0]) > 1:
        gone = list(rows[0])[-1]
        for r in rows:
            r.pop(gone, None)
    else:
        return None
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)


def write_break(job: Job, repo: Path, row: dict, to: Path) -> str:
    """"" when `to` now holds a broken copy of the file (Assay's own break, else ours); else Assay's words. The file is not touched."""
    code, said = ask(assay_of(job), "break", "--repo", repo, "--out", job.dir / "laws", "--to", to, row["path"], row["law"])
    if not code and to.is_file():
        return ""
    made = column_break((repo / row["path"]).read_text(encoding="utf-8", errors="replace"), row["law"])
    if made is None:
        return tail(said, 1)[:120]
    to.write_text(made, encoding="utf-8", newline="\n")
    return ""


def unbreakable(job: Job, row: dict) -> str:
    """"" when a break of this law can be written; else why not."""
    with tempfile.TemporaryDirectory(prefix="works-") as folder:
        return write_break(job, mined_repo(job), row, Path(folder) / "broken.tmp")


def bite(job: Job) -> None:
    tool, rows, out, dead = assay_of(job), job.rows("CHOSEN.json", "path", "law"), job.dir / "laws", []
    words = {}
    code, said = ask(tool, "check", "--repo", mined_repo(job), "--out", out)
    if code:
        done("fail", tail(said), "the repo as it stands, uncommitted edits too, breaks a law already")
    with tempfile.TemporaryDirectory(prefix="works-") as folder:
        top = Path(folder) / "repo"
        git(mined_repo(job), "clone", "-q", "--shared", ".", top.as_posix())
        code, said = ask(tool, "check", "--repo", top, "--out", out)
        if code:
            done("fail", tail(said), "the check is red before anything is broken: those laws are already gone")
        for r in rows:
            file = top / r["path"]
            was = file.read_bytes()
            bad_copy = top.parent / "broken.tmp"
            told = write_break(job, top, r, bad_copy)
            if told:
                dead.append(f"{r['law']} on {r['path']}: Assay cannot write a break of it ({told})")
                continue
            file.write_bytes(bad_copy.read_bytes())
            bad_copy.unlink()
            code, said = ask(tool, "check", "--json", "--repo", top, "--out", out)
            file.write_bytes(was)
            named = [b for b in (json.loads(said).get("file_laws_broken") or []) if b.get("path", r["path"]) == r["path"]] if said.startswith("{") else []
            mine_ = next((b for b in named if b.get("law") == r["law"]), None)
            if code != 1 or not mine_:
                other = ", ".join(sorted({str(b.get("law")) for b in named})[:3])
                dead.append(f"{r['law']} on {r['path']}: broken, and the check " + ("saw it, yet left with a pass" if mine_ else f"named only {other}" if other else "said nothing"))
            else:
                words[r["path"], r["law"]] = f"it {mine_['says'].split(r['path'], 1)[-1].strip()}; shown red when {mine_.get('now')}" if mine_.get("says") else ""
        clean = git(top, "status", "--porcelain").strip()
    held = len(rows) - len(dead)
    ci = Path(tool).with_name("shells.py")
    line = f"{held} of {len(rows)} laws bite: silent on the repo as it is, red on the smallest break"
    if dead or clean:
        done("fail", *dead, *[f"left behind: {clean}"] * bool(clean), line)
    job.save("GATE.md", f"# A gate from this repo's own history\n\n{line}.\n\n" + "".join(f"- `{r['path']}`: {r['law']} ({r.get('why', '')})\n" + f"  what it means: {words[r['path'], r['law']]}\n" * bool(words.get((r["path"], r["law"]))) for r in rows)
             + "\nFor the owner to add to the repo's check list, one line. It speaks for every law Assay holds here; the ones above were shown to go red.\n\n"
             "On this machine, before a commit (the laws live in `.assay/`, outside git: `assay.py run` once first, on a good version):\n\n"
             "    python -I -B <assay>/assay/assay.py check\n\n"
             "Never `run` and then `check` in a fresh clone: `run` learns the laws from the break too, and the check is always green. "
             "There" + (" (CI, a pull request) judge the commits against their base:\n\n    python -I -B <assay>/assay/shells.py ci origin/<main branch> --strict\n"
                        if ci.is_file() else ", bring the `.assay/` of a good version.\n"))
    done("pass", line)


def selftest() -> int:
    """Assay itself is another repo, so a stand-in with its commands and its answers plays it here."""
    fake = '''import json, sys
from pathlib import Path
a = sys.argv[1:]; g = lambda k: a[a.index(k) + 1]
repo = Path(g("--repo")); f = repo / "rows.jsonl"
if a[0] == "run":
    Path(g("--out")).mkdir(exist_ok=True)
    (Path(g("--out")) / "laws.json").write_text(json.dumps({"native": {"rows.jsonl": {"keeps_its_lines": 12, "utf8": 12, "unique:id": 12, "young": 2}}}))
elif a[0] == "break":
    if a[-1] in ("utf8", "unique:id"): sys.exit("cannot")
    Path(g("--to")).write_text("1\\n")
elif a[0] == "check":
    bad = len(f.read_text().splitlines()) < 3
    ids = [json.loads(x) for x in f.read_text().splitlines()]
    twice = all(isinstance(x, dict) for x in ids) and len({x["id"] for x in ids}) < len(ids)
    print(json.dumps({"file_laws_broken": [{"path": "rows.jsonl", "law": law} for law, is_ in (("keeps_its_lines", bad), ("unique:id", twice)) if is_]}))
    sys.exit(bad or twice)
'''
    b = Bench("law_gate", {"rows.jsonl": '{"id": 1}\n{"id": 2}\n{"id": 3}\n'})
    tool = b.top / "assay" / "assay" / "assay.py"
    b.expect("no Assay beside the repo: GithubMaster's own reads it", mine, "refused", "no law held 10 versions")
    own, OWN[:] = OWN[:], []
    b.expect("no Assay anywhere", mine, "", "no Assay clone")
    OWN[:] = own
    tool.parent.mkdir(parents=True)
    tool.write_text(fake, encoding="utf-8")
    b.expect("a history with laws", mine, "done", "3 laws on 1 files")
    b.job.save("CHOSEN.json", [{"path": "rows.jsonl", "law": "young", "why": "x"}])
    b.expect("a law too young", choose, "refused", "--set held=2")
    b.job.save("CHOSEN.json", [{"path": "rows.jsonl", "law": "made_up", "why": "x"}])
    b.expect("a law nobody found", choose, "refused", "never found made_up")
    b.job.save("CHOSEN.json", [{"path": "rows.jsonl", "law": "keeps_its_lines", "why": "it is the record"}, {"path": "rows.jsonl", "law": "utf8", "why": "x"}])
    b.expect("one of two that Assay cannot break", choose, "refused", "never be shown to bite")
    b.expect("one that cannot be shown to bite", bite, "fail", "cannot write a break")
    b.job.save("CHOSEN.json", [{"path": "rows.jsonl", "law": "unique:id", "why": "x"}])
    b.expect("a law of one field that only we can break", choose, "done")
    b.expect("a repeated id", bite, "pass", "1 of 1")
    b.check("a field's break is not the law's own", all(column_break('{"a": 1, "b": 2}\n{"a": 2, "b": 3}\n', law) == want for law, want in {
        "unique:a": '{"a": 1, "b": 2}\n{"a": 1, "b": 3}\n', "never_empty:a": '{"a": "", "b": 2}\n{"a": 2, "b": 3}\n',
        "keeps_its_keys": '{"a": 1}\n{"a": 2}\n', "utf8": None}.items()))
    b.job.save("CHOSEN.json", [{"path": "rows.jsonl", "law": "keeps_its_lines", "why": "it is the record"}])
    b.expect("a real law", choose, "done")
    b.expect("one that bites", bite, "pass", "1 of 1")
    b.check("GATE.md is not there", "keeps_its_lines" in b.job.text("GATE.md"))
    tool.write_text(fake.replace('("keeps_its_lines", bad)', '("utf8", bad)'), encoding="utf-8")
    b.expect("a check that names another law than the broken one", bite, "fail", "named only utf8")
    tool.write_text(fake.replace("sys.exit(bad or twice)", "sys.exit(0)"), encoding="utf-8")
    b.expect("a check that sleeps through the break", bite, "fail", "left with a pass")
    return b.end()


if __name__ == "__main__":
    main({"mine": mine, "choose": choose, "bite": bite}, selftest)
