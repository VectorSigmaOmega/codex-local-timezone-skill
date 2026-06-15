#!/usr/bin/env python3

"""Patch the installed Codex launcher so it defaults to a specific TZ."""

from __future__ import annotations

import argparse
import glob
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None


DEFAULT_TIMEZONE = "Asia/Kolkata"
MANAGED_COMMENT = (
    "  // Default Codex's process-local timezone so TUI timestamps "
    "use the requested IANA zone.\n"
)
TZ_BLOCK_RE = re.compile(
    r"(?ms)^(?P<indent>[ \t]*)(?:// Default Codex's process-local timezone.*\n)?"
    r"(?P=indent)TZ:\s*process\.env\.TZ\s*\|\|\s*\"(?P<zone>[^\"]+)\",\s*$"
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Patch the installed Codex launcher to set a default TZ for the "
            "native Codex process."
        )
    )
    parser.add_argument(
        "--timezone",
        default=DEFAULT_TIMEZONE,
        help=f"IANA timezone name to set in the launcher (default: {DEFAULT_TIMEZONE})",
    )
    parser.add_argument(
        "--launcher-path",
        help="Path to the installed codex.js launcher. Auto-detected when omitted.",
    )
    parser.add_argument(
        "--backup-dir",
        default="~/.codex/skill-state/codex-local-timezone/backups",
        help="Directory for timestamped backups of the original launcher.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print what would change without writing the launcher.",
    )
    return parser.parse_args()


def validate_timezone(name: str) -> None:
    if ZoneInfo is None:
        return
    try:
        ZoneInfo(name)
    except Exception as exc:  # pragma: no cover - exact error text is platform-specific
        raise SystemExit(f"Invalid IANA timezone: {name}") from exc


def run_capture(*args: str) -> str | None:
    try:
        completed = subprocess.run(
            args,
            check=False,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        return None
    if completed.returncode != 0:
        return None
    return completed.stdout.strip() or None


def candidate_paths_from_codex() -> list[Path]:
    candidates: list[Path] = []
    codex_exe = shutil.which("codex")
    if not codex_exe:
        return candidates

    resolved = Path(codex_exe).expanduser().resolve()
    if resolved.name == "codex.js":
        candidates.append(resolved)

    for parent in resolved.parents:
        for relative in (
            "lib/node_modules/@openai/codex/bin/codex.js",
            "node_modules/@openai/codex/bin/codex.js",
            "@openai/codex/bin/codex.js",
        ):
            candidate = parent / relative
            if candidate.exists():
                candidates.append(candidate.resolve())
    return candidates


def candidate_paths_from_package_managers() -> list[Path]:
    candidates: list[Path] = []
    for command in (("npm", "root", "-g"), ("pnpm", "root", "-g")):
        root = run_capture(*command)
        if not root:
            continue
        candidate = Path(root).expanduser() / "@openai/codex/bin/codex.js"
        if candidate.exists():
            candidates.append(candidate.resolve())
    return candidates


def candidate_paths_from_common_locations() -> list[Path]:
    patterns = (
        "~/.local/share/fnm/node-versions/*/installation/lib/node_modules/@openai/codex/bin/codex.js",
        "~/.nvm/versions/node/*/lib/node_modules/@openai/codex/bin/codex.js",
        "/usr/local/lib/node_modules/@openai/codex/bin/codex.js",
        "/opt/homebrew/lib/node_modules/@openai/codex/bin/codex.js",
    )
    candidates: list[Path] = []
    for pattern in patterns:
        for raw_candidate in glob.glob(str(Path(pattern).expanduser())):
            candidate = Path(raw_candidate)
            if candidate.exists():
                candidates.append(candidate.resolve())
    return candidates


def detect_launcher_path(explicit_path: str | None) -> Path:
    if explicit_path:
        path = Path(explicit_path).expanduser().resolve()
        if not path.exists():
            raise SystemExit(f"Launcher path does not exist: {path}")
        return path

    seen: set[Path] = set()
    ordered: list[Path] = []
    for candidate in (
        candidate_paths_from_codex()
        + candidate_paths_from_package_managers()
        + candidate_paths_from_common_locations()
    ):
        if candidate not in seen:
            ordered.append(candidate)
            seen.add(candidate)

    if not ordered:
        raise SystemExit(
            "Could not auto-detect the installed codex.js launcher. "
            "Pass --launcher-path explicitly."
        )
    return ordered[0]


def read_launcher(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def patch_launcher(content: str, timezone_name: str) -> tuple[str, str | None]:
    env_match = re.search(r"const env = \{\n(?P<body>.*?)\n\};", content, re.DOTALL)
    if not env_match:
        raise SystemExit("Could not find the Codex launcher env block.")

    body = env_match.group("body")
    indent = "  "
    previous_timezone: str | None = None

    replacement_block = (
        f"{MANAGED_COMMENT}{indent}TZ: process.env.TZ || \"{timezone_name}\","
    )

    block_match = TZ_BLOCK_RE.search(body)

    if block_match:
        previous_timezone = block_match.group("zone")
        body = TZ_BLOCK_RE.sub(replacement_block, body, count=1)
    else:
        marker = f"{indent}...process.env,"
        if marker not in body:
            raise SystemExit(
                "Could not find the `...process.env,` marker in the launcher env block."
            )
        body = body.replace(
            marker,
            f"{marker}\n{MANAGED_COMMENT}{indent}TZ: process.env.TZ || \"{timezone_name}\",",
            1,
        )

    start, end = env_match.span("body")
    updated = content[:start] + body + content[end:]
    return updated, previous_timezone


def write_backup(launcher_path: Path, backup_dir: Path) -> Path:
    backup_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup_path = backup_dir / f"{launcher_path.name}.{timestamp}.orig"
    shutil.copy2(launcher_path, backup_path)
    return backup_path


def main() -> int:
    args = parse_args()
    validate_timezone(args.timezone)

    launcher_path = detect_launcher_path(args.launcher_path)
    backup_dir = Path(args.backup_dir).expanduser()
    original = read_launcher(launcher_path)
    updated, previous_timezone = patch_launcher(original, args.timezone)

    if original == updated:
        print(f"No change needed: {launcher_path}")
        print(f"Timezone already set to: {args.timezone}")
        return 0

    if args.dry_run:
        print(f"Would patch: {launcher_path}")
        if previous_timezone:
            print(f"Previous timezone: {previous_timezone}")
        else:
            print("Previous timezone: not set by launcher")
        print(f"New timezone: {args.timezone}")
        print(f"Backup directory: {backup_dir}")
        return 0

    backup_path = write_backup(launcher_path, backup_dir)
    launcher_path.write_text(updated, encoding="utf-8")

    print(f"Patched: {launcher_path}")
    if previous_timezone:
        print(f"Previous timezone: {previous_timezone}")
    else:
        print("Previous timezone: not set by launcher")
    print(f"New timezone: {args.timezone}")
    print(f"Backup: {backup_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
