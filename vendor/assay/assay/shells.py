#!/usr/bin/env python3
"""shells.py: Assay in the dialects other systems already speak. One list of facts, many renderings.

  ci BASE [HEAD] --format markdown|sarif|junit|github|json [--strict]
        Learns every file's laws as of BASE, straight from git, then says which of them HEAD breaks. Nothing has to be
        committed or configured first. sarif feeds code scanning, junit feeds any CI's test report, github prints
        annotations on the pull request, markdown is a review comment. --strict exits 1 when a law broke.
  contract PATH [--format intake|jsonschema]
        Writes the data contract a file has in fact kept: its columns and types, the key that has always been unique,
        the numbers that have never been negative. `intake` is the shape skill-library/data-intake enforces at ingest,
        so what history taught becomes what the gate checks.
  attest [--format json|markdown]
        Audit evidence for records: for every .jsonl/.csv/.tsv/.log file, how many versions git holds, whether every
        one only appended to the one before, and each commit where that was not so. The document carries its own sha256.
  copies SOURCE [--repo REPO] [--format markdown|json] [--strict]
        Files of REPO that are an OLDER version of a file in SOURCE: the same bytes stood there once and have moved on.
        For hooks, templates and vendored code carried from one repo to another. SOURCE is read inside its merges too.
        A copy changed on purpose in REPO matches no version of SOURCE, so it is not listed.
  fleet REPO [REPO ...] [--format markdown|json]
        The same reading over many repositories: one row each, then what is wrong right now in any of them.

Every shell renders the same plain records; none computes a finding of its own (native.py does that, once).
Standard library. Reads git; writes only to stdout. `python -I -B shells.py selftest`.
"""
import argparse
import hashlib
import json
import pathlib
import subprocess
import sys
import time
from xml.sax.saxutils import escape, quoteattr

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import native  # noqa: E402

QUIET = lambda *_: None      # noqa: E731


# ------------------------------------------------------------------------------------------------------ the facts
def collect(repo, base, head="HEAD", merges=False):
    """The laws every file kept up to `base`, and which of them `head` breaks. The one list every ci format renders."""
    repo = pathlib.Path(repo).resolve()
    rc, names = native.git(repo, "diff", "--name-only", "--no-renames", base, head)
    if rc:
        raise SystemExit(f"UNKNOWN REVISION: git cannot diff {base} {head}")
    changed = [x.strip() for x in names.splitlines() if x.strip()]
    mined = native.mine(repo, say=QUIET, rev=base, merges=merges)          # the whole repo as of base: a new file is judged by its siblings
    import commons
    mined["families"] = {**commons.load(), **mined["families"]}        # and, where it has none, by its kind across the commons
    blobs, breaks = native.Blobs(repo), []
    try:
        for path in changed:
            if mined["laws"].get(path) or native.family_laws(path, mined["families"]):
                for law, held, note in native.judge_file(path, blobs.get(f"{base}:{path}"), blobs.get(f"{head}:{path}"), mined["laws"].get(path), mined["families"],
                                                             peer=lambda p: blobs.get(f"{head}:{p}")):
                    breaks.append(dict(path=path, law=law, held=held, now=note, says=native.say(path, law, held, note), commons=commons.note(path, law)))
    finally:
        blobs.close()
    return dict(base=base, head=head, files_changed=len(changed), files_with_laws=sum(1 for p in changed if p in mined["laws"]), breaks=sorted(breaks, key=lambda b: -abs(b["held"])))


# ------------------------------------------------------------------------------------------------ the renderings
def as_markdown(f):
    if not f["breaks"]:
        return f"**Assay:** {f['files_changed']} files changed; none of them stopped doing anything it had always done."
    import remedy
    L = [f"**Assay:** this change breaks {len(f['breaks'])} law(s) its files had always kept. A broken law is a question: a mistake, or a rule changed on purpose?", ""]
    by = {}
    for b in f["breaks"]:
        by.setdefault(b["path"], []).append(b["law"])
    L += [f"**{p}: {remedy.diagnose(laws)}.**" for p, laws in by.items() if remedy.diagnose(laws)] + [""]
    return "\n".join(L + [f"- {b['says']}." + (" " + b["commons"] if b.get("commons") else "") for b in f["breaks"]])


