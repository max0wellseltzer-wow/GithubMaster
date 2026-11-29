"""board_mine.py: one week of main transcripts, for the token board's open lines: tool output, failed calls, written output,
replies, long sessions, fan-out, web search. Reads only. Tokens are characters / 4. usage: python -B board_mine.py [days]"""
import collections, glob, json, os, re, sys, time

days = int(sys.argv[1]) if len(sys.argv) > 1 else 7
proj = os.path.expanduser('~/.claude/projects/C--Autotrade/')
cut = time.time() - days * 86400


def cls(cmd):
    c = cmd.strip()
    c = re.sub(r'^(cd [^;&]+(&&|;)\s*)+', '', c)
    w = c.split()
    return ' '.join(w[:2]) if w and w[0] in ('git', 'python', 'gh', 'powershell.exe', 'claude') else (w[0] if w else '')


out_by_tool = collections.Counter()
out_by_cmd, n_by_cmd = collections.Counter(), collections.Counter()
big = []
fail = collections.Counter()
fail_ex = {}
arg_by_tool = collections.Counter()
write_new = write_over = 0
reply_chars, replies = 0, 0
spawns = collections.Counter()
web = collections.Counter()
peak = {}
sessions = 0
for f in glob.glob(proj + '*.jsonl'):
    if os.path.getmtime(f) < cut:
        continue
    sessions += 1
    sid = os.path.basename(f)[:8]
    uses = {}
    seen_paths = set()
    for line in open(f, encoding='utf-8', errors='replace'):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        m = d.get('message')
        if not isinstance(m, dict):
            continue
        c = m.get('content')
        if d.get('type') == 'assistant':
            u = m.get('usage') or {}
            ctx = sum(u.get(k, 0) for k in ('input_tokens', 'cache_read_input_tokens', 'cache_creation_input_tokens'))
            peak[sid] = max(peak.get(sid, 0), ctx)
        if not isinstance(c, list):
            continue
        for x in c:
            if not isinstance(x, dict):
                continue
            t = x.get('type')
            if t == 'text' and d.get('type') == 'assistant':
                reply_chars += len(x.get('text', ''))
                replies += 1
            elif t == 'tool_use':
                name, inp = x.get('name'), x.get('input') or {}
                uses[x.get('id')] = (name, inp)
                arg_by_tool[name] += len(json.dumps(inp))
                if name in ('Agent', 'Task'):
                    spawns[sid] += 1
                if name in ('WebSearch', 'WebFetch'):
                    web[name] += 1
                if name == 'Write':
                    p = inp.get('file_path')
                    if p in seen_paths:
                        write_over += len(inp.get('content', ''))
                    else:
                        write_new += len(inp.get('content', ''))
                    seen_paths.add(p)
            elif t == 'tool_result':
                name, inp = uses.get(x.get('tool_use_id'), ('?', {}))
                r = x.get('content')
                text = r if isinstance(r, str) else ' '.join(y.get('text', '') for y in r or [] if isinstance(y, dict))
                out_by_tool[name] += len(text)
                if name == 'Bash':
                    k = cls(str(inp.get('command', '')))
                    out_by_cmd[k] += len(text)
                    n_by_cmd[k] += 1
                    big.append((len(text), str(inp.get('command', ''))[:90].replace('\n', ' ')))
                if x.get('is_error'):
                    e = re.sub(r'[0-9a-f]{8,}|\d+', '#', text)[:70].replace('\n', ' ')
                    fail[(name, e)] += 1
                    fail_ex[(name, e)] = len(text)

tok = lambda n: f'{n // 4:>9,}'
print('sessions', sessions, 'days', days)
print('--- tool output by tool (tokens)')
for k, v in out_by_tool.most_common(10):
    print(tok(v), k)
print('--- Bash output by command start')
for k, v in out_by_cmd.most_common(14):
    print(tok(v), f'{n_by_cmd[k]:>6} calls', f'{v // 4 // max(n_by_cmd[k], 1):>6} each', k[:50])
print('--- biggest single Bash outputs')
for v, k in sorted(big, reverse=True)[:6]:
    print(tok(v), k)
print('--- failed calls, most frequent; total', sum(fail.values()))
for k, v in fail.most_common(22):
    print(f'{v:>5}', k[0], '|', k[1])
print('--- written arguments by tool (tokens)')
for k, v in arg_by_tool.most_common(8):
    print(tok(v), k)
print('Write to a new path', tok(write_new), 'Write again over the same path', tok(write_over))
print('--- replies', replies, 'text blocks, tokens', reply_chars // 4, 'each', reply_chars // 4 // max(replies, 1))
print('--- fan-out top', spawns.most_common(6), 'total', sum(spawns.values()))
print('--- web', dict(web))
pk = sorted(peak.values())
print('--- peak context: sessions', len(pk), 'median', pk[len(pk) // 2] if pk else 0, 'over 150k', sum(p > 150000 for p in pk), 'over 200k', sum(p > 200000 for p in pk))
