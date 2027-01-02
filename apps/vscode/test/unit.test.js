// Unit tests for the GithubMaster extension: CLI discovery and running, JSON normalizing, shell quoting, status
// bar words, the usage page, and a load check of every module against the vscode stub. Run with node --test.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const path = require('path');
const { install } = require('./vscodeStub');

install();

const { vscCliCandidates, vscResolveCli, vscRunApi, vscRunText, GHM_SCRIPT } = require('../src/vscCli');
const {
  vscNormalizeStatus,
  vscNormalizeStacks,
  vscNormalizePrograms,
  vscNormalizePlan,
  vscNormalizeUsage,
  vscIsoWeekLabel,
  vscPathKey,
} = require('../src/vscData');
const {
  vscOneLineInstall,
  vscQuoteArg,
  vscCommandLine,
  vscJoinSteps,
  vscGhmLine,
  vscFormatCount,
  vscPlural,
  vscBarView,
} = require('../src/vscText');
const { vscUsageHtml, vscUsageBarsSvg } = require('../src/vscUsageView');

// A fake machine: files that exist, a PATH, GHM_HOME, the home folder and the platform.
function fakeDeps({ files = [], env = {}, platform = 'linux', home = '/home/u' } = {}) {
  const set = new Set(files);
  return {
    env: { PATH: '/usr/bin:/py', ...env },
    platform,
    home,
    isFile: (p) => set.has(p),
  };
}

test('a setting that names a file is used as it is', () => {
  const deps = fakeDeps({ files: ['/opt/ghm'] });
  const cli = vscResolveCli('/opt/ghm', deps);
  assert.deepEqual(cli, { label: 'the githubmaster.command setting', exe: '/opt/ghm', args: [] });
});

test('a setting string with spaces is a program and its arguments', () => {
  const cli = vscResolveCli('py -3', fakeDeps());
  assert.equal(cli.exe, 'py');
  assert.deepEqual(cli.args, ['-3']);
});

test('a setting array is the program then its arguments', () => {
  const cli = vscResolveCli(['python3', '/x y/ghmGHM.py'], fakeDeps());
  assert.equal(cli.exe, 'python3');
  assert.deepEqual(cli.args, ['/x y/ghmGHM.py']);
});

test('ghm on the PATH is found when the setting is empty', () => {
  const cli = vscResolveCli('', fakeDeps({ files: ['/usr/bin/ghm'] }));
  assert.equal(cli.exe, '/usr/bin/ghm');
  assert.deepEqual(cli.args, []);
});

test('GHM_HOME falls back to loadout/ghmGHM.py run by python3', () => {
  const script = path.join('/gh', GHM_SCRIPT);
  const cli = vscResolveCli('', fakeDeps({ env: { GHM_HOME: '/gh' }, files: [script, '/usr/bin/python3'] }));
  assert.equal(cli.exe, '/usr/bin/python3');
  assert.deepEqual(cli.args, [script]);
});

test('the home folder fallback tries python, then py -3, on Windows', () => {
  const script = path.join('/h', '.githubmaster', 'home', GHM_SCRIPT);
  const cli = vscResolveCli('', fakeDeps({ platform: 'win32', home: '/h', files: [script, '/py/py.exe'] }));
  assert.equal(cli.exe, '/py/py.exe');
  assert.deepEqual(cli.args, ['-3', script]);
});

test('every candidate is listed in order: setting, PATH, GHM_HOME, home', () => {
  const gh = path.join('/gh', GHM_SCRIPT);
  const home = path.join('/h', '.githubmaster', 'home', GHM_SCRIPT);
  const list = vscCliCandidates('/opt/ghm', fakeDeps({
    env: { GHM_HOME: '/gh' },
    home: '/h',
    files: ['/opt/ghm', '/usr/bin/ghm', gh, home, '/usr/bin/python3'],
  }));
  assert.deepEqual(list.map((c) => c.label), [
    'the githubmaster.command setting',
    'ghm on the PATH',
    'GHM_HOME with python3',
    '~/.githubmaster/home with python3',
  ]);
});

test('nothing installed gives no command', () => {
  assert.equal(vscResolveCli('', fakeDeps()), null);
});

test('on Windows a .cmd file on the PATH does not count', () => {
  assert.equal(vscResolveCli('', fakeDeps({ platform: 'win32', files: ['/usr/bin/ghm.cmd'] })), null);
});

