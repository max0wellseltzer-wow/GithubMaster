"""deck doctor (as `brew doctor`, a preflight checklist): is this Deck healthy? Every check is code, read-only.

Each line is ok, warn or FAIL with the fix. Exit 1 when anything FAILs.
"""
import json
import os
import shutil
import sys
import time

from deck.base import core, errlog, store
from deck.work import flows
from deck.run import runner


def checks(s: dict | None = None, link: bool = True) -> list:
    out = []

    def add(level, what, fix=""):
        out.append((level, what, fix))

    add("ok" if sys.version_info >= (3, 11) else "FAIL", f"python {sys.version.split()[0]}",
        "" if sys.version_info >= (3, 11) else "install Python 3.11+")
    try:
        probe = store.path(".doctor")
        with open(probe, "w") as f:
            f.write("x")
        os.remove(probe)
        add("ok", f"DECK_HOME writable: {store.home()}")
    except OSError as e:
        add("FAIL", f"DECK_HOME not writable: {e}", "check DECK_HOME and its permissions")
    for name in ("state.json", "config.json"):
        p = store.path(name)
        if os.path.isfile(p):
            try:
                with open(p, encoding="utf-8" if name == "state.json" else "utf-8-sig") as f:  # as store reads each
                    json.load(f)
                add("ok", f"{name} parses")
            except ValueError as e:
                add("FAIL", f"{name} is broken: {e}",
                    "deck restores state.json itself from DECK_HOME/undo/ at its next read; config.json: fix or move it away")
    s = s or core.state()
    from deck.work import crossbred
    for rule, ok in crossbred.rules_check(s):
        if not ok:
            add("FAIL", f"Deck rule broken: {rule}", "deck rules lists them; deck undo or fix the state by hand")
    for row in auto_tasks(s):
        add(*row)
    for r in crossbred.dead_letters(s.get("runs", []), 3):
        add("warn", f"string {r['string']}: its last 3 runs failed", f"read {r['log']}, then fix the string or the code")
    strings = runner.all_strings()
    broken = [k for k, v in strings.items() if str(v.get("about", "")).startswith("BROKEN")]
    add("FAIL" if broken else "ok", f"{len(strings)} strings" + (f", broken: {', '.join(broken)}" if broken else ""),
        "fix the TOML in those files" if broken else "")
    for k, v in strings.items():
        risky = runner.dangers(v)
        if risky and not v.get("confirm"):
            add("warn", f"string {k} has a destructive-looking step without confirm = true (it will be refused)",
                "add confirm = true, or change the step")
    try:
        fl = flows.all_flows()
        missing = sorted({f"{n}->{x['run']}" for n, f in fl.items() for x in f.get("steps", [])
                          if isinstance(x, dict) and x.get("run") and x["run"] not in strings})
        add("warn" if missing else "ok", f"{len(fl)} flows" + (f"; steps run missing strings: {', '.join(missing)}" if missing else ""),
            "add the strings or fix the step's run =" if missing else "")
    except Exception as e:  # noqa: BLE001 a broken flow file is a finding, not a crash
        add("FAIL", f"flows do not load: {e}", "fix the flow TOML")
    ids = {t["id"] for t in s["tasks"]}
    for t in s["tasks"]:
        if t["status"] == "done":
            continue
        for st in t.get("steps", []):
            if st.get("run") and st["run"] not in strings:
                add("warn", f"{t['id']} step runs missing string {st['run']}", "add the string or edit the step")
        if t.get("gate") and t["gate"] not in strings:
            add("FAIL", f"{t['id']} gate names missing string {t['gate']}: deck done can never pass",
                f"deck gate {t['id']} --off, or add the string")
        bad = [x for x in t.get("after") or [] if x not in ids]
        if bad:
            add("warn", f"{t['id']} waits for unknown task(s) {', '.join(bad)}", f"deck after {t['id']} {' '.join(bad)} --remove")
    for t in s["tasks"]:  # conservation: every reference points at something that exists
        if t["project"] not in s["projects"]:
            add("FAIL", f"{t['id']} belongs to missing project {t['project']}", f"deck project add {t['project']}")
    for sid, se in s["sessions"].items():
        if se.get("task") and se["task"] not in ids:
            add("warn", f"session {sid[:8]} points at missing task {se['task']}", f"deck forget {sid[:8]}")
    if s.get("focus") and s["focus"] not in s["projects"]:
        add("FAIL", f"focus {s['focus']} is not a project", "deck focus NAME")
    for proj in {t["project"] for t in core.actives(s)}:
        ids_on = [t["id"] for t in core.actives(s) if t["project"] == proj]
        if len(ids_on) > 1:
            add("FAIL", f"more than one active task in {proj}: {', '.join(ids_on)}", "deck park ID on all but one")
    now = store.now()
    stuck = [sid[:8] for sid, se in s["sessions"].items()
             if se.get("status") == "held" and core.minutes_since(se.get("since") or now, now) > 24 * 60]
    if stuck:
        add("warn", f"held more than a day: {', '.join(stuck)}", "deck wake SID, or deck forget SID")
    oldq = [q["id"] for q in s["queue"] if q["status"] == "waiting" and core.minutes_since(q.get("t") or now, now) > 24 * 60]
    if oldq:
        add("warn", f"queued more than a day: {', '.join(oldq)}", "deck approve QID / deck drop QID")
    if s.get("andon"):
        add("warn", f"the andon is pulled: {s['andon']['text']}", "deck andon clear")
    pend = store.pending()
    if pend:
        add("warn", f"{len(pend)} change(s) wait to go up to the remote", "deck sync")
    if store.remote():
        add("ok" if shutil.which("gh") else "FAIL", "gh for the remote" + ("" if shutil.which("gh") else " is missing"),
            "" if shutil.which("gh") else "install the GitHub CLI and gh auth login")
    tok = store.path("live_token")
    if os.path.isfile(tok) and os.name == "posix" and os.stat(tok).st_mode & 0o077:
        add("FAIL", "live_token is readable by others", f"chmod 600 {tok}")
    if link:
        from deck.sessions import live
        try:
            t0 = time.time()
            got = live.call("state", wait_ms=800)
            add("ok", f"live link answers ({(time.time() - t0) * 1000:.0f} ms)")
            ram = set(((got.get("state") or {}).get("sessions") or {}))
            stray = sorted(k[:8] for k in ram - set(s["sessions"]))
            if stray:  # cycle count: what the link holds vs what the state knows
                add("warn", f"live link knows {len(stray)} session(s) the state does not: {', '.join(stray[:5])}",
                    "they join at their next prompt; else deck tidy")
        except (OSError, RuntimeError, ValueError, KeyError):
            add("warn", "live link not running (hooks allow everything while it is down)", "open the Deck window, or deck live")
    try:
        from deck.handoff import hooks
        add("ok" if hooks.everywhere_on() else "warn",
            "hooks in every session" if hooks.everywhere_on() else "hooks not installed for every session",
            "" if hooks.everywhere_on() else "deck install --everywhere (or deck install FOLDER)")
    except Exception as e:  # noqa: BLE001 a broken check is a finding, not a crash
        add("warn", f"could not check the hooks: {type(e).__name__}: {e}", "deck errors")
    for lvl, what, fix in installed() + interpreters():
        add(lvl, what, fix)
    from deck.fix import selfcheck  # what changed around Deck: hidden modules, line endings, old brain, git, benched braces
    for lvl, what, fix in selfcheck.env()[1:] + (selfcheck.extra() if link else selfcheck.ps_strings()):
        add(lvl, what, fix)
    for what, broke in entries():
        add("FAIL" if broke else "ok", f"{what} starts as installed" + (f": {broke}" if broke else ""),
            "a deck/ file may share a name with a Python module; rename it" if broke else "")
    for lvl, what, fix in health():
        add(lvl, what, fix)
    cfg = store.config()
    for g in cfg.get("protect") or []:
        add("ok", f"protected: {g}")
    if cfg.get("circuit_after"):
        add("ok", f"circuit breaker: open after {cfg['circuit_after']} failed runs in a row")
    return out


