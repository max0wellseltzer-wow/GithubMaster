"""Runs ghm_guard (C++) and the three Python guards it ports on the same events: same answers? how fast?

    python -B workshop/research/2026-11-30_cpp-floor/compare.py      (builds ghm_guard first; needs g++ or clang++)

Each event goes to the Python guards the way the plugin runs them (one process per guard whose matcher fits)
and to ghm_guard once. A mismatch is printed and the exit is 1. Then each side is timed over RUNS events.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
GUARDS = {"mainpush": ("Bash", "loadout/guards/mainpush/mainpush.refuse/mainpush_refuse.py"),
          "envdump": ("Bash", "loadout/guards/envdump/envdump.refuse/envdump_refuse.py"),
          "bigwrite": ("Write", "loadout/guards/bigwrite/bigwrite.cap/bigwrite_cap.py")}
RUNS = 40


def build() -> Path:
    exe = Path(tempfile.mkdtemp(prefix="ghm-cpp-")) / "ghm_guard"
    cxx = shutil.which("g++") or shutil.which("clang++")
    if not cxx:
        sys.exit("no g++ or clang++ on PATH")
    subprocess.run([cxx, "-O2", "-std=c++17", "-o", str(exe), str(HERE / "ghm_guard.cpp")], check=True)
    return exe


def events(top: Path) -> list:
    bash = lambda c: {"tool_name": "Bash", "tool_input": {"command": c}, "cwd": str(top)}  # noqa: E731
    write = lambda p, c: {"tool_name": "Write", "tool_input": {"file_path": p, "content": c}, "cwd": str(top)}  # noqa
    return [bash(c) for c in (
        "git push origin main", "git push", "git push origin feature", "git push origin HEAD:master",
        "git push origin +refs/heads/main", "git -C sub push origin main", "git push -u origin topic",
        "ls && git push origin master", "echo 'git push origin main'", "git push origin 'main",
        "env", "env FOO=1 make", "printenv", "printenv HOME", "printenv GITHUB_TOKEN", "set", "export -p",
        "cat .env", "cat .env.example", "cat config/.env.local", "tail -n 5 .env.production", "echo $HOME",
        "echo $API_KEY", "echo ${DB_PASSWORD}", "printf '%s' $SECRET_X", "ls -la | grep x", "",
        "git status; echo done", "cat README.md")] + [
        write(str(top / "a.txt"), "small"), write(str(top / "big.bin"), "x" * 1_000_001),
        write(str(top / "scratch/big.txt"), "x" * 1_000_001), write("data/n.bin", "a\0b"),
        write(str(top / "n.bin"), "a\0b"), write(str(top / "u.txt"), "café 😀 \"q\" \\ \n")]


def python_answer(ev: dict) -> str:
    for tool, script in GUARDS.values():
        if ev["tool_name"] != tool:
            continue
        run = subprocess.run([sys.executable, "-S", "-B", str(ROOT / script)], input=json.dumps(ev),
                             capture_output=True, text=True, encoding="utf-8")
        if run.stdout.strip():
            return run.stdout.strip()
    return ""


def native_answer(exe: Path, ev: dict) -> str:
    run = subprocess.run([str(exe)], input=json.dumps(ev), capture_output=True, text=True, encoding="utf-8")
    return run.stdout.strip()


def main() -> int:
    exe, top = build(), Path(tempfile.mkdtemp(prefix="ghm-cpp-repo-"))
    subprocess.run(["git", "init", "-q", "-b", "topic", str(top)], check=True)
    (top / "sub").mkdir()
    bad = 0
    corpus = events(top)
    for ev in corpus:
        py, cc = python_answer(ev), native_answer(exe, ev)
        if json.loads(py or "{}") != json.loads(cc or "{}"):
            bad += 1
            print(f"MISMATCH {json.dumps(ev)[:120]}\n  python: {py[:160]}\n  c++:    {cc[:160]}")
    denied = sum(bool(native_answer(exe, ev)) for ev in corpus)
    print(f"{len(corpus)} events, {denied} denied, {bad} mismatches")
    timed = [ev for ev in corpus if len(json.dumps(ev)) < 10_000][:RUNS]
    for name, answer in (("python", python_answer), ("c++", lambda ev: native_answer(exe, ev))):
        start = time.perf_counter()
        for ev in timed:
            answer(ev)
        print(f"{name:7} {1000 * (time.perf_counter() - start) / len(timed):6.1f} ms an event "
              "(all guards that fit, one after another)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
