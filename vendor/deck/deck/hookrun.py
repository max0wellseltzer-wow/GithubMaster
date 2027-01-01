"""Entry for Claude Code hooks, runnable from any folder: python -S -B /path/to/deck/hookrun.py pre-tool

post-tool, statusline and pre-tool run on every tool call: they try deck/handoff/fastlink.py first (no Deck imports) and take the
full path (deck/handoff/hooks.py) only when it cannot answer."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FLAT = [os.path.join(HERE, d) for d in ("base", "handoff", "remember", "run", "fix")]  # the fast path's modules


try:  # PYTHONPATH=":/x" names the folder a hook runs in, a project: its json.py goes behind Python's own
    _cwd = os.getcwd()
    sys.path[:] = sorted(sys.path, key=lambda d: d == _cwd)
except OSError:  # the folder is gone
    pass


def _flat(first: bool = False):
    """Put the folders of the fast path's modules (no Deck imports; loaded by name, as `import bank`) on sys.path."""
    for d in FLAT:
        if d not in sys.path:
            (sys.path.insert(0, d) if first else sys.path.append(d))
# -B in the hook command keeps Python from writing bytecode, so every hook compiled Deck's own modules from source
# (53 ms of a 120 ms post-tool here; several times that on a slow Windows PC). Deck's folder may keep its compiled
# copies in __pycache__ (git ignores them; Python rewrites a stale one by itself and writes it atomically).
sys.dont_write_bytecode = False
event = sys.argv[1] if len(sys.argv) > 1 else ""


def _give_up(why) -> None:
    """Fail open: a hook that crashes or runs past its limit exits 0 with no output, so Claude goes on.
    The reason goes to DECK_HOME/errors.jsonl (deck/base/errlog.py), which `deck doctor` and `deck errors` show."""
    try:
        _flat()
        import errlog
        errlog.note(f"hook {event}", why)  # stderr: shown only in verbose mode; deck doctor reads it
    finally:
        os._exit(0)


sys.excepthook = lambda kind, err, tb: _give_up(err.with_traceback(tb))


class _Escaped:
    """stdout with harness tags escaped (deck/handoff/scrub.py tags, Block A15): every print of every path goes through it."""
    def __init__(self, w):
        self.w = w

    def write(self, text):
        _flat(True)
        import scrub
        return self.w.write(scrub.tags(text))

    def __getattr__(self, name):
        return getattr(self.w, name)


sys.stdout = _Escaped(sys.stdout)


def _installed_too() -> bool:
    """Run from the Claude Code plugin (DECK_PLUGIN=1) while `deck install` also put Deck's hooks in a settings file:
    the settings' hooks run, these step aside, so no event is handled twice. A Claude Code Projects cloud thread runs
    no settings-file hooks (code.claude.com/docs/en/claude-projects: not the repos' .claude/settings.json; and the
    ~/.claude/settings.json hooks a setup script's `deck install --everywhere` wrote did not run in one, 2026-12-07),
    so there the plugin's hooks are the only ones and never step aside."""
    if os.environ.get("CLAUDE_CODE_PROJECTS_SESSION") == "1" or os.environ.get("CLAUDE_CODE_ENTRYPOINT") == "remote_projects":
        return False
    home = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    proj = os.path.join(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd(), ".claude")
    import json
    import re
    name = {v: k for k, v in _EVENTS.items()}.get(event, "")
    ours = re.compile(r"hookrun\.py|deckfast|/hook/")
    for f in (os.path.join(home, "settings.json"), os.path.join(proj, "settings.json"),
              os.path.join(proj, "settings.local.json")):
        try:
            with open(f, encoding="utf-8", errors="replace") as fh:
                cfg = json.load(fh)
        except (OSError, ValueError):
            continue
        # per event, and only in "hooks": a settings file with Deck's Stop hook alone, or Deck's status line alone,
        # does not handle SessionEnd, so the plugin's SessionEnd hook must not step aside for it
        got = (cfg.get("hooks") or {}).get(name) if isinstance(cfg, dict) and isinstance(cfg.get("hooks"), dict) else None
        if got and ours.search(json.dumps(got)):
            return True
    return False


