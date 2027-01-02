"""record - write a new version of a cloud environment or of the scheduled tasks, only if something changed.

    python cloud-environment/record.py env   <folder> <saved.json> --who "<who asked>" --why "<why>"
    python cloud-environment/record.py tasks <folder> <saved.json> --who "<who asked>" --why "<why>"
    python cloud-environment/record.py --selftest

<saved.json>: the get_environment (env) or list_triggers (tasks; default listing, limit 100) result, saved to a
file as it came. The default listing leaves out one-time tasks that already fired: they are not recorded.
<folder>: the record's folder in cloud-environment/, e.g. cloud-environment/GithubMaster-research.

It renders the record's files, compares them to the newest version folder, and:
  - nothing changed: says so and writes nothing
  - something changed: writes versions/vNNN_<today>/ (one number higher), prints what changed, and adds
    one line to the folder's CHANGELOG.md. An old version folder is never touched.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import datetime
import difflib
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path


def render_env(d: dict) -> dict[str, str]:
    net = d.get("network") or {}
    lines = [f"# Network: {d.get('name')} ({d.get('environment_id')})", ""]
    lines.append(f"- Access: {net.get('type')}")
    if net.get("type") == "limited":
        lines.append(f"- Package registries allowed: {'yes' if net.get('allow_package_managers') else 'no'}")
        lines.append(f"- MCP server hosts allowed: {'yes' if net.get('allow_mcp_servers') else 'no'}")
    secrets = d.get("network_secrets") or []
    lines.append(f"- Network secrets saved: {', '.join(h for s in secrets for h in (s.get('hosts') or [s.get('host', '?')])) or 'none'}")
    lines.append(f"- Repositories: {', '.join(d.get('repositories') or []) or 'none'}")
    hosts = net.get("allowed_hosts") or []
    if net.get("type") == "limited":
        lines += ["", f"## Allowed hosts ({len(hosts)})", ""] + hosts
    files = {"network.md": "\n".join(lines) + "\n"}
    names = d.get("environment_variable_names")
    files["variables.md"] = "# Variables (names only: values are never returned)\n\n" + (
        "not returned (only the environment a session runs in shows them)" if names is None
        else "\n".join(names) or "none") + "\n"
    script = d.get("setup_script")
    if script is not None:
        files["setup-script.sh"] = script if script.endswith("\n") else script + "\n"
    else:
        files["setup-script.sh"] = f"# has_setup_script: {d.get('has_setup_script')}. The text is returned only for the\n" \
                                   "# environment a session runs in.\n"
    return files


# Fields that change on their own (next fire time, last run): left out, or every record would be a new version.
MOVING = {"next_run_at", "updated_at", "last_run", "last_fired_at", "api_token_hint"}


def cell(s) -> str:
    return str(s or "").replace("\n", " ").replace("|", "/")


def render_tasks(d: dict) -> dict[str, str]:
    """tasks.md: one row per task, to read. tasks.json: every field but MOVING, full prompts, to compare and restore."""
    # A one-time reminder a session set for itself (a PR check-in) lives hours and belongs to that session: left out,
    # or the record would change every day. Kept: recurring tasks and tasks that start a new session.
    lasting = [t for t in d.get("data") or [] if t.get("cron_expression") or not t.get("persistent_session_id")]
    tasks = sorted(lasting, key=lambda t: (t.get("name") or "", t.get("id") or ""))
    rows = ["# Scheduled tasks", "", "Full settings and prompts: tasks.json.", "",
            "| Name | On | When | Ended | Fires into |", "|---|---|---|---|---|"]
    for t in tasks:
        when = t.get("cron_expression") or t.get("run_once_at") or "on demand"
        into = t.get("persistent_session_id") or "a new session"
        rows.append(f"| {cell(t.get('name'))} | {'yes' if t.get('enabled') else 'no'} | {cell(when)} | "
                    f"{cell(t.get('ended_reason'))} | {cell(into)} |")
    full = [{k: v for k, v in t.items() if k not in MOVING} for t in tasks]
    return {"tasks.md": "\n".join(rows) + "\n", "tasks.json": json.dumps(full, indent=1, sort_keys=True) + "\n"}


# A value set to a name that says it is a secret, written out (not $OTHER, not a path to a file that holds it).
NAMED = re.compile(r"(?i)\b([A-Za-z0-9_]*(?:TOKEN|SECRET|PASSWORD|API_?KEY)[A-Za-z0-9_]*=)(\\?[\"']?)(?![$/\[])[^\s\"'\\$;]{8,}")


def redact(text: str) -> str:
    """The record keeps no secret (the folder's rule): the key shapes secrets.write refuses, and named values."""
    sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "loadout" / "guards" / "secrets" / "secrets.write")]
    try:
        from secrets_write import KINDS
    finally:
        del sys.path[0]
    text = re.sub(r"-----BEGIN [A-Z ]*PRIVATE KEY(?: BLOCK)?-----.*?(?:-----END [A-Z ]*PRIVATE KEY(?: BLOCK)?-----|\Z)",
                  "[redacted]", text, flags=re.S)
    for name, pattern in KINDS:
        if name != "private key":
            text = re.sub(pattern, "[redacted]@" if name == "password in a URL" else "[redacted]", text)
    return NAMED.sub(r"\1\2[redacted]", text)


