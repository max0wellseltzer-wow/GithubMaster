"""fanout_live_test.py: does the mod's agent.spawn rewrite really run general-purpose as lean-worker? One Haiku run from C:/Autotrade/brain/library/lean-study.
Passes when the helper reads a named file and reports its first line, and the receipt's subagent shows no general-purpose start. Reads only."""
import json, os, subprocess, time
import psutil

while psutil.virtual_memory().available // 2**20 < 450:
    time.sleep(20)
prompt = ('Spawn one subagent with subagent_type general-purpose. Its job: read the file brain/CLAUDE.md and return its first line. '
          'Then reply with that line and the subagent_type you asked for.')
t0 = time.time()
p = subprocess.run(['claude', '-p', prompt, '--model', 'haiku', '--output-format', 'stream-json', '--verbose', '--no-session-persistence', '--max-budget-usd', '0.5', '--allowedTools', 'Agent,Read'],
                   cwd='C:/Autotrade', capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=420)
asked, tasks, final = [], [], {}
for line in p.stdout.splitlines():
    try:
        x = json.loads(line)
    except ValueError:
        continue
    if x.get('type') == 'assistant':
        asked += [c['input'].get('subagent_type') for c in x['message'].get('content', []) if c.get('type') == 'tool_use' and c.get('name') in ('Agent', 'Task')]
    if x.get('type') == 'system' and x.get('subtype', '').startswith('task'):
        tasks.append({k: x.get(k) for k in ('subtype', 'task_type', 'description', 'agent_type', 'subagent_type') if x.get(k)})
    if x.get('type') == 'result':
        final = x
print(json.dumps({'asked': asked, 'task_events': tasks[:4], 'result': str(final.get('result'))[:220], 'models': list((final.get('modelUsage') or {}).keys()),
                  'usage': {k: v for k, v in (final.get('modelUsage') or {}).items()}, 'usd': final.get('total_cost_usd'), 'sec': round(time.time() - t0)})[:1500])
print('Map first line expected:', open('C:/Autotrade/brain/CLAUDE.md', encoding='utf-8').readline()[:60])