_EVENTS = {"SessionStart": "session-start", "UserPromptSubmit": "prompt", "PreToolUse": "pre-tool",  # = hooks.EVENTS
           "PostToolUse": "post-tool", "PostToolUseFailure": "post-fail", "Stop": "stop", "SessionEnd": "end",
           "PreModelSwitch": "model-pre", "PostModelSwitch": "model-post", "PreCompact": "compact",
           "Notification": "notify", "SubagentStop": "subagent-stop"}


if os.environ.get("DECK_PLUGIN") == "1" and _installed_too():
    os._exit(0)
if os.environ.get("DECK_TEACHER_CHILD"):  # a `claude -p` Deck itself started (teacher, cascade) is a model call, not a
    os._exit(0)                            # session: found 2026-12-07 joining the board, claiming T1, its prompt a task


def _skill_hooks_wanted() -> bool:
    """Run from the deck skill's own hooks (DECK_SKILLHOOK=1: `deck install` in a cloud container puts them in the
    skill's frontmatter; Claude Code registers them when the skill is invoked, code.claude.com/docs/en/hooks, "Hooks
    in skills and agents"). They serve only a Projects thread, where no settings-file hook runs, and step aside for
    the deck plugin synced from Max's account, so no event is handled twice."""
    if not (os.environ.get("CLAUDE_CODE_PROJECTS_SESSION") == "1"
            or os.environ.get("CLAUDE_CODE_ENTRYPOINT") == "remote_projects"):
        return False
    base = os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude"),
                        "plugins", "synced")
    try:
        if any(os.path.isdir(os.path.join(base, d, "deck")) for d in os.listdir(base)):
            return False
    except OSError:
        pass
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID") or ""
    if sid:  # the brief reads this: this thread's hooks run, so it stops saying they don't
        try:
            home = os.environ.get("DECK_HOME") or os.path.join(os.path.expanduser("~"), ".deck")
            os.makedirs(home, exist_ok=True)
            with open(os.path.join(home, "skillhooks_" + "".join(c for c in sid if c.isalnum() or c in "-_")), "a"):
                pass
        except OSError:
            pass
    return True


if os.environ.get("DECK_SKILLHOOK") == "1" and not _skill_hooks_wanted():
    os._exit(0)
LIMIT = float(os.environ.get("DECK_HOOK_LIMIT") or 20)  # under Claude Code's own hook timeout (30 s command, 5 s http)


def _watchdog() -> None:
    import time
    time.sleep(LIMIT)
    _give_up(f"over its {LIMIT:g} s limit: gave up so the session goes on")


import _thread  # noqa: E402 a builtin: no import cost, and its thread never keeps the process alive
_thread.start_new_thread(_watchdog, ())
for _f in (sys.stdout, sys.stderr):  # Claude Code reads UTF-8; a Windows pipe is cp1252 (the status line dot crashed)
    if hasattr(_f, "reconfigure"):
        _f.reconfigure(encoding="utf-8", errors="replace")


def _effect(ev: str, data: dict, out: str) -> None:
    """What this answer adds to or cuts from the context, counted exactly (deck/effects.py, the bench's exact way)."""
    if HERE not in sys.path:
        sys.path.append(HERE)
    import effects
    effects.note(ev, data, out)


def _laced(ev: str, data: dict, out: str) -> str:
    """The lace's braces (deck/lace/) on the fast path, where the full path (deck/handoff/hooks.py) is skipped."""
    try:
        if os.path.dirname(HERE) not in sys.path:  # a brace that needs more of Deck imports it as deck.X (lazily)
            sys.path.append(os.path.dirname(HERE))
        import lace
        if lace.any_on():
            return lace.merge(ev, out, lace.run(ev, data))
    except Exception as e:  # noqa: BLE001 a broken brace never blocks work
        sys.stderr.write(f"deck lace: {e}\n")
    return out


