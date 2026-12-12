"""start_receipt.py: billed start tokens of one trivial Sonnet reply from C:/Autotrade, today's settings against start-up switches. Each arm 2 runs, interleaved. Waits for RAM."""
import json, subprocess, time
import psutil

ARMS = {'today': [], 'no bundled skills': ['--settings', '{"disableBundledSkills":true}'], 'no synced plugins': ['--settings', '{"syncClaudeAiPlugins":false}']}
res = {k: [] for k in ARMS}
for trial in range(2):
    for arm, extra in ARMS.items():
        while psutil.virtual_memory().available // 2**20 < 450:
            time.sleep(15)
        p = subprocess.run(['claude', '-p', 'Reply with only the word ok.', '--model', 'sonnet', '--effort', 'low', '--output-format', 'json', '--no-session-persistence', '--max-budget-usd', '0.2'] + extra,
                           cwd='C:/Autotrade', capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=240)
        try:
            r = json.loads(p.stdout)
            u = r.get('usage') or {}
            res[arm].append(u.get('input_tokens', 0) + u.get('cache_read_input_tokens', 0) + u.get('cache_creation_input_tokens', 0))
        except ValueError:
            res[arm].append(None)
print(json.dumps(res))
