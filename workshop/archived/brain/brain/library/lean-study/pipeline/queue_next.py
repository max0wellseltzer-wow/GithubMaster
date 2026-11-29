"""queue_next.py: one model job at a time. Waits for damp_test.py to end, then runs today's baseline, lean-worker and the trimmed tool list on the 10 real tasks (30 runs, Sonnet medium).
No lost tasks is the bar for lean-worker and for trim. bench.py keeps its own RAM gate, tree kill and skip-what-is-logged. Log: evidence/bench_queue.jsonl."""
import os, subprocess, sys, tempfile, time
import psutil

here = os.path.dirname(os.path.abspath(__file__))
while any('damp_test.py' in ' '.join(p.info['cmdline'] or []) for p in psutil.process_iter(['cmdline'])):
    time.sleep(30)
work = tempfile.mkdtemp(prefix='bench_queue_')
log = os.path.join(here, '..', 'evidence', 'bench_queue.jsonl')
r = subprocess.run([sys.executable, '-B', 'bench.py', work, log, '1', 'sonnet-medium', 'sonnet-medium+lean-worker', 'sonnet-medium+trim'], cwd=here, env={**os.environ, 'BENCH_SET': 'real'})
print('QUEUE-DONE', r.returncode)
