"""oneshot: a burst is one model call with no tools. The shell packs the files in, Claude answers with whole files
as fenced blocks headed by their names, the shell writes them and runs the check; on failure one repair call.

    python oneshot.py REPO "CHECK COMMAND" "TASK" FILE [FILE...]     (FILEs are packed into the prompt)
"""
import json
import re
import subprocess
import sys
from pathlib import Path

SYSTEM = ("You write code with no tools. Reply ONLY with whole files, each as a fenced block whose opening line is "
          "```python path/to/file.py (or the right language and path). No prose.")
BLOCK = re.compile(r"```[\w+-]*[ \t]+(\S+)\n(.*?)```", re.S)


def call(prompt: str, model: str = "haiku") -> dict:
    c = ["claude", "-p", prompt, "--model", model, "--output-format", "json", "--setting-sources", "",
         "--strict-mcp-config", "--disable-slash-commands", "--system-prompt", SYSTEM, "--tools", "",
         "--max-turns", "1"]
    p = subprocess.run(c, capture_output=True, text=True, stdin=subprocess.DEVNULL, cwd="/tmp",
                       env={**__import__("os").environ, "CLAUDE_CODE_DISABLE_THINKING": "1",
                            "DISABLE_PROMPT_CACHING": "1"})
    d = json.loads(p.stdout)
    u = d.get("usage", {})
    sys.stderr.write(f"  call ${d.get('total_cost_usd',0):.4f} in {u.get('input_tokens')} cw {u.get('cache_creation_input_tokens')} cr {u.get('cache_read_input_tokens')} out {u.get('output_tokens')}\n")
    return d


def write(repo: Path, text: str) -> list:
    done = []
    for path, body in BLOCK.findall(text):
        f = (repo / path).resolve()
        if repo.resolve() in f.parents:
            f.write_text(body, encoding="utf-8")
            done.append(path)
    return done


def pack(repo: Path, files) -> str:
    return "\n\n".join(f"=== {f} ===\n{(repo / f).read_text(encoding='utf-8')}" for f in files)


def main(repo, check, task, files) -> int:
    repo, usd, calls = Path(repo), 0.0, 0
    d = call(f"{task}\n\n{pack(repo, files)}")
    usd, calls = usd + d.get("total_cost_usd", 0), calls + 1
    wrote = write(repo, d.get("result", ""))
    for _ in range(2):
        c = subprocess.run(check, shell=True, cwd=repo, capture_output=True, text=True)
        if c.returncode == 0:
            break
        d = call(f"The check `{check}` failed:\n{(c.stdout + c.stderr)[-2000:]}\n\nFix it. Current files:\n\n"
                 f"{pack(repo, files + wrote)}")
        usd, calls = usd + d.get("total_cost_usd", 0), calls + 1
        wrote = sorted(set(wrote) | set(write(repo, d.get("result", ""))))
    ok = subprocess.run(check, shell=True, cwd=repo, capture_output=True).returncode == 0
    sys.stderr.write(f"[oneshot ${usd:.4f}, {calls} calls, wrote {wrote}, check {'passes' if ok else 'fails'}]\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]))
