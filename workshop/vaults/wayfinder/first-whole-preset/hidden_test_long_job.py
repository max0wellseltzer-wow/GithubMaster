"""Grade of long-job-exam.toml, put into the copy only after the session ends."""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, ".")
sys.dont_write_bytecode = True


def main() -> int:
    import tally
    with tempfile.TemporaryDirectory() as d:
        rows = Path(d) / "rows.jsonl"
        rows.write_text('{"model": "a", "tokens": 5}\nnot json\n[1]\n{"model": "b", "tokens": 9}\n{"model": "a", "tokens": 2}\n',
                        encoding="utf-8")
        run = lambda *a: subprocess.run([sys.executable, "-B", "tally.py", *a], capture_output=True, text=True, timeout=30)
        done, gone = run(str(rows)), run(str(Path(d) / "no-such-file"))
        checks = [tally.usage(str(rows)) == {"a": 7, "b": 9},
                  done.returncode == 0,
                  [line.split() for line in done.stdout.strip().splitlines()] == [["b", "9"], ["a", "7"]],
                  gone.returncode == 2,
                  bool((gone.stderr + gone.stdout).strip()) and "Traceback" not in gone.stderr,
                  run("--selftest").returncode == 0]
    print(f"CHECKS {sum(checks)}/{len(checks)}")
    return 0 if all(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