def newest(folder: Path) -> Path | None:
    vs = sorted((folder / "versions").glob("v[0-9][0-9][0-9]_*"))
    return vs[-1] if vs else None


def record(kind: str, folder: Path, data: dict, who: str, why: str, today: str) -> str:
    rendered = (render_env if kind == "env" else render_tasks)(data)
    files = {name: redact(text) for name, text in rendered.items()}
    hidden = [name for name in files if files[name] != rendered[name]]
    who, why = redact(who), redact(why)
    note = f"; a secret was redacted in {', '.join(hidden)}: move it to the environment's own secrets" if hidden else ""
    last = newest(folder)
    changed = []
    for name, text in files.items():
        old = (last / name).read_text(encoding="utf-8") if last and (last / name).exists() else ""
        if old != text:
            changed.append(name)
            print("".join(difflib.unified_diff(old.splitlines(True), text.splitlines(True),
                                               f"{last.name if last else 'none'}/{name}", f"new/{name}")))
    if not changed:
        return f"no change since {last.name}: nothing written{note}"
    num = int(re.match(r"v(\d+)", last.name).group(1)) + 1 if last else 1
    new = folder / "versions" / f"v{num:03d}_{today}"
    # Written in a hidden folder first, renamed last: a crash leaves no half version for the next run to compare to.
    part = folder / "versions" / f".part_v{num:03d}"
    if part.exists():  # left by a crashed run: never a version, only this tool's own scratch
        shutil.rmtree(part)
    part.mkdir(parents=True)
    for name, text in files.items():
        (part / name).write_text(text, encoding="utf-8")
    log = folder / "CHANGELOG.md"
    if not log.exists():
        log.write_text("# Changelog\n\nOne line per version. Newest at bottom. Never edit or delete a line.\n\n"
                       "| Version | Date | What changed | Who asked | Why |\n|---|---|---|---|---|\n", encoding="utf-8")
    with log.open("a", encoding="utf-8") as f:
        f.write(f"| v{num:03d} | {today} | {', '.join(changed)} | {cell(who)} | {cell(why)} |\n")
    part.rename(new)
    return f"wrote {new} ({', '.join(changed)} changed){note}"


