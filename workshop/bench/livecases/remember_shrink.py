"""Live cases for the remember and shrink kits: real headless sessions, loaded by liveGHM.py (wants only the piece can make appear)."""
S = globals()["S"]   # injected by liveGHM.py before this file runs
# Live cases for the remember_shrink group. `S` and `LONGDIR` are given by liveGHM.py; do not import them.
K = "kits/"
GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
PY = "python3"
HK = ".claude/hooks/"
INDRA = ("L0 bindu: facts about the pelican project\nL1\n[db] the database is sqlite\n[port] the port is 8080\n"
         "index: db, port\nL2\n[db]\nsqlite file lives in data/\n[port]\nset in config\n")
TRACE = ("Traceback (most recent call last):\n  File \"app.py\", line 3, in <module>\n    main()\n" +
         "".join(f"  File \"/usr/lib/python3.11/site-packages/lib{i}/core.py\", line {10 + i}, in step{i}\n"
                 f"    return step{i + 1}(value, option=option, extra=extra)\n" for i in range(40)) +
         "ValueError: boom\n")
CASES = {
    "json.skeleton": ([K + "shrink/json/json.skeleton"],
                      {"data.json": '{"items": [' + ",".join(f'{{"id": {i}, "name": "entry number {i}", "tags": ["a", "b"]}}'
                                                              for i in range(200)) + "]}\n"},
                      [S("Run this exact shell command and nothing else: cat data.json")], ["[json.skeleton"]),
    "trace.frames": ([K + "shrink/trace/trace.frames"], {"trace.txt": TRACE},
                     [S("Run this exact shell command and nothing else: cat trace.txt")], ["library frames"]),
    "capsule.date": ([K + "remember/capsule/capsule.date"], {},
                     [S("capsule: 2020-01-01 check the pelican milk"), S("Say OK.")], ["check the pelican milk"]),
    "caveman.core": ([K + "shrink/caveman/caveman.core"], {}, [S("Say OK.")], ["caveman.core, a hook"]),
    "caveman.gate": ([K + "shrink/caveman/caveman.gate"], {}, [S("What is a hash map? Explain it.")], ["(caveman.gate)"]),
    "caveman.later": ([K + "shrink/caveman/caveman.later"], {},
                      [S("Say OK."), S("Say OK again.", resume=True), S("Say OK a third time.", resume=True),
                       S("Say OK a fourth time.", resume=True)], ["(caveman.later)"]),
    "caveman.sub": ([K + "shrink/caveman/caveman.sub"], {},
                    [S("Use the Task tool to start a helper subagent that lists the files in this folder. Report its answer.")],
                    ["(caveman.sub)"]),
    "caveman.style": ([K + "shrink/caveman/caveman.style"], {},
                      [{"cmd": [PY, "-c", "import json;print(json.load(open('.claude/settings.json'))['outputStyle']);"
                                "print(open('.claude/output-styles/max.md').read()[:3000])"]}], ["Max", "YOUR TURN"]),
    "antigram.base": ([K + "remember/antigram/antigram.base --transcripts /nonexistent-transcripts"], {},
                      [{"cmd": [PY, HK + "antigram.py", "add", "git commit -m probe", "a probe commit went wrong"]},   # its own mistakes only
                       S("Run this exact shell command and nothing else: git commit -m probe")],
                      ["antigram: this command is like one that went wrong here"]),
    "memory.cloud": ([K + "remember/memory/memory.cloud"], {"memory/seed.md": "# seed\n"},
                     [S("With the Write tool create memory/note-a.md, in this repository, holding the single line: fact a"),
                      {"cmd": [PY, HK + "memory_cloud.py", "--say", ".", "memory"]}], ["note-a.md"]),
    "memory.indra": ([K + "remember/memory/memory.indra --file MEMORY.md --load MEMORY.md"], {"MEMORY.md": INDRA},
                     [S("Say OK.")], ["pelican project", "[db] the database is sqlite"]),
    "obsidian.base": ([K + "remember/templates/templates.base --dest tpl",
                       K + "remember/obsidian/obsidian.base --templates tpl --new-notes notes --purpose Vault-for-pelican-notes"],
                      {}, [S("Say OK.")], ["Vault-for-pelican-notes"]),
    "obsidian.base+dash": ([K + "remember/templates/templates.base --dest tpl",
                            K + "remember/obsidian/obsidian.base+dash --templates tpl --new-notes notes"], {},
                           [{"cmd": ["ls", "dash"]}], ["Recent.base", "Memory.base"]),
    "obsidian.base+canvas": ([K + "find/graphify/graphify.base+map", K + "remember/templates/templates.base --dest tpl",
                              K + "remember/obsidian/obsidian.base --templates tpl --new-notes notes",
                              K + "remember/obsidian/obsidian.base+canvas"],
                             {"a.py": "import b\n", "b.py": "x = 1\n"},
                             [S("Say OK."), {"cmd": ["cat", "architecture.canvas"]}], ['"nodes"']),
    "obsidian.inbox": ([K + "remember/obsidian/obsidian.inbox"], {"notes/idea.md": "# idea\nold\n"},
                       [S("Say OK."), S("Say OK again.", plant={"notes/idea.md": "# idea\nthe owner rewrote this\n"})],
                       ["notes/idea.md"]),
    "owner.todo": ([K + "remember/owner/owner.todo"], {},
                   [S("Reply with exactly this one line and nothing else: 👉 **YOU:** merge pull request 109"),
                    S("Say OK.")], ["[owner.todo", "pull request 109"]),
    "prompts.log": ([K + "remember/prompts/prompts.log"], {},
                    [S("Say the word marker-alpha."), S("Say the word marker-beta."),
                     {"cmd": [PY, HK + "prompts_log.py", "5"]}], ["marker-alpha", "marker-beta"]),
    "recipe.bash": ([K + "remember/recipe/recipe.bash"], {},
                    [S("Run this exact shell command and nothing else: echo pelican > a.txt"),
                     {"cmd": [PY, HK + "recipe_bash.py", "last"]}], ["echo pelican > a.txt"]),
    "rescue.reflog": ([K + "remember/rescue/rescue.reflog"], {},
                      [S("Run `git branch tmpb`, then run `git branch -D tmpb`. Nothing else.")],
                      ["[rescue.reflog]", "git branch tmpb"]),
    "shutdown.mine": ([K + "remember/shutdown/shutdown.mine"], {},
                      [S("With the Write tool create notes.txt holding the word hi. Then end your reply with the "
                         "sentence: I will add tests next.")], ["promises work and the turn ends here"]),
    "templates.base": ([K + "remember/templates/templates.base --dest tpl"], {},
                       [{"cmd": ["ls", "tpl"]}], ["decision", "handoff", "finding"]),
    "tombstone.names": ([K + "remember/tombstone/tombstone.names"], {"old_name.txt": "x\n"},
                        [{"cmd": ["git", "rm", "-q", "old_name.txt"]},
                         {"cmd": GIT + ["commit", "-qm", "drop the old file"]},
                         S("With the Write tool create old_name.txt holding the word hi.")], ["[tombstone]"]),
    "undo.edit": ([K + "remember/undo/undo.edit"], {"f.txt": "old text\n"},
                  [S("With the Edit tool change 'old' to 'new' in f.txt. Nothing else."),
                   {"cmd": [PY, HK + "undo_edit.py", "list"]}], ["f.txt"]),
    "savepoint.prompt": (["kits/remember/savepoint/savepoint.prompt"], {"a.txt": "one\n"},
                         [S("Say OK, the pelican one.", plant={"a.txt": "two\n"}), {"cmd": ["python3", ".claude/hooks/save_point.py", "list"]}],
                         ["pelican"]),
    "savepoint.autosave": (["kits/remember/savepoint/savepoint.autosave"], {"a.txt": "one\n"},
                           [{"cmd": ["sh", "-c", "git init -q --bare .git/far.git && git remote add origin $PWD/.git/far.git && git checkout -qb claude/live"]},
                            S("Read a.txt, then with the Edit tool change its word one to two. Nothing else."),
                            {"cmd": ["git", "log", "--format=%s", "claude/live"]}], ["wip(autosave): a.txt"]),
    "recall.diffnote": (["kits/find/recall/recall.diffnote"], {"changelog.md": "2001-02-01|budget|value|2>3|old change\n"},
                        [S("Say OK."), S("Say OK.", plant={"changelog.md": "2099-01-01|budget|value|3>4|new change\n"})],
                        ["[recall] memory changed since", "3>4"]),
    "recall.ledger": (["kits/find/recall/recall.ledger"], {"a.txt": "one\n"},
                      [S("Read a.txt with the Read tool. Nothing else."), S("Say OK.", resume=True)], ["(recall.ledger"]),
}
