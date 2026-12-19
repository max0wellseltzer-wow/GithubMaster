// Small pure helpers for text the extension shows or types into a terminal: shell quoting, the one-line
// installer for each system, the status bar words, and plain plurals and numbers. No vscode import.

const INSTALL_PS1 = 'https://raw.githubusercontent.com/max0wellseltzer-wow/GithubMaster/master/install/install.ps1';
const INSTALL_SH = 'https://raw.githubusercontent.com/max0wellseltzer-wow/GithubMaster/master/install/install.sh';

// The one-line installer for a system: PowerShell on Windows, curl and sh everywhere else.
function vscOneLineInstall(platform) {
  if (platform === 'win32') return `irm ${INSTALL_PS1} | iex`;
  return `curl -fsSL ${INSTALL_SH} | sh`;
}

// One argument, quoted for PowerShell (single quotes, doubled) or for POSIX sh (single quotes, escaped).
function vscQuoteArg(arg, platform) {
  const s = String(arg);
  if (platform === 'win32') return "'" + s.replace(/'/g, "''") + "'";
  if (/^[A-Za-z0-9_\/.:=@%+,-]+$/.test(s)) return s;
  return "'" + s.replace(/'/g, "'\\''") + "'";
}

// A full command line. PowerShell needs the call operator in front of a quoted program.
function vscCommandLine(exe, args, platform) {
  const parts = [exe, ...args].map((a) => vscQuoteArg(a, platform));
  return platform === 'win32' ? '& ' + parts.join(' ') : parts.join(' ');
}

// The shell line that runs GithubMaster with these arguments, for a terminal.
function vscGhmLine(cli, args, platform) {
  return vscCommandLine(cli.exe, [...cli.args, ...args], platform);
}

// Runs several command lines one after another, stopping at the first failure.
function vscJoinSteps(lines, platform) {
  if (lines.length === 0) return '';
  if (lines.length === 1) return lines[0];
  if (platform === 'win32') {
    return lines.reduce((acc, line) => `${acc}; if ($LASTEXITCODE -eq 0) { ${line} }`);
  }
  return lines.join(' && ');
}

function vscPlural(n, word) {
  return `${n} ${word}${n === 1 ? '' : 's'}`;
}

// 1234567 -> 1,234,567
function vscFormatCount(n) {
  return String(Math.round(Number(n) || 0)).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
}

// The status bar item for the folder that is in front. entry is the state of one workspace folder:
// {name, hasGhm, error, status: {faults, alive}} or null when no folder is open.
function vscBarView(entry) {
  if (!entry) {
    return { text: 'GHM', tooltip: 'Open a folder to see its GithubMaster state.', state: 'none' };
  }
  if (!entry.hasGhm) {
    return {
      text: 'GHM +',
      tooltip: `GithubMaster is not set up in ${entry.name} yet. Click to set it up.`,
      state: 'plus',
    };
  }
  if (entry.error || !entry.status) {
    const why = entry.error || 'no answer';
    return {
      text: 'GHM ?',
      tooltip: `GithubMaster could not check ${entry.name}: ${why}. Click for help.`,
      state: 'unknown',
    };
  }
  const n = entry.status.faults.length;
  if (entry.status.alive && n === 0) {
    return { text: 'GHM ✓', tooltip: `GithubMaster in ${entry.name}: all good. Click for details.`, state: 'ok' };
  }
  return {
    text: n ? `GHM ✗ ${n}` : 'GHM ✗',
    tooltip: `${vscPlural(n, 'fault')} in ${entry.name}. Click to see them.`,
    state: 'fault',
  };
}

module.exports = {
  vscOneLineInstall,
  vscQuoteArg,
  vscCommandLine,
  vscGhmLine,
  vscJoinSteps,
  vscPlural,
  vscFormatCount,
  vscBarView,
  INSTALL_PS1,
  INSTALL_SH,
};
