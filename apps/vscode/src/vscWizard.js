// The "Set up workspace" wizard and the stack steps: pick a kind, a folder, a purpose and a stack, then confirm.
// Setting up runs in an integrated terminal so the user sees every step. Also the plan view and the stack picker
// shared with "Apply stack" and "Show plan".
const fs = require('fs');
const path = require('path');
const vscode = require('vscode');
const { vscRunApi } = require('./vscCli');
const { vscNormalizeStacks, vscNormalizePlan } = require('./vscData');
const { vscGhmLine, vscPlural } = require('./vscText');
const { vscRunInTerminal, vscShowText } = require('./vscTerminal');
const { vscCurrentCli } = require('./vscStatus');

const KINDS = [
  {
    label: 'Prototype',
    description: 'a throwaway try',
    detail: 'A folder and one file, no rules. For a quick experiment you may throw away.',
    kind: 'prototype',
  },
  {
    label: 'Seed',
    description: 'a small workspace',
    detail: 'A small workspace that needs nothing afterwards.',
    kind: 'seed',
  },
  {
    label: 'Project',
    description: 'docs, tests and data folders',
    detail: 'A project with its docs, tests and data folders laid out.',
    kind: 'project',
  },
  {
    label: 'Existing folder',
    description: 'add GithubMaster to a folder with files',
    detail: 'Keeps what is there and adds the pieces you choose.',
    kind: 'existing',
  },
];

// Asks for a stack. Returns {name, without} or null when the user stops. Plan preview is shown when asked for.
async function vscChooseStack(cli, folder, opts) {
  const stacks = vscNormalizeStacks(await vscRunApi(cli, ['stacks'], folder));
  if (!stacks.length) {
    vscode.window.showInformationMessage('GithubMaster lists no stacks here.');
    return null;
  }
  const items = stacks.map((s) => ({
    label: s.name,
    description: vscPlural(s.pieces.length, 'piece'),
    detail: s.for,
    stack: s.name,
  }));
  if (opts && opts.extraItems) items.unshift(...opts.extraItems);
  const pick = await vscode.window.showQuickPick(items, {
    title: opts && opts.title ? opts.title : 'Choose a stack',
    placeHolder: 'A stack is a starting point. Each line says what it is for.',
    ignoreFocusOut: true,
  });
  if (!pick) return null;
  return pick;
}

// Asks which pieces to leave out. Returns the list (maybe empty), or null when the user presses Escape.
async function vscAskWithout() {
  const text = await vscode.window.showInputBox({
    title: 'Leave pieces out (optional)',
    prompt: 'Piece names separated by spaces, for example rtk.base. Leave empty to keep them all.',
    ignoreFocusOut: true,
  });
  if (text === undefined) return null;
  return text.split(/\s+/).filter(Boolean);
}

function vscWithoutArgs(without) {
  return without.flatMap((p) => ['--without', p]);
}

// Shows the plan GithubMaster would follow for a stack, in a text tab.
async function vscShowPlan(folder, stackName) {
  const cli = vscCurrentCli();
  if (!cli) return;
  let stack = stackName;
  let without = [];
  if (!stack) {
    const pick = await vscChooseStack(cli, folder, { title: 'Show plan: 1 of 2, which stack?' });
    if (!pick) return;
    stack = pick.stack;
  }
  const left = await vscAskWithout();
  if (left === null) return;
  without = left;
  try {
    const raw = await vscRunApi(cli, ['plan', folder, stack, ...vscWithoutArgs(without)], folder);
    const lines = vscNormalizePlan(raw);
    await vscShowText(lines.length ? lines.join('\n') : 'The plan is empty.');
  } catch (err) {
    vscode.window.showErrorMessage('GithubMaster could not make the plan: ' + err.message);
  }
}

// Plan first, then a confirm, then the apply runs in a terminal.
async function vscApplyStack(folder, stackName) {
  const cli = vscCurrentCli();
  if (!cli) return;
  let stack = stackName;
  if (!stack) {
    const pick = await vscChooseStack(cli, folder, { title: 'Apply a stack: 1 of 2, which stack?' });
    if (!pick) return;
    stack = pick.stack;
  }
  const without = await vscAskWithout();
  if (without === null) return;
  const extra = vscWithoutArgs(without);
  let lines = [];
  try {
    lines = vscNormalizePlan(await vscRunApi(cli, ['plan', folder, stack, ...extra], folder));
  } catch (err) {
    vscode.window.showErrorMessage('GithubMaster could not make the plan: ' + err.message);
    return;
  }
  await vscShowText(lines.length ? lines.join('\n') : 'The plan is empty.');
  const go = await vscode.window.showWarningMessage(
    `Apply the ${stack} stack to ${folder}?`,
    {
      modal: true,
      detail: 'The plan is open in the other tab. The apply runs in a terminal, so you see each step.',
    },
    'Apply',
  );
  if (go !== 'Apply') return;
  vscRunInTerminal('apply ' + stack, [vscGhmLine(cli, ['apply', folder, stack, ...extra], process.platform)], folder);
}