def _whole(raw: str) -> str:
    """Half an emoji (a lone \\ud83d escape: Claude Code cuts by JavaScript characters) becomes ?: no file or hash takes it."""
    import json
    try:
        return raw if "\\ud" not in raw.lower() else \
            json.dumps(json.loads(raw), ensure_ascii=False).encode("utf-8", "replace").decode("utf-8")
    except ValueError:
        return raw


if event == "subagent-stop":  # SubagentStop: only the lace's braces judge a subagent's last reply (subproof)
    import json
    try:
        _data = json.loads(_whole(sys.stdin.read()) or "{}")
    except ValueError:
        _data = {}
    _out = _laced(event, _data if isinstance(_data, dict) else {}, "")
    if _out:
        print(_out)
    sys.exit(0)


if event == "keep":  # http hooks cannot restart a dead live link; this one command hook per prompt does
    _flat()
    import fastlink
    if fastlink.probe() == "down":  # a busy link that holds its port is no gap, and a second one must not start
        import json
        import time
        try:  # every restart is a gap the link had: deck lace uptake counts them
            with open(os.path.join(fastlink.home(), "live_gaps.jsonl"), "a", encoding="utf-8") as f:
                f.write(json.dumps({"t": round(time.time(), 3)}) + "\n")
        except OSError:
            pass
        sys.path.insert(0, os.path.dirname(HERE))
        from deck.sessions import live as _live
        _live._spawn()
    sys.exit(0)


def _prior_line(raw: str) -> str:
    """The status line Max had before Deck (DECK_HOME/statusline_prev.json, written by deck install): run with the
    same input, its first line kept. "" when there is none, or it fails or takes over 2 s."""
    try:
        import json
        import subprocess
        p = os.path.join(os.environ.get("DECK_HOME") or os.path.join(os.path.expanduser("~"), ".deck"),
                         "statusline_prev.json")
        if not os.path.isfile(p):
            return ""
        with open(p, encoding="utf-8") as f:
            cmd = str((json.load(f) or {}).get("command") or "")
        if not cmd:
            return ""
        r = subprocess.run(cmd, shell=True, input=raw, capture_output=True, text=True, timeout=2,
                           encoding="utf-8", errors="replace")
        return (r.stdout or "").strip().splitlines()[0] if (r.stdout or "").strip() else ""
    except Exception as e:  # noqa: BLE001 Max's line failing never takes Deck's down
        try:
            _flat()
            import errlog
            errlog.note("statusline prior", e, quiet=True)
        except Exception:  # noqa: BLE001 expected: the log itself may be unwritable; the line still shows
            pass
        return ""


