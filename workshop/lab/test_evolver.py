"""The evolver's money path, end to end, with a stand-in `claude`: the real Agent SDK and the real benchGHM.exam_ask,
no session, no tokens.

    python -B workshop/lab/test_evolver.py
"""
import asyncio
import functools
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "bench")]
import benchGHM  # noqa: E402
import evolverGHM  # noqa: E402
import seriesGHM  # noqa: E402

FAKE = r'''#!{python}
import json, os, sys
with open({log!r}, "a") as f:
    f.write(json.dumps({{"argv": sys.argv[1:], "env": dict(os.environ)}}) + "\n")
if "-v" in sys.argv or "--version" in sys.argv:
    print("9.9.9 (Claude Code)")
    sys.exit()
mode = os.environ.get("FAKE_MODE", "")
result = {{"type": "result", "subtype": "success", "is_error": False, "duration_ms": 1, "duration_api_ms": 1,
          "num_turns": 1, "session_id": "s-1", "total_cost_usd": 0.4, "usage": {{}},
          "result": '{{"kind": "delete", "piece": "x"}}'}}
def say(row):
    print(json.dumps(row), flush=True)
if "-p" in sys.argv:
    if mode == "dies":
        say({{"type": "system", "subtype": "init"}})
        sys.exit(1)
    if mode != "silent":
        say(result)
    sys.exit()
for line in sys.stdin:
    row = json.loads(line)
    if row.get("type") == "control_request":
        say({{"type": "control_response", "response": {{"subtype": "success", "request_id": row["request_id"],
                                                      "response": {{}}}}}})
    elif row.get("type") == "user":
        if mode == "dies":
            sys.exit(1)
        say(result)
'''


@unittest.skipIf(os.name == "nt", "the stand-in is a script with a #! line")
class Money(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.log, self.book, self.claude = self.dir / "log.jsonl", self.dir / "book.jsonl", self.dir / "bin" / "claude"
        self.claude.parent.mkdir()
        self.claude.write_text(FAKE.format(python=sys.executable, log=str(self.log)), encoding="utf-8")
        self.claude.chmod(0o755)

    def environ(self, **more):
        return mock.patch.dict(os.environ, {"PATH": f"{self.claude.parent}{os.pathsep}{os.environ['PATH']}",
                                            "CLAUDE_CONFIG_DIR": str(self.dir / "config"), **more})

    def calls(self):
        rows = [json.loads(line) for line in self.log.read_text().splitlines()] if self.log.is_file() else []
        return [r for r in rows if "-v" not in r["argv"] and "--version" not in r["argv"]]

    def exam(self, cap, **more):
        with self.environ(GHM_PURSE=str(self.book), GHM_PURSE_CAP=str(cap), **more):
            return benchGHM.exam_ask(self.dir, "q", "haiku")

    def spent(self):
        return seriesGHM.Purse(self.book, 20).total()

    def test_an_exam_session_is_held_to_its_share_and_settled(self):
        self.exam(10)
        call = self.calls()[0]
        self.assertEqual(call["argv"][call["argv"].index("--max-budget-usd") + 1], "5.0")
        self.assertFalse([k for k in call["env"] if k.startswith("GHM_PURSE")])
        self.assertEqual(self.spent(), 0.4)

    def test_no_exam_session_starts_past_the_cap(self):
        seriesGHM.Purse(self.book, 10).write({"id": "old", "usd": 8.0})
        with self.assertRaises(SystemExit) as stop:
            self.exam(10)
        self.assertEqual((stop.exception.code, self.calls()), (3, []))

    def test_a_session_that_dies_stays_charged_and_one_that_never_began_does_not(self):
        self.exam(20, FAKE_MODE="silent")
        self.assertEqual(self.spent(), 0)
        self.exam(20, FAKE_MODE="dies")
        self.assertEqual(self.spent(), 5.0)

    def test_an_ordinary_bench_run_has_no_budget_and_no_book(self):
        with self.environ():
            benchGHM.exam_ask(self.dir, "q", "haiku")
        self.assertNotIn("--max-budget-usd", self.calls()[0]["argv"])
        self.assertFalse(self.book.exists())

    def propose(self, **more):
        import claude_agent_sdk
        options = functools.partial(claude_agent_sdk.ClaudeAgentOptions, cli_path=str(self.claude))
        with self.environ(ANTHROPIC_AUTH_TOKEN="other", CLAUDE_CODE_USE_BEDROCK="1", CONSOLE_API_KEY="sk-test",
                          CLAUDE_CODE_REMOTE="", **more), \
                mock.patch.object(claude_agent_sdk, "ClaudeAgentOptions", options):
            env, why = seriesGHM.paid_env(os.environ)
            self.assertEqual(why, "")
            return asyncio.run(evolverGHM.ask_agent("p", env, "haiku", 1.5))

    @unittest.skipUnless(importlib.util.find_spec("claude_agent_sdk"), "claude-agent-sdk is not installed")
    def test_the_proposer_bills_only_the_key(self):
        text, cost = self.propose()
        self.assertEqual((evolverGHM.parse_proposal(text)["piece"], cost), ("x", 0.4))
        call = self.calls()[-1]
        self.assertEqual(call["env"]["ANTHROPIC_API_KEY"], "sk-test")
        self.assertFalse(set(call["env"]) & (set(seriesGHM.NOT_THE_KEY) - {"ANTHROPIC_BASE_URL"}))
        self.assertIn("--max-budget-usd=1.5", " ".join(call["argv"]).replace("--max-budget-usd 1.5", "--max-budget-usd=1.5"))

    @unittest.skipUnless(importlib.util.find_spec("claude_agent_sdk"), "claude-agent-sdk is not installed")
    def test_a_proposer_that_dies_has_no_price(self):
        text, cost = self.propose(FAKE_MODE="dies")
        self.assertIsNone(cost)
        self.assertIn("proposer failed", text)


if __name__ == "__main__":
    unittest.main()
