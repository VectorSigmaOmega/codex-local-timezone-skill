---
name: codex-local-timezone
description: Set, restore, change, or verify the Codex CLI local timezone by updating the installed launcher to set a default `TZ` value for the native Codex process. Use when Codex needs a specific local timezone such as `Asia/Kolkata` or `America/New_York`, when `/status` or other Codex TUI timestamps show the wrong timezone, or when a Codex update or reinstall removed the launcher patch.
---

# Codex Local Timezone

## Overview

Set a default local timezone for Codex by patching the installed launcher.
Restore that setting after updates when needed, or change it to a different IANA timezone later.
Use the bundled script instead of hand-editing the launcher whenever possible.

## Workflow

1. Confirm the desired timezone.
- Default to `Asia/Kolkata` only when the user clearly wants the same local fix as before and does not name another zone.
- Prefer canonical IANA names such as `Asia/Kolkata`, `America/Los_Angeles`, or `Europe/Berlin`.

2. Run the patch script.
- Primary command:

```bash
python3 ~/.codex/skills/codex-local-timezone/scripts/patch_codex_launcher_timezone.py --timezone Asia/Kolkata
```

- Use `--timezone <iana-zone>` to change the default zone.
- Use `--launcher-path <path>` only when auto-detection cannot find the installed `codex.js`.

3. Verify the change.
- Inspect the launcher if needed and confirm it contains a line like:

```js
TZ: process.env.TZ || "Asia/Kolkata",
```

- Run a light smoke check such as `codex --version` or `codex --help`.
- If the user specifically cares about `/status`, ask them to reopen Codex and check `/status`.

4. Explain the limitation.
- This is a launcher patch, not a documented Codex config setting.
- Future `codex update` or package reinstalls may overwrite the launcher file, so rerun this skill after updates.

## OS Support

- `Linux`: supported
- `macOS`: supported
- `Windows`: not currently supported or verified

On Windows, do not assume that `TZ=Asia/Kolkata` will work the same way. The current skill is designed for Unix-like installs and IANA timezone names.

## Notes

- The bundled script creates timestamped backups under `~/.codex/skill-state/codex-local-timezone/backups/` by default.
- If the launcher is already patched, rerunning the script is safe; it updates the managed `TZ` line in place.
- If Codex is installed in an unexpected location, inspect `which codex` and the current package layout before passing a custom `--launcher-path`.
- If sandboxing blocks writes to the global package install, request approval or run with the permissions needed to edit the installed launcher.

## Script

- `scripts/patch_codex_launcher_timezone.py`
  Detects the installed Codex launcher, stores a backup, inserts or updates the managed `TZ` line, and supports `--dry-run`.

## Failure Mode

If the script cannot find a launcher or the launcher layout changed, stop and inspect the installed package before editing anything manually. Do not guess at a compiled binary patch when only the JS launcher needs to change.