def _add(out, level, what, fix=""):
    out.append((level, what, fix))


def health() -> list:
    """What went wrong quietly: errors Deck caught (DECK_HOME/errors.jsonl), state files it had to set aside."""
    out = []
    n, by = errlog.summary(86400)
    top = ", ".join(f"{k} x{v}" for k, v in sorted(by.items(), key=lambda kv: -kv[1])[:3])
    out.append(("warn" if n else "ok", f"{n} error(s) caught in the last 24 h" + (f": {top}" if n else ""),
                "deck errors (deck errors clear once read)" if n else ""))
    broken = sorted(f for f in os.listdir(store.home()) if ".broken-" in f)
    if broken:
        out.append(("warn", f"{len(broken)} broken state file(s) set aside, newest {broken[-1]}",
                    "deck already restored a good copy; look, then delete them"))
    return out


AUTO_SOURCE = "commit be4950c on branch claude/happy-keller-9p5hq6 (PR 10, closed unmerged)"


def auto_tasks(s: dict) -> list:
    """Tasks made from prompts by code main never had: the `auto` field is written only by core.task_auto of
    AUTO_SOURCE (git log --all -S'def auto_task', 2026-12-07). Prompts, the teacher's own prompts and pasted relays
    became board tasks (T3, T4, T8, T9, T10 on 2026-12-06/07). A Deck on that branch ran where the sessions that
    claimed them ran; this names those folders and the newest such task, so a new one shows it still runs.
    Read-only: the tasks are left for Max."""
    auto = [t for t in s.get("tasks", []) if t.get("auto") and t.get("status") != "done"]
    if not auto:
        return []
    sessions = s.get("sessions") or {}
    where = sorted({str(se.get("cwd") or "?") for se in (sessions.values() if isinstance(sessions, dict) else [])
                    if isinstance(se, dict) and se.get("task") in {t["id"] for t in auto}})
    newest = max(str(t.get("created") or "") for t in auto)
    return [("warn", f"{len(auto)} open task(s) made from prompts by code not on main ({AUTO_SOURCE}): "
             f"{', '.join(t['id'] for t in auto)}; newest {newest}; claimed in {', '.join(where) or 'unknown folders'}",
             "in that folder, if it is still on that branch: git switch main && git pull; then close each: deck done ID")]


