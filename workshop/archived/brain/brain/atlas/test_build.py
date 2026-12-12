"""Tests for build.py: python -B test_build.py (no pytest needed; exits 1 on a failure)."""
import sys

sys.dont_write_bytecode = True

import io  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import tempfile  # noqa: E402
from contextlib import redirect_stdout  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build  # noqa: E402

FAILS = []


def check(label, ok):
    print(("ok   " if ok else "FAIL ") + label)
    if not ok:
        FAILS.append(label)


def t_frontmatter():
    p = build.parse_frontmatter
    check("plain value", p("---\nname: a\ndescription: does x. Use when y.\n---\nbody")["description"]
          == "does x. Use when y.")
    check("double-quoted with escapes", p('---\ndescription: "say \\"hi\\": now"\n---\n')["description"]
          == 'say "hi": now')
    check("single-quoted", p("---\ndescription: 'it''s fine'\n---\n")["description"] == "it's fine")
    check("folded block", p("---\ndescription: >\n  one\n  two\n\n  three\nname: z\n---\n")["description"]
          == "one two\nthree")
    check("literal block keeps lines", p("---\ndescription: |-\n  one\n  two\n---\n")["description"] == "one\ntwo")
    check("plain multi-line joins", p("---\ndescription: one\n  two\n---\n")["description"] == "one two")
    fm = p("---\nname: k\nmetadata:\n  author: K-Dense\n  version: \"1.2\"\n---\n")
    check("nested metadata", fm["metadata"] == {"author": "K-Dense", "version": "1.2"})
    check("BOM and CRLF", p("\ufeff---\r\nname: b\r\n---\r\n").get("name") == "b")
    check("no frontmatter -> {}", p("# title\n") == {})


def t_git():
    log = ("\0" + "2026-10-29T23:00:00+01:00\n\nR100\t.claude/skills/aa/SKILL.md\tskill-library/aa/SKILL.md\n"
           "\0" + "2026-10-20T10:00:00+01:00\n\nM\t.claude/skills/aa/x.py\nA\t.claude/skills/bb/SKILL.md\n"
           "\0" + "2026-10-01T10:00:00+01:00\n\nA\t.claude/skills/aa/SKILL.md\n")
    r = build.parse_git_log(log)
    check("last change is the newest commit", r["aa"][1] == "2026-10-29")
    check("born is the oldest add, not the rename", r["aa"][0] == "2026-10-01")
    check("second skill", r["bb"] == ["2026-10-20", "2026-10-20"])
    check("other paths ignored", build._skill_of("tv-core/x.py") is None)


def t_classify():
    classes = build.compile_classes(build.load_taxonomy(), {"listed-one": "Code quality & safety"})
    c, why = build.classify("backtest-honesty", "Checks a backtest for overfitting. Use when a result looks good.",
                            [], classes, False)
    check("name words pick a markets class", any(x in c for x in ("quant", "research")))
    check("why words recorded", all(why[x] for x in c))
    c2, _ = build.classify("listed-one", "nothing matching here at all", [], classes, False)
    check("from_index listing scores", c2[0] == "quality")
    c3, _ = build.classify("zzz-qqq", "Nothing.", [], classes, False)
    check("no hits -> other", c3 == ["other"])
    c4, _ = build.classify("zzz-qqq", "Nothing.", [], classes, True)
    check("science no hits -> sci-other", c4 == ["sci-other"])
    c5, _ = build.classify("quantum-optics", "Quantum optics research.", [], classes, True)
    check("science uses substring classes only", c5[0] == "physics" and all(
        x in {k["id"] for k in classes if k["fam"] == "science"} | {"sci-other"} for x in c5))
    check("at most 3 classes", len(build.classify("git-test-backtest-memory-skill", "git test backtest memory",
                                                  [], classes, False)[0]) <= 3)
    check("Max is stripped", build.classify("zzz", "Max", [], classes, False)[0] == ["other"])
    check("override add and remove",
          build.apply_overrides(["a", "b"], "s", {"s": {"add": ["c"], "remove": ["a"]}}) == ["b", "c"])
    check("override never empties", build.apply_overrides(["a"], "s", {"s": {"remove": ["a"]}}) == ["a"])


