// Checks each open workspace folder with `ghm api status` and keeps the answers. The status bar, the tree and
// the commands all read this state; each check tells them through onState. Also holds the settings reader,
// the folder picker, and the one notice shown when GithubMaster cannot be found.
const fs = require('fs');
const path = require('path');
const vscode = require('vscode');
const { vscResolveCli, vscRunApi } = require('./vscCli');
const { vscNormalizeStatus } = require('./vscData');

const NOTICE_GAP_MS = 2 * 60 * 1000;
const store = { folders: [], checkedAt: null, running: null, again: false };
const emitter = new vscode.EventEmitter();
let lastNotice = 0;

function vscReadSettings() {
  const cfg = vscode.workspace.getConfiguration('githubmaster');
  const minutes = Number(cfg.get('checkIntervalMinutes', 10));
  return {
    command: cfg.get('command', ''),
    autoCheck: cfg.get('autoCheck', true) !== false,
    intervalMinutes: minutes > 0 ? minutes : 10,
  };
}

// A folder has GithubMaster when it has the stack file or the preset file the CLI writes.
function vscHasGhm(folderPath) {
  return (
    fs.existsSync(path.join(folderPath, 'config', 'stack.txt')) ||
    fs.existsSync(path.join(folderPath, '.claude', 'preset.txt'))
  );
}

function vscState() {
  return { folders: store.folders, checkedAt: store.checkedAt };
}

function vscOnState(listener) {
  return emitter.event(listener);
}

// The folder in front (the one the active editor is in), else the first folder with GithubMaster, else the first.
function vscPrimaryEntry() {
  const list = store.folders;
  const editor = vscode.window.activeTextEditor;
  if (editor) {
    const owner = vscode.workspace.getWorkspaceFolder(editor.document.uri);
    if (owner) {
      const hit = list.find((e) => e.path === owner.uri.fsPath);
      if (hit) return hit;
    }
  }
  return list.find((e) => e.hasGhm) || list[0] || null;
}

// The GithubMaster command to run, or null. A null answer shows the one "not found" notice.
function vscCurrentCli() {
  const cli = vscResolveCli(vscReadSettings().command);
  if (!cli) vscNoticeMissing();
  return cli;
}

// Shows the friendly "ghm not found" notice, at most once every couple of minutes.
function vscNoticeMissing() {
  if (Date.now() - lastNotice < NOTICE_GAP_MS) return;
  lastNotice = Date.now();
  vscode.window
    .showWarningMessage(
      "GithubMaster's command (ghm) was not found. Install GithubMaster, or tell this extension where it is.",
      'Install GithubMaster',
      'Set path…',
    )
    .then((pick) => {
      if (pick === 'Install GithubMaster') vscode.commands.executeCommand('githubmaster.installGhm');
      if (pick === 'Set path…') vscode.commands.executeCommand('githubmaster.setPath');
    });
}

// The folder a command should act on. One open folder is used as it is; several folders get a pick list.
async function vscPickFolder(title) {
  const roots = vscode.workspace.workspaceFolders || [];
  if (roots.length === 0) {
    vscode.window.showInformationMessage('Open a folder first (File > Open Folder).');
    return null;
  }
  if (roots.length === 1) return roots[0].uri.fsPath;
  const items = roots.map((r) => ({ label: r.name, description: r.uri.fsPath, folder: r.uri.fsPath }));
  const pick = await vscode.window.showQuickPick(items, { title, ignoreFocusOut: true });
  return pick ? pick.folder : null;
}

async function runCheck() {
  const roots = vscode.workspace.workspaceFolders || [];
  const cli = vscResolveCli(vscReadSettings().command);
  const next = [];
  for (const root of roots) {
    const folderPath = root.uri.fsPath;
    const entry = {
      name: root.name,
      path: folderPath,
      hasGhm: vscHasGhm(folderPath),
      status: null,
      error: null,
      notFound: false,
    };
    if (entry.hasGhm) {
      if (!cli) {
        entry.error = 'GithubMaster command not found';
        entry.notFound = true;
      } else {
        try {
          const raw = await vscRunApi(cli, ['status', folderPath], folderPath);
          entry.status = vscNormalizeStatus(raw, folderPath, process.platform);
        } catch (err) {
          entry.error = err.message;
          entry.notFound = err.notFound === true;
        }
      }
    }
    next.push(entry);
  }
  store.folders = next;
  store.checkedAt = new Date();
  emitter.fire(vscState());
}

// Runs one check. A check asked for while one is running runs again once it ends, so no change is missed.
function vscCheckNow() {
  if (store.running) {
    store.again = true;
    return store.running;
  }
  store.running = runCheck()
    .catch(() => undefined)
    .finally(() => {
      store.running = null;
      if (store.again) {
        store.again = false;
        vscCheckNow();
      }
    });
  return store.running;
}

module.exports = {
  vscReadSettings,
  vscHasGhm,
  vscState,
  vscOnState,
  vscPrimaryEntry,
  vscCurrentCli,
  vscNoticeMissing,
  vscPickFolder,
  vscCheckNow,
};
