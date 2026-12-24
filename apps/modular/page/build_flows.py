"""Everything in GHM that can stack on a workflow, as one file for the toy: flows.json."""
import json, re, subprocess, collections, pathlib
G=pathlib.Path('/home/claude/githubmaster');FB=G/'loadout/skills/flow/flow-blocks'
rd=lambda p:p.read_text(encoding='utf-8')
rows=json.load(open('/home/claude/modular/pieces.json'))
files=[f for f in subprocess.check_output(['git','ls-files'],cwd=G,text=True).splitlines() if 'archived' not in f]
by={}
for f in files:
  if f.endswith('SKILL.md'):
    by.setdefault(f.split('/')[-2],f);m=re.search(r'^name:\s*(\S+)',rd(G/f)[:3000],re.M);m and by.setdefault(m.group(1),f)
P=[]  # id, group, name, what it does, where it fits, the line it adds to a step, its limit
def add(*a):P.append(list(a)+['']*(7-len(a)))
clean=lambda t:re.sub(r'\s+',' ',re.sub(r'[*`]','',t)).strip()
for n,k,j,d,st,nick,*_ in rows:
  if k in('skill','companion','persona','maestro','clinic'):
    f=by.get(n);add(n,k,nick or n,d,'FTH',f'Follow the skill at {{{{GHM}}}}/{f} for this step.' if f else f'Use the `{n}` skill for this step.','' if f else 'Lives in the brain skill library, so it has to be reachable')
for f in sorted((G/'workshop/build/recipes').glob('*.md')):
  if f.stem!='README':
    m=re.search(r'\*\*Use it:\*\*\s*(.+?)(?:\n\n|\Z)',rd(f),re.S);add(f.stem,'recipe',f.stem.replace('-',' '),'Use it when '+clean(m.group(1))[:170] if m else '','FT',f'Follow {{{{GHM}}}}/workshop/build/recipes/{f.name} for this step.')
for f in sorted((G/'.claude/workflows').glob('*.js')):
  m=re.search(r"description:\s*(['\"`])(.+?)\1",rd(f));add(f.stem,'swarm',f.stem.replace('-',' '),clean(m.group(2))[:190] if m else '','F',f'Run the `{f.stem}` workflow with this goal: {{goal}}. Wait for it and note what it found.','Starts many helpers at once, so it can’t ride on another step')
HD={'apex-reader':'Reads and searches, changes nothing.','apex-worker':'Makes one bounded edit and checks it.','ghm-steward':'Looks after GHM’s presets.','lean-reader':'Reads with a small, cheap start.','lean-worker':'Edits with a small, cheap start.'}
for f in sorted((G/'.claude/agents').glob('*.md')):
  m=re.search(r'^description:\s*(.+)$',rd(f),re.M);add(f.stem,'helper',f.stem.replace('-',' '),HD[f.stem],'T',f'Hand this step to one `{f.stem}` helper with a short brief, and check what comes back.','Does one step’s work. It can’t hold a flow')
con=rd(G/'CONTRACT.md')
C=[('ghm doctor','Checks that every module in the folder is present and running.',0),('ghm fix --plan','Lists each fault and what would repair it.',0),('ghm fix','Repairs the faults it can and names the rest.',1),('ghm clinic','Every GHM clinician looks the folder over.',0),
 ('ghm usage','What the sessions here spent.',0),('ghm pulse','Where the last session spent more than usual.',0),('ghm context','What every module adds to the session.',0),('ghm context rent','What the session holds, by source and cost.',0),('ghm latest','Is this the newest GHM, and which preset is on.',0),
 ('ghm ready','Are the programs it needs there.',0),('ghm rhythm','When in the day the work is cheapest.',0),('ghm fortune','One lesson from GHM’s own notes.',0),('ghm chain list','Your saved buttons.',0),('ghm fleet census <owner/repo>','Sorts every open pull request.',0),('ghm surface <ws> check','Reruns every pinned command and compares the answers.',1),('ghm apply <ws> <stack>','Puts a rack of modules in the folder.',1)]
for c,d,w in C:
  assert '`'+c.split(' <')[0].split(' --')[0] in con,c
  add(re.sub(r'[^a-z0-9]+','-',c.lower()).strip('-'),'command',c,d,'F',f'Run `{c}` here and note what it says.','Changes files' if w else '')
for l in rd(G/'loadout/practices/README.md').splitlines():
  c=[x.strip() for x in re.split(r'(?<!\\)\|',l)]
  if len(c)>4 and re.search(r'202\d-',c[3]):
    q=clean(c[2]);add('practice-'+re.sub(r'[^a-z0-9]+','-',c[1].lower()).strip('-')[:30],'practice',c[1],q,'TH','Hold to this, in the owner’s own words: '+q.strip('"').replace('{','(').replace('}',')'),'Words only. Nothing enforces it')
