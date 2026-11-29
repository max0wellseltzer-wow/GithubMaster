"""handoff_live_test.py: live proof of the /handoff path (open-tasks items 10, 57). Opens one throwaway interactive Haiku tab whose only job
is to leave ~/.claude/handoff_ask, then checks three things: its session id changed (the mod cleared it), a different session id's
transcript holds the note's reply, and no other session id changed. Closes only the tab's own claude process afterward."""
import glob, json, os, subprocess, sys, tempfile, time, uuid
import psutil

HOME = os.path.expanduser('~')
SESS = os.path.join(HOME, '.claude', 'sessions')
PROJ = os.path.join(HOME, '.claude', 'projects', 'C--Autotrade')
MARK = 'NOTE-RECEIVED-' + uuid.uuid4().hex[:8]
sid = str(uuid.uuid4())
tmp = tempfile.mkdtemp(prefix='handoff_live_')
note = os.path.join(tmp, 'note.md').replace(os.sep, '/')
open(note, 'w', encoding='utf-8').write(f'Reply with exactly {MARK} and nothing else. Use no tools.\n')
ask = os.path.join(tmp, 'ask.sh').replace(os.sep, '/')
open(ask, 'w', encoding='utf-8', newline='\n').write(f"""printf '%s %s %s' "$(($(date +%s)*1000))" '{sid[:8]}' '{note}' > ~/.claude/handoff_ask\n""")


def sessions():
    out = {}
    for f in glob.glob(os.path.join(SESS, '*.json')):
        try:
            d = json.load(open(f, encoding='utf-8'))
            if psutil.pid_exists(d['pid']):
                out[d['pid']] = d['sessionId']
        except (ValueError, OSError, KeyError):
            pass
    return out


while psutil.virtual_memory().available // 2**20 < 450:
    time.sleep(20)
before = sessions()
prompt = f'Run this one Bash command and then reply with only the word ok: bash {ask}'
launcher = os.path.join(tmp, 'launch.cmd')
open(launcher, 'w', encoding='utf-8').write(f'@cd /d C:\\Autotrade\n@claude "{prompt}" --session-id {sid} --model haiku --allowedTools=Bash --debug-file {tmp}\\debug.log\n')
subprocess.Popen(['wt.exe', '-w', 'new', 'cmd', '/c', launcher])
pid = None
cleared = received = False
new_id = None
end = time.time() + 420
while time.time() < end and not received:
    time.sleep(5)
    now = sessions()
    if pid is None:
        pid = next((q.pid for q in psutil.process_iter(['name', 'cmdline']) if (q.info['name'] or '').lower() == 'claude.exe' and sid in ' '.join(q.info['cmdline'] or [])), None)
    if pid and now.get(pid) and now[pid] != sid:
        cleared, new_id = True, now[pid]
    if new_id:
        f = os.path.join(PROJ, new_id + '.jsonl')
        if os.path.exists(f) and sum(MARK in l and '"assistant"' in l for l in open(f, encoding='utf-8', errors='replace')):
            received = True
after = sessions()
others_same = all(after.get(p, s) == s for p, s in before.items())
print(json.dumps({'tab_pid': pid, 'session_changed': cleared, 'note_answered_in_new_session': received, 'other_sessions_untouched': others_same,
                  'ask_left': open(os.path.join(HOME, '.claude', 'handoff_ask'), encoding='utf-8', errors='replace').read()[:30] if os.path.exists(os.path.join(HOME, '.claude', 'handoff_ask')) else None}))
dbg = os.path.join(tmp, 'debug.log')
if os.path.exists(dbg):
    lines = [l[:170] for l in open(dbg, encoding='utf-8', errors='replace') if any(w in l.lower() for w in ('clear', 'plugin', 'submit', 'handoff', 'session.end', 'rejected', 'mod '))]
    print('debug lines', len(lines))
    print(''.join(lines[-24:]))
if pid and pid not in before:
    subprocess.run(['taskkill', '/PID', str(pid), '/T', '/F'], capture_output=True)
    print('closed test tab', pid)
print('LIVE-TEST-DONE')
sys.exit(0 if cleared and received and others_same else 1)
