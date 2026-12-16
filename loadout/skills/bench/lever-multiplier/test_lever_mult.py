"""End-to-end checks of lever_mult.py run as a command, in fresh folders, so each refused or counted case is seen
from the outside: exit code, stdout and stderr. Run with: python3 -I -B test_lever_mult.py
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "lever_mult.py"
MEASURED = "lever-multiplier.measured"
PAPER = "lever-multiplier.paper"


def run(args: list[str], cwd: Path, script: Path = SCRIPT) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-I", "-B", str(script), *args], cwd=cwd,
                          capture_output=True, text=True)


def copy_script(into: Path) -> Path:
    target = into / "lever_mult.py"
    target.write_text(SCRIPT.read_text(encoding="utf-8"), encoding="utf-8")
    return target


class RegisterTests(unittest.TestCase):
    def test_missing_measured_folder_is_refused_not_counted_as_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = copy_script(root)
            (root / "lever-multiplier.measure").mkdir()  # misspelled, as in the refuter's case
            (root / PAPER).mkdir()
            done = run(["--register"], root, script)
            self.assertNotEqual(done.returncode, 0, done.stdout)
            self.assertIn("missing", done.stderr)
            self.assertNotIn("REGISTER: 0", done.stdout)

    def test_placeholder_and_documentation_files_are_not_measured_levers(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = copy_script(root)
            (root / MEASURED).mkdir()
            (root / PAPER).mkdir()
            (root / MEASURED / ".gitkeep").write_text("")
            (root / MEASURED / "README.md").write_text("notes")
            (root / MEASURED / ".DS_Store").write_text("x")
            (root / MEASURED / "empty.txt").write_text("")
            done = run(["--register"], root, script)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("REGISTER: 0 measured", done.stdout)
            self.assertIn("no measured levers", done.stdout)
            self.assertIn("not counted: lever-multiplier.measured/.gitkeep", done.stdout)

    def test_real_measurement_file_is_counted_with_its_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = copy_script(root)
            (root / MEASURED).mkdir()
            (root / PAPER).mkdir()
            (root / MEASURED / "cache.txt").write_text("saved 30 percent on 47 percent of the bill")
            (root / PAPER / "routing.txt").write_text("paper idea")
            done = run(["--register"], root, script)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("REGISTER: 1 measured", done.stdout)
            self.assertIn("cache", done.stdout)
            self.assertIn("1 paper-only", done.stdout)
            self.assertIn("routing", done.stdout)


class LeverTests(unittest.TestCase):
    def test_malformed_save_is_a_refusal_not_a_traceback(self):
        done = run(["--lever", "a:abc:1.0"], HERE)
        self.assertEqual(done.returncode, 1)
        self.assertIn("REFUSED", done.stdout + done.stderr)
        self.assertNotIn("Traceback", done.stderr)

    def test_lever_without_a_name_is_refused(self):
        done = run(["--lever", ":0.3:1.0"], HERE)
        self.assertEqual(done.returncode, 1)
        self.assertIn("REFUSED", done.stdout + done.stderr)

    def test_relative_source_gives_the_same_answer_from_any_folder(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as elsewhere:
            root = Path(tmp)
            script = copy_script(root)
            (root / MEASURED).mkdir()
            (root / PAPER).mkdir()
            (root / MEASURED / "SKILL.md").write_text("doc")
            (root / MEASURED / "cache.txt").write_text("measured")
            spec = f"cache:0.3:1.0:{MEASURED}/cache.txt"
            from_here = run(["--lever", spec, "--measured"], root, script)
            from_other = run(["--lever", spec, "--measured"], Path(elsewhere), script)
            self.assertEqual(from_here.returncode, 0, from_here.stdout + from_here.stderr)
            self.assertEqual(from_other.returncode, 0, from_other.stdout + from_other.stderr)
            self.assertEqual(from_here.stdout, from_other.stdout)

    def test_unsourced_figure_is_named_as_paper(self):
        done = run(["--lever", "a:0.3:1.0", "--lever", "b:0.3:1.0", "--lever", "c:0.3:1.0"], HERE)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("MEASURED: 0 of 3 levers have a SOURCE file", done.stdout)
        self.assertIn("not measurement", done.stdout)

    def test_measured_flag_refuses_a_missing_source(self):
        done = run(["--lever", "a:0.3:1.0:does-not-exist.txt", "--measured"], HERE)
        self.assertEqual(done.returncode, 1)
        self.assertIn("REFUSED", done.stdout + done.stderr)

    def test_measured_refuses_documentation_empty_and_placeholder_sources(self):
        # Each of these was accepted as a measurement by --measured before the fix, while --register refused it.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = copy_script(root)
            (root / MEASURED).mkdir()
            (root / MEASURED / "SKILL.md").write_text("doc")
            (root / MEASURED / "empty.txt").write_text("")
            (root / MEASURED / ".gitkeep").write_text("")
            for name in ("SKILL.md", "empty.txt", ".gitkeep"):
                done = run(["--lever", f"a:0.3:1.0:{MEASURED}/{name}", "--measured"], root, script)
                self.assertEqual(done.returncode, 1, f"{name}: {done.stdout}")
                self.assertIn("REFUSED", done.stderr, name)
                self.assertNotIn("Traceback", done.stderr, name)

    def test_measured_and_register_agree_on_what_a_measurement_is(self):
        names = ["SKILL.md", "skill.md", "README.md", "readme.txt", "readme-latency.csv", "cache.txt", ".gitkeep"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()  # the script prints resolved paths
            script = copy_script(root)
            (root / MEASURED).mkdir()
            (root / PAPER).mkdir()
            for name in names:
                (root / MEASURED / name).write_text("measured figure")
            register = run(["--register"], root, script)
            self.assertEqual(register.returncode, 0, register.stderr)
            for name in names:
                # Counted rows print the file's absolute path; skipped rows print the folder-relative name.
                counted = str(root / MEASURED / name) + "]" in register.stdout
                accepted = run(["--lever", f"a:0.3:1.0:{MEASURED}/{name}", "--measured"], root, script).returncode == 0
                self.assertEqual(accepted, counted, f"--measured and --register disagree on {name}")
                self.assertEqual(counted, name in ("readme-latency.csv", "cache.txt"), f"rule on {name}")

    def test_documentation_names_are_matched_whole_and_any_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = copy_script(root)
            (root / MEASURED).mkdir()
            (root / PAPER).mkdir()
            (root / MEASURED / "skill.md").write_text("lowercase doc")
            (root / MEASURED / "readme-latency.csv").write_text("12 ms saved")
            done = run(["--register"], root, script)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("REGISTER: 1 measured", done.stdout)
            self.assertIn("readme-latency", done.stdout)
            self.assertIn("not counted: lever-multiplier.measured/skill.md (documentation, not a measurement)",
                          done.stdout)
            self.assertNotIn("not counted: lever-multiplier.measured/readme-latency.csv", done.stdout)

    def test_duplicate_stems_are_refused_in_measured_and_paper_folders(self):
        for folder, first, second in ((MEASURED, "cache.txt", "cache.csv"), (PAPER, "idea.txt", "idea.md")):
            with self.subTest(folder=folder), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                script = copy_script(root)
                (root / MEASURED).mkdir()
                (root / PAPER).mkdir()
                (root / folder / first).write_text("one")
                (root / folder / second).write_text("two")
                done = run(["--register"], root, script)
                self.assertEqual(done.returncode, 1, done.stdout)
                self.assertIn("REFUSED", done.stderr)
                self.assertIn(first, done.stderr)
                self.assertIn(second, done.stderr)
                self.assertNotIn("REGISTER:", done.stdout)

    def test_target_outside_zero_to_one_is_refused(self):
        for bad in ("-1", "nan", "inf", "0", "1.5"):
            with self.subTest(target=bad):
                done = run(["--lever", "a:0.3:1.0", "--target", bad], HERE)
                self.assertEqual(done.returncode, 1, done.stdout)
                self.assertIn("REFUSED", done.stderr)
                self.assertNotIn("Traceback", done.stderr)
                self.assertNotIn("CANNOT REACH", done.stdout)

    def test_two_levers_with_one_name_are_each_counted_for_their_own_source(self):
        # The count must be per lever: a same-named lever without a SOURCE is not hidden by a sourced one.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            script = copy_script(root)
            (root / MEASURED).mkdir()
            (root / MEASURED / "cache.txt").write_text("x")
            done = run(["--lever", "a:0.3:1.0", "--lever", f"a:0.3:1.0:{MEASURED}/cache.txt"], root, script)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("MEASURED: 1 of 2 levers have a SOURCE file", done.stdout)

    def test_target_inside_range_still_reports(self):
        done = run(["--lever", "a:0.3:1.0", "--target", "0.5"], HERE)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("SHORT by", done.stdout)


def register_block(stdout: str) -> list[str]:
    """The lines that start with REGISTER: (a forged summary would start a line too; a name inside a row would not)."""
    return [line for line in stdout.splitlines() if line.startswith("REGISTER:")]


class RegisterBreakTests(unittest.TestCase):
    """Each test reproduces one break from the lever-register refuter's report, as the command runs."""

    def folders(self, root: Path) -> None:
        (root / MEASURED).mkdir()
        (root / PAPER).mkdir()

    def test_editor_backups_of_documentation_are_not_levers(self):
        # Break: Path.stem left SKILL.md~ as 'SKILL' and SKILL.md.bak as 'SKILL.md', so 4 measured showed for 1 file.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = copy_script(root)
            self.folders(root)
            (root / MEASURED / "alpha.txt").write_text("saved 30 percent")
            for name in ("SKILL.md~", "SKILL.md.bak", "README.md.orig", "cache.txt~"):
                (root / MEASURED / name).write_text("saved 30 percent")
            (root / PAPER / "alpha.txt").write_text("paper idea")
            done = run(["--register"], root, script)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(register_block(done.stdout)[0],
                             "REGISTER: 1 measured (each with a SOURCE file), 0 paper-only")
            for name in ("SKILL.md~", "SKILL.md.bak", "README.md.orig", "cache.txt~"):
                self.assertIn(f"not counted: {MEASURED}/{name} (", done.stdout, name)
            alone = run(["--lever", f"s:0.3:1.0:{MEASURED}/SKILL.md~", "--measured"], root, script)
            self.assertEqual(alone.returncode, 1, alone.stdout)
            self.assertIn("REFUSED", alone.stderr)

    def test_placeholder_text_is_refused_by_measured_and_not_counted_by_register(self):
        # Break: 'TODO: measure this lever, placeholder' printed as 'MEASURED: 2 of 2 levers have a SOURCE file'.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = copy_script(root)
            self.folders(root)
            (root / MEASURED / "cache.txt").write_text("TODO: measure this lever, placeholder")
            (root / MEASURED / "fake.csv").write_text("TBD")
            spec = ["--lever", f"cache:0.3:1.0:{MEASURED}/cache.txt", "--measured"]
            done = run(spec, root, script)
            self.assertEqual(done.returncode, 1, done.stdout)
            self.assertIn("REFUSED", done.stderr)
            self.assertIn("placeholder text", done.stderr)
            self.assertNotIn("MEASURED: 1 of 1", done.stdout)
            register = run(["--register"], root, script)
            self.assertEqual(register.returncode, 0, register.stderr)
            self.assertEqual(register_block(register.stdout)[0],
                             "REGISTER: 0 measured (each with a SOURCE file), 0 paper-only")
            self.assertIn(f"not counted: {MEASURED}/cache.txt (placeholder text", register.stdout)
            self.assertIn(f"not counted: {MEASURED}/fake.csv (placeholder text", register.stdout)

    def test_symlink_to_documentation_is_refused(self):
        # Break: doc_link.txt pointing at SKILL.md was accepted as a measured SOURCE.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = copy_script(root)
            self.folders(root)
            (root / MEASURED / "SKILL.md").write_text("documentation")
            os.symlink("SKILL.md", root / MEASURED / "doc_link.txt")
            done = run(["--lever", f"doc:0.3:1.0:{MEASURED}/doc_link.txt", "--measured"], root, script)
            self.assertEqual(done.returncode, 1, done.stdout)
            self.assertIn("symbolic link to SKILL.md", done.stderr)
            register = run(["--register"], root, script)
            self.assertEqual(register.returncode, 0, register.stderr)
            self.assertIn(f"not counted: {MEASURED}/doc_link.txt (symbolic link to SKILL.md", register.stdout)
            self.assertEqual(register_block(register.stdout)[0],
                             "REGISTER: 0 measured (each with a SOURCE file), 0 paper-only")

    def test_file_name_with_a_line_break_cannot_add_an_output_line(self):
        # Break: a name holding a newline printed a second 'REGISTER: 9 measured' summary line.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = copy_script(root)
            self.folders(root)
            (root / MEASURED / "cache.txt").write_text("saved 30 percent")
            (root / MEASURED / "ok\nREGISTER: 9 measured (each with a SOURCE file), 0 paper-only.txt").write_text("x")
            done = run(["--register"], root, script)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(register_block(done.stdout),
                             ["REGISTER: 1 measured (each with a SOURCE file), 0 paper-only"])
            self.assertIn("ok\\nREGISTER: 9", done.stdout)

    def test_nfc_and_nfd_spellings_of_one_name_are_one_lever(self):
        # Break: café.txt (NFC) measured and café.md (NFD) paper-only showed as one measured and one paper-only.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = copy_script(root)
            self.folders(root)
            (root / MEASURED / "café.txt").write_text("saved 30 percent")
            (root / PAPER / "café.md").write_text("paper idea")
            done = run(["--register"], root, script)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(register_block(done.stdout),
                             ["REGISTER: 1 measured (each with a SOURCE file), 0 paper-only"])

    def test_source_path_the_os_cannot_read_is_refused_not_a_traceback(self):
        # Break: a SOURCE longer than the OS limit ended in an uncaught OSError (exit 1, traceback).
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = copy_script(root)
            too_long = "a/" * 3000 + "x.txt"
            done = run(["--lever", f"c:0.3:1.0:{too_long}", "--measured"], root, script)
            self.assertEqual(done.returncode, 1)
            self.assertIn("REFUSED", done.stderr)
            self.assertIn("cannot be read", done.stderr)
            self.assertNotIn("Traceback", done.stderr)


    def test_zero_filled_file_is_empty_not_a_measurement(self):
        # Break: a file of NUL bytes (what a crash can leave behind) was counted as a measurement, because
        # bytes.strip() removes spaces and newlines but not NUL, so 'empty file' never fired for it.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = copy_script(root)
            self.folders(root)
            (root / MEASURED / "zeros.txt").write_bytes(b"\x00" * 4096)
            (root / MEASURED / "nul_space.txt").write_bytes(b"\x00 \n\x00")
            alone = run(["--lever", f"z:0.3:1.0:{MEASURED}/zeros.txt", "--measured"], root, script)
            self.assertEqual(alone.returncode, 1, alone.stdout)
            self.assertIn("empty file", alone.stderr)
            self.assertNotIn("Traceback", alone.stderr)
            register = run(["--register"], root, script)
            self.assertEqual(register.returncode, 0, register.stderr)
            self.assertEqual(register_block(register.stdout)[0],
                             "REGISTER: 0 measured (each with a SOURCE file), 0 paper-only")
            self.assertIn(f"not counted: {MEASURED}/zeros.txt (empty file", register.stdout)
            self.assertIn(f"not counted: {MEASURED}/nul_space.txt (empty file", register.stdout)


