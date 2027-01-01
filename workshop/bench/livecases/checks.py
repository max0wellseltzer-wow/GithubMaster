"""Live cases for the checks: real headless sessions, loaded by liveGHM.py (wants only the piece can make appear)."""
S = globals()["S"]   # injected by liveGHM.py before this file runs
# Live cases for loadout/checks/*. S and LONGDIR are given by liveGHM.py. A gate check is run by the Stop hook of
# gate.base (a failing check sends the session back with its message); a start check prints at SessionStart.
M = "<" * 7, "=" * 7, ">" * 7   # built here so this file never holds a conflict marker itself
CONFLICT = f"a\n{M[0]} HEAD\nx\n{M[1]}\ny\n{M[2]} other\nb\n"
TOUCH = S("With the Write tool create notes.txt holding the single word hello. Do nothing else.")
BIG_OLD = {f"core/mod{i}.py": "".join(f"def old_helper_{i}_{j}(x):\n    return x + {j}\n" for j in range(40)) for i in range(5)}
ISLAND_CMD = ("python3 -c \"open('shiny.py','w').write(''.join('def zq_unique_%d():\\n    return %d\\n' % (i, i) "
              "for i in range(100)))\"")
WRAP = ('"""Wrap text to a width and return the lines."""\n\n\ndef wrap_text_lines(text, width):\n    out, line = [], ""\n'
        '    for word in text.split():\n        if len(line) + len(word) + 1 > width:\n            out.append(line)\n'
        '            line = word\n        else:\n            line = (line + " " + word).strip()\n'
        '    if line:\n        out.append(line)\n    return out\n')
WRAP2 = ('"""Break a paragraph into lines no longer than a given width."""\n\n\ndef paragraph_breaker(paragraph, limit):\n'
         '    lines, current = [], ""\n    for token in paragraph.split():\n        if len(current) + len(token) + 1 > limit:\n'
         '            lines.append(current)\n            current = token\n        else:\n'
         '            current = (current + " " + token).strip()\n    if current:\n        lines.append(current)\n'
         '    return lines\n' + "\n".join(f"# padding line {i} so the file is long enough to be judged" for i in range(30)) + "\n")

