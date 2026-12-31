"""Once: from the three runs' logs, only the calls that wrote the files the old save step left out, and the bench rows a call printed."""
import ast
import json
import re
import sys
from pathlib import Path

LOST = {"wake": r"switches\.txt|wake-task|wake-case", "skill-tuner": r"references/|when\.md", "bench-buyer":
        r"rows-sonnet-5-6|helper-exam|hidden_test_long_job|long-job-exam"}
KEYS = re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|AKIA[0-9A-Z]{16}|BEGIN [A-Z ]*PRIVATE KEY")
for name, words in LOST.items():
    calls, rows, seen, kinds = [], set(), 0, {}
    for log in sorted((Path(sys.argv[1]) / name / "runs").glob("*.jsonl")):
        for line in log.read_text(encoding="utf-8").splitlines():
            rec = json.loads(line)
            text = json.dumps(rec)
            kinds[rec.get("type")] = kinds.get(rec.get("type"), 0) + 1
            for m in re.finditer(r'\{[^{}]*cost_list_usd[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', text):
                rows.add(m[0])
            data = rec.get("data") if isinstance(rec.get("data"), dict) else {}
            for block in data.get("content") or [] if isinstance(data.get("content"), list) else []:
                block = str(block)
                if not block.startswith("ToolUseBlock("):
                    continue
                seen += 1
                try:
                    node = ast.parse(block, mode="eval").body
                    got = {k.arg: ast.literal_eval(k.value) for k in node.keywords}
                except (SyntaxError, ValueError) as err:
                    got = {"name": "?", "input": {"error": str(err)}}
                if got.get("name") in ("Write", "Edit", "Bash", "?") and re.search(words, json.dumps(got["input"])):
                    calls.append({"tool": got["name"], "input": got["input"]})
    Path(f"workshop/agents/reports/{name}-lost.json").write_text(KEYS.sub("[key left out]", json.dumps({"calls": calls, "rows": sorted(rows)}, indent=1)) + "\n",
                                                                encoding="utf-8")
    print(name, "tool calls", seen, "kept", len(calls), "rows printed", len(rows), kinds)
