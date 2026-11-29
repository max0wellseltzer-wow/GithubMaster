// Finds the GithubMaster command (ghm, or the ghmGHM.py script it wraps) and runs it.
// The search order is: the githubmaster.command setting, ghm on the PATH, loadout/ghmGHM.py under GHM_HOME,
// and loadout/ghmGHM.py under ~/.githubmaster/home. The script branch is how this extension reaches the
// Python CLI when ghm itself is not installed on the PATH. JSON reads use execFile, with no shell.
const fs = require('fs');
const os = require('os');
const path = require('path');
const { execFile } = require('child_process');

const GHM_SCRIPT = path.join('loadout', 'ghmGHM.py');   // the Python CLI this extension runs as a fallback
const JSON_TIMEOUT_MS = 60000;
const TEXT_TIMEOUT_MS = 15 * 60000;

function vscDefaultDeps() {
  return { env: process.env, platform: process.platform, home: os.homedir(), isFile: vscIsFile };
}

function vscIsFile(p) {
  try {
    return fs.statSync(p).isFile();
  } catch (err) {
    return false;
  }
}

// A program on the PATH, or null. On Windows only .exe files count: a .cmd file cannot be run without a shell.
function vscFindOnPath(name, deps) {
  const exts = deps.platform === 'win32' ? ['.exe'] : [''];
  const dirs = String(deps.env.PATH || deps.env.Path || '').split(path.delimiter).filter(Boolean);
  for (const dir of dirs) {
    for (const ext of exts) {
      const p = path.join(dir, name + ext);
      if (deps.isFile(p)) return p;
    }
  }
  return null;
}

function vscPythonLaunchers(platform) {
  if (platform === 'win32') return [{ exe: 'python', args: [] }, { exe: 'py', args: ['-3'] }];
  return [{ exe: 'python3', args: [] }, { exe: 'python', args: [] }];
}

// The githubmaster.command setting: an array is program then arguments; a string is a file, or a program and
// its arguments split on spaces.
function vscParseSetting(setting, deps) {
  if (Array.isArray(setting)) {
    const parts = setting.map((s) => String(s).trim()).filter(Boolean);
    return parts.length ? { exe: parts[0], args: parts.slice(1) } : null;
  }
  const text = typeof setting === 'string' ? setting.trim() : '';
  if (!text) return null;
  if (deps.isFile(text)) return { exe: text, args: [] };
  const parts = text.split(/\s+/);
  return { exe: parts[0], args: parts.slice(1) };
}

// Every way this machine could run GithubMaster, best first. Pure: all filesystem access goes through deps.
function vscCliCandidates(setting, deps) {
  const out = [];
  const fromSetting = vscParseSetting(setting, deps);
  if (fromSetting) out.push({ label: 'the githubmaster.command setting', exe: fromSetting.exe, args: fromSetting.args });

  const onPath = vscFindOnPath('ghm', deps);
  if (onPath) out.push({ label: 'ghm on the PATH', exe: onPath, args: [] });

  const homes = [];
  if (deps.env.GHM_HOME) homes.push({ label: 'GHM_HOME', script: path.join(deps.env.GHM_HOME, GHM_SCRIPT) });
  homes.push({ label: '~/.githubmaster/home', script: path.join(deps.home, '.githubmaster', 'home', GHM_SCRIPT) });
  for (const home of homes) {
    if (!deps.isFile(home.script)) continue;
    for (const py of vscPythonLaunchers(deps.platform)) {
      const exe = vscFindOnPath(py.exe, deps);
      if (exe) {
        out.push({ label: `${home.label} with ${py.exe}`, exe, args: [...py.args, home.script] });
        break;
      }
    }
  }
  return out;
}

// The first way that works, or null when GithubMaster cannot be found.
function vscResolveCli(setting, deps) {
  const list = vscCliCandidates(setting, deps || vscDefaultDeps());
  return list[0] || null;
}

function vscCliError(message, notFound) {
  const err = new Error(message);
  err.notFound = !!notFound;
  return err;
}

function vscExplainExecError(err, stderr, cli) {
  if (err.code === 'ENOENT') return `Could not start ${cli.exe}. Is it installed?`;
  if (err.killed) return 'GithubMaster took too long and was stopped.';
  const text = String(stderr || '').trim();
  return text || err.message;
}

// Runs `ghm api <apiArgs>` and resolves with the parsed JSON document. Rejects with an Error whose message is
// the CLI's own {"error": "..."} text, or with notFound set when the program could not be started.
function vscRunApi(cli, apiArgs, cwd) {
  return new Promise((resolve, reject) => {
    const args = [...cli.args, 'api', ...apiArgs];
    const opts = { cwd: cwd || undefined, timeout: JSON_TIMEOUT_MS, maxBuffer: 32 * 1024 * 1024, windowsHide: true };
    execFile(cli.exe, args, opts, (err, stdout, stderr) => {
      const text = String(stdout || '').trim();
      let data = null;
      try {
        data = text ? JSON.parse(text) : null;
      } catch (e) {
        data = null;
      }
      if (data && typeof data === 'object' && typeof data.error === 'string') {
        return reject(vscCliError(data.error, false));
      }
      if (err) {
        return reject(vscCliError(vscExplainExecError(err, stderr, cli), err.code === 'ENOENT'));
      }
      if (data === null) {
        return reject(vscCliError('GithubMaster printed something that is not JSON: ' + text.slice(0, 200), false));
      }
      return resolve(data);
    });
  });
}

// Runs a GithubMaster command that prints text (doctor). Resolves even when the exit code is not 0.
function vscRunText(cli, args, cwd) {
  return new Promise((resolve) => {
    const opts = { cwd: cwd || undefined, timeout: TEXT_TIMEOUT_MS, maxBuffer: 64 * 1024 * 1024, windowsHide: true };
    execFile(cli.exe, [...cli.args, ...args], opts, (err, stdout, stderr) => {
      const code = err ? (typeof err.code === 'number' ? err.code : 1) : 0;
      resolve({ code, stdout: String(stdout || ''), stderr: String(stderr || '') });
    });
  });
}

module.exports = {
  vscCliCandidates,
  vscResolveCli,
  vscRunApi,
  vscRunText,
  vscDefaultDeps,
  GHM_SCRIPT,
};