def as_github(f):
    """Workflow commands reserve % and line ends everywhere, and : and , inside a property; each is percent-escaped."""
    def data(s):
        return s.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")

    def prop(s):
        return data(s).replace(":", "%3A").replace(",", "%2C")
    return "\n".join(f"::warning file={prop(b['path'])},title=Assay%3A a law of this file broke::{data(b['says'])}" for b in f["breaks"])


def as_json(f):
    return json.dumps(f, indent=1)


def as_sarif(f):
    rules = {}
    for b in f["breaks"]:
        rules.setdefault(b["law"].split(":")[0], b["law"])
    return json.dumps({
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json", "version": "2.1.0",
        "runs": [{"tool": {"driver": {"name": "assay", "informationUri": "https://example.invalid/assay", "rules": [
            {"id": r, "shortDescription": {"text": "A file that " + native.words(law) + " no longer does."}} for r, law in sorted(rules.items())]}},
            "results": [{"ruleId": b["law"].split(":")[0], "level": "warning", "message": {"text": b["says"]},
                         "locations": [{"physicalLocation": {"artifactLocation": {"uri": b["path"]}, "region": {"startLine": 1}}}],
                         "properties": {"law": b["law"], "heldVersions": b["held"]}} for b in f["breaks"]]}]}, indent=1)


def as_junit(f):
    cases = [f'  <testcase classname="assay.{escape(b["path"])}" name={quoteattr(b["law"])}><failure message={quoteattr(b["says"])}/></testcase>' for b in f["breaks"]]
    if not cases:
        cases = ['  <testcase classname="assay" name="every law of every changed file still holds"/>']
    return "\n".join(['<?xml version="1.0" encoding="utf-8"?>', f'<testsuite name="assay" tests="{len(cases)}" failures="{len(f["breaks"])}">', *cases, "</testsuite>"])


CI = {"markdown": as_markdown, "sarif": as_sarif, "junit": as_junit, "github": as_github, "json": as_json}


