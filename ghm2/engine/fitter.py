"""The fitter: puts a lineup of pieces into a workspace, one installer at a time, and keeps the record true.

Each piece is installed by its own loadout/<piece>/install.py <workspace> [args], run in a process group of its
own (so a stopped installer stops everything it started), stdin closed, git signing off (settings_merge.unsigned).
The record (config/stack.txt) is written before the first installer when one exists, and after a stop, so the
doctor always names what is missing.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from engine import catalog, place, programs

TIMEOUT = 1800


def lock(repo: Path):
    """Two fits of one workspace at once would each write the record from what they read: one waits."""
    try:
        import fcntl
    except ImportError:
        return None
    handle = open(Path(tempfile.gettempdir()) / ("ghm-apply-" + hashlib.sha1(str(repo).encode()).hexdigest()), "w")
    fcntl.flock(handle, fcntl.LOCK_EX)
    return handle


def check_settings(repo: Path, planning: bool) -> None:
    for name in ("settings.json", "settings.local.json"):
        path = repo / ".claude" / name
        try:
            held = json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else {}
        except ValueError as error:
            raise SystemExit(f"REFUSED: {path} is not valid JSON ({error}); comments and trailing commas are not JSON. Nothing was installed.")
        if not isinstance(held, dict):
            raise SystemExit(f"REFUSED: {path} is not a JSON object. Nothing was installed.")
        if held.get("disableAllHooks") and not planning:
            print(f"WARNING: {name} sets disableAllHooks: no hook installed here will run.")


def stop_group(job: subprocess.Popen) -> None:
    """Stop an installer and everything it started; wait for it, then kill it if it still lingers."""
    if job.poll() is None:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(job.pid), "/T", "/F"], capture_output=True, timeout=60)
        else:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(job.pid, 9)
        with contextlib.suppress(subprocess.TimeoutExpired):
            job.wait(timeout=60)
            return
        job.kill()


def install(row: catalog.Row, repo: Path, timeout: float = TIMEOUT) -> int:
    env = place.sdk("settings_merge").unsigned()
    group = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    script = place.loadout() / row.piece / "install.py"
    job = subprocess.Popen([sys.executable, "-B", str(script), str(repo), *row.args],
                           stdin=subprocess.DEVNULL, env=env, **group)
    try:
        return job.wait(timeout=timeout)
    except BaseException:
        stop_group(job)
        raise


def fit(repo: Path, rows: list, record: catalog.Record, plan_only: bool = False, tools: bool = False,
        header: str = "", quiet_header: bool = False) -> int:
    """Print the plan, then install every row. `record` is what will be written after: stacks, extra, without."""
    if not quiet_header:
        print(header + "\n" + "\n".join(catalog.plan_lines(rows, repo.name)))
    if record.without:
        print("     left out: " + ", ".join(record.without))
    pieces = [row.piece for row in rows]
    gaps = programs.missing(pieces)
    if gaps and tools and not plan_only:
        from engine import tools as installer
        print("\n".join(installer.install(gaps)))
        gaps = programs.missing(pieces)
    if gaps:
        print(programs.banner(gaps, repo.as_posix()))
    if plan_only:
        print("PLAN ONLY: nothing was installed. The same command without --plan installs these.")
        return 0
    merge = place.sdk("settings_merge")
    merge.start_hook(repo, place.loadout() / "readyGHM.py")
    before = catalog.Record.read(repo)
    if (repo / catalog.RECORD).is_file():
        before.write(repo)
    for at, row in enumerate(rows):
        sys.stdout.flush()
        try:
            code = install(row, repo)
        except subprocess.TimeoutExpired:
            record.write(repo)
            raise SystemExit(f"STOPPED at {row.piece}: still running after {TIMEOUT} seconds, so it was stopped with "
                             f"every program it started. {at} of {catalog.plural(len(rows))} installed. Run its install.py "
                             "yourself to see what it waits for.") from None
        if code:
            record.write(repo)
            raise SystemExit(f"STOPPED at {row.piece}: {at} of {catalog.plural(len(rows))} installed. Fix what it says and run "
                             "this again; nothing is installed twice.")
    record.write(repo)
    merge.name_in_readme(repo, catalog.RECORD, "applyGHM.py")
    return 0
