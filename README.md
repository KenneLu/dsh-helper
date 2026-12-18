# dsh-helper v1.8.15

**English** | [简体中文](README.zh-CN.md)

Windows tray tool that manages DeepSeek Harness's `dsh web` from a right-click menu: start, stop, restart, open the panel, copy the panel URL, inspect the installed `dsh` version and upgrade compatibility, and refresh status. Status refresh runs every 1 minute by default and is adjustable from the menu. The port is fixed at `3080` by default (the official `dsh web` fallback port); only when that port is taken does the current launch fall back to an automatic port.

Key capabilities:

- **Managed process resilience**: managed `dsh web` stdout/stderr is redirected to `%LOCALAPPDATA%\dsh-helper\logs\dsh-output.log` and tailed asynchronously so exiting `dsh-helper` never breaks the pipe or triggers Node `EPIPE` crashes in `dsh`.
- **DSH version & upgrade assistant**: displays the current `dsh` version in the tray menu, runs offline plugin compatibility checks (`engines.dsh` / `peerDependencies`) against target versions, generates an upgrade checklist report, and opens the local upgrade guide (`doc/dsh-upgrade-guide.md`).
- **Startup hardening**: a blocked or unwritable log path falls back safely instead of crashing startup; a second instance writes `show.request` and exits silently so the resident instance notifies the user; denied tray creation shows a readable dialog and writes a crash log (`logs/crash/`, falling back to `%TEMP%\dsh-helper\crash\`).
- **Bilingual UI**: the tray menu, notifications, dialogs, status lines, and error messages support Chinese and English via `locales/zh.json` and `locales/en.json`. The **"Language / 语言"** menu item toggles immediately and persists `language` in `config.json` (`auto` follows the Windows UI language).
- **Autostart**: managed via per-user `HKCU\...\Run\dsh-helper`, preferring the stable install path (`%LOCALAPPDATA%\dsh-helper\app\dsh-helper.exe`) when present and automatically repairing stale paths on startup. The registry is the single source of truth; autostart is not duplicated in `config.json`.
- **Online updates**: checks GitHub Releases (24-hour throttle on startup, or manual check via menu), downloads and verifies zip + sha256 with a progress dialog, and applies the replacement when the tray exits.
- **User data area & Launch Token protection**: config and logs live in `%LOCALAPPDATA%\dsh-helper\` (`config.json` and `logs/`, rotated at 1 MB × 3 backups). Launch tokens are masked (`••••••`) across the tray menu, notifications, and logs; the full URL is kept only for browser launch and explicit **"Copy panel URL"**.

## Running

Launch `release\dsh-helper-<version>\dsh-helper.exe`. A grey whale icon appears in the tray; once dsh is running the whale turns blue with a soft warm-gold spout.

**Single instance only**: double-clicking again does not open a second tray — it shows a notice and cancels that launch.

Right-click menu:

| Menu item | Description |
|---|---|
| Status | Shows whether dsh is stopped, starting, running, stopping, or in error |
| Current panel | Shows the actual listening address, with the token masked (`••••••`) |
| Copy panel URL | Copies the full URL (including the token) to the clipboard — the only way to get it |
| Check for dsh-helper updates | Queries GitHub Releases and notifies on the result |
| Download and update dsh-helper | Downloads the new version (sha256 verified); applied after you quit the tray |
| Start dsh Web | Runs `dsh.cmd web --no-open --host 127.0.0.1 --port 3080` (falls back to a free port if 3080 is busy); opens the panel once ready |
| Stop dsh Web | Sends Ctrl+C for a graceful dsh exit (up to 8 s), then force-kills the process tree on timeout |
| Restart dsh Web | Graceful stop, then restart on the configured port (default 3080); opens the panel on success |
| Open dsh panel | Opens the current URL in the default browser (also the double-click default action) |
| Refresh status | Re-scans dsh processes and listening ports |
| Autostart | Per-user HKCU Run key (`HKCU\...\Run\dsh-helper`), no admin required; checked = the key exists. Packaged builds prefer the stable install location; a key pointing at a deleted exe is repaired silently on the next start |
| Start dsh Web on launch | Starts dsh Web automatically after dsh-helper starts |
| Open config file | Opens the runtime config |
| dsh.cmd path | Submenu: open path, auto-detect, choose path |
| Open log folder | Opens the running log directory |
| Status refresh interval | 5 s / 20 s / 1 min / 5 min / 10 min, written back to `config.json` |
| Language / 语言 | Switches the whole UI between Chinese and English; saved to `config.json` and applied immediately (menu rebuilt) |
| Quit | Gracefully stops dsh first (up to 8 s), then exits; greyed out while waiting |

Icon states: grey whale and spout when dsh is not running; original blue whale with a soft warm-gold spout when it is.

## Design notes

- Only a confirmed `dsh.cmd` path from the config is used; on first start or when the path goes stale it is auto-detected via PATH and npm environment variables.
- Single instance: a named mutex (`Local\dsh-helper-single-instance`) pins the tray process to one. The mutex is kernel-managed and released when the process dies. One instance only — multiple trays would each watch the same dsh with contradictory state, and **every instance's "Quit" stops dsh first**. The guard fails open (better an extra tray than an app that won't start).
- Before starting, existing `dsh web` processes are scanned; if a panel is already up, its URL is adopted instead of creating a second service.
- Stop, restart, and quit all send `Ctrl+C` to the dsh process tree first for the official graceful exit: dsh disposes plugins and flushes sessions so no memory or session data is lost. Up to 8 seconds, then `taskkill /T /F` cleans up the tree. `Ctrl+C` is broadcast exactly **once** (a second signal in the same console makes dsh skip flushing). Attaching/detaching the console rebinds standard handles — they must be restored, or every later `subprocess.run` throws `WinError 6`.
- The actual URL is identified from both dsh's startup output and the local listening port.
- Compatible with DSH 0.1.2+ token URLs: `?token=...` is kept, and the 3xx token-to-cookie exchange is treated as "service ready".
- The panel opens once automatically after a successful start; a browser-handoff failure only notifies and never turns the dsh start into an error.
- The current URL lives only in memory and the menu — no accounts, passwords, or external services.

## Configuration

`config.json` lives in the user data directory (`%LOCALAPPDATA%\dsh-helper\`):

```json
{
  "dsh_cmd": "",
  "host": "127.0.0.1",
  "port": 3080,
  "status_refresh_interval_sec": 60,
  "start_on_launch": false,
  "quit_stop_dsh": false,
  "language": "auto"
}
```

Autostart is **not** stored here: its single source of truth is the `HKCU\...\Run\dsh-helper` registry value. `quit_stop_dsh` is the persisted "also stop dsh on quit" checkbox (default off). `language` is `auto` (follow the Windows UI language), `zh`, or `en`, written by the "Language / 语言" menu item and preserved across configuration saves.

`port` defaults to `3080` (the official dsh web fallback port, matching the VS Code extension). Before starting, the port is probed: free means it is used as-is; **taken means this launch falls back to a free port**, with the reason in the notification and log. `0` means never fix a port — dsh/the OS picks a free one each time. Avoid the Windows dynamic range (49152–65535) or a random ephemeral port may steal it.

An empty `dsh_cmd` means dsh is not configured yet. It is auto-detected on first start or when the configured path goes stale; picking a new dsh.cmd runs `dsh.cmd web --help` as validation without starting the web service.

`status_refresh_interval_sec` accepts `5`, `20`, `60`, `300`, or `600`; default `60`.

"Auto-detect" searches the existing configured path, the Windows PATH, and common npm directories, validating each candidate with `dsh.cmd web --help`; the first valid path is written to the config. If none validates, the old config is kept.

## Packaging

`build.bat` auto-detects Python (`PYTHON_EXE` if set, then `python` on `PATH`, then `py -3`) and builds with PyInstaller:

```text
build.bat nopause
```

`build.bat` runs syntax/i18n/unit checks and local update verification, builds an `onedir/noconsole` package into `release\dsh-helper-<version>\`, then runs `--smoke` to verify the dsh command and port selection. Local builds guard against overwriting the directory of a currently running instance.

Official releases are built by CI: push a `v<semver>` tag (e.g. `v1.8.15`) and the release workflow publishes a zip + sha256 on GitHub Releases. The shipped executable is named `dsh-helper.exe` (without a version number), with version metadata embedded in the PE file properties.

## Current scope and limitations

- **In-place updates**: the updater replaces files inside the current installation directory; automatic migration into `%LOCALAPPDATA%\dsh-helper\app\` is not yet implemented.
- **Tray-only preferences**: configuration preferences (autostart, start-on-launch, refresh interval, language, quit cleanup) live in the tray menu rather than a separate settings window.
- **Shared template**: `src/template/` is a git submodule shared across the helper tools; fresh clones require `git clone --recurse-submodules`. Tool-specific parameters live in `src/app_params.py`.

## FAQ

- **Menu says dsh.cmd not found**: use "dsh.cmd path → Auto-detect", or "Choose path" to point at the real dsh.cmd.
- **URL changed after starting**: with the default fixed 3080 it no longer changes; only a fallback to an automatic port changes it — use "Copy panel URL" for the latest address (the notification and log explain the fallback).
- **Want a fixed address**: 3080 is fixed by default; to change it, set `config.json`'s `port` to a free port outside 49152–65535.
- **DSH 0.1.2+ token URLs**: never hand-edit `?token=...` out of the URL; a fresh token is generated on each restart.
- **What happens to dsh on Quit**: Quit first opens a confirm dialog with a "Also stop the current dsh service" checkbox. The choice is remembered the moment you toggle it (default: off — dsh keeps running after the tray exits; that is a normal, healthy state and the tray re-adopts the service on its next start). If the checkbox is on, dsh is stopped gracefully first (up to 8 s) so plugins dispose and sessions flush, then the tray exits. During those 8 seconds the status line shows "Stopping", the icon turns grey, and Start/Stop/Restart/Quit are all disabled — intentional; let it finish.
- **Autostart points at an old package**: the tool repairs itself (unreleased change; verified on the frozen build). If the Run key points at an exe that no longer exists (an old package folder was deleted, or the folder was renamed), the next start silently rewrites the key to the current path (or to the stable install location when one exists) and logs `autostart migrated`. When no Run value exists at all, nothing is written — the tool never creates an autostart entry by itself. Toggle "Autostart" off and on again to force a rewrite.
- **A notice says "already running" after double-clicking**: one tray instance is already alive (the whale in the notification area); the single-instance guard cancelled this launch.
- **Correct order when switching versions**: quit the old instance before starting the new package. The mutex name is fixed and version-less, so all versions from 1.5 on mutually block across versions — starting a new package while an old one runs shows "already running". Versions 1.4 and earlier have no guard. Since 1.7.0, the in-app updater handles this: quit the tray and it swaps and restarts for you.
- **Tray right-click unresponsive / menu clicks do nothing**: known 1.4/1.5 bug — graceful stop left dangling console handles, `subprocess` threw `WinError 6`, and the exception escaping a menu callback stalled menu rendering. **Fixed in 1.6** (handles restored; query failures only log). Kill `dsh-helper-*.exe` from Task Manager if you hit it; dsh is unaffected.
