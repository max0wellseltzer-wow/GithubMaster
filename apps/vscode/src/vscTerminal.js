// Runs GithubMaster's long or interactive commands in an integrated terminal, so the user sees each step, and
// keeps the shared "GithubMaster" output channel. Also opens plain-text plans in an editor tab.
const vscode = require('vscode');
const { vscJoinSteps } = require('./vscText');

const TERMINAL_PREFIX = 'GithubMaster: ';
let output = null;

function vscOutput() {
  if (!output) output = vscode.window.createOutputChannel('GithubMaster');
  return output;
}

// lines are ready-to-type shell lines (see vscGhmLine in vscActions). They run in order, stopping at a failure.
function vscRunInTerminal(title, lines, cwd) {
  const term = vscode.window.createTerminal({ name: TERMINAL_PREFIX + title, cwd: cwd || undefined });
  term.show();
  term.sendText(vscJoinSteps(lines, process.platform), true);
  return term;
}

function vscIsGhmTerminal(terminal) {
  return typeof terminal.name === 'string' && terminal.name.startsWith(TERMINAL_PREFIX);
}

// Opens text (a plan, for example) in a new editor tab that nothing is saved to.
async function vscShowText(text) {
  const doc = await vscode.workspace.openTextDocument({ content: text, language: 'plaintext' });
  await vscode.window.showTextDocument(doc, { preview: true });
}

module.exports = { vscOutput, vscRunInTerminal, vscIsGhmTerminal, vscShowText, TERMINAL_PREFIX };
