"""momentum.py on a small fake transcript: prompts verbatim and redacted, command bodies collapsed, re-deliveries shown once,
finished background jobs dropped, commitments found. Run: python -m pytest test_momentum.py -q"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import momentum as M  # noqa: E402

KEY = "PK" + "Q7" * 9


def rec(role, content, ts="2026-10-12T04:00:00Z"):
    return json.dumps({"timestamp": ts, "message": {"role": role, "content": content}})


def transcript(tmp_path):
    lines = [
        rec("user", f"use key {KEY} and build the diff"),
        rec("assistant", [{"type": "text", "text": "Built it. Next I'll land it after the check."},
                          {"type": "tool_use", "id": "toolu_A", "name": "Bash",
                           "input": {"command": "check.bat", "run_in_background": True, "description": "full check"}},
                          {"type": "tool_use", "id": "toolu_B", "name": "Bash",
                           "input": {"command": "long.bat", "run_in_background": True, "description": "long job"}},
                          {"type": "tool_use", "id": "toolu_C", "name": "Edit", "input": {"file_path": "C:/x/a.py"}}]),
        rec("user", [{"type": "tool_result", "tool_use_id": "toolu_A", "content": "Command running in background with ID: bAAA1."}]),
        rec("user", [{"type": "tool_result", "tool_use_id": "toolu_B", "content": "Command running in background with ID: bBBB2."}]),
        json.dumps({"type": "queue", "content": "<task-notification>\n<task-id>bAAA1</task-id>\n<status>completed</status>"}),
        rec("user", "<command-name>/skill-creator</command-name><command-args>make momentum</command-args>\nBase directory...\n"
                    "long skill body\nARGUMENTS: make momentum\nand also this"),
        rec("user", "<command-name>/skill-creator</command-name><command-args>make momentum</command-args>\nBase directory...\n"
                    "long skill body\nARGUMENTS: make momentum\nand also this"),
        rec("user", "<system-reminder>noise</system-reminder>"),
        rec("assistant", [{"type": "text", "text": "Diff is in. Still open: the index page counts."}]),
    ]
    p = tmp_path / "t.jsonl"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def test_packet_holds_the_trail_and_nothing_secret(tmp_path):
    p = transcript(tmp_path)
    data = M.read(p)
    assert [t for _, t in data["prompts"]] == [f"use key {KEY} and build the diff",
                                                "/skill-creator make momentum\n\nand also this"]
    assert data["open_jobs"] == {"bBBB2": "long job"} and data["touched"] == ["C:/x/a.py"]
    out = tmp_path / "M.md"
    assert M.main(["snapshot", "--transcript", str(p), "--out", str(out), "--prompts", "5"]) == 0
    text = out.read_text(encoding="utf-8")
    assert KEY not in text and "<redacted>" in text and "long skill body" not in text
    assert "- [ ] Built it. Next I'll land it after the check." in text and "bBBB2: long job" in text and "bAAA1" not in text
    assert "- [ ] Diff is in. Still open: the index page counts." in text           # the newest message counts too
    assert text.index("Diff is in.", text.index("## Where I stood")) < text.index("## Commitments")


def test_a_short_value_assigned_to_a_key_name_is_redacted():
    short = "".join(["xy", "zw"] * 6)                       # 24 harmless characters, below the long-string rule
    name = "API_" + "SEC" + "RET"
    assert M.redact(f"set {name}={short} now") == f"set {name}=<redacted> now"


def test_the_ledger_gets_one_pointer_line_appended_and_never_twice(tmp_path):
    p = transcript(tmp_path)
    ledger = tmp_path / "SESSION_LEDGER.md"
    ledger.write_text("# Ledger\n## RESUME HERE\n- old line", encoding="utf-8")             # no final newline
    out = tmp_path / "M.md"
    assert M.main(["snapshot", "--transcript", str(p), "--out", str(out), "--ledger", str(ledger)]) == 0
    assert M.main(["snapshot", "--transcript", str(p), "--out", str(out), "--ledger", str(ledger)]) == 0
    lines = ledger.read_text(encoding="utf-8").splitlines()
    assert lines[:3] == ["# Ledger", "## RESUME HERE", "- old line"] and len(lines) == 4
    assert lines[3].startswith("- momentum packet ") and str(out.resolve()) in lines[3]
    assert M.link_ledger(tmp_path / "none.md", out) is False


def test_a_thread_file_leads_the_packet_and_a_missing_transcript_fails(tmp_path):
    p = transcript(tmp_path)
    thread = tmp_path / "THREAD.md"
    thread.write_text("chasing: why the stream hangs", encoding="utf-8")
    out = tmp_path / "M.md"
    M.main(["snapshot", "--transcript", str(p), "--out", str(out), "--thread", str(thread)])
    text = out.read_text(encoding="utf-8")
    assert text.index("chasing: why the stream hangs") < text.index("## Last")
    assert M.main(["snapshot", "--transcript", str(tmp_path / "none.jsonl")]) == 1