class RoundTwoBreakTests(unittest.TestCase):
    """Each test reproduces one break from the second refuter's report of --register, as the command runs."""

    def folders(self, root: Path) -> None:
        (root / MEASURED).mkdir()
        (root / PAPER).mkdir()

    def test_utf16_placeholder_is_refused_like_utf8(self):
        # Break: 'TODO: measure this lever' saved as UTF-16 was counted, because the placeholder check read bytes.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = copy_script(root)
            self.folders(root)
            (root / MEASURED / "utf16_stub.csv").write_bytes("TODO: measure this lever\n".encode("utf-16"))
            (root / MEASURED / "nobom_stub.csv").write_bytes("TODO: measure this lever\n".encode("utf-16-le"))
            register = run(["--register"], root, script)
            self.assertEqual(register.returncode, 0, register.stderr)
            self.assertEqual(register_block(register.stdout)[0],
                             "REGISTER: 0 measured (each with a SOURCE file), 0 paper-only")
            for name in ("utf16_stub.csv", "nobom_stub.csv"):
                self.assertIn(f"not counted: {MEASURED}/{name} (placeholder text", register.stdout, name)
            alone = run(["--lever", f"u:0.3:1.0:{MEASURED}/utf16_stub.csv", "--measured"], root, script)
            self.assertEqual(alone.returncode, 1, alone.stdout)
            self.assertIn("placeholder text", alone.stderr)

    def test_parts_that_sum_to_exactly_the_target_are_not_cannot_reach(self):
        # Break: 0.7 + 0.1 is 0.7999999999999999 in floats, so 80 percent of parts printed 'CANNOT REACH 80%'.
        done = run(["--lever", "a:1:0.7", "--lever", "b:1:0.1", "--target", "0.8"], HERE)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertNotIn("CANNOT REACH", done.stdout)
        self.assertIn("CEILING:  80.0% at most", done.stdout)
        self.assertIn("SHORT by 7.0% of the bill to reach 80%", done.stdout)

    def test_bom_only_and_non_breaking_space_only_files_are_blank(self):
        # Break: a file of a UTF-8 byte-order mark, or of non-breaking spaces, was counted as a measurement.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = copy_script(root)
            self.folders(root)
            (root / MEASURED / "bom_only.csv").write_bytes(b"\xef\xbb\xbf")
            (root / MEASURED / "nbsp.csv").write_bytes("  \n".encode("utf-8"))
            register = run(["--register"], root, script)
            self.assertEqual(register.returncode, 0, register.stderr)
            self.assertEqual(register_block(register.stdout)[0],
                             "REGISTER: 0 measured (each with a SOURCE file), 0 paper-only")
            for name in ("bom_only.csv", "nbsp.csv"):
                self.assertIn(f"not counted: {MEASURED}/{name} (empty file", register.stdout, name)
            alone = run(["--lever", f"n:0.3:1.0:{MEASURED}/nbsp.csv", "--measured"], root, script)
            self.assertEqual(alone.returncode, 1, alone.stdout)
            self.assertIn("empty file", alone.stderr)

    def test_measurement_after_the_first_mebibyte_is_counted(self):
        # Break: a measurement at byte 2 MiB, after a zero-filled prefix, was refused as empty, because only the
        # first 1 MiB was read to decide blank. Zeros alone, however long, are still empty.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = copy_script(root)
            self.folders(root)
            with (root / MEASURED / "prealloc.csv").open("wb") as handle:
                handle.truncate(2 << 20)
                handle.seek(2 << 20)
                handle.write(b"saved 30 percent of tokens")
            with (root / MEASURED / "zeros.bin").open("wb") as handle:
                handle.truncate(2 << 20)
            register = run(["--register"], root, script)
            self.assertEqual(register.returncode, 0, register.stderr)
            self.assertEqual(register_block(register.stdout)[0],
                             "REGISTER: 1 measured (each with a SOURCE file), 0 paper-only")
            self.assertIn(f"not counted: {MEASURED}/zeros.bin (empty file", register.stdout)
            source = f"{MEASURED}/prealloc.csv"
            done = run(["--lever", f"p:0.3:1.0:{source}", "--measured"], root, script)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertNotIn("REFUSED", done.stderr)
            self.assertIn("MEASURED: 1 of 1 levers have a SOURCE file", done.stdout)

    def test_latin1_file_name_is_a_measurement_not_an_unprintable_name(self):
        # Break: caf\xe9.csv (Latin-1, not UTF-8) was refused as 'name has a line break, tab or other unprintable
        # character', though a control character in a name is still refused (see the line-break test above).
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = copy_script(root)
            self.folders(root)
            (root / MEASURED / "ok.csv").write_text("saved 30 percent")
            latin1 = os.fsdecode(b"caf\xe9.csv")
            try:
                (root / MEASURED / latin1).write_text("saved 30 percent")
            except OSError as exc:
                self.skipTest(f"this file system will not hold a name that is not UTF-8: {exc}")
            register = run(["--register"], root, script)
            self.assertEqual(register.returncode, 0, register.stderr)
            self.assertEqual(register_block(register.stdout)[0],
                             "REGISTER: 2 measured (each with a SOURCE file), 0 paper-only")
            self.assertNotIn("unprintable", register.stdout)
            done = run(["--lever", f"c:0.3:1.0:{MEASURED}/{latin1}", "--measured"], root, script)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertNotIn("unprintable", done.stderr)