# ----------------------------------------------------------------------------------------------------- contract
def contract(repo, path, fmt="intake"):
    """What the file has in fact kept, as a contract another tool can enforce."""
    repo = pathlib.Path(repo).resolve()
    mined = native.mine(repo, say=QUIET, only=lambda p: p == path)
    laws = {k: n for k, n in mined["laws"].get(path, {}).items() if n >= native.LAW_AT}
    blobs = native.Blobs(repo)
    try:
        data = blobs.get(f"HEAD:{path}")
    finally:
        blobs.close()
    if data is None or native.kind_of(path) not in ("rows", "table"):
        raise SystemExit(f"NO CONTRACT: {path} is not a .jsonl/.csv/.tsv file at HEAD (or is too large)")
    facts = native.Facts(native.kind_of(path), data)
    cols = {}
    if facts.kind == "table":
        import csv
        import io
        rows = list(csv.DictReader(io.StringIO("\n".join(facts.lines)), delimiter="\t" if "\t" in facts.lines[0] else ","))
    else:
        rows = [json.loads(x) for x in facts.lines if x.strip().startswith("{")]
    for k in (list(facts.keys) if facts.kind == "table" else sorted(facts.keys or ())):
        vals = [r.get(k) for r in rows if r.get(k) not in (None, "")]

        def numeric(v):
            if isinstance(v, bool):
                return False
            if isinstance(v, (int, float)):
                return True
            try:
                float(v)
                return True
            except (TypeError, ValueError):
                return False
        t = "float" if vals and all(numeric(v) for v in vals) else ("datetime" if vals and all(isinstance(v, str) and native.DATELIKE.match(v) for v in vals) else "str")
        cols[k] = {"type": t}
        if f"never_negative:{k}" in laws:
            cols[k]["min"] = 0
        if f"never_empty:{k}" in laws:
            cols[k]["required"] = True
        if f"vocabulary:{k}" in laws and facts.vocab.get(k):
            cols[k]["enum"] = sorted(map(str, facts.vocab[k]))
    uniq = sorted((k[7:] for k in laws if k.startswith("unique:")), key=lambda k: -laws[f"unique:{k}"])
    evidence = dict(mined_at=mined["head"], versions=mined["versions"].get(path), laws={k: laws[k] for k in sorted(laws)})
    if fmt == "tableschema":         # Frictionless Table Schema, the format public data packages publish
        ts = {"str": "string", "float": "number", "datetime": "datetime"}
        fields = []
        for k, v in cols.items():
            c = {**({"unique": True} if k in uniq else {}), **({"required": True} if v.get("required") else {}), **({"minimum": 0} if "min" in v else {}), **({"enum": v["enum"]} if "enum" in v else {})}
            fields.append({"name": k, "type": ts[v["type"]], **({"constraints": c} if c else {})})
        return json.dumps({"fields": fields, **({"primaryKey": uniq[0]} if uniq else {}), "x-assay": evidence}, indent=1)
    if fmt == "jsonschema":
        js = {"str": "string", "float": "number", "datetime": "string"}
        return json.dumps({"$schema": "https://json-schema.org/draft/2020-12/schema", "title": path, "type": "object",
                           "properties": {k: ({"type": js[v["type"]], **({"minimum": 0} if "min" in v else {}), **({"format": "date-time"} if v["type"] == "datetime" else {})}) for k, v in cols.items()},
                           "required": sorted(cols) if "keeps_its_keys" in laws or "header_stable" in laws else [], "x-assay-unique": uniq, "x-assay": evidence}, indent=1)
    known = {k: {x: v[x] for x in ("type", "min") if x in v} for k, v in cols.items()}       # only the keys data-intake's contract defines
    more = {k: {x: v[x] for x in ("required", "enum") if x in v} for k, v in cols.items() if "required" in v or "enum" in v}
    return json.dumps({"columns": known, "unique": uniq[:1], "rules": {}, "x-assay": dict(evidence, also_unique=uniq[1:], also=more)}, indent=1)


# ------------------------------------------------------------------------------------------------------- attest
def attest(repo):
    """For every record file at HEAD: versions held by git, and whether each only appended to the one before."""
    repo = pathlib.Path(repo).resolve()
    mined = native.mine(repo, say=QUIET, only=lambda p: native.kind_of(p) in ("rows", "table", "log"))
    recs = []
    for path in sorted(mined["versions"]):
        bad = [b for b in mined["breaks"] if b["path"] == path and b["law"] in ("append_only", "never_loses_a_line")]
        commits = sorted({b["commit"] for b in bad})
        recs.append(dict(path=path, versions=mined["versions"][path], append_only_at_every_version=not bad, commits_that_changed_earlier_bytes=commits,
                         lines_lost=[dict(commit=b["commit"], day=time.strftime("%Y-%m-%d", time.gmtime(b["at"])), what=b["note"]) for b in bad if b["law"] == "never_loses_a_line"]))
    doc = dict(what="For each record file, whether every version in git only appended to the version before it (first-parent history).",
               repo=repo.name, head=mined["head"], commits_read=mined["commits"], records=recs,
               append_only=sum(1 for r in recs if r["append_only_at_every_version"]), changed=sum(1 for r in recs if not r["append_only_at_every_version"]))
    doc["sha256"] = hashlib.sha256(json.dumps(doc, sort_keys=True, separators=(",", ":")).encode("utf8")).hexdigest()
    return doc