def ghm(timeout: float = 60) -> list:
    """GithubMaster, when it is on this machine: its own doctor on the Deck folder (read-only). Its last line is the
    verdict; a missing GithubMaster is not a fault of Deck's."""
    import subprocess
    from deck.run import operate
    try:
        key, spec = operate.resolve("githubmaster")
    except KeyError:
        return []
    where = operate.folder(key, spec)
    if not where:
        return [("ok", "GithubMaster not on this machine (skipped)", "")]
    from deck.handoff import hooks
    target = runner.ROOT  # the Deck folder; with deck install --everywhere the workspace is the one holding ~/.claude
    if not os.path.isdir(os.path.join(target, ".claude")) and hooks.everywhere_on():
        target = os.path.dirname(hooks.user_dir())
    a, cmd, why = operate.build(key, spec, "doctor", [target])
    if why:
        return [("warn", f"GithubMaster doctor cannot run: {why}", "")]
    try:
        p = _capped(cmd, where, timeout)
    except subprocess.TimeoutExpired:
        return [("warn", f"GithubMaster doctor took over {timeout:.0f} s", "deck sys run ghm doctor")]
    except OSError as e:
        return [("warn", f"GithubMaster doctor did not start: {e}", "deck sys run ghm doctor")]
    lines = [x.strip() for x in (p.stdout + "\n" + p.stderr).splitlines() if x.strip()]
    last = (lines[-1] if lines else "no output")[:140]
    return [("ok" if p.returncode == 0 else "warn", f"GithubMaster doctor: {last}",
             "" if p.returncode == 0 else "deck sys run ghm doctor (full report)")] + clinic(key, spec, where, target, timeout)


