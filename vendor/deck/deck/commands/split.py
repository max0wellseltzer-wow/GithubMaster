"""deck split: fan-out: a task's open steps become subtasks that run at once; the task waits for them, then merges (S4)

    deck split T5 [N]                     N subtasks (default: one per open step); T5 keeps one step, the merge
    deck split T5 [N] --go [--model M]    also hands each subtask to a warm pool worker now; the merge starts by
                                          itself when every part has answered (deck pool shows them)"""
from deck.base import args, core
from deck.sessions import live

USAGE = "TASK [N] [--go] [--model M] [--cwd DIR]"
JOB = "more"
TOOL = None
EXAMPLES = [(["T99"], "no task")]


def _text(task: dict, header: str) -> str:
    steps = "\n".join(f"- {x['text']}" for x in task["steps"] if not x["done"])
    paths = f"\nFILES: {', '.join(task['paths'])}" if task.get("paths") else ""
    return f"{header}\nTASK {task['id']}: {task['title']}{paths}\nSTEPS:\n{steps}"


def run(a: list, as_json: bool) -> int:
    go = args.boolean(a, "--go")
    model, cwd = args.flag(a, "--model", ""), args.flag(a, "--cwd", "")
    if not a:
        print("deck split " + USAGE)
        return 2
    try:
        said = core.change("task_split", tid=a[0], n=int(a[1]) if len(a) > 1 and a[1].isdigit() else 0)
    except (KeyError, ValueError) as e:
        print(f"split: {str(e).strip(chr(39))}")
        return 2
    print(said)
    if not go:
        print("each part can start now (deck ready); or run them at once: deck split ... --go next time, "
              "or deck pool run per part")
        return 0
    s = core.state()
    whole = next(t for t in s["tasks"] if t["id"] == said.split(" ", 1)[0])
    parts = [t for t in s["tasks"] if t["id"] in whole["split_into"]]
    wids = []
    for t in parts:
        got = live.call("pool_run", text=_text(t, "DECK SPLIT PART: do only these steps; end with what you changed."),
                        model=model, cwd=cwd, wait_ms=5000).get("text", "")
        print(f"{t['id']}: {got}")
        wid = got.split(" ", 1)[0]
        if wid.startswith("w"):
            wids.append(wid)
    if len(wids) != len(parts):
        print("split: not every part reached a worker; no merge queued (deck pool up N, then deck pool run)")
        return 1
    print(live.call("pool_join", after=wids, text=_text(whole, "DECK SPLIT MERGE: join the parts' results into one "
                                                               "consistent change; fix where they clash."),
                    model=model, cwd=cwd, wait_ms=5000).get("text", ""))
    return 0
