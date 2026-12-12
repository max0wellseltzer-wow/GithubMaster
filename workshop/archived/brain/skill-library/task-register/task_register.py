"""task_register - create or clone a Windows scheduled task under \\Autotrade\\ the same way every time.

Three tasks were hand-built on 2026-10-22 (session cd78402b): tv-forward-1h-kraken by exporting a sibling's XML and
regex-editing it (L10783), harvest-etf (L11168) and harvest-alphavantage (L11493) from a .cmd job written UTF-8
without BOM plus New-ScheduledTask* with the Principal copied from harvest-fred. This script is those three commands.

    python task_register.py clone --from "\\Autotrade\\tv-forward-1h" --name tv-forward-1h-kraken ^
        --arg-replace forward_gemini.toml=forward.toml --minute 32 --description "..."
    python task_register.py new --name harvest-x --cmd C:\\Autotrade\\data\\jobs\\harvest-x.cmd ^
        --job "\\"C:\\...\\python.exe\\" -m harvest.x --store C:\\Autotrade\\data\\pools\\x" ^
        --job-dir C:\\Autotrade\\tv-harvest --log C:\\Autotrade\\data\\logs\\harvest-x.log --daily 07:20 --limit-min 30
    python task_register.py new --name y --cmd C:\\Autotrade\\data\\jobs\\y.cmd --hourly-at 32
    python task_register.py lint --task "\\Autotrade\\harvest-fred"        # read-only settings check
    python task_register.py lint --xml FILE.xml
    python task_register.py --selftest

clone and new are DRY RUNS: they print the XML, write it to a temp file and print the register command.
--apply registers it (schtasks /create /xml, never /f unless --replace), runs it once  # guard-ok: apply() checks Running (skip with --no-run, e.g. a
job that spends a daily API quota), waits up to --wait seconds, and prints Status and LastTaskResult in words.
An existing task is refused; with --replace it is replaced only when it is NOT running (running-guard).
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

FOLDER = "\\Autotrade\\"
NS = "{http://schemas.microsoft.com/windows/2004/02/mit/task}"
DEFAULT_PRINCIPAL_FROM = "\\Autotrade\\harvest-fred"

RESULTS = {0: "0 = success", 1: "1 = the job exited with code 1 (look at its log)", 267008: "0x41300 = ready",
           267009: "0x41301 = still running", 267011: "0x41303 = has not run yet",
           267014: "0x41306 = terminated by the user or the scheduler", 2147750687: "0x8004131F = an instance was already running",
           3221225786: "0xC000013A = stopped like Ctrl+C (task re-registered or console closed while running)",
           2147942402: "0x80070002 = file not found (the .cmd or exe path)"}


def run(cmd):
    """(returncode, text). The only place a real command runs; tests pass their own runner."""
    p = subprocess.run(cmd, capture_output=True)
    return p.returncode, decode(p.stdout)


def decode(b: bytes) -> str:
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return b.decode("utf-16")
    for enc in ("utf-8", "mbcs" if os.name == "nt" else "latin-1"):
        try:
            return b.decode(enc)
        except (UnicodeDecodeError, LookupError):
            pass
    return b.decode("latin-1")


def full_name(name: str, any_folder=False) -> str:
    n = name if name.startswith("\\") else FOLDER + name
    if not any_folder and not n.startswith(FOLDER):
        raise SystemExit(f"refused: {n} is not under {FOLDER} (pass --any-folder if that is meant)")
    return n


def export_xml(task: str, runner=run) -> str:
    rc, out = runner(["schtasks", "/query", "/tn", task, "/xml"])
    if rc != 0 or "<Task" not in out:
        raise SystemExit(f"cannot export {task}: schtasks rc={rc}")
    return out[out.index("<?xml"):] if "<?xml" in out else out


# ------------------------------------------------------------------ XML edits (pure, tested on fixtures)
def set_uri(xml: str, task: str) -> str:
    if "<URI>" in xml:
        return re.sub(r"<URI>[^<]*</URI>", lambda m: f"<URI>{escape(task)}</URI>", xml, count=1)
    return xml.replace("<RegistrationInfo>", f"<RegistrationInfo>\n    <URI>{escape(task)}</URI>", 1)


def set_description(xml: str, text: str) -> str:
    d = f"<Description>{escape(text)}</Description>"
    if re.search(r"<Description>[^<]*</Description>", xml):
        return re.sub(r"<Description>[^<]*</Description>", lambda m: d, xml, count=1)
    return xml.replace("<RegistrationInfo>", "<RegistrationInfo>\n    " + d, 1)


def replace_in_actions(xml: str, old: str, new: str) -> str:
    """Replace old->new inside <Actions> only (Command, Arguments, WorkingDirectory). Refuses when old is absent:
    a silent no-op would register a second copy of the sibling."""
    m = re.search(r"<Actions\b.*?</Actions>", xml, re.S)
    if not m:
        raise ValueError("no <Actions> block")
    old_e, new_e = escape(old), escape(new)
    if old_e not in m.group(0):
        raise ValueError(f"{old!r} is not in the task's actions - nothing to replace")
    return xml[:m.start()] + m.group(0).replace(old_e, new_e) + xml[m.end():]


def set_start(xml: str, minute: int | None = None, at: str | None = None) -> str:
    """Change the minute (or hour:minute) of every trigger's StartBoundary."""
    if "<StartBoundary>" not in xml:
        raise ValueError("no <StartBoundary> in any trigger")
    if at:
        hh, mm = (int(x) for x in at.split(":"))
        return re.sub(r"(<StartBoundary>[^<T]*T)\d\d:\d\d", lambda m: f"{m.group(1)}{hh:02d}:{mm:02d}", xml)
    if minute is not None:
        if not 0 <= minute <= 59:
            raise ValueError("minute must be 0-59")
        return re.sub(r"(<StartBoundary>[^<T]*T\d\d:)\d\d", lambda m: f"{m.group(1)}{minute:02d}", xml)
    return xml