def _capped(cmd: str, cwd: str, timeout: float):
    """subprocess.run(shell=True) whose timeout stops the whole tree. run() kills only the shell on Windows and then
    waits for the pipes with no limit, so a slow GithubMaster held deck doctor for as long as it ran."""
    import signal
    import subprocess
    kw = {"start_new_session": True} if os.name != "nt" else {"creationflags": 0x200}  # CREATE_NEW_PROCESS_GROUP
    pr = subprocess.Popen(cmd, shell=True, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                          encoding="utf-8", errors="replace", **kw)
    try:
        out, err = pr.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            if os.name == "nt":
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(pr.pid)], capture_output=True, timeout=30)
            else:
                os.killpg(pr.pid, signal.SIGKILL)
        except (OSError, subprocess.SubprocessError):
            pr.kill()
        try:
            pr.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            pass
        raise
    return subprocess.CompletedProcess(cmd, pr.returncode, out, err)


def clinic(key: str, spec: dict, where: str, target: str, timeout: float = 60) -> list:
    """GithubMaster's clinic on the same workspace: its doctor asks whether the pieces work, its eight clinicians
    what else ails the workspace (blocked flow, a dead last session, files Grep sees badly, slow hooks, recurring
    errors...). Exit 0 clear, 1 findings, 2 a clinician broke (GithubMaster CONTRACT.md). One line: who found what."""
    import subprocess
    from deck.run import operate
    a, cmd, why = operate.build(key, spec, "clinic", [target]) if "clinic" in spec.get("actions", {}) else ({}, "", "-")
    if why:
        return []
    try:
        p = _capped(cmd, where, timeout)
    except subprocess.TimeoutExpired:
        return [("warn", f"GithubMaster clinic took over {timeout:.0f} s", "deck sys run ghm clinic")]
    except OSError as e:
        return [("warn", f"GithubMaster clinic did not start: {e}", "deck sys run ghm clinic")]
    said = [ln.split() for ln in p.stdout.splitlines()
            if ln[:1].isalpha() and len(ln.split()) == 2 and not ln.startswith("CLINIC ")]
    found = [n for n, s in said if s in ("findings", "broke")]
    if p.returncode == 0:
        return [("ok", f"GithubMaster clinic: {len(said)} clinicians, all clear", "")]
    if p.returncode in (1, 2) and said:
        return [("warn", f"GithubMaster clinic: {', '.join(f'{n} {s}' for n, s in said if n in found)}",
                 f"deck sys run ghm clinic {target}")]
    return [("warn", f"GithubMaster clinic exit {p.returncode}: {(p.stdout + p.stderr).strip()[-140:]}",
             f"deck sys run ghm clinic {target}")]


def interpreters() -> list:
    """Every hook command Claude Code runs starts a program that still exists. A deleted or upgraded Python leaves
    hooks failing on every call, silently (SLOPOG ONE_LIST: 11 tasks ran a deleted interpreter for 9 days)."""
    import shlex
    from deck.handoff import hooks
    cfg = store._read_json(os.path.join(hooks.user_dir(), "settings.json"), {}) or {}
    cmds = set()
    for groups in (cfg.get("hooks") or {}).values():
        for g in groups if isinstance(groups, list) else []:
            for h in (g.get("hooks") or []) if isinstance(g, dict) else []:
                if isinstance(h, dict) and h.get("type") == "command" and hooks.OURS.search(str(h.get("command"))):
                    cmds.add(str(h["command"]))
    sl = cfg.get("statusLine") or {}
    if isinstance(sl, dict) and hooks.OURS.search(str(sl.get("command") or "")):
        cmds.add(str(sl["command"]))
    gone = set()
    for c in cmds:
        try:
            exe = shlex.split(c, posix=os.name != "nt")[0].strip('"')
        except (ValueError, IndexError):
            continue
        if not (os.path.isfile(exe) or shutil.which(exe)):
            gone.add(exe)
    if not cmds:
        return []
    if gone:
        return [("FAIL", f"hook commands start a program that is not here: {', '.join(sorted(gone))}",
                 "deck install --everywhere (writes the Python this Deck runs on)")]
    return [("ok", f"{len(cmds)} hook command(s) start a program that exists", "")]


