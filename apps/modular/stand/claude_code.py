"""What Claude Code itself does with a piece that is words or settings, not a script, so the toy can show it reacting.
Claude Code does these things on its own: nothing here is installed on a computer.

  claude_code.py skill NAME | agent NAME | text LABEL PATH | settings | plan | prompt | squeeze | server"""
import json, os, re, sys

STOP = set("the and for with this that from when use used your you are not into any what how why who a an it its of to in on is or be as by one them they have has was were will can".split())
root = os.environ.get("CLAUDE_PROJECT_DIR", ".")


def load(path):
    with open(os.path.join(root, path), encoding="utf-8") as f: return f.read()


def split(text):
    """(front matter as {key: words}, body)"""
    m = re.match(r"---\n(.*?)\n---\n?(.*)", text, re.S)
    if not m: return {}, text
    head = re.sub(r"\n[ \t]+", " ", m.group(1))
    return {k: v.strip(" \"'>|") for k, v in re.findall(r"(?m)^([\w-]+):[ ]*(.*)$", head)}, m.group(2).strip()


stems = lambda t: {w[:6] for w in re.findall(r"[a-z]{4,}", t.lower()) if w not in STOP}


def note(event, text): print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}))


def main(what, *a):
    ev = json.load(sys.stdin); e = ev.get("hook_event_name")
    if what == "skill":
        name = a[0]; head, body = split(load(f".claude/skills/{name}/SKILL.md")); about = head.get("description", "")
        if e == "SessionStart": return note(e, f"Skill on the list: {name}: {about}")
        asked = ev.get("prompt", "")
        if asked.strip().split(" ")[0] == "/" + name: return note(e, f"/{name} was called. Claude now reads and follows:\n\n{body}")
        both = stems(asked) & stems(name.replace("-", " ") + " " + about)
        if len(both) > 1: note(e, f"These words fit the skill {name} ({', '.join(sorted(both))}), so Claude may open it:\n\n{body}")
    elif what == "agent":
        name = a[0]; head, body = split(load(f".claude/agents/{name}.md"))
        if e == "SessionStart": return note(e, f"Helper on the list: {name}: {head.get('description', '')}")
        both = stems(ev.get("prompt", "") + " " + ev.get("agent_task", "")) & stems(head.get("description", "") + " " + name)
        if ev.get("agent_type") == name or both: note(e, f"The helper {name} fits this errand. It starts with:\n\n{body}")
    elif what == "text": note(e, f"{a[0]}:\n\n{split(load(a[1]))[1]}")
    elif what == "settings":
        s = json.loads(load(".claude/settings.json")); s = {k: v for k, v in s.items() if k not in ("hooks", "permissions")}
        note(e, "This session runs with these settings changed: " + "; ".join(f"{k} = {json.dumps(v)}" for k, v in s.items()))
    elif what == "server":
        s = json.loads(load(".mcp.json")).get("mcpServers", {})
        note(e, "Tools plugged in for this session: " + "; ".join(f"{k} ({v.get('command') or v.get('url')})" for k, v in s.items()))
    elif what == "plan":
        cmd = ev.get("tool_input", {}).get("command", "")
        looks = re.match(r"\s*(ls|cat|git (status|log|diff|show)|grep|find|head|tail|wc|pwd|printenv)\b", cmd)
        if ev.get("tool_name") != "Bash" or not looks: print("Plan mode: Claude is only reading and planning. Nothing is changed until you agree to the plan.", file=sys.stderr); sys.exit(2)
    elif what == "prompt": print(json.dumps({"systemMessage": f"Your own words, {len(ev.get('prompt', ''))} letters of them. This is where every job starts."}))
    elif what == "squeeze":
        rows = [json.loads(x) for x in open(ev["transcript_path"], encoding="utf-8") if x.strip()]
        said = [r["message"]["content"] for r in rows if r.get("type") == "user" and isinstance(r["message"]["content"], str)]
        if e == "PreCompact": print(json.dumps({"systemMessage": f"{len(rows)} lines of this session are about to become one short summary."}))
        elif ev.get("source") == "compact": note(e, "The session so far, squeezed: you asked " + "; then ".join(f"“{x[:80]}”" for x in said[-5:]) + ". The rest is gone from Claude’s memory unless a note kept it.")


if __name__ == "__main__": main(*sys.argv[1:])