test('vscRunApi passes "api" and the arguments, and parses the JSON', async () => {
  const cli = { exe: process.execPath, args: ['-e', 'console.log(JSON.stringify({ args: process.argv.slice(1) }))'] };
  const data = await vscRunApi(cli, ['status', '/ws']);
  assert.deepEqual(data, { args: ['api', 'status', '/ws'] });
});

test('vscRunApi turns the CLI error document into a rejection', async () => {
  const cli = { exe: process.execPath, args: ['-e', 'console.log(JSON.stringify({ error: "nope" })); process.exit(1)'] };
  await assert.rejects(vscRunApi(cli, ['status', '/ws']), (err) => err.message === 'nope' && err.notFound === false);
});

test('vscRunApi says when the output is not JSON', async () => {
  const cli = { exe: process.execPath, args: ['-e', 'console.log("hello")'] };
  await assert.rejects(vscRunApi(cli, ['stacks']), /not JSON/);
});

test('vscRunApi marks a missing program as notFound', async () => {
  await assert.rejects(vscRunApi({ exe: '/no/such/ghm', args: [] }, ['stacks']), (err) => err.notFound === true);
});

test('vscRunText returns the exit code and the text', async () => {
  const cli = { exe: process.execPath, args: ['-e', 'process.stdout.write("hi"); process.exit(3)'] };
  const res = await vscRunText(cli, []);
  assert.equal(res.code, 3);
  assert.equal(res.stdout, 'hi');
});

test('status: picks this folder, reads faults and missing programs', () => {
  const raw = {
    version: '0.1.0',
    home: '/abs',
    owner: 'Max',
    platform: 'linux',
    workspaces: [
      { path: '/abs/other', name: 'other', exists: true, stacks: [], faults: [], missing: {}, alive: true },
      { path: '/abs/ws', name: 'ws', exists: true, stacks: ['lean'], preset: null, faults: ['text'], missing: { rtk: ['rtk.base'] }, alive: true },
    ],
  };
  const s = vscNormalizeStatus(raw, '/abs/ws', 'linux');
  assert.equal(s.name, 'ws');
  assert.deepEqual(s.stacks, ['lean']);
  assert.deepEqual(s.faults, ['text']);
  assert.deepEqual(s.missing, { rtk: ['rtk.base'] });
  assert.equal(s.alive, true);
});

test('status: missing keys take safe defaults', () => {
  const s = vscNormalizeStatus({}, '/abs/ws', 'linux');
  assert.equal(s.name, 'ws');
  assert.deepEqual(s.stacks, []);
  assert.deepEqual(s.faults, []);
  assert.deepEqual(s.missing, {});
  assert.equal(s.alive, true);
  assert.equal(s.preset, null);
});

test('status: alive false is kept, and a fault object gives its name', () => {
  const raw = { workspaces: [{ path: '/a', alive: false, faults: [{ name: 'hooks' }] }] };
  const s = vscNormalizeStatus(raw, '/a', 'linux');
  assert.equal(s.alive, false);
  assert.deepEqual(s.faults, ['hooks']);
});

test('status: a folder with one entry that has another path still uses that entry', () => {
  const s = vscNormalizeStatus({ workspaces: [{ path: '/elsewhere', faults: ['x'] }] }, '/here', 'linux');
  assert.deepEqual(s.faults, ['x']);
});

test('path keys ignore a trailing slash, and on Windows the case', () => {
  assert.equal(vscPathKey('/a/b/', 'linux'), vscPathKey('/a/b', 'linux'));
  assert.equal(vscPathKey('C:/Work', 'win32'), vscPathKey('c:/work', 'win32'));
  assert.notEqual(vscPathKey('/A', 'linux'), vscPathKey('/a', 'linux'));
});

test('stacks, programs and plan keep what is there and drop what is not', () => {
  assert.deepEqual(vscNormalizeStacks([{ name: 'lean', for: 'waste nothing', pieces: ['a/b'] }, { for: 'no name' }]), [
    { name: 'lean', for: 'waste nothing', pieces: ['a/b'] },
  ]);
  assert.deepEqual(vscNormalizeStacks([{ name: 'bare' }])[0], { name: 'bare', for: '', pieces: [] });
  assert.deepEqual(
    vscNormalizePrograms([{ name: 'rtk', what: 'shrinks output', there: false, command: 'brew install rtk', needed_by: ['rtk.base'] }]),
    [{ name: 'rtk', what: 'shrinks output', there: false, command: 'brew install rtk', neededBy: ['rtk.base'] }],
  );
  assert.deepEqual(vscNormalizePlan({ lines: ['one', 'two'] }), ['one', 'two']);
  assert.deepEqual(vscNormalizePlan({}), []);
});

