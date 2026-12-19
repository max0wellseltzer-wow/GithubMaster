// The status bar item: "GHM ✓" when the folder in front is healthy, "GHM ✗ 3" with its fault count, "GHM +"
// when GithubMaster is not set up there, and "GHM ?" when the check could not run. Click runs the status action.
const vscode = require('vscode');
const { vscBarView } = require('./vscText');
const { vscOnState, vscState, vscPrimaryEntry } = require('./vscStatus');

function vscCreateBar(context) {
  const item = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 50);
  item.name = 'GithubMaster';
  item.command = 'githubmaster.statusClick';
  context.subscriptions.push(item);

  const paint = () => {
    const state = vscState();
    if (state.folders.length === 0) {
      item.hide();
      return;
    }
    const view = vscBarView(vscPrimaryEntry());
    item.text = view.text;
    item.tooltip = view.tooltip;
    item.show();
  };
  context.subscriptions.push(vscOnState(paint));
  context.subscriptions.push(vscode.window.onDidChangeActiveTextEditor(paint));
  paint();
  return item;
}

module.exports = { vscCreateBar };
