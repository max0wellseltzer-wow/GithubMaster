# Wave 2-F: `ghm` on PATH in cloud sessions (2026-12-19)

## How `ghm` gets there today

1. `install/cloud-setup.sh` (the environment's setup script) runs `install/install.sh`: `uv tool install` of
   GithubMaster, then `ghm setup`. Needs network (GitHub, uv, PyPI).
2. If `ghm` still is not found, it writes a shim to `$HOME/.local/bin/ghm` (`ghm_shim`, also `sh cloud-setup.sh
   --shim <clone>`) pointing at the GithubMaster clone it finds beside it.
3. `loadout/cloudGHM.py` repeats the shim step, but only after the slow steps (graphify via uv, rtk via cargo,
   caveman plugin, presets): a setup cut at its time limit before then leaves no `ghm`.

In this container: `/root/.local/bin/ghm` is that shim, and `/root/.local/bin` is on PATH. Both ways put `ghm` in
`$HOME/.local/bin`, which is on PATH only when the image's shell puts it there; `/usr/local/bin` is always on
PATH, and the setup script runs as root.

## The one line

First line of the environment's setup script (it starts in the folder that holds the checkouts). No network,
under a second, never fails the setup:

```sh
[ -f GithubMaster/loadout/ghmGHM.py ] && printf '#!/bin/sh\nexec python3 -B "%s/loadout/ghmGHM.py" "$@"\n' "$PWD/GithubMaster" > /usr/local/bin/ghm && chmod +x /usr/local/bin/ghm || true
```

Tested here with the target swapped for a scratch folder (not `/usr/local/bin`: the environment was left as it
was), from `/home/user`, under `PATH=<scratch>:/usr/local/bin:/usr/bin:/bin` (no `~/.local/bin`): `command -v ghm`
found it and `ghm contract` printed the contract, exit 0.

A later `uv tool install` (install.sh) puts the real `ghm` in `~/.local/bin`; when that is earlier on PATH it
wins, and the shim stays only as the fallback. Not changed: the environment, `cloud-setup.sh`, `cloudGHM.py`
(moving its shim step first, or writing to `/usr/local/bin` there too, is the durable fix; Max's call).