def installed() -> list:
    """What `deck install --everywhere` wrote still points at this Deck: hook and MCP scripts that exist (a moved or
    deleted deck folder leaves every session with dead hooks and nothing says so), and a skill copy that matches."""
    import re
    from deck.handoff import hooks
    out = []
    try:
        cfg = store._read_json(os.path.join(hooks.user_dir(), "settings.json"), {}) or {}
        mc = store._read_json(hooks.user_mcp_file(), {}) or {}
    except (OSError, ValueError):
        return out
    text = json.dumps(cfg.get("hooks", {})) + json.dumps(cfg.get("statusLine", {}))
    paths = set(re.findall(r'[^"\\ ]*hookrun\.py', text))
    entry = (mc.get("mcpServers") or {}).get("deck") or {}
    paths |= {a for a in entry.get("args") or [] if str(a).endswith("mcprun.py")}
    gone = sorted(p for p in paths if not os.path.isfile(p))
    if gone:
        out.append(("FAIL", f"installed Deck points at missing files: {', '.join(gone)}",
                    "deck install --everywhere (from the Deck folder you use now)"))
    other = sorted(p for p in paths - set(gone)
                   if os.path.normcase(os.path.dirname(os.path.abspath(p))) != os.path.normcase(runner.PKG))
    if other:
        out.append(("warn", f"installed Deck is another copy: {', '.join(other)}",
                    "deck install --everywhere from this copy, or run that copy's doctor"))
    from deck.interfaces import boot
    if old := boot.old_launcher():
        out.append(("warn", f"{old} was written by an older Deck: in a project with a deck/ folder it runs that one",
                    "deck install, as you ran it before (--everywhere, --tools or FOLDER), writes it anew"))
    dst, marker = hooks._skill_paths(hooks.user_dir())
    have = os.path.join(dst, "SKILL.md")
    if os.path.isfile(marker) and os.path.isfile(have):
        with open(have, encoding="utf-8") as b:
            got = b.read()
        same = got in (hooks.skill_md(False), hooks.skill_md(True))  # a cloud install carries the hooks too
        out.append(("ok" if same else "warn", "deck skill copy " + ("matches" if same else "is older than this Deck's"),
                    "" if same else "deck install --everywhere refreshes it"))
    try:  # the lace: which braces load, and whether any raised lately (deck/lace/)
        from deck import lace
        bad = []
        for n in lace.BRACES + lace.TOOLS_ONLY:
            try:
                lace.module(n)
            except Exception as e:  # noqa: BLE001
                bad.append(f"{n} ({e})")
        on = sum(lace.enabled(n) for n in lace.BRACES)
        _add(out, "FAIL" if bad else "ok", f"lace: {on} of {len(lace.BRACES)} braces on" + (f"; do not load: {', '.join(bad)}" if bad else ""),
            "see deck lace errors" if bad else "")
        try:
            with open(lace.path("errors.log"), encoding="utf-8") as f:
                n_err = sum(1 for _ in f)
        except OSError:
            n_err = 0
        if n_err:
            _add(out, "warn", f"lace: {n_err} brace errors logged (each was skipped; work went on)", "deck lace errors")
    except Exception as e:  # noqa: BLE001
        _add(out, "warn", f"lace not checked: {e}")
    return out


def entries() -> list:
    """Start the hook entry and the MCP server the way Claude Code does (a process, by script path), with an event
    that does nothing. The package imports in tests cannot see a crash that only happens there."""
    import subprocess
    probes = (("hook", ["-S", "-B", os.path.join(runner.PKG, "hookrun.py"), "probe"], '{"_rec": 1}'),
              ("MCP server", ["-B", os.path.join(runner.PKG, "mcprun.py")], ""))
    out = []
    for what, args, stdin in probes:
        try:
            p = subprocess.run([sys.executable] + args, input=stdin, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
            err = p.stderr.strip().splitlines()
            failed = p.returncode or "Traceback" in p.stderr or "deck hook" in p.stderr  # a hook fails open: exit 0
            out.append((what, err[-1][:160] if failed and err else ""))
        except (OSError, subprocess.SubprocessError) as e:
            out.append((what, str(e)[:160]))
    return out


def text(rows: list) -> str:
    return "\n".join(f"{lvl:<4} {what}" + (f"\n       fix: {fix}" if fix and lvl != "ok" else "") for lvl, what, fix in rows)
