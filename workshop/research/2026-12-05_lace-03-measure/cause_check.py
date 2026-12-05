"""The watch.ci cause check behind README.md: for the newest cancelled and failed Actions runs of a repo, what the
hook's old rule said (the first annotation of the first failed job, whatever its level) against what reason() says now.
    python3 -B cause_check.py [owner/repo] [N]     (default max0wellseltzer-wow/GithubMaster, 6 of each)
Needs `gh`. Reads only."""
import json, subprocess, sys
from pathlib import Path

G = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(G / "loadout/kits/watch/watch/watch.ci"))
import watch_ci  # noqa: E402

slug = sys.argv[1] if len(sys.argv) > 1 else "max0wellseltzer-wow/GithubMaster"
n = int(sys.argv[2]) if len(sys.argv) > 2 else 6
owner, repo = slug.split("/")


def api(path):
    return json.loads(subprocess.run(["gh", "api", path], capture_output=True, text=True).stdout or "{}")


shas = [r["head_sha"] for status in ("cancelled", "failure")
        for r in api(f"repos/{slug}/actions/runs?status={status}&per_page={n}").get("workflow_runs", [])]
for sha in dict.fromkeys(shas):
    runs = api(f"repos/{slug}/commits/{sha}/check-runs?per_page=100").get("check_runs", [])
    failed = [r for r in runs if r.get("conclusion") in ("failure", "timed_out")]
    old = ""
    if failed:
        notes = api(f"repos/{slug}/check-runs/{failed[0]['id']}/annotations")
        notes = notes if isinstance(notes, list) else []
        old = f"{notes[0].get('annotation_level')}: {notes[0].get('message', '')[:60]}" if notes else "(no annotation)"
    print(f"{sha[:10]} failed={len(failed)} OLD {old or '(silent)'}\n           NEW {watch_ci.reason(owner, repo, sha)[:140] or '(silent)'}")
