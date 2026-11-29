// The GithubMaster tree in its own activity bar box. "Workspace" lists the stacks applied, the faults and the
// missing programs for the folder in front. "Stacks" lists every stack with its one-line purpose. Lists that
// need the CLI (missing programs, stacks) load when opened, and are kept until the next check.
const vscode = require('vscode');
const { vscState, vscOnState, vscPrimaryEntry, vscCurrentCli } = require('./vscStatus');
const { vscRunApi } = require('./vscCli');
const { vscNormalizeStacks, vscNormalizePrograms } = require('./vscData');
const { vscPlural } = require('./vscText');

const Collapsed = vscode.TreeItemCollapsibleState;

function vscNote(label, opts) {
  const item = new vscode.TreeItem(label, opts && opts.state ? opts.state : Collapsed.None);
  if (opts && opts.description) item.description = opts.description;
  if (opts && opts.tooltip) item.tooltip = opts.tooltip;
  if (opts && opts.icon) item.iconPath = new vscode.ThemeIcon(opts.icon);
  if (opts && opts.command) item.command = { command: opts.command, title: label };
  if (opts && opts.contextValue) item.contextValue = opts.contextValue;
  if (opts && opts.loadChildren) item.loadChildren = opts.loadChildren;
  return item;
}

class VscTreeProvider {
  constructor() {
    this.changed = new vscode.EventEmitter();
    this.onDidChangeTreeData = this.changed.event;
    this.programs = null;
    this.stacks = null;
  }

  refresh() {
    this.programs = null;
    this.stacks = null;
    this.changed.fire();
  }

  getTreeItem(element) {
    return element;
  }

  async getChildren(element) {
    if (!element) return this.roots();
    if (typeof element.loadChildren === 'function') return element.loadChildren();
    return [];
  }

  roots() {
    const state = vscState();
    if (state.folders.length === 0) {
      return [vscNote('Open a folder to see its GithubMaster state', { icon: 'info' })];
    }
    const entry = vscPrimaryEntry();
    const out = [this.workspaceNode(entry), this.stacksNode()];
    return out;
  }

  workspaceNode(entry) {
    const name = entry ? entry.name : 'workspace';
    const children = [];
    if (!entry.hasGhm) {
      children.push(vscNote('GithubMaster is not set up here yet', { icon: 'circle-outline' }));
      children.push(vscNote('Set up GithubMaster here', { icon: 'add', command: 'githubmaster.setUpHere' }));
    } else if (entry.error) {
      children.push(vscNote(entry.error, { icon: 'error' }));
      children.push(vscNote('Install GithubMaster', { icon: 'cloud-download', command: 'githubmaster.installGhm' }));
      children.push(vscNote('Set path to the ghm command', { icon: 'gear', command: 'githubmaster.setPath' }));
    } else {
      const s = entry.status;
      const applied = s.stacks.length ? s.stacks.join(', ') : s.preset || 'none yet';
      children.push(vscNote('Stacks applied', { icon: 'layers', description: applied }));
      children.push(this.faultsNode(s));
      children.push(this.missingNode(entry));
    }
    return vscNote('Workspace: ' + name, {
      state: Collapsed.Expanded,
      icon: 'folder',
      tooltip: entry ? entry.path : '',
      loadChildren: async () => children,
    });
  }

  faultsNode(s) {
    const count = s.faults.length;
    return vscNote(count ? `Faults (${count})` : 'Faults', {
      icon: count ? 'warning' : 'pass',
      description: count ? 'Run doctor for the full text' : 'none',
      loadChildren: async () => {
        if (!count) return [vscNote('No faults', { icon: 'pass' })];
        return s.faults.map((f) => vscNote(f, { icon: 'warning', tooltip: 'Run doctor for the full text' }));
      },
    });
  }

  missingNode(entry) {
    const missingNames = Object.keys(entry.status.missing);
    return vscNote(missingNames.length ? `Missing programs (${missingNames.length})` : 'Missing programs', {
      icon: missingNames.length ? 'tools' : 'pass',
      loadChildren: async () => {
        if (!missingNames.length) return [vscNote('Every program is there', { icon: 'pass' })];
        const cli = vscCurrentCli();
        if (!cli) return [vscNote('GithubMaster command not found', { icon: 'error' })];
        try {
          if (!this.programs) {
            const raw = await vscRunApi(cli, ['programs', entry.path], entry.path);
            this.programs = vscNormalizePrograms(raw);
          }
          const missing = this.programs.filter((p) => !p.there);
          if (!missing.length) return [vscNote('Every program is there', { icon: 'pass' })];
          return missing.map((p) => {
            const node = vscNote(p.name, {
              icon: 'package',
              description: p.command || 'no install command listed',
              tooltip: `${p.what}\nNeeded by: ${p.neededBy.join(', ') || 'a piece'}\n${p.command}`,
              contextValue: 'ghmMissing',
            });
            node.programName = p.name;
            return node;
          });
        } catch (err) {
          return [vscNote(err.message, { icon: 'error' })];
        }
      },
    });
  }

  stacksNode() {
    return vscNote('Stacks', {
      icon: 'library',
      loadChildren: async () => {
        const cli = vscCurrentCli();
        if (!cli) return [vscNote('GithubMaster command not found', { icon: 'error' })];
        try {
          if (!this.stacks) {
            const raw = await vscRunApi(cli, ['stacks'], undefined);
            this.stacks = vscNormalizeStacks(raw);
          }
          if (!this.stacks.length) return [vscNote('No stacks listed', { icon: 'info' })];
          return this.stacks.map((s) => {
            const node = vscNote(s.name, {
              icon: 'symbol-namespace',
              description: s.for,
              tooltip: `${s.for}\n${vscPlural(s.pieces.length, 'piece')}:\n${s.pieces.join('\n')}`,
              contextValue: 'ghmStack',
            });
            node.stackName = s.name;
            return node;
          });
        } catch (err) {
          return [vscNote(err.message, { icon: 'error' })];
        }
      },
    });
  }
}

function vscCreateTree(context) {
  const provider = new VscTreeProvider();
  const view = vscode.window.createTreeView('githubmaster.workspace', {
    treeDataProvider: provider,
    showCollapseAll: true,
  });
  context.subscriptions.push(view, provider.changed, vscOnState(() => provider.refresh()));
  return provider;
}

module.exports = { vscCreateTree, VscTreeProvider };