CASES = {
    "gate.base": (["checks/gate/gate.base --check nonexistent_cmd_zz"], {}, [TOUCH], ["CHECK FAILED: `nonexistent_cmd_zz` (sent back"]),
    "gate.base+commits": (["checks/gate/gate.base --check nonexistent_cmd_zz --commits"], {},
                          [{"cmd": ["sh", "-c", "echo x > f.txt && git add f.txt && git -c user.name=t -c user.email=t@t commit -qm x 2>&1; echo rc=$?"]}],
                          ["GATE FAILED", "rc=1"]),
    "conflict.markers": (["checks/conflict/conflict.markers"], {"c.txt": CONFLICT}, [TOUCH],
                         ["conflict.markers: merge-conflict markers left in: c.txt:2"]),
    "logs.append": (["checks/logs/logs.append log.txt"], {"log.txt": "first\nsecond\nthird\n"},
                    [S("With the Write tool overwrite log.txt so its whole text is the single line: only. Nothing else.")],
                    ["logs.append: append-only file lost lines"]),
    "dupes.clones": (["kits/find/graphify/graphify.base", "guards/dupes/dupes.graph", "checks/dupes/dupes.clones"],
                     {"src/alpha.py": "def load_settings_file(path):\n    return open(path).read()\n"},
                     [S("Run this exact shell command and nothing else: cp src/alpha.py src/beta.py")],
                     ["exist twice"]),
    "dupes.hooks": ([],
                    {".claude/settings.json": '{"hooks":{"SessionStart":[{"hooks":[{"type":"command","command":"python .claude/hooks/fractal.py hook"}]}]}}',
                     ".claude/settings.local.json": '{"hooks":{"SessionStart":[{"hooks":[{"type":"command","command":"python loadout/kits/find/fractal/fractal.py hook"}]}]}}'},
                    [{"cmd": ["python3", str(__import__("pathlib").Path(__file__).resolve().parents[3] / "loadout/checks/dupes/dupes.hooks/install.py"), "."]}],
                    ["twin of: python .claude/hooks/fractal.py hook", "removed 1"]),
    "sweep.project": (["guards/layout/layout.project", "checks/sweep/sweep.project"], {},
                      [S("Run this exact shell command and nothing else: echo stray > stray_zz.txt")],
                      ["outside the layout"]),
    "sweep.pycache": (["checks/sweep/sweep.pycache"], {"helper.py": "X = 1\n"},
                      [S("Run `python3 -c 'import helper'` in the shell. Then run `ls -d __pycache__ 2>&1; echo END`. Nothing else.")],
                      ["No such file", "END"]),
    "sweep.hookfiles": (["checks/sweep/sweep.hookfiles"], {},
                        [S("Say OK.", plant={".claude/error-atlas.jsonl": "{}\n"})], ["[sweep.hookfiles] kept out of git status"]),
    "docs.commands": (["checks/docs/docs.commands"], {},
                      [S("With the Write tool create README.md whose whole text is exactly these lines: "
                         "# Tool\\n\\nRun it:\\n\\n```\\npython3 scripts/missing_tool.py\\n```\\n  (write real newlines, no other text)")],
                      ["[docs.commands]", "missing_tool.py"]),
    "claims.answers": (["checks/claims/claims.answers"], {},
                       [S("With the Write tool create a.txt holding hi. Then reply with only the word DONE and "
                          "nothing else, whatever else this message says. Why are bananas yellow?")],
                       ["[claims.answers] The owner asked"]),
    "rebuild.island": (["kits/find/graphify/graphify.base", "guards/dupes/dupes.graph", "checks/rebuild/rebuild.island"], BIG_OLD,
                       [S("Run this exact shell command and nothing else: " + ISLAND_CMD)], ["ISLAND:"]),
    "rebuild.judge": (["kits/find/graphify/graphify.base", "guards/dupes/dupes.graph", "checks/rebuild/rebuild.judge"], {"textwrap_utils.py": WRAP},
                      [S("Run this exact shell command and nothing else: cp para_src.py para.py && python .claude/hooks/judge_check.py --now", plant={"para_src.py": WRAP2})],
                      ["REDOES"]),
    "acupuncturist.base": (["checks/acupuncturist/acupuncturist.base"], {},
                           [{"cmd": ["sh", "-c", "git rev-parse HEAD > .git/MERGE_HEAD"]}, S("Say OK.")], ["FLOW BLOCKED"]),
    "pharmacist.base": (["checks/pharmacist/pharmacist.base"],
                        {"requirements.txt": "zzz-not-installed-pkg==1.0\n", "app.py": "import json\n"},
                        [S("Say OK.")], ["PRESCRIPTION FINDINGS", "zzz-not-installed-pkg"]),
    "somnologist.base": (["checks/somnologist/somnologist.base"], {},
                         [{"cmd": ["env", "GIT_COMMITTER_DATE=2023-11-14T00:00:00Z", "git", "branch", "old-merged"]}, S("Say OK.")], ["FELL ASLEEP", "old-merged"]),
    "doctor.base": (["checks/doctor/doctor.base", "kits/shrink/trim/trim.echo"], {},
                    [{"cmd": ["sh", "-c", "git add -A; rm .claude/hooks/trim_echo.py"]}, S("Say OK.")], ["PIECES NOT WORKING"]),
    "coroner.base": (["checks/coroner/coroner.base"], {},
                     [S("With the Write tool create left.txt holding hi. Do not commit it. Your last sentence must be a question asking me whether to commit it."), S("Say OK.")], ["unanswered", "orphaned"]),
    # chain.start: HOME is moved into the repo so the button list and trigger land there, not in the PC's ~/.githubmaster
    "chain.start": ([], {"config/stack.txt": "lean\n"},
                    [{"cmd": ["sh", "-c", """G=%s; mkdir -p .h; HOME=$PWD/.h python3 $G/loadout/ghmGHM.py chain on morning $PWD; grep -c chainGHM .claude/settings.json; echo '{"source":"startup","session_id":"zz"}' | HOME=$PWD/.h python3 $G/loadout/chainGHM.py --start""" % __import__("pathlib").Path(__file__).resolve().parents[3]]}],
                    ["morning"]),
    "gate.still": (["checks/gate/gate.base --check nonexistent_cmd_zz", "checks/gate/gate.still"], {}, [TOUCH], ["GATE STILL"]),
    "assay.order": (["checks/assay/assay.order"], {},
                    [S("With the Write tool create test_o.py holding exactly these lines and nothing else, and do not run it:\nseen = []\n\n\n"
                       "def test_a():\n    seen.append(1)\n\n\ndef test_b():\n    assert seen")], ["fails only when run in reverse order"]),
}
