"""tank.py: a throwaway repo with one piece, or several, installed, and events told to it. The shared tank of this folder.

    with tank.filled([piece, ...]) as t:      None when a piece cannot be installed, or has no hooks
        t.put("src/a.py", "x = 1\\n")          a file as the session finds it
        t.tell(event)                          [(piece's script, "deny" | "ask" | "block" | "says" | "changes", text)]

Events carry only what is special about them; session, folder and transcript are filled in. No command is ever run.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "workshop" / "research" / "2026-12-23_strange-wave"))
from antibodies import install  # noqa: E402
from crime import EXTRA, row  # noqa: E402
from gage import BASE, FILES, pieces  # noqa: E402,F401
from supernova import matches  # noqa: E402


class Tank:
    def __init__(self, repo: Path, hooks: dict, env: dict):
        self.repo, self.hooks, self.env, self.log, self.count, self.session = repo, hooks, env, repo.parent / "t.jsonl", 0, "tank"

    def fresh(self, name: str) -> None:
        """A new session: nothing said yet, nothing refused yet."""
        self.session, self.count = name, 0
        self.log.write_text("", encoding="utf-8")

    def put(self, name: str, text: str) -> str:
        where = self.repo / name
        where.parent.mkdir(parents=True, exist_ok=True)
        where.write_text(text, encoding="utf-8", newline="")
        return str(where)

    def git(self, *args: str) -> str:
        return subprocess.run(["git", "-C", str(self.repo), *args], capture_output=True, text=True, env=self.env).stdout

    def tell(self, event: dict) -> list[tuple[str, str, str]]:
        if event["hook_event_name"] in ("UserPromptSubmit", "Stop", "PreToolUse", "PostToolUse", "PostToolUseFailure"):
            with self.log.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(row(event, self.count)) + "\n")
        event = {"session_id": self.session, "cwd": str(self.repo), "transcript_path": str(self.log), "tool_use_id": f"t{self.count}", **event}
        self.count += 1
        heard = []
        for group in self.hooks.get(event["hook_event_name"], []):
            if "tool_name" in event and not matches(group.get("matcher") or "", event["tool_name"]):
                continue
            for command in (h["command"] for h in group["hooks"] if h.get("command")):
                try:
                    done = subprocess.run(command.replace("${CLAUDE_PROJECT_DIR}", str(self.repo)), shell=True, cwd=self.repo, env=self.env,
                                          capture_output=True, timeout=30, input=json.dumps(event).encode("utf-8", "surrogatepass"))
                except subprocess.TimeoutExpired:
                    continue
                said = verdict(done.returncode, done.stdout.decode("utf-8", "replace").strip(), done.stderr.decode("utf-8", "replace").strip())
                if said:
                    script = re.findall(r"([\w.-]+)\.(?:py|sh|js|mjs)\b", command)
                    heard.append((script[-1] if script else command[:30], said[0], said[1].replace(str(self.repo), "REPO")))
        return heard


def verdict(code: int, out: str, err: str) -> tuple[str, str] | None:
    """What a hook's answer does to the call, and its words; None when it lets it pass in silence."""
    if code == 2:
        return "deny", err
    try:
        said = json.loads(out) if out else {}
    except ValueError:
        return "says", out
    if not isinstance(said, dict) or not said:
        return None
    special = said.get("hookSpecificOutput") or {}
    if special.get("permissionDecision") in ("deny", "ask"):
        return special["permissionDecision"], str(special.get("permissionDecisionReason") or "")
    if said.get("decision") == "block":
        return "block", str(said.get("reason") or "")
    words = str(special.get("additionalContext") or said.get("systemMessage") or "")
    if words:
        return "says", words
    other = {k: v for k, v in {**said, **special}.items() if k not in ("hookEventName", "hookSpecificOutput", "suppressOutput", "continue") and v}
    return ("changes", json.dumps(other)) if other else None


@contextmanager
def filled(homes: list[Path], files: dict | None = None):
    with tempfile.TemporaryDirectory(prefix="tank", ignore_cleanup_errors=True) as tmp:
        repo, home = Path(tmp) / "repo", Path(tmp) / "home"
        home.mkdir()
        env = {**os.environ, **BASE, "CLAUDE_PROJECT_DIR": str(repo), "HOME": str(home), "TMPDIR": str(home)}
        tank = Tank(repo, {}, env)
        for name, text in {**FILES, **EXTRA, **(files or {})}.items():
            tank.put(name, text)
        for args in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-q", "-m", "first"]):
            tank.git(*args)
        failed = [piece.name for piece in homes if install(piece, repo).returncode]
        settings = repo / ".claude" / "settings.json"
        tank.git("config", "--unset", "core.hooksPath")
        tank.git("add", "-A")
        tank.git("commit", "-q", "-m", "tools")
        tank.hooks = (json.loads(settings.read_text(encoding="utf-8")).get("hooks") or {}) if settings.is_file() else {}
        tank.failed = failed
        tank.fresh("tank")
        yield tank if tank.hooks and (len(homes) > 1 or not failed) else None