def t_scan():
    words = ["".join(chr(97 + (i * 7 + j) % 26) for j in range(5)) for i in range(13)]
    seedish = " ".join(words)
    check("13 odd lowercase words flagged", len(build.seed_like(seedish)) == 1)
    check("11 words not flagged", build.seed_like(" ".join(words[:11])) == [])
    check("ordinary prose not flagged", build.seed_like(
        "this skill checks the files you want and tells you what to run next when the tests fail") == [])
    priv = "C:" + "\\" + "Users" + "\\" + "Max" + "\\" + "Priv" + "ate"
    hits = build.scan("x", "line one\nsee " + priv + " now\n", set())
    check("private path flagged on line 2", any(h[0] == "PRIVATE-PATH" and h[1] == 2 for h in hits))
    check("hit text is masked", all(priv not in h[2] for h in hits))
    import hashlib
    ok = {hashlib.sha256(seedish.encode()).hexdigest()}
    check("scan_ok sha clears a reviewed hit", not [h for h in build.scan("x", seedish, ok) if h[0] == "SEED-LIKE"])


def t_tokens():
    fs = build._mod("skill-finder", "find_skill")
    cases = json.loads((HERE / "tok_cases.json").read_text(encoding="utf-8"))
    if fs is None:
        check("find_skill importable (skipped)", True)
        return
    check("tok_cases stop list matches find_skill", cases["stop"] == sorted(fs.STOP))
    check("tok_cases match find_skill._tokens", all(list(fs._tokens(t)) == want for t, want in cases["cases"]))


