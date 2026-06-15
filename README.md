# Codex Local Timezone Skill

Version: `1.0.0`

Tested with: `codex-cli 0.139.0`

License: MIT

This repository publishes the `codex-local-timezone` skill for Codex. It lets you restore or change the Codex CLI launcher timezone patch after a `codex update` or reinstall removes it.

The skill works by patching the installed `codex.js` launcher so the native Codex process starts with a default `TZ` value such as `Asia/Kolkata`, `America/New_York`, or any other valid IANA timezone.

## Repository Layout

- `codex-local-timezone/SKILL.md`
  The skill instructions Codex reads.
- `codex-local-timezone/agents/openai.yaml`
  UI metadata for the skill.
- `codex-local-timezone/scripts/patch_codex_launcher_timezone.py`
  The helper script that detects and patches the installed Codex launcher.
- `VERSION`
  Repository release version.

## Install

Clone the repository and copy the skill into your Codex skills directory:

```bash
git clone https://github.com/VectorSigmaOmega/codex-local-timezone-skill.git
mkdir -p ~/.codex/skills
cp -R codex-local-timezone-skill/codex-local-timezone ~/.codex/skills/
```

After that, Codex can use the skill by name.

## Use the Skill

Ask Codex to use the skill:

```text
Use $codex-local-timezone to restore my Codex timezone patch.
```

Or run the script directly:

```bash
python3 ~/.codex/skills/codex-local-timezone/scripts/patch_codex_launcher_timezone.py --timezone Asia/Kolkata
```

Use another timezone when needed:

```bash
python3 ~/.codex/skills/codex-local-timezone/scripts/patch_codex_launcher_timezone.py --timezone America/New_York
python3 ~/.codex/skills/codex-local-timezone/scripts/patch_codex_launcher_timezone.py --timezone Europe/Berlin
```

## Verify

The script patches the installed launcher so it contains a line like:

```js
TZ: process.env.TZ || "Asia/Kolkata",
```

Then reopen Codex and check `/status`, or run a light smoke check such as:

```bash
codex --version
codex --help
```

## Notes

- The script creates timestamped backups under `~/.codex/skill-state/codex-local-timezone/backups/` by default.
- The patch is idempotent. Running it again updates the managed timezone line instead of stacking duplicate changes.
- A future Codex update may overwrite the launcher file. If that happens, rerun the skill or the script.
- This is a launcher patch, not a documented `~/.codex/config.toml` setting.
