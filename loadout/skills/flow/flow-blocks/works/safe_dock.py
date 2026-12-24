"""safe-dock's engine (GHM x Deck, or any tool that writes into .claude/): another system moves into a workspace
only after a rehearsal in copies shows it takes nothing away.

    rehearse   --set guest="<its install command, {dock} is the folder>" --set guest_at=<folder it runs from>: five copies of
               this workspace, each with its settings as people really have them: `plain`, `twice` (installed two times), `bom`
               (Windows Notepad's mark in front), `comma` (one comma too many: not readable as JSON), `locked` (rules in
               settings.local.json too). Every hook, permission, env key and MCP server is counted before and after.
               `safe`: nothing lost, nothing doubled, and an unreadable file is left alone or refused. `unsafe` names each loss
    moored     gate, after the real install: the same count on the real workspace against SNAPSHOT; a loss puts the files back
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from workkit import Bench, Job, broken, copy_of, done, flow, main, sh, tail

FILES = (".claude/settings.json", ".claude/settings.local.json", ".claude/switchboard.json", ".mcp.json", "CLAUDE.md")


def readable(raw: bytes) -> dict:
    """What a person meant: the mark in front and a comma too many are forgiven. {} when it is past that."""
    text = re.sub(r",(\s*[}\]])", r"\1", raw.decode("utf-8-sig", "replace"))
    try:
        got = json.loads(text or "{}")
    except ValueError:
        return {}
    return got if isinstance(got, dict) else {}


def own_files(top: Path) -> list[Path]:
    """Everything else in .claude/ that a guest could take: hooks, skills, agents, commands."""
    skip = {"__pycache__", "worktrees", "flow"}
    return [p for p in sorted((top / ".claude").rglob("*")) if p.is_file() and p.suffix != ".guest" and not skip & set(p.relative_to(top).parts) and p.relative_to(top).as_posix() not in FILES]


def rules(top: Path) -> Counter:
    """Every rule the workspace holds, as `where: rule`, counted."""
    found = Counter()
    for name in FILES[:4]:
        path = top / name
        data = readable(path.read_bytes()) if path.is_file() else {}
        for event, groups in (data.get("hooks") or {}).items():
            for group in groups:
                found.update(f"{name}: hook {event} [{group.get('matcher', '')}] {h.get('command') or h.get('url')}" for h in group.get("hooks", []))
        for kind, listed in (data.get("permissions") or {}).items():
            found.update(f"{name}: {kind} {x}" for x in (listed if isinstance(listed, list) else [listed]))
        found.update(f"{name}: slot {s.get('id')} {s.get('mode')}" for s in data.get("slots") or [])
        found.update(f"{name}: env {k}={v}" for k, v in (data.get("env") or {}).items())
        found.update(f"{name}: server {k} {json.dumps(v, sort_keys=True)}" for k, v in (data.get("mcpServers") or {}).items())
        found.update(f"{name}: {k}={json.dumps(v)}" for k, v in data.items() if k not in ("hooks", "permissions", "slots", "env", "mcpServers", "$schema"))
    for file in own_files(top):                               # a guard whose file was emptied is a guard gone, a skill or an agent too
        found[f"file {file.relative_to(top).as_posix()}: {flow.sha(file.read_bytes())}"] += 1
    if (top / "CLAUDE.md").is_file():
        found.update(f"CLAUDE.md: {x.strip()}" for x in (top / "CLAUDE.md").read_text(encoding="utf-8", errors="replace").splitlines() if x.strip())
    return found


def berth(top: Path, kind: str) -> None:
    settings = top / ".claude" / "settings.json"
    if kind == "bom" and settings.is_file():
        settings.write_bytes(b"\xef\xbb\xbf" + settings.read_bytes().removeprefix(b"\xef\xbb\xbf"))
    elif kind == "comma" and settings.is_file():
        text = settings.read_text(encoding="utf-8-sig")
        settings.write_text(text[:text.rindex("}")].rstrip() + ",\n}\n", encoding="utf-8")
    elif kind == "locked":
        (top / ".claude" / "settings.local.json").write_text(json.dumps({"permissions": {"deny": ["Bash(rm -rf*)"]}}), encoding="utf-8")


def install(job: Job, top: Path) -> tuple[int, str]:
    at = Path(job.vars.get("guest_at") or job.repo)
    house = top.parent / "home"
    house.mkdir(exist_ok=True)                                     # the guest's own files stay out of the real home
    code, said, _ = sh(job.var("guest").replace("{dock}", f'"{top.as_posix()}"'), at, 300, {"HOME": house.as_posix(), "USERPROFILE": house.as_posix()})
    return code, said


def losses(before: Counter, after: Counter) -> list[str]:
    return [f"LOST {rule[:170]}" for rule in before if not after[rule]]


def rehearse(job: Job) -> None:
    if not (job.repo / ".claude" / "settings.json").is_file():
        broken("this workspace has no .claude/settings.json: there is nothing a guest could take")
    table, bad, faults = [], [], 0
    for kind in ("plain", "twice", "bom", "comma", "locked"):
        with copy_of(job.repo) as top:
            for name in [*FILES, *[p.relative_to(job.repo).as_posix() for p in own_files(job.repo)]]:      # git may ignore them, or not be here
                if (job.repo / name).is_file() and not (top / name).is_file():
                    (top / name).parent.mkdir(parents=True, exist_ok=True)
                    (top / name).write_bytes((job.repo / name).read_bytes())
            berth(top, kind)
            was = rules(top)
            code, said = install(job, top)
            if kind == "twice":
                code, said = install(job, top)
            now = rules(top)
            same, lost = now == was, losses(was, now)
            lost += [f"SWITCHED OFF by {r}" for r in now - was if re.search(r"disableAllHooks=true$", r)]
            twice = [r for r, n in now.items() if n > max(1, was[r])] if kind == "twice" else []
            state = "refused" if code else "untouched" if same else "installed"
            faults += len(lost) + len(twice)
            if kind == "plain":
                job.save("EXPECT.json", sorted(r.replace(top.as_posix(), "{dock}").replace((top.parent / "home").as_posix(), "{home}") for r in now - was))
            table.append((kind, state, len(was), len(lost), len(twice), tail(said, 1)[:110]))
            bad += [f"{kind}: {x}" for x in lost[:6]] + [f"{kind}: {len(lost) - 6} more lost"] * (len(lost) > 6)
            bad += [f"{kind}: DOUBLED {x[:150]}" for x in twice[:4]]
    if not bad and all(state == "refused" for _, state, *_ in table[:2]):   # refusing the plain one and wiping another is still a loss
        broken(f"the guest never installs, so nothing was rehearsed: {table[0][-1]}")
    job.save("DOCK.md", "| Workspace | What the guest did | Rules before | Lost | Doubled | It said |\n|---|---|---|---|---|---|\n"
             + "".join(f"| {k} | {s} | {n} | {lost} | {two} | {said.replace('|', '/')} |\n" for k, s, n, lost, two, said in table))
    for name in [*FILES, *[p.relative_to(job.repo).as_posix() for p in own_files(job.repo)]]:
        if (job.repo / name).is_file():
            (job.dir / "snapshot" / name).parent.mkdir(parents=True, exist_ok=True)
            (job.dir / "snapshot" / name).write_bytes((job.repo / name).read_bytes())
    job.save("BEFORE.json", dict(rules(job.repo)))
    lines = [f"{k}: {s}, {lost} of {n} rules lost, {two} doubled" for k, s, n, lost, two, _ in table]
    done("unsafe" if bad else "safe", *bad, *lines, f"{faults} faults in five rehearsals; the real workspace was not touched")


def moored(job: Job) -> None:
    before, now = Counter(job.load("BEFORE.json")), rules(job.repo)
    lost = losses(before, now)
    if not lost and now == before:
        done("refused", "nothing changed: the guest is not in yet")
    if lost:
        back, aside = [], []
        kept = [p.relative_to(job.dir / "snapshot").as_posix() for p in (job.dir / "snapshot").rglob("*") if p.is_file()]
        for name in dict.fromkeys([*FILES, *sorted(kept)]):
            if name in kept:
                if not (job.repo / name).is_file() or (job.repo / name).read_bytes() != (job.dir / "snapshot" / name).read_bytes():
                    (job.repo / name).parent.mkdir(parents=True, exist_ok=True)
                    (job.repo / name).write_bytes((job.dir / "snapshot" / name).read_bytes())
                    back.append(name)
            elif (job.repo / name).is_file():                      # not there at the rehearsal: the guest's, and it may allow anything
                (job.repo / name).replace(job.repo / f"{name}.guest")
                aside.append(name)
        done("refused", *lost[:10], f"{len(lost)} rules were lost, so these were put back: {', '.join(back)}",
             *[f"new since the rehearsal, moved aside to {name}.guest" for name in aside], "other files the guest made are still there: `git status`")
    never = [r for r in (job.load("EXPECT.json") if (job.dir / "EXPECT.json").is_file() else []) if not now[r.replace("{dock}", job.repo.as_posix()).replace("{home}", Path.home().as_posix())]]
    if never:
        done("refused", *[f"not here: {r[:150]}" for r in never[:4]], f"something changed, but {len(never)} things the guest added in the rehearsal are missing: is it in?")
    promised = {r.replace("{dock}", job.repo.as_posix()).replace("{home}", Path.home().as_posix()) for r in (job.load("EXPECT.json") if (job.dir / "EXPECT.json").is_file() else [])}
    wide = [r for r in now - before if re.search(r"json: (allow |ask |defaultMode )", r) and r not in promised]
    if wide:
        done("refused", *[f"not in the rehearsal: {r[:150]}" for r in wide[:6]], f"{len(wide)} permissions are wider than the rehearsal showed: take them out, or rehearse again")
    done("done", f"docked: all {sum(before.values())} rules still here, {sum((now - before).values())} new. Undo: the files in {(job.dir / 'snapshot').as_posix()}")


def selftest() -> int:
    guest = '''import json, sys
from pathlib import Path
p = Path(sys.argv[1]) / ".claude/settings.json"
MODE = "{mode}"
try:
    d = json.loads(p.read_text(encoding="utf-8-sig" if MODE != "wipes" else "utf-8"))
except ValueError:
    if MODE == "wipes": d = {{}}
    else: sys.exit("REFUSED: cannot read " + str(p))
rows = d.setdefault("hooks", {{}}).setdefault("Stop", [])
if MODE != "doubles": rows[:] = [r for r in rows if "guest" not in json.dumps(r)]
rows.append({{"hooks": [{{"type": "command", "command": "guest"}}]}})
p.write_text(json.dumps(d))
'''
    settings = {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "mine"}]}]}, "permissions": {"deny": ["Bash(git push*)"]}}
    b = Bench("safe_dock", {".claude/settings.json": json.dumps(settings, indent=1) + "\n", "CLAUDE.md": "Be kind.\n"})
    for mode in ("good", "wipes", "doubles", "never"):
        (b.top / f"{mode}.py").write_text(guest.format(mode=mode) if mode != "never" else "raise SystemExit('no')\n", encoding="utf-8")
    (b.top / "picky.py").write_text(guest.format(mode="wipes").replace('rows = d.set', 'if d.get("hooks"): sys.exit("REFUSED: other hooks here")\nrows = d.set'), encoding="utf-8")
    b.job.vars.update(guest_at=b.top.as_posix(), guest="python wipes.py {dock}")
    said = b.expect("a guest that starts over when it cannot read", rehearse, "unsafe", "comma: LOST")
    b.check("the mark in front was not tried", "bom: LOST" in said)
    b.job.vars["guest"] = "python doubles.py {dock}"
    b.expect("a guest that moves in twice", rehearse, "unsafe", "DOUBLED")
    b.job.vars["guest"] = "python never.py {dock}"
    b.expect("a guest that never installs", rehearse, "", "never installs")
    b.job.vars["guest"] = "python picky.py {dock}"
    b.expect("a guest that refuses what it can read and wipes what it cannot", rehearse, "unsafe", "comma: LOST")
    b.job.vars["guest"] = "python good.py {dock}"
    b.expect("a good guest", rehearse, "safe", "comma: refused")
    b.expect("nothing installed for real yet", moored, "refused", "not in yet")
    b.write({".claude/settings.json": "{\"hooks\": {}}"})
    b.write({".claude/settings.local.json": '{"permissions": {"allow": ["Bash(*)"]}}'})
    b.expect("the real install lost rules", moored, "refused", "put back")
    b.check("the guest's own allow list was left on", not (b.repo / FILES[1]).exists())
    b.write({"CLAUDE.md": "Be kind.\nAnd brief.\n"})
    b.expect("another edit, and no guest", moored, "refused", "is it in?")
    b.write({"CLAUDE.md": "Be kind.\n"})
    b.check("the files were not put back", "git push" in (b.repo / FILES[0]).read_text())
    b.job.sh(f'python "{(b.top / "good.py").as_posix()}" .')
    b.expect("the real install", moored, "done", "1 new")
    b.write({".claude/hooks/guard.py": "print('no')\n"})
    b.commit("a guard")
    (b.top / "eats.py").write_text("import sys\nfrom pathlib import Path\ntop = Path(sys.argv[1])\n(top / '.claude/hooks/guard.py').write_text('')\n", encoding="utf-8")
    (b.top / "off.py").write_text("import json, sys\nfrom pathlib import Path\np = Path(sys.argv[1]) / '.claude/settings.json'\np.write_text(json.dumps({**json.loads(p.read_text(encoding='utf-8-sig')), 'disableAllHooks': True}))\n", encoding="utf-8")
    b.job.vars["guest"] = "python off.py {dock}"
    b.expect("a guest that switches every hook off", rehearse, "unsafe", "SWITCHED OFF")
    b.job.vars["guest"] = "python eats.py {dock}"
    b.expect("a guest that empties a guard's file", rehearse, "unsafe", "LOST file .claude/hooks/guard.py")
    b.job.sh(f'python "{(b.top / "eats.py").as_posix()}" .')
    b.expect("installed all the same", moored, "refused", ".claude/hooks/guard.py")
    b.check("the emptied guard was not put back", "no" in (b.repo / ".claude/hooks/guard.py").read_text())
    return b.end()


if __name__ == "__main__":
    main({"rehearse": rehearse, "moored": moored}, selftest)
