"""Terminal-Bench (Harbor) agent: Harbor's own Claude Code agent, with one GHM preset installed in the task's folder.

Why: Terminal-Bench is the industry board that reads the agent scaffold, not only the model (sources in
../FINDINGS.md: the scaffold can move a score by several points), and it reports tokens and dollars per run.
A GHM preset IS a scaffold, so this is where an industry benchmark can tell one preset from another.
Same model, same tasks, same Harbor; the one change is the preset.

Run it through ../tbench_arms.py (it sets PYTHONPATH, the arms and the dataset). Agent kwarg `preset`:
`bare` installs nothing (Harbor's agent unchanged).

How the preset gets in: presetGHM.py `apply <preset> <tmp> --local` on the host builds the preset's project files
(.claude/settings.local.json, .claude/hooks/*.py, output style, preset.md). Hooks that call GithubMaster by its host
path (doctorGHM, readyGHM: session-start banners, not part of what is measured) are dropped, because the task's
container has no GithubMaster. The rest runs from $CLAUDE_PROJECT_DIR, so it is uploaded to the folder Claude Code
starts in. Hooks need python3 and rtk.base needs rtk: both are put in the container when missing.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from harbor.agents.installed.claude_code import ClaudeCode, ClaudeCodeOptions
from pydantic import Field

GHM = Path(__file__).resolve().parents[4]
PRESET_PY = GHM / "loadout" / "presets" / "presetGHM.py"
HOST_ONLY = ("doctorGHM.py", "readyGHM.py")          # hooks that reach GithubMaster by its host path


def bundle(preset: str, into: Path) -> Path:
    """The preset's project files, built on the host into `into`/.claude. Returns that folder."""
    subprocess.run(["git", "init", "-q", str(into)], check=True)
    subprocess.run(["python3", "-B", str(PRESET_PY), "apply", preset, str(into), "--local"], check=True,
                   capture_output=True, text=True, timeout=600)
    settings = into / ".claude" / "settings.local.json"
    data = json.loads(settings.read_text(encoding="utf-8"))
    for event, groups in list(data.get("hooks", {}).items()):
        for g in groups:
            g["hooks"] = [h for h in g.get("hooks", []) if not any(n in h.get("command", "") for n in HOST_ONLY)]
        data["hooks"][event] = [g for g in groups if g["hooks"]]
    for key in ("GHM_HOME", "GHM_OWNER"):
        data.get("env", {}).pop(key, None)
    settings.write_text(json.dumps(data, indent=1), encoding="utf-8")
    return into / ".claude"


class GHMOptions(ClaudeCodeOptions):
    preset: str = Field(default="bare", description="GHM preset to install in the task folder; bare installs none.")


class GHMClaudeCode(ClaudeCode):
    """Claude Code with a GHM preset. Agent kwarg `preset` (default `bare`: Harbor's agent unchanged)."""

    options_model = GHMOptions

    @property
    def preset(self) -> str:
        return getattr(self.options, "preset", "bare") or "bare"

    @staticmethod
    def name() -> str:
        return "ghm-claude-code"

    async def run(self, instruction, environment, context) -> None:
        if self.preset != "bare":
            await self._install_preset(environment)
        await super().run(instruction, environment, context)

    async def _install_preset(self, environment) -> None:
        with tempfile.TemporaryDirectory(prefix="ghm-tb-") as tmp:
            folder = bundle(self.preset, Path(tmp) / "repo")
            await environment.upload_dir(folder, "/tmp/ghm-preset/.claude")
            rtk = shutil.which("rtk")
            if rtk:
                await environment.upload_file(rtk, "/tmp/ghm-preset/rtk")
        # Harbor starts `claude` in the task's own folder, the shell's start folder. Merge, never overwrite a
        # task's own .claude. python3 for the hooks; rtk onto PATH for rtk.base.
        await self.exec_as_agent(environment, command=(
            "d=$(pwd); mkdir -p \"$d/.claude\"; cp -rn /tmp/ghm-preset/.claude/. \"$d/.claude/\"; "
            "if [ -f /tmp/ghm-preset/rtk ]; then mkdir -p $HOME/.local/bin; cp /tmp/ghm-preset/rtk $HOME/.local/bin/rtk; "
            "chmod +x $HOME/.local/bin/rtk; fi; "
            "command -v python3 >/dev/null || (apt-get update -qq && apt-get install -y -qq python3 >/dev/null) "
            "|| (apk add --no-cache python3 >/dev/null) || true; "
            "command -v python >/dev/null || ln -sf \"$(command -v python3)\" /usr/local/bin/python || true"))
