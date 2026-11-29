"""branch_census - census of every branch before a batch merge, with a merge policy per branch (read-only).

For each ref under --refs (default refs/remotes/origin/) except the base:
  ahead/behind the base, last commit date, already an ancestor of the base (MERGED), contained in another unmerged
  branch (CONTAINED), paths it changes, DO-NOT-LAND / NEEDS_MAX in its unlanded commit messages, and an in-memory
  trial merge (`git merge-tree --write-tree`, git >= 2.38) whose conflicted files are sorted into kinds:
     chain    *.chain.jsonl                     -> never merged (chain-fork-guard)
     decisions DECISIONS.md                     -> decision-renumber
     ledger   progress.txt, errata.md, tests.json, MAX_PROMPTS_*, *.jsonl, *ledger*  -> union
     doc      other .md / .txt                  -> newest wins (by the last commit date that touched the file)
     code     anything else                     -> a person reads it
Policy (first rule that fires):
  SKIP merged | SKIP contained-in <ref> | SKIP nothing ahead | ASK do-not-land / needs-max | ASK chain conflict |
  MERGE clean | MERGE+UNION (ledger/decisions only) | NEWEST-WINS theirs/ours (docs, maybe with ledgers) | REVIEW (code)
Suggested order: MERGE* rows oldest first, so that later (newer) branches win add/add docs naturally.

    python branch_census.py --repo R [--base origin/main] [--refs refs/remotes/origin/] [--stale-days 7] [--json]
    python branch_census.py --selftest
Exit: 0 printed, 2 bad args / git error. It never merges, fetches or writes.
"""
from __future__ import annotations

import fnmatch
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

LEDGER = ["progress.txt", "errata.md", "tests.json", "MAX_PROMPTS_*", "*.jsonl", "*ledger*", "*LEDGER*"]


class GitError(Exception):
    pass


def _git(repo: Path, *args: str, ok_codes=(0,)) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    if r.returncode not in ok_codes:
        raise GitError(f"git {' '.join(args)}: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout.decode("utf-8", "replace")


def kind_of(path: str) -> str:
    name = Path(path).name
    if name.endswith(".chain.jsonl"):
        return "chain"
    if name == "DECISIONS.md":
        return "decisions"
    if any(fnmatch.fnmatch(name, g) for g in LEDGER):
        return "ledger"
    if name.lower().endswith((".md", ".txt")):
        return "doc"
    return "code"


def is_ancestor(repo: Path, a: str, b: str) -> bool:
    return subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", a, b],
                          capture_output=True).returncode == 0


def trial_merge(repo: Path, base: str, ref: str) -> list:
    out = _git(repo, "merge-tree", "--write-tree", "--name-only", "--no-messages", base, ref, ok_codes=(0, 1))
    lines = out.splitlines()
    return sorted({ln.strip() for ln in lines[1:] if ln.strip()})


def last_touch(repo: Path, ref: str, path: str) -> datetime | None:
    s = _git(repo, "log", "-1", "--format=%cI", ref, "--", path).strip()
    return datetime.fromisoformat(s) if s else None


def policy(info: dict) -> tuple:
    if info["merged"]:
        return "SKIP", "already an ancestor of the base"
    if info["contained_in"]:
        return "SKIP", "contained in " + info["contained_in"][0] + " (lands with it)"
    if info["ahead"] == 0:
        return "SKIP", "nothing ahead of the base"
    if info["markers"]:
        return "ASK", "commit messages say " + ", ".join(sorted(info["markers"]))
    kinds = {k for k in info["conflicts"].values()}
    if "chain" in kinds:
        return "ASK", "hash-chain conflict: run chain-fork-guard, archive the incoming entries"
    if not kinds:
        return "MERGE", "clean trial merge"
    if "code" in kinds:
        return "REVIEW", "code conflicts: " + ", ".join(p for p, k in info["conflicts"].items() if k == "code")
    if "doc" in kinds:
        side = "theirs" if all(info["doc_newer"].get(p) for p, k in info["conflicts"].items() if k == "doc") else "ours"
        extra = " + union the ledgers" if kinds & {"ledger", "decisions"} else ""
        return f"NEWEST-WINS {side}", ("branch is newer on every conflicted doc" if side == "theirs"
                                       else "main is newer on a conflicted doc (stale branch): keep main's side") + extra
    tools = []
    if "ledger" in kinds:
        tools.append("precommit-bundle")
    if "decisions" in kinds:
        tools.append("decision-renumber")
    return "MERGE+UNION", "append-only conflicts only: " + ", ".join(tools)