test('ISO week labels match the calendar', () => {
  assert.equal(vscIsoWeekLabel('2026-11-28T12:00:00Z'), '2026-W48');
  assert.equal(vscIsoWeekLabel('2027-01-01T00:00:00Z'), '2026-W53');
  assert.equal(vscIsoWeekLabel('not a date'), 'unknown');
});

test('usage: weeks come from the CLI when present, sorted', () => {
  const m = vscNormalizeUsage({
    weeks: [{ week: '2026-W47', tokens: 5, sessions: 1 }, { week: '2026-W46', tokens: 9 }],
    sessions: [{ session: 's1', start: '2026-11-28T10:00:00Z', tokens: 10 }],
  });
  assert.deepEqual(m.weeks.map((w) => w.week), ['2026-W46', '2026-W47']);
  assert.equal(m.weeks[0].sessions, 0);
  assert.equal(m.totalTokens, 10);
});

test('usage: without weeks they are counted from the session dates', () => {
  const m = vscNormalizeUsage({
    sessions: [
      { session: 'a', start: '2026-11-28T10:00:00Z', tokens: 100 },
      { session: 'b', start: '2026-11-29T10:00:00Z', tokens: 200 },
      { session: 'c', tokens: 'lots' },
    ],
  });
  assert.equal(m.weeks.length, 2);
  assert.equal(m.weeks[0].week, '2026-W48');
  assert.equal(m.weeks[0].tokens, 300);
  assert.equal(m.weeks[0].sessions, 2);
  assert.equal(m.totalTokens, 300);
});

test('usage: an empty or odd document gives an empty model', () => {
  const m = vscNormalizeUsage(null);
  assert.deepEqual(m.weeks, []);
  assert.deepEqual(m.sessions, []);
  assert.deepEqual(m.scoreboard, []);
  assert.equal(m.totalTokens, 0);
});

test('one-line install: PowerShell on Windows, curl and sh elsewhere', () => {
  assert.equal(
    vscOneLineInstall('win32'),
    'irm https://raw.githubusercontent.com/max0wellseltzer-wow/GithubMaster/master/install/install.ps1 | iex',
  );
  assert.equal(
    vscOneLineInstall('darwin'),
    'curl -fsSL https://raw.githubusercontent.com/max0wellseltzer-wow/GithubMaster/master/install/install.sh | sh',
  );
  assert.equal(vscOneLineInstall('linux'), vscOneLineInstall('darwin'));
});

test('quoting: POSIX single quotes, PowerShell doubled quotes', () => {
  assert.equal(vscQuoteArg('plain-word_1', 'linux'), 'plain-word_1');
  assert.equal(vscQuoteArg("it's", 'linux'), "'it'\\''s'");
  assert.equal(vscQuoteArg("it's", 'win32'), "'it''s'");
  assert.equal(vscQuoteArg('two words', 'linux'), "'two words'");
});

test('command lines: PowerShell gets the call operator, and steps chain by platform', () => {
  assert.equal(vscCommandLine('/bin/ghm', ['doctor', '/a b'], 'linux'), "/bin/ghm doctor '/a b'");
  assert.equal(vscCommandLine('C:\\ghm.exe', ['doctor'], 'win32'), "& 'C:\\ghm.exe' 'doctor'");
  assert.equal(vscJoinSteps(['a', 'b'], 'linux'), 'a && b');
  assert.match(vscJoinSteps(['a', 'b'], 'win32'), /\$LASTEXITCODE -eq 0/);
  assert.equal(vscJoinSteps(['only'], 'linux'), 'only');
});

test('ghm lines are built from the resolved command', () => {
  const cli = { exe: '/py/python3', args: ['/h/ghmGHM.py'] };
  assert.equal(vscGhmLine(cli, ['apply', '/ws', 'lean'], 'linux'), '/py/python3 /h/ghmGHM.py apply /ws lean');
});

