"""collapse_causes.py: what precedes a quick cache collapse (gap under 5 minutes, cache_read falls by more than half)? Classes by what happened between the two requests.
Also the recent size of the skill listing, and a list price for the re-writes at the model's cache-write rate. Reads only."""
import collections, glob, json, os, time

proj = os.path.expanduser('~/.claude/projects/C--Autotrade/')
cut = time.time() - 14 * 86400
WRITE = {'opus': 6.25, 'sonnet': 3.75, 'haiku': 1.25, 'fable': 12.5}
tok, n, usd = collections.Counter(), collections.Counter(), collections.Counter()
by_session = collections.Counter()
examples = {}
sizes = collections.defaultdict(list)
for f in glob.glob(proj + '*.jsonl'):
    if os.path.getmtime(f) < cut:
        continue
    last_total = last_t = last_model = None
    between = set()
    sid = os.path.basename(f)[:8]
    for line in open(f, encoding='utf-8', errors='replace'):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        t = d.get('type')
        if t == 'attachment':
            a = (d.get('attachment') or {}).get('type')
            if a in ('deferred_tools_delta', 'mcp_instructions_delta', 'agent_listing_delta', 'skill_listing', 'instructions', 'nested_memory', 'invoked_skills'):
                between.add(a)
            if a == 'skill_listing' and d.get('timestamp', '') >= '2026-10-31':
                sizes['skill_listing since 10-31'].append(len(json.dumps(d['attachment'])) // 4)
            continue
        if t == 'system' or t == 'summary' or d.get('isCompactSummary'):
            st = d.get('subtype') or t
            if st in ('compact_boundary', 'summary', 'local_command', 'microcompact_boundary') or d.get('isCompactSummary'):
                between.add(str(st))
        m = d.get('message')
        if not isinstance(m, dict):
            continue
        if t == 'user':
            c = m.get('content')
            if isinstance(c, str) and c.startswith('<command-name>'):
                between.add(c[14:40].split('<')[0])
            continue
        if t != 'assistant':
            continue
        u = m.get('usage') or {}
        cr, cw = u.get('cache_read_input_tokens', 0), u.get('cache_creation_input_tokens', 0)
        if not (cr or cw):
            continue
        model = str(m.get('model', ''))
        try:
            now = time.mktime(time.strptime(d['timestamp'][:19], '%Y-%m-%dT%H:%M:%S'))
        except (KeyError, TypeError, ValueError):
            now = None
        if last_total and now and last_t and now - last_t < 300 and cr < last_total / 2 and last_total > 20000:
            if model != last_model:
                k = 'model changed'
            elif between:
                k = '+'.join(sorted(between))[:60]
            else:
                k = 'nothing visible; read ' + ('0' if cr == 0 else 'small' if cr < 30000 else 'large')
            tok[k] += cw
            n[k] += 1
            rate = next((v for w, v in WRITE.items() if w in model), 6.25)
            usd[k] += cw * rate / 1e6
            by_session[sid] += cw
            examples.setdefault(k, (sid, d['timestamp'][:16], last_total, cr, cw))
        last_total, last_t, last_model = cr + cw, now, model
        between = set()
print('collapses', sum(n.values()), 'tokens', f'{sum(tok.values()):,}', 'list usd', round(sum(usd.values())))
for k, v in tok.most_common(16):
    print(f'{v:>11,} {n[k]:>4} ${usd[k]:>6.0f} {k} | e.g. {examples[k]}')
print('top sessions', [(s, f'{v:,}') for s, v in by_session.most_common(6)])
for k, v in sizes.items():
    v = sorted(v)
    print(k, 'fires', len(v), 'median', v[len(v) // 2], 'max', v[-1])
