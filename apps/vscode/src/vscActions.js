// Registers every GithubMaster command and runs the ones that are not wizards: doctor, install tools, update,
// uninstall, usage, dashboard, copy the install line, install GithubMaster, and the status bar click.
// Changes to files go through a confirm first, and all of them run in a terminal the user can see.
const { spawn } = require('child_process');
const path = require('path');
const vscode = require('vscode');
const { vscRunApi, vscRunText } = require('./vscCli');
const { vscNormalizePrograms, vscNormalizeUsage } = require('./vscData');
const { vscOneLineInstall, vscGhmLine, vscPlural } = require('./vscText');
const { vscUsageHtml } = require('./vscUsageView');
const { vscOutput, vscRunInTerminal } = require('./vscTerminal');
const { vscCurrentCli, vscPickFolder, vscPrimaryEntry, vscCheckNow } = require('./vscStatus');
const { vscSetUpWizard, vscApplyStack, vscShowPlan } = require('./vscWizard');

const DASHBOARD_PORT = 8765;
const DASHBOARD_WAIT_MS = 15000;
const URL_PATTERN = /https?:\/\/(?:127\.0\.0\.1|localhost)(?::\d+)?[^\s'"<>]*/;
let dashboard = null;   // {child, url} while `ghm serve` is running

// Changing files needs a trusted folder. Read-only checks do not.
function vscTrustedOrWarn() {
  if (vscode.workspace.isTrusted) return true;
  vscode.window.showWarningMessage('Trust this folder first. GithubMaster changes files here, and VS Code only does that in a trusted folder.');
  return false;
}

async function vscRunDoctor(folder) {
  const cli = vscCurrentCli();
  if (!cli || !folder) return;
  const out = vscOutput();
  out.appendLine(`> doctor ${folder}`);
  const result = await vscRunText(cli, ['doctor', folder], folder);
  out.append(result.stdout);
  if (result.stderr) out.append(result.stderr);
  out.show(true);
  vscCheckNow();
  if (result.code === 0) {
    vscode.window.showInformationMessage('GithubMaster doctor: no faults found.');
  } else {
    vscode.window.showWarningMessage('GithubMaster doctor found something to fix. The full text is in the GithubMaster output.');
  }
}

async function vscInstallTools(folder) {
  const cli = vscCurrentCli();
  if (!cli || !folder) return;
  let missing = [];
  try {
    const programs = vscNormalizePrograms(await vscRunApi(cli, ['programs', folder], folder));
    missing = programs.filter((p) => !p.there);
  } catch (err) {
    vscode.window.showErrorMessage('GithubMaster could not list the tools: ' + err.message);
    return;
  }
  if (!missing.length) {
    vscode.window.showInformationMessage('Every tool is already installed.');
    return;
  }
  const list = missing.map((p) => `${p.name}${p.command ? ': ' + p.command : ''}`).join('\n');
  const go = await vscode.window.showWarningMessage(
    `Install ${vscPlural(missing.length, 'missing tool')}?`,
    { modal: true, detail: `${list}\n\nThe installers run in a terminal, so you see each step.` },
    'Install',
  );
  if (go !== 'Install' || !vscTrustedOrWarn()) return;
  vscRunInTerminal('install tools', [vscGhmLine(cli, ['ready', folder, '--install-tools'], process.platform)], folder);
}

async function vscUpdate() {
  const cli = vscCurrentCli();
  if (!cli) return;
  const go = await vscode.window.showWarningMessage(
    'Update GithubMaster and every tracked workspace?',
    { modal: true, detail: 'This runs ghm update: it changes files in every workspace GithubMaster tracks, in a terminal you can see.' },
    'Update',
  );
  if (go !== 'Update' || !vscTrustedOrWarn()) return;
  vscRunInTerminal('update', [vscGhmLine(cli, ['update'], process.platform)], undefined);
}

async function vscUninstall(folder) {
  const cli = vscCurrentCli();
  if (!cli || !folder) return;
  const go = await vscode.window.showWarningMessage(
    `Remove GithubMaster from ${folder}?`,
    {
      modal: true,
      detail: 'This runs ghm uninstall with --yes: it takes back what GithubMaster put in this folder. Your own files stay.',
    },
    'Uninstall',
  );
  if (go !== 'Uninstall' || !vscTrustedOrWarn()) return;
  vscRunInTerminal('uninstall', [vscGhmLine(cli, ['uninstall', folder, '--yes'], process.platform)], folder);
}

async function vscShowUsageFor(folder) {
  const cli = vscCurrentCli();
  if (!cli || !folder) return;
  let model;
  try {
    model = vscNormalizeUsage(await vscRunApi(cli, ['usage', folder], folder));
  } catch (err) {
    vscode.window.showErrorMessage('GithubMaster could not read the usage: ' + err.message);
    return;
  }
  const panel = vscode.window.createWebviewPanel('githubmaster.usage', 'GithubMaster usage', vscode.ViewColumn.Active, {
    enableScripts: false,
  });
  panel.webview.html = vscUsageHtml(model, 'Usage: ' + path.basename(folder));
}

// Starts `ghm serve` in the background, reads the address it prints, and opens it. Its output goes to the
// GithubMaster output channel. Stopped when the extension deactivates.
function vscOpenDashboard() {
  const cli = vscCurrentCli();
  if (!cli) return;
  if (dashboard && dashboard.url) {
    vscode.env.openExternal(vscode.Uri.parse(dashboard.url));
    return;
  }
  const out = vscOutput();
  out.appendLine(`> serve --port ${DASHBOARD_PORT}`);
  const child = spawn(cli.exe, [...cli.args, 'serve', '--port', String(DASHBOARD_PORT)], { windowsHide: true });
  const state = { child, url: null };
  dashboard = state;
  let seen = '';
  const onText = (chunk) => {
    const text = chunk.toString();
    out.append(text);
    if (state.url) return;
    seen += text;
    const hit = URL_PATTERN.exec(seen);
    if (hit) {
      state.url = hit[0].replace(/[).,;]+$/, '');
      vscode.env.openExternal(vscode.Uri.parse(state.url));
    }
  };
  child.stdout.on('data', onText);
  child.stderr.on('data', onText);
  child.on('error', (err) => {
    out.appendLine('Could not start the dashboard: ' + err.message);
    if (dashboard === state) dashboard = null;
  });
  child.on('exit', (code) => {
    out.appendLine(`dashboard stopped (exit ${code})`);
    if (dashboard === state) dashboard = null;
  });
  setTimeout(() => {
    if (!state.url && dashboard === state) {
      vscode.window.showWarningMessage('The dashboard did not print an address. The GithubMaster output has what it said.');
    }
  }, DASHBOARD_WAIT_MS);
}