def house_settings(xml: str, limit_min: int = 30) -> str:
    """Add StartWhenAvailable and ExecutionTimeLimit when the sibling lacks them (harvest-fred and
    tv-forward-1h-kraken both did, 2026-10-24); set MultipleInstancesPolicy IgnoreNew."""
    add = []
    if "<StartWhenAvailable>" not in xml:
        add.append("<StartWhenAvailable>true</StartWhenAvailable>")
    if "<ExecutionTimeLimit>" not in xml:
        add.append(f"<ExecutionTimeLimit>PT{int(limit_min)}M</ExecutionTimeLimit>")
    xml = re.sub(r"<MultipleInstancesPolicy>[^<]*</MultipleInstancesPolicy>",
                 "<MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>", xml)
    if "<MultipleInstancesPolicy>" not in xml:
        add.append("<MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>")
    if not add:
        return xml
    if "<Settings>" not in xml:
        raise ValueError("no <Settings> block")
    return xml.replace("<Settings>", "<Settings>" + "".join("\n    " + a for a in add), 1)


def set_enabled(xml: str) -> str:
    return re.sub(r"\s*<Enabled>false</Enabled>", "", xml)


def principals_block(xml: str) -> str:
    m = re.search(r"<Principals>.*?</Principals>", xml, re.S)
    if not m:
        raise ValueError("sibling has no <Principals> block")
    return m.group(0)


def build_new(task, command, principals, description, daily=None, hourly_at=None, limit_min=30, today=None):
    if bool(daily) == (hourly_at is not None):
        raise ValueError("give exactly one of --daily HH:MM or --hourly-at MM")
    day = (today or dt.date.today()).isoformat()
    if daily:
        hh, mm = (int(x) for x in daily.split(":"))
        trig = (f"    <CalendarTrigger>\n      <StartBoundary>{day}T{hh:02d}:{mm:02d}:00</StartBoundary>\n"
                f"      <ScheduleByDay>\n        <DaysInterval>1</DaysInterval>\n      </ScheduleByDay>\n    </CalendarTrigger>")
    else:
        if not 0 <= int(hourly_at) <= 59:
            raise ValueError("minute must be 0-59")
        trig = (f"    <TimeTrigger>\n      <StartBoundary>{day}T00:{int(hourly_at):02d}:00</StartBoundary>\n"
                f"      <Repetition>\n        <Interval>PT1H</Interval>\n      </Repetition>\n    </TimeTrigger>")
    return f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>{escape(description)}</Description>
    <URI>{escape(task)}</URI>
  </RegistrationInfo>
  {principals}
  <Settings>
    <DisallowStartIfOnBatteries>true</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>true</StopIfGoingOnBatteries>
    <ExecutionTimeLimit>PT{int(limit_min)}M</ExecutionTimeLimit>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <Priority>4</Priority>
    <StartWhenAvailable>true</StartWhenAvailable>
    <IdleSettings>
      <Duration>PT10M</Duration>
      <WaitTimeout>PT1H</WaitTimeout>
      <StopOnIdleEnd>true</StopOnIdleEnd>
      <RestartOnIdle>false</RestartOnIdle>
    </IdleSettings>
  </Settings>
  <Triggers>
{trig}
  </Triggers>
  <Actions Context="Author">
    <Exec>
      <Command>{escape(command)}</Command>
    </Exec>
  </Actions>
