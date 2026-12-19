// Re-checks the workspace when the files that GithubMaster reads change: the Claude settings files, CLAUDE.md
// and the stack file. Changes are debounced so a burst of saves makes one check. Also checks when the folders
// change or the settings change, and every few minutes. With githubmaster.autoCheck off, none of the automatic
// checks run; the Refresh command still works.
const vscode = require('vscode');
const { vscReadSettings } = require('./vscStatus');

const WATCHED_GLOB = '{.claude/settings.json,.claude/settings.local.json,.claude/preset.txt,CLAUDE.md,config/stack.txt}';
const WATCHED_TAILS = ['/.claude/settings.json', '/.claude/settings.local.json', '/.claude/preset.txt', '/CLAUDE.md', '/config/stack.txt'];
const DEBOUNCE_MS = 1500;

function vscIsWatchedFile(fsPath) {
  const slashed = String(fsPath).replace(/\\/g, '/');
  return WATCHED_TAILS.some((tail) => slashed.endsWith(tail));
}

// onCheck(reason) runs one check. Everything started here is disposed with the extension.
function vscWatchStart(context, onCheck) {
  let debounce = null;
  let timer = null;
  let watchers = [];

  const schedule = (reason) => {
    clearTimeout(debounce);
    debounce = setTimeout(() => {
      debounce = null;
      onCheck(reason);
    }, DEBOUNCE_MS);
  };

  const rebuildWatchers = () => {
    for (const w of watchers) w.dispose();
    watchers = [];
    if (!vscReadSettings().autoCheck) return;
    watchers = (vscode.workspace.workspaceFolders || []).map((folder) => {
      const watcher = vscode.workspace.createFileSystemWatcher(new vscode.RelativePattern(folder, WATCHED_GLOB));
      watcher.onDidChange(() => schedule('a file changed'));
      watcher.onDidCreate(() => schedule('a file appeared'));
      watcher.onDidDelete(() => schedule('a file was removed'));
      return watcher;
    });
  };

  const restartTimer = () => {
    clearInterval(timer);
    timer = null;
    const settings = vscReadSettings();
    if (settings.autoCheck) {
      timer = setInterval(() => onCheck('the timer'), settings.intervalMinutes * 60 * 1000);
    }
  };

  rebuildWatchers();
  restartTimer();

  context.subscriptions.push(
    vscode.workspace.onDidChangeWorkspaceFolders(() => {
      rebuildWatchers();
      onCheck('the folders changed');
    }),
    vscode.workspace.onDidSaveTextDocument((doc) => {
      if (vscIsWatchedFile(doc.uri.fsPath) && vscReadSettings().autoCheck) schedule('a file was saved');
    }),
    vscode.workspace.onDidChangeConfiguration((e) => {
      if (e.affectsConfiguration('githubmaster')) {
        rebuildWatchers();
        restartTimer();
        onCheck('the settings changed');
      }
    }),
    {
      dispose() {
        clearTimeout(debounce);
        clearInterval(timer);
        for (const w of watchers) w.dispose();
        watchers = [];
      },
    },
  );
}

module.exports = { vscWatchStart, vscIsWatchedFile };