T=[('ask-first','Ask me first','Claude says what it is about to do and waits for your yes.','Before you start this step, say in one line what you are about to do and wait for the owner’s yes.'),
 ('show-proof','Show the proof','The step ends with the command that proves it.','End this step with the command that proves it worked and the last line it printed.'),
 ('own-copy','In its own copy','Works in a separate copy of the project, so nothing collides.','Do this step in its own git worktree, and remove the worktree when its work is merged or dropped.'),
 ('small-model','Cheap helper','One helper on a smaller model does the legwork.','Hand the legwork of this step to one helper on the Haiku model with a short brief, and check what comes back.'),
 ('two-tries','Two tries','Stops after two tries instead of circling.','If this step fails twice, stop and note what blocked it. Do not try a third time.'),
 ('time-box','Half an hour','Stops at 30 minutes and says where it got to.','Check the clock first. Stop this step after 30 minutes and note where it got to.'),
 ('plan-only','Plan first','Writes the plan before touching anything.','Write the plan for this step in at most five lines before you change anything.'),
 ('plain-words','Plain words','The note is written for someone who wasn’t there.','Write the note of this step in plain words, for someone who was not there.'),
 ('save-point','Save point','Commits before the step, so it can be undone.','Commit what is there before you start this step, so it can be undone.')]
for i,n,d,l in T:add(i,'snap',n,d,'T',l)
add('connector','connector','A connector','The tools of another app, such as mail, calendar or a database.','TH','','You turn it on in Claude first')
R=[('goal','The goal','What done looks like. Every step reads it.','R'),('steps','Step limit','The run stops after this many steps.','R'),('usd','Money limit','An unattended run stops at this many dollars.','R'),('model','Which model','Used when the flow runs unattended.','R'),('allow','Allowed commands','What an unattended run may do without asking.','RH')]
for i,n,d,f in R:add(i,'run',n,d,f,'','Counts for the whole run, not for one step' if i!='allow' else '')
H=[('project-notes','Project notes','CLAUDE.md, read at the start of every session.'),('memory-notes','Memory','What Claude kept from earlier sessions.'),('output-style','Output style','How Claude writes for a whole session.'),('permissions','Allow, ask, never','The rules every command meets.')]
for i,n,d in H:add(i,'claude',n,d,'H','','Holds for a whole session, so it can’t be set for one step')
S=[('by-hand','You say go','You start it in a session.',''),('slash','A slash command','You start it by name.','You make the command file'),('clock','A clock','It starts at a set time.','flow.py has no clock. A scheduled task in Claude has to start it'),('github','Something on GitHub','A label, a comment or a finished check starts it.','GHM’s factory module does this. It has to be set up on the repo'),('handoff','The last session','It picks up the note the last session left.','Works best with the pickup flow in front')]
for i,n,d,l in S:add(i,'start',n,d,'G','',l)
AB={'ghm-lean':'Savers and the orbit checks.','ghm-guard':'Guards, limits and the way back.','ghm-find':'No reread or search paid twice.','ghm-guide':'Goal, time box, picked up where you left.'}
for n,d in AB.items():
  c=sum(1 for l in rd(G/f'loadout/plugins/{n}/pieces.txt').splitlines() if l.strip() and not l.startswith('#'));add(n,'plugin',n,f'{d} {c} modules in one box.','H','','Works under every step once it is on. It can’t sit on just one')
NO=[('compact','Squeezing a long session','Only you or Claude Code can start it. A flow can’t.'),('effort','Thinking effort','GHM’s flow runner has no place for it yet.'),('second-run','A second flow at the same time','A folder keeps track of one run. The next one would take its place.'),('two-defaults','Two presets together','A preset is a whole way of working. Where two differ, one has to win.'),('setup','GHM’s setup commands','init, setup, update and uninstall change your computer. They stay in your hands.'),('status-line','The status line','It shows things and changes nothing, so it doesn’t affect a flow.')]
out={'py':rd(FB/'flow.py'),'blocks':{p.stem:rd(p) for p in sorted((FB/'blocks').glob('*.md'))},'flows':{p.stem:rd(p) for p in sorted((FB/'flows').glob('*.flow'))},'parts':P,'no':NO}
json.dump(out,open('/home/claude/modular/flows.json','w'),ensure_ascii=False,indent=0)
print(collections.Counter(p[1] for p in P),len(json.dumps(out)))
