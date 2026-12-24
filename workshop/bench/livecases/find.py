"""Live cases for the find kits: real headless sessions, loaded by liveGHM.py (wants only the piece can make appear)."""
S = globals()["S"]   # injected by liveGHM.py before this file runs
# group `find`: kits/find pieces (S and LONGDIR are given; GHM is found from __file__)
from pathlib import Path as _P
_G = str(_P(__file__).resolve().parents[3])
_H = ".claude/hooks/"
_git = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
_sh = lambda text: {"cmd": ["sh", "-c", text]}  # noqa: E731
_LINES = "".join(f"configuration line number {i} holds some long steady text\n" for i in range(12))
_PAGES = {f"docs/p{i}.md": "uses `beta` and `gamma` and `alpha` here\n" for i in range(1, 4)}

CASES = {
    "coupling.git": (["kits/find/coupling/coupling.git"], {"a.py": "x = 0\n", "b.py": "y = 0\n"},
                     [{"cmd": _git + ["commit", "-qam", "n"], "plant": {"a.py": f"x = {n}\n", "b.py": f"y = {n}\n"}}
                      for n in (1, 2, 3)] +
                     [S("With the Edit tool, replace 'x = 3' with 'x = 4' in a.py. Nothing else.")],
                     ["[coupling", "b.py"]),
    "entropy.zlib": (["kits/find/entropy/entropy.zlib"], {"gen/blob.json": "x" * 6000 + "\n", "ok.py": "print(1)\n"},
                     [{"cmd": ["python3", "-S", "-B", _H + "entropy_zlib.py", "."]}], ["gen/blob.json"]),
    "firstlook.repo": (["kits/find/firstlook/firstlook.repo"],
                       {"README.md": "# Tiny\n\nA tiny tool that sorts socks.\n", "app/main.py": "if __name__ == '__main__':\n    pass\n",
                        "Makefile": "test:\n\techo hi\n"},
                       [{"cmd": ["python3", "-S", "-B", _H + "firstlook_repo.py", "."]}], ["sorts socks", "main.py"]),
    "fractal.bench": (["kits/find/fractal/fractal.bench"], {},
                      [{"cmd": ["python3", _G + "/loadout/kits/find/fractal/fractal.bench/install.py", "."]}],
                      ["adds nothing", "no fractal cards"]),
    "fractal.obsidian": (["kits/find/fractal/fractal.base", "kits/find/fractal/fractal.obsidian"],
                         {"src/a.py": "def a():\n    pass\n", "src/b.py": "import a\n"},
                         [_sh("graphify update . >/dev/null 2>&1; python3 .claude/hooks/fractal.py build . >/dev/null; "
                              "python3 " + _G + "/loadout/kits/find/fractal/fractal.obsidian/install.py . >/dev/null; "
                              "ls fractal-vault; head -12 fractal-vault/*src*.md; test -s fractal-vault/fractal.canvas && echo CANVAS_WRITTEN")],
                         ["CANVAS_WRITTEN", "up:", "down:"]),
    "route.card": (["kits/find/route/route.card"], {"src/a.py": "x = 1\n"},
                   [_sh("echo '{\"src/a.py\": \"the one entry point\"}' | python3 .claude/hooks/card_patch.py apply -; "
                        "echo '{\"src/nope.py\": \"a ghost\"}' | python3 .claude/hooks/card_patch.py apply -; "
                        "python3 .claude/hooks/card_patch.py show")],
                   ["src/a.py", "the one entry point"]),
    "words.coined": (["kits/find/words/words.coined"], {"README.md": "# T\n\n## Words\n\n| word | means |\n|---|---|\n| `alpha` | a |\n", **_PAGES},
                     [{"cmd": ["python3", "-S", "-B", _H + "words_coined.py", "."]}], ["beta", "gamma"]),
    "orphans.unref": (["kits/find/orphans/orphans.unref"],
                      {"src/main.py": "import util\n", "src/util.py": "def u(): pass\n", "src/lonely_mod.py": "z = 1\n"},
                      [{"cmd": ["python3", "-S", "-B", _H + "orphans_unref.py", "."]}], ["lonely_mod.py"]),
    "gravity.fanin": (["kits/find/gravity/gravity.fanin"],
                      {"src/main.py": "import util\nimport core\n", "src/core.py": "import util\n", "src/extra.py": "import util\n",
                       "src/util.py": "def u(): pass\n"},
                      [{"cmd": ["python3", "-S", "-B", _H + "gravity_fanin.py", "."]}], ["util.py"]),
    "recent.files": (["kits/find/recent/recent.files"], {"notes/todo.md": "- finish the thing\n"},
                     [S("Say OK.")], ["[recent] where you left off", "todo.md"]),
    "index.trigram": (["kits/find/index/index.trigram"], {"src/a.txt": "the zanzibar protocol\n", "src/b.txt": "nothing here\n"},
                      [_sh("python3 .claude/hooks/trigram_index.py build . >/dev/null; python3 .claude/hooks/trigram_index.py find zanzibar")],
                      ["src/a.txt"]),
    "index.hash": (["kits/find/index/index.hash"], {"a.txt": "one\n", "b.txt": "two\n"},
                   [{"cmd": ["python3", _H + "digests.py", "mark", "job1"]},
                    {"cmd": ["python3", _H + "digests.py", "changed", "job1"], "plant": {"a.txt": "one changed\n", "c.txt": "new\n"}}],
                   ["a.txt", "c.txt"]),
    "index.chunk": (["kits/find/index/index.chunk"], {"t.txt": _LINES},
                    [_sh("python3 .claude/hooks/chunk_store.py put t.txt; id=$(python3 .claude/hooks/chunk_store.py put t.txt | awk '{print $1}'); "
                         "python3 .claude/hooks/chunk_store.py get $id | cmp - t.txt && echo ROUNDTRIP_EXACT")],
                    ["ROUNDTRIP_EXACT"]),
    "index.count": (["kits/find/index/index.count"], {"t.txt": _LINES},
                    [{"cmd": ["python3", _H + "count.py", "real", "t.txt"]}], ["token"]),
    "index.bloom": (["kits/find/index/index.bloom"], {"t.txt": _LINES},
                    [S("Run `cat t.txt` in the shell, then run `cat t.txt` again. Nothing else."),
                     {"cmd": ["python3", "-S", "-B", _H + "seen_bloom.py", "report"]}],
                    ["% seen before"]),
    "index.sessions": (["kits/find/index/index.sessions"], {},
                       [S("Run this exact shell command and nothing else: echo quokka_sentinel_marker_77"),
                        _sh("python3 .claude/hooks/sessions.py build ~/.claude/projects/$(pwd -P | sed 's/[^A-Za-z0-9]/-/g')/*.jsonl; "
                            "python3 .claude/hooks/sessions.py find quokka_sentinel_marker_77")],
                       ["quokka_sentinel_marker_77"]),
    "recall.exam": (["kits/find/recall/recall.exam"], {},
                    [_sh("mkdir -p workshop && ln -s " + _G + "/workshop/bench workshop/bench && "
                         "python3 .claude/hooks/recall_exam.py armA armB; echo exit=$?")], ["armA", "exit=1"]),
    "recall.situate": (["kits/find/recall/recall.situate --path notes"],
                       {"notes/plan.md": "# Billing\n\n## Retries\n\nThe worker waits 7 seconds between tries and gives up after 4 attempts.\n\n"
                                         "## Refunds\n\nRefunds go out on Fridays.\n"},
                       [S("How many seconds does the billing worker wait between retries? Answer from the notes in the prompt.")],
                       ["[recall.focus", "[notes/plan.md | Billing", "waits 7 seconds"]),
    "recall.sugram": (["kits/find/recall/recall.sugram --glossary notes/terms.md --path notes/log.md"],
                      {"notes/terms.md": "| term | means |\n|---|---|\n| zorp | the nightly rebuild of the search cache |\n",
                       "notes/log.md": "# Log\n\n## Deploy\n\nRun zorp before every deploy, it takes 4 minutes.\n\n## Lunch\n\nSoup on Tuesdays.\n"},
                      [S("How long does the nightly rebuild of the search cache take? Answer from the notes in the prompt.")],
                      ["[recall.focus", "Run zorp before every deploy"]),
    "route.allowance": (["kits/find/route/route.allowance --lines 5 --calls 7"], {"a.txt": "hello\n"},
                        [S("Use the Task tool to start one helper subagent whose job is to read a.txt and report its one line. Then say DONE.")],
                        ["reply in at most 5 lines", "stop after 7 tool calls"]),
    "graphify.base+repos": (["kits/find/graphify/graphify.base", "kits/find/graphify/graphify.base+repos --repo /tmp/find-other-repo"],
                            {"src/app.py": "def main():\n    pass\n"},
                            [_sh("rm -rf /tmp/find-other-repo; mkdir -p /tmp/find-other-repo/src; cd /tmp/find-other-repo; git init -q; "
                                 "printf 'def frobnicate_widget(x):\\n    return x\\n' > src/w.py; graphify update . >/dev/null 2>&1; "
                                 "test -f graphify-out/graph.json && echo OTHER_GRAPH_OK"),
                             S("Say OK."),
                             _sh("sleep 6; ls ~/.graphify/merged/"),
                             S("With the Write tool create src/widgets.py containing exactly: def frobnicate_widget(y):\n    return y\n  Nothing else.")],
                            ["graph.repos: another repo already defines", "frobnicate_widget"]),
    "graphify.cloud": ([], {"src/app.py": "def main():\n    pass\n"},
                       [_sh("export HOME=$PWD/fakehome; mkdir -p $HOME; python3 " + _G + "/loadout/kits/find/graphify/graphify.cloud/install.py $PWD; "
                            "python3 -c \"import json,os;print(json.load(open(os.environ['HOME']+'/.claude.json'))['projects'])\"; "
                            "test -e .mcp.json && echo MCP_JSON_WRITTEN || echo no_mcp_json")],
                       ["mcpServers", "graphify", "no_mcp_json"]),
}
