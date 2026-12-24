"""Runs a rack built in GHM modular for real: the pieces' own installers set it up, then every action goes through it.

    python3 rack.py build RACK.json WORKSPACE      install the rack's pieces, in rack order, with its dials and cables
    python3 rack.py start                          a session starts
    python3 rack.py ask "the job"                  the person's message
    python3 rack.py do "npm test"                  a command: asked first, then run, then its output passes the rack
    python3 rack.py save PATH < text               a file write
    python3 rack.py see PATH                       a file read
    python3 rack.py done "the closing message"     the reply that would end the session
    python3 rack.py receipt                        what the rack did, as one JSON object
    python3 rack.py flow FLOW.json|BASE64 PROJECT         put a flow from the flow workshop in a project, checked by GHM's flow.py
    python3 rack.py default RACK.json|BASE64 NAME         write the rack into this GithubMaster clone as the new default preset

Run all but `build`, `flow` and `default` inside the workspace. Exit 2 means the rack stopped the action and it did not happen; exit 3 means the
rack wants a person's yes. The first text printed by the rack is marked "RACK"; do not work around it.
"""
import base64, importlib.util, json, os, pathlib, re, shlex, subprocess, sys, tempfile, time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import engine  # hits, read, rule_hit, size: Claude Code's rules for what a hook's answer means

LOADOUT = HERE.parent.parent / "loadout"
MOMENT = {"SessionStart": 0, "UserPromptSubmit": 1, "PreModelSwitch": 1, "PreToolUse": 2, "SubagentStart": 2, "PostToolUse": 3,
          "PostToolUseFailure": 3, "Stop": 4, "SubagentStop": 4, "PreCompact": 4, "SessionEnd": 4}
SHOW = 6000


def git(ws, *a):
    return subprocess.run(["git", *a], cwd=ws, capture_output=True, text=True).stdout


def state_dir(ws):
    d = pathlib.Path(ws, git(ws, "rev-parse", "--git-dir").strip()) / "ghm-rack"
    d.mkdir(exist_ok=True)
    return d


