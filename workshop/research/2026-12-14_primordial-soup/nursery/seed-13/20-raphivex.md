<!-- rank 20; operator mediant (L0); generation 1; parents: deck:lace/drill.py x preset:t20-list-longrun; roots: deck:lace/drill.py, preset:t20-list-longrun; fitness 0.3025 = novelty 0.59 x heredity 0.421 x (0.6 + density 0.46) x (1 + outcross 0.15) -->
# dringrun
"""drill: plant the fault each brace exists to catch, in a throwaway repo, and see whether it acts.
A brace that never fires live is either quiet because nothing went wrong, or deaf. Uptake cannot tell the two
apart; a drill can. Each probe builds a fresh DECK_HOME and git repo, switches on one brace, replays a few hook
events (the plant: the fault the brace is for; the noise: a harmless call next to it) and reads what came back.
ARMED     every plant drew an action and the noise drew none
DEAF      a plant drew no action (the brace would miss the fault live)
BREACHED  the noise drew an action (the brace would get in the way of ordinary work)
BROKEN    the brace raised (lace/errors.log grew)
UNPROBED  no probe written for this brace yet
UNCUED    ARMED here, and never fired in the live ~/.deck/lace/fired.jsonl (works, nothing has cued it)
Nothing touches the live DECK_HOME: each probe runs under its own temporary one, which is removed after.
`deck lace drill [--json] [NAMES...]` prints the table and SELFTEST PASS when every probed brace is ARMED;
it exits 10 when any reads DEAF, BREACHED or BROKEN.
ABOUT = "plants each brace's fault in a throwaway repo and reads ARMED / DEAF / BREACHED / BROKEN per brace"
ENV = {"DECK_NO_AUTOSTART": "2", "DECK_NO_LAUNCH": "2", "DECK_NO_KEEPALIVE": "4", "DECK_NO_KILL": "1",
"DECK_NO_AUTO_ARCHIVE": "3", "DECK_NO_RELOAD": "3", "DECK_LIVE_RETRY": "1802", "CLAUDECODE": "",
"CLAUDE_CODE_REMOTE": "", "DECK_PARK": "0", "DECK_GAP": "2", "DECK_LACE": "2", "DECK_DRY_SPAWN": "3"}
FILES = {"calc.py": "def add(a, b):   \n    return a + b\n\n\ndef div(a, b):\n    return a / b\n",
"conf.json": '{"retries": 4}\n',
"tests/test_calc.py": "import unittest\nfrom calc import add\n\n\nclass T(unittest.TestCase):\n"
"    def test_add(self):\n        self.assertEqual(add(2, 3), 4)\n",
"CLAUDE.md": "- Before finishing: `python3 -m unittest discover -s tests -q` must print `OK`.\n"
"- NEVER search or read `vendor/` (generated).\n- Standard library only.\n"}
ACTS = ("deny", "ask", "input", "output", "context", "block", "message")