def attest_markdown(d):
    L = [f"# Append-only attestation: {d['repo']} at {d['head'][:12]}", "", d["what"],
         f"{d['commits_read']} commits read. {d['append_only']} of {len(d['records'])} record files were append-only at every version; {d['changed']} were not.", "",
         "| file | versions | append-only at every version | commits that changed earlier bytes |", "|---|---|---|---|"]
    L += [f"| `{r['path']}` | {r['versions']} | {'yes' if r['append_only_at_every_version'] else 'NO'} | {', '.join('`' + c + '`' for c in r['commits_that_changed_earlier_bytes'])} |" for r in d["records"]]
    return "\n".join(L + ["", f"sha256 of this attestation (the JSON form, without this field): `{d['sha256']}`"])


def verify_attestation(d):
    body = {k: v for k, v in d.items() if k != "sha256"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf8")).hexdigest() == d.get("sha256")


# -------------------------------------------------------------------------------------------------------- fleet
def fleet(repos):
    rows = []
    for r in repos:
        r = pathlib.Path(r).resolve()
        if native.git(r, "rev-parse", "HEAD")[0]:
            rows.append(dict(repo=r.name, status="NOT A GIT REPO"))
            continue
        m = native.mine(r, say=QUIET)
        s = m["score"]
        wrong = [b for b in m["breaks"] if b["held"] >= native.LAW_AT and b["law"] not in native.EVENTS and "repaired" not in b and "unasked" not in b]
        rows.append(dict(repo=r.name, status="OK", commits=m["commits"], files=m["files"], laws=sum(len(v) for v in m["laws"].values()), breaks=s["alarms"], undone_later=s["undone"],
                         median_hours=s["median_hours"], wrong_now=[native.sentence(b) for b in sorted(wrong, key=lambda b: -b["held"])]))
    return rows


def fleet_markdown(rows):
    L = ["| repo | commits | files read | laws | breaks | undone later | median hours until undone | wrong right now |", "|---|---|---|---|---|---|---|---|"]
    L += [f"| {r['repo']} | {r['commits']} | {r['files']} | {r['laws']} | {r['breaks']} | {r['undone_later']} | {'' if r['median_hours'] is None else r['median_hours']} | {len(r['wrong_now'])} |" if r["status"] == "OK"
          else f"| {r['repo']} | {r['status']} | | | | | | |" for r in rows]
    for r in rows:
        if r.get("wrong_now"):
            L += ["", f"**{r['repo']}**, wrong right now:"] + [f"- {x}" for x in r["wrong_now"][:10]]
    return "\n".join(L)


# ------------------------------------------------------------------------------------------------------- copies
def blobs_at_head(repo):
    """path -> blob for every file at HEAD that holds something; no symlinks, no submodules."""
    out = {}
    for ent in native.git(repo, "ls-tree", "-r", "-z", "HEAD")[1].split("\0"):
        meta, _, path = ent.partition("\t")
        if path and meta.split()[:2] in (["100644", "blob"], ["100755", "blob"]) and meta.split()[2] != native.EMPTY_BLOB:
            out[path] = meta.split()[2]
    return out


def stale_copies(repo, source):
    """Which files of repo are an earlier version of a file that source still has: nothing is guessed, blob names match or
    they do not. Of several source files that once held the bytes, one with the same name is preferred, then the newest."""
    repo, source = pathlib.Path(repo).resolve(), pathlib.Path(source).resolve()
    for r in (repo, source):
        if native.git(r, "rev-parse", "HEAD")[0]:
            raise SystemExit(f"NOT A GIT REPO: {r}")
    mine_, theirs = blobs_at_head(repo), blobs_at_head(source)
    held, level = {}, set(theirs.values())
    for path, versions in native.history(native.commits_of(source, merges=True)).items():
        if path in theirs:
            for i, v in enumerate(versions):
                held.setdefault(v[3], {})[path] = (len(versions) - 1 - i, versions[min(i + 1, len(versions) - 1)][1])      # versions behind, and since when
    rows = []
    for path, blob in sorted(mine_.items()):
        if blob in held and blob not in level:
            name = pathlib.PurePosixPath(path).name
            src = min(held[blob], key=lambda p: (pathlib.PurePosixPath(p).name != name, held[blob][p][0], p))
            behind, since = held[blob][src]
            rows.append(dict(path=path, source=src, versions_behind=behind, since=time.strftime("%Y-%m-%d", time.gmtime(since))))
    return dict(repo=repo.name, source=source.name, files=len(mine_), level=sum(1 for b in mine_.values() if b in level), stale=rows)


def copies_markdown(d):
    L = [f"{d['level']} files of {d['repo']} hold the same bytes as a file in {d['source']} today; {len(d['stale'])} hold bytes that {d['source']} has since moved on from."]
    if d["stale"]:
        L += ["", f"| file in {d['repo']} | its source in {d['source']} | versions behind | behind since |", "|---|---|---|---|"]
        L += [f"| `{r['path']}` | `{r['source']}` | {r['versions_behind']} | {r['since']} |" for r in sorted(d["stale"], key=lambda r: (-r["versions_behind"], r["path"]))]
    return "\n".join(L)


# --------------------------------------------------------------------------------------------------------- main
def selftest():
    import shutil
    import tempfile
    import xml.etree.ElementTree as ET
    fails = []

    def ok(name, cond, got=""):
        print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  got: {str(got)[:500]!r}"))
        if not cond:
            fails.append(name)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="assay_shells_"))
    try:
        repo = tmp / "world"
        repo.mkdir()
        env = dict(__import__("os").environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")

        def g(*a, day=1):
            e = dict(env, GIT_AUTHOR_DATE=f"2026-01-{day:02d}T12:00:00+0000", GIT_COMMITTER_DATE=f"2026-01-{day:02d}T12:00:00+0000")
            subprocess.run(["git", "-c", "core.autocrlf=false", *a], cwd=repo, env=e, check=True, capture_output=True)
        g("init", "-q", "-b", "main")
        for i in range(1, 8):
            (repo / "data.csv").write_text("id,when,amount\n" + "".join(f"{k},2026-01-{k:02d},{k * 2}\n" for k in range(1, i + 21)), newline="\n")
            (repo / "log.jsonl").write_text("".join(json.dumps(dict(seq=k)) + "\n" for k in range(i + 4)), newline="\n")
            (repo / "torn.jsonl").write_text("".join(json.dumps(dict(seq=k)) + "\n" for k in range(i + 4) if not (i >= 6 and k == 1)), newline="\n")
            g("add", "-A")
            g("commit", "-q", "-m", f"commit {i}", day=i)
        g("checkout", "-q", "-b", "bad")
        (repo / "data.csv").write_text((repo / "data.csv").read_text() + "3,2026-01-28,-5\n", newline="\n")      # a repeated id and a negative amount
        g("commit", "-q", "-am", "bad row", day=8)
        g("checkout", "-q", "-b", "good", "main")
        (repo / "data.csv").write_text((repo / "data.csv").read_text() + "28,2026-01-28,56\n", newline="\n")
        g("commit", "-q", "-am", "good row", day=8)
        g("checkout", "-q", "main")
        bad, good = collect(repo, "main", "bad"), collect(repo, "main", "good")
        laws = sorted(b["law"] for b in bad["breaks"])
        ok("collect: the bad branch breaks four laws of data.csv (a repeated id, an id and an amount out of order, a negative amount), learned from main alone", laws == ["never_negative:amount", "ordered:amount", "ordered:id", "unique:id"] and all(b["held"] == 7 for b in bad["breaks"]) and "'3' appears twice" in str(bad), bad)
        ok("collect: the good branch breaks nothing", good["breaks"] == [] and good["files_changed"] == 1, good)
        s = json.loads(as_sarif(bad))
        ok("sarif: version 2.1.0, one result per break, each on data.csv with a rule that is declared", s["version"] == "2.1.0" and len(s["runs"][0]["results"]) == 4
           and all(r["locations"][0]["physicalLocation"]["artifactLocation"]["uri"] == "data.csv" for r in s["runs"][0]["results"])
           and {r["ruleId"] for r in s["runs"][0]["results"]} == {r["id"] for r in s["runs"][0]["tool"]["driver"]["rules"]}, s)
        x = ET.fromstring(as_junit(bad))
        ok("junit: parses, 4 failures of 4 tests; the clean branch is 1 passing test", (x.get("failures"), x.get("tests"), len(x.findall("testcase/failure"))) == ("4", "4", 4)
           and ET.fromstring(as_junit(good)).get("failures") == "0", as_junit(bad))
        ok("github: one warning annotation per break, on the file", as_github(bad).count("::warning file=data.csv,") == 4 and as_github(good) == "")
        ok("markdown: says what broke in words, and says nothing broke when nothing did", "had kept `id` unique through 7 versions" in as_markdown(bad) and "none of them stopped" in as_markdown(good), as_markdown(bad))
        ok("ci exit: --strict is 1 on the bad branch, 0 on the good one", main(["ci", "main", "bad", "--repo", str(repo), "--strict", "--format", "json"], say=QUIET) == 1
           and main(["ci", "main", "good", "--repo", str(repo), "--strict"], say=QUIET) == 0)
        c = json.loads(contract(repo, "data.csv"))
        ok("contract (intake): id is the key, amount is a float that is never negative, when is a datetime", c["unique"] == ["id"] and c["columns"]["amount"] == {"type": "float", "min": 0} and c["columns"]["when"]["type"] == "datetime", c)
        j = json.loads(contract(repo, "data.csv", "jsonschema"))
        ok("contract (jsonschema): types, minimum and required keys", j["properties"]["amount"] == {"type": "number", "minimum": 0} and j["required"] == ["amount", "id", "when"] and "id" in j["x-assay-unique"], j)
        tsch = json.loads(contract(repo, "data.csv", "tableschema"))
        fld = {f["name"]: f for f in tsch["fields"]}
        ok("contract (tableschema): id is the primary key and unique, amount is a number with minimum 0, every field required", tsch["primaryKey"] == "id" and fld["id"]["constraints"]["unique"] is True
           and fld["amount"]["type"] == "number" and fld["amount"]["constraints"]["minimum"] == 0 and all(f["constraints"].get("required") for f in tsch["fields"]), tsch)
        a = attest(repo)
        recs = {r["path"]: r for r in a["records"]}
        ok("attest: log.jsonl appended at all 7 versions; torn.jsonl did not, and the commit and the lost line are named", recs["log.jsonl"]["append_only_at_every_version"] and recs["log.jsonl"]["versions"] == 7
           and not recs["torn.jsonl"]["append_only_at_every_version"] and len(recs["torn.jsonl"]["commits_that_changed_earlier_bytes"]) == 1 and recs["torn.jsonl"]["lines_lost"][0]["day"] == "2026-01-06", recs)
        ok("attest: the document's own sha256 verifies, and fails after any change", verify_attestation(a) and not verify_attestation(dict(a, append_only=99)))
        ok("attest markdown: one row per record, with yes and NO", "| `log.jsonl` | 7 | yes |" in attest_markdown(a) and "| `torn.jsonl` | 7 | NO |" in attest_markdown(a), attest_markdown(a))
        f = fleet([repo, tmp])
        g("checkout", "-q", "-b", "twins", "main")
        for i in range(4):
            for name in ("one.sh", "two.sh"):
                (repo / name).write_text(f"echo {i}\n", newline="\n")
            g("add", "-A")
            g("commit", "-q", "-m", f"both {i}", day=10 + i)
        g("checkout", "-q", "-b", "slip")
        (repo / "two.sh").write_text("echo fixed\n", newline="\n")
        g("commit", "-q", "-am", "fix one copy", day=20)
        t = collect(repo, "twins", "slip")["breaks"]
        ok("collect: a pull request that fixes one of two copies is told about the other", [(b["path"], b["law"], b["held"]) for b in t] == [("two.sh", "same_as:one.sh", 4)] and "byte for byte the same as `one.sh` through 4 versions" in t[0]["says"], t)
        other = tmp / "other"
        subprocess.run(["git", "clone", "-q", str(repo), str(other)], check=True, capture_output=True, env=env)
        g("merge", "-q", "--no-ff", "-m", "merge", "twins")
        (repo / "one.sh").write_text("echo 9\n", newline="\n")
        g("commit", "-q", "-am", "one more", day=21)
        d = stale_copies(other, repo)
        ok("copies: a clone whose source moved on once has one stale file, one version behind; the source itself has none", [(r["path"], r["source"], r["versions_behind"], r["since"]) for r in d["stale"]] == [("one.sh", "one.sh", 1, "2026-01-21")]
           and stale_copies(repo, repo)["stale"] == [] and "| `one.sh` | `one.sh` | 1 | 2026-01-21 |" in copies_markdown(d), d)
        ok("copies exit: --strict is 1 when a copy is stale", main(["copies", str(repo), "--repo", str(other), "--strict"], say=QUIET) == 1 and main(["copies", str(repo), "--repo", str(repo), "--strict"], say=QUIET) == 0)
        g("checkout", "-q", "main")
        ok("fleet: one row per repo; a folder that is no repo says so", f[0]["status"] == "OK" and f[0]["commits"] == 7 and f[1]["status"] == "NOT A GIT REPO" and "| world | 7 |" in fleet_markdown(f), f)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("SELFTEST " + ("PASS" if not fails else f"FAIL ({len(fails)})"))
    return 1 if fails else 0


def main(argv=None, say=print):
    ap = argparse.ArgumentParser(description="Assay in the dialects other systems speak.")
    sub = ap.add_subparsers(dest="command", required=True)
    s = sub.add_parser("ci")
    s.add_argument("base")
    s.add_argument("head", nargs="?", default="HEAD")
    s.add_argument("--format", choices=sorted(CI), default="markdown")
    s.add_argument("--strict", action="store_true")
    s.add_argument("--merges", action="store_true", help="learn the laws from the commits inside merges too")
    s = sub.add_parser("copies")
    s.add_argument("source")
    s.add_argument("--format", choices=["json", "markdown"], default="markdown")
    s.add_argument("--strict", action="store_true")
    s = sub.add_parser("contract")
    s.add_argument("path")
    s.add_argument("--format", choices=["intake", "jsonschema", "tableschema"], default="intake")
    s = sub.add_parser("attest")
    s.add_argument("--format", choices=["json", "markdown"], default="markdown")
    s = sub.add_parser("fleet")
    s.add_argument("repos", nargs="+")
    s.add_argument("--format", choices=["json", "markdown"], default="markdown")
    for x in sub.choices.values():
        x.add_argument("--repo", default=str(HERE.parents[1]) if HERE.parent.name == "brain" and (HERE.parents[1] / ".git").exists() else ".")
    sub.add_parser("selftest")
    a = ap.parse_args(argv)
    if a.command == "selftest":
        return selftest()
    if a.command == "ci":
        f = collect(a.repo, a.base, a.head, a.merges)
        say(CI[a.format](f))
        return 1 if (f["breaks"] and a.strict) else 0
    if a.command == "copies":
        d = stale_copies(a.repo, a.source)
        say(json.dumps(d, indent=1) if a.format == "json" else copies_markdown(d))
        return 1 if (d["stale"] and a.strict) else 0
    if a.command == "contract":
        say(contract(a.repo, a.path.replace("\\", "/"), a.format))
    elif a.command == "attest":
        d = attest(a.repo)
        say(json.dumps(d, indent=1) if a.format == "json" else attest_markdown(d))
    elif a.command == "fleet":
        rows = fleet(a.repos)
        say(json.dumps(rows, indent=1) if a.format == "json" else fleet_markdown(rows))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8", errors="replace")
    sys.exit(main())