def census(repo: Path, base: str, refs_prefix: str, stale_days: int = 7) -> list:
    base_sha = _git(repo, "rev-parse", base).strip()
    base_date = datetime.fromisoformat(_git(repo, "log", "-1", "--format=%cI", base).strip())
    refs = []
    for ln in _git(repo, "for-each-ref", "--format=%(refname) %(objectname)", refs_prefix).splitlines():
        name, sha = ln.split()
        if name.endswith("/HEAD") or sha == base_sha or name in (base, f"refs/remotes/{base}", f"refs/heads/{base}"):
            continue
        refs.append((name, sha))
    rows = []
    for name, sha in refs:
        behind, ahead = (int(x) for x in _git(repo, "rev-list", "--left-right", "--count",
                                              f"{base}...{sha}").split())
        date = datetime.fromisoformat(_git(repo, "log", "-1", "--format=%cI", sha).strip())
        msgs = _git(repo, "log", "--format=%B", f"{base}..{sha}")
        markers = {m for m, pats in (("DO-NOT-LAND", ("DO NOT LAND", "DO-NOT-LAND", "DO_NOT_LAND")),
                                     ("NEEDS_MAX", ("NEEDS_MAX", "NEEDS MAX")))
                   if any(p in msgs.upper() for p in pats)}
        info = {"ref": name, "sha": sha[:9], "date": date.isoformat(), "ahead": ahead, "behind": behind,
                "merged": is_ancestor(repo, sha, base), "contained_in": [], "markers": sorted(markers),
                "paths": [p for p in _git(repo, "diff", "--name-only", "-z", f"{base}...{sha}").split("\0") if p],
                "conflicts": {}, "doc_newer": {},
                "stale": (base_date - date).days >= stale_days}
        rows.append(info)
    for info in rows:
        if info["merged"]:
            continue
        info["contained_in"] = [o["ref"] for o in rows if o is not info and not o["merged"]
                                and o["sha"] != info["sha"] and is_ancestor(repo, info["sha"], o["sha"])]
        if info["contained_in"] or info["ahead"] == 0:
            continue
        for p in trial_merge(repo, base, info["sha"]):
            info["conflicts"][p] = kind_of(p)
            if kind_of(p) == "doc":
                mine, theirs = last_touch(repo, base, p), last_touch(repo, info["sha"], p)
                info["doc_newer"][p] = bool(theirs and (mine is None or theirs > mine))
    for info in rows:
        info["policy"], info["reason"] = policy(info)
    order = sorted((r for r in rows if r["policy"].startswith(("MERGE", "NEWEST"))), key=lambda r: r["date"])
    for i, r in enumerate(order, 1):
        r["order"] = i
    return rows


def render(rows: list) -> str:
    out = []
    for r in sorted(rows, key=lambda r: (r.get("order", 999), r["ref"])):
        tag = f"#{r['order']}" if "order" in r else "  "
        out.append(f"{tag:>3} {r['policy']:<18} {r['ref']}  @{r['sha'][:7]}  +{r['ahead']}/-{r['behind']}  "
                   f"{r['date'][:10]}{'  STALE' if r['stale'] else ''}")
        out.append(f"      {r['reason']}")
        if r["conflicts"]:
            out.append("      conflicts: " + ", ".join(f"{p} [{k}]" for p, k in r["conflicts"].items()))
    out.append("")
    out.append("decision lines (paste into the landing record, one per branch, as each is done):")
    for r in rows:
        out.append(f"DECISION {r['ref']} @ {r['sha'][:7]}: {r['policy']} - {r['reason']}")
    return "\n".join(out)


# ---------------------------------------------------------------- selftest ----------------------------------------

def _rmtree(p: Path) -> None:
    def onerr(func, path, _exc):
        os.chmod(path, stat.S_IWRITE)
        func(path)
    if sys.version_info >= (3, 12):
        shutil.rmtree(p, onexc=onerr)
    else:
        shutil.rmtree(p, onerror=onerr)


def _sandbox() -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="census_selftest_"))
    cfg = tmp / "gitconfig"
    cfg.write_text("[user]\n\tname = selftest\n\temail = \n[core]\n\tautocrlf = false\n[init]\n\tdefaultBranch = main\n",
                   encoding="utf-8")
    os.environ["GIT_CONFIG_GLOBAL"] = str(cfg)
    os.environ["GIT_CONFIG_NOSYSTEM"] = "1"
    return tmp


