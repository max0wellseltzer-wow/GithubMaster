/* The workshop's knowledge: every kind of part that can go into Claude's context (and round it), what each one asks for,
   the exact files it becomes, when Claude holds it, and what is wrong with it. No page code here: node runs it in the checks.
   The formats come from code.claude.com/docs, read on 2026-12-31. */
'use strict';
const SHOPK=(()=>{
const GROUPS=[['always','Claude always holds it','#2f8cff'],['need','Comes up when needed','#19a974'],['self','Happens by itself','#e0402f'],['hands','Tools for Claude','#d9900a'],['many','Work with many steps','#9a5fe0'],['rules','Settings and limits','#5b6b80'],['screen','What you see','#d3568f'],['packs','Packs that hold parts','#8a5a2b'],['else','Outside Claude Code','#16899b']];
const EVENTS={
 SessionStart:['A session starts',0,'src','startup, resume, clear, compact or fork',0,1],Setup:['Claude Code is set up',0,'src','init or maintenance',0,0],InstructionsLoaded:['An instruction file loads',0,'src','session_start, path_glob_match...',0,0],
 UserPromptSubmit:['You send a message',1,'','',1,1],UserPromptExpansion:['A /command opens up',1,'src','the command’s name',1,1],PreSkillShellCommand:['A skill runs a shell line',3,'tool','Bash or PowerShell',1,0],
 PreToolUse:['Before Claude uses a tool',4,'tool','Bash, Edit|Write, mcp__.*',1,1],PermissionRequest:['Claude asks permission',4,'tool','Bash, Edit|Write',0,0],PermissionDenied:['Auto mode said no',4,'tool','Bash',0,0],
 PostToolUse:['After Claude used a tool',4,'tool','Bash, Edit|Write',0,1],PostToolUseFailure:['A tool failed',4,'tool','Bash',0,1],PostToolBatch:['A batch of tools finished',4,'','',1,1],
 SubagentStart:['A helper starts',5,'src','the helper’s name',0,1],SubagentStop:['A helper finishes',5,'src','the helper’s name',1,0],TeammateIdle:['A teammate goes idle',5,'','',1,0],TaskCreated:['A task is made',5,'','',1,0],TaskCompleted:['A task is ticked off',5,'','',1,0],
 PreCompact:['Before the memory is squeezed',6,'src','manual or auto',1,0],PostCompact:['After the memory was squeezed',6,'src','manual or auto',0,0],
 Stop:['Claude says it is done',7,'','',1,0],StopFailure:['A turn ends in an error',7,'src','rate_limit, server_error...',0,0],Interrupt:['Someone interrupts',7,'src','user, session or system',0,0],SessionEnd:['The session ends',7,'src','clear, logout, other...',0,0],
 Notification:['Claude Code notifies you',7,'src','permission_prompt, idle_prompt...',0,0],MessageDisplay:['A reply is being shown',7,'','',0,0],ConfigChange:['A settings file changes',4,'src','project_settings...',1,0],CwdChanged:['The folder changes',4,'','',0,0],DirectoryAdded:['A folder is added',4,'src','slash_command',0,0],FileChanged:['A watched file changes',4,'src','.envrc|.env',0,0],
 WorktreeCreate:['A worktree is made',5,'','',1,0],WorktreeRemove:['A worktree goes',5,'','',1,0],PreModelSwitch:['Before the model changes',4,'src','.*opus.*',1,0],PostModelSwitch:['After the model changed',4,'src','.*opus.*',0,1],Elicitation:['A server asks you something',4,'src','the server’s name',1,0],ElicitationResult:['You answered a server',4,'src','the server’s name',1,0]};
const MOMENTS=[['Session starts','Before you type anything'],['You ask','Your message goes in'],['Opens a file','Claude reads a file of yours'],['Uses a skill','A skill or command is called'],['Uses a tool','Claude runs something'],['Sends a helper','A second Claude, with its own memory'],['Memory is squeezed','A long chat is summed up'],['Says it’s done','The turn ends']];
const WHERE=[['project','This project (shared)'],['user','All my projects']],WHERE3=[['project','This project (shared)'],['local','This project (only me)'],['user','All my projects']];
const MODELS=[['','Same as the session'],['haiku','Haiku'],['sonnet','Sonnet'],['opus','Opus'],['fable','Fable'],['inherit','Inherit']],EFFORT=[['','Leave it'],['low','Low'],['medium','Medium'],['high','High'],['xhigh','Extra high'],['max','Max']];
const F=(k,l,t='text',o={})=>({k,l,t,...o});
const PYHOOK=`import json, sys

event = json.load(sys.stdin)
command = event.get("tool_input", {}).get("command", "")

if "push" in command and "--force" in command:
    print("Blocked: no force pushes here. Push to a new branch instead.", file=sys.stderr)
    sys.exit(2)  # 2 blocks it, and Claude reads the line above

sys.exit(0)  # 0 lets it through
`;
const RUNS=[['python','Python (python)'],['python3','Python (python3, for Mac and Linux)'],['node','Node'],['bash','Bash']],EXT={python:'py',python3:'py',node:'js',bash:'sh'};
const SETKEYS=[['model','text','Which model sessions start on','opus'],['effortLevel','text','How hard Claude thinks: low, medium, high, xhigh','high'],['language','text','The language Claude answers in','english'],['outputStyle','text','Which output style is on','Concise'],['alwaysThinkingEnabled','bool','Think before every answer',true],['autoMemoryEnabled','bool','Claude keeps its own notes between sessions',true],['permissions.defaultMode','text','default, acceptEdits, plan, auto or dontAsk','plan'],['cleanupPeriodDays','num','Days old chats are kept',30],['skillListingMaxDescChars','num','Longest skill description Claude is shown',1536],['skillListingBudgetFraction','num','Share of memory for the list of skills',.01],['attribution','json','What commits and pull requests say about Claude',{commit:'',pr:''}],['disableAllHooks','bool','Turn every hook off',true],['spinnerVerbs','json','Words shown while Claude works',{mode:'append',verbs:['Tinkering']}],['companyAnnouncements','json','Lines shown when a session starts',['Welcome to the workshop']],['sandbox','json','Keep commands inside a fence',{enabled:true}],['enabledPlugins','json','Which plugins are on',{}],['respectGitignore','bool','Skip ignored files when suggesting names',true]];
const KINDS={
 claudemd:{g:'always',n:'Instructions',f:'CLAUDE.md',one:'What Claude should know about this project, every time.',nm:'Project instructions',fs:[F('where','Who it is for','pick',{o:[['project','This project (shared)'],['local','This project (only me)'],['user','All my projects'],['folder','One folder inside the project'],['agents','Any AI tool (AGENTS.md)']]}),F('dir','Which folder','text',{if:x=>x.where==='folder',ph:'src/api'}),F('body','What it says','area',{ph:'Use pnpm, not npm.\nRun the tests before you commit.'})]},
 rule:{g:'always',n:'Rule',f:'.claude/rules',one:'One topic of instructions. Can wait for the files it is about.',nm:'testing',slug:1,fs:[F('where','Who it is for','pick',{o:WHERE}),F('paths','Only for these files (one per line, empty means always)','list',{ph:'src/**/*.ts'}),F('body','What it says','area')]},
 style:{g:'always',n:'Voice',f:'output style',one:'How Claude talks and works in every reply.',nm:'Plain words',fs:[F('where','Who it is for','pick',{o:WHERE}),F('desc','In one line'),F('on','Turn it on','bool'),F('keep','Keep Claude Code’s own coding instructions','bool'),F('body','How Claude should speak and work','area')]},
 memory:{g:'always',n:'Memory',f:'MEMORY.md',one:'A fact Claude carries between sessions. The index loads, the note waits.',nm:'who-i-am',slug:1,fs:[F('line','The line Claude always sees'),F('body','The whole note, read when it matters','area')]},
 sysprompt:{g:'always',n:'System prompt',f:'launch flag',one:'Text added to the system prompt when you launch Claude Code.',nm:'extra',slug:1,fs:[F('body','Text to add','area')]},
 skill:{g:'need',n:'Skill',f:'SKILL.md',one:'Know-how Claude picks up when the job calls for it, or you call by name.',nm:'release-notes',slug:1,kids:['hook'],fs:[F('where','Who it is for','pick',{o:WHERE}),F('desc','When should Claude use it?','area',{small:1,ph:'Writes release notes from merged pull requests. Use when asked for a changelog or release notes.'}),F('body','What Claude should do','area'),F('hint','What you can type after the name','text',{ph:'[version]'}),F('who','Who can start it','pick',{o:[['','You and Claude'],['me','Only you, with /name'],['claude','Only Claude']]}),F('tools','Tools it may use without asking','text',{ph:'Read Grep Bash(git log *)',adv:1}),F('paths','Only for these files','list',{adv:1}),F('fork','Run it in a helper with its own memory','bool',{adv:1}),F('agent','Which helper','text',{adv:1,if:x=>x.fork,ph:'Explore'}),F('model','Model','pick',{o:MODELS,adv:1}),F('effort','Effort','pick',{o:EFFORT,adv:1}),F('files','Extra files beside it','files',{adv:1})]},
 command:{g:'need',n:'Command',f:'.claude/commands',one:'A saved prompt you start with a slash. The one-file kind of skill.',nm:'standup',slug:1,fs:[F('where','Who it is for','pick',{o:WHERE}),F('desc','In one line'),F('hint','What you can type after the name','text',{ph:'[topic]'}),F('body','The prompt. $ARGUMENTS is what you typed after it','area')]},
 agent:{g:'need',n:'Helper',f:'subagent',one:'A second Claude with its own memory, tools and job. Drop skills, hooks or connections inside it.',nm:'reviewer',slug:1,kids:['skill','hook','mcp'],fs:[F('where','Who it is for','pick',{o:WHERE}),F('desc','When should Claude send it?','area',{small:1}),F('body','Its instructions','area'),F('tools','Tools it may use (empty means all)','text',{ph:'Read, Grep, Glob'}),F('model','Model','pick',{o:MODELS}),F('effort','Effort','pick',{o:EFFORT,adv:1}),F('ban','Tools it may never use','text',{adv:1}),F('mode','Permission mode','pick',{adv:1,o:[['','Leave it'],['default','Ask'],['acceptEdits','Edits go through'],['plan','Plan only'],['auto','Auto'],['dontAsk','Never ask, refuse']]}),F('turns','Most turns','num',{adv:1}),F('memory','Remembers between runs','pick',{adv:1,o:[['','No'],['project','In this project'],['local','In this project, only me'],['user','Everywhere']]}),F('omit','Start without CLAUDE.md','bool',{adv:1}),F('tree','Work on its own copy of the code','bool',{adv:1}),F('color','Colour','pick',{adv:1,o:[['','None'],...'red blue green yellow purple orange pink cyan'.split(' ').map(x=>[x,x[0].toUpperCase()+x.slice(1)])]})]},
 loop:{g:'need',n:'Loop prompt',f:'loop.md',one:'What a bare /loop does each time round.',nm:'loop',fs:[F('where','Who it is for','pick',{o:WHERE}),F('body','Each time round','area')]},
 hook:{g:'self',n:'Hook',f:'settings.json hooks',one:'Your own code at a set moment. It runs whether Claude agrees or not.',nm:'no-force-push',slug:1,fs:[F('event','When does it run?','pick',{o:Object.entries(EVENTS).map(([k,v])=>[k,`${v[0]} (${k})`])}),F('match','Only for','text',{ph:'Bash',if:x=>EVENTS[x.event]?.[2]}),F('how','What happens','pick',{o:[['command','Run a script'],['prompt','Ask a small Claude to judge'],['agent','Send a helper to check'],['http','Call a web address'],['mcp_tool','Call a connected tool']]}),F('run','The script is','pick',{o:RUNS,if:x=>x.how==='command'}),F('script','The script. The event arrives as JSON','code',{if:x=>x.how==='command'}),F('prompt','What it should judge. $ARGUMENTS is the event','area',{if:x=>x.how==='prompt'||x.how==='agent'}),F('url','Address','text',{if:x=>x.how==='http'}),F('server','Connection','text',{if:x=>x.how==='mcp_tool'}),F('tool','Tool','text',{if:x=>x.how==='mcp_tool'}),F('input','What to send it, as JSON','json',{if:x=>x.how==='mcp_tool'}),F('where','Who it is for','pick',{o:WHERE3}),F('iff','Only when the call looks like','text',{adv:1,ph:'Bash(git push *)'}),F('fail','If the script itself breaks','pick',{adv:1,o:[['','Let it through'],['block','Block']]}),F('secs','Give up after this many seconds','num',{adv:1}),F('bg','Run in the background','bool',{adv:1,if:x=>x.how==='command'}),F('status','Words shown while it runs','text',{adv:1})]},
 implement:{g:'hands',n:'Implement',f:'a tool you make',one:'A new tool in Claude’s hands. You write the function, the workshop makes the server.',nm:'word_count',tool:1,fs:[F('desc','What it does and when to use it','area',{small:1}),F('params','What Claude hands it','params'),F('body','Python: args holds what Claude sent. Return the answer','code')]},
 mcp:{g:'hands',n:'Connection',f:'MCP server',one:'Plugs Claude into a service or a program that already exists.',nm:'docs',slug:1,fs:[F('type','How it connects','pick',{o:[['http','A web address'],['stdio','A program on this computer'],['sse','A web address (older kind)']]}),F('url','Address','text',{if:x=>x.type!=='stdio',ph:'https://example.com/mcp'}),F('headers','Headers','pairs',{if:x=>x.type!=='stdio',ph:'Authorization=Bearer ${API_KEY}'}),F('cmd','Program','text',{if:x=>x.type==='stdio',ph:'npx'}),F('args','What to pass it (one per line)','list',{if:x=>x.type==='stdio'}),F('env','Environment','pairs',{if:x=>x.type==='stdio',ph:'API_KEY=${API_KEY}'})]},
 lsp:{g:'hands',n:'Code sense',f:'language server',one:'Lets Claude jump to definitions and see type errors. Works inside a plugin.',nm:'go',slug:1,fs:[F('cmd','Program','text',{ph:'gopls'}),F('args','What to pass it (one per line)','list'),F('ext','Which files are which language','pairs',{ph:'.go=go'})]},
 monitor:{g:'hands',n:'Watcher',f:'plugin monitor',one:'A command that keeps running and tells Claude each new line. Works inside a plugin.',nm:'errors',slug:1,fs:[F('cmd','Command','text',{ph:'tail -F ./logs/error.log'}),F('desc','What it watches')]},
 workflow:{g:'many',n:'Workflow',f:'.claude/workflows',one:'A script that sends many helpers and brings back one result. Fill it with steps.',nm:'audit-files',slug:1,kids:['step'],fs:[F('where','Who it is for','pick',{o:WHERE}),F('desc','In one line'),F('cap','Most helpers in one step','num')]},
 step:{g:'many',n:'Step',f:'inside a workflow',one:'One move of a workflow: one helper, one for each thing, a panel, or work until it passes.',nm:'Find the files',in:['workflow'],fs:[F('how','Who does it','pick',{o:[['one','One helper'],['each','One helper for each thing on the list'],['panel','Several helpers, same question'],['until','Work, check, and again until it passes']]}),F('body','What to do. {goal} is your request, {item} the thing on the list','area'),F('test','How to tell it is right','area',{small:1,if:x=>x.how==='until'}),F('gives','It hands on','pick',{o:[['text','Words'],['list','A list of things']],if:x=>x.how==='one'}),F('n','How many','num',{if:x=>x.how==='panel'||x.how==='until'}),F('agent','Which helper (empty means the usual)','text'),F('model','Model','pick',{o:MODELS})]},
 flow:{g:'many',n:'Flow',f:'GHM flow',one:'GHM’s own kind of workflow: work blocks in a row, run one at a time.',nm:'careful-fix',slug:1,kids:['workblock','ghmblock'],fs:[F('goal','What it gets done'),F('desc','Why it exists'),F('when','Use it when'),F('leaves','What it leaves behind'),F('max','Most times round the repeat','num'),F('steps','Most steps in all','num')]},
 workblock:{g:'many',n:'Work block',f:'GHM block',one:'One small piece of Claude’s own work, made to be stacked in a flow.',nm:'read-first',slug:1,in:['flow'],fs:[F('kind','What kind of work','pick',{o:[['do','Do'],['think','Think'],['check','Check'],['decide','Decide: pass or fail'],['carry','Carry something on'],['play','Play']]}),F('does','In one line'),F('body','What Claude does','area'),F('in','It needs','text',{ph:'goal'}),F('out','It leaves','text',{ph:'NOTES.md'}),F('cost','Cost, 0 to 3','num'),F('rep','Part of the repeat','bool')]},
 ghmblock:{g:'many',n:'GHM work block',f:'from GHM’s library',one:'A work block GHM has already.',nm:'verify-gate',in:['flow'],fs:[F('ref','Which one','ghmblock'),F('rep','Part of the repeat','bool')]},
 permission:{g:'rules',n:'Permission',f:'settings.json permissions',one:'What Claude may do, must ask about, or can never do. Always enforced.',nm:'Safe commands',fs:[F('where','Who it is for','pick',{o:WHERE3}),F('allow','Go ahead (one per line)','list',{ph:'Bash(npm test *)'}),F('ask','Ask me first','list',{ph:'Bash(git push *)'}),F('deny','Never','list',{ph:'Read(./.env)'})]},
 setting:{g:'rules',n:'Setting',f:'settings.json',one:'One switch of Claude Code itself.',nm:'Setting',fs:[F('where','Who it is for','pick',{o:WHERE3}),F('key','Which one','setkey'),F('val','Set to','setval')]},
 env:{g:'rules',n:'Environment',f:'settings.json env',one:'Variables every session starts with.',nm:'Limits',fs:[F('where','Who it is for','pick',{o:WHERE3}),F('vars','Name=value, one per line','pairs',{ph:'BASH_MAX_OUTPUT_LENGTH=12000'})]},
 worktree:{g:'rules',n:'Copy list',f:'.worktreeinclude',one:'Ignored files a fresh copy of the project still needs.',nm:'Copy list',fs:[F('paths','Files (one per line)','list',{ph:'.env'})]},
 statusline:{g:'screen',n:'Status line',f:'settings.json statusLine',one:'The line under the prompt. Your script draws it.',nm:'status',slug:1,fs:[F('where','Who it is for','pick',{o:WHERE}),F('run','The script is','pick',{o:RUNS}),F('script','The script. The session arrives as JSON','code')]},
 theme:{g:'screen',n:'Theme',f:'~/.claude/themes',one:'Colours of the terminal app.',nm:'Workshop',fs:[F('base','Start from','pick',{o:[['dark','Dark'],['light','Light']]}),F('colors','Part=colour, one per line','pairs')]},
 keys:{g:'screen',n:'Shortcuts',f:'keybindings.json',one:'Your own keys in the terminal app.',nm:'Shortcuts',fs:[F('ctx','Where they work','pick',{o:['Chat','Global','Confirmation','Transcript','Autocomplete','Task','Select'].map(x=>[x,x])}),F('keys','Keys=action, one per line','pairs',{ph:'ctrl+e=chat:externalEditor'})]},
 stack:{g:'packs',n:'Stack',f:'a named pile',one:'A pile of any parts under one name. Keep it on your shelf and drop it into other builds.',nm:'my-stack',slug:1,kids:'*',fs:[F('desc','Pick it when')]},
 preset:{g:'packs',n:'Preset',f:'GHM preset',one:'A whole way of working: GHM pieces, limits, settings and the steps a session follows.',nm:'my-preset',slug:1,kids:'*',fs:[F('desc','What it is for'),F('steps','Steps a session follows (one per line)','list')]},
 plugin:{g:'packs',n:'Plugin',f:'one install',one:'Everything inside it installs in one go, in any project, and can be shared.',nm:'my-plugin',slug:1,kids:['skill','command','agent','hook','implement','mcp','lsp','monitor','workflow','style','theme','stack'],fs:[F('desc','In one line'),F('version','Version'),F('author','Made by')]},
 piece:{g:'packs',n:'GHM piece',f:'from GithubMaster',one:'One of GHM’s own guards, checks or kits.',nm:'piece',fs:[F('ref','Which one','piece')]},
 project:{g:'else',n:'Project instructions',f:'claude.ai project',one:'For a project in the Claude app. Paste it into the project’s instructions.',nm:'Project',fs:[F('body','What Claude should know and do','area')]},
 prompt:{g:'else',n:'Prompt',f:'any chat',one:'A prompt with blanks to fill. {{name}} makes a blank.',nm:'Better question',fs:[F('body','The prompt','area')]},
 api:{g:'else',n:'App call',f:'Claude API request',one:'The request your own app sends to Claude. Implements dropped inside become its tools.',nm:'answer',slug:1,kids:['implement'],fs:[F('model','Model id'),F('system','System prompt','area'),F('user','The message. {{name}} makes a blank','area'),F('max','Most tokens in the answer','num')]},
 file:{g:'else',n:'Any file',f:'anything else',one:'A file of your own, at any path in the project.',nm:'notes',fs:[F('path','Where it goes','text',{ph:'docs/STYLE.md'}),F('body','What is in it','code')]}
};
for(const k in KINDS){KINDS[k].k=k;KINDS[k].c=GROUPS.find(g=>g[0]===KINDS[k].g)[2]}
const START={
 claudemd:{where:'project',body:'# About this project\n\n- What it is: \n- How to run it: \n- How to test it: \n\n## How to work here\n- Read the file before you change it.\n- Run the tests before you say you are done.\n'},
 rule:{where:'project',paths:['**/*.test.*'],body:'- One test, one behaviour. Name it after what should happen.\n- Never change a test to make it pass.\n'},
 style:{where:'project',desc:'Short answers in everyday words',on:true,keep:true,body:'Lead with the answer. Use everyday words and whole sentences.\nIf a term is needed, explain it the first time.\n'},
 memory:{line:'How this person likes to work',body:'- Wants results first, then the reason.\n'},
 sysprompt:{body:'Before you finish, say in one line what you did not check.'},
 skill:{where:'project',desc:'Writes release notes from merged pull requests. Use when asked for release notes, a changelog, or what changed.',body:'1. List what was merged since the last tag: `git log --merges --oneline $(git describe --tags --abbrev=0)..HEAD`\n2. Group it: new, better, fixed.\n3. Write one plain sentence for each, from the reader’s side.\n4. Leave out anything a user would not notice.\n',who:''},
 command:{where:'project',desc:'What I did, what is next, what is stuck',body:'Read `git log --since=yesterday --oneline` and write three short lists: done, next, stuck.\n\n$ARGUMENTS\n'},
 agent:{where:'project',desc:'Reviews a change for bugs. Use after code was written and before it is committed.',body:'You review one change. Read the diff, then the files it touches.\nReport only what would break, each with file and line and how to make it happen.\nIf nothing would, say so in one line.\n',tools:'Read, Grep, Glob, Bash',model:''},
 loop:{where:'project',body:'Check the open pull request. If a check failed, fix it. If all is well, say so in one line.\n'},
 hook:{event:'PreToolUse',match:'Bash',how:'command',run:'python',script:PYHOOK,where:'project',prompt:'Claude is about to stop. Here is the event: $ARGUMENTS\nDid it do everything that was asked? Answer ok only if it did.',input:{}},
 implement:{desc:'Counts the words in a text. Use it when a length limit matters; never guess a count.',params:[{n:'text',t:'string',d:'The text to count',r:true}],body:'words = args["text"].split()\nreturn f"{len(words)} words"\n'},
 mcp:{type:'http',url:'https://example.com/mcp',headers:{},cmd:'npx',args:[],env:{}},
 lsp:{cmd:'gopls',args:['serve'],ext:{'.go':'go'}},monitor:{cmd:'tail -F ./logs/error.log',desc:'Errors in the app’s log'},
 workflow:{where:'project',desc:'Look at many files, one helper each, then one answer',cap:12},step:{how:'one',body:'{goal}',gives:'text',n:3,agent:'',model:''},
 flow:{goal:'The bug is gone and a test proves it',desc:'A fix without a failing test first is a guess',when:'fix a bug for good',leaves:'The fix and the test that failed before it',max:3,steps:20},
 workblock:{kind:'do',does:'Read what is there before changing it.',body:'Goal: {goal}. Read the files it touches. Note what each does in one line.',in:'goal',out:'NOTES.md',cost:1},ghmblock:{ref:'verify-gate'},
 permission:{where:'project',allow:['Bash(git status *)','Bash(git diff *)'],ask:['Bash(git push *)'],deny:['Read(./.env)','Read(./.env.*)']},
 setting:{where:'project',key:'effortLevel',val:'high'},env:{where:'project',vars:{BASH_MAX_OUTPUT_LENGTH:'12000'}},worktree:{paths:['.env']},
 statusline:{where:'user',run:'python',script:'import json, sys\n\ns = json.load(sys.stdin)\nused = s.get("context_window", {}).get("used_percentage") or 0\nprint(f"{s[\'model\'][\'display_name\']} | memory {used:.0f}% full")\n'},
 theme:{base:'dark',colors:{claude:'#ffb43c',planMode:'#38bdf8'}},keys:{ctx:'Chat',keys:{'ctrl+e':'chat:externalEditor'}},
 stack:{desc:''},preset:{desc:'',steps:['Read what is there first.','End with what was done, which files, what is open.']},plugin:{desc:'',version:'0.1.0',author:''},piece:{ref:''},
 project:{body:'You help with: \n\nAlways:\n- \n\nNever:\n- \n'},prompt:{body:'I want to {{goal}}. What would an expert ask me first? Ask those questions, one at a time.'},
 api:{model:'claude-opus-5-6',system:'You answer in one short paragraph.',user:'{{question}}',max:1024},file:{path:'docs/NOTES.md',body:''}};
let seq=0;const uid=()=>'b'+Date.now().toString(36)+(seq++).toString(36)+Math.random().toString(36).slice(2,5);
const clone=x=>JSON.parse(JSON.stringify(x));
const make=(k,n,f,kids)=>({id:uid(),k,n:n||KINDS[k].nm,f:{...clone(START[k]||{}),...f},...(KINDS[k].kids?{kids:kids||[]}:{})});
const fresh=b=>{const c=clone(b);(function w(x){x.id=uid();x.kids?.forEach(w)})(c);return c};
const slug=(s,to='-')=>String(s||'').trim().toLowerCase().replace(/[^a-z0-9]+/g,to).replace(to==='-'?/^-+|-+$/g:/^_+|_+$/g,'').slice(0,60)||'unnamed';
const nameOf=b=>KINDS[b.k].tool?slug(b.n,'_'):slug(b.n);
const fits=(k,into)=>{if(!into)return !KINDS[k].in;const a=KINDS[into].kids;return a==='*'?!KINDS[k].in:!!a?.includes(k)};
const walk=(l,fn,up=[])=>l.forEach(b=>{if(b.off)return;fn(b,up);if(b.kids)walk(b.kids,fn,[...up,b])});
const find=(l,id,up=null)=>{for(let i=0;i<l.length;i++){if(l[i].id===id)return{b:l[i],list:l,i,up};const r=l[i].kids&&find(l[i].kids,id,l[i]);if(r)return r}return null};
const tok=t=>Math.ceil(String(t||'').length/4);

/* ---------- files ---------- */
const yv=v=>typeof v==='boolean'||typeof v==='number'?String(v):Array.isArray(v)||typeof v==='object'?JSON.stringify(v):/^[A-Za-z][\w ,.()/*-]*$/.test(v)&&!/^(true|false|yes|no|on|off|null)$/i.test(v)&&!/ $/.test(v)?v:JSON.stringify(v);
const front=(o,body)=>`---\n${Object.entries(o).filter(([,v])=>v!==''&&v!=null&&v!==false&&!(Array.isArray(v)&&!v.length)).map(([k,v])=>`${k}: ${yv(v)}`).join('\n')}\n---\n\n${String(body||'').trim()}\n`;
const js=x=>JSON.stringify(x,null,2)+'\n';
const SERVER=`"""Hands Claude every tool_*.py beside this file, over MCP. Made in the GHM modular workshop. Python's own library only."""
import glob, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def tools():
    found = {}
    for path in sorted(glob.glob(os.path.join(HERE, "tool_*.py"))):
        spec = importlib.util.spec_from_file_location(os.path.basename(path)[:-3], path)
        module = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(module)
            found[module.TOOL["name"]] = module
        except Exception as why:
            print(f"{path} did not load: {why}", file=sys.stderr)
    return found


def answer(method, params, found):
    if method == "initialize":
        return {"protocolVersion": params.get("protocolVersion", "2025-06-18"), "capabilities": {"tools": {}},
                "serverInfo": {"name": "workshop-tools", "version": "1.0.0"}}
    if method == "tools/list":
        return {"tools": [m.TOOL for m in found.values()]}
    if method == "tools/call":
        tool = found.get(params.get("name"))
        if not tool:
            return {"content": [{"type": "text", "text": f"No tool named {params.get('name')}"}], "isError": True}
        try:
            out = tool.run(params.get("arguments") or {})
            return {"content": [{"type": "text", "text": out if isinstance(out, str) else json.dumps(out, default=str)}]}
        except Exception as why:
            return {"content": [{"type": "text", "text": f"{type(why).__name__}: {why}"}], "isError": True}
    return {} if method == "ping" else None


def main():
    found, out = tools(), sys.stdout
    sys.stdout = sys.stderr  # a print() inside a tool must not break the conversation
    for stream in (sys.stdin, out):
        stream.reconfigure(encoding="utf-8")
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            ask = json.loads(line)
        except ValueError:
            continue
        if "id" not in ask or "method" not in ask:
            continue
        reply = {"jsonrpc": "2.0", "id": ask["id"]}
        got = answer(ask["method"], ask.get("params") or {}, found)
        reply.update({"error": {"code": -32601, "message": "unknown method"}} if got is None else {"result": got})
        out.write(json.dumps(reply) + "\\n")
        out.flush()


if __name__ == "__main__":
    main()
`;
const schemaOf=b=>({type:'object',properties:Object.fromEntries((b.f.params||[]).filter(p=>p.n).map(p=>[p.n,{type:p.t||'string',...(p.d?{description:p.d}:{})}])),required:(b.f.params||[]).filter(p=>p.n&&p.r).map(p=>p.n)});
const toolFile=b=>`import json\n\nTOOL = json.loads(${JSON.stringify(JSON.stringify({name:nameOf(b),description:b.f.desc||'',inputSchema:schemaOf(b)}))})\n\n\ndef run(args):\n${(String(b.f.body||'').trimEnd()||'return ""').split('\n').map(l=>l?'    '+l:'').join('\n')}\n`;
function hookEntry(b,d){const f=b.f,h={type:f.how||'command'},files=[];
 if(h.type==='command'){const n=`${nameOf(b)}.${EXT[f.run]||'py'}`,run=f.run||'python';
  if(d.plug){files.push([`${d.root}hooks/${n}`,f.script]);h.command=run;h.args=[`\${CLAUDE_PLUGIN_ROOT}/hooks/${n}`]}
  else if((d.where||f.where)==='user'){files.push([`~/.claude/hooks/${n}`,f.script]);h.command=`${run} "$HOME/.claude/hooks/${n}"`}
  else{files.push([`.claude/hooks/${n}`,f.script]);h.command=run;h.args=[`\${CLAUDE_PROJECT_DIR}/.claude/hooks/${n}`]}
  if(f.bg)h.async=true}
 else if(h.type==='http')h.url=f.url||'';else if(h.type==='mcp_tool'){h.server=f.server||'';h.tool=f.tool||'';if(f.input&&Object.keys(f.input).length)h.input=f.input}
 else h.prompt=f.prompt||'';
 if(f.iff)h.if=f.iff;if(f.fail&&['command','http','mcp_tool'].includes(h.type))h.onFailure=f.fail;if(+f.secs)h.timeout=+f.secs;if(f.status)h.statusMessage=f.status;
 const g={};if(f.match&&EVENTS[f.event]?.[2])g.matcher=f.match;g.hooks=[h];return{ev:f.event,g,files}}
const MODEL_ID=/^claude-/;
function wfFile(b){const S=(b.kids||[]).filter(x=>!x.off),q=JSON.stringify,cap=Math.max(1,+b.f.cap||12),L=[];
 const text=t=>{const parts=String(t||'').split(/(\{goal\}|\{item\})/).filter(Boolean).map(p=>p==='{goal}'?'GOAL':p==='{item}'?'say(item)':q(p));return parts.join(' + ')||'""'};
 L.push(`export const meta = ${JSON.stringify({name:nameOf(b),description:b.f.desc||b.n,phases:S.map(s=>({title:s.n}))},null,2).replace(/"(\w+)":/g,'$1:')}`,'',`// Made in the GHM modular workshop. Start it with /${nameOf(b)} and what you want done.`,
 `const GOAL = typeof args === 'string' ? args : args === undefined ? '' : JSON.stringify(args)`,`const say = x => typeof x === 'string' ? x : JSON.stringify(x)`,`const before = x => x === null ? '' : '\\n\\nFrom the step before:\\n' + say(x)`,
 `const LIST = { type: 'object', required: ['items'], properties: { items: { type: 'array', items: { type: 'string' } } } }`,`const VERDICT = { type: 'object', required: ['done', 'left'], properties: { done: { type: 'boolean' }, left: { type: 'string' } } }`,'let last = null');
 S.forEach((s,i)=>{const o=[`phase: ${q(s.n)}`];if(s.f.agent)o.push(`agentType: ${q(s.f.agent)}`);if(s.f.model&&s.f.model!=='inherit')o.push(`model: ${q(s.f.model)}`);const opt=(l,x='')=>`{ label: ${l}, ${o.join(', ')}${x} }`,n=Math.min(cap,Math.max(1,+s.f.n||3)),T=text(s.f.body);
  L.push('',`phase(${q(s.n)})`);
  if(s.f.how==='each')L.push(`const list${i} = (Array.isArray(last) ? last : last === null ? GOAL.split('\\n').filter(Boolean) : [last]).slice(0, ${cap})`,`last = (await pipeline(list${i}, item => agent(${T}${/\{item\}/.test(s.f.body)?'':` + '\\n\\nThis one: ' + say(item)`}, ${opt('say(item).slice(0, 40)')}))).filter(Boolean)`);
  else if(s.f.how==='panel')L.push(`{`,`  const same = last`,`  last = (await parallel(Array.from({ length: ${n} }, (_, i) => () => agent(${T} + '\\n\\nYou are number ' + (i + 1) + ' of ${n}. Answer on your own.' + before(same), ${opt(`'number ' + (i + 1)`)})))).filter(Boolean)`,`}`);
  else if(s.f.how==='until')L.push(`{`,`  const start = last`,`  let left = ''`,`  for (let round = 1; round <= ${n}; round++) {`,`    last = await agent(${T} + before(start) + (left ? '\\n\\nStill wrong: ' + left : ''), ${opt(`'try ' + round`)})`,`    const seen = await agent('Check this work and trust nothing you did not see. It is right when: ' + ${text(s.f.test||'the goal is met')} + before(last), ${opt(`'check ' + round`,', schema: VERDICT')})`,`    if (seen?.done) { left = ''; break }`,`    left = seen?.left || 'the check gave no answer'`,`  }`,`  if (left) log('Stopped after ${n} rounds. Still wrong: ' + left)`,`}`);
  else if(s.f.gives==='list')L.push(`last = (await agent(${T} + before(last), ${opt(q(s.n),', schema: LIST')}))?.items ?? []`);
  else L.push(`last = await agent(${T} + before(last), ${opt(q(s.n))})`)});
 L.push('','return last');return L.join('\n')+'\n'}
function flowFiles(b){const S=(b.kids||[]).filter(x=>!x.off),line=t=>String(t||'').replace(/\s+/g,' ').trim(),nm=s=>s.k==='ghmblock'?s.f.ref:nameOf(s),out=[],L=[`# ${nameOf(b)}: ${line(b.f.goal)||b.n}`,'# Made in the GHM modular workshop.','set: productive'];
 for(const[k,v]of[['goal',b.f.goal],['why',b.f.desc],['when',b.f.when],['leaves',b.f.leaves]])if(line(v))L.push(`${k}: ${line(v)}`);L.push(`budget: steps=${+b.f.steps||20}`);
 for(let i=0;i<S.length;){if(!S[i].f.rep){L.push(nm(S[i++]));continue}const r=[];while(i<S.length&&S[i].f.rep)r.push(S[i++]);const gate=[...r].reverse().find(s=>s.k==='ghmblock'||s.f.kind==='decide');L.push(`loop max=${+b.f.max||3} until=${gate?nm(gate):'?'}:pass else=stop`,...r.map(s=>'  '+nm(s)))}
 out.push([`ghm/flows/${nameOf(b)}.flow`,L.join('\n')+'\n']);
 S.filter(s=>s.k==='workblock').forEach(s=>out.push([`ghm/blocks/${nameOf(s)}.md`,blockFile(s)]));return out}
const blockFile=s=>{const l=t=>String(t||'').replace(/\s+/g,' ').trim();return`---\nname: ${nameOf(s)}\nkind: ${s.f.kind}\ndoes: ${l(s.f.does)}\nin: ${l(s.f.in)}\nout: ${l(s.f.out)}\n${s.f.kind==='decide'?'exits: pass, fail\n':''}cost: ${Math.min(3,Math.max(0,+s.f.cost||0))}\n---\n${String(s.f.body||'').trim()}\n`};
/* A build as files. Paths that start with ~/ are for every project; ghm/ goes into GithubMaster; paste/ is to paste by hand. */
function files(build){const out=new Map(),from=new Map(),set={project:{},local:{},user:{}},clash=[],mem=[],mcp={},tools=[];
 const put=(p,t,b)=>{if(out.has(p)&&out.get(p)!==t)clash.push([p,from.get(p)?.[0],b.id]);out.set(p,t);from.set(p,[...(from.get(p)||[]),b.id])};
 const base=(w,d)=>d.plug?d.root:w==='user'?'~/.claude/':'.claude/';
 const setPut=(w,key,v,b)=>{const o=set[w||'project'],ks=key.split('.');let at=o;ks.slice(0,-1).forEach(k=>at=at[k]??={});const l=ks.at(-1);if(at[l]!==undefined&&JSON.stringify(at[l])!==JSON.stringify(v))clash.push([key,null,b.id]);at[l]=v;mark(w,b)};
 const setFile=w=>({project:'.claude/settings.json',local:'.claude/settings.local.json',user:'~/.claude/settings.json'})[w||'project'],mark=(w,b)=>{const p=setFile(w);from.set(p,[...(from.get(p)||[]),b.id])};
 const mcpOf=b=>{const f=b.f;return f.type==='stdio'?{type:'stdio',command:f.cmd||'',args:f.args||[],...(Object.keys(f.env||{}).length?{env:f.env}:{})}:{type:f.type,url:f.url||'',...(Object.keys(f.headers||{}).length?{headers:f.headers}:{})}};
 const scoped=(l,d)=>{const h={};(l||[]).filter(x=>!x.off&&x.k==='hook').forEach(x=>{const e=hookEntry(x,{...d,where:d.where});(h[e.ev]??=[]).push(e.g);e.files.forEach(([p,t])=>put(p,t,x))});return Object.keys(h).length?h:null};
 function lay(list,d){for(const b of list){if(b.off)continue;const f=b.f,n=nameOf(b),B=base(f.where,d);
  switch(b.k){
  case'claudemd':{const p={project:'CLAUDE.md',local:'CLAUDE.local.md',user:'~/.claude/CLAUDE.md',agents:'AGENTS.md',folder:`${String(f.dir||'src').replace(/^[./]+|\/+$/g,'')}/CLAUDE.md`}[f.where]||'CLAUDE.md',t=String(f.body||'').trim()+'\n';if(out.has(p)){out.set(p,out.get(p)+'\n'+t);from.get(p).push(b.id)}else put(p,t,b);break}
  case'rule':put(`${base(f.where,{})}rules/${n}.md`,f.paths?.length?front({paths:f.paths},f.body):String(f.body||'').trim()+'\n',b);break;
  case'style':put(`${B}output-styles/${n}.md`,front({name:b.n,description:f.desc,'keep-coding-instructions':!!f.keep},f.body),b);if(f.on&&!d.plug)setPut(f.where==='user'?'user':'project','outputStyle',b.n,b);break;
  case'memory':mem.push(b);put(`~/.claude/projects/PROJECT/memory/${n}.md`,front({name:n,description:f.line},f.body),b);break;
  case'sysprompt':put(`paste/${n}-launch.txt`,`claude --append-system-prompt ${JSON.stringify(String(f.body||'').trim().replace(/\s*\n\s*/g,' '))}\n`,b);break;
  case'skill':case'command':{const o={name:b.k==='skill'?n:'',description:f.desc,'argument-hint':f.hint,'disable-model-invocation':f.who==='me','user-invocable':f.who==='claude'?false:'','allowed-tools':f.tools,paths:f.paths,context:f.fork?'fork':'',agent:f.fork?f.agent:'',model:f.model,effort:f.effort,hooks:scoped(b.kids,{...d,where:f.where})},t=front(o,f.body).replace(/^---\n/,f.who==='claude'?'---\nuser-invocable: false\n':'---\n');
   put(b.k==='skill'?`${B}skills/${n}/SKILL.md`:`${B}commands/${n}.md`,t,b);(f.files||[]).filter(x=>x.p).forEach(x=>put(`${B}skills/${n}/${x.p.replace(/^[./]+/,'')}`,x.t||'',b));break}
  case'agent':{const kids=(b.kids||[]).filter(x=>!x.off),sk=kids.filter(x=>x.k==='skill'),mc=kids.filter(x=>x.k==='mcp');lay(sk.map(x=>({...x,f:{...x.f,where:f.where}})),d);
   put(`${B}agents/${n}.md`,front({name:n,description:f.desc,tools:f.tools,disallowedTools:f.ban,model:f.model,effort:f.effort,permissionMode:f.mode,maxTurns:+f.turns||'',skills:sk.map(nameOf),mcpServers:mc.map(x=>({[nameOf(x)]:mcpOf(x)})),hooks:scoped(kids,{...d,where:f.where}),memory:f.memory,omitClaudeMd:!!f.omit,isolation:f.tree?'worktree':'',color:f.color},f.body),b);break}
  case'loop':put(`${base(f.where,{})}loop.md`,String(f.body||'').trim()+'\n',b);break;
  case'hook':{const e=hookEntry(b,d);e.files.forEach(([p,t])=>put(p,t,b));if(d.plug)(d.hooks[e.ev]??=[]).push(e.g);else{const s=set[f.where||'project'];((s.hooks??={})[e.ev]??=[]).push(e.g);mark(f.where,b)}break}
  case'implement':(d.plug?d.tools:tools).push(b);break;
  case'mcp':(d.plug?d.mcp:mcp)[n]=mcpOf(b);from.set((d.root||'')+'.mcp.json',[...(from.get((d.root||'')+'.mcp.json')||[]),b.id]);break;
  case'lsp':if(d.plug)d.lsp[n]={command:f.cmd||'',...(f.args?.length?{args:f.args}:{}),extensionToLanguage:f.ext||{}};break;
  case'monitor':if(d.plug)d.mon.push({name:n,command:f.cmd||'',description:f.desc||''});break;
  case'workflow':put(`${B}workflows/${n}.js`,wfFile(b),b);break;
  case'flow':flowFiles(b).forEach(([p,t])=>put(p,t,b));break;
  case'permission':for(const k of['allow','ask','deny'])if(f[k]?.length){const p=set[f.where||'project'].permissions??={};p[k]=[...new Set([...(p[k]||[]),...f[k]])];mark(f.where,b)}break;
  case'setting':if(f.key)setPut(f.where,f.key,f.val,b);break;
  case'env':for(const[k,v]of Object.entries(f.vars||{}))setPut(f.where,'env.'+k.replace(/\./g,'_'),String(v),b);break;
  case'worktree':put('.worktreeinclude',(f.paths||[]).join('\n')+'\n',b);break;
  case'statusline':{const u=f.where==='user',p=`statusline-${n}.${EXT[f.run]||'py'}`;put((u?'~/.claude/':'.claude/')+p,f.script,b);setPut(u?'user':'project','statusLine',{type:'command',command:`${f.run} "${u?'$HOME':'$CLAUDE_PROJECT_DIR'}/.claude/${p}"`},b);break}
  case'theme':put(`${d.plug?d.root:'~/.claude/'}themes/${n}.json`,js({name:b.n,base:f.base,overrides:f.colors||{}}),b);break;
  case'keys':{const p='~/.claude/keybindings.json',o=out.has(p)?JSON.parse(out.get(p)):{$schema:'https://www.schemastore.org/claude-code-keybindings.json',bindings:[]};o.bindings.push({context:f.ctx,bindings:Object.fromEntries(Object.entries(f.keys||{}).map(([k,v])=>[k,v==='null'||v===''?null:v]))});out.set(p,js(o));from.set(p,[...(from.get(p)||[]),b.id]);break}
  case'stack':{lay(b.kids||[],d);const ps=(b.kids||[]).filter(x=>x.k==='piece'&&!x.off&&x.f.ref);if(ps.length)put(`ghm/stacks/${n}.txt`,`# ${String(f.desc||b.n).replace(/\s+/g,' ')}\n# Made in the GHM modular workshop.\n${ps.map(x=>x.f.ref).join('\n')}\n`,b);break}
  case'preset':{const ps=[],env={},st={};walk(b.kids||[],x=>{if(x.k==='piece'&&x.f.ref)ps.push(x.f.ref);if(x.k==='env')Object.assign(env,x.f.vars);if(x.k==='setting'&&x.f.key)st[x.f.key]=x.f.val});
   put(`ghm/presets/${n}.json`,js({name:n,for:f.desc||b.n,pieces:[...new Set(ps)],env,settings:st,workflow:[`PRESET ${n}`,...(f.steps||[]).map((s,i)=>`${i+1}. ${s}`)],measured:'not measured (made in the GHM modular workshop)'}),b);
   lay((b.kids||[]).filter(x=>!['piece','env','setting'].includes(x.k)),d);break}
  case'plugin':{const D={plug:n,root:`plugins/${n}/`,hooks:{},mcp:{},lsp:{},mon:[],tools:[]};
   put(`${D.root}.claude-plugin/plugin.json`,js({name:n,version:f.version||'0.1.0',description:f.desc||b.n,...(f.author?{author:{name:f.author}}:{})}),b);lay(b.kids||[],D);toolsOut(D.tools,D.root+'tools/',D.mcp,'${CLAUDE_PLUGIN_ROOT}/tools/',`${n}-tools`,D.root+'.mcp.json');
   if(Object.keys(D.hooks).length)put(D.root+'hooks/hooks.json',js({hooks:D.hooks}),b);if(Object.keys(D.mcp).length)put(D.root+'.mcp.json',js({mcpServers:D.mcp}),b);if(Object.keys(D.lsp).length)put(D.root+'.lsp.json',js(D.lsp),b);if(D.mon.length)put(D.root+'monitors/monitors.json',js(D.mon),b);plugs.push([n,f.desc||b.n,b]);break}
  case'project':put(`paste/${slug(b.n)}-project-instructions.md`,String(f.body||'').trim()+'\n',b);break;
  case'prompt':put(`paste/${slug(b.n)}-prompt.md`,String(f.body||'').trim()+'\n',b);break;
  case'api':put(`paste/${n}-request.json`,js({model:f.model,max_tokens:+f.max||1024,...(f.system?{system:f.system}:{}),...((b.kids||[]).filter(x=>!x.off).length?{tools:b.kids.filter(x=>!x.off).map(t=>({name:nameOf(t),description:t.f.desc,input_schema:schemaOf(t)}))}:{}),messages:[{role:'user',content:f.user||''}]}),b);break;
  case'file':if(f.path)put(String(f.path).replace(/\\/g,'/').replace(/^(\.?\/)+/,'').split('/').filter(x=>x&&x!=='..').join('/'),f.body||'',b);break}}}
 const plugs=[],toolsOut=(l,dir,M,at,name,mp)=>{if(!l.length)return;l.forEach(b=>put(`${dir}tool_${nameOf(b)}.py`,toolFile(b),b));out.set(dir+'server.py',SERVER);from.set(dir+'server.py',l.map(b=>b.id));M[name]={type:'stdio',command:build.py||'python',args:[at+'server.py']};from.set(mp,[...(from.get(mp)||[]),...l.map(b=>b.id)])};
 lay(build.blocks,{});
 toolsOut(tools,'.claude/tools/',mcp,'${CLAUDE_PROJECT_DIR:-.}/.claude/tools/',slug(build.n).slice(0,30)+'-tools','.mcp.json');
 if(Object.keys(mcp).length)out.set('.mcp.json',js({mcpServers:mcp}));
 if(mem.length){const p='~/.claude/projects/PROJECT/memory/MEMORY.md';out.set(p,mem.map(b=>`- [${b.n}](${nameOf(b)}.md): ${b.f.line||''}`).join('\n')+'\n');from.set(p,mem.map(b=>b.id))}
 if(plugs.length){out.set('.claude-plugin/marketplace.json',js({name:slug(build.n),owner:{name:'me'},plugins:plugs.map(([n,d])=>({name:n,source:`./plugins/${n}`,description:d}))}));from.set('.claude-plugin/marketplace.json',plugs.map(p=>p[2].id))}
 for(const w in set)if(Object.keys(set[w]).length)out.set(setFile(w),js(set[w]));
 return{list:[...out].map(([p,t])=>({p,t,ids:[...new Set(from.get(p)||[])]})).sort((a,b)=>rank(a.p)-rank(b.p)||(a.p<b.p?-1:1)),clash}}
const rank=p=>p.startsWith('ghm/')?3:p.startsWith('paste/')?4:p.startsWith('~')?2:p.startsWith('plugins/')||p.startsWith('.claude-plugin')?1:0;

/* ---------- what Claude holds, moment by moment ---------- */
function globRe(g){g=String(g).replace(/^\.?\//,'');let o='';for(let i=0;i<g.length;i++){const c=g[i];if(c==='*'){if(g[i+1]==='*'){i++;if(g[i+1]==='/'){i++;o+='(?:.*/)?'}else o+='.*'}else o+='[^/]*'}else if(c==='?')o+='[^/]';else if(c==='{'){const e=g.indexOf('}',i);if(e>0){o+='(?:'+g.slice(i+1,e).split(',').map(x=>x.replace(/[.+^$()|[\]\\]/g,'\\$&').replace(/\*/g,'[^/]*')).join('|')+')';i=e}else o+='\\{'}else o+=c.replace(/[.+^$()|[\]\\]/g,'\\$&')}return new RegExp('^'+o+'$')}
const inGlobs=(l,p)=>(l||[]).some(g=>{try{return globRe(g).test(String(p).replace(/^\.?\//,''))}catch(e){return false}});
const matches=(m,v)=>{if(!m||m==='*')return true;if(/^[\w\- ,|]+$/.test(m))return m.split(/[|,]/).map(x=>x.trim()).includes(v);try{return new RegExp(m).test(v)}catch(e){return false}};
const SCENE={ask:'Fix the login bug and write the release notes',file:'src/login.test.ts',tool:'Bash',cmd:'git push --force origin main',skill:''};
const BASE=[['System prompt',4200],['Where it is running',280]];
function hold(build,sc=SCENE,ran={}){const at=MOMENTS.map(()=>[]),list=build.blocks,all=[];walk(list,(b,up)=>all.push([b,up]));
 const used=sc.skill&&all.find(([b])=>b.id===sc.skill)?.[0]||all.find(([b,u])=>(b.k==='skill'||b.k==='command')&&!u.some(x=>x.k==='agent'))?.[0],helper=all.find(([b])=>b.k==='agent')?.[0],styles=all.filter(([b])=>b.k==='style'&&b.f.on),styleOn=styles.at(-1)?.[0];
 const own=all.some(([b])=>b.k==='claudemd'&&['project','local'].includes(b.f.where)),add=(ms,b,tk,why,win='main')=>ms.forEach(m=>at[m].push({id:b.id,k:b.k,n:b.n,tok:Math.max(0,Math.round(tk)),why,win})),R=(a,z=7)=>Array.from({length:z-a+1},(_,i)=>a+i);
 for(const[b,up]of all){const f=b.f,inA=up.find(x=>x.k==='agent');
  if(inA&&b.k!=='hook'){if(inA===helper&&b.k==='skill')add([5],b,tok(f.body),'Loaded whole into the helper when it starts','helper');if(inA===helper&&b.k==='mcp')add([5],b,40,'Only the helper is connected to it','helper');continue}
  if(b.k==='claudemd'){const t=tok(f.body);if(f.where==='folder'){const hit=String(sc.file).replace(/^\.?\//,'').startsWith(String(f.dir||'').replace(/^[./]+|\/+$/g,'')+'/');if(hit)add(R(2,5),b,t,`Arrives when Claude opens a file in ${f.dir}, and goes when the memory is squeezed`)}else if(f.where==='agents'&&own)continue;else{add(R(0),b,t,'Read at the start and sent with every message. It comes back after a squeeze');if(helper&&!helper.f.omit)add([5],b,t,'Helpers get it too','helper')}}
  else if(b.k==='rule'){const t=tok(f.body);if(!f.paths?.length)add(R(0),b,t,'No file filter, so it is always there');else if(inGlobs(f.paths,sc.file))add(R(2,5),b,t,`${sc.file} matches, so it came up with the file. A squeeze can lose it`)}
  else if(b.k==='style'){if(b===styleOn)add(R(0),b,tok(f.body),'Part of the system prompt while it is on')}
  else if(b.k==='memory'){add(R(0),b,tok(f.line)+8,'Only this line of the index. Claude opens the note when it matters')}
  else if(b.k==='sysprompt')add(R(0),b,tok(f.body),'Part of the system prompt from launch');
  else if(b.k==='skill'||b.k==='command'){if(f.who!=='me')add(R(0,b===used?2:7),b,tok(nameOf(b)+String(f.desc||'').slice(0,1536))+6,'Only its name and description, so Claude knows it exists');
   if(b===used){if(f.fork)add([3],b,tok(f.body),'Runs in a helper, so its text stays out of this memory','helper');else{const t=tok(f.body),d=f.who==='me'?0:tok(nameOf(b)+(f.desc||''))+6;add(R(3,5),b,t+d,'Called, so its whole text is here now');add(R(6),b,Math.min(5000,t)+d,'A squeeze keeps the first 5,000 tokens of a skill that was used')}}}
  else if(b.k==='agent'){add(R(0),b,tok(b.n+(f.desc||''))+6,'Only its name and when to send it');if(b===helper)add([5],b,tok(f.body),'Its instructions, in its own memory','helper')}
  else if(b.k==='hook'){const e=EVENTS[f.event];if(!e)continue;const v=e[2]==='tool'?sc.tool:null;if(v!==null&&!matches(f.match,v))continue;add([e[1]],b,ran[b.id]?.add?tok(ran[b.id].add):0,ran[b.id]?.add?'It told Claude something, and that stays':'It runs outside Claude’s memory. Only what it says to Claude gets in','runs')}
  else if(b.k==='mcp')add(R(0),b,40,'Only the names of its tools. The details load when Claude reaches for one');
  else if(b.k==='implement'){const s=tok(JSON.stringify(schemaOf(b))+f.desc);add(R(0,3),b,8,'Only its name');add(R(4),b,8+s,'Claude reached for it, so how to call it is here')}
  else if(b.k==='workflow')add(R(0),b,tok(nameOf(b)+(f.desc||''))+6,'Only its name and description');
  else if(b.k==='piece')add([0],b,0,'A GHM piece. Most run as hooks, outside Claude’s memory','runs')}
 return at.map((l,m)=>({m,l,main:l.filter(x=>x.win==='main').reduce((a,x)=>a+x.tok,0)+l.filter(x=>x.win==='runs').reduce((a,x)=>a+x.tok,0),helper:l.filter(x=>x.win==='helper').reduce((a,x)=>a+x.tok,0)}))}
const never={permission:'Claude Code obeys it. Claude never reads it',setting:'Claude Code obeys it. Claude never reads it',env:'Claude Code obeys it. Claude never reads it',worktree:'Used when a copy of the project is made',statusline:'Only you see it',theme:'Only you see it',keys:'Only you use it',lsp:'Adds errors after an edit, and answers when asked',monitor:'Each new line it prints goes to Claude',loop:'Read when you type /loop',flow:'GHM hands Claude one block at a time',project:'Lives in the Claude app, not Claude Code',prompt:'You paste it yourself',api:'Your own app sends it',file:'Claude reads it if something points to it',plugin:'The box. What is inside loads by its own rules',stack:'The box. What is inside loads by its own rules',preset:'The box. What is inside loads by its own rules'};

/* ---------- permission verdicts ---------- */
const parts=c=>String(c).split(/\s*(?:&&|\|\||;|\||\n)\s*/).filter(Boolean);
function ruleHits(rule,tool,arg){const m=String(rule).match(/^([^(]+)(?:\((.*)\))?$/s);if(!m)return false;const[,t,s]=m;const same=/\*/.test(t)?new RegExp('^'+t.replace(/[.+?^${}()|[\]\\]/g,'\\$&').replace(/\*/g,'.*')+'$').test(tool):t===tool||t==='Edit'&&['Write','NotebookEdit'].includes(tool);if(!same)return false;if(s===undefined||s==='*')return true;
 if(tool==='Bash'||tool==='PowerShell'){const p=s.replace(/:\*$/,' *'),lone=/^[^*]* \*$/.test(p),re=new RegExp('^'+p.replace(/[.+?^${}()|[\]\\]/g,'\\$&').replace(/\*/g,'[\\s\\S]*')+'$');return x=>re.test(x)||lone&&x===p.slice(0,-2)}
 if(tool==='WebFetch'){const d=s.replace(/^domain:/,'');let h=arg;try{h=new URL(arg).hostname}catch(e){}return d.startsWith('*.')?h.endsWith(d.slice(1)):h===d}
 if(['Read','Edit','Write','NotebookEdit'].includes(tool)){const g=s.replace(/^\.?\//,''),a=String(arg).replace(/^\.?\//,'');return globRe(g).test(a)||!g.includes('/')&&globRe('**/'+g).test(a)||globRe(g.replace(/\/$/,'')+'/**').test(a)}
 return s===arg}
function verdict(build,tool,arg){const R={deny:[],ask:[],allow:[]};walk(build.blocks,b=>{if(b.k==='permission')for(const k in R)(b.f[k]||[]).forEach(r=>R[k].push([r,b.id]))});const bash=tool==='Bash'||tool==='PowerShell',cs=bash?parts(arg):[arg],hit=(r,c)=>{const h=ruleHits(r,tool,c);return typeof h==='function'?h(c):h};
 for(const k of['deny','ask'])for(const[r,id]of R[k])if(cs.some(c=>hit(r,c)))return{v:k,rule:r,id};
 const by=cs.map(c=>R.allow.find(([r])=>hit(r,c)));if(cs.length&&by.every(Boolean))return{v:'allow',rule:by[0][0],id:by[0][1]};return{v:'none'}}

/* ---------- what is wrong ---------- */
const SECRET=/\b(?:sk-ant-[\w-]{10,}|sk-[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|xox[baprs]-[\w-]{10,}|AKIA[0-9A-Z]{16}|AIza[\w-]{30,})/;
function problems(build){const P=[],say=(b,lvl,t,fix)=>P.push({id:b?.id,lvl,t,...(fix?{fix}:{})}),seen={},all=[];walk(build.blocks,(b,up)=>all.push([b,up]));
 const agents=new Set(['Explore','Plan','general-purpose',...all.filter(([b])=>b.k==='agent').map(([b])=>nameOf(b))]);
 for(const[b,up]of all){const f=b.f,K=KINDS[b.k],plug=up.find(x=>x.k==='plugin'),inAgent=up.find(x=>x.k==='agent');
  if(up.length&&!fits(b.k,up.at(-1).k))say(b,'stop',`A ${K.n.toLowerCase()} can’t work inside a ${KINDS[up.at(-1).k].n.toLowerCase()}.`,{l:'Take it out',out:1});
  if(!up.length&&K.in)say(b,'stop',`A ${K.n.toLowerCase()} only works inside a ${KINDS[K.in[0]].n.toLowerCase()}.`,{l:`Put it in a ${KINDS[K.in[0]].n.toLowerCase()}`,wrap:K.in[0]});
  if(K.slug||K.tool){const key=[b.k==='command'?'skill':b.k,plug?.id||'',f.where==='user'?'u':'',nameOf(b)].join('/');if(!['step'].includes(b.k)){if(seen[key])say(b,'stop',`Two parts are both called ${nameOf(b)}. Only one would work.`,{l:'Rename this one',name:b.n+'-2'});seen[key]=1}}
  if(SECRET.test(JSON.stringify(f)))say(b,'stop','There is a real-looking key in here. Files like these get shared. Use a variable such as ${API_KEY} instead.');
  if('body'in f&&!String(f.body||'').trim()&&b.k!=='file')say(b,'stop','It is empty.');
  switch(b.k){
  case'claudemd':{if(/^- (What it is|How to run it|How to test it): *$/m.test(f.body))say(b,'warn','The first lines still have blanks to fill in.');const n=String(f.body||'').split('\n').length;if(n>200)say(b,'warn',`${n} lines. Past 200, Claude follows it less well. Move the parts that matter only sometimes into rules or skills.`);if(f.where==='agents'&&all.some(([x])=>x.k==='claudemd'&&['project','local'].includes(x.f.where)))say(b,'warn','Claude Code skips AGENTS.md when there is a CLAUDE.md. Put @AGENTS.md on a line of the CLAUDE.md to have both.');
   if(f.where==='folder'&&!f.dir)say(b,'stop','Which folder?');const m=String(f.body||'').match(/^.*\b(?:never|always|do not ever|must not)\b.*$/im);if(m&&!all.some(([x])=>x.k==='hook'||x.k==='permission'))say(b,'tip',`“${m[0].trim().replace(/^[-*#\s]+/,'').slice(0,70)}” is a request. Claude can miss it. A hook or a permission makes sure.`,{l:'Add a permission',add:'permission'});break}
  case'rule':if((f.paths||[]).some(p=>/^\//.test(p)))say(b,'warn','File patterns start from the project folder, so leave out the first slash.',{l:'Fix it',set:{paths:f.paths.map(p=>p.replace(/^\/+/,''))}});break;
  case'style':if(f.on&&all.filter(([x])=>x.k==='style'&&x.f.on).length>1)say(b,'warn','Two voices are turned on. Only the last one speaks.',{l:'Turn this one off',set:{on:false}});break;
  case'skill':case'command':if(!f.desc)say(b,f.who==='me'?'tip':'stop',f.who==='me'?'A line about it helps you find it in the / menu.':'Without a description Claude can’t tell when to use it.');else{if(f.desc.length>1536)say(b,'warn',`Claude is shown the first 1,536 letters of the description. This one has ${f.desc.length}.`);if(b.k==='skill'&&f.who!=='me'&&!/\b(use|when|for|if|before|after)\b/i.test(f.desc))say(b,'tip','Say when to use it, not only what it does. That sentence is all Claude goes by.')}
   if(/\b(deploy|publish|delete|git push)\b/i.test(f.body||'')&&f.who!=='me'&&f.who!=='claude')say(b,'tip','It does something hard to take back, and Claude can start it by itself.',{l:'Only I can start it',set:{who:'me'}});if(b.k==='skill'&&String(f.body||'').split('\n').length>500)say(b,'warn','Over 500 lines. Move the details to extra files beside it, so they load only when needed.');if(inAgent&&f.who==='me')say(b,'stop','A helper can’t be given a skill that only you may start.',{l:'Let both start it',set:{who:''}});if(f.agent&&f.fork&&!agents.has(f.agent))say(b,'warn',`There is no helper called ${f.agent} in this build.`);break;
  case'agent':if(!f.desc)say(b,'stop','Without a description Claude Code skips this helper.');if(plug&&((b.kids||[]).some(x=>x.k==='hook'||x.k==='mcp')||f.mode))say(b,'warn','Inside a plugin, Claude Code ignores a helper’s own hooks, connections and permission mode.');if((f.ban||'').includes('('))say(b,'tip','A banned tool goes entirely, whatever is in the brackets.');break;
  case'hook':{const e=EVENTS[f.event];if(!e){say(b,'stop','Pick when it runs.');break}
   if(/^mcp__[\w-]+$/.test(f.match||'')&&!/__.+__/.test(f.match))say(b,'stop',`“${f.match}” matches no tool. Every tool of a server needs .* at the end.`,{l:'Add it',set:{match:f.match+'__.*'}});
   if(f.iff&&!['PreToolUse','PostToolUse','PostToolUseFailure','PermissionRequest','PermissionDenied','PreSkillShellCommand'].includes(f.event))say(b,'stop','With “only when the call looks like” filled in, a hook at this moment never runs.',{l:'Clear it',set:{iff:''}});
   if(f.how==='command'){if(!String(f.script||'').trim())say(b,'stop','There is no script.');const s=String(f.script||'');if(/exit\(\s*1\s*\)|\bexit 1\b/.test(s)&&!/exit\(\s*2\s*\)|\bexit 2\b|permissionDecision|"decision"/.test(s)&&e[4])say(b,'warn','Exit 1 does not stop anything. Only exit 2 does.',{l:'Change it to 2',set:{script:s.replace(/exit\(\s*1\s*\)/g,'exit(2)').replace(/\bexit 1\b/g,'exit 2')}});if(!e[4]&&/exit\(\s*2\s*\)|\bexit 2\b/.test(s)&&!['PostToolUse','PostToolUseFailure'].includes(f.event))say(b,'warn',`At this moment nothing can be stopped any more. Exit 2 only shows the message.`);
    if(f.event==='Stop'&&/exit\(\s*2\s*\)|"block"/.test(s)&&!/stop_hook_active/.test(s))say(b,'warn','This can send Claude back for ever. Let it go when event["stop_hook_active"] is true.');if(f.bg&&e[4])say(b,'warn','In the background it can’t stop anything.')}
   if(['prompt','agent'].includes(f.how)&&!f.prompt)say(b,'stop','What should it judge?');if(f.how==='http'&&!/^https?:\/\//.test(f.url||''))say(b,'stop','It needs a web address.');if(f.how==='mcp_tool'&&(!f.server||!f.tool))say(b,'stop','Which connection, and which of its tools?');break}
  case'implement':{if(!f.desc)say(b,'stop','Without a description Claude can’t tell what it is for.');if(!/\breturn\b/.test(f.body||''))say(b,'stop','It never returns anything, so Claude would get nothing back.');const bad=(f.params||[]).find(p=>p.n&&!/^[A-Za-z_]\w*$/.test(p.n));if(bad)say(b,'stop',`“${bad.n}” can’t be a name. Use letters, digits and _.`);break}
  case'mcp':if(['workspace','claude-in-chrome','computer-use'].includes(nameOf(b)))say(b,'stop',`Claude Code keeps the name ${nameOf(b)} for itself.`,{l:'Rename it',name:'my-'+nameOf(b)});if(f.type==='stdio'?!f.cmd:!/^(https?:\/\/|\$\{)/.test(f.url||''))say(b,'stop',f.type==='stdio'?'Which program should it start?':'It needs a web address.');if(/example\.com/.test(f.url||''))say(b,'warn','example.com is a stand-in. Put in the real address.');if(/^http:\/\/(?!localhost|127\.)/.test(f.url||''))say(b,'warn','This address is not encrypted.');break;
  case'lsp':case'monitor':if(!plug)say(b,'stop',`${K.n} only works inside a plugin.`,{l:'Put it in a plugin',wrap:'plugin'});if(!f.cmd)say(b,'stop','Which program should it start?');break;
  case'workflow':{const S=(b.kids||[]).filter(x=>!x.off);if(!S.length)say(b,'stop','It has no steps yet.',{l:'Add a step',into:'step'});if(!f.desc)say(b,'stop','It needs a line that says what it does.');S.forEach((s,i)=>{if(s.f.how==='each'&&i&&!(S[i-1].f.how==='one'&&S[i-1].f.gives==='list')&&S[i-1].f.how!=='panel'&&S[i-1].f.how!=='each')say(s,'warn','The step before hands on words, not a list, so there is only one thing to work on.',{l:'Make it hand on a list',other:S[i-1].id,set:{gives:'list',how:'one'}})});break}
  case'step':if(f.agent&&!agents.has(f.agent))say(b,'warn',`There is no helper called ${f.agent} in this build. If you don’t have one, the step fails.`);break;
  case'flow':{const S=(b.kids||[]).filter(x=>!x.off);if(!S.length)say(b,'stop','It has no work blocks yet.',{l:'Add a work block',into:'workblock'});for(let i=0;i<S.length;i++)if(S[i].f.rep&&!S[i-1]?.f.rep){const r=[];while(i<S.length&&S[i].f.rep)r.push(S[i++]);if(!r.some(s=>s.k==='ghmblock'||s.f.kind==='decide'))say(b,'stop','The repeat never ends: nothing in it decides pass or fail.',{l:'Make its last block decide',other:r.at(-1).id,set:{kind:'decide'}})}break}
  case'workblock':if(!f.does)say(b,'stop','Say in one line what it does.');break;case'ghmblock':case'piece':if(!f.ref)say(b,'stop','Pick which one.');break;
  case'permission':for(const r of f.allow||[]){if((f.deny||[]).includes(r))say(b,'warn',`${r} is both allowed and banned. The ban wins.`);if(/^(Bash|\*|Bash\(\*\))$/.test(r))say(b,'warn',`${r} lets Claude run any command without asking.`)}if((f.deny||[]).some(r=>/^Read\(.*\.env/.test(r))&&(f.allow||[]).some(r=>/^Bash\((cat|\*)/.test(r)))say(b,'tip','Reading .env is banned, but a shell command could still print it.');break;
  case'setting':if(f.key==='permissions.defaultMode'&&['auto','bypassPermissions'].includes(f.val)&&f.where!=='user')say(b,'stop','Claude Code only takes this value from your own settings for all projects.',{l:'Move it there',set:{where:'user'}});break;
  case'keys':break;case'theme':{const bad=Object.entries(f.colors||{}).find(([,v])=>!/^(#[0-9a-f]{3,8}|rgb\(|ansi)/i.test(v));if(bad)say(b,'warn',`“${bad[1]}” is not a colour.`);break}
  case'preset':{let other=0,ps=0;walk(b.kids||[],x=>{if(x.k==='piece')ps++;else if(!['env','setting','stack'].includes(x.k))other++});if(!ps)say(b,'tip','It has no GHM pieces yet. A preset is mostly those.',{l:'Add a GHM piece',into:'piece'});if(other)say(b,'tip',`GHM’s preset file holds pieces, limits and steps. The other ${other} part${other>1?'s':''} in it go next to it as normal files.`);break}
  case'plugin':if(!(b.kids||[]).length)say(b,'tip','It is empty. Drop skills, helpers, hooks or tools into it.');break;case'stack':if(!(b.kids||[]).length)say(b,'tip','It is empty. Drop any parts into it.');break;
  case'api':if(!f.user)say(b,'stop','It has no message.');break;case'file':if(!f.path)say(b,'stop','Where should it go?');break}}
 for(const[p,,id]of files(build).clash)if(!P.some(x=>x.id===id&&x.lvl==='stop'))say({id},'stop',/[/]/.test(p)?`Two parts write different things to ${p}.`:`Two parts set ${p} to different things. The last one wins.`);
 const o={stop:0,warn:1,tip:2};return P.sort((a,b)=>o[a.lvl]-o[b.lvl])}

/* ---------- turning one kind into another, keeping the words ---------- */
const TURN={claudemd:['rule','skill','style','project'],rule:['claudemd','skill','agent'],skill:['command','agent','rule','claudemd','workblock'],command:['skill','agent','prompt'],agent:['skill','step'],style:['claudemd','project'],memory:['claudemd','rule'],prompt:['command','skill'],project:['claudemd','style'],step:['workblock','agent'],workblock:['step','skill'],stack:['plugin','preset'],preset:['stack'],plugin:['stack'],sysprompt:['style','claudemd'],loop:['command']};
function turn(b,k){const f=b.f,keep={};for(const x of['where','body','desc','paths','tools','model','agent'])if(f[x]!==undefined&&KINDS[k].fs.some(q=>q.k===x))keep[x]=f[x];if(keep.where&&!KINDS[k].fs.find(q=>q.k==='where').o.some(o=>o[0]===keep.where))keep.where='project';if(k==='workblock')keep.does=f.desc||b.n;if(k==='step'&&f.does)keep.body=f.body;if((k==='skill'||k==='agent'||k==='command')&&!f.desc)keep.desc=f.line||f.does||(k==='command'?b.n:`${b.n}. Use when `);if(k==='rule'&&!f.paths)keep.paths=[];
 return{...b,k,f:{...clone(START[k]),...keep},...(KINDS[k].kids?{kids:(b.kids||[]).filter(x=>fits(x.k,k))}:{kids:undefined})}}

/* ---------- reading files back into parts ---------- */
function unfront(t){t=String(t).replace(/^\uFEFF/,'').replace(/\r\n/g,'\n');const m=t.match(/^---\n([\s\S]*?)\n---\n?([\s\S]*)$/);if(!m)return[{},t.trim()+'\n'];const o={};let key=null;const val=v=>{v=v.trim();if(/^[[{"]/.test(v))try{return JSON.parse(v)}catch(e){if(v[0]==='[')return v.slice(1,-1).split(',').map(x=>x.trim().replace(/^['"]|['"]$/g,'')).filter(Boolean)}if(/^'.*'$/.test(v))return v.slice(1,-1).replace(/''/g,"'");return/^(true|yes|on)$/i.test(v)?true:/^(false|no|off)$/i.test(v)?false:v};let block=0;
 for(const l of m[1].split('\n')){const kv=l.match(/^([\w-]+):\s*(.*)$/);if(kv){key=kv[1];block=/^[|>][+-]?$/.test(kv[2])?1:0;o[key]=block||!kv[2]?'':val(kv[2])}else if(key&&/^\s+-\s+/.test(l)&&!block){if(!Array.isArray(o[key]))o[key]=[];o[key].push(val(l.replace(/^\s+-\s+/,'')))}else if(key&&/^\s+\S/.test(l)&&typeof o[key]==='string')o[key]=(o[key]+' '+l.trim()).trim()}return[o,m[2].trim()+'\n']}
const words=v=>Array.isArray(v)?v.join(', '):v===undefined?'':String(v),many=v=>Array.isArray(v)?v:v?String(v).split(',').map(x=>x.trim()):[];
function read(list){const out=[],left=[],by=Object.fromEntries(list.map(x=>[x.p.replace(/\\/g,'/'),x.t])),used=new Set(),take=p=>{const k=Object.keys(by).find(q=>q===p||q.endsWith('/'+p));if(k)used.add(k);return k?by[k]:undefined};
 const P=Object.keys(by).sort(),nm=p=>p.split('/').pop().replace(/\.[^.]+$/,''),u=p=>/^~|(^|\/)home\/\.claude\//.test(p)?'user':'project';
 for(const p of P){const t=by[p],b=p.split('/').pop();if(used.has(p))continue;let m;
  if(m=p.match(/(?:^|\/)skills\/([^/]+)\/SKILL\.md$/)||b==='SKILL.md'&&[0,nm(p.replace(/\/SKILL\.md$/,''))]){const[o,body]=unfront(t),dir=p.slice(0,-8);out.push(make('skill',o.name||m[1],{where:u(p),desc:words(o.description)+(o.when_to_use?' '+o.when_to_use:''),body,hint:words(o['argument-hint']),who:o['disable-model-invocation']===true?'me':o['user-invocable']===false?'claude':'',tools:words(o['allowed-tools']),paths:many(o.paths),fork:o.context==='fork',agent:words(o.agent),model:words(o.model),effort:words(o.effort),files:P.filter(q=>q!==p&&q.startsWith(dir)).map(q=>{used.add(q);return{p:q.slice(dir.length),t:by[q]}})}))}
  else if(/(^|\/)commands\/.+\.md$/.test(p)){const[o,body]=unfront(t);out.push(make('command',nm(p),{where:u(p),desc:words(o.description),hint:words(o['argument-hint']),body}))}
  else if(/(^|\/)agents\/.+\.md$/.test(p)){const[o,body]=unfront(t);out.push(make('agent',o.name||nm(p),{where:u(p),desc:words(o.description),body,tools:words(o.tools),ban:words(o.disallowedTools),model:words(o.model),effort:words(o.effort),mode:words(o.permissionMode),turns:o.maxTurns||'',memory:words(o.memory),omit:o.omitClaudeMd===true,tree:o.isolation==='worktree',color:words(o.color)}))}
  else if(/(^|\/)rules\/.+\.md$/.test(p)){const[o,body]=unfront(t);out.push(make('rule',nm(p),{where:u(p),paths:many(o.paths),body}))}
  else if(/(^|\/)output-styles\/.+\.md$/.test(p)){const[o,body]=unfront(t);out.push(make('style',o.name||nm(p),{where:u(p),desc:words(o.description),keep:o['keep-coding-instructions']===true,on:false,body}))}
  else if(b==='CLAUDE.md'||b==='CLAUDE.local.md'||b==='AGENTS.md'){const d=p.replace(/^~\//,'').split('/').slice(0,-1).filter(x=>x!=='.claude'&&x!=='.').join('/');out.push(make('claudemd',b==='AGENTS.md'?'AGENTS.md':d&&u(p)!=='user'?`Instructions for ${d}`:'Project instructions',{where:b==='AGENTS.md'?'agents':b==='CLAUDE.local.md'?'local':u(p)==='user'?'user':d?'folder':'project',dir:d,body:t}))}
  else if(b==='loop.md')out.push(make('loop','loop',{where:u(p),body:t}));
  else if(/^settings(\.local)?\.json$/.test(b)||b==='hooks.json'){let o;try{o=JSON.parse(t)}catch(e){left.push([p,'It is not valid JSON']);continue}const w=/local/.test(b)?'local':u(p);
   for(const[ev,gs]of Object.entries(o.hooks||{}))for(const g of gs||[])for(const h of g.hooks||[]){const cmd=[h.command,...(h.args||[])].filter(Boolean).join(' '),sp=cmd.match(/([\w./${}~-]+\.(py|js|mjs|sh))/)?.[1],sn=sp?.split('/').pop(),src=sn&&take(sn);out.push(make('hook',sn?nm(sn):`${ev}-hook`,{event:ev,match:g.matcher||'',how:h.type||'command',where:w,run:/\.js|\.mjs/.test(sn||'')?'node':/\.sh/.test(sn||'')?'bash':/python3/.test(cmd)?'python3':sn?'python':'bash',script:src??(h.type==='command'?`${sn?'# The script was not among the files you opened. This runs it where it is.\n':''}${cmd}\n`:''),...(h.type==='command'&&src===undefined?{run:'bash'}:{}),prompt:h.prompt||'',url:h.url||'',server:h.server||'',tool:h.tool||'',input:h.input||{},iff:h.if||'',secs:h.timeout||'',bg:!!h.async,fail:h.onFailure||'',status:h.statusMessage||''}))}
   const pr=o.permissions||{};if(['allow','ask','deny'].some(k=>pr[k]?.length))out.push(make('permission','Permissions',{where:w,allow:pr.allow||[],ask:pr.ask||[],deny:pr.deny||[]}));if(o.env&&Object.keys(o.env).length)out.push(make('env','Environment',{where:w,vars:o.env}));
   const sl=o.statusLine?.command,sf=sl?.match(/([\w.-]+\.(py|js|sh))/)?.[1],sc=sf&&take(sf);if(sc)out.push(make('statusline','status',{where:u(p),run:/\.js/.test(sf)?'node':/\.sh/.test(sf)?'bash':'python',script:sc}));
   for(const[k,v]of Object.entries(o)){if(['hooks','env','$schema','statusLine','description'].includes(k)&&!(k==='statusLine'&&!sc))continue;if(k==='permissions'){for(const[q,z]of Object.entries(v))if(!['allow','ask','deny'].includes(q))out.push(make('setting',`permissions.${q}`,{where:w,key:`permissions.${q}`,val:z}));continue}out.push(make('setting',k,{where:w,key:k,val:v}))}}
  else if(b==='.mcp.json'){let o;try{o=JSON.parse(t)}catch(e){left.push([p,'It is not valid JSON']);continue}for(const[n,s]of Object.entries(o.mcpServers||o))out.push(make('mcp',n,{type:s.type||(s.command?'stdio':'http'),url:s.url||'',headers:s.headers||{},cmd:s.command||'',args:s.args||[],env:s.env||{}}))}
  else if(b==='.worktreeinclude')out.push(make('worktree','Copy list',{paths:t.split('\n').filter(x=>x.trim())}));
  else if(b==='keybindings.json'){try{for(const x of JSON.parse(t).bindings||[])out.push(make('keys',x.context,{ctx:x.context,keys:Object.fromEntries(Object.entries(x.bindings).map(([k,v])=>[k,v===null?'null':typeof v==='string'?v:JSON.stringify(v)]))}))}catch(e){left.push([p,'It is not valid JSON'])}}
  else if(/(^|\/)hooks\/.+\.(py|js|sh)$/.test(p)||/^(server|tool_\w+)\.py$/.test(b))left.push([p,'No setting starts it here']);
  else if(t.length<200000)out.push(make('file',b,{path:p.replace(/^~\//,''),body:t}));else left.push([p,'Too big'])}
 return{blocks:out.filter(b=>!(b.k==='file'&&used.has(b.f.path))),left:left.filter(([p])=>!used.has(p))}}

/* ---------- ready-made builds ---------- */
const S=(...a)=>make(...a);
const READY=[
 {n:'Nothing slips out',d:'Keys, force pushes and the main branch are safe, whatever Claude decides.',go:()=>[S('permission','Hands off',{allow:['Bash(git status *)','Bash(git diff *)','Bash(npm test *)'],ask:['Bash(git push *)'],deny:['Read(./.env)','Read(./.env.*)','Bash(rm -rf *)']}),S('hook','no-force-push'),S('hook','no-keys-in-files',{match:'Edit|Write',script:`import json, re, sys

event = json.load(sys.stdin)
given = event.get("tool_input", {})
text = given.get("content") or given.get("new_string") or ""
key = re.search(r"\\b(sk-ant-[\\w-]{10,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})", text)

if key:
    print(f"Blocked: a real-looking key ({key.group(0)[:7]}...) would be saved. Read it from the environment instead.", file=sys.stderr)
    sys.exit(2)
sys.exit(0)
`}),S('claudemd','Project instructions',{body:'# How to work here\n\n- Make a new branch for every change.\n- Keys come from the environment. The names are in .env.example.\n'})]},
 {n:'A second pair of eyes',d:'A helper reviews each change, and Claude can’t finish while the tests fail.',go:()=>[S('agent','reviewer',{},[S('skill','what-breaks',{desc:'How to look for bugs in a change. Use when reviewing code.',body:'Look in this order:\n1. What happens with nothing, one, and very many?\n2. What if the call fails halfway?\n3. Who else calls this, and do they still get what they expect?\n4. Is there a test that would fail without the change?\n'})]),S('hook','tests-before-done',{event:'Stop',match:'',script:`import json, subprocess, sys

event = json.load(sys.stdin)
if event.get("stop_hook_active"):
    sys.exit(0)  # it was sent back once already

run = subprocess.run("npm test", shell=True, capture_output=True, text=True)
if run.returncode:
    print("The tests fail. Fix them before you finish:\\n" + (run.stdout + run.stderr)[-1500:], file=sys.stderr)
    sys.exit(2)
`}),S('command','review',{desc:'Send the reviewer over what changed',body:'Send the reviewer helper over `git diff $ARGUMENTS`. Fix what it finds, then send it once more.\n'})]},
 {n:'Many hands',d:'One workflow: list the files, one helper each, then one answer that was checked.',go:()=>[S('workflow','audit-files',{desc:'Looks at every file for one kind of problem and checks each finding'},[S('step','List the files',{gives:'list',body:'List the files that matter for this: {goal}\nPaths only, at most 12.'}),S('step','Look at each',{how:'each',agent:'close-reader',body:'Read {item} with this in mind: {goal}\nReport each problem with its line and how to make it happen. If there is none, say none.'}),S('step','Doubt it',{how:'panel',n:2,body:'Try to prove each of these findings wrong. Keep only what survives.'}),S('step','Write it up',{body:'Write one short list, worst first, for someone who has not seen any of this.'})]),S('agent','close-reader',{desc:'Reads one file closely and reports. Use for a single file when the whole file matters.',body:'You read one file and report on it. Quote the line for every claim. Never guess at what you did not read.\n',tools:'Read, Grep',model:'sonnet'})]},
 {n:'New tools for Claude',d:'Two implements: count words, and work out dates. No more guessing.',go:()=>[S('implement','word_count'),S('implement','days_between',{desc:'Counts the days between two dates. Use it for any question about how long until or since.',params:[{n:'start',t:'string',d:'First day, like 2027-01-31',r:true},{n:'end',t:'string',d:'Last day, like 2027-03-01',r:true}],body:'from datetime import date\ndays = (date.fromisoformat(args["end"]) - date.fromisoformat(args["start"])).days\nreturn f"{days} days"\n'}),S('rule','use-the-tools',{paths:[],body:'- For a word count or a number of days, call the tool. Never work it out in your head.\n'})]},
 {n:'GHM, my way',d:'A preset and a flow for GithubMaster, made of its own pieces and your work blocks.',go:()=>[S('preset','calm-and-lean',{desc:'Everyday work: nothing irreversible, short output',steps:['Read the files the job touches.','Make the change, then run the check.','End with what was done, which files, what is open.']},[S('piece','deny.base',{ref:'deny.base'}),S('piece','trim.pointer',{ref:'trim.pointer'}),S('piece','compact.window',{ref:'compact.window'}),S('env','Limits',{vars:{BASH_MAX_OUTPUT_LENGTH:'12000',MAX_MCP_OUTPUT_TOKENS:'8000'}})]),S('flow','careful-fix',{},[S('workblock','show-it-broken',{kind:'do',does:'Make the bug happen, with one command.',body:'Goal: {goal}. Find one command that shows the bug. Run it. Keep the command and what it printed in RED.md.',out:'RED.md',cost:1}),S('workblock','mend-it',{kind:'do',does:'Change as little as possible to make it right.',body:'Read RED.md. Fix the cause, not the symptom. Touch as few lines as you can.',in:'RED.md',out:'the change',cost:2,rep:true}),S('workblock','is-it-gone',{kind:'decide',does:'Run the command of RED.md again.',body:'Run the command in RED.md. Exit pass only if the bug is gone and nothing else broke. Else exit fail and say what you saw.',in:'RED.md',out:'GREEN.md',cost:1,rep:true})])]},
 {n:'One box to share',d:'A plugin with a skill, a helper and a hook. One install, any project.',go:()=>[S('plugin','writing-desk',{desc:'Plain writing: a skill, an editor and a check',author:''},[S('skill','plain-words',{desc:'Rewrites a text in everyday words. Use when asked to make something clearer, shorter or simpler.',body:'1. Say what the text is for, in one line.\n2. Put the main point first.\n3. Swap each hard word for one a neighbour would use.\n4. Cut what repeats.\n5. Read it once as the reader. Fix where you stumble.\n'}),S('agent','editor',{desc:'Reads a text as a first-time reader. Use before a text goes out.',body:'You are the reader, and you know nothing about this. Mark each place you had to read twice, and say why.\n',tools:'Read'}),S('hook','no-placeholders',{match:'Write',script:`import json, sys

text = json.load(sys.stdin).get("tool_input", {}).get("content", "")
if "lorem ipsum" in text.lower() or "TODO: write" in text:
    print("Blocked: there is still placeholder text in this file.", file=sys.stderr)
    sys.exit(2)
sys.exit(0)
`})])]}
];
return{GROUPS,KINDS,EVENTS,MOMENTS,SETKEYS,START,SCENE,BASE,READY,make,fresh,uid,clone,slug,nameOf,fits,walk,find,tok,files,hold,never,verdict,problems,TURN,turn,read,matches,inGlobs,schemaOf,toolFile,hookEntry,wfFile,SERVER,EXT}})();
if(typeof module!=='undefined')module.exports=SHOPK;
