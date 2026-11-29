"""access_check - one READ-ONLY probe pass answering "what can this session reach right now?", one evidence line per
probe (backs the access-check skill).

Probes (each has a timeout; any error degrades to UNKNOWN with the reason, never a crash):
  github    `gh auth status` -> the ACCOUNT NAME only (token lines are never read past the regex, never printed);
            `git ls-remote --heads origin` in the Autotrade root -> can this session reach the origin repo
  network   HEAD https://github.com (5 s)
  data      every folder under the data root with its newest file's mtime and age (walk capped per folder)
  pen       `python -m tv_core.writer status` run from the Autotrade root
  peers     live Claude sessions on this PC via the session-roster skill (ACTIVE = transcript written < 10 min ago)
  nightly   `schtasks /query /tn AutotradeNightly /v /fo LIST` -> last run, last result (decoded), next run
  beyond    what this session CANNOT reach (phone, other devices, other PCs' files) - NOT REACHABLE with the reason

    python access_check.py --all                             # every probe (no args = the selftest)
    python access_check.py --question "can you see my github"  # only the probes the question's keywords pick
    python access_check.py [--autotrade DIR] [--data DIR] [--projects DIR] [--task NAME] [--json]
    python access_check.py --selftest

Defaults: --autotrade = $AUTOTRADE_ROOT, else the Autotrade folder at the home drive's root; --data = <autotrade>/data;
--projects = ~/.claude/projects; --task = AutotradeNightly. Reads only: no probe writes, claims, or pushes. Exit 0.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
SK = Path(__file__).resolve().parents[1]

PROBES = ["github", "network", "data", "pen", "peers", "nightly", "beyond"]
KEYWORDS = {
    "github": ["git", "repo", "origin", "push", "pull", "commit", "issue", "mailbox"],
    "network": ["internet", "network", "online", "web", "connect", "git", "download", "api"],
    "data": ["data", "price", "history", "candle", "bar", "stock", "crypto", "cache", "file", "folder", "fresh"],
    "pen": ["pen", "writer", "writing", "lock", "land"],
    "peers": ["session", "claude", "peer", "instance", "operating", "running", "alive", "max-a", "window", "agent"],
    "nightly": ["nightly", "schedul", "task", "job", "cron", "overnight", "running", "refresh"],
    "beyond": ["phone", "device", "laptop", "mobile", "tablet", "ipad", "iphone", "android", "other pc", "computer"],
}
TASK_RESULTS = {0: "success", 1: "incorrect function / generic failure", 0x41301: "currently running",
                0x41302: "task disabled", 0x41303: "has not run yet", 0x41306: "terminated by a user",
                0x8004131F: "an instance was already running", 0xC000013A: "killed by Ctrl-C / console closed",
                0x800710E0: "operator or administrator refused the request"}


def default_autotrade() -> Path:
    env = os.environ.get("AUTOTRADE_ROOT")
    return Path(env) if env else Path(Path.home().anchor) / "Autotrade"


def run(cmd: list, timeout: float = 15, cwd=None) -> tuple:
    """(exit, stdout+stderr). Raises on missing binary / timeout - callers turn that into UNKNOWN."""
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd, encoding="utf-8",
                       errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def line(probe: str, status: str, summary: str, evidence: str) -> dict:
    return {"probe": probe, "status": status, "summary": summary, "evidence": evidence}


def _guard(probe: str, fn, *a):
    try:
        return fn(*a)
    except subprocess.TimeoutExpired as ex:
        return [line(probe, "UNKNOWN", "probe timed out", f"timeout after {ex.timeout}s: {' '.join(map(str, ex.cmd))[:80]}")]
    except Exception as ex:                                     # every probe degrades to UNKNOWN, never a crash
        return [line(probe, "UNKNOWN", "probe failed", f"{type(ex).__name__}: {str(ex)[:120]}")]


def mask_url(u: str) -> str:
    return re.sub(r"//[^/@\s]+@", "//***@", u.strip())


def probe_github(cfg: dict, runner=run) -> list:
    out = []
    rc, txt = runner(["gh", "auth", "status"], 15)
    m = re.search(r"Logged in to (\S+) (?:account|as) ([A-Za-z0-9-]+)", txt)
    if m:
        out.append(line("github", "REACHABLE", f"gh logged in as {m.group(2)} on {m.group(1)}",
                        "gh auth status (account name only; token lines not shown)"))
    else:
        out.append(line("github", "NOT REACHABLE" if rc else "UNKNOWN", "gh is not logged in",
                        f"gh auth status exit {rc}"))
    root = Path(cfg["autotrade"])
    if not (root / ".git").exists():
        out.append(line("github", "UNKNOWN", "origin repo not checked", f"no git repo at {root}"))
        return out
    rc_u, url = runner(["git", "-C", str(root), "remote", "get-url", "origin"], 10)
    rc_l, ls = runner(["git", "-C", str(root), "ls-remote", "--heads", "origin"], 25)
    heads = len([x for x in ls.splitlines() if "\trefs/heads/" in x])
    out.append(line("github", "REACHABLE" if rc_l == 0 else "NOT REACHABLE",
                    f"origin {mask_url(url) if rc_u == 0 else '?'} " + (f"answers ({heads} branches)" if rc_l == 0
                                                                        else "did not answer"),
                    f"git ls-remote --heads origin exit {rc_l}" + ("" if rc_l == 0 else f": {ls.strip()[:100]}")))
    return out


def probe_network(cfg: dict, head=None) -> list:
    url = "https://github.com"

    def _head(u, t):
        with urllib.request.urlopen(urllib.request.Request(u, method="HEAD"), timeout=t) as r:
            return r.status
    t0 = time.monotonic()
    try:
        status = (head or _head)(url, 5)
    except Exception as ex:
        return [line("network", "NOT REACHABLE", f"{url} did not answer", f"HEAD {url}: {type(ex).__name__}: "
                                                                          f"{str(ex)[:80]}")]
    return [line("network", "REACHABLE", f"{url} answered HTTP {status}",
                 f"HEAD {url} in {time.monotonic() - t0:.1f}s")]


def newest(folder: Path, cap: int = 200_000, budget: float = 8.0) -> tuple:
    """(newest mtime or None, files seen, complete?) - os.scandir walk, capped by entries and seconds."""
    best, seen, stack, t0 = None, 0, [folder], time.monotonic()
    while stack:
        if seen >= cap or time.monotonic() - t0 > budget:
            return best, seen, False
        try:
            with os.scandir(stack.pop()) as it:
                for e in it:
                    if e.is_dir(follow_symlinks=False):
                        stack.append(e.path)
                    elif e.is_file(follow_symlinks=False):
                        seen += 1
                        mt = e.stat().st_mtime
                        best = mt if best is None or mt > best else best
        except OSError:
            continue
    return best, seen, True


def age_str(sec: float) -> str:
    return f"{sec / 86400:.1f} d" if sec >= 86400 else f"{sec / 3600:.1f} h" if sec >= 3600 else f"{sec / 60:.0f} min"


def probe_data(cfg: dict, now=None) -> list:
    root, now = Path(cfg["data"]), now or time.time()
    if not root.is_dir():
        return [line("data", "NOT REACHABLE", "data root missing", f"no folder {root}")]
    out = []
    for d in sorted(p for p in root.iterdir() if p.is_dir()):
        mt, n, full = newest(d)
        if mt is None:
            out.append(line("data", "REACHABLE", f"{d.name}/ is empty", f"{d} (0 files)"))
            continue
        when = dt.datetime.fromtimestamp(mt).strftime("%Y-%m-%d %H:%M")
        out.append(line("data", "REACHABLE", f"{d.name}/ newest file {when} ({age_str(now - mt)} old)",
                        f"{n}{'' if full else '+'} files walked" + ("" if full else " (capped - newest may be later)")))
    return out or [line("data", "REACHABLE", "data root has no sub-folders", str(root))]


def probe_pen(cfg: dict, runner=run) -> list:
    rc, txt = runner([sys.executable, "-B", "-m", "tv_core.writer", "status"], 20, str(cfg["autotrade"]))
    m = re.search(r"Writer:\s*(.+)", txt)
    if rc != 0 or not m:
        return [line("pen", "UNKNOWN", "pen status unreadable", f"tv_core.writer status exit {rc}: {txt.strip()[:100]}")]
    held = m.group(1).strip()
    return [line("pen", "INFO", "pen FREE" if held == "NONE" else f"pen HELD by {held}",
                 f"python -m tv_core.writer status (in {cfg['autotrade']})")]


def probe_peers(cfg: dict) -> list:
    sys.path.insert(0, str(SK / "session-roster"))
    from roster import roster
    r = roster(Path(cfg["projects"]), hours=24, active_min=10)
    act = [s for s in r["sessions"] if s["status"] == "ACTIVE"]
    names = ", ".join(f"{(s['name'] or s['id'][:8])[:40]}" for s in act[:8])
    return [line("peers", "INFO", f"{len(act)} Claude session(s) ACTIVE in the last 10 min" + (f": {names}" if act else ""),
                 f"session-roster over {cfg['projects']} ({len(r['sessions'])} touched in 24 h; this session counts "
                 f"itself)")]


def parse_schtasks(txt: str) -> dict:
    return {k.strip(): v.strip() for k, _, v in (ln.partition(":") for ln in txt.splitlines()) if _}


def probe_nightly(cfg: dict, runner=run) -> list:
    task = cfg["task"]
    rc, txt = runner(["schtasks", "/query", "/tn", task, "/v", "/fo", "LIST"], 20)
    f = parse_schtasks(txt)
    if rc != 0 or "Last Result" not in f:
        return [line("nightly", "UNKNOWN", f"task {task} not readable", f"schtasks exit {rc}: {txt.strip()[:100]}")]
    try:
        code = int(f["Last Result"])
    except ValueError:
        return [line("nightly", "UNKNOWN", f"unparsed Last Result {f['Last Result']!r}", "schtasks /v /fo LIST")]
    u = code & 0xFFFFFFFF
    meaning = TASK_RESULTS.get(u, "unknown code")
    status = "OK" if code == 0 else "INFO" if u == 0x41301 else "FAILED"
    return [line("nightly", status, f"{task} last run {f.get('Last Run Time', '?')} -> {code} (0x{u:08X}, {meaning}); "
                                    f"status {f.get('Status', '?')}; next {f.get('Next Run Time', '?')}",
                 f"schtasks /query /tn {task} /v /fo LIST")]


def probe_beyond(cfg: dict) -> list:
    why = "this session runs on this PC only; no device link, sync folder or connector to it is configured here"
    return [line("beyond", "NOT REACHABLE", "your phone's files", why),
            line("beyond", "NOT REACHABLE", "other devices / other PCs' local files", why),
            line("beyond", "NOT REACHABLE", "cloud Claude sessions' private workspaces",
                 "they are separate sandboxes - reachable only through what they push or post on GitHub issue 41")]


def pick(question: str) -> list:
    q = (question or "").lower()
    chosen = [p for p in PROBES if any(re.search(r"(?<![a-z])" + re.escape(k), q) for k in KEYWORDS[p])]
    return chosen or list(PROBES)


def check(cfg: dict, probes=None, runner=run, head=None) -> list:
    fns = {"github": lambda: probe_github(cfg, runner), "network": lambda: probe_network(cfg, head),
           "data": lambda: probe_data(cfg), "pen": lambda: probe_pen(cfg, runner), "peers": lambda: probe_peers(cfg),
           "nightly": lambda: probe_nightly(cfg, runner), "beyond": lambda: probe_beyond(cfg)}
    out = []
    for p in probes or PROBES:
        out += _guard(p, fns[p])
    return out


def render(rows: list) -> str:
    return "\n".join(f"{r['status']:<13} {r['probe']:<8} {r['summary']}\n{'':22}evidence: {r['evidence']}" for r in rows)


def _selftest() -> bool:
    import shutil
    import tempfile
    ok = {}
    tmp = Path(tempfile.mkdtemp(prefix="access_check_"))
    try:
        tok = "gh" + "o_" + "Z" * 36                                         # planted token shape, built at run time
        gh_txt = (f"github.com\n  \u2713 Logged in to github.com account octo-max (keyring)\n  - Token: {tok}\n")
        auto = tmp / "auto"
        (auto / ".git").mkdir(parents=True)

        def fake(cmd, timeout=0, cwd=None):
            if cmd[:2] == ["gh", "auth"]:
                return 0, gh_txt
            if "get-url" in cmd:
                return 0, "https://user:secret" + "@" + "github.com/octo/autotrade.git\n"   # built: no email shape
            if "ls-remote" in cmd:
                return 0, "abc\trefs/heads/main\ndef\trefs/heads/dev\n"
            if "tv_core.writer" in cmd:
                return 0, "Writer: max-a1 landing (pid 9, host PC) since 2026-10-16T01:00Z\n"
            if cmd[0] == "schtasks":
                return 0, "TaskName:  \\AutotradeNightly\nLast Run Time:  10/16/2026 2:00:00 AM\nLast Result:  -1073741510\n"
            raise FileNotFoundError(cmd[0])
        cfg = {"autotrade": auto, "data": tmp / "data", "projects": tmp / "proj", "task": "AutotradeNightly"}
        rows = check(cfg, ["github"], runner=fake)
        text = render(rows)
        ok["github - account name shown, token and URL password never printed, origin reachable"] = (
            "octo-max" in text and tok not in text and "secret" not in text and "2 branches" in text)

        def missing(*_a, **_k):
            raise FileNotFoundError("gh")

        def slow(cmd, timeout=0, cwd=None):
            raise subprocess.TimeoutExpired(cmd, timeout)
        r1, r2 = check(cfg, ["github"], runner=missing), check(cfg, ["nightly"], runner=slow)
        ok["planted failures - a missing binary and a timeout degrade to UNKNOWN, no crash"] = (
            r1[0]["status"] == "UNKNOWN" and r2[0]["status"] == "UNKNOWN" and "timeout" in r2[0]["evidence"])
        (tmp / "data" / "stocks" / "deep").mkdir(parents=True)
        (tmp / "data" / "empty").mkdir()
        f = tmp / "data" / "stocks" / "deep" / "a.csv"
        f.write_text("x", encoding="utf-8")
        old = time.time() - 3 * 86400
        os.utime(f, (old, old))
        d = {r["summary"].split("/")[0]: r for r in probe_data(cfg)}
        ok["data - newest file found in a sub-folder with its age; empty folder reported"] = (
            "3.0 d old" in d["stocks"]["summary"] and "empty" in d["empty"]["summary"])
        n = check(cfg, ["nightly"], runner=fake)[0]
        ok["nightly - schtasks LIST parsed and the result code decoded (0xC000013A = Ctrl-C)"] = (
            n["status"] == "FAILED" and "0xC000013A" in n["summary"] and "Ctrl-C" in n["summary"])
        p = check(cfg, ["pen"], runner=fake)[0]
        ok["pen - holder read from the writer status line"] = "HELD by max-a1 landing" in p["summary"]

        def boom(u, t):
            raise OSError("no route")
        ok["network - an unreachable host is NOT REACHABLE with the error as evidence"] = (
            probe_network(cfg, head=boom)[0]["status"] == "NOT REACHABLE"
            and probe_network(cfg, head=lambda u, t: 200)[0]["status"] == "REACHABLE")
        ok["--question routes by keyword (Max's real asks)"] = (
            pick("So you can see my github right now right?") == ["github", "network"]
            and "peers" in pick("max-a1 is operating right now?")
            and "beyond" in pick("can you read the files on my phone?")
            and "data" in pick("you have accsess to lots of price history do you not?")
            and pick("hello") == PROBES)
        ok["beyond - phone and other devices always listed NOT REACHABLE with a reason"] = all(
            r["status"] == "NOT REACHABLE" and r["evidence"] for r in probe_beyond(cfg))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    a = {"--autotrade": None, "--data": None, "--projects": str(Path.home() / ".claude" / "projects"),
         "--task": "AutotradeNightly", "--question": None}
    as_json, it = False, iter(argv)
    for x in it:
        if x == "--json":
            as_json = True
        elif x == "--all":
            pass
        elif x in a:
            a[x] = next(it, "")
        else:
            print(f"unknown argument {x}", file=sys.stderr)
            return 2
    auto = Path(a["--autotrade"]) if a["--autotrade"] else default_autotrade()
    cfg = {"autotrade": auto, "data": Path(a["--data"]) if a["--data"] else auto / "data",
           "projects": a["--projects"], "task": a["--task"]}
    probes = pick(a["--question"]) if a["--question"] else PROBES
    rows = check(cfg, probes)
    if as_json:
        print(json.dumps(rows, indent=1))
    else:
        if a["--question"]:
            print(f"question: {a['--question']!r} -> probes: {', '.join(probes)}")
        print(render(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