def _selftest() -> bool:
    ok = {}
    ok["kinds"] = ([kind_of(p) for p in ("shared/packets.chain.jsonl", "DECISIONS.md", "tv-x/progress.txt",
                                         "tests.json", "RESTART.md", "a/b.py")]
                   == ["chain", "decisions", "ledger", "ledger", "doc", "code"])
    tmp = _sandbox()
    saved = {k: os.environ.get(k) for k in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE")}
    try:
        r = tmp / "repo"
        r.mkdir()
        _git(r, "init", "-q")

        def commit(msg: str, day: int, **files: str) -> None:
            for name, text in files.items():
                p = r / name.replace("__", "/").replace("_DOT_", ".")
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(text, encoding="utf-8")
            os.environ["GIT_AUTHOR_DATE"] = os.environ["GIT_COMMITTER_DATE"] = f"2026-10-{day:02d}T12:00:00+00:00"
            _git(r, "add", "-A")
            _git(r, "commit", "-qm", msg)

        def br(name: str, start: str = "main") -> None:
            _git(r, "checkout", "-qb", name, start)

        commit("base", 1, progress_DOT_txt="p0\n", code_DOT_py="x = 1\n", chain_DOT_chain_DOT_jsonl="{}\n")
        br("old")
        commit("old work", 2, old_DOT_txt="o\n")
        _git(r, "checkout", "-q", "main")
        _git(r, "merge", "-q", "--no-ff", "-m", "land old", "old")
        br("sub")
        commit("sub", 3, sub_DOT_py="s\n")
        br("sup", "sub")
        commit("sup", 4, sup_DOT_py="t\n")
        br("clean", "main")
        commit("clean", 5, new_DOT_py="n\n")
        br("ledger", "main")
        commit("ledger", 5, progress_DOT_txt="p0\nbranch\n")
        br("chain", "main")
        commit("chain", 5, chain_DOT_chain_DOT_jsonl="{}\n{\"b\": 1}\n")
        br("dnl", "main")
        commit("context-v4\n\nDO NOT LAND before Max reads it", 5, plan_DOT_md="x\n")
        br("docnew", "main")
        commit("restart v4 (cloud B)", 9, RESTART_DOT_md="B version\n")
        br("docold", "main")
        commit("restart v4 (spruce)", 3, RESTART_DOT_md="spruce version\n")
        br("code", "main")
        commit("code", 5, code_DOT_py="x = 2\n")
        _git(r, "checkout", "-q", "main")
        commit("main moves", 6, progress_DOT_txt="p0\nmain\n", code_DOT_py="x = 3\n",
               chain_DOT_chain_DOT_jsonl="{}\n{\"m\": 1}\n", RESTART_DOT_md="main version\n")
        rows = {x["ref"].split("/")[-1]: x for x in census(r, "main", "refs/heads/", stale_days=2)}
        pol = {k: v["policy"] for k, v in rows.items()}
        ok["merged branch -> SKIP (already in base)"] = pol["old"] == "SKIP" and rows["old"]["merged"]
        ok["branch inside another -> SKIP contained"] = (pol["sub"] == "SKIP"
                                                          and rows["sub"]["contained_in"] == ["refs/heads/sup"])
        ok["clean add -> MERGE"] = pol["clean"] == "MERGE" and pol["sup"] == "MERGE"
        ok["both appended progress.txt -> MERGE+UNION"] = pol["ledger"] == "MERGE+UNION"
        ok["chain conflict -> ASK"] = pol["chain"] == "ASK" and "chain-fork-guard" in rows["chain"]["reason"]
        ok["DO NOT LAND in a message -> ASK"] = pol["dnl"] == "ASK"
        ok["add/add doc, branch newer -> NEWEST-WINS theirs"] = pol["docnew"] == "NEWEST-WINS theirs"
        ok["add/add doc, branch older (stale) -> NEWEST-WINS ours"] = (pol["docold"] == "NEWEST-WINS ours"
                                                                       and rows["docold"]["stale"])
        ok["code conflict -> REVIEW"] = pol["code"] == "REVIEW"
        order = [k for k, v in sorted(rows.items(), key=lambda kv: kv[1].get("order", 99)) if "order" in v]
        ok["merge order oldest first (docold before docnew)"] = order.index("docold") < order.index("docnew")
        text = render(list(rows.values()))
        ok["one DECISION line per branch"] = text.count("\nDECISION ") == len(rows)
        ok["read-only: main unchanged, tree clean"] = (_git(r, "status", "--porcelain") == ""
                                                       and _git(r, "log", "-1", "--format=%s").strip() == "main moves")
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        _rmtree(tmp)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    o = {"--repo": ".", "--base": "origin/main", "--refs": "refs/remotes/origin/", "--stale-days": "7"}
    as_json, i = False, 0
    while i < len(argv):
        if argv[i] in o and i + 1 < len(argv):
            o[argv[i]] = argv[i + 1]
            i += 2
        elif argv[i] == "--json":
            as_json, i = True, i + 1
        else:
            print(f"bad argument {argv[i]}\n{__doc__}")
            return 2
    try:
        rows = census(Path(o["--repo"]), o["--base"], o["--refs"], int(o["--stale-days"]))
    except (GitError, ValueError) as e:
        print(f"ERROR {e}")
        return 2
    print(json.dumps(rows, indent=1) if as_json else render(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