function vscFolderIsBusy(folder) {
  try {
    return fs.readdirSync(folder).length > 0;
  } catch (err) {
    return false;
  }
}

async function vscChooseFolder() {
  const roots = vscode.workspace.workspaceFolders || [];
  const items = roots.map((r) => ({ label: `$(folder) Use ${r.name}`, description: r.uri.fsPath, folder: r.uri.fsPath }));
  items.push({ label: '$(folder-opened) Choose a folder…', description: '', folder: null });
  const pick = await vscode.window.showQuickPick(items, {
    title: 'Set up GithubMaster: which folder?',
    ignoreFocusOut: true,
  });
  if (!pick) return null;
  if (pick.folder) return pick.folder;
  const chosen = await vscode.window.showOpenDialog({
    canSelectFolders: true,
    canSelectFiles: false,
    canSelectMany: false,
    openLabel: 'Use this folder',
  });
  return chosen && chosen[0] ? chosen[0].fsPath : null;
}

// The whole set-up. presetFolder skips the folder question (used by "Set up GithubMaster here").
async function vscSetUpWizard(presetFolder) {
  const cli = vscCurrentCli();
  if (!cli) return;

  const kindPick = await vscode.window.showQuickPick(KINDS, {
    title: 'Set up GithubMaster: what kind of workspace?',
    placeHolder: 'Pick the closest one. You can add pieces later.',
    ignoreFocusOut: true,
  });
  if (!kindPick) return;
  const kind = kindPick.kind;
  const isNew = kind !== 'existing';

  const folder = presetFolder || (await vscChooseFolder());
  if (!folder) return;
  if (isNew && vscFolderIsBusy(folder)) {
    vscode.window.showWarningMessage(
      `${folder} is not empty. A ${kind} needs a new or empty folder. Pick another one, or choose Existing folder.`,
    );
    return;
  }

  let purpose = '';
  if (isNew) {
    const text = await vscode.window.showInputBox({
      title: 'Set up GithubMaster: what is it for?',
      prompt: 'One sentence about what this workspace is for.',
      placeHolder: 'For example: try a parser idea for an afternoon',
      ignoreFocusOut: true,
      validateInput: (v) => (v && v.trim() ? null : 'Write one sentence.'),
    });
    if (text === undefined) return;
    purpose = text.trim();
  }

  const extras = isNew
    ? [{ label: 'No stack', description: 'just the start', detail: 'Only the start itself. Add pieces later with Apply stack.', stack: null }]
    : [{ label: "Let GithubMaster's own wizard decide", description: 'ghm init', detail: 'Runs the CLI wizard in a terminal and answers its questions there.', stack: '__init__' }];
  const stackPick = await vscChooseStack(cli, folder, {
    title: 'Set up GithubMaster: which stack?',
    extraItems: extras,
  });
  if (!stackPick) return;
  const stack = stackPick.stack;

  const summary = [
    `Kind: ${kindPick.label.toLowerCase()}`,
    `Folder: ${folder}`,
    isNew ? `Purpose: ${purpose}` : null,
    stack === '__init__' ? 'Stack: chosen by the CLI wizard' : `Stack: ${stack || 'none'}`,
    '',
    'It runs in a terminal, so you see each step. When the terminal closes, GithubMaster checks again.',
  ]
    .filter((l) => l !== null)
    .join('\n');
  const go = await vscode.window.showWarningMessage(`Set up GithubMaster in ${folder}?`, { modal: true, detail: summary }, 'Set up');
  if (go !== 'Set up') return;

  const platform = process.platform;
  let lines;
  if (!isNew && stack === '__init__') {
    lines = [vscGhmLine(cli, ['init', folder], platform)];
  } else if (!isNew) {
    lines = [vscGhmLine(cli, ['apply', folder, stack], platform)];
  } else {
    lines = [vscGhmLine(cli, ['new', kind, folder, '--purpose', purpose], platform)];
    if (stack) lines.push(vscGhmLine(cli, ['apply', folder, stack], platform));
  }
  vscRunInTerminal('set up', lines, path.dirname(folder));
}

module.exports = { vscSetUpWizard, vscApplyStack, vscShowPlan, vscChooseStack, vscAskWithout };
