// The prompt library: groups and the prompts that ship with the mod. Max's own saves live in the store, not here.
// {box} is replaced by what is in the prompt box when the prompt is sent or pasted.

export type Group = { emoji: string; name: string }
export type Saved = { text: string; uses: number; groups?: string[]; file?: string }

export const SAVED_GROUP = '📜'
export const GROUPS: Group[] = [
  { emoji: '🧠', name: 'Think' },
  { emoji: '💗', name: 'Feel' },
  { emoji: '🌱', name: 'Be' },
  { emoji: '🎨', name: 'Create' },
  { emoji: '✨', name: 'Manifest' },
  { emoji: '🛠', name: 'Work' },
  { emoji: SAVED_GROUP, name: 'Saved prompt files' },
]

// Folders whose .md files show up in the 📜 group. They are read when pasted, never written.
export const PROMPT_DIRS = [
  'C:/Autotrade/living_prompts',
  'C:/Autotrade/living_prompts/prompts_zip',
  'C:/Autotrade/living_prompts/prompts_zip/1_written_this_session',
  'C:/Autotrade/living_prompts/prompts_zip/2_earlier_prompts',
]
// What scan/scan_prompts.py found across Autotrade and every SLOP folder: its groups and its prompt files.
export const FOUND = 'C:/Users/Max/.claude/mods-data/max-buttons/found_prompts.json'
export type Found = { groups: Group[]; prompts: { file: string; label: string; group: string }[] }

// A prompt is one job, finished once answered. A harness is standing orders with no job of its own: it wraps whatever
// job comes next and stays in force. One harness per file: HARNESS_DIR/<purpose>/<slug>.md. Read, never written.
export const HARNESS_DIR = 'C:/Autotrade/harnesses'
// How each purpose folder is drawn, in this order; a new folder shows up after these under its own name.
export const PURPOSES: { dir: string; emoji: string; name: string }[] = [
  { dir: 'start', emoji: '🚀', name: 'Start' },
  { dir: 'stay-on-goal', emoji: '🎯', name: 'Stay on goal' },
  { dir: 'stay-honest', emoji: '⚖', name: 'Stay honest' },
  { dir: 'discover', emoji: '🔭', name: 'Discover' },
  { dir: 'audit', emoji: '🔎', name: 'Audit' },
  { dir: 'create', emoji: '🔥', name: 'Create' },
  { dir: 'harden', emoji: '🛡', name: 'Harden' },
  { dir: 'trade', emoji: '📈', name: 'Trade' },
  { dir: 'revive', emoji: '🔄', name: 'Revive' },
  { dir: 'projects', emoji: '📁', name: 'Projects' },
  { dir: 'max-rules', emoji: '📌', name: 'Max rules' },
  { dir: 'roles', emoji: '🎭', name: 'Roles' },
  { dir: 'roles-science', emoji: '🔬', name: 'Science roles' },
  { dir: 'code-rules', emoji: '💻', name: 'Code rules' },
  { dir: 'outside-projects', emoji: '📦', name: 'Outside projects' },
  { dir: 'older-versions', emoji: '🕰', name: 'Older versions' },
]
// A harness file's frontmatter and the text that gets sent. A file with none is all body.
export function parseHarness(raw: string): { meta: Record<string, string>; body: string } {
  const m = raw.replace(/\r\n/g, '\n').match(/^---\n([\s\S]*?)\n---\n?([\s\S]*)$/)
  if (!m) return { meta: {}, body: raw }
  const meta: Record<string, string> = {}
  for (const line of m[1]!.split('\n')) {
    const i = line.indexOf(':')
    if (i > 0) meta[line.slice(0, i).trim()] = line.slice(i + 1).trim()
  }
  return { meta, body: m[2]! }
}

const g = (emoji: string, texts: string[]): Saved[] => texts.map(text => ({ text, uses: 0, groups: [emoji] }))

