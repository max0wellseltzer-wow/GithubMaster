"""End-to-end checks of lever_mult.py run as a command, in fresh folders, so each refused or counted case is seen
from the outside: exit code, stdout and stderr. Run with: python3 -I -B test_lever_mult.py
"""

from __future__ import annotations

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


class SelftestTests(unittest.TestCase):
    def test_selftest_passes(self):
        done = run(["--selftest"], HERE)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("LEVER MULTIPLIER OK", done.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