def _skill(root: Path, name: str, desc: str):
    (root / name).mkdir(parents=True)
    (root / name / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {desc}\n---\nbody\n", encoding="utf-8")


def t_end_to_end():
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        lib, home, state = td / "lib", td / "home", td / "state"
        _skill(lib, "git-landing", "Lands a commit. Use when code is ready.")
        _skill(lib, "quant-kelly", "Sizes a bet with Kelly. Use when sizing.")
        _skill(lib, "2026-01-01_old-copy", "An archived copy. Use never.")
        _skill(home, "git-landing", "Lands a commit. Use when code is ready.")
        env = {k: os.environ.get(k) for k in ("ATLAS_SKILLS", "ATLAS_HOME", "ATLAS_STATE")}
        os.environ.update(ATLAS_SKILLS=str(lib), ATLAS_HOME=str(home), ATLAS_STATE=str(state))
        try:
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = build.main(["--no-graph"])
            out = buf.getvalue()
            data = json.loads((state / "out" / "data.json").read_text(encoding="utf-8"))
            check("build exits 0", rc == 0)
            check("archived copy skipped", data["archived"] == ["2026-01-01_old-copy"] and data["counts"]["skills"] == 2)
            by = {s["n"]: s for s in data["skills"]}
            check("installed flag", by["git-landing"]["i"] == 1 and by["quant-kelly"]["i"] == 0)
            check("library-only health", by["quant-kelly"]["h"]["s"] == "LIBRARY")
            check("last line is the summary", out.strip().splitlines()[-1].startswith("2 skills, other"))
            st = json.loads((state / "state.json").read_text(encoding="ascii"))
            check("state.json has count and int newest", st["count"] == 2 and isinstance(st["newest"], int))
            buf = io.StringIO()
            with redirect_stdout(buf):
                build.main(["--if-stale"])
            check("--if-stale says SAME", buf.getvalue().strip() == "SAME (2 skills)")
            _skill(lib, "new-one", "New. Use when new.")
            buf = io.StringIO()
            with redirect_stdout(buf):
                build.main(["--if-stale", "--no-graph"])
            check("--if-stale rebuilds after a new skill", "3 skills" in buf.getvalue())
            b1 = data["build"]
            with redirect_stdout(io.StringIO()):
                build.main(["--no-graph"])
            b2 = json.loads((state / "out" / "data.json").read_text(encoding="utf-8"))["build"]
            with redirect_stdout(io.StringIO()):
                build.main(["--no-graph"])
            b3 = json.loads((state / "out" / "data.json").read_text(encoding="utf-8"))["build"]
            check("build id is stable across runs and changes with data", b2 == b3 and b1 != b2)
            with redirect_stdout(io.StringIO()):
                build.main(["--published"])
            st = json.loads((state / "state.json").read_text(encoding="ascii"))
            check("--published records the build", st["published"] == b3)
        finally:
            for k, v in env.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v


def t_usage():
    import usage
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        proj = td / "projects" / "C--x"
        (proj / "s1" / "subagents").mkdir(parents=True)
        tool = {"type": "assistant", "timestamp": "2026-10-20T10:00:00Z", "message": {"content": [
            {"type": "tool_use", "name": "Skill", "input": {"skill": "plug:alpha"}}]}}
        cmd = {"type": "user", "timestamp": "2026-10-21T10:00:00Z",
               "message": {"content": "<command-name>/beta</command-name> secret words here"}}
        noise = {"type": "user", "timestamp": "2026-10-22T10:00:00Z", "message": {"content": "talk about Skill"}}
        (proj / "s1.jsonl").write_bytes((json.dumps(tool) + "\n" + json.dumps(cmd) + "\n").encode())
        (proj / "s1" / "subagents" / "a.jsonl").write_bytes((json.dumps(tool) + "\n" + json.dumps(noise) + "\n"
                                                              + json.dumps(cmd)).encode())  # last line unfinished
        env = {k: os.environ.get(k) for k in ("ATLAS_STATE", "ATLAS_PROJECTS")}
        os.environ.update(ATLAS_STATE=str(td / "state"), ATLAS_PROJECTS=str(td / "projects"))
        try:
            s = usage.summarize(usage.update())
            check("usage: plugin prefix dropped, subagent counts as its session",
                  s["use"]["alpha"] == [2, "2026-10-20", 1])
            check("usage: unfinished last line not counted", s["use"]["beta"][0] == 1)
            check("usage: co-use recorded", s["co"]["alpha"]["beta"] == 1)
            with open(proj / "s1" / "subagents" / "a.jsonl", "ab") as f:
                f.write(b"\n")
            s = usage.summarize(usage.update())
            check("usage: incremental read picks up the finished line", s["use"]["beta"][0] == 2)
            raw = (td / "state" / "cache" / "usage_cache.json").read_text(encoding="utf-8")
            check("usage: no transcript text in the cache", "secret" not in raw and "talk" not in raw)
            (proj / "s1.jsonl").write_bytes(json.dumps(tool).encode() + b"\n")
            s = usage.summarize(usage.update())
            check("usage: a shrunk file is rescanned", s["use"]["beta"][0] == 1)
        finally:
            for k, v in env.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v


def t_similarity():
    import numpy as np
    tok = lambda d: d.lower().split()  # noqa: E731
    base = ["alpha beta gamma delta", "alpha beta gamma delta", "kelly sizing bet risk", "garch vol variance tail",
            "commit push branch repo", "notes memory recall brain", "lens frame angle view", "plan steps card roadmap"]
    docs = base + [f"filler{i} shared{i % 3} word{i % 5} other{i % 7}" for i in range(40)]
    sk = [{"n": f"s{i}"} for i in range(len(docs))]
    rng = np.random.default_rng(7)
    vecs = {f"s{i}": rng.normal(size=8) for i in range(len(docs))}
    vecs["s1"] = vecs["s0"] + 0.01
    vecs = {k: v / np.linalg.norm(v) for k, v in vecs.items()}
    dups, notes = build.similarity(sk, docs, vecs, {"s2": ["s3"]}, {}, {}, {}, tok)
    check("similarity: the copy pair is a dup", [d[:2] for d in dups] == [[0, 1]])
    check("similarity: dup carries meaning and word cosines", dups[0][3] > 0.99 and dups[0][4] > 0.99)
    check("similarity: x filled both ways", sk[0]["x"][0][0] == 1 and sk[1]["x"][0][0] == 0)
    r0 = dict((j, why) for j, why in sk[0]["r"])
    check("similarity: related reasons name words and meaning", r0[1][:2] == ["words", "meaning"])
    check("similarity: tested overlap boosts and is named",
          "tested overlap" in dict((j, w) for j, w in sk[2]["r"]).get(3, []))
    check("similarity: note counts vectors", "meaning vectors for" in notes[0])
    del vecs["s0"], vecs["s1"]
    docs2 = list(docs)
    docs2[0] = "alpha beta kelly garch commit"
    docs2[1] = "alpha beta notes lens plan"
    X, _, _ = build.word_matrix(docs2, tok)
    w01 = float(X[0] @ X[1])
    dups2, _ = build.similarity([{"n": f"s{i}"} for i in range(len(docs))], docs2, vecs, {}, {}, {}, {}, tok)
    check(f"similarity: without vectors, words {w01:.2f} (< 0.6) are no dup",
          w01 < 0.6 and [0, 1] not in [d[:2] for d in dups2])


def t_lineage():
    pp = build.phrase_parents
    check("lineage: merged from", pp("This skill (merged from old-tool) does x.") == [("old-tool", "merged from")])
    check("lineage: bred / born from", pp("Bred from `a-one`. Born out from b-two.") == [
        ("a-one", "bred"), ("b-two", "born")])
    check("lineage: cross of two", pp("A cross of aa and bb.") == [("aa", "cross"), ("bb", "cross")])
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        lib, arch = td / "lib", td / "arch"
        (lib / "lineage-ledger").mkdir(parents=True)
        rec = {"skill": "kid", "parents": ["mom", "kid"], "operator": "cross", "chooser": "Max", "prompt": "never shown"}
        (lib / "lineage-ledger" / "LINEAGE.jsonl").write_text(json.dumps(rec) + "\nnot json\n", encoding="utf-8")
        (arch / "2026-01-01_batch" / "gone-one").mkdir(parents=True)
        md = td / "_lineage.md"
        md.write_text("- `kid` from `dad` and `gone-one`\n- `nobody` from `kid`\n", encoding="utf-8")
        sk = [{"n": "kid"}, {"n": "mom"}, {"n": "dad"}, {"n": "solo"}]
        old = os.environ.get("ATLAS_ARCHIVE")
        os.environ["ATLAS_ARCHIVE"] = str(arch)
        try:
            ext = build.lineage(sk, {"solo": "Split from mom. Renamed from ghost-name."},
                                {"kid", "mom", "dad", "solo"}, lib, md)
        finally:
            if old is None:
                os.environ.pop("ATLAS_ARCHIVE", None)
            else:
                os.environ["ATLAS_ARCHIVE"] = old
        by = {s["n"]: s for s in sk}
        check("lineage: ledger parents, self dropped, chooser kept",
              by["kid"]["l"][0] == ["mom", "cross", "Max"] and by["kid"]["y"] == "Max")
        check("lineage: brain lines add parents", [x[0] for x in by["kid"]["l"]] == ["mom", "dad", "gone-one"])
        check("lineage: archived parent is extinct", ext == ["gone-one"])
        check("lineage: unknown phrase parent ignored", by["solo"]["l"] == [["mom", "split", ""]])
        check("lineage: prompt text never copied", "never shown" not in json.dumps(sk))


def t_map_radius():
    sk = [{"n": "a", "c": ["x"]}, {"n": "b", "c": ["x"]}, {"n": "c", "c": ["x"]}, {"n": "d", "c": ["x"]}, {"n": "e", "c": ["y"]}]
    vecs = {"a": [1.0, 0.0], "b": [0.9, 0.1], "c": [0.0, 1.0], "e": [1.0, 0.0]}
    build.map_radius(sk, vecs)
    by = {s["n"]: s["a"] for s in sk}
    check("map_radius: ranks 0..1 within a class", sorted([by["a"], by["b"], by["c"]]) == [0.0, 0.5, 1.0])
    check("map_radius: the outlier sits at the rim", by["c"] == 1.0)
    check("map_radius: no vector goes to the rim", by["d"] == 1.0)
    check("map_radius: a lone skill in its class goes to the rim", by["e"] == 1.0)


def t_notes_and_db_sync():
    import db_sync
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        tax = {"families": [{"id": "fam", "label": "Fam", "classes": [{"id": "git", "label": "Git", "from_index": [],
                                                                        "name_kw": "", "kw": "git"}]}]}
        (td / "taxonomy.json").write_text(json.dumps(tax), encoding="utf-8")
        (td / "notes.jsonl").write_text(json.dumps({"id": "n0", "skill": "a", "text": "old", "at": "2026-01-01"}) + "\nbad\n",
                                        encoding="utf-8")
        raw = {"fixes": [{"id": "a", "data": {"add": ["git", "made-up"], "remove": []}}],
               "classes": {"new-cls": {"label": "New", "family": "fam", "kw": "x", "members": ["b"]},
                           "Bad Id": {"family": "fam"}},
               "notes": [{"id": "n0", "data": {"skill": "a", "text": "dup"}},
                         {"id": "n1", "data": {"skill": "b", "text": " hi ", "at": "2026-02-01", "by": "uid-123"}}]}
        dry = db_sync.sync(raw, here=td, dry=True)
        check("db_sync: dry run writes nothing", not (td / "overrides.json").exists() and dry)
        log = db_sync.sync(raw, here=td)
        ov = json.loads((td / "overrides.json").read_text(encoding="utf-8"))
        t2 = json.loads((td / "taxonomy.json").read_text(encoding="utf-8"))
        check("db_sync: fix keeps only known classes", ov["fixes"]["a"] == {"add": ["git"], "remove": []})
        check("db_sync: accepted class lands with its members",
              any(c["id"] == "new-cls" for c in t2["families"][0]["classes"]) and ov["fixes"]["b"]["add"] == ["new-cls"])
        check("db_sync: bad class id skipped", any("skip class Bad Id" in ln for ln in log))
        lines = (td / "notes.jsonl").read_text(encoding="utf-8").splitlines()
        check("db_sync: new note appended once, by max, no user id",
              len(lines) == 3 and json.loads(lines[2])["by"] == "max" and "uid-123" not in lines[2])
        check("db_sync: second run changes nothing", db_sync.sync(raw, here=td) == ["skip class Bad Id: bad id or unknown family"])
        check("db_sync: empty input changes nothing", db_sync.sync({}, here=td) == [])
        notes = build.load_notes({"a", "b"}, td / "notes.jsonl")
        check("load_notes: bad line skipped, oldest first", [n["id"] for n in notes] == ["n0", "n1"])
        check("load_notes: unknown skill dropped", build.load_notes({"b"}, td / "notes.jsonl")[0]["id"] == "n1")


if __name__ == "__main__":
    for f in (t_frontmatter, t_git, t_classify, t_scan, t_tokens, t_end_to_end, t_usage, t_similarity, t_lineage, t_map_radius,
              t_notes_and_db_sync):
        f()
    print(f"{'FAIL' if FAILS else 'PASS'}: {len(FAILS)} failed")
    sys.exit(1 if FAILS else 0)
