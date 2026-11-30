"""board_mine2.py: three kill tests from transcripts, no model calls. 14 days of main transcripts; tokens are characters / 4 unless they come from usage.
1. Path hints: for each typed prompt, would the top 5 files by name-word match have held the first file the turn then opened? And how many Grep, Glob and search-Bash results came first?
2. Attachments: size by type (reminders and injected context).
3. Resume collapse (issue 78720): requests with a gap under 5 minutes whose cache_read fell by more than half, and the first request after a resume."""
import collections, glob, json, os, re, subprocess, time

R = 'C:/Autotrade'
proj = os.path.expanduser('~/.claude/projects/C--Autotrade/')
cut = time.time() - 14 * 86400
files = subprocess.run(['git', 'ls-files', '--recurse-submodules'], cwd=R, capture_output=True, text=True, encoding='utf-8', errors='replace').stdout.splitlines()
files = [f for f in files if not f.startswith(('brain/_archive', 'brain/library/texts', 'data/', 'receipts/', 'ideas/ingested'))]
split = lambda s: {w for w in re.split(r'[^a-z0-9]+', s.lower()) if len(w) > 2}
STOP = split('the and for you that this with not are was have can all but from what then they them will just use your our make sure please now run file files code test tests fix add new')
index = collections.defaultdict(list)
for f in files:
    for w in split(f) - STOP:
        index[w].append(f)
df = {w: len(v) for w, v in index.items()}
print('index files', len(files), 'words', len(index))


def hints(prompt, k=5):
    score = collections.Counter()
    for w in split(prompt) - STOP:
        n = df.get(w)
        if n and n < 200:
            for f in index[w]:
                score[f] += 1 / n
    return [f for f, _ in score.most_common(k)]


norm = lambda p: re.sub(r'^.*?autotrade/', '', str(p).replace('\\', '/').lower())
turns = hit = hit_named = 0
searches_before = []
searches_when_hit = []
att_size, att_n = collections.Counter(), collections.Counter()
coll_n = coll_tok = reqs = 0
resumes = resume_tok = 0
for f in glob.glob(proj + '*.jsonl'):
    if os.path.getmtime(f) < cut:
        continue
    prompt = None
    seen_search = 0
    last_read = last_t = None
    for line in open(f, encoding='utf-8', errors='replace'):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        t = d.get('type')
        if t == 'attachment':
            a = d.get('attachment') or {}
            att_size[a.get('type')] += len(json.dumps(a))
            att_n[a.get('type')] += 1
            continue
        m = d.get('message')
        if not isinstance(m, dict):
            continue
        c = m.get('content')
        if t == 'user' and isinstance(c, str) and not c.startswith('<') and len(c) > 15:
            prompt, seen_search = c, 0
        if t == 'assistant':
            u = m.get('usage') or {}
            cr, cw = u.get('cache_read_input_tokens', 0), u.get('cache_creation_input_tokens', 0)
            ts = d.get('timestamp')
            if cr or cw:
                reqs += 1
                try:
                    now = time.mktime(time.strptime(ts[:19], '%Y-%m-%dT%H:%M:%S'))
                except (TypeError, ValueError):
                    now = None
                if last_read and now and last_t and now - last_t < 300 and cr < last_read / 2 and last_read > 20000:
                    coll_n += 1
                    coll_tok += cw
                last_read, last_t = cr + cw, now
            if isinstance(c, list):
                for x in c:
                    if not isinstance(x, dict) or x.get('type') != 'tool_use':
                        continue
                    n, i = x.get('name'), x.get('input') or {}
                    if n in ('Grep', 'Glob') or (n in ('Bash', 'PowerShell') and re.match(r'\s*(cd [^;&]+[;&]+\s*)?(grep|find|ls|rg)\b', str(i.get('command', '')))):
                        seen_search += 1
                    if n in ('Read', 'Edit', 'Write') and prompt:
                        target = norm(i.get('file_path', ''))
                        if 'autotrade/' in str(i.get('file_path', '')).replace('\\', '/').lower():
                            turns += 1
                            named = target and os.path.basename(target) in prompt.lower()
                            h = [x.lower() for x in hints(prompt)]
                            good = target in h
                            hit += good
                            hit_named += bool(named)
                            searches_before.append(seen_search)
                            if good:
                                searches_when_hit.append(seen_search)
                        prompt = None
print('--- path hints: turns with a first file', turns, 'top-5 hit', hit, f'{hit / max(turns, 1):.1%}', 'file already named in the prompt', hit_named, f'{hit_named / max(turns, 1):.1%}')
print('searches before the first file: mean', round(sum(searches_before) / max(len(searches_before), 1), 2), 'zero searches', sum(s == 0 for s in searches_before), 'on hits, mean', round(sum(searches_when_hit) / max(len(searches_when_hit), 1), 2))
print('--- attachments, tokens')
for k, v in att_size.most_common(14):
    print(f'{v // 4:>9,} {att_n[k]:>6} fires {v // 4 // max(att_n[k], 1):>6} each  {k}')
print('--- collapse: requests', reqs, 'under-5-minute falls by half', coll_n, f'{coll_n / max(reqs, 1):.2%}', 'tokens re-written', f'{coll_tok:,}')
