"""collapse_detail.py: quick cache collapses counted once per API request (one response is logged once per content block, which inflated the first count).
A collapse: same model, gap under 5 minutes, cache_read under half of the previous request's full input. Reports by day, gap, what came between, list price. Reads only."""
import collections, glob, json, os, time

proj = os.path.expanduser('~/.claude/projects/C--Autotrade/')
cut = time.time() - 14 * 86400
WRITE = {'opus': 6.25, 'sonnet': 3.75, 'haiku': 1.25, 'fable': 12.5}
day, cls, usd, gap_b = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
n = collections.Counter()
samples = []
reqs = 0
total_write = 0
for f in glob.glob(proj + '*.jsonl'):
    if os.path.getmtime(f) < cut:
        continue
    sid = os.path.basename(f)[:8]
    last_total = last_t = last_model = last_id = None
    between = []
    for line in open(f, encoding='utf-8', errors='replace'):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get('isSidechain'):
            continue
        t = d.get('type')
        if t != 'assistant':
            if t == 'attachment':
                between.append((d.get('attachment') or {}).get('type'))
            elif t == 'system':
                between.append(d.get('subtype'))
            elif t in ('last-prompt', 'mode', 'permission-mode'):
                between.append(t)
            elif d.get('isCompactSummary'):
                between.append('compact_summary')
            continue
        m = d.get('message') or {}
        mid = m.get('id') or d.get('requestId')
        if mid and mid == last_id:
            continue
        u = m.get('usage') or {}
        cr, cw = u.get('cache_read_input_tokens', 0), u.get('cache_creation_input_tokens', 0)
        if not (cr or cw):
            continue
        reqs += 1
        total_write += cw
        try:
            now = time.mktime(time.strptime(d['timestamp'][:19], '%Y-%m-%dT%H:%M:%S'))
        except (KeyError, TypeError, ValueError):
            continue
        model = str(m.get('model'))
        if last_total and last_t and now - last_t < 300 and cr < last_total / 2 and last_total > 20000:
            b = set(x for x in between if x)
            if model != last_model:
                k = 'model changed'
            elif b & {'compact_boundary', 'compact_summary'}:
                k = 'compaction'
            elif b & {'deferred_tools_delta', 'mcp_instructions_delta', 'agent_listing_delta'}:
                k = 'tool list changed'
            elif {'last-prompt', 'mode', 'permission-mode'} & b:
                k = 'resume or restart'
            else:
                k = 'nothing visible'
            rate = next((v for w, v in WRITE.items() if w in model), 6.25)
            cls[k] += cw
            n[k] += 1
            usd[k] += cw * rate / 1e6
            if k == 'nothing visible':
                day[d['timestamp'][:10]] += cw
                g = now - last_t
                gap_b['<10s' if g < 10 else '<60s' if g < 60 else '<300s'] += 1
                samples.append((sid, d['timestamp'][5:16], round(g), last_total, cr, cw, sorted(b)[:3]))
        last_total, last_t, last_model, last_id = cr + cw, now, model, mid
        between = []
print('requests', reqs, 'all cache writes', f'{total_write:,}')
for k, v in cls.most_common():
    print(f'{v:>11,} tokens {n[k]:>4} events ${usd[k]:>6.1f}  {k}')
print('nothing-visible gaps', dict(gap_b))
print('nothing-visible by day', [(k[5:], f'{v:,}') for k, v in sorted(day.items())])
print('samples, newest last (session, time, gap, prev total, read, write, between)')
for s in sorted(samples, key=lambda x: x[1])[-10:]:
    print(' ', s)