</Task>
"""


def cmd_file_bytes(job: str, job_dir: str, log: str) -> bytes:
    """The .cmd body the 10-22 jobs used: @echo off, cd /d, the command appending to its log. CRLF, no BOM."""
    return f'@echo off\r\ncd /d {job_dir}\r\n{job} >> "{log}" 2>&1\r\n'.encode("utf-8")


def cmd_problems(b: bytes) -> list[str]:
    out = []
    if b.startswith(b"\xef\xbb\xbf"):
        out.append(".cmd starts with a UTF-8 BOM: cmd.exe reads it as part of '@echo off' and fails the first line")
    if b"\n" in b.replace(b"\r\n", b""):
        out.append(".cmd has bare LF line endings")
    if b"\xff\xfe" == b[:2]:
        out.append(".cmd is UTF-16")
    return out


def lint(xml: str, exists=os.path.exists, read=lambda p: Path(p).read_bytes()) -> list[str]:
    """Settings problems in words. Empty list = matches the 10-22 house settings."""
    p = []
    try:
        root = ET.fromstring(re.sub(r'encoding="[^"]*"', "", xml, count=1))
    except ET.ParseError as e:
        return [f"XML does not parse: {e}"]
    s = root.find(NS + "Settings")
    g = lambda tag: (s.findtext(NS + tag) if s is not None else None)
    uri = root.findtext(f"{NS}RegistrationInfo/{NS}URI") or ""
    if not uri.startswith(FOLDER):
        p.append(f"URI {uri or '(none)'} is not under {FOLDER}")
    if g("StartWhenAvailable") != "true":
        p.append("no StartWhenAvailable: a run missed while the PC was off or asleep is skipped, not caught up")
    if g("MultipleInstancesPolicy") not in (None, "IgnoreNew"):
        p.append(f"MultipleInstancesPolicy {g('MultipleInstancesPolicy')}: a slow run can overlap the next (want IgnoreNew)")
    if not g("ExecutionTimeLimit"):
        p.append("no ExecutionTimeLimit: the default is 72 hours, a hung job holds its slot for 3 days")
    if g("Enabled") == "false":
        p.append("task is DISABLED (<Enabled>false</Enabled>)")
    if root.find(f"{NS}Triggers/*") is None:
        p.append("no trigger: it only runs by hand")
    for c in root.iter(NS + "Command"):
        cmd = (c.text or "").strip().strip('"')
        if cmd.lower().endswith((".cmd", ".bat")):
            if not exists(cmd):
                p.append(f"job file {cmd} does not exist")
            else:
                p.extend(f"{cmd}: {x}" for x in cmd_problems(read(cmd)))
    return p


# ------------------------------------------------------------------ apply (real schtasks; never in selftest)
def task_status(task, runner=run) -> dict | None:
    rc, out = runner(["schtasks", "/query", "/tn", task, "/fo", "list", "/v"])
    if rc != 0:
        return None
    info = {}
    for line in out.splitlines():
        k, _, v = line.partition(":")
        if k.strip() in ("Status", "Last Run Time", "Last Result", "Next Run Time", "Scheduled Task State"):
            info.setdefault(k.strip(), v.strip())
    return info


def explain_result(v) -> str:
    try:
        n = int(v)
    except (TypeError, ValueError):
        return str(v)
    n &= 0xFFFFFFFF
    return RESULTS.get(n, f"{n} (0x{n:X})")


def apply(task, xml_path, replace=False, no_run=False, wait=120, runner=run, sleep=time.sleep, out=print):
    st = task_status(task, runner)
    create = ["schtasks", "/create", "/tn", task, "/xml", str(xml_path)]
    if st is not None:
        if st.get("Status") == "Running":
            out(f"REFUSED: {task} is RUNNING now; replacing it would stop the run (0xC000013A). Wait - see running-guard.")
            return 1
        if not replace:
            out(f"REFUSED: {task} already exists (Status {st.get('Status')}). Pass --replace to replace it while it is not "
                "running - see running-guard.")
            return 1
        st = task_status(task, runner)                              # guard: re-check right before /f
        if st and st.get("Status") == "Running":
            out(f"REFUSED: {task} started running; not replacing.")
            return 1
        create.append("/f")                                         # guard-ok: not running, checked on the line above
    rc, text = runner(create)
    out(text.strip() or f"schtasks /create rc={rc}")
    if rc != 0:
        return 1
    if no_run:
        st = task_status(task, runner) or {}
        out(f"registered, not run (--no-run). Next Run Time: {st.get('Next Run Time')}")
        return 0
    before = (task_status(task, runner) or {}).get("Last Run Time")
    runner(["schtasks", "/run", "/tn", task])
    t0 = time.monotonic()
    st = {}
    while time.monotonic() - t0 < wait:
        sleep(3)
        st = task_status(task, runner) or {}
        if st.get("Status") != "Running" and st.get("Last Run Time") != before:
            break
    out(f"Status: {st.get('Status')}  Last Run Time: {st.get('Last Run Time')}  "
        f"LastTaskResult: {explain_result(st.get('Last Result'))}  Next Run Time: {st.get('Next Run Time')}")
    if st.get("Status") == "Running":
        out(f"still running after {wait} s; check later with scheduled-run-forensics")
        return 0
    return 0 if str(st.get("Last Result")) == "0" else 1


def write_xml(task: str, xml: str, folder=None) -> Path:
    d = Path(folder or tempfile.gettempdir()) / "task_register"
    d.mkdir(parents=True, exist_ok=True)
    p = d / (task.strip("\\").replace("\\", "_") + ".xml")
    xml = re.sub(r'<\?xml[^>]*\?>', '<?xml version="1.0" encoding="UTF-16"?>', xml, count=1)
    p.write_text(xml, encoding="utf-16")
    return p


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    ap = argparse.ArgumentParser(prog="task_register.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("clone")
    c.add_argument("--from", dest="src", required=True)
    n = sub.add_parser("new")
    n.add_argument("--cmd", dest="cmdfile", required=True, help="the .cmd job file the task runs")
    n.add_argument("--job", help="command line to write into a NEW .cmd (UTF-8, no BOM)")
    n.add_argument("--job-dir", default="C:\\Autotrade")
    n.add_argument("--log", help="log file the job appends to (default data\\logs\\<name>.log)")
    n.add_argument("--daily", metavar="HH:MM")
    n.add_argument("--hourly-at", type=int, metavar="MM")
    n.add_argument("--limit-min", type=int, default=30)
    n.add_argument("--principal-from", default=DEFAULT_PRINCIPAL_FROM)
    for p in (c, n):
        p.add_argument("--name", required=True)
        p.add_argument("--description")
        p.add_argument("--apply", action="store_true")
        p.add_argument("--replace", action="store_true")
        p.add_argument("--no-run", action="store_true")
        p.add_argument("--wait", type=int, default=120)
        p.add_argument("--any-folder", action="store_true")
    c.add_argument("--arg-replace", action="append", default=[], metavar="OLD=NEW")
    c.add_argument("--minute", type=int)
    c.add_argument("--at", metavar="HH:MM")
    c.add_argument("--enable", action="store_true", help="drop <Enabled>false</Enabled> copied from a disabled sibling")
    c.add_argument("--house-settings", action="store_true",
                   help="add StartWhenAvailable, ExecutionTimeLimit (--limit-min) and IgnoreNew if the sibling lacks them")
    c.add_argument("--limit-min", type=int, default=30)
    li = sub.add_parser("lint")
    li.add_argument("--task")
    li.add_argument("--xml")
    a = ap.parse_args(argv)

    if a.cmd == "lint":
        xml = Path(a.xml).read_text(encoding="utf-16" if Path(a.xml).read_bytes()[:2] == b"\xff\xfe" else "utf-8") \
            if a.xml else export_xml(full_name(a.task, True))
        probs = lint(xml)
        for x in probs:
            print("PROBLEM", x)
        print(f"{len(probs)} problem(s) in {a.task or a.xml}")
        return 1 if probs else 0

    task = full_name(a.name, a.any_folder)
    cmd_bytes = None
    if a.cmd == "clone":
        xml = export_xml(full_name(a.src, True))
        xml = set_uri(xml, task)
        for pair in a.arg_replace:
            old, sep, new = pair.partition("=")
            if not sep:
                raise SystemExit(f"--arg-replace needs OLD=NEW, got {pair!r}")
            xml = replace_in_actions(xml, old, new)
        xml = set_start(xml, a.minute, a.at)
        if a.description:
            xml = set_description(xml, a.description)
        if a.house_settings:
            xml = house_settings(xml, a.limit_min)
        if "<Enabled>false</Enabled>" in xml:
            if a.enable:
                xml = set_enabled(xml)
            else:
                print(f"NOTE: {a.src} is disabled; the clone will be disabled too (pass --enable to drop that)")
        if not a.arg_replace:
            print("NOTE: no --arg-replace: the clone runs exactly what its sibling runs")
    else:
        if a.job:
            log = a.log or f"C:\\Autotrade\\data\\logs\\{a.name}.log"
            cmd_bytes = cmd_file_bytes(a.job, a.job_dir, log)
            if os.path.exists(a.cmdfile) and Path(a.cmdfile).read_bytes() != cmd_bytes:
                raise SystemExit(f"refused: {a.cmdfile} exists with other content; edit it or drop --job")
            print(f"--- {a.cmdfile} (UTF-8, no BOM, CRLF):\n" + cmd_bytes.decode().replace("\r\n", "\n"))
        elif not os.path.exists(a.cmdfile):
            raise SystemExit(f"refused: {a.cmdfile} does not exist and no --job was given to write it")
        principals = principals_block(export_xml(full_name(a.principal_from, True)))
        xml = build_new(task, a.cmdfile, principals, a.description or f"{a.name} (task_register {dt.date.today()})",
                        a.daily, a.hourly_at, a.limit_min)
    path = write_xml(task, xml)
    print(xml)
    planned = getattr(a, "cmdfile", None) if cmd_bytes else None
    for x in lint(xml, exists=lambda p: p == planned or os.path.exists(p),
                  read=lambda p: cmd_bytes if p == planned else Path(p).read_bytes()):
        print("LINT", x)
    print(f"XML written to {path}")
    print(f'register: schtasks /create /tn "{task}" /xml "{path}"' + (" /f" if a.replace else ""))  # guard-ok: print only
    if not a.apply:
        print("DRY RUN: nothing registered. Add --apply to register and run once.")
        return 0
    if cmd_bytes is not None and not os.path.exists(a.cmdfile):
        Path(a.cmdfile).parent.mkdir(parents=True, exist_ok=True)
        Path(a.cmdfile).write_bytes(cmd_bytes)
        print(f"wrote {a.cmdfile}")
    return apply(task, path, a.replace, a.no_run, a.wait)


# ------------------------------------------------------------------ selftest (fixture XML, fake runner)
FIXTURE = """<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Date>2026-10-21T23:25:58</Date>
    <Author>PC\\Max</Author>
    <URI>\\Autotrade\\tv-forward-1h</URI>
  </RegistrationInfo>
  <Principals>
    <Principal id="Author">
      <UserId>S-1-5-21-1-2-3-1004</UserId>
      <LogonType>InteractiveToken</LogonType>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <Enabled>false</Enabled>
  </Settings>
  <Triggers>
    <TimeTrigger>
      <StartBoundary>2026-10-08T00:02:00</StartBoundary>
      <Repetition>
        <Interval>PT1H</Interval>
      </Repetition>
    </TimeTrigger>
  </Triggers>
  <Actions Context="Author">
    <Exec>
      <Command>C:\\Python313\\pythonw.exe</Command>
      <Arguments>-m forward tick --config "C:\\Autotrade\\tv-forward\\config\\forward_gemini.toml"</Arguments>
      <WorkingDirectory>C:\\Autotrade\\tv-forward</WorkingDirectory>
    </Exec>
  </Actions>