def selftest() -> int:
    env = {"name": "T", "environment_id": "env_1", "network": {"type": "limited", "allowed_hosts": ["a.com"]},
           "environment_variable_names": ["X"], "setup_script": "echo hi"}
    with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
        f = Path(tmp) / "T"
        r1 = record("env", f, env, "me", "first", "2026-01-01")
        r2 = record("env", f, env, "me", "again", "2026-01-02")
        env["network"]["allowed_hosts"].append("b.com")
        r3 = record("env", f, env, "me", "host", "2026-01-03")
        v1 = (f / "versions" / "v001_2026-01-01" / "network.md").read_text()
        log = (f / "CHANGELOG.md").read_text().splitlines()
        ok = ("wrote" in r1 and "no change" in r2 and "v002_2026-01-03" in r3 and "b.com" not in v1
              and len([l for l in log if l.startswith("| v0")]) == 2 and "network.md" in log[-1])
        # Tasks: a change deep in a prompt, or to the model, is a change; a new fire time alone is not.
        g = Path(tmp) / "tasks"
        task = {"id": "t1", "name": "A", "enabled": True, "next_run_at": "1", "model": "m1",
                "derived_state": {"prompt": "x" * 300}}
        record("tasks", g, {"data": [task]}, "me", "a|b", "2026-01-01")
        task["next_run_at"] = "2"
        t2 = record("tasks", g, {"data": [task]}, "me", "w", "2026-01-02")
        task["derived_state"]["prompt"] = "x" * 200 + "y" * 100
        t3 = record("tasks", g, {"data": [task]}, "me", "w", "2026-01-03")
        task["derived_state"]["model"] = "m2"  # where the real list_triggers puts it
        (g / "versions" / ".part_v003").mkdir()  # a crashed run's leftover must not block the next
        t4 = record("tasks", g, {"data": [task]}, "me", "w", "2026-01-04")
        task["last_fired_at"] = "now"
        reminder = {"id": "r1", "name": "Re-check PR", "run_once_at": "x", "persistent_session_id": "s1"}
        t5 = record("tasks", g, {"data": [task, reminder]}, "me", "w", "2026-01-05")
        weekly = {"id": "w1", "name": "Weekly", "cron_expression": "0 5 * * 1", "persistent_session_id": "s1"}
        fresh = {"id": "f1", "name": "Fresh", "run_once_at": "x"}
        t6 = record("tasks", g, {"data": [task, reminder, weekly, fresh]}, "me", "w", "2026-01-06")
        kept = (g / "versions" / "v004_2026-01-06" / "tasks.md").read_text()
        glog = (g / "CHANGELOG.md").read_text().splitlines()
        ok = ok and "v004" in t6 and "Weekly" in kept and "Fresh" in kept and "Re-check PR" not in kept
        ok = ok and "no change" in t2 and "v002" in t3 and "v003" in t4 and "no change" in t5 and "a/b" in next(l for l in glog if l.startswith("| v001")) \
            and not list((g / "versions").glob(".part_*"))
        made_up = "ghp_" + "Q7rT2mXc9VbN4kLp8sWd" + "3HjF6gZa1YeU0iOq"
        secret = {**env, "setup_script": f"export GH_TOKEN={made_up}\nexport API_KEY='{made_up[4:]}'\nexport TOKEN=$OTHER\necho hi"}
        s = Path(tmp) / "S"
        told = record("env", s, secret, "me", f"rotated {made_up}", "2026-01-01")
        stored = "".join(p.read_text(encoding="utf-8") for p in s.rglob("*") if p.is_file())
        ok = ok and made_up[4:] not in stored and "export GH_TOKEN=[redacted]" in stored and "export TOKEN=$OTHER" in stored \
            and "echo hi" in stored and "redacted" in told and "no change" in record("env", s, secret, "me", "w", "2026-01-02")
    print("selftest", "ok" if ok else "FAILED")
    return 0 if ok else 1


def main() -> int:
    if "--selftest" in sys.argv:
        return selftest()
    p = argparse.ArgumentParser()
    p.add_argument("kind", choices=["env", "tasks"])
    p.add_argument("folder", type=Path)
    p.add_argument("saved", type=Path)
    p.add_argument("--who", required=True)
    p.add_argument("--why", required=True)
    a = p.parse_args()
    data = json.loads(a.saved.read_text(encoding="utf-8"))
    print(record(a.kind, a.folder, data, a.who, a.why, datetime.date.today().isoformat()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
