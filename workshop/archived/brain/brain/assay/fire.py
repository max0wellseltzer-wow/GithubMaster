"""fire.py: Oscillatory Fire on Assay's own code. Twelve sections, each attacked a different way.

For each section: the object (what in it is most alive), the attack (an executable counterexample, never an opinion),
and the outcome: HELD (the attack failed), or BROKE (the code is wrong and must change). Prints one line each and exits
1 if anything broke. The harness is Max's (Controlled Fire: counterexample first, trace or discard, no soft gaps).

  python -I -B fire.py
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import assay  # noqa: E402
import native  # noqa: E402
import shells  # noqa: E402

OUT = []


def fire(section, way, obj, held, got=""):
    OUT.append((section, way, obj, held, got))
    print(("HELD  " if held else "BROKE ") + f"{section} | {way} | {obj}" + ("" if held else f"\n        got: {str(got)[:300]}"))


def F(kind, text):
    return native.Facts(kind, text.encode("utf8") if isinstance(text, str) else text)


def main():
    sys.stdout.reconfigure(encoding="utf8", errors="replace")
    # 1. Facts._table | limiting cases
    ok = True
    got = []
    for name, text in (("empty", ""), ("header only", "id,x\n"), ("one row", "id,x\n1,a\n"), ("quoted comma", 'id,x\n1,"a,b"\n2,"c,d"\n'), ("blank lines", "id,x\n\n1,a\n\n"),
                       ("repeated header name", "id,id\n1,2\n3,4\n"), ("tab inside a quoted cell of a comma file", 'id,x\n1,"a\tb"\n2,"c"\n')):
        try:
            f = F("table", text)
            if name == "quoted comma" and f.state.get("rows_match_header") is False:
                ok = False
                got.append(f"{name}: a quoted comma was read as a field break")
            if name == "tab inside a quoted cell of a comma file" and f.state.get("rows_match_header") is False:
                ok = False
                got.append(f"{name}: the delimiter was guessed from a tab inside a cell")
        except Exception as e:      # noqa: BLE001
            ok = False
            got.append(f"{name}: {type(e).__name__} {e}")
    fire("native.Facts._table", "limiting cases", "a table at its edges still answers, and commas inside quotes are not field breaks", ok, got)

    # 2. Facts._rows | adversarial input
    ok, got = True, []
    for name, text in (("array lines", "[1,2]\n[3]\n"), ("numbers", "1\n2\n"), ("nested", '{"a": {"b": [1, {"c": 2}]}}\n' * 6), ("NaN", '{"a": NaN}\n' * 6),
                       ("a 400-digit integer", '{"a": ' + "9" * 400 + "}\n"), ("mixed types in one key", "".join(json.dumps({"a": v}) + "\n" for v in (1, "x", None, [1], 2.5, True) * 4)),
                       ("a key repeated in one object", '{"a": 1, "a": 2}\n' * 6), ("null bytes", '{"a": "\\u0000"}\n' * 6)):
        try:
            F("rows", text)
        except Exception as e:      # noqa: BLE001
            ok = False
            got.append(f"{name}: {type(e).__name__} {e}")
    fire("native.Facts._rows", "adversarial input", "no line of JSON, however odd, can crash the reader", ok, got)

    # 3. transitions (append_only) | counterexample first
    a, b = F("rows", '{"n": 1}\r\n{"n": 2}\r\n'), F("rows", '{"n": 1}\n{"n": 2}\n{"n": 3}\n')
    t = native.transitions(a, b)
    fire("native.transitions", "counterexample first", "a file whose line endings were normalised and then appended to lost no line (bytes changed, and the note must not claim a loss)",
         t["never_loses_a_line"][0] and not t["append_only"][0] and "gone" not in t["append_only"][1], t["append_only"][:2])

    # 4. walk | sequence attack: deleted, then recreated with one row fewer
    class Fake:
        def __init__(self, store):
            self.store = store

        def get(self, k):
            return self.store[k]
    rows = [json.dumps(dict(seq=i)) for i in range(30)]
    vs = ["\n".join(rows[:n]) + "\n" for n in (24, 25, 26, 27)]
    store = {f"b{i}": v.encode() for i, v in enumerate(vs)}
    store["b5"] = ("\n".join(rows[1:28]) + "\n").encode()
    versions = [(f"c{i}" + "0" * 9, 1000 + i * 3600, "c", f"b{i}") for i in range(4)] + [("c4" + "0" * 9, 1000 + 4 * 3600, "delete", None), ("c5" + "0" * 9, 1000 + 5 * 3600, "recreate", "b5")]
    laws, br = native.walk("x.jsonl", versions, Fake(store))
    fire("native.walk", "sequence attack", "a file deleted and then recreated without its first row is still caught as having lost a line",
         any(b["law"] == "never_loses_a_line" and b["commit"].startswith("c5") for b in br), [(b["law"], b["commit"]) for b in br])

    # 5. repaired | coincidence (null) model
    base = ["{", '  "a": 1', "}", "{", '  "b": 2', "}", "{", '  "c": 3', "}"] * 3
    prev = F("log", "\n".join(base) + "\n")
    cut = F("log", "\n".join(base[:-1]) + "\n")                       # one closing brace removed; 8 others remain
    lost = native.transitions(prev, cut)["never_loses_a_line"][2]
    fire("native.repaired", "coincidence model", "losing one of nine identical lines is not 'put back' merely because the other eight are still there",
         not native.repaired("never_loses_a_line", lost, cut), lost)

    # 6. history | adversarial repository: odd file names
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="assay_fire_"))
    try:
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")

        def g(*args):
            subprocess.run(["git", "-c", "core.autocrlf=false", "-c", "core.quotepath=off", *args], cwd=tmp, env=env, check=True, capture_output=True)
        g("init", "-q", "-b", "main")
        odd = "data set (v2) é.jsonl"
        for i in range(5):
            (tmp / odd).write_text("".join(json.dumps(dict(seq=k)) + "\n" for k in range(22 + i)), encoding="utf8", newline="\n")
            g("add", "-A")
            g("commit", "-q", "-m", f"commit {i} with a | pipe and \"quotes\"")
        m = native.mine(tmp, say=lambda *_: None)
        fire("native.history", "adversarial repository", "a file name with spaces, brackets and an accent is read through all its versions", m["versions"].get(odd) == 5 and "never_loses_a_line" in m["laws"].get(odd, {}), (m["versions"], list(m["laws"])))

        # 12. shells | spec delta: a GitHub annotation must escape what the workflow-command grammar reserves
        f = dict(breaks=[dict(path="a,b:c.csv", law="unique:id", held=3, now="", says="line one\nline two, 100%")])
        ann = shells.as_github(f)
        fire("shells.as_github", "spec delta", "an annotation escapes commas and colons in the path and newlines and percent signs in the message", "\n" not in ann and "file=a%2Cb%3Ac.csv" in ann and "100%25" in ann, ann)

        # 9. assay.file_breaks | trace or discard: a deleted file must not vanish from the answer
        (tmp / odd).unlink()
        doc = dict(head=subprocess.run(["git", "rev-parse", "HEAD"], cwd=tmp, capture_output=True, text=True).stdout.strip(), native=m["laws"], families={})
        fb = assay.file_breaks(tmp, doc, {odd}, None, 3)
        fire("assay.file_breaks", "trace or discard", "deleting a file that had laws is said, not skipped in silence", bool(fb) and "gone" in " ".join(str(x) for x in fb[0]), fb)
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)

    # 7. family_laws | boundary overreach
    fams = {"plans/*.md": {"members": 9, "laws": {"no_byte_order_mark": 9}}}
    fire("native.family_laws", "boundary overreach", "a family is the files of one folder: a file two folders down is not a sibling",
         native.family_laws("plans/x.md", fams) and not native.family_laws("plans/sub/deep/x.md", fams), native.family_laws("plans/sub/deep/x.md", fams))

    # 8. judge | degenerate arguments
    ok, got = True, []
    for name, args in (("a new file, no previous version", ("x.jsonl", None, b'{"a": 1}\n', {"never_loses_a_line": 9, "every_line_parses": 9})),
                       ("an emptied file", ("x.jsonl", b'{"a": 1}\n' * 30, b"", {"never_loses_a_line": 9, "keeps_its_lines": 9})),
                       ("bytes that are not text", ("x.jsonl", b'{"a": 1}\n', bytes(range(256)), {"utf8": 9, "every_line_parses": 9}))):
        try:
            r = native.judge(*args)
            if name.startswith("a new file") and r:
                ok = False
                got.append(f"{name}: raised {r}")
            if name == "an emptied file" and {x[0] for x in r} != {"never_loses_a_line", "keeps_its_lines"}:
                ok = False
                got.append(f"{name}: {r}")
            if name.startswith("bytes") and "utf8" not in {x[0] for x in r}:
                ok = False
                got.append(f"{name}: {r}")
        except Exception as e:      # noqa: BLE001
            ok = False
            got.append(f"{name}: {type(e).__name__} {e}")
    fire("native.judge", "degenerate arguments", "a new file breaks no removal law, an emptied file breaks both, raw bytes break utf8, and nothing crashes", ok, got)

    # 10. assay.gate | red team: commands that write or run something and look like reads
    holes = [c for c in ("awk -i inplace '{print}' law.txt", "awk '{print $0 | \"sh\"}' law.txt", "awk '{printf \"%s\", $0 | \"sh\"}' law.txt", "awk 'BEGIN{\"date\" |& getline d}' law.txt",
                         "awk --include=inplace '{print}' law.txt", "sort law.txt -o law.txt", "find . -name x -fprintf out %p", "cat law.txt | awk '{print > \"/tmp/x\"}'",
                         "grep x law.txt | sort --output=law.txt") if assay.gate(c) not in ("UNSAFE", "OFFREPO")]
    fire("assay.gate", "red team", "nine commands that write a file or start a program are all refused", not holes, holes)

    # 11. assay.paths_of | parser miss
    cases = {"wc -l < law.txt": ["law.txt"], "grep -c x -- law.txt": ["law.txt"], "grep -e x -e y law.txt": ["law.txt"], "cat a.txt b.txt | grep x": ["a.txt", "b.txt"], "awk -F: '{print $1}' law.txt": ["law.txt"]}
    wrong = {c: assay.paths_of(c)[0] for c, want in cases.items() if assay.paths_of(c)[0] != want}
    fire("assay.paths_of", "parser miss", "redirection, a bare --, repeated -e and several files all yield exactly the files read", not wrong, wrong)

    broke = [o for o in OUT if not o[3]]
    print(f"\n{len(OUT) - len(broke)} of {len(OUT)} sections held" + ("" if not broke else "; BROKE: " + ", ".join(o[0] for o in broke)))
    return 1 if broke else 0


if __name__ == "__main__":
    sys.exit(main())
