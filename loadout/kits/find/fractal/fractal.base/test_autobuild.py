"""Tests for the autobuild nerve: find, open, root and build answer from the graph on disk, or fail loudly.

Black-box: every case runs fractal.py as a subprocess, so the same tests run against any copy of it.
    python -I -B test_autobuild.py                      (tests the fractal.py beside this file)
    FRACTAL_PY=/path/to/other/fractal.py python -I -B test_autobuild.py
Standard library only.
"""

import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import unicodedata
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
FRACTAL = os.environ.get("FRACTAL_PY") or str(HERE / "fractal.py")
GRAPH, OUT = "graphify-out/graph.json", "graphify-out/fractal-cards.db"
LOG = "graphify-out/fractal-build.log"
BUSY = "graphify-out/.fractal-building"
SESSION = ("CLAUDE_PROJECT_DIR", "GHM_SUBAGENT", "GHM_START")   # what a session tells its hooks: a test says its own
SAYS = ".claude/fractal-says.json"
SYMBOL = "pkg/a.py#Thing7x3x1@L11"


def graph(extra=(), label="Thing7x3x1"):
    nodes = [{"id": "f1", "label": "a.py", "source_file": "pkg/a.py", "community_name": "Core parsing tools"},
             {"id": "s1", "label": label, "source_file": "pkg/a.py", "source_location": "L11", "_callable": True,
              "community_name": "Core parsing tools"},
             {"id": "f2", "label": "b.py", "source_file": "pkg/b.py", "community_name": "Core parsing tools"}]
    links = [{"source": "f1", "target": "s1", "relation": "contains"}]
    return json.dumps({"nodes": nodes + list(extra), "links": links, "built_at_commit": "abc"})


def new_symbol(name, line="L40"):
    return {"id": "late-" + name, "label": name, "source_file": "pkg/a.py", "source_location": line, "_callable": True}


def repo(text=None):
    folder = Path(tempfile.mkdtemp())
    (folder / "graphify-out").mkdir()
    if text is not None:
        (folder / GRAPH).write_text(text, encoding="utf-8")
    return folder


def graph_of(files):
    """files: {source_file: [(label, location), ...]}, written the way graphify writes them: a file node, then its symbols."""
    nodes, links = [], []
    for i, (path, syms) in enumerate(files.items()):
        nodes.append({"id": f"f{i}", "label": path.rsplit("/", 1)[-1], "source_file": path, "community_name": "Core parsing tools"})
        for j, (label, loc) in enumerate(syms):
            nodes.append({"id": f"s{i}_{j}", "label": label, "source_file": path, "source_location": loc, "_callable": True,
                          "community_name": "Core parsing tools"})
            links.append({"source": f"f{i}", "target": f"s{i}_{j}", "relation": "contains"})
    return json.dumps({"nodes": nodes, "links": links, "built_at_commit": "abc"}, ensure_ascii=False)


def run_py(code):
    return subprocess.run([sys.executable, "-I", "-B", "-c", code], capture_output=True, text=True, timeout=120)