if event in ("post-tool", "statusline", "pre-tool"):
    _flat()
    import json
    import fastlink
    raw = _whole(sys.stdin.read())
    try:
        data = json.loads(raw or "{}")
    except ValueError:
        data = {}
    if not isinstance(data, dict):  # Claude Code sends an object; anything else is treated as an empty event
        data = {}
    for _k in ("session_id", "cwd", "tool_name", "transcript_path", "agent_id"):  # text fields stay text
        if _k in data and not isinstance(data[_k], str):
            data[_k] = "" if data[_k] is None else str(data[_k])
    sid = str(data.get("session_id") or "")
    if event == "post-tool" and data.get("tool_name") in ("Bash", "PowerShell"):  # deck/run/heavy.py: the session's
        _lk = os.path.join(fastlink.home(), "locks", "heavy-job.lock")              # foreground claim ends with
        try:                                                                         # its call (no Deck import)
            with open(_lk, encoding="utf-8") as f:
                _h = json.load(f)
            if isinstance(_h, dict) and sid and _h.get("sid") == sid and not _h.get("bg"):
                os.remove(_lk)
        except (OSError, ValueError):
            pass
    if event == "post-tool":  # the working set: which files this session reads and edits (deck/remember/workset.py)
        import workset
        workset.record(sid, str(data.get("tool_name") or ""), data.get("tool_input"), str(data.get("cwd") or ""),
                       workset.size_of(data.get("tool_response")))
        if str(data.get("tool_name") or "").startswith("mcp__"):
            import published  # an artifact or Claude Doc made: kept with its link (deck/remember/published.py)
            published.record(sid, str(data.get("tool_name") or ""), data.get("tool_input"), data.get("tool_response"))
        data["_ws"] = 1  # the full path, if taken, records nothing twice
        import bank  # a command run again: only what changed reaches the context (deck/run/bank.py)
        banked = bank.repeat(str(data.get("tool_name") or ""), data.get("tool_input"), data.get("tool_response"),
                             sid, str(data.get("cwd") or ""), str(data.get("agent_id") or ""),
                             str(data.get("tool_use_id") or ""))
        data["_banked"] = 1  # remembered once: the full path, if taken, does not bank it again
        if data.get("tool_name") in ("Bash", "PowerShell") and isinstance(data.get("tool_input"), dict):
            import receipts  # a test run that is not a pass is said at once (deck/handoff/receipts.py)
            data["_coedit"] = "\n".join(x for x in (
                workset.commit_warning(sid, str(data["tool_input"].get("command") or "")),
                receipts.warn_now(str(data.get("tool_name")), data["tool_input"], data.get("tool_response"))) if x)
    tool = str(data.get("tool_name") or "")
    # a call that may freeze or move main (deck/sessions/freeze.py) takes the full path, as do all tools of a freeze holder
    import re
    cmd = str((data.get("tool_input") or {}).get("command") or "") if isinstance(data.get("tool_input"), dict) else ""
    main_moves = (tool.startswith("mcp__") and tool.endswith(("merge_pull_request", "push_files", "create_or_update_file",
                                                              "delete_file"))) or bool(cmd and re.search(
        r"\b(?:git|gh)\b[^\n]*\b(?:push|merge|pull|rebase|api)\b", cmd))
    if event == "post-tool" and not main_moves and os.path.exists(os.path.join(fastlink.home(), "freezes.json")):
        try:
            with open(os.path.join(fastlink.home(), "freezes.json"), encoding="utf-8") as f:
                main_moves = sid in json.load(f)
        except (OSError, ValueError, TypeError):
            pass
    if event == "pre-tool":
        import askfirst  # secrets files and Claude Code's own settings: Max says yes first (deck/fix/askfirst.py)
        try:
            asked = askfirst.answer(tool, data.get("tool_input"))
        except Exception as e:  # noqa: BLE001 the checks after it are still made
            import errlog
            errlog.note("askfirst", e)
            asked = ""
        if asked:
            _effect("pre-tool", data, asked)
            print(asked)
            sys.exit(0)
        if (tool not in ("Edit", "Write", "MultiEdit", "NotebookEdit", "Bash", "PowerShell", "Agent", "Task")
                and "live_token" not in raw and not main_moves):
            try:
                with open(os.path.join(fastlink.home(), "state.json"), encoding="utf-8") as f:
                    held = ((json.load(f).get("sessions") or {}).get(sid) or {}).get("status") == "held"
            except (OSError, ValueError, AttributeError):
                held = False
            if not held:
                said = _laced("pre-tool", data, "")
                if said:
                    _effect("pre-tool", data, said)
                    print(said)
                sys.exit(0)
    elif fastlink.down() and not main_moves:
        if event == "post-tool":  # no link: still cut long shell output (deck/handoff/trim.py needs no link)
            import trim
            new = banked[0] if banked[0] is not None else \
                trim.shrink(str(data.get("tool_name") or ""), data.get("tool_response"), sid, data.get("tool_input"))[0]
            out = {"hookEventName": "PostToolUse"}
            if new is not None:
                out["updatedToolOutput"] = new
            if data.get("_coedit"):
                out["additionalContext"] = data["_coedit"]
            said = _laced("post-tool", data, json.dumps({"hookSpecificOutput": out}) if len(out) > 1 else "")
            if said:
                _effect("post-tool", data, said)
                print(said)
        print("deck: live link off" if event == "statusline" else "", end="")
        sys.exit(0)
    elif event == "post-tool" and not main_moves and tool not in ("Agent", "Task"):  # a subagent's answer: kept
        eff, inp = data.get("effort"), data.get("tool_input")
        args = {"effort": eff.get("level", "") if isinstance(eff, dict) else ""}
        if data.get("tool_name") == "Skill" and isinstance(inp, dict):
            args["skill"] = str(inp.get("skill") or "")
        import recorder
        if recorder.on():  # deck replay (roadmap step 11); the full path, if taken, records nothing twice
            recorder.add(event, data)
            data["_rec"] = 1
        f = workset.path_of(str(data.get("tool_name") or ""), inp)
        if workset.card_ask(str(data.get("tool_name") or ""), inp):
            args["card_ask"] = 1
        if f:  # the slot's affinity: which files this session holds in its context (roadmap step 10)
            args["file"] = f
        import trim
        if banked[0] is not None:  # the bank keeps its own measured ledger; the trim counter stays trim's
            new, args["trimmed"] = banked[0], 0
        else:
            new, args["trimmed"] = trim.shrink(str(data.get("tool_name") or ""), data.get("tool_response"), sid, data.get("tool_input"))
        got = fastlink.op("after", sid, args=args)
        if got is not None:
            said, out = got.get("say"), {"hookEventName": "PostToolUse"}
            if new is not None:
                out["updatedToolOutput"] = new
            if said:
                out["additionalContext"] = "DECK instructs you now:\n" + "\n".join("- " + x for x in said)
            if data.get("_coedit"):
                out["additionalContext"] = (out.get("additionalContext", "") + "\n" + data["_coedit"]).strip()
            said = _laced("post-tool", data, json.dumps({"hookSpecificOutput": out}) if len(out) > 1 else "")
            if said:
                _effect("post-tool", data, said)
                print(said)
            sys.exit(0)
        if new is not None:  # the full path takes over: give it the cut, so the output is saved once
            data["_trimmed"] = [new, args["trimmed"]]
        raw = json.dumps(data)
    elif event == "statusline":
        rl = data.get("rate_limits")  # the account's real meter: kept by the live link (deck/sessions/meter.py)
        got = fastlink.op("state", sid, wait=0.15, args={"meter": rl} if rl else None)
        mine = _prior_line(raw)  # Max's own status line, kept when Deck took the slot (deck install)
        if got is not None and isinstance(got.get("state"), dict):
            deck_says = fastlink.status_text(got["state"], sid)
            print(" | ".join(x for x in (mine, deck_says) if x))
            sys.exit(0)
        if mine:
            print(mine + " | deck: live link off")
            sys.exit(0)
    if event == "post-tool" and "_ws" in data and '"_ws"' not in raw:  # a main-moving call (gh api, git push) skips the
        if banked[0] is not None:                       # branches above: the full path must still get the fast path's
            data["_trimmed"] = [banked[0], 0]           # marks, or it banks the output again and calls a first run a
        raw = json.dumps(data)                          # repeat (found 2026-12-07, tests/test_bank.py)
    sys.path.remove(HERE)
    sys.path[:] = [d for d in sys.path if d not in FLAT]
    import io
    sys.stdin = io.StringIO(raw)

sys.path.insert(0, os.path.dirname(HERE))
from deck.handoff import hooks  # noqa: E402

sys.exit(hooks.main(event))