def settings(ws):
    try: return json.loads(pathlib.Path(ws, ".claude/settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError): return {}


def wired(ws):
    s = settings(ws)
    return ([[e, g.get("matcher", ""), " ".join([h.get("command", "")] + [shlex.quote(a) for a in h.get("args", [])])]
             for e, gs in s.get("hooks", {}).items() for g in gs for h in g.get("hooks", [])], s.get("permissions", {}).get("deny", []))


def installer(name):
    return next((p for p in LOADOUT.glob(f"*/**/{name}/install.py") if "archived" not in p.parts), None)


def install(name, ws, seen, depth=0):
    """One piece by its own installer; what it says it needs first goes in first."""
    path = installer(name)
    if not path: return "no such piece"
    for _ in range(4):
        q = subprocess.run([sys.executable, "-B", str(path), str(ws)], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
        if q.returncode == 0: return ""
        last = ((q.stdout + q.stderr).strip().splitlines() or ["it stopped"])[-1]
        need = re.search(r"needs (\S+) installed first", last)
        if not need or need.group(1) in seen or depth > 3: return last
        seen.add(need.group(1))
        why = install(need.group(1), ws, seen, depth + 1)
        if why: return why
    return last


def build(rack, ws):
    rack, ws = json.loads(pathlib.Path(rack).read_text(encoding="utf-8")), pathlib.Path(ws).resolve()
    if not (ws / ".git").exists(): subprocess.run(["git", "init", "-q", "-b", "work", str(ws)], check=True)
    before, mods, notes = set(git(ws, "status", "--porcelain", "-uall").splitlines()), [], []
    old_hooks, old_deny = wired(ws)
    for m in rack["mods"]:
        name, own = m["n"], m.get("own")
        if own:
            f = ws / ".claude/hooks" / pathlib.PurePath(own["f"]).name
            f.parent.mkdir(parents=True, exist_ok=True); f.write_text(own["c"], encoding="utf-8")
            hooks, deny = [[own["e"], own.get("on", ""), f'python3 -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/{f.name}"']], []
        elif m.get("skill"):
            q = subprocess.run([sys.executable, "-B", str(LOADOUT / "skillsGHM.py"), "install", str(ws), name], capture_output=True, text=True)
            notes.append({"m": name, "note": "skill installed" if q.returncode == 0 else "skill not installed: " + (q.stdout + q.stderr).strip()[-200:]}); continue
        else:
            why = install(name, ws, set())
            if why: notes.append({"m": name, "note": "not installed: " + why[:200]}); continue
            now, now_deny = wired(ws)
            hooks, deny = [h for h in now if h not in old_hooks], [d for d in now_deny if d not in old_deny]
            old_hooks, old_deny = now, now_deny
        for path, text in (m.get("src") or {}).items():
            f = (ws / path).resolve()
            if ws in f.parents and f.exists(): f.write_text(text, encoding="utf-8")
        for const, value, path in m.get("k") or []:
            f = (ws / path).resolve()
            if ws in f.parents and f.exists() and re.fullmatch(r"\w+", const) and isinstance(value, (int, float)):
                f.write_text(re.sub(rf"(?m)^({const}\s*=\s*)[\d_.]+", lambda q: q.group(1) + str(value), f.read_text(encoding="utf-8"), count=1), encoding="utf-8")
        off = m.get("off") or []
        mods.append({"name": name, "hooks": [h for h in hooks if MOMENT.get(h[0]) not in off], "deny": [] if 2 in off else deny})
    # the rack's own files stay out of the job's commits
    d, new = state_dir(ws), [l[3:] for l in git(ws, "status", "--porcelain", "-uall").splitlines() if l not in before]
    with open(d.parent / "info/exclude", "a", encoding="utf-8") as f: f.writelines("/" + p.strip('"') + "\n" for p in new)
    for p in new: subprocess.run(["git", "update-index", "--skip-worktree", p], cwd=ws, capture_output=True)
    (d / "state.json").write_text(json.dumps({"mods": mods, "notes": notes, "name": rack.get("name", ""), "job": rack.get("job", ""), "t": time.time()}), encoding="utf-8")
    for f in ("rows.jsonl", "transcript.jsonl"): (d / f).write_text("", encoding="utf-8")
    print(f"RACK ready: {len(mods)} modules wired in {ws}")
    for n in notes: print("RACK note:", n["m"], n["note"])


def rack_preset(rack, name, old, has_piece):
    """The rack as a preset: its pieces in rack order, on top of the old default's limits that still make sense."""
    options = {p.split()[0].rsplit("/", 1)[-1]: p for p in old["pieces"]}
    pieces = [options.get(m["n"], m["n"]) for m in rack["mods"] if not m.get("own") and not m.get("skill") and has_piece(m["n"])]
    names = {p.split()[0].rsplit("/", 1)[-1] for p in pieces}
    kept = {k: v for k, v in old.get("settings", {}).items()
            if not (k == "outputStyle" and "skills.skeleton" not in names) and not (k == "autoMemoryEnabled" and "keel.os" not in names)}
    gone = [p for p in options if p not in names]
    return {"name": name, "start_bytes": old.get("start_bytes", 3000),
            "for": "Built by hand in GHM modular (apps/modular): the owner picked these pieces and their order on the rack.",
            "pieces": pieces, "env": old.get("env", {}), "settings": kept,
            "workflow": [f"PRESET {name} (built in GHM modular)", "Find before you open; read line ranges. Batch independent calls."],
            "leaves_out": f"from the version before it ({old['name']}): " + (", ".join(gone) or "nothing"),
            "measured": "Not measured yet. Bench it: python workshop/bench/soupGHM.py proven " + name}


def read_rack(rack):
    """A rack file, or the rack itself in base64, so the page can hand it over as one line to paste."""
    packed = len(rack) > 200 or not pathlib.Path(rack).is_file()
    return json.loads(base64.b64decode(rack) if packed else pathlib.Path(rack).read_text(encoding="utf-8"))


def make_default(rack, name, root=None):
    root = pathlib.Path(root or LOADOUT.parent); rack = read_rack(rack)
    home, switch = root / "loadout/presets", root / "loadout/presets/everywhereGHM.py"
    if not re.fullmatch(r"[a-z][a-z0-9-]{2,30}", name): sys.exit("REFUSED: a name is 3 to 31 small letters, digits and dashes")
    text = switch.read_text(encoding="utf-8"); was = re.search(r'(?m)^DEFAULT = "([\w-]+)"$', text).group(1)
    old = json.loads(next(home.rglob(f"{was}.json")).read_text(encoding="utf-8"))
    if name != was and list(home.rglob(f"{name}.json")): sys.exit(f"REFUSED: a preset named {name} is there already")
    new = rack_preset(rack, name, old, installer)
    if not new["pieces"]: sys.exit("REFUSED: no module on this rack is a GithubMaster piece")
    (home / "use" / f"{name}.json").write_text(json.dumps(new, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    if name != was:                       # the same name again is a new version of today's default: only its preset changes
        before = re.search(rf'"{was}": \(([^)]*)\)', text)
        moved = f'"{was}", ' + (before.group(1).rstrip(", ") if before else "")
        text = text.replace(f'DEFAULT = "{was}"', f'DEFAULT = "{name}"', 1).replace("REPLACES = {", f'REPLACES = {{"{name}": ({moved.rstrip(", ")},),\n            ', 1).replace(",,)", ",)")
        text = text.replace("\n\n    python <GithubMaster>/loadout/presets/everywhereGHM.py on", f"\n{time.strftime('%Y-%m-%d')}, from GHM modular: {name} is the preset now; {was} folders and the ones it had replaced move.\n\n    python <GithubMaster>/loadout/presets/everywhereGHM.py on", 1)
        switch.write_text(text, encoding="utf-8")
    print(f"DEFAULT {was} -> {name}: {len(new['pieces'])} pieces")
    for m in rack["mods"]:
        folder = (installer(m["n"]) or pathlib.Path()).parent
        for const, value, path in m.get("k") or []:
            f = folder / pathlib.PurePath(path).name
            if f.is_file() and re.fullmatch(r"\w+", const) and isinstance(value, (int, float)):
                f.write_text(re.sub(rf"(?m)^({const}\s*=\s*)[\d_.]+", lambda q: q.group(1) + str(value), f.read_text(encoding="utf-8"), count=1), encoding="utf-8")
                print(f"DIAL {m['n']} {const} = {value}, for every folder that uses the piece")
            else: print(f"BY HAND {m['n']}: dial {const} = {value} (its source file was not found by name)")
        if m.get("own"): print(f"BY HAND {m['n']}: the owner's own module; make it a piece with workshop/build/makeGHM.py")
        elif m.get("skill"): print(f"BY HAND {m['n']}: a skill; a preset holds pieces only")
        elif not installer(m["n"]): print(f"BY HAND {m['n']}: not a piece in loadout/")
        if m.get("src"): print(f"BY HAND {m['n']}: the owner edited its code: {', '.join(m['src'])}")
        if m.get("off"): print(f"BY HAND {m['n']}: the owner unplugged it at moments {m['off']} (0 start, 1 ask, 2 before, 3 after, 4 finish)")


def put_flow(given, project):
    """The flow as GHM's own files in PROJECT/.claude/flow, then flow.py's word on it. Files of the same name are kept as they were."""
    f, repo = read_rack(given), pathlib.Path(project).resolve()
    if not repo.is_dir(): sys.exit(f"REFUSED: no folder {repo}")
    if not re.fullmatch(r"[a-z][a-z0-9-]{2,29}", f.get("n", "")): sys.exit("REFUSED: the flow needs a name of 3 to 30 small letters, digits and dashes")
    spec = importlib.util.spec_from_file_location("ghm_flow", LOADOUT / "skills/flow/flow-blocks/flow.py"); F = importlib.util.module_from_spec(spec); spec.loader.exec_module(F)
    here = repo / ".claude" / "flow"
    with tempfile.TemporaryDirectory() as t:
        engine.flow_write(F, t, f); bad, made = F.faults(pathlib.Path(t), f["n"]), pathlib.Path(t, ".claude", "flow")
        if bad: sys.exit("REFUSED: the flow does not pass GHM's check:\n" + "\n".join(bad))
        new = {p.relative_to(made): p.read_text(encoding="utf-8") for p in made.rglob("*.*")}
        clash = [str(p) for p, text in new.items() if (here / p).exists() and (here / p).read_text(encoding="utf-8") != text]
        if clash: sys.exit(f"REFUSED: {here} already has a different {', '.join(clash)}. Name the flow something else, or move those files away. Nothing was changed.")
        for p, text in new.items(): (here / p).parent.mkdir(parents=True, exist_ok=True); (here / p).write_text(text, encoding="utf-8"); print("wrote", here / p)
    print(f"GHM's check: ok. In {repo}, tell Claude: run the flow {f['n']} with python {(LOADOUT / 'skills/flow/flow-blocks/flow.py').as_posix()} run {f['n']}")


class Rack:
    def __init__(self):
        self.ws = git(".", "rev-parse", "--show-toplevel").strip() or os.getcwd()
        self.d = state_dir(self.ws); self.mods = json.loads((self.d / "state.json").read_text(encoding="utf-8"))["mods"]
        self.tr = self.d / "transcript.jsonl"
        engine.WS, engine.TR = self.ws, str(self.tr)
        engine.turn[0] = sum(1 for _ in open(self.tr, encoding="utf-8"))

    def fire(self, event, extra):
        ev = {"session_id": engine.SID, "transcript_path": str(self.tr), "cwd": self.ws, "hook_event_name": event, "permission_mode": "default", **extra}
        rows, stop, land, kept = [], None, dict(ev), {}   # side by side, as Claude Code runs them: each sees ev, `land` is what comes out
        env = {**os.environ, "CLAUDE_PROJECT_DIR": self.ws, "CLAUDE_CODE_SESSION_ID": engine.SID}
        for m in self.mods:
            rule = event == "PreToolUse" and engine.rule_hit(m["deny"], extra["tool_name"], extra["tool_input"])
            if rule: rows.append({"m": m["name"], "e": event, "v": "refuse", "text": "Permission rule: " + rule, "ms": 0})
            for e, matcher, command in m["hooks"]:
                if e != event or not engine.hits(matcher, extra.get("tool_name") or extra.get("source") or ""): continue
                t = time.perf_counter()
                try: q = subprocess.run(command, shell=True, input=json.dumps(ev), capture_output=True, text=True, cwd=self.ws, env=env, timeout=60)
                except subprocess.TimeoutExpired: rows.append({"m": m["name"], "e": e, "v": "crash", "text": "took over a minute", "ms": 60000}); continue
                r = engine.read(q.returncode, q.stdout, q.stderr, event)
                r.update(m=m["name"], e=event, ms=round((time.perf_counter() - t) * 1000, 1))
                if r["v"] == "swap":
                    was = engine.size(ev["tool_response"])
                    land["tool_response"] = r["new"] if isinstance(r["new"], dict) else {**ev["tool_response"], "stdout": str(r["new"])}
                    r["from"], r["to"] = was, engine.size(land["tool_response"])
                if r["v"] == "rewrite": land["tool_input"] = {**ev["tool_input"], **r["new"]}
                if r["v"] in ("swap", "rewrite"):
                    if r["v"] in kept: kept[r["v"]].update(v="lost", by=m["name"])
                    kept[r["v"]] = r
                rows.append(r)
        for r in rows:
            if r["v"] in ("refuse", "ask") and stop != "refuse": stop = r["v"]
            if r["v"] not in ("quiet", "swap", "lost"): print(f"RACK {r['m']} [{r['v']}]: {r['text'].strip()[:1500]}")
        return rows, stop, land

    def log(self, step, rows):
        rows = [{k: (v[:600] if isinstance(v, str) else v) for k, v in r.items() if k != "new"} for r in rows]
        with open(self.d / "rows.jsonl", "a", encoding="utf-8") as f: f.write(json.dumps({"s": step, "rows": rows}) + "\n")

    def tool(self, kind, tool, given, work):
        tid = f"toolu_{engine.turn[0]:04d}"
        text = given.get("command") or os.path.relpath(given["file_path"], self.ws)
        step = {"k": kind, "text": text[:300]} if kind == "command" else {"k": kind, "path": text[:200], "text": given.get("content", "")[:200]}
        rows, stop, ev = self.fire("PreToolUse", {"tool_name": tool, "tool_input": given, "tool_use_id": tid})
        engine.say("assistant", [{"type": "tool_use", "id": tid, "name": tool, "input": given}])
        if stop:
            engine.say("user", [{"type": "tool_result", "tool_use_id": tid, "is_error": True, "content": next(r["text"] for r in rows if r["v"] == stop)}])
            self.log(step, rows); print("RACK stopped it. It did not happen." if stop == "refuse" else "RACK wants a person's yes. It did not happen.")
            sys.exit(2 if stop == "refuse" else 3)
        resp, shown, failed = work(ev["tool_input"])
        base = {"tool_name": tool, "tool_input": ev["tool_input"], "tool_use_id": tid}
        if failed: more, _, _ = self.fire("PostToolUseFailure", {**base, "error": shown[-4000:], "is_interrupt": False})
        else:
            more, _, ev = self.fire("PostToolUse", {**base, "tool_response": resp})
            if any(r["v"] == "swap" for r in more): shown = ev["tool_response"].get("stdout", "") if isinstance(ev["tool_response"], dict) else str(ev["tool_response"])
        engine.say("user", [{"type": "tool_result", "tool_use_id": tid, **({"is_error": True} if failed else {}), "content": shown[:4000]}])
        self.log({**step, "out": shown[:300], **({"fail": 1} if failed else {})}, rows + more)
        print(shown if len(shown) <= SHOW else shown[:SHOW] + f"\n... {len(shown) - SHOW} more letters")
        sys.exit(1 if failed else 0)


def main(a):
    if len(a) < 1 or a[0] in ("-h", "--help"): print(__doc__); return
    if a[0] == "build": return build(a[1], a[2])
    if a[0] == "default": return make_default(a[1], a[2])
    if a[0] == "flow": return put_flow(a[1], a[2] if len(a) > 2 else ".")
    r, what = Rack(), a[1] if len(a) > 1 else ""
    if a[0] == "start": r.log({"k": "start"}, r.fire("SessionStart", {"source": "startup"})[0])
    elif a[0] == "ask": rows = r.fire("UserPromptSubmit", {"prompt": what})[0]; engine.say("user", what); r.log({"k": "prompt", "text": what[:300]}, rows)
    elif a[0] == "done":
        engine.say("assistant", [{"type": "text", "text": what}])
        again = any(json.loads(l)["s"]["k"] == "reply" for l in open(r.d / "rows.jsonl", encoding="utf-8"))
        rows = r.fire("Stop", {"stop_hook_active": again, "last_assistant_message": what})[0]; r.log({"k": "reply", "text": what[:300]}, rows)
        if any(x["v"] in ("back", "refuse") for x in rows): print("RACK sent you back. Do what it says, then run done again."); sys.exit(2)
    elif a[0] == "do":
        def work(given):
            q = subprocess.run(given["command"], shell=True, cwd=r.ws, capture_output=True, text=True, errors="replace", executable="/bin/bash")
            out = q.stdout + (q.stderr and ("\n" if q.stdout else "") + q.stderr)
            return {"stdout": q.stdout, "stderr": q.stderr, "interrupted": False, "isImage": False}, (f"Exit code {q.returncode}\n" if q.returncode else "") + out, q.returncode != 0
        r.tool("command", "Bash", {"command": what, "description": ""}, work)
    elif a[0] == "save":
        path, text = os.path.join(r.ws, what), sys.stdin.read()
        def work(given):
            os.makedirs(os.path.dirname(given["file_path"]), exist_ok=True); pathlib.Path(given["file_path"]).write_text(given["content"], encoding="utf-8")
            return {"type": "create", "filePath": given["file_path"], "content": given["content"]}, "Saved " + what, False
        r.tool("write", "Write", {"file_path": path, "content": text}, work)
    elif a[0] == "see":
        def work(given):
            try: t = pathlib.Path(given["file_path"]).read_text(encoding="utf-8", errors="replace")
            except OSError as e: return {}, str(e), True
            n = t.count("\n") + 1
            return {"type": "text", "file": {"filePath": given["file_path"], "content": t, "numLines": n, "startLine": 1, "totalLines": n}}, t, False
        r.tool("read", "Read", {"file_path": os.path.join(r.ws, what)}, work)
    elif a[0] == "receipt":
        s = json.loads((r.d / "state.json").read_text(encoding="utf-8")); steps = [json.loads(l) for l in open(r.d / "rows.jsonl", encoding="utf-8")]
        print(json.dumps({"job": s["job"][:300], "at": int(time.time()), "wired": [m["name"] for m in s["mods"]], "notes": s["notes"][:20], "steps": steps[-60:]}))
    else: print(__doc__); sys.exit(1)


if __name__ == "__main__": main(sys.argv[1:])
