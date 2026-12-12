"""cap_test.py: does CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS=1 lose work, or does it queue? (open-tasks item 29) One Haiku run asks for 3 agents in one message."""
import json, os, subprocess, tempfile, time
import psutil

while psutil.virtual_memory().available // 2**20 < 450:
    time.sleep(20)
d = tempfile.mkdtemp(prefix='cap_test_')
prompt = ('In ONE message, spawn 3 Explore subagents in parallel. Each must only reply with its own letter: A, B, C. '
          'Then reply with the three letters they returned, in order, and any error you saw.')
t0 = time.time()
p = subprocess.run(['claude', '-p', prompt, '--model', 'haiku', '--output-format', 'stream-json', '--verbose', '--no-session-persistence', '--max-budget-usd', '0.5', '--allowedTools', 'Agent'],
                   cwd=d, env={**os.environ, 'CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS': '1'}, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=420)
spawned, errors, final = 0, [], {}
for line in p.stdout.splitlines():
    try:
        x = json.loads(line)
    except ValueError:
        continue
    if x.get('type') == 'assistant':
        spawned += sum(c.get('type') == 'tool_use' and c.get('name') in ('Agent', 'Task') for c in x['message'].get('content', []))
    if x.get('type') == 'user':
        for c in x['message'].get('content', []) if isinstance(x['message'].get('content'), list) else []:
            if isinstance(c, dict) and c.get('is_error'):
                errors.append(str(c.get('content'))[:160])
    if x.get('type') == 'result':
        final = x
print(json.dumps({'spawned': spawned, 'errors': errors, 'result': str(final.get('result'))[:200], 'usd': final.get('total_cost_usd'), 'sec': round(time.time() - t0)}))
