"""Builds tiny git repos with each shape. Run: python -m pytest -q .claude/skills/chain-fork-guard/scripts/test_fork_check.py"""
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import fork_check as F


def g(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


def write(repo, rel, lines):
    p = repo / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(x + "\n" for x in lines), encoding="utf-8", newline="\n")


@pytest.fixture
def repo(tmp_path):
    g(tmp_path, "init", "-q", "-b", "main")
    g(tmp_path, "config", "user.email", "t@example.invalid")
    g(tmp_path, "config", "user.name", "t")
    write(tmp_path, "shared/packets.chain.jsonl", ['{"seq":1}', '{"seq":2}'])
    write(tmp_path, "DECISIONS.md", ["| D1 | a |"])
    write(tmp_path, "notes.md", ["free text"])
    g(tmp_path, "add", "-A")
    g(tmp_path, "commit", "-qm", "base")
    g(tmp_path, "branch", "side")
    return tmp_path


def commit(repo, branch, changes):
    g(repo, "checkout", "-q", branch)
    for rel, lines in changes.items():
        write(repo, rel, lines)
    g(repo, "add", "-A")
    g(repo, "commit", "-qm", f"on {branch}")
    g(repo, "checkout", "-q", "main")


def kinds(repo):
    return {f.path: f.kind for f in F.check(repo, "main", "side")[0]}


def test_both_sides_extend_a_chain_is_a_fork_and_archive_keeps_branch_entries(repo):
    commit(repo, "main", {"shared/packets.chain.jsonl": ['{"seq":1}', '{"seq":2}', '{"seq":3,"by":"main"}']})
    commit(repo, "side", {"shared/packets.chain.jsonl": ['{"seq":1}', '{"seq":2}', '{"seq":3,"by":"cloud"}',
                                                         '{"seq":4,"by":"cloud"}']})
    assert kinds(repo) == {"shared/packets.chain.jsonl": "CHAIN_FORK"}
    before = (repo / "shared/packets.chain.jsonl").read_bytes()
    assert F.main(["--repo", str(repo), "--target", "main", "--branch", "side", "--archive", "plans/forks"]) == 1
    out = repo / "plans/forks/packets.fork-side.jsonl"
    assert out.read_text(encoding="utf-8").splitlines() == ['{"seq":3,"by":"cloud"}', '{"seq":4,"by":"cloud"}']
    assert (repo / "shared/packets.chain.jsonl").read_bytes() == before      # the chain itself is never written


def test_one_sided_append_is_clean(repo):
    commit(repo, "side", {"shared/packets.chain.jsonl": ['{"seq":1}', '{"seq":2}', '{"seq":3}']})
    assert kinds(repo) == {"shared/packets.chain.jsonl": "ONE_SIDED"}
    assert F.main(["--repo", str(repo), "--target", "main", "--branch", "side"]) == 0


def test_rewrite_of_a_base_line_is_caught(repo):
    commit(repo, "side", {"DECISIONS.md": ["| D1 | a, edited |", "| D2 | b |"]})
    assert kinds(repo) == {"DECISIONS.md": "REWRITE"}


def test_text_record_on_both_sides_is_a_text_fork_not_a_failure(repo):
    commit(repo, "main", {"DECISIONS.md": ["| D1 | a |", "| D2 | main |"]})
    commit(repo, "side", {"DECISIONS.md": ["| D1 | a |", "| D2 | branch |"]})
    assert kinds(repo) == {"DECISIONS.md": "TEXT_FORK"}
    assert F.main(["--repo", str(repo), "--target", "main", "--branch", "side"]) == 0


def test_identical_entries_on_both_sides_and_ordinary_files_are_ignored(repo):
    same = ['{"seq":1}', '{"seq":2}', '{"seq":3}']
    commit(repo, "main", {"shared/packets.chain.jsonl": same, "notes.md": ["main"]})
    commit(repo, "side", {"shared/packets.chain.jsonl": same, "notes.md": ["side"]})
    assert kinds(repo) == {}


def test_archive_name_is_never_a_chain():
    name = F.archive_name("shared/packets.chain.jsonl", "origin/claude/intelligent-gates-l4kpv5")
    assert name == "packets.fork-origin_claude_intelligent-gates-l4kpv5.jsonl" and not name.endswith(".chain.jsonl")


def test_bad_ref_is_exit_2(repo):
    assert F.main(["--repo", str(repo), "--target", "main", "--branch", "nope"]) == 2


def test_live_mode_sees_uncommitted_local_appends(repo):
    # the 2026-10-13 shape: the branch's entries are committed, the live checkout's are only on disk
    commit(repo, "side", {"shared/packets.chain.jsonl": ['{"seq":1}', '{"seq":2}', '{"seq":3,"by":"cloud"}']})
    write(repo, "shared/packets.chain.jsonl", ['{"seq":1}', '{"seq":2}', '{"seq":3,"by":"local"}'])
    assert kinds(repo) == {"shared/packets.chain.jsonl": "ONE_SIDED"}          # commits alone: no fork visible
    found = {f.path: f.kind for f in F.check(repo, "main", "side", live=repo)[0]}
    assert found == {"shared/packets.chain.jsonl": "CHAIN_FORK"}


def test_rows_inserted_mid_file_in_a_text_record_are_appends_not_rewrites():
    # 2026-10-14: main placed D79-D88 in number order inside DECISIONS.md; every base line kept, in order
    base = ["| D78 | a |", "| D91 | b |"]
    target = ["| D78 | a |", "| D79 | new |", "| D91 | b |"]
    assert F.classify("DECISIONS.md", base, target, base).kind == "ONE_SIDED"
    assert F.classify("DECISIONS.md", base, ["| D91 | b |", "| D78 | a |"], base).kind == "REWRITE"   # reordered


def test_a_chain_may_still_only_grow_at_its_end():
    base = ['{"seq":1}', '{"seq":2}']
    assert F.classify("x.chain.jsonl", base, ['{"seq":1}', '{"seq":9}', '{"seq":2}'], base).kind == "REWRITE"