def run(*args, stdin="", cwd=None):
    return subprocess.run([sys.executable, "-I", "-B", FRACTAL, *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", input=stdin, cwd=cwd)


class Autobuild(unittest.TestCase):

    def test_equal_mtime_edit_is_seen_by_find(self):
        # cp -p, tar x and rsync -t keep the old mtime on new content: the index must not be trusted on mtime alone
        folder = repo(graph())
        run("build", str(folder))
        before = (folder / GRAPH).stat()
        (folder / GRAPH).write_text(graph([new_symbol("BrandNewQzx")]), encoding="utf-8")
        os.utime(folder / GRAPH, ns=(before.st_atime_ns, before.st_mtime_ns))
        got = run("find", "BrandNewQzx", str(folder))
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn("pkg/a.py#BrandNewQzx@L40", got.stdout)

    def test_equal_mtime_edit_is_seen_by_open(self):
        folder = repo(graph())
        run("build", str(folder))
        before = (folder / GRAPH).stat()
        (folder / GRAPH).write_text(graph([new_symbol("BrandNewQzx")]), encoding="utf-8")
        os.utime(folder / GRAPH, ns=(before.st_atime_ns, before.st_mtime_ns))
        got = run("open", "pkg/a.py#BrandNewQzx@L40", str(folder))
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn("@ pkg/a.py#BrandNewQzx@L40  symbol", got.stdout)

    def test_same_size_rename_with_old_mtime_is_seen(self):
        # the same byte count and the same mtime: only the content tells the two graphs apart
        folder = repo(graph())
        run("build", str(folder))
        before = (folder / GRAPH).stat()
        (folder / GRAPH).write_text(graph(label="Thing7x3x9"), encoding="utf-8")
        self.assertEqual((folder / GRAPH).stat().st_size, before.st_size)
        os.utime(folder / GRAPH, ns=(before.st_atime_ns, before.st_mtime_ns))
        got = run("find", "Thing7x3x9", str(folder))
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn("pkg/a.py#Thing7x3x9@L11", got.stdout)
        self.assertNotIn("nothing.", got.stdout)

    def test_hook_says_cards_are_rebuilt_after_equal_mtime_edit(self):
        folder = repo(graph())
        run("build", str(folder))
        before = (folder / GRAPH).stat()
        (folder / GRAPH).write_text(graph([new_symbol("BrandNewQzx")]), encoding="utf-8")
        os.utime(folder / GRAPH, ns=(before.st_atime_ns, before.st_mtime_ns))
        got = start_hook_output({"cwd": str(folder), "source": "startup", "session_id": "t-equal-mtime"})
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn("being rebuilt", got.stdout)
        for _ in range(100):                               # the hook rebuilds in the background; wait for it before cleanup
            if "pkg/a.py#BrandNewQzx@L40" in run("find", "BrandNewQzx", str(folder)).stdout:
                break
            time.sleep(0.1)

    def test_deleted_graph_find_fails_loudly(self):
        # cards built from a graph.json that is then deleted must not answer as if the graph were still there
        folder = repo(graph())
        run("build", str(folder))
        (folder / GRAPH).unlink()
        got = run("find", "Thing7x3x1", str(folder))
        self.assertEqual(got.returncode, 2, got.stdout)
        self.assertNotIn(SYMBOL, got.stdout)
        self.assertIn(GRAPH, got.stdout + got.stderr)
        self.assertNotIn("Traceback", got.stderr)

    def test_deleted_graph_root_and_open_fail_loudly(self):
        folder = repo(graph())
        run("build", str(folder))
        (folder / GRAPH).unlink()
        root = run("root", str(folder))
        self.assertEqual(root.returncode, 2, root.stdout)
        self.assertNotIn("@ .", root.stdout)
        opened = run("open", SYMBOL, str(folder))
        self.assertEqual(opened.returncode, 2, opened.stdout)
        self.assertNotIn("@ " + SYMBOL, opened.stdout)

    def test_graph_restored_after_deletion_answers_again(self):
        folder = repo(graph())
        run("build", str(folder))
        (folder / GRAPH).unlink()
        self.assertEqual(run("find", "Thing7x3x1", str(folder)).returncode, 2)
        (folder / GRAPH).write_text(graph(), encoding="utf-8")
        got = run("find", "Thing7x3x1", str(folder))
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn(SYMBOL, got.stdout)

    def test_build_of_malformed_graph_is_one_line_exit_2(self):
        cases = {
            "a node that is not an object": {"nodes": ["x"], "links": []},
            "a source_file that is a number": {"nodes": [{"id": "a", "source_file": 5}], "links": []},
            "links that is a string": {"nodes": [{"id": "a", "source_file": "a.py"}], "links": "abc"},
            "a node with a source_file and no id": {"nodes": [{"source_file": "a.py"}], "links": []},
            "a link that is a number": {"nodes": [{"id": "a", "source_file": "a.py"}], "links": [1]},
        }
        for name, value in cases.items():
            with self.subTest(name=name):
                folder = repo(json.dumps(value))
                got = run("build", str(folder))
                self.assertEqual(got.returncode, 2, got.stderr)
                self.assertNotIn("Traceback", got.stderr)
                self.assertEqual(len(got.stderr.strip().splitlines()), 1, got.stderr)
                self.assertFalse((folder / OUT).exists())

    def test_find_of_malformed_graph_is_one_line_exit_2(self):
        folder = repo(json.dumps({"nodes": [{"id": "a", "source_file": "a.py"}], "links": "abc"}))
        got = run("find", "a", str(folder))
        self.assertEqual(got.returncode, 2, got.stdout)
        self.assertNotIn("Traceback", got.stderr)

    def test_newer_mtime_edit_still_rebuilds(self):
        folder = repo(graph())
        run("build", str(folder))
        (folder / GRAPH).write_text(graph([new_symbol("NewerQzx", "L41")]), encoding="utf-8")
        got = run("find", "NewerQzx", str(folder))
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn("pkg/a.py#NewerQzx@L41", got.stdout)

    def test_fresh_checkout_builds_then_answers(self):
        folder = repo(graph())
        got = run("find", "Thing7x3x1", str(folder))
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn(SYMBOL, got.stdout)
        self.assertTrue((folder / OUT).is_file())
        self.assertIn("built", got.stderr)

    def test_unchanged_graph_is_not_rebuilt(self):
        folder = repo(graph())
        run("build", str(folder))
        db = sqlite3.connect(folder / OUT)
        first = db.execute("select v from meta where k='built'").fetchone()
        db.close()
        got = run("find", "Thing7x3x1", str(folder))
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertNotIn("built", got.stderr)
        db = sqlite3.connect(folder / OUT)
        self.assertEqual(db.execute("select v from meta where k='built'").fetchone(), first)
        db.close()


class Breaks(unittest.TestCase):
    """One case per break the refuter reproduced on the code before round 2 (fixpass key fractal-query-autobuild)."""

    def test_non_ascii_folder_name_is_found(self):
        folder = repo(graph_of({"文档/解析.py": [("解析器", "L5")]}))
        got = run("find", "文档", str(folder))
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn("文档/", got.stdout)
        self.assertNotIn("nothing.", got.stdout)

    def test_non_ascii_word_in_a_file_name_is_found(self):
        folder = repo(graph_of({"src/naïve_parser.py": [("parse_naive", "L2")]}))
        got = run("find", "naïve", str(folder))
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn("src/naïve_parser.py", got.stdout)
        self.assertNotIn("nothing.", got.stdout)

    def test_like_wildcards_are_literal_in_open(self):
        folder = repo(graph())
        run("build", str(folder))
        for cid in ("%", "_"):
            with self.subTest(cid=cid):
                got = run("open", cid, str(folder))
                self.assertEqual(got.returncode, 2, got.stdout)
                self.assertNotIn("@ .", got.stdout)

    def test_like_wildcards_are_literal_in_find(self):
        folder = repo(graph())
        run("build", str(folder))
        got = run("find", "%", str(folder))
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertEqual(got.stdout.splitlines()[-1][:8], "nothing.", got.stdout)
        self.assertEqual(len(got.stdout.splitlines()), 2, got.stdout)

    def test_say_edit_without_graph_change_is_seen(self):
        # Max's words are card inputs too: a `say:` edit must reach the card while graph.json stays byte-identical
        folder = repo(graph())
        (folder / "fractal-vault").mkdir()
        note = folder / "fractal-vault" / "pkg.md"
        note.write_text("---\ncard: pkg/\nsay: money in, money out\n---\n# pkg/\n", encoding="utf-8")
        run("build", str(folder))
        note.write_text("---\ncard: pkg/\nsay: the parser is retired\n---\n# pkg/\n", encoding="utf-8")
        got = run("open", "pkg/", str(folder))
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn("= the parser is retired · ", got.stdout)
        self.assertNotIn("money in", got.stdout)

    def test_long_child_id_is_openable(self):
        # a 314-byte path with a long symbol name: the child's id was cut to 380 bytes, and open then said "no card"
        path = "/".join(["x" * 60] * 5) + "/handler.py"
        folder = repo(graph_of({path: [("dispatch_" + "r" * 70, "L10")]}))
        run("build", str(folder))
        card_out = run("open", "handler.py", str(folder))
        self.assertEqual(card_out.returncode, 0, card_out.stderr)
        children = [line[2:].split("\t")[0] for line in card_out.stdout.splitlines() if line.startswith("> ")]
        self.assertEqual(len(children), 1, card_out.stdout)
        self.assertTrue(children[0].endswith("@L10"), children[0])
        opened = run("open", children[0], str(folder))
        self.assertEqual(opened.returncode, 0, opened.stdout)
        self.assertIn("@ " + children[0] + "  symbol", opened.stdout)

    def test_find_without_words_is_a_usage_error_and_keeps_the_cards(self):
        folder = repo(graph())
        run("build", str(folder))
        (folder / GRAPH).write_text(graph([new_symbol("LaterQzx")]), encoding="utf-8")     # stale on purpose
        before = (folder / OUT).read_bytes()
        got = run("find", cwd=str(folder))
        self.assertEqual(got.returncode, 2, got.stderr)
        self.assertNotIn("Traceback", got.stderr)
        self.assertEqual((folder / OUT).read_bytes(), before)

    def test_budget_without_a_number_is_a_usage_error(self):
        folder = repo(graph())
        run("build", str(folder))
        for args in (["find", "Thing7x3x1", str(folder), "--budget"], ["find", "--budget", "lots", "Thing7x3x1", str(folder)]):
            with self.subTest(args=args):
                got = run(*args)
                self.assertEqual(got.returncode, 2, got.stderr)
                self.assertNotIn("Traceback", got.stderr)


class BreaksRound3(unittest.TestCase):
    """One case per break the refuter reproduced on round 2 (fixpass key fractal-query-autobuild, the r2 attacks).
    Each fails on the round-2 code and passes on this one."""

    def test_note_edited_and_restored_during_build_is_not_served_stale(self):
        # the round-2 break: a note edited while a build runs and put back before it ends. The cards kept the edited words
        # while the fingerprint matched the restored note, so every later open showed the edit with rc 0 and no rebuild.
        # The race is inside one build() call, so this case loads the builder in-process and injects the edit there:
        # the second read of the note (the first read is the fingerprint's) is the window.
        import importlib.util
        from unittest import mock
        spec = importlib.util.spec_from_file_location("fractal_under_test", FRACTAL)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        folder = repo(graph())
        (folder / "fractal-vault").mkdir()
        note = folder / "fractal-vault" / "pkg.md"
        original = "---\ncard: pkg/\nsay: money in\n---\n# pkg/\n".encode("utf-8")
        edited = original.replace(b"money in", b"GAMMA EDITED")
        note.write_bytes(original)
        reads = [0]

        def racing(read):
            def wrapped(self, *args, **kwargs):
                if self.name == note.name and self.parent.name == "fractal-vault":
                    reads[0] += 1
                    if reads[0] == 2:
                        with open(self, "wb") as handle:
                            handle.write(edited)              # edited mid-build
                        body = read(self, *args, **kwargs)
                        with open(self, "wb") as handle:
                            handle.write(original)            # and put back before the build ends
                        return body
                return read(self, *args, **kwargs)
            return wrapped

        with mock.patch.object(Path, "read_bytes", racing(Path.read_bytes)), \
                mock.patch.object(Path, "read_text", racing(Path.read_text)):
            module.build(folder)
        self.assertEqual(note.read_bytes(), original)
        got = run("open", "pkg/", str(folder))
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn("= money in · ", got.stdout)
        self.assertNotIn("GAMMA", got.stdout)

    def test_cut_short_or_torn_cards_are_rebuilt_not_served(self):
        # the round-2 break: a cards file cut short (or with one 4 KB page zeroed) kept its meta row, so the fingerprint
        # matched and the answer came from the damaged file: a traceback on a missing card row, sqlite3.DatabaseError on
        # open, or a card whose text was zero-filled past the cut. Every damaged file must now be rebuilt before it is read,
        # and the answer must be the clean one. The fixture is large enough that a cut near the end lands in card text.
        files = {f"pkg{d}/mod{f}.py": [(f"parse_ledger{d}{f}_{s}", "L3") for s in range(3)] for d in range(3) for f in range(4)}
        folder = repo(graph_of(files))
        run("build", str(folder))
        clean = (folder / OUT).read_bytes()
        queries = (("find", "parse_ledger"), ("find", "mod3"), ("open", "pkg1/"), ("open", "pkg2/mod1.py"))
        expected = {args: run(*args, str(folder)).stdout for args in queries}
        damaged = {f"cut at {cut} of {len(clean)} bytes": clean[:cut]
                   for cut in (len(clean) // 2, len(clean) * 9 // 10, len(clean) - 460, len(clean) - 1)}
        for page in range(-(-len(clean) // 4096)):
            torn = bytearray(clean)
            torn[page * 4096:(page + 1) * 4096] = b"\0" * len(torn[page * 4096:(page + 1) * 4096])
            damaged[f"page {page} zeroed"] = bytes(torn)
        for name, content in damaged.items():
            for args in queries:
                with self.subTest(case=name, query=args[1]):
                    (folder / OUT).write_bytes(content)
                    got = run(*args, str(folder))
                    self.assertEqual(got.returncode, 0, got.stderr)
                    self.assertNotIn("Traceback", got.stderr)
                    self.assertIn("built", got.stderr)
                    self.assertEqual(got.stdout, expected[args])

    def test_cards_from_another_builder_are_rebuilt(self):
        # the round-2 break: cards written by an older builder were served by the current one with no rebuild, because
        # the freshness key was graph.json and the notes only. Here the older builder is this file with FAN=3.
        source = Path(FRACTAL).read_text(encoding="utf-8")
        older = source.replace("CAP, FAN, TIES = 1200, 12, 5", "CAP, FAN, TIES = 1200, 3, 5")
        self.assertNotEqual(older, source)
        older_dir = Path(tempfile.mkdtemp())
        (older_dir / "fractal.py").write_text(older, encoding="utf-8")
        files = {f"pkg/{name}.py": [(f"{name}_one", "L1")] for name in ("a", "b", "c", "d")}
        folder = repo(graph_of(files))
        built = subprocess.run([sys.executable, "-I", "-B", str(older_dir / "fractal.py"), "build", str(folder)],
                               capture_output=True, text=True)
        self.assertEqual(built.returncode, 0, built.stderr)
        served = run("open", "pkg/", str(folder))
        self.assertEqual(served.returncode, 0, served.stderr)
        self.assertIn("built", served.stderr)
        clean_repo = repo(graph_of(files))
        run("build", str(clean_repo))
        self.assertEqual(served.stdout, run("open", "pkg/", str(clean_repo)).stdout)

    def test_unknown_verb_is_a_usage_error(self):
        # an unknown verb once answered from the cards with no freshness check
        folder = repo(graph())
        run("build", str(folder))
        (folder / GRAPH).write_text(graph([new_symbol("LaterQzx")]), encoding="utf-8")       # stale on purpose
        got = run("search", "LaterQzx", str(folder))
        self.assertEqual(got.returncode, 2, got.stdout)
        self.assertNotIn("LaterQzx", got.stdout)


def start_hook_output(payload: dict, script=None, env=None):
    """The SessionStart hook as Claude Code runs it: `python -S -B <script> hook`, the JSON on stdin, UTF-8."""
    env = {k: v for k, v in os.environ.items() if k not in SESSION} if env is None else env
    return subprocess.run([sys.executable, "-S", "-B", script or FRACTAL, "hook"], text=True, encoding="utf-8", errors="replace",
                          input=json.dumps(payload, ensure_ascii=False), capture_output=True, env=env)


# the whole root card at start (GHM_START=full): the short start card leaves off the `=` gist and the small children,
# and two cases below read those from the first start
FULL_START = {**{k: v for k, v in os.environ.items() if k not in SESSION}, "GHM_START": "full"}


class BreaksRound4(unittest.TestCase):
    """One case per break the round-3 refuter reproduced (fixpass key fractal-query-autobuild, refute-autobuild-r3).
    Each fails on the round-3 code and passes on this one."""

    def test_decomposed_file_name_is_found_and_opened_by_either_spelling(self):
        # macOS hands names back decomposed (NFD). The card and the word index held the NFD spelling, so a composed query
        # found nothing with exit 0, and a composed id was refused. Both spellings must work, for find and for open.
        decomposed = unicodedata.normalize("NFD", "src/naïve_parser.py")
        folder = repo(graph_of({decomposed: [("parse_naive", "L2")]}))
        for query in (unicodedata.normalize("NFC", "naïve"), unicodedata.normalize("NFD", "naïve")):
            with self.subTest(find=unicodedata.normalize("NFC", query)):
                got = run("find", query, str(folder))
                self.assertEqual(got.returncode, 0, got.stderr)
                self.assertNotIn("nothing.", got.stdout)
                self.assertIn("src/naïve_parser.py", unicodedata.normalize("NFC", got.stdout))
        for cid in (unicodedata.normalize("NFC", decomposed), decomposed):
            with self.subTest(open=unicodedata.normalize("NFC", cid)):
                got = run("open", cid, str(folder))
                self.assertEqual(got.returncode, 0, got.stdout + got.stderr)
                self.assertIn("@ src/naïve_parser.py  file", unicodedata.normalize("NFC", got.stdout))

    def test_hook_reads_utf8_stdin_under_a_legacy_code_page(self):
        # Claude Code writes the hook's JSON as UTF-8 with the raw path in "cwd". Read with cp1252 or cp936 the path is
        # mojibake: no repo, no output, exit 0. This runs the hook as the installed command does, without -I.
        base = Path(tempfile.mkdtemp()) / "José proj"
        (base / "graphify-out").mkdir(parents=True)
        (base / GRAPH).write_text(graph(), encoding="utf-8")
        run("build", str(base))
        for encoding in ("cp1252", "cp936"):
            with self.subTest(encoding=encoding):
                got = subprocess.run([sys.executable, "-S", "-B", FRACTAL, "hook"], capture_output=True,
                                     input=json.dumps({"cwd": str(base), "source": "startup", "session_id": "t-" + encoding},
                                                      ensure_ascii=False).encode("utf-8"),
                                     env={**{k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"},
                                          "PYTHONIOENCODING": encoding})
                self.assertEqual(got.returncode, 0, got.stderr)
                self.assertIn("@ .  ", got.stdout.decode("utf-8", "replace"))

    def test_hook_from_a_subfolder_finds_the_root_cards(self):
        # the hook keyed the repo on the JSON cwd: a session cd'ed into src/ got no output and exit 0, cards at the root
        folder = repo(graph())
        (folder / "src").mkdir()
        run("build", str(folder))
        got = start_hook_output({"cwd": str(folder / "src"), "source": "startup", "session_id": "t-sub"})
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn("@ .  ", got.stdout)

    def test_help_line_names_a_command_that_runs_from_a_subfolder(self):
        # the help line named .claude/hooks/fractal.py relative to the repo root: from src/ it was "can't open file", exit 2.
        # A session started at the root keeps the short relative path (master's start byte cut); one started in src/ gets
        # the whole path, and that is the one run here.
        folder = repo(graph())
        (folder / ".claude" / "hooks").mkdir(parents=True)
        (folder / "src").mkdir()
        (folder / ".claude" / "hooks" / "fractal.py").write_text(Path(FRACTAL).read_text(encoding="utf-8"), encoding="utf-8")
        run("build", str(folder))
        got = start_hook_output({"cwd": str(folder / "src"), "source": "startup", "session_id": "t-help"},
                       script=str(folder / ".claude" / "hooks" / "fractal.py"))
        self.assertEqual(got.returncode, 0, got.stderr)
        shown = re.search(r'python "([^"]+)" find', got.stdout)
        self.assertIsNotNone(shown, got.stdout)
        ran = subprocess.run([sys.executable, "-I", "-B", shown.group(1), "find", "Thing7x3x1"], cwd=str(folder / "src"),
                             capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(ran.returncode, 0, ran.stderr)
        self.assertIn(SYMBOL, ran.stdout)

    def test_find_without_a_folder_from_a_subfolder_finds_the_root_cards(self):
        # with no folder named, find used the subfolder itself: "no graphify-out/fractal-cards.db here", exit 2
        folder = repo(graph())
        (folder / "src").mkdir()
        run("build", str(folder))
        got = run("find", "Thing7x3x1", cwd=str(folder / "src"))
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn(SYMBOL, got.stdout)

    def test_python_without_sqlite3_fails_in_one_line_and_the_hook_costs_nothing(self):
        # the module-level import sat outside every try: no sqlite3 meant a traceback from the start hook, exit 1
        code = ("import sys; f = sys.argv[1]; sys.modules['sqlite3'] = None; sys.argv = [f] + sys.argv[2:]; "
                "import runpy; runpy.run_path(f, run_name='__main__')")

        def bare(*args, stdin=""):
            return subprocess.run([sys.executable, "-S", "-B", "-c", code, FRACTAL, *args], capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", input=stdin)
        folder = repo(graph())
        hook = bare("hook", stdin=json.dumps({"cwd": str(folder)}))
        self.assertEqual(hook.returncode, 0, hook.stderr)
        self.assertNotIn("Traceback", hook.stderr)
        self.assertIn("sqlite3", hook.stdout)
        found = bare("find", "Thing7x3x1", str(folder))
        self.assertEqual(found.returncode, 2, found.stdout)
        self.assertNotIn("Traceback", found.stderr)
        self.assertIn("sqlite3", found.stderr)

    def test_graph_with_a_byte_order_mark_builds_and_is_found(self):
        # Windows tools write a UTF-8 BOM: the build failed ("Unexpected UTF-8 BOM") and the hook said "in a minute" each session
        folder = repo("﻿" + graph())
        got = run("find", "Thing7x3x1", str(folder))
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn(SYMBOL, got.stdout)

    def test_a_background_build_that_fails_is_said_by_the_next_session(self):
        # the first session started a build that failed, its complaint went to DEVNULL, and every session said "in a minute"
        folder = repo('{"nodes": [}')
        first = start_hook_output({"cwd": str(folder), "source": "startup", "session_id": "t-fail-1"})
        self.assertEqual(first.returncode, 0, first.stderr)
        for _ in range(150):                                  # the build runs in the background: wait for its complaint
            if (folder / LOG).is_file() and (folder / LOG).read_text(encoding="utf-8").strip():
                break
            time.sleep(0.1)
        second = start_hook_output({"cwd": str(folder), "source": "startup", "session_id": "t-fail-2"})
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertIn("could not be built", second.stdout)
        self.assertNotIn("in a minute", second.stdout)

    def test_install_hook_runs_with_only_python3_on_the_path(self):
        # install wrote `python -S -B ...`: with only python3 on PATH the hook was "python: not found", exit 127, no card
        folder = repo(graph())
        run("build", str(folder))
        installed = subprocess.run([sys.executable, "-I", "-B", str(HERE / "install.py"), str(folder)], capture_output=True,
                                   text=True, encoding="utf-8", errors="replace")
        self.assertEqual(installed.returncode, 0, installed.stderr)
        settings = json.loads((folder / ".claude" / "settings.json").read_text(encoding="utf-8"))
        commands = [h["command"] for g in settings["hooks"]["SessionStart"] for h in g["hooks"] if "fractal.py" in h["command"]]
        self.assertEqual(len(commands), 1, commands)
        bindir = Path(tempfile.mkdtemp())
        (bindir / "python3").symlink_to(sys.executable)
        got = subprocess.run(["/bin/sh", "-c", commands[0]], text=True, encoding="utf-8", errors="replace",
                             input=json.dumps({"cwd": str(folder), "source": "startup", "session_id": "t-py3"}),
                             capture_output=True, env={"PATH": str(bindir), "CLAUDE_PROJECT_DIR": str(folder)})
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn("@ .  ", got.stdout)

    def test_install_twice_leaves_one_hook_and_rewrites_an_old_one(self):
        folder = repo(graph())
        (folder / ".claude").mkdir()
        old = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/fractal.py" hook'
        (folder / ".claude" / "settings.json").write_text(json.dumps(
            {"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": old}]}]}}), encoding="utf-8")
        for _ in range(2):
            installed = subprocess.run([sys.executable, "-I", "-B", str(HERE / "install.py"), str(folder)], capture_output=True,
                                       text=True, encoding="utf-8", errors="replace")
            self.assertEqual(installed.returncode, 0, installed.stderr)
        settings = json.loads((folder / ".claude" / "settings.json").read_text(encoding="utf-8"))
        commands = [h["command"] for g in settings["hooks"]["SessionStart"] for h in g["hooks"] if "fractal.py" in h["command"]]
        self.assertEqual(len(commands), 1, commands)
        self.assertIn("command -v python3", commands[0])

    def test_install_refuses_when_no_python_is_on_the_path(self):
        folder = repo(graph())
        installed = subprocess.run([sys.executable, "-I", "-B", str(HERE / "install.py"), str(folder)], capture_output=True,
                                   text=True, encoding="utf-8", errors="replace", env={"PATH": str(Path(tempfile.mkdtemp()))})
        self.assertNotEqual(installed.returncode, 0)
        self.assertIn("REFUSED", installed.stderr)
        self.assertFalse((folder / ".claude").exists())


class BreaksRound5(unittest.TestCase):
    """One case per break the round-4 refuter reproduced (fixpass key fractal-query-autobuild, refute-autobuild-r4).
    Each fails on the round-4 code and passes on this one."""

    def test_new_project_inside_a_repo_with_a_graph_is_not_answered_from_the_repo(self):
        # a project with its own files and no graph, under a folder that has one: the enclosing repo's cards answered for it
        outer = repo(graph_of({"billing/ledger.py": [("post_entry", "L1")]}))
        project = outer / "newproject"
        (project / "src").mkdir(parents=True)
        (project / "src" / "app.py").write_text("print('hi')\n", encoding="utf-8")
        got = start_hook_output({"cwd": str(project), "source": "startup", "session_id": "t5-outer"})
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertEqual(got.stdout.strip(), "", got.stdout)
        found = run("find", "post_entry", cwd=str(project / "src"))
        self.assertEqual(found.returncode, 2, found.stdout)
        self.assertNotIn("post_entry", found.stdout)
        time.sleep(1.5)                                    # the old code started a background build in the outer repo
        self.assertFalse((outer / OUT).exists())

    def test_subfolder_whose_files_the_repo_graph_lists_still_finds_the_repo_cards(self):
        folder = repo(graph_of({"src/app.py": [("parse_app", "L1")]}))
        (folder / "src").mkdir()
        run("build", str(folder))
        got = run("find", "parse_app", cwd=str(folder / "src"))
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn("src/app.py#parse_app@L1", got.stdout)

    def test_a_failed_build_is_not_reported_after_a_later_build_succeeded(self):
        # the first session's background build failed; a manual find then built the cards; the next stale start must not
        # say "the last rebuild failed" about the old error
        folder = repo('{"nodes": [}')
        start_hook_output({"cwd": str(folder), "source": "startup", "session_id": "t5-log-1"})
        for _ in range(150):
            if (folder / LOG).is_file() and (folder / LOG).read_text(encoding="utf-8").strip():
                break
            time.sleep(0.1)
        (folder / GRAPH).write_text(graph(), encoding="utf-8")
        self.assertEqual(run("find", "Thing7x3x1", str(folder)).returncode, 0)
        (folder / GRAPH).write_text(graph([new_symbol("BrandNewQzx")]), encoding="utf-8")
        got = start_hook_output({"cwd": str(folder), "source": "startup", "session_id": "t5-log-2"})
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn("being rebuilt", got.stdout)
        self.assertNotIn("the last rebuild failed", got.stdout)
        for _ in range(100):                               # the rebuild runs in the background: wait before cleanup
            if "pkg/a.py#BrandNewQzx@L40" in run("find", "BrandNewQzx", str(folder)).stdout:
                break
            time.sleep(0.1)

    def test_log_that_cannot_be_written_is_said_and_the_card_is_still_printed(self):
        # the rebuild's log could not be opened: the hook printed nothing and exited 0, so the session got no card and no notice
        folder = repo(graph())
        run("build", str(folder))
        (folder / GRAPH).write_text(graph([new_symbol("BrandNewQzx")]), encoding="utf-8")
        (folder / LOG).unlink(missing_ok=True)
        (folder / LOG).mkdir()                             # a folder where the log file should be
        got = start_hook_output({"cwd": str(folder), "source": "startup", "session_id": "t5-log-dir"})
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn("@ .  ", got.stdout)
        self.assertIn("cannot be written", got.stdout)
        self.assertNotIn("cards are being rebuilt", got.stdout)

    def stale(self):
        """(folder, its cards, a process that runs): cards built, then the graph changed, so the next start finds them stale."""
        folder = repo(graph())
        run("build", str(folder))
        (folder / GRAPH).write_text(graph([new_symbol("BrandNewQzx")]), encoding="utf-8")
        alive = subprocess.Popen([sys.executable, "-S", "-c", "import time; time.sleep(120)"])
        self.addCleanup(alive.wait)
        self.addCleanup(alive.kill)
        return folder, (folder / OUT).read_bytes(), alive

    def rebuilt(self, folder, cards):
        """Wait for the background build a start began: it ends, takes its mark away, and the new symbol is found."""
        for _ in range(150):
            if not (folder / BUSY).exists() and (folder / OUT).read_bytes() != cards:
                break
            time.sleep(0.1)
        self.assertFalse((folder / BUSY).exists(), "a build that ended left its mark")
        self.assertNotEqual((folder / OUT).read_bytes(), cards, "no build ran")
        self.assertIn("pkg/a.py#BrandNewQzx@L40", run("find", "BrandNewQzx", str(folder)).stdout)

    def test_a_start_while_a_build_is_under_way_starts_no_second_build(self):
        # 2026-12-31: every start that found the cards stale began a build of its own, with nothing to say one was running.
        # Five at once over brain's 27,000 files (400 MB each) did not end on a 4 GB PC.
        folder, cards, alive = self.stale()
        mark = folder / BUSY
        mark.write_text(f"{alive.pid} theirs\n", encoding="utf-8")       # a build is under way: its mark names a process that runs
        seen = (mark.read_bytes(), mark.stat().st_mtime_ns)
        for session in ("t-one-build-1", "t-one-build-2"):
            got = start_hook_output({"cwd": str(folder), "source": "startup", "session_id": session})
            self.assertEqual(got.returncode, 0, got.stderr)
            self.assertIn("cards are being rebuilt", got.stdout)
            # a start that begins a build writes the mark anew, with its own word: the mark untouched is no build begun
            self.assertEqual((mark.read_bytes(), mark.stat().st_mtime_ns), seen, "a second build began beside the one under way")
        for _ in range(30):                                # a hook that never looks at the mark has built by now
            if (folder / OUT).read_bytes() != cards:
                break
            time.sleep(0.1)
        self.assertEqual((folder / OUT).read_bytes(), cards, "a build ran beside the one under way")

    def test_a_build_that_was_killed_holds_no_later_build_off(self):
        # the first one-build rule went by the mark's age alone: a build that was killed (a shutdown, the sync's two
        # minutes) held every rebuild off for half an hour, where a start used to rebuild at once
        folder, cards, alive = self.stale()
        alive.kill()
        alive.wait()
        (folder / BUSY).write_text(f"{alive.pid} theirs\n", encoding="utf-8")   # the mark of a build that is gone
        got = start_hook_output({"cwd": str(folder), "source": "startup", "session_id": "t-killed"})
        self.assertIn("cards are being rebuilt", got.stdout)
        self.rebuilt(folder, cards)

    def test_a_build_that_runs_past_the_limit_is_taken_over(self):
        folder, cards, alive = self.stale()
        mark = folder / BUSY
        mark.write_text(f"{alive.pid} theirs\n", encoding="utf-8")
        long_ago = time.time() - 3600
        os.utime(mark, (long_ago, long_ago))               # an hour on, that process still runs: stuck, or not a build at all
        got = start_hook_output({"cwd": str(folder), "source": "startup", "session_id": "t-stuck"})
        self.assertIn("cards are being rebuilt", got.stdout)
        self.rebuilt(folder, cards)

    def test_a_build_by_hand_leaves_the_background_builds_mark(self):
        # only the build a mark names takes it away: a find that builds for itself and ends first must not free it
        folder, cards, alive = self.stale()
        mark = folder / BUSY
        mark.write_text(f"{alive.pid} theirs\n", encoding="utf-8")
        self.assertIn("pkg/a.py#BrandNewQzx@L40", run("find", "BrandNewQzx", str(folder)).stdout)
        self.assertEqual(run("build", str(folder)).returncode, 0)
        self.assertEqual(mark.read_text(encoding="utf-8"), f"{alive.pid} theirs\n")

    def test_a_build_mark_that_is_a_folder_is_said_and_the_card_is_still_printed(self):
        folder, cards, alive = self.stale()
        (folder / BUSY).mkdir()                            # a folder where the mark of a running build goes
        got = start_hook_output({"cwd": str(folder), "source": "startup", "session_id": "t-mark-dir"})
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn("@ .  ", got.stdout)
        self.assertIn("is not a file", got.stdout)
        self.assertNotIn("cards are being rebuilt", got.stdout)
        self.assertEqual((folder / OUT).read_bytes(), cards)
        self.assertEqual(run("find", "BrandNewQzx", str(folder)).returncode, 0)      # a find still builds and answers

    def test_a_stopped_builds_half_written_cards_file_is_swept_away_once_old(self):
        # a build stopped mid-way left `fractal-cards.db.<pid>-<number>.new` (42 MB) and its journal in brain for ever
        folder = repo(graph())
        old, young = folder / (OUT + ".11-22.new"), folder / (OUT + ".33-44.new")
        journal = old.with_name(old.name + "-journal")
        for left in (old, journal, young):
            left.parent.mkdir(exist_ok=True)
            left.write_bytes(b"half a cards file")
        long_ago = time.time() - 3600
        for left in (old, journal):
            os.utime(left, (long_ago, long_ago))
        self.assertEqual(run("build", str(folder)).returncode, 0)
        self.assertFalse(old.exists() or journal.exists(), "an old half-written cards file was left")
        self.assertTrue(young.exists(), "a file another build may still be writing was swept away")

    def test_selftest_keeps_to_its_own_folders_when_the_session_names_a_project(self):
        # upstreamGHM ran each copy's selftest with CLAUDE_PROJECT_DIR naming the workspace, and the start hook asks that
        # folder before the one its event names: the selftest's starts read the workspace's cards, wrote its told file
        # and began rebuilds of it (2026-12-31)
        folder = repo(graph())
        run("build", str(folder))
        held = lambda: sorted((p.name, p.read_bytes()) for p in (folder / "graphify-out").iterdir())  # noqa: E731
        before = held()
        got = subprocess.run([sys.executable, "-S", "-B", FRACTAL, "--selftest"], capture_output=True, text=True, encoding="utf-8",
                             errors="replace", cwd=folder, env={**os.environ, "CLAUDE_PROJECT_DIR": str(folder)})
        self.assertEqual(got.returncode, 0, got.stdout + got.stderr)
        self.assertEqual([name for name, _ in held()], [name for name, _ in before])
        self.assertEqual(held(), before, "the selftest changed a file of the session's project")

    def test_kept_words_file_with_a_typo_fails_loudly_and_a_valid_one_is_used(self):
        # a trailing comma silently dropped every kept word from the cards; a null value was written onto the card as "None"
        folder = repo(graph_of({"pkg/ledger.py": [("ledger_entry", "L1")]}))
        (folder / ".claude").mkdir()
        for name, text in (("trailing comma", '{"pkg/": "money in, money out",}'), ("null value", '{"pkg/": null}')):
            with self.subTest(name=name):
                (folder / SAYS).write_text(text, encoding="utf-8")
                got = run("open", "pkg/", str(folder))
                self.assertEqual(got.returncode, 2, got.stdout)
                self.assertNotIn("Traceback", got.stderr)
                self.assertIn(SAYS, got.stderr)
                self.assertNotIn("None", got.stdout)
        (folder / SAYS).write_text('{"pkg/": "money in, money out"}', encoding="utf-8")
        got = run("open", "pkg/", str(folder))
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn("= money in, money out · ledger.py", got.stdout)

    def test_devanagari_word_that_no_file_has_matches_nothing(self):
        # the word split into letters (\w drops combining marks) and matched any file with one of those letters
        folder = repo(graph_of({"नमस्ते/दोस्त.py": [("greet_friend", "L1")], "कमल/फूल.py": [("pick_flower", "L1")]}))
        for query in ("कुछ", "हिन्दी"):
            with self.subTest(query=query):
                got = run("find", query, str(folder))
                self.assertEqual(got.returncode, 0, got.stderr)
                self.assertIn("nothing.", got.stdout)
                self.assertNotIn("कमल", got.stdout)
                self.assertNotIn("नमस्ते", got.stdout)
        got = run("find", "नमस्ते", str(folder))
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn("नमस्ते/दोस्त.py", got.stdout)


class BreaksRound6(unittest.TestCase):
    """One case per break the round-5 refuter reproduced (fixpass key fractal-query-autobuild, the round-6 list), and the
    malformed-node gap. Each break fails on the round-5 code and passes on this one; the gap case passed already and is
    pinned here so it stays that way."""

    def cards_of(self, folder):
        db = sqlite3.connect(folder / OUT)
        try:
            return dict(db.execute("select id, text from cards").fetchall())
        finally:
            db.close()

    def test_a_hash_in_a_file_name_and_in_a_symbol_name_give_two_cards(self):
        # the file src/a#b.py with symbol c, and the file src/a with symbol b.py#c, both at L1: they had one id, so a card
        # was lost and open answered with the other symbol's card and exit 0
        folder = repo(graph_of({"src/a#b.py": [("c", "L1")], "src/a": [("b.py#c", "L1")]}))
        built = run("build", str(folder))
        self.assertEqual(built.returncode, 0, built.stderr)
        cards = self.cards_of(folder)
        self.assertEqual(len(cards), 7, sorted(cards))           # 2 files, 2 symbols, src/, the root and the sibling repos
        self.assertIn("src/a%23b.py#c@L1", cards)
        self.assertIn("src/a#b.py%23c@L1", cards)
        file_card = run("open", "src/a%23b.py", str(folder))
        self.assertEqual(file_card.returncode, 0, file_card.stderr)
        self.assertIn("@ src/a%23b.py  file", file_card.stdout)
        mine = run("open", "src/a%23b.py#c@L1", str(folder))
        self.assertEqual(mine.returncode, 0, mine.stderr)
        self.assertIn("@ src/a%23b.py#c@L1  symbol", mine.stdout)
        self.assertIn("^ src/a%23b.py", mine.stdout.splitlines())
        theirs = run("open", "src/a#b.py%23c@L1", str(folder))
        self.assertEqual(theirs.returncode, 0, theirs.stderr)
        self.assertIn("@ src/a#b.py%23c@L1  symbol", theirs.stdout)
        self.assertIn("^ src/a", theirs.stdout.splitlines())

    def test_two_symbols_with_one_name_and_line_are_said_not_overwritten_silently(self):
        folder = repo(graph_of({"pkg/a.py": [("dup", "L5"), ("dup", "L5")]}))
        built = run("build", str(folder))
        self.assertEqual(built.returncode, 0, built.stderr)
        self.assertIn("pkg/a.py#dup@L5 is in graphify-out/graph.json twice", built.stderr)

    def test_kept_words_under_a_key_that_names_no_card_are_said_and_a_stray_space_is_forgiven(self):
        # {"src": ...} for the card src/ was silently never applied: exit 0 and no notice (round-6 break)
        folder = repo(graph_of({"src/a.py": [("run", "L1")]}))
        (folder / ".claude").mkdir()
        (folder / SAYS).write_text(json.dumps({"src": "owner words"}), encoding="utf-8")
        built = run("build", str(folder))
        self.assertEqual(built.returncode, 0, built.stderr)
        self.assertIn("kept words for 'src' match no card", built.stderr)
        self.assertIn("did you mean 'src/'", built.stderr)
        self.assertNotIn("owner words", self.cards_of(folder)["src/"])
        got = start_hook_output({"cwd": str(folder), "source": "startup", "session_id": "t6-kept"})
        self.assertIn("kept words for 'src'", got.stdout)
        (folder / SAYS).write_text(json.dumps({"src/ ": "owner words"}), encoding="utf-8")    # a stray space still names its card
        built = run("build", str(folder))
        self.assertEqual(built.returncode, 0, built.stderr)
        self.assertIn("owner words", self.cards_of(folder)["src/"])

    def test_a_told_record_that_cannot_be_written_still_shows_the_root_card(self):
        # graphify-out/.fractal-told as a folder: the hook died with an error and showed no card at any start (round-6 break)
        folder = repo(graph_of({"pkg/a.py": [("run", "L1")]}))
        run("build", str(folder))
        (folder / "graphify-out" / ".fractal-told").mkdir()
        got = start_hook_output({"cwd": str(folder), "source": "startup", "session_id": "t6-told"})
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn("@ .  ", got.stdout)
        self.assertIn("cannot be written", got.stdout)
        self.assertNotIn("could not start", got.stdout)

    def test_one_file_name_that_is_not_utf8_leaves_out_its_node_and_not_the_index(self):
        # a name held as a lone surrogate made build, find, open and root fail for the whole repo, and the message did not
        # name the file (round-6 break). The node is left out and named; the rest of the index answers.
        text = json.dumps(json.loads(graph_of({"pkg/ok.py": [("run_ok", "L1")], "pkg/bad\udc80.py": [("run_bad", "L1")]})))
        folder = repo(text)
        built = run("build", str(folder))
        self.assertEqual(built.returncode, 0, built.stderr)
        self.assertIn("udc80", built.stderr)
        self.assertNotIn("Traceback", built.stderr)
        found = run("find", "run_ok", str(folder))
        self.assertEqual(found.returncode, 0, found.stderr)
        self.assertIn("pkg/ok.py#run_ok@L1", found.stdout)
        root = run("root", str(folder))
        self.assertEqual(root.returncode, 0, root.stderr)
        self.assertIn("@ .  ", root.stdout)

    def test_build_on_malformed_nodes_is_one_line_and_exit_2(self):
        # the build verb printed a traceback for these; find, open and root already gave one line (round-6 gap 3, pinned)
        shapes = {
            "node not an object": {"nodes": [1, {"id": "a", "source_file": "x.py"}], "links": []},
            "source_file a number": {"nodes": [{"id": "a", "source_file": 5}], "links": []},
            "node without an id": {"nodes": [{"source_file": "x.py"}], "links": []},
            "links a string": {"nodes": [{"id": "a", "source_file": "x.py"}], "links": "abc"},
            "id a list": {"nodes": [{"id": ["q"], "source_file": "x.py"}], "links": []},
            "link source a list": {"nodes": [{"id": "a", "source_file": "x.py"}], "links": [{"source": ["q"], "target": "a"}]},
        }
        for name, doc in shapes.items():
            with self.subTest(name):
                folder = repo(json.dumps(doc))
                got = run("build", str(folder))
                self.assertEqual(got.returncode, 2, got.stdout + got.stderr)
                self.assertNotIn("Traceback", got.stderr)


class BreaksRound7(unittest.TestCase):
    """One case per break the round-2 refuter (of this nerve) reproduced: fixpass key fractal-query-autobuild, the
    round-7 list. Each fails on the code before this round and passes on this one. Silent wrong answers now answer
    correctly or fail loudly with the reason."""

    def say_file(self, folder, words_by_card):
        (folder / ".claude").mkdir(exist_ok=True)
        (folder / SAYS).write_text(json.dumps(words_by_card, ensure_ascii=False), encoding="utf-8")

    def test_kept_words_under_a_symbol_card_id_are_shown_and_found(self):
        # {"pkg/a.py#run@L1": ...} was built into nothing: build exit 0, find said nothing, open showed no words
        folder = repo(graph_of({"pkg/a.py": [("run", "L1")]}))
        self.say_file(folder, {"pkg/a.py#run@L1": "ZEBRA words"})
        built = run("build", str(folder))
        self.assertEqual(built.returncode, 0, built.stderr)
        self.assertEqual(built.stderr, "", built.stderr)
        found = run("find", "ZEBRA", str(folder))
        self.assertEqual(found.returncode, 0, found.stderr)
        self.assertIn("sym  pkg/a.py#run@L1", found.stdout)
        opened = run("open", "pkg/a.py#run@L1", str(folder))
        self.assertEqual(opened.returncode, 0, opened.stderr)
        self.assertIn("= ZEBRA words", opened.stdout)

    def test_two_spellings_of_one_key_fail_loudly_and_a_repeated_key_too(self):
        # {"src/a.py": FIRST, " src/a.py": SECOND} kept SECOND with exit 0 and no notice; so did a composed and a decomposed
        # spelling of one folder name, and a JSON object that writes one key twice (json keeps the last one silently)
        folder = repo(graph_of({"src/a.py": [("run", "L1")]}))
        cases = {
            "stray space": '{"src/a.py": "FIRSTWORDS", " src/a.py": "SECONDWORDS"}',
            "composed and decomposed": json.dumps({"café/": "A", "café/": "B"}, ensure_ascii=False),
            "a key written twice": '{"src/a.py": "FIRSTWORDS", "src/a.py": "SECONDWORDS"}',
        }
        for name, text in cases.items():
            with self.subTest(name):
                (folder / ".claude").mkdir(exist_ok=True)
                (folder / SAYS).write_text(text, encoding="utf-8")
                built = run("build", str(folder))
                self.assertEqual(built.returncode, 2, built.stdout + built.stderr)
                self.assertNotIn("Traceback", built.stderr)
                self.assertIn(SAYS, built.stderr)
                self.assertEqual(len(built.stderr.strip().splitlines()), 1, built.stderr)
                self.assertEqual(run("find", "run", str(folder)).returncode, 2)

    def test_two_notes_for_one_card_fail_loudly(self):
        folder = repo(graph_of({"pkg/a.py": [("run", "L1")]}))
        (folder / "fractal-vault").mkdir()
        (folder / "fractal-vault" / "one.md").write_text("---\ncard: pkg/a.py\nsay: FIRSTNOTE\n---\n", encoding="utf-8")
        (folder / "fractal-vault" / "two.md").write_text("---\ncard: pkg/a.py\nsay: SECONDNOTE\n---\n", encoding="utf-8")
        built = run("build", str(folder))
        self.assertEqual(built.returncode, 2, built.stdout + built.stderr)
        self.assertIn("both say what card 'pkg/a.py' holds", built.stderr)

    def test_a_note_whose_file_name_is_not_utf8_does_not_disable_the_index(self):
        # one vault note named with a byte that is not UTF-8 made build and find exit 2 and the start hook print no card
        if os.name != "posix":
            self.skipTest("the byte name is made on a POSIX file system")
        folder = repo(graph_of({"pkg/a.py": [("run", "L1")]}))
        (folder / "fractal-vault").mkdir()
        (folder / "fractal-vault" / "ok.md").write_text("---\ncard: pkg/a.py\nsay: OKWORDS\n---\n", encoding="utf-8")
        (folder / "fractal-vault" / os.fsdecode(b"bad\x80.md")).write_text("not a card\n", encoding="utf-8")
        built = run("build", str(folder))
        self.assertEqual(built.returncode, 0, built.stderr)
        found = run("find", "run", str(folder))
        self.assertEqual(found.returncode, 0, found.stderr)
        opened = run("open", "pkg/a.py", str(folder))
        self.assertIn("OKWORDS", opened.stdout)
        got = start_hook_output({"cwd": str(folder), "source": "startup", "session_id": "r7-bytes"})
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn("@ .  repo", got.stdout)
        self.assertNotIn("could not start", got.stdout)

    def test_words_under_a_name_with_a_percent_23_stay_on_that_literal_file(self):
        # the key "src/a%23b.py" is the raw name of the file with that literal name; it leaked onto a#b.py's card
        folder = repo(graph_of({"src/a#b.py": [("run", "L1")], "src/a%23b.py": [("walk", "L1")]}))
        self.say_file(folder, {"src/a%23b.py": "LITERALFILEWORDS"})
        built = run("build", str(folder))
        self.assertEqual(built.returncode, 0, built.stderr)
        literal = run("open", "src/a%2523b.py", str(folder))
        self.assertIn("LITERALFILEWORDS", literal.stdout)
        hashed = run("open", "src/a%23b.py", str(folder))
        self.assertIn("@ src/a%23b.py  file", hashed.stdout)
        self.assertNotIn("LITERALFILEWORDS", hashed.stdout)
        # and the raw name of a#b.py reaches only its own card
        self.say_file(folder, {"src/a#b.py": "HASHFILEWORDS"})
        built = run("build", str(folder))
        self.assertEqual(built.returncode, 0, built.stderr)
        self.assertIn("HASHFILEWORDS", run("open", "src/a%23b.py", str(folder)).stdout)
        self.assertNotIn("HASHFILEWORDS", run("open", "src/a%2523b.py", str(folder)).stdout)

    def test_prose_card_and_say_lines_are_not_read_as_directives(self):
        # a note with no frontmatter: its prose lines "card: ..." and "say: ..." are prose (the documented rule)
        # the prose note is for pkg/b.py alone, so no later note can overwrite what it wrongly sets
        folder = repo(graph_of({"pkg/a.py": [("run", "L1")], "pkg/b.py": [("walk", "L1")]}))
        (folder / "fractal-vault").mkdir()
        (folder / "fractal-vault" / "body.md").write_text("Meeting notes.\ncard: pkg/b.py\nsay: BODYLINEWORDS\nMore prose.",
                                                          encoding="utf-8")
        (folder / "fractal-vault" / "framed.md").write_text("---\ncard: pkg/a.py\nsay: FRAMEDWORDS\n---\nbody\n", encoding="utf-8")
        built = run("build", str(folder))
        self.assertEqual(built.returncode, 0, built.stderr)
        self.assertNotIn("BODYLINEWORDS", run("open", "pkg/b.py", str(folder)).stdout)
        self.assertIn("FRAMEDWORDS", run("open", "pkg/a.py", str(folder)).stdout)

    def test_frontmatter_that_never_closes_is_said_not_silently_dropped(self):
        folder = repo(graph_of({"pkg/a.py": [("run", "L1")]}))
        (folder / "fractal-vault").mkdir()
        (folder / "fractal-vault" / "open.md").write_text("---\ncard: pkg/a.py\nsay: UNCLOSEDWORDS\n# no closing line\n",
                                                          encoding="utf-8")
        built = run("build", str(folder))
        self.assertEqual(built.returncode, 0, built.stderr)
        self.assertIn("never closes", built.stderr)
        self.assertNotIn("UNCLOSEDWORDS", run("open", "pkg/a.py", str(folder)).stdout)

    def test_arguments_that_are_not_utf8_are_one_line_exit_2(self):
        # find and open with bytes that are not UTF-8 gave a traceback and exit 1 (pre-existing); the docstring promises exit 2
        folder = repo(graph_of({"pkg/a.py": [("run", "L1")]}))
        self.assertEqual(run("build", str(folder)).returncode, 0)
        for verb, arg in (("find", "\udcff\udcfe"), ("open", "pkg/\udcff.py")):
            with self.subTest(verb):
                got = run(verb, arg, str(folder))
                self.assertEqual(got.returncode, 2, got.stdout + got.stderr)
                self.assertNotIn("Traceback", got.stderr)
                self.assertEqual(len(got.stderr.strip().splitlines()), 1, got.stderr)


class BreaksRound8(unittest.TestCase):
    """One case per break the round-7 refuter reproduced (fixpass key fractal-query-autobuild, refute-autobuild-r7).
    Each fails on the round-7 code and passes on this one."""

    def test_resume_after_graph_change_does_not_say_the_root_card_still_holds(self):
        # the round-7 break: a session resumed after graph.json gained a file. The resume line said "the root card above
        # still holds" with no stale note, so the session kept a root card that listed pkg/ only, while find and root knew lib/.
        folder = repo(graph())
        self.addCleanup(shutil.rmtree, folder, True)
        run("build", str(folder))
        first = start_hook_output({"cwd": str(folder), "source": "startup", "session_id": "t8-graph-1"}, env=FULL_START)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertIn("= pkg", first.stdout)
        d = json.loads((folder / GRAPH).read_text(encoding="utf-8"))
        d["nodes"].append({"id": "f9", "label": "new.py", "source_file": "lib/new.py", "community_name": "Core parsing tools"})
        (folder / GRAPH).write_text(json.dumps(d), encoding="utf-8")
        time.sleep(0.3)
        resumed = start_hook_output({"cwd": str(folder), "source": "resume", "session_id": "t8-graph-1"})
        self.assertEqual(resumed.returncode, 0, resumed.stderr)
        self.assertNotIn("still holds", resumed.stdout)
        self.assertIn("OUT OF DATE", resumed.stdout)
        self.assertIn(" root` for the current root card", resumed.stdout)     # the command that answers with the new root card
        now = run("root", str(folder))
        self.assertEqual(now.returncode, 0, now.stderr)
        self.assertIn("= pkg, lib", now.stdout)
        self.assertIn("lib/\t1\tnew.py", now.stdout)

    def test_resume_after_note_edit_says_the_root_card_is_out_of_date(self):
        # the same break with Max's note as the change: a vault note's `say:` edited while graph.json stays byte-identical
        folder = repo(graph())
        self.addCleanup(shutil.rmtree, folder, True)
        (folder / "fractal-vault").mkdir()
        note = folder / "fractal-vault" / "pkg.md"
        note.write_text("---\ncard: pkg/\nsay: money in, money out\n---\n# pkg/\n", encoding="utf-8")
        run("build", str(folder))
        first = start_hook_output({"cwd": str(folder), "source": "startup", "session_id": "t8-say-1"}, env=FULL_START)     # shows the card, records the session
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertIn("money in, money out", first.stdout)
        note.write_text("---\ncard: pkg/\nsay: the parser is retired\n---\n# pkg/\n", encoding="utf-8")
        resumed = start_hook_output({"cwd": str(folder), "source": "resume", "session_id": "t8-say-1"})
        self.assertEqual(resumed.returncode, 0, resumed.stderr)
        self.assertNotIn("still holds", resumed.stdout)
        self.assertIn("OUT OF DATE", resumed.stdout)

    def test_resume_with_nothing_changed_still_gives_the_one_line(self):
        # the saving the resume line exists for must survive the fix: an unchanged index, a resumed session, no card again
        folder = repo(graph())
        self.addCleanup(shutil.rmtree, folder, True)
        run("build", str(folder))
        first = start_hook_output({"cwd": str(folder), "source": "startup", "session_id": "t8-same-1"})
        self.assertEqual(first.returncode, 0, first.stderr)
        resumed = start_hook_output({"cwd": str(folder), "source": "resume", "session_id": "t8-same-1"})
        self.assertEqual(resumed.returncode, 0, resumed.stderr)
        self.assertIn("still holds", resumed.stdout)
        self.assertNotIn("OUT OF DATE", resumed.stdout)
        self.assertNotIn("@ .", resumed.stdout)


class BreaksRound9(unittest.TestCase):
    """One case per break the round-8 refuter reproduced (fixpass key fractal-query-autobuild, the round-8 list). Each
    fails on the code before this round and passes on this one. A silent wrong answer now answers correctly or fails
    loudly with the reason."""

    def fresh(self, nodes, links=()):
        folder = repo(json.dumps({"nodes": nodes, "links": list(links), "built_at_commit": "abc"}, ensure_ascii=False))
        self.addCleanup(shutil.rmtree, folder, True)
        return folder

    def test_non_utf8_note_name_disables_neither_build_nor_find_nor_the_hook(self):
        # the raw name (\udc80) reached the warning and the sqlite insert: build, find and hook all failed (exit 2)
        if os.name != "posix":
            self.skipTest("the byte name is made on a POSIX file system")
        folder = self.fresh([{"id": "s1", "label": "run", "source_file": "pkg/a.py", "source_location": "L1", "_callable": True}])
        (folder / "fractal-vault").mkdir()
        (folder / "fractal-vault" / "ok.md").write_text("---\ncard: pkg/a.py\nsay: OKWORDS\n---\n", encoding="utf-8")
        (folder / "fractal-vault" / os.fsdecode(b"bad\x80.md")).write_bytes(b"---\ncard: pkg/a.py\nsay: AWORDS\n")  # never closes
        built = run("build", str(folder))
        self.assertEqual(built.returncode, 0, built.stderr)
        self.assertIn("never closes", built.stderr)
        self.assertIn("bad\\udc80.md", built.stderr)               # the name, escaped: printable, and it says which note
        self.assertNotIn("surrogate", built.stderr)
        self.assertIn("OKWORDS", run("open", "pkg/a.py", str(folder)).stdout)
        found = run("find", "AWORDS", str(folder))
        self.assertEqual(found.returncode, 0, found.stderr)
        self.assertIn("nothing.", found.stdout)
        self.assertIn("never closes", found.stdout)                # the unread note is named at the query too
        got = start_hook_output({"cwd": str(folder), "source": "startup", "session_id": "r9-bytes-a"})
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertIn("@ .  repo", got.stdout)
        self.assertNotIn("could not be built", got.stdout)

    def test_two_notes_for_one_card_with_a_non_utf8_name_fail_with_the_reason(self):
        # a loud failure is allowed; a crash whose reason cannot be written to the log is not (the same break)
        if os.name != "posix":
            self.skipTest("the byte name is made on a POSIX file system")
        folder = self.fresh([{"id": "s1", "label": "run", "source_file": "pkg/a.py", "source_location": "L1", "_callable": True}])
        (folder / "fractal-vault").mkdir()
        (folder / "fractal-vault" / "ok.md").write_text("---\ncard: pkg/a.py\nsay: OKWORDS\n---\n", encoding="utf-8")
        (folder / "fractal-vault" / os.fsdecode(b"bad\x80.md")).write_text("---\ncard: pkg/a.py\nsay: CWORDS\n---\n", encoding="utf-8")
        built = run("build", str(folder))
        self.assertEqual(built.returncode, 2, built.stdout + built.stderr)
        self.assertIn("both say what card", built.stderr)
        self.assertIn("bad\\udc80.md", built.stderr)
        self.assertNotIn("Traceback", built.stderr)
        self.assertNotIn("surrogate", built.stderr)
        self.assertIn("bad\\udc80.md", (folder / "graphify-out" / "fractal-build.log").read_text(encoding="utf-8"))

    def test_utf16_note_is_read_like_its_utf8_twin_and_a_wrong_encoding_is_said(self):
        # Windows PowerShell 5 Out-File writes UTF-16 with a byte order mark: it was read as text with no frontmatter, silently
        folder = self.fresh([{"id": "s1", "label": "run", "source_file": "pkg/a.py", "source_location": "L1", "_callable": True},
                             {"id": "f2", "label": "b.py", "source_file": "pkg/b.py", "node_kind": "page"}])
        (folder / "fractal-vault").mkdir()
        (folder / "fractal-vault" / "u16.md").write_bytes("---\ncard: pkg/a.py\nsay: UTFSIXTEENWORDS\n---\nbody\n".encode("utf-16"))
        (folder / "fractal-vault" / "u8.md").write_bytes("﻿---\r\ncard: pkg/b.py\r\nsay: UTFEIGHTWORDS\r\n---\r\n".encode("utf-8"))
        (folder / "fractal-vault" / "latin.md").write_bytes("---\ncard: pkg/a.py\nsay: caf\xe9LATINWORDS\n---\n".encode("latin-1"))
        built = run("build", str(folder))
        self.assertEqual(built.returncode, 0, built.stderr)
        self.assertIn("UTFSIXTEENWORDS", run("open", "pkg/a.py", str(folder)).stdout)
        self.assertIn("UTFEIGHTWORDS", run("open", "pkg/b.py", str(folder)).stdout)
        self.assertNotIn("LATINWORDS", run("open", "pkg/a.py", str(folder)).stdout)
        self.assertIn("latin.md is not UTF-8 or UTF-16", built.stderr)       # said, not dropped in silence

    def test_kept_words_file_in_utf16_is_read_as_the_utf8_one_is(self):
        folder = self.fresh([{"id": "s1", "label": "run", "source_file": "pkg/a.py", "source_location": "L1", "_callable": True}])
        (folder / ".claude").mkdir()
        (folder / SAYS).write_bytes(json.dumps({"pkg/a.py": "SAYSUTFSIXTEEN"}).encode("utf-16"))
        built = run("build", str(folder))
        self.assertEqual(built.returncode, 0, built.stderr)
        self.assertIn("SAYSUTFSIXTEEN", run("open", "pkg/a.py", str(folder)).stdout)

    def test_a_backslash_in_a_file_name_is_its_own_file_on_linux(self):
        # on Linux pkg\a.py is a file of its own, not pkg/a.py: its symbols were merged onto pkg/a.py's card
        if os.name == "nt":
            self.skipTest("on Windows a backslash is the folder separator, so the two names are one file")
        folder = self.fresh([
            {"id": "f1", "label": "a.py", "source_file": "pkg\\a.py", "node_kind": "page"},
            {"id": "s1", "label": "walk", "source_file": "pkg\\a.py", "source_location": "L5", "_callable": True},
            {"id": "f2", "label": "a.py", "source_file": "pkg/a.py", "node_kind": "page"},
            {"id": "s2", "label": "stop", "source_file": "pkg/a.py", "source_location": "L9", "_callable": True},
            {"id": "f3", "label": "b.py", "source_file": "pkg/b.py", "node_kind": "page"}])
        built = run("build", str(folder))
        self.assertEqual(built.returncode, 0, built.stderr)
        root = run("root", str(folder)).stdout
        self.assertIn("3 files", root)
        plain_card = run("open", "pkg/a.py", str(folder))
        self.assertEqual(plain_card.returncode, 0, plain_card.stderr)
        self.assertIn("stop", plain_card.stdout)
        self.assertNotIn("walk", plain_card.stdout)
        own = run("open", "pkg\\a.py", str(folder))
        self.assertEqual(own.returncode, 0, own.stderr)
        self.assertIn("walk", own.stdout)
        symbol = run("open", "pkg\\a.py#walk@L5", str(folder))
        self.assertEqual(symbol.returncode, 0, symbol.stderr)
        self.assertIn("src pkg\\a.py:5", symbol.stdout)            # the Read hint names the file that exists

    def test_vault_notes_in_a_subfolder_or_with_an_upper_case_extension_are_read(self):
        for rel, word in (("sub/s.md", "SUBWORDS"), ("UP.MD", "UPWORDS")):
            folder = self.fresh([
                {"id": "f1", "label": "a.py", "source_file": "pkg/a.py", "node_kind": "page"},
                {"id": "s1", "label": "run", "source_file": "pkg/a.py", "source_location": "L1", "_callable": True}])
            note = folder / "fractal-vault" / rel
            note.parent.mkdir(parents=True, exist_ok=True)
            note.write_text(f"---\ncard: pkg/a.py\nsay: {word}\n---\n", encoding="utf-8")
            built = run("build", str(folder))
            self.assertEqual(built.returncode, 0, built.stderr)
            self.assertIn(word, run("open", "pkg/a.py", str(folder)).stdout, rel)

    def test_two_vault_notes_in_different_folders_for_one_card_are_said(self):
        folder = self.fresh([{"id": "f1", "label": "a.py", "source_file": "pkg/a.py", "node_kind": "page"}])
        for rel in ("sub/s.md", "UP.MD"):
            note = folder / "fractal-vault" / rel; note.parent.mkdir(parents=True, exist_ok=True)
            note.write_text("---\ncard: pkg/a.py\nsay: W\n---\n", encoding="utf-8")
        built = run("build", str(folder))
        self.assertNotEqual(built.returncode, 0)
        self.assertIn("both say what card", built.stderr)

    def test_a_misspelled_card_or_say_line_is_warned_about_not_dropped_silently(self):
        for text in ("---\ncard:pkg/a.py\nsay: TYPOWORDS\n---\n", "---\nCard: pkg/a.py\nsay: TYPOWORDS\n---\n",
                     "---\ncards: pkg/a.py\nsay: TYPOWORDS\n---\n", "---\ncard: pkg/a.py\nsay:TYPOWORDS\n---\n"):
            folder = self.fresh([
                {"id": "f1", "label": "a.py", "source_file": "pkg/a.py", "node_kind": "page"},
                {"id": "s1", "label": "run", "source_file": "pkg/a.py", "source_location": "L1", "_callable": True}])
            (folder / "fractal-vault").mkdir(exist_ok=True)
            (folder / "fractal-vault" / "n.md").write_text(text, encoding="utf-8")
            built = run("build", str(folder))
            self.assertEqual(built.returncode, 0, built.stderr)
            self.assertIn("n.md", built.stderr + built.stdout, repr(text))
            self.assertIn("not spelled exactly", built.stderr + built.stdout, repr(text))

    def test_says_still_takes_a_repo_folder_for_the_other_pieces(self):
        # fractal.obsidian and route.card call fractal.says(repo); build uses the bytes it already read
        folder = self.fresh([{"id": "f1", "label": "a.py", "source_file": "pkg/a.py", "node_kind": "page"}])
        (folder / "fractal-vault").mkdir(exist_ok=True)
        (folder / "fractal-vault" / "n.md").write_text("---\ncard: pkg/a.py\nsay: PUBLICWORDS\n---\n", encoding="utf-8")
        probe = run_py("import sys; sys.path.insert(0, %r); import fractal; print(fractal.says(%r)['pkg/a.py'])"
                       % (str(Path(FRACTAL).parent), str(folder)))
        self.assertEqual(probe.stdout.strip(), "PUBLICWORDS", probe.stderr)

    def test_a_file_named_with_dull_words_is_found_by_its_name(self):
        # main, init and py are DULL words: the basename of tools/main.py had no term, so `find main.py` answered nothing
        folder = self.fresh([
            {"id": "p1", "label": "main.py", "source_file": "tools/main.py", "node_kind": "page"},
            {"id": "s1", "label": "run", "source_file": "tools/main.py", "source_location": "L4", "_callable": True},
            {"id": "p2", "label": "init.py", "source_file": "tools/init.py", "node_kind": "page"},
            {"id": "s2", "label": "parse_ledger", "source_file": "tools/parse_ledger.py", "source_location": "L2", "_callable": True}],
            links=[{"source": "p1", "target": "s1", "relation": "contains"}])
        built = run("build", str(folder))
        self.assertEqual(built.returncode, 0, built.stderr)
        for query, card in (("main.py", "fil  tools/main.py"), ("main", "fil  tools/main.py"),
                            ("init.py", "fil  tools/init.py"), ("parse_ledger.py", "fil  tools/parse_ledger.py")):
            got = run("find", query, str(folder))
            self.assertEqual(got.returncode, 0, got.stderr)
            self.assertIn(card, got.stdout, query)
            self.assertNotIn("nothing.", got.stdout, query)


if __name__ == "__main__":
    unittest.main(verbosity=2)
