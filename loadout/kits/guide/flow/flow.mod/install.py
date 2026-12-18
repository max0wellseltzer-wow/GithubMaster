"""flow.mod: the meta piece. Changes the range of the pieces installed before it (when their hooks fire, how much they
say, whether they refuse or hint), moves preset steps from the start text to the moment they matter, and turns a
session's waste into lessons for the next one. The eleven methods: flow_mod.py's docstring.

    python <GithubMaster>/loadout/kits/guide/flow/flow.mod/install.py <repo> [--wrap "<text in a hook command>=<spec>"]...
        [--fuse <Event>]... [--quorum "<k>:<text>|<text>|...=<what to say>"]... [--jit "<Event>~<regex>=<line>"]...
        [--graft "<text in a hook command>=<Event>:<spec>"]... [--no-imprint] [--undo] [--recipe <name>]
    python install.py --selftest

  --wrap    every hook command holding <text> (written <Event>@<text>: of that event only) runs through flow_mod.py wrap <id> with <spec>, e.g.
            "layers.py ledger=after:120000,every:8" (methods 1-7: phase, receptor, refractory, dose, inversion,
            habitat, apoptosis)
  --fuse    every group of <Event> with two or more command hooks becomes one hook (method 8, chimera)
  --quorum  the hooks holding each <text> (one event) become one hook that speaks when k of them speak (method 9)
  --jit     a flow line said once a session at the first UserPromptSubmit or PreToolUse it matches (method 10)
  --graft   (a twelfth, ectopic expression) a copy of the hook holding <text> also runs on <Event>, wrapped with
            <spec>: e.g. the start ledger said again late in a long session, "layers.py ledger=UserPromptSubmit:after:100000,every:12"
  --no-imprint   no lessons (method 11 is on by default: Stop imprints, SessionStart shows the top six)
  --recipe  the arguments in recipes/<name>.json beside this file (a JSON list): a preset names a piece's options
            split on spaces, so a preset writes `flow.mod --recipe <name>`
  --undo    every wrapped, fused or polled hook is put back as it was; the rules file is emptied
Put it LAST in a stack or preset: it can only rewire what is already installed. A text that matches no hook is
named, not refused (a preset may name a piece a workspace leaves out).

Why (Max, 2026-12-18): "manipulating and expanding the utility and functionality range of stackables" in an
evolutionary search. Every piece had one fixed range: on at start, every turn, at full volume. The soup could only
add or drop a piece whole; a piece's range is a new axis to breed on (research: workshop/research/2026-12-18_stackable-forge/).
nearest: briefs.base (folds SessionStart hooks under one byte budget); delta: any event, per-hook gates, refusals
softened or hints hardened, polls. nearest: start.layers ledger (owner rulings); delta: imprint learns from the
transcript, not from the owner.
Cost every session: start, the lessons (0 to ~600 bytes); one python run per prompt and per tool call (the jit
check, ~30 ms) and per Stop (reads the transcript once). A wrapped hook costs one more python start.
Measured: not measured (selftest only).
"""

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

RUN = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/flow_mod.py" {} {}'
FLAGS = ("--recipe", "--graft", "--wrap", "--fuse", "--quorum", "--jit", "--no-imprint", "--undo")


def rid(*parts: str) -> str:
    return hashlib.sha1("\x00".join(parts).encode()).hexdigest()[:8]