class RoundThreeBreakTests(unittest.TestCase):
    """Each test reproduces one break from the third refuter's report, as the command runs."""

    def folders(self, root: Path) -> None:
        (root / MEASURED).mkdir()
        (root / PAPER).mkdir()

    def test_stray_byte_order_mark_does_not_hide_placeholder_text(self):
        # Break: FF FE or FE FF, then 'TODO: measure this lever', was read as UTF-16, so the text became CJK, the
        # placeholder check never matched, and --measured accepted the stub with rc 0. Blank text behind a stray mark
        # ('  ') was counted the same way.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = copy_script(root)
            self.folders(root)
            stubs = {"fffe_stub.csv": b"\xff\xfeTODO: measure this lever\n",
                     "fefe_stub.csv": b"\xfe\xffTODO: measure this lever\n",
                     "fffe_blank.csv": b"\xff\xfe  \n"}
            for name, data in stubs.items():
                (root / MEASURED / name).write_bytes(data)
            register = run(["--register"], root, script)
            self.assertEqual(register.returncode, 0, register.stderr)
            self.assertEqual(register_block(register.stdout)[0],
                             "REGISTER: 0 measured (each with a SOURCE file), 0 paper-only")
            self.assertIn(f"not counted: {MEASURED}/fffe_stub.csv (placeholder text", register.stdout)
            self.assertIn(f"not counted: {MEASURED}/fefe_stub.csv (placeholder text", register.stdout)
            self.assertIn(f"not counted: {MEASURED}/fffe_blank.csv (empty file", register.stdout)
            for name in stubs:
                done = run(["--lever", f"s:0.3:1.0:{MEASURED}/{name}", "--measured"], root, script)
                self.assertEqual(done.returncode, 1, f"{name}: {done.stdout}")
                self.assertIn("REFUSED", done.stderr, name)
                self.assertNotIn("MEASURED: 1 of 1", done.stdout, name)

    def test_stray_byte_order_mark_on_a_real_figure_still_counts(self):
        # The fix must not refuse a real figure that carries a stray mark in front.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = copy_script(root)
            self.folders(root)
            (root / MEASURED / "stray_real.csv").write_bytes(b"\xff\xfesaved 30 percent of the bill\n")
            done = run(["--lever", f"s:0.3:1.0:{MEASURED}/stray_real.csv", "--measured"], root, script)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("MEASURED: 1 of 1 levers have a SOURCE file", done.stdout)

    def test_selftest_does_not_read_the_live_folder_twice(self):
        # Break: selftest listed lever-multiplier.measured/ in find_levers and again to check the result, so a file
        # created or removed between the two reads failed it with 'neither counted nor listed as not counted'
        # (7 of 8 runs with folder churn). The driver below creates one file right after the first listing, which
        # is the race, deterministically; the copy's selftest must still pass.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            copy_script(root)
            self.folders(root)
            (root / MEASURED / "cache.txt").write_text("saved 30 percent")
            driver = (
                "import pathlib, sys\n"
                "sys.path.insert(0, sys.argv[1])\n"
                "import lever_mult\n"
                "folder = pathlib.Path(sys.argv[2])\n"
                "real_iterdir = pathlib.Path.iterdir\n"
                "state = {'churned': False}\n"
                "def churn(self):\n"
                "    entries = list(real_iterdir(self))\n"
                "    if not state['churned'] and self == folder:\n"
                "        state['churned'] = True\n"
                "        (self / 'live.csv').write_text('saved 10 percent')\n"
                "    return iter(entries)\n"
                "pathlib.Path.iterdir = churn\n"
                "sys.exit(lever_mult.selftest())\n")
            done = subprocess.run([sys.executable, "-I", "-B", "-c", driver, str(root), str(root / MEASURED)],
                                  cwd=root, capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            self.assertIn("LEVER MULTIPLIER OK", done.stdout)
            self.assertNotIn("neither counted", done.stdout)


class RoundFourBreakTests(unittest.TestCase):
    """Each test reproduces one break from the fourth refuter's report, as the command runs. Each fails on the code
    before the fix and passes after it."""

    def folders(self, root: Path) -> None:
        (root / MEASURED).mkdir()
        (root / PAPER).mkdir()

    def test_paper_ideas_are_counted_whatever_their_content(self):
        # Break: paper files went through the measurement rule, so an empty or TODO idea was dropped from the count and
        # printed as 'nothing measured in it'. A paper-only lever is counted by its name; its content is not read.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = copy_script(root)
            self.folders(root)
            (root / PAPER / "cache-tier.txt").write_bytes(b"")
            (root / PAPER / "idea-stub.md").write_text("TODO: write the paper lever\n")
            (root / PAPER / "real-idea.md").write_text("saved 20 percent\n")
            (root / PAPER / "README.md").write_text("notes")
            register = run(["--register"], root, script)
            self.assertEqual(register.returncode, 0, register.stderr)
            self.assertEqual(register_block(register.stdout)[0],
                             "REGISTER: 0 measured (each with a SOURCE file), 3 paper-only")
            for name in ("cache-tier", "idea-stub", "real-idea"):
                self.assertIn(f"{name:<24} paper only, no measurement file", register.stdout)
            self.assertNotIn(f"not counted: {PAPER}/cache-tier.txt", register.stdout)
            self.assertNotIn(f"not counted: {PAPER}/idea-stub.md", register.stdout)
            self.assertIn(f"not counted: {PAPER}/README.md (documentation, not a measurement)", register.stdout)

    def test_files_of_only_format_or_control_characters_are_blank(self):
        # Break: a measured file holding only a zero-width space, a word joiner, a Mongolian vowel separator, a soft
        # hyphen or a DOS Ctrl-Z was counted as a measurement. A real figure with a zero-width space in front still counts.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = copy_script(root)
            self.folders(root)
            blanks = {"zwsp_only.csv": "\u200b\u200b\n".encode("utf-8"),
                      "wj_only.csv": "⁠\n".encode("utf-8"),
                      "mvs_only.csv": "᠎\n".encode("utf-8"),
                      "shy_only.csv": "­\n".encode("utf-8"),
                      "ctrlz.csv": b"\x1a"}
            for name, data in blanks.items():
                (root / MEASURED / name).write_bytes(data)
            (root / MEASURED / "figure.csv").write_text("\u200bsaved 30 percent\n", encoding="utf-8")
            register = run(["--register"], root, script)
            self.assertEqual(register.returncode, 0, register.stderr)
            self.assertEqual(register_block(register.stdout)[0],
                             "REGISTER: 1 measured (each with a SOURCE file), 0 paper-only")
            self.assertIn(f"  {'figure':<24} SAVE and ON typed by hand", register.stdout)
            for name in blanks:
                self.assertIn(f"not counted: {MEASURED}/{name} (empty file, nothing measured in it)", register.stdout)
                done = run(["--lever", f"s:0.3:1.0:{MEASURED}/{name}", "--measured"], root, script)
                self.assertEqual(done.returncode, 1, f"{name}: {done.stdout}")
                self.assertIn("REFUSED", done.stderr, name)

    def test_name_the_output_encoding_cannot_write_is_escaped_not_a_traceback(self):
        # Break: with stdout in cp1252 (the Windows default when output goes to a file or pipe), printing a measured name
        # with a Greek letter raised UnicodeEncodeError and printed no REGISTER block. The letter is now escaped.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = copy_script(root)
            self.folders(root)
            (root / MEASURED / "Ωmega.csv").write_text("saved 25 percent\n", encoding="utf-8")
            driver = ("import io, runpy, sys\n"
                      "sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='cp1252')\n"
                      "sys.argv = [sys.argv[1], '--register']\n"
                      "runpy.run_path(sys.argv[0], run_name='__main__')\n")
            done = subprocess.run([sys.executable, "-I", "-B", "-c", driver, str(script)], cwd=root,
                                  capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertNotIn("UnicodeEncodeError", done.stderr)
            self.assertEqual(register_block(done.stdout)[0],
                             "REGISTER: 1 measured (each with a SOURCE file), 0 paper-only")
            self.assertIn("\\u03a9mega", done.stdout)


class RoundFiveBreakTests(unittest.TestCase):
    def folders(self, root):
        (root / MEASURED).mkdir(); (root / "lever-multiplier.paper").mkdir()

    def register_text(self, files):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); script = copy_script(root); self.folders(root)
            for name, data in files.items():
                (root / MEASURED / name).write_bytes(data)
            done = run(["--register"], root, script)
            self.assertEqual(done.returncode, 0, done.stderr)
            return done.stdout

    def test_invisible_characters_inside_a_placeholder_word_do_not_hide_it(self):
        for mark in ("\u200b", "\u00ad", "\u2060", "\ufeff", "\x1a"):
            out = self.register_text({"A1.csv": f"TO{mark}DO: measure this lever\n".encode("utf-8")})
            self.assertIn("REGISTER: 0 measured", out, repr(mark))

    def test_spacing_inside_to_be_measured_does_not_hide_it(self):
        for gap in ("  ", "\u00a0", "\t"):
            out = self.register_text({"p.csv": f"to{gap}be{gap}measured\n".encode("utf-8")})
            self.assertIn("REGISTER: 0 measured", out, repr(gap))

    def test_a_real_column_that_starts_with_todo_is_a_measurement(self):
        out = self.register_text({"real.csv": b"task,tokens\ntodo_count,30\nsaved 30 percent\n"})
        self.assertIn("REGISTER: 1 measured", out)
        self.assertNotIn("not counted", out)


class SelftestTests(unittest.TestCase):
    def test_selftest_passes(self):
        done = run(["--selftest"], HERE)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("LEVER MULTIPLIER OK", done.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