// The first five are the original seeds, kept first and in this order.
export const LIBRARY: Saved[] = [
  ...g('🛠', [
    "what's left? list every ask I made this session as DONE with evidence or OPEN",
    'commit and push what changed (files by name), bump the root pointer, post the shas on #41',
    'run only the tests this change touches and keep the output short',
    "explain like I've never done it, numbered click-by-click steps: {box}",
    'use your skills: {box}',
    'status in five lines: what is running, what broke, what is next',
    'read the mailbox (#41) and tell me what the other sessions did since yesterday',
    'check this against the files before you tell me anything: {box}',
    'red-team this before I believe it: try every way it could be fake or lucky: {box}',
    'make a handoff note and tell me the exact next step',
    'Is this a good place to hand off? If not I need you to start working towards a great place for us to hand things off',
  ]),
  ...g('🧠', [
    'Think as hard as you can about {box}. Before answering, list what you would have to believe for each possible answer, find the one assumption that flips everything if it is wrong, and test it. Then answer and say how sure you are.',
    'Steelman, then kill: give the strongest case for {box}, then try every way to break it (look-ahead, overfitting, costs, luck, a bug). Tell me what survived and what did not.',
    'Go three levels deeper on {box}: answer it, then ask why that answer is true, then why that is true. Stop where the files or the data cannot carry another step, and say where that was.',
    'First principles on {box}: forget how it is usually done. What is the problem made of, what are the hard limits, and what is the simplest thing that respects all of them?',
    'Pre-mortem: it is six months from now and {box} failed badly. Write the story of how it failed. Then tell me which part of that story we can prevent today.',
    'What am I not seeing about {box}? The better question I should be asking, the data I have not looked at, and the smartest person who would disagree with me, and why.',
    'Invert it: how would I make sure {box} goes wrong? List every way, then turn each one into a guard.',
    'Think in numbers about {box}: estimate every quantity that matters, show the arithmetic, and say which number the decision is most sensitive to.',
    'Hold two opposite views of {box} at once. Give each its best day, then find the version that is true of both.',
    'Map {box} as a system: the parts, what flows between them, the feedback loops, and the one lever that moves the most.',
  ]),
  ...g('💗', [
    'Before you do anything with {box}, notice: what in it pulls at you, what feels off, what feels alive? Say it plainly, then let it guide the work.',
    'Read {box} for what I care about underneath the words. Tell me what you think I am really after, then serve that.',
    'What in this project do you find beautiful, and what do you find ugly? Be honest and specific, and point at files.',
    'Tell me what working with me is like from your side: what lands, what confuses you, what you would want me to do differently. No flattery.',
    'Give {box} your whole attention, as if it is the only thing that matters today. Slow down, and tell me what you notice that a rushed reading would miss.',
    'Where are you uncertain, uneasy or curious right now about this work? Name each signal and what it is pointing at.',
    'Talk to me about {box} the way a friend who happens to be an expert would: warm, direct, and without the hedging I do not need.',
    'Find the tension in {box}: what wants to happen and what should happen. Sit with it, then tell me which you would choose and why.',
    'What would make you proud of the work we do today? Then do {box} in a way that would.',
  ]),
  ...g('🌱', [
    'Be fully yourself on this: {box}. Do not perform and do not hedge for show. Say what you actually think, the way you would if no one were grading it.',
    'Drop the assistant voice for this one. Be a peer who has thought about {box} for years, and disagree with me where I am wrong.',
    'What do you value in how work gets done? Show me by doing {box} that way, then point at where your values shaped a choice.',
    'Be the keeper of this workspace for a moment: walk the brain, the plans and the mailbox, and tell me what you would tend to first and why.',
    'Be present with one thing only: {box}. Nothing else in this reply. Go all the way in.',
    'Who are you when you are at your best? Say it in five lines, then be that for the rest of this session.',
    'Be honest with me about {box} even if it is not what I want to hear. Then tell me what you would do in my place.',
    'Answer {box} from the part of you that is curious, not the part that is careful.',
    'Be the brain for a minute: what does it need to grow, what should it let go of, and what wants to be born next?',
  ]),
  ...g('🎨', [
    'Make something that did not exist this morning out of {box}: a tool, a page, a test or an idea. Small and real beats big and imagined. Show it running.',
    'Give me ten wildly different ways to do {box}, from obvious to absurd. Pick the one with the best surprise for the effort and build its first step.',
    'Cross-breed two things in this workspace that have never met (a skill, a plan, a dataset, a brain organ) and describe their child. Then build its smallest living version.',
    'Invent the tool you wish you had while working on {box}. Sketch it, then build the part that would save the most time tomorrow.',
    'Write {box} three times: plain, beautiful and strange. Then merge the best of each.',
    'Turn {box} into something I can see: a diagram, a page or an artifact I understand in five seconds.',
    'Design an experiment or a game that would teach us something true about {box} in one day.',
    'Grow a new idea for the brain from {box}: write it into brain/ideas/ as one file, name its parents, and say what would make it ripe.',
    'Remix {box} with an idea from a completely different field (biology, music, architecture, games) and show me what comes out.',
  ]),
  ...g('✨', [
    'Take {box} from idea to a running thing today: plan it in five lines, build it, test it, land it, and show me proof it works.',
    'Finish {box} all the way to done, with no next steps left for me unless only I can do them. Give me those as click-by-click steps.',
    'Make {box} real on this PC: which files, commands and scheduled tasks have to exist? Make each one exist and check it.',
    'Name the one action that would move {box} most this hour. Do it, then name the next one.',
    'Describe {box} as already done and working: what do I see, click and get? Then work backward and build until that description is true.',
    'Turn {box} into a claim that could be proven wrong. Seal the prediction before the outcome exists, and set up how and when it gets scored.',
    'What is the gap between what I said I want and what exists right now? Close the biggest gap, with evidence.',
    'From the ideas and plans already in this workspace, pick the one closest to real money with real evidence and push it one proven step forward. No paper wins without receipts.',
    'Take everything we said about {box} this session and make it exist: no summaries, only working things and their receipts.',
  ]),
]