def install(repo: Path, grafts=(), wraps=(), fuses=(), quorums=(), jits=(), imprint=True, undo=False) -> list[str]:
    repo = settings_merge.repo_folder(repo).resolve()
    settings_merge.kit(HERE, repo, "flow_mod.py", {"SessionStart": "", "UserPromptSubmit": "", "PreToolUse": "", "Stop": ""},
                       "--hook")
    target = repo / ".claude" / "settings.json"
    path = repo / ".claude" / "hooks" / "flow-mod.json"
    rules = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    settings = json.loads(target.read_text(encoding="utf-8-sig"))
    every = lambda: [(e, g, h) for e, gs in (settings.get("hooks") or {}).items() for g in gs   # noqa: E731
                     for h in g.get("hooks", []) if h.get("type") == "command"]
    mine = lambda h: "flow_mod.py" in h["command"]   # noqa: E731
    notes = []
    if undo:
        back = {RUN.format("wrap", k): [] if v.get("graft") else [v["command"]] for k, v in (rules.get("wrap") or {}).items()}
        back.update({RUN.format("fuse", k): v for k, v in (rules.get("fuse") or {}).items()})
        back.update({RUN.format("quorum", k): v["commands"] for k, v in (rules.get("quorum") or {}).items()})
        for event, group, hook in every():
            if hook["command"] in back:
                at = group["hooks"].index(hook)
                group["hooks"][at:at + 1] = [{**hook, "command": c} for c in back[hook["command"]]]
        for event in list((settings.get("hooks") or {})):
            settings["hooks"][event] = [g for g in settings["hooks"][event] if g.get("hooks")]
        settings_merge.save(target, settings)
        path.write_text("{}\n", encoding="utf-8")
        return ["undone"]
    for text, event, spec in grafts:
        source = next((h["command"] for _, _, h in every() if text in h["command"] and not mine(h)), None)
        source = source or next((w["command"] for w in (rules.get("wrap") or {}).values() if text in w["command"]), None)
        if not source:
            notes.append(f"--graft {text}: no hook holds it")
            continue
        key = rid(source, event, spec)
        if key not in (rules.get("wrap") or {}):
            rules.setdefault("wrap", {})[key] = {"command": source, "spec": spec, "event": event, "graft": True}
            settings.setdefault("hooks", {}).setdefault(event, []).append({"hooks": [{"type": "command",
                                                                                       "command": RUN.format("wrap", key)}]})
    for text, spec in wraps:
        hit = 0
        only, _, bare = text.rpartition("@") if "@" in text.split(" ")[0] else ("", "", text)
        for event, group, hook in every():
            if bare in hook["command"] and not mine(hook) and only in ("", event):
                key = rid(hook["command"], spec)
                rules.setdefault("wrap", {})[key] = {"command": hook["command"], "spec": spec, "event": event}
                hook["command"] = RUN.format("wrap", key)
                hit += 1
        hit += sum(bare in w["command"] and w["spec"] == spec for w in (rules.get("wrap") or {}).values())
        notes += [f"--wrap {text}: no hook holds it"] * (not hit)
    for event in fuses:
        for group in (settings.get("hooks") or {}).get(event, []):
            # a wrapped hook may be fused (its gates hold inside the fuse); the piece's own --hook is never fused
            cmds = [h for h in group.get("hooks", []) if h.get("type") == "command" and not h["command"].endswith(" --hook")
                    and " fuse " not in h["command"]]
            if len(cmds) >= 2:
                key = rid(event, *[h["command"] for h in cmds])
                rules.setdefault("fuse", {})[key] = [h["command"] for h in cmds]
                group["hooks"] = [h for h in group["hooks"] if h not in cmds] + [{"type": "command", "command": RUN.format("fuse", key)}]
    for k, texts, say in quorums:
        picked = [(e, g, h) for e, g, h in every() if any(t in h["command"] for t in texts) and not mine(h)]
        if len(picked) < 2 or len({e for e, _, _ in picked}) != 1:
            done = any(all(any(t in c for c in v["commands"]) for t in texts) for v in (rules.get("quorum") or {}).values())
            notes += [f"--quorum {'|'.join(texts)}: needs two or more hooks of one event, found {len(picked)}"] * (not done)
            continue
        key = rid(str(k), *[h["command"] for _, _, h in picked])
        rules.setdefault("quorum", {})[key] = {"k": k, "commands": [h["command"] for _, _, h in picked], "say": say}
        for _, group, hook in picked:
            group["hooks"].remove(hook)
        picked[0][1]["hooks"].append({"type": "command", "command": RUN.format("quorum", key)})
    for event, regex, line in jits:
        item = {"on": event, "match": regex, "line": line}
        if item not in rules.setdefault("jit", []):
            rules["jit"].append(item)
    rules["imprint"] = bool(imprint)
    for event in list((settings.get("hooks") or {})):
        settings["hooks"][event] = [g for g in settings["hooks"][event] if g.get("hooks")]
    settings_merge.save(target, settings)
    path.write_text(json.dumps(rules, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return notes


def parse_args(args: list) -> dict:
    args = list(args)
    while "--recipe" in args:
        at = args.index("--recipe")
        recipe = HERE / "recipes" / (args[at + 1] + ".json")
        if not recipe.is_file():
            raise SystemExit(f"REFUSED: no recipe {recipe.name} in {recipe.parent}. Nothing was written.")
        args[at:at + 2] = [str(a) for a in json.loads(recipe.read_text(encoding="utf-8"))]
    out = {"grafts": [], "wraps": [], "fuses": [], "quorums": [], "jits": [], "imprint": True, "undo": False}
    it = iter(args)
    for a in it:
        if a == "--wrap":
            text, _, spec = next(it).rpartition("=")
            out["wraps"].append((text, spec))
        elif a == "--graft":
            text, _, rest = next(it).rpartition("=")
            event, _, spec = rest.partition(":")
            out["grafts"].append((text, event, spec))
        elif a == "--fuse":
            out["fuses"].append(next(it))
        elif a == "--quorum":
            head, _, say = next(it).partition("=")
            k, _, texts = head.partition(":")
            out["quorums"].append((int(k), [t for t in texts.split("|") if t], say))
        elif a == "--jit":
            head, _, line = next(it).partition("=")
            event, _, regex = head.partition("~")
            out["jits"].append((event, regex, line))
        elif a == "--no-imprint":
            out["imprint"] = False
        elif a == "--undo":
            out["undo"] = True
    return out


def selftest() -> int:
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "repo"
        repo.mkdir()
        settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": "python a.py"},
                                                                {"type": "command", "command": "python b.py"}]}],
                                    "Stop": [{"hooks": [{"type": "command", "command": "python meter.py"}]},
                                             {"hooks": [{"type": "command", "command": "python tide.py"}]}],
                                    "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "python wall.py"}]}]})
        before = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        notes = install(repo, **parse_args(["--wrap", "wall.py=soften,cap:200", "--wrap", "nothere=once", "--wrap", "SessionStart@wall.py=once",
                                            "--fuse", "SessionStart", "--quorum", "2:meter.py|tide.py=fresh start?",
                                            "--graft", "wall.py=UserPromptSubmit:after:100,every:5", "--jit", "PreToolUse~pytest=Tests: -q"]))
        cfg = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        rules = json.loads((repo / ".claude" / "hooks" / "flow-mod.json").read_text(encoding="utf-8"))
        text = json.dumps(cfg)
        assert notes == ["--wrap nothere: no hook holds it", "--wrap SessionStart@wall.py: no hook holds it"], notes
        assert "wall.py" not in text and "a.py" not in text and "meter.py" not in text, text
        assert text.count('flow_mod.py\\" wrap') == 2 and text.count('flow_mod.py\\" fuse') == 1, text
        assert text.count('flow_mod.py\\" quorum') == 1, text
        assert len(rules["wrap"]) == 2, "an Event@ wrap reached another event"
        assert len(cfg["hooks"]["Stop"]) == 2, cfg["hooks"]["Stop"]        # the piece's own Stop hook + the quorum
        assert len(cfg["hooks"]["UserPromptSubmit"]) == 2 and any(w.get("graft") for w in rules["wrap"].values()), cfg
        assert rules["jit"] == [{"on": "PreToolUse", "match": "pytest", "line": "Tests: -q"}], rules
        assert (repo / ".claude" / "hooks" / "flow_mod.py").is_file() and (repo / ".claude" / "hooks" / "hookkit.py").is_file()
        snap = (repo / ".claude" / "settings.json").read_bytes()
        assert install(repo, **parse_args(["--wrap", "wall.py=soften,cap:200", "--fuse", "SessionStart", "--quorum", "2:meter.py|tide.py=fresh start?",
                                           "--jit", "PreToolUse~pytest=Tests: -q"])) == []
        assert (repo / ".claude" / "settings.json").read_bytes() == snap, "run again changed settings"
        install(repo, undo=True)
        back = json.dumps(json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8")))
        for c in ("python a.py", "python b.py", "python wall.py", "python meter.py", "python tide.py"):
            assert back.count(c) == 1, (c, back)
        assert "\\\" wrap " not in back and "\\\" fuse " not in back and json.dumps(before["hooks"]["PreToolUse"][0]) in back
        for recipe in sorted((HERE / "recipes").glob("*.json")):
            assert parse_args(["--recipe", recipe.stem]) != parse_args([]), f"recipe {recipe.name} holds nothing"
        ghost = repo / "ghost"
        try:
            install(ghost)
        except SystemExit as stop:
            assert str(stop).startswith("REFUSED"), stop
        else:
            raise AssertionError("a path that is no folder was not refused")
    print("flow.mod install OK")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    repo = settings_merge.repo_arg(sys.argv[1:], __doc__, FLAGS)
    for note in install(repo, **parse_args(sys.argv[2:])):
        print("NOTE:", note)
    print("flow.mod installed")