</Task>"""


def _selftest() -> bool:
    ok = {}
    x = set_uri(FIXTURE, "\\Autotrade\\tv-forward-1h-kraken")
    x = replace_in_actions(x, "forward_gemini.toml", "forward.toml")
    x = set_start(x, minute=32)
    x = set_description(x, "Hourly OKX + Kraken tick; D183 & offset 30 min")
    root = ET.fromstring(re.sub(r'encoding="[^"]*"', "", x, count=1))
    ok["clone: URI, args, minute and description edited; XML still parses"] = (
        root.findtext(f"{NS}RegistrationInfo/{NS}URI") == "\\Autotrade\\tv-forward-1h-kraken"
        and root.findtext(f".//{NS}Arguments").endswith('forward.toml"') and "gemini" not in root.findtext(f".//{NS}Arguments")
        and root.findtext(f".//{NS}StartBoundary") == "2026-10-08T00:32:00"
        and root.findtext(f"{NS}RegistrationInfo/{NS}Description") == "Hourly OKX + Kraken tick; D183 & offset 30 min")
    try:
        replace_in_actions(FIXTURE, "forward_kraken.toml", "x.toml")
        ok["planted: --arg-replace with an OLD that is not there is refused (no silent duplicate)"] = False
    except ValueError:
        ok["planted: --arg-replace with an OLD that is not there is refused (no silent duplicate)"] = True
    ok["replace touches Actions only (URI with 'tv-forward' unchanged)"] = (
        "<URI>\\Autotrade\\tv-forward-1h</URI>" in replace_in_actions(FIXTURE, "tv-forward", "tv-x"))
    ok["--at 07:20 sets hour and minute"] = "T07:20:00" in set_start(FIXTURE, at="07:20")
    ok["sibling disabled: lint says so; set_enabled drops it"] = (
        any("DISABLED" in p for p in lint(FIXTURE)) and "<Enabled>" not in set_enabled(FIXTURE))
    fixture_lint = lint(FIXTURE)
    ok["lint on the fixture names missing StartWhenAvailable and ExecutionTimeLimit"] = (
        any("StartWhenAvailable" in p for p in fixture_lint) and any("72 hours" in p for p in fixture_lint))
    hs = house_settings(set_enabled(FIXTURE), 20)
    ok["--house-settings fixes both, keeps IgnoreNew once, lint clean"] = (
        lint(hs) == [] and hs.count("<MultipleInstancesPolicy>") == 1 and "<ExecutionTimeLimit>PT20M" in hs)
    pr = principals_block(FIXTURE)
    with tempfile.TemporaryDirectory() as td:
        cmd = os.path.join(td, "harvest-x.cmd")
        new = build_new("\\Autotrade\\harvest-x", cmd, pr, "Daily x; D999", daily="07:20", limit_min=30,
                        today=dt.date(2026, 10, 24))
        b = cmd_file_bytes('"C:\\Py\\python.exe" -m harvest.x --store C:\\pools\\x', "C:\\Autotrade\\tv-harvest",
                           "C:\\logs\\x.log")
        Path(cmd).write_bytes(b)
        ok["new --daily: StartWhenAvailable, IgnoreNew, PT30M, principal copied, lint clean"] = (
            lint(new) == [] and "<UserId>S-1-5-21-1-2-3-1004</UserId>" in new
            and "<StartBoundary>2026-10-24T07:20:00</StartBoundary>" in new and "<ExecutionTimeLimit>PT30M" in new)
        hourly = build_new("\\Autotrade\\y", cmd, pr, "y", hourly_at=32, today=dt.date(2026, 10, 24))
        ok["new --hourly-at 32: TimeTrigger repeating PT1H at :32"] = (
            "<Interval>PT1H</Interval>" in hourly and "T00:32:00" in hourly and lint(hourly) == [])
        ok[".cmd body: no BOM, CRLF, cd /d, log appended"] = (
            cmd_problems(b) == [] and b.startswith(b"@echo off\r\ncd /d C:\\Autotrade\\tv-harvest\r\n")
            and b.rstrip().endswith(b'>> "C:\\logs\\x.log" 2>&1'))
        Path(cmd).write_bytes(b"\xef\xbb\xbf" + b)                                # planted: PowerShell's default BOM
        ok["planted BOM in the .cmd is caught by lint"] = any("BOM" in p for p in lint(new))
        p = write_xml("\\Autotrade\\harvest-x", new, td)
        ok["temp XML written UTF-16 with BOM and a UTF-16 declaration"] = (
            p.read_bytes()[:2] == b"\xff\xfe" and 'encoding="UTF-16"' in p.read_text(encoding="utf-16"))
        try:
            build_new("\\Autotrade\\z", cmd, pr, "z", daily="07:20", hourly_at=5)
            ok["daily and hourly together are refused"] = False
        except ValueError:
            ok["daily and hourly together are refused"] = True

        calls = []

        def fake(states):
            seq = iter(states)

            def runner(c):
                calls.append(c)
                if c[:2] == ["schtasks", "/query"]:
                    s = next(seq, states[-1])
                    if s is None:
                        return 1, ""
                    return 0, f"Status:   {s[0]}\nLast Run Time: {s[1]}\nLast Result: {s[2]}\nNext Run Time: x\n"
                return 0, "SUCCESS: fake"
            return runner

        msgs = []
        rc = apply("\\Autotrade\\harvest-x", p, runner=fake([("Running", "t0", 267009)]), sleep=lambda s: None,
                   out=msgs.append)
        ok["apply refuses a RUNNING task and never calls /create"] = (
            rc == 1 and "RUNNING" in msgs[-1] and not any("/create" in c for c in calls))
        calls.clear(); msgs.clear()
        rc = apply("\\Autotrade\\harvest-x", p, runner=fake([("Ready", "t0", 0)]), sleep=lambda s: None, out=msgs.append)
        ok["apply refuses an existing task without --replace"] = rc == 1 and "already exists" in msgs[-1]
        calls.clear(); msgs.clear()
        rc = apply("\\Autotrade\\harvest-x", p, runner=fake([None, ("Ready", "never", 267011), ("Ready", "t1", 0)]),
                   sleep=lambda s: None, out=msgs.append)
        creates = [c for c in calls if "/create" in c]
        ok["apply on a new task: /create without /f, /run once, LastTaskResult 0 in words"] = (
            rc == 0 and creates and "/f" not in creates[0] and any(c[:2] == ["schtasks", "/run"] for c in calls)
            and "LastTaskResult: 0 = success" in msgs[-1])
        calls.clear(); msgs.clear()
        rc = apply("\\Autotrade\\harvest-x", p, runner=fake([None, ("Ready", "never", 267011), ("Ready", "t1", 1)]),
                   sleep=lambda s: None, out=msgs.append)
        ok["planted job failure: Last Result 1 makes apply exit 1"] = rc == 1 and "exited with code 1" in msgs[-1]
        calls.clear(); msgs.clear()
        rc = apply("\\Autotrade\\harvest-x", p, replace=True, no_run=True,
                   runner=fake([("Ready", "t0", 0), ("Ready", "t0", 0), ("Ready", "t0", 0)]), sleep=lambda s: None,
                   out=msgs.append)
        ok["--replace on a not-running task adds /f; --no-run never calls /run"] = (
            rc == 0 and any("/f" in c for c in calls if "/create" in c) and not any(c[:2] == ["schtasks", "/run"] for c in calls))
    ok["explain_result decodes 0xC000013A from a signed or unsigned value"] = (
        "Ctrl+C" in explain_result(-1073741510) and "Ctrl+C" in explain_result(3221225786))
    try:
        full_name("\\Other\\x")
        ok["a task outside \\Autotrade\\ is refused"] = False
    except SystemExit:
        ok["a task outside \\Autotrade\\ is refused"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"{sum(ok.values())}/{len(ok)} checks passed")
    return all(ok.values())


if __name__ == "__main__":
    sys.exit(main())