test('status bar words: check mark, fault count, plus, and unknown', () => {
  assert.equal(vscBarView(null).text, 'GHM');
  assert.equal(vscBarView({ name: 'ws', hasGhm: false }).text, 'GHM +');
  assert.equal(vscBarView({ name: 'ws', hasGhm: true, error: 'no', status: null }).text, 'GHM ?');
  assert.equal(vscBarView({ name: 'ws', hasGhm: true, status: { faults: [], alive: true } }).text, 'GHM ✓');
  assert.equal(vscBarView({ name: 'ws', hasGhm: true, status: { faults: ['a', 'b', 'c'], alive: true } }).text, 'GHM ✗ 3');
  assert.equal(vscBarView({ name: 'ws', hasGhm: true, status: { faults: [], alive: false } }).text, 'GHM ✗');
});

test('plurals and thousands separators', () => {
  assert.equal(vscPlural(1, 'fault'), '1 fault');
  assert.equal(vscPlural(0, 'fault'), '0 faults');
  assert.equal(vscFormatCount(1234567), '1,234,567');
  assert.equal(vscFormatCount(undefined), '0');
});

test('usage page: no scripts, a strict policy, and escaped names', () => {
  const model = vscNormalizeUsage({ weeks: [{ week: '<b>x</b>', tokens: 5, sessions: 1 }], sessions: [] });
  const html = vscUsageHtml(model, 'Usage: <i>ws</i>');
  assert.match(html, /default-src 'none'/);
  assert.doesNotMatch(html, /<script/i);
  assert.match(html, /&lt;b&gt;x&lt;\/b&gt;/);
  assert.doesNotMatch(html, /<b>x<\/b>/);
  assert.match(html, /&lt;i&gt;ws/);
  assert.match(html, /<svg/);
  assert.equal((html.match(/<rect /g) || []).length, 1);
});

test('usage page: says so when there is no data', () => {
  const html = vscUsageHtml(vscNormalizeUsage({}), 'Usage');
  assert.match(html, /No weekly numbers yet\./);
  assert.match(html, /No sessions recorded yet\./);
  assert.equal(vscUsageBarsSvg([]).includes('<svg'), false);
});

test('every module loads against the vscode stub, and activate and deactivate run', async () => {
  const extension = require('../extension');
  assert.equal(typeof extension.activate, 'function');
  assert.equal(typeof extension.deactivate, 'function');
  const context = { subscriptions: [] };
  extension.activate(context);
  extension.deactivate();
  for (const d of context.subscriptions) if (d && typeof d.dispose === 'function') d.dispose();
  await new Promise((resolve) => setTimeout(resolve, 20));
});

test('update changes every tracked workspace: it asks first, and not at all in an untrusted folder', async () => {
  const vscode = require('vscode');
  const status = require('../src/vscStatus');
  const terminal = require('../src/vscTerminal');
  const kept = [status.vscCurrentCli, terminal.vscRunInTerminal, vscode.window.showWarningMessage];
  const ran = [];
  let asked = 0;
  let answer;
  status.vscCurrentCli = () => ({ exe: 'ghm', args: [] });
  terminal.vscRunInTerminal = (name) => ran.push(name);
  vscode.window.showWarningMessage = async () => { asked += 1; return answer; };
  delete require.cache[require.resolve('../src/vscActions')];
  const registered = {};
  const register = vscode.commands.registerCommand;
  vscode.commands.registerCommand = (id, fn) => { registered[id] = fn; return { dispose() {} }; };
  try {
    require('../src/vscActions').vscRegisterCommands({ subscriptions: [] });
    await registered['githubmaster.update']();
    assert.deepEqual([asked, ran], [1, []], 'asked, answered nothing, ran nothing');
    answer = 'Update';
    vscode.workspace.isTrusted = false;
    await registered['githubmaster.update']();
    assert.deepEqual(ran, [], 'an untrusted folder runs nothing');
    vscode.workspace.isTrusted = true;
    await registered['githubmaster.update']();
    assert.deepEqual(ran, ['update']);
  } finally {
    [status.vscCurrentCli, terminal.vscRunInTerminal, vscode.window.showWarningMessage] = kept;
    vscode.commands.registerCommand = register;
    vscode.workspace.isTrusted = true;
    delete require.cache[require.resolve('../src/vscActions')];
  }
});