function vscStopDashboard() {
  if (dashboard && dashboard.child) dashboard.child.kill();
  dashboard = null;
}

async function vscCopyInstall() {
  await vscode.env.clipboard.writeText(vscOneLineInstall(process.platform));
  vscode.window.showInformationMessage('Copied. Paste it into a terminal and press Enter.');
}

async function vscInstallGhm() {
  const line = vscOneLineInstall(process.platform);
  const go = await vscode.window.showWarningMessage(
    'Install GithubMaster?',
    { modal: true, detail: `This runs the one-line installer in a terminal:\n${line}` },
    'Install',
  );
  if (go !== 'Install' || !vscTrustedOrWarn()) return;
  vscRunInTerminal('install', [line], undefined);
}

// The status bar click. Not set up: offer set-up. Otherwise: the faults, with "Run doctor" at the top.
async function vscStatusClick() {
  const entry = vscPrimaryEntry();
  if (!entry) {
    vscode.window.showInformationMessage('Open a folder first.');
    return;
  }
  if (!entry.hasGhm) {
    const pick = await vscode.window.showInformationMessage(
      `GithubMaster is not set up in ${entry.name} yet.`,
      'Set up GithubMaster here',
    );
    if (pick) vscSetUpWizard(entry.path);
    return;
  }
  if (entry.error) {
    if (entry.notFound) {
      vscode.commands.executeCommand('githubmaster.installGhm');
    } else {
      vscode.window.showWarningMessage(`GithubMaster could not check ${entry.name}: ${entry.error}`);
    }
    return;
  }
  const faults = entry.status.faults;
  const items = [{ label: '$(tools) Run doctor', description: 'full text in the output', action: 'doctor' }];
  for (const f of faults) items.push({ label: `$(warning) ${f}`, action: 'none' });
  const pick = await vscode.window.showQuickPick(items, {
    title: `GithubMaster in ${entry.name}: ${vscPlural(faults.length, 'fault')}`,
    placeHolder: faults.length ? 'Pick Run doctor for the full text' : 'No faults. Run doctor to check again.',
    ignoreFocusOut: true,
  });
  if (pick && pick.action === 'doctor') vscRunDoctor(entry.path);
}

function vscRegisterCommands(context) {
  const reg = (id, fn) => context.subscriptions.push(vscode.commands.registerCommand(id, fn));
  // Asks which workspace when several are open. "Here" commands (from the tree) use the folder in front.
  const withFolder = (fn) => async (arg) => {
    const folder = await vscPickFolder('Which workspace?');
    if (folder) return fn(folder, arg);
    return undefined;
  };
  const inFront = (fn) => (arg) => {
    const entry = vscPrimaryEntry();
    if (entry) return fn(entry.path, arg);
    return vscode.window.showInformationMessage('Open a folder first.');
  };

  reg('githubmaster.setUp', () => vscSetUpWizard(null));
  reg('githubmaster.setUpHere', () => {
    const entry = vscPrimaryEntry();
    return vscSetUpWizard(entry ? entry.path : null);
  });
  reg('githubmaster.applyStack', withFolder((folder, arg) => vscApplyStack(folder, arg && arg.stackName)));
  reg('githubmaster.applyStackHere', inFront((folder, arg) => vscApplyStack(folder, arg && arg.stackName)));
  reg('githubmaster.showPlan', withFolder((folder) => vscShowPlan(folder, null)));
  reg('githubmaster.runDoctor', withFolder((folder) => vscRunDoctor(folder)));
  reg('githubmaster.installTools', withFolder((folder) => vscInstallTools(folder)));
  reg('githubmaster.installToolsHere', inFront((folder) => vscInstallTools(folder)));
  reg('githubmaster.showUsage', withFolder((folder) => vscShowUsageFor(folder)));
  reg('githubmaster.update', () => vscUpdate());
  reg('githubmaster.uninstall', withFolder((folder) => vscUninstall(folder)));
  reg('githubmaster.openDashboard', () => vscOpenDashboard());
  reg('githubmaster.copyInstallCommand', () => vscCopyInstall());
  reg('githubmaster.installGhm', () => vscInstallGhm());
  reg('githubmaster.setPath', () => vscode.commands.executeCommand('workbench.action.openSettings', 'githubmaster.command'));
  reg('githubmaster.refresh', () => vscCheckNow());
  reg('githubmaster.statusClick', () => vscStatusClick());
}

module.exports = { vscRegisterCommands, vscStopDashboard };
