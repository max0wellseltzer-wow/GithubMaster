"""build_family - render the 16 CODE type skills from types.json (the single source of truth; never edit a rendered
SKILL.md by hand). Each folder gets a SKILL.md carrying the full profile Max listed: personality, strategy,
protocol and actions, state, brainwave pattern (tempo), abilities, memory, toolset, context, harness, build, and
the done-check.

    python build_family.py            # dry run: what would be written or changed
    python build_family.py --write    # write ~/.claude/skills/<id>/SKILL.md for every type
    python build_family.py --selftest
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from code_types import PROOF_FLAGS, load  # noqa: E402

MARK = "<!-- rendered by code-types/build_family.py from types.json: edit types.json, not this file -->"


def _plain(s: str) -> str:
    """YAML-safe one-liner for the description: no ': ' and no ' #' (the library's yaml-safe gate)."""
    return s.replace(": ", " - ").replace(" #", " ").replace('"', "'")


def description(t: dict, data: dict) -> str:
    if t.get("description"):                      # 2026-10-24: a hand-written, job-first description kept in types.json
        return _plain(t["description"])           # (findable: the label-first template ranked these 16 worst in the library)
    dims = data["dims"]
    return _plain(
        f"{t['name']} - CODE type {t['num']} of 16. Its work - {t['purpose']}. Switches on a {t['plan']}-planning, "
        f"{t['tempo']}-tempo ({dims['tempo_meaning'][t['tempo']]}) profile with its own protocol, tools, memory and "
        f"done-check ({t['done']}). Use this whenever the code-types dispatcher names {t['name']}, Max types the "
        f"{t['id']} marker, or the work in front of you has that purpose, even if nobody names the type. "
        f"Pairs with code-types, {', '.join(t['abilities'][:4])}.")


def render(t: dict, data: dict) -> str:
    dims = data["dims"]
    L = ["---", f"name: {t['id']}", f"description: {description(t, data)}", "---", "", MARK, "",
         f"# {t['name']} (CODE type {t['num']})", "",
         f"**Purpose:** {t['purpose']}.  ",
         f"**Not this type:** {t['not']}.  ",
         f"**Name:** {t['bred']}.", "",
         "Every type is the same Claude (the genome, below) with this profile switched on. Switch in with the "
         f"`#{t['id']}` marker (`#{t['id']} on` keeps it, `#off` clears) or when "
         "`python ~/.claude/skills/code-types/code_types.py detect \"<request>\"` names it. Switch out when the request "
         "moves to another kind of work; a request with several steps is a chain of types, one per step.", "",
         "## Profile", "",
         "| field | this type |", "|---|---|",
         f"| personality | {t['personality']} |",
         f"| strategy | {t['strategy']} |",
         f"| state | {t['state']} |",
         f"| brainwave pattern (tempo) | {t['tempo']}: {dims['tempo_meaning'][t['tempo']]} |",
         f"| planning depth | {t['plan']} |",
         f"| how candidates are made | {t['breed']}: {dims['breed_meaning'][t['breed']]} |",
         f"| abilities (grafted skills) | {', '.join(t['abilities'])} |",
         f"| toolset | {t['toolset']} |",
         f"| context to load first | {t['context']} |",
         f"| harness | {t['harness']} |",
         f"| build (what it hands over) | {t['build']} |",
         f"| horizon (how long the code must live) | {t['horizon']} |",
         f"| memory | `{data['genome']['memory_dir']}/{t['id']}.md` (read the last lessons first; add one when something is learned) |",
         "", "## Protocol and actions", ""]
    L += [f"{i}. {s}" for i, s in enumerate(t["protocol"], 1)]
    L += ["", "## Done", "",
          f"Done when: {t['done']}.", "",
          "```",
          f"python ~/.claude/skills/code-types/code_types.py check {t['id']} --repo <repo> [--base HEAD]"
          + PROOF_FLAGS.get(t["check"], ""),
          f"python ~/.claude/skills/code-types/code_types.py learn {t['id']} \"<one lesson>\"",
          f"python ~/.claude/skills/code-types/code_types.py profile {t['id']}     # the profile + the last lessons",
          "```", "",
          (f"The check `{t['check']}` is mechanical: it reads the working diff (tracked changes plus untracked files)."
           + (" The proof flag is suggested, never required: without it the check says WARN and names what it did not"
              " prove; with it, a failed proof is FAIL." if t["check"] in PROOF_FLAGS else "")
           if t["check"] != "advisory" else
           "This type has no mechanical check yet (ADVISORY): judge the done line yourself and say so in the report."),
          "", "## Genome (kept by every type; no profile switches it off)", ""]
    L += [f"- {r}" for r in data["genome"]["rules"]]
    return "\n".join(L) + "\n"


def plan(data: dict, root: Path) -> list[tuple[Path, str, str]]:
    out = []
    for t in data["types"]:
        p = root / t["id"] / "SKILL.md"
        new = render(t, data)
        old = p.read_text(encoding="utf-8") if p.is_file() else None
        if old is not None and MARK not in old:
            out.append((p, "REFUSE (exists and was not rendered by this tool)", new))
        else:
            out.append((p, "same" if old == new else ("create" if old is None else "update"), new))
    return out


def write(data: dict, root: Path) -> list[str]:
    done = []
    for p, act, new in plan(data, root):
        if act in ("create", "update"):
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(new, encoding="utf-8")
        done.append(f"{act:<8} {p}")
    return done


def _selftest() -> bool:
    data = load()
    ok = {}
    descs = [description(t, data) for t in data["types"]]
    ok["every description is YAML-safe (no ': ', no ' #') and has a 'Use when' trigger"] = all(
        ": " not in d and " #" not in d and ("Use this whenever" in d or "Use when" in d) for d in descs)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        first = write(data, root)
        ok["first write creates 16 folders"] = sum(x.startswith("create") for x in first) == 16
        ok["second write changes nothing (idempotent)"] = all(x.startswith("same") for x in write(data, root))
        (root / "quind" / "SKILL.md").write_text("hand made\n", encoding="utf-8")
        ok["a hand-made SKILL.md is never overwritten"] = any(
            "REFUSE" in a for p, a, _ in plan(data, root) if p.parent.name == "quind")
        body = (root / "rootmend" / "SKILL.md").read_text(encoding="utf-8")
        ok["rendered page carries every profile field Max listed"] = all(
            f in body for f in ("personality", "strategy", "state", "brainwave", "abilities", "toolset", "context",
                                "harness", "build", "memory", "Protocol and actions", "Genome"))
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    data, root = load(), HERE.parent
    if "--write" in argv:
        print("\n".join(write(data, root)))
    else:
        for p, act, _ in plan(data, root):
            print(f"{act:<8} {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
