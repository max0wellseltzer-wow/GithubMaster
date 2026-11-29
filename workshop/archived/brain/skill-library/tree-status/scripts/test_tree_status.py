"""tree_status on real temporary repos: a root with one submodule, then unpushed work, a peer push, a moved pointer.
Run: python -m pytest test_tree_status.py -q -p no:cacheprovider"""
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import tree_status as T  # noqa: E402

ID = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "protocol.file.allow=always"]


def g(cwd, *args):
    subprocess.run(["git", *ID, *args], cwd=cwd, check=True, capture_output=True)


def commit(repo, name, text):
    (repo / name).write_text(text, encoding="utf-8")
    g(repo, "add", name)
    g(repo, "commit", "-q", "-m", name)


@pytest.fixture
def world(tmp_path):
    sub_origin, root_origin = tmp_path / "sub.git", tmp_path / "root.git"
    for o in (sub_origin, root_origin):
        g(tmp_path, "init", "-q", "--bare", "-b", "main", str(o))
    seed = tmp_path / "seed"
    g(tmp_path, "clone", "-q", str(sub_origin), str(seed))
    commit(seed, "a.py", "a = 1\n")
    g(seed, "push", "-q", "origin", "main")
    root = tmp_path / "root"
    g(tmp_path, "clone", "-q", str(root_origin), str(root))
    commit(root, "README.md", "root\n")
    g(root, "submodule", "add", "-q", str(sub_origin), "sub")
    g(root, "commit", "-q", "-m", "add sub")
    g(root, "push", "-q", "origin", "main")
    g(root / "sub", "checkout", "-q", "main")
    return root, seed


def test_a_clean_tree_needs_nothing(world):
    root, _ = world
    rows = T.collect(root)
    assert [(r.name, r.ahead, r.behind, r.changed, r.pointer) for r in rows] == [
        ("root", 0, 0, 0, "-"), ("sub", 0, 0, 0, "ok")]
    assert T.attention(rows) == []
    assert "Nothing to push, pull or commit." in T.render(rows)


def test_unpushed_work_a_peer_push_and_a_moved_pointer_are_all_named(world):
    root, seed = world
    commit(root / "sub", "b.py", "b = 1\n")                      # my unpushed submodule commit moves the pointer
    commit(seed, "c.py", "c = 1\n")
    g(seed, "push", "-q", "origin", "main")                       # a peer pushed to the submodule
    commit(root, "plan.md", "unpushed root work\n")               # root: 1 ahead, 0 behind (not symmetric)
    (root / "notes.txt").write_text("x", encoding="utf-8")        # an untracked file in the root
    rows = {r.name: r for r in T.collect(root, fetch=True)}
    assert (rows["sub"].ahead, rows["sub"].behind, rows["sub"].pointer) == (1, 1, "moved")
    assert (rows["root"].ahead, rows["root"].behind) == (1, 0)
    assert rows["root"].changed == 2                              # notes.txt and the moved submodule
    todo = T.attention(list(rows.values()))
    assert "sub: 1 commit(s) not pushed" in todo and any(t.startswith("sub: 1 upstream") for t in todo)
    assert any("root pointer differs" in t for t in todo)


def test_without_fetch_a_peer_push_is_not_seen_yet(world):
    root, seed = world
    commit(seed, "c.py", "c = 1\n")
    g(seed, "push", "-q", "origin", "main")
    assert {r.name: r.behind for r in T.collect(root)}["sub"] == 0


def test_a_branch_without_upstream_and_the_command(world, capsys):
    root, _ = world
    g(root, "checkout", "-q", "-b", "local-only")
    rows = T.collect(root)
    assert rows[0].ahead is None and "root: branch local-only has no upstream" in T.attention(rows)
    assert T.main([str(root)]) == 0 and "| root | local-only | ? | ? |" in capsys.readouterr().out
    assert T.main([]) == 2
