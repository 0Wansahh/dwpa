"""Configuration management for DWPA.

Stores user settings as JSON in a platform-appropriate config directory.
Settings use dot-notation keys (e.g. "output.format") so the CLI can
get/set individual values without exposing the whole dict.

Defaults:

    output.format:   "text"  (default report format)
    output.color:    false
    scan.exclude:    common VCS/cache/build dirs
    issues.max_lines: 500    (file size threshold for complex-file flag)
"""

import json
import os
import sys
from typing import Any


DEFAULTS: dict[str, Any] = {
    "output": {
        "format": "text",
        "color": False,
    },
    "scan": {
        "exclude": [
            ".git",
            ".hg",
            ".svn",
            "node_modules",
            "__pycache__",
            ".venv",
            "venv",
            "env",
            ".env",
            "dist",
            "build",
            ".pytest_cache",
            ".mypy_cache",
            ".tox",
            ".idea",
            ".vscode",
        ],
    },
    "issues": {
        "max_lines": 500,
    },
}


def get_config_dir() -> str:
    """Return the directory where DWPA stores its config file."""
    xdg = os.environ.get("XDG_CONFIG_HOME")
    if xdg:
        return os.path.join(xdg, "dwpa")
    return os.path.join(os.path.expanduser("~"), ".config", "dwpa")


def get_config_path() -> str:
    """Return the absolute path to the DWPA config file."""
    return os.path.join(get_config_dir(), "config.json")


def _deep_merge(base: dict, override: dict) -> dict:
    """Merge *override* into *base*, recursing into nested dicts."""
    result = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def load_config() -> dict[str, Any]:
    """Load config from disk, falling back to defaults for missing keys."""
    path = get_config_path()
    if not os.path.exists(path):
        return json.loads(json.dumps(DEFAULTS))
    try:
        with open(path, "r", encoding="utf-8") as f:
            user_cfg = json.load(f)
        return _deep_merge(DEFAULTS, user_cfg)
    except (json.JSONDecodeError, OSError):
        return json.loads(json.dumps(DEFAULTS))


def save_config(config: dict[str, Any]) -> str:
    """Write *config* to disk, creating parent dirs. Returns the path."""
    path = get_config_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    return path


def get_value(config: dict[str, Any], key: str) -> Any | None:
    """Get a value by dot-notation key, e.g. 'output.format'."""
    node: Any = config
    for part in key.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def set_value(config: dict[str, Any], key: str, value: Any) -> bool:
    """Set a value by dot-notation key. Returns True if the key exists.

    Unknown keys are rejected to avoid silently creating typos.
    """
    parts = key.split(".")
    node = config
    for part in parts[:-1]:
        if not isinstance(node, dict) or part not in node:
            return False
        node = node[part]
    if not isinstance(node, dict) or parts[-1] not in node:
        return False
    node[parts[-1]] = value
    return True


def parse_value(raw: str) -> Any:
    """Coerce a CLI string to the typed value it represents."""
    low = raw.lower()
    if low in ("true", "false"):
        return low == "true"
    if low in ("null", "none"):
        return None
    try:
        if "." in raw:
            return float(raw)
        return int(raw)
    except ValueError:
        return raw


def reset_config() -> str:
    """Delete the config file so next load returns defaults."""
    path = get_config_path()
    if os.path.exists(path):
        os.remove(path)
    return path


def format_config(config: dict[str, Any]) -> str:
    """Render config as a readable plain-text block."""
    lines = [
        "DWPA Configuration",
        "=" * 60,
        f"Config file: {get_config_path()}",
        f"Config exists: {os.path.exists(get_config_path())}",
        "",
    ]

    def walk(node: dict[str, Any], prefix: str = "") -> None:
        for key, value in node.items():
            full = f"{prefix}.{key}" if prefix else key
            if isinstance(value, dict):
                lines.append(f"{full}:")
                walk(value, full)
            elif isinstance(value, list):
                lines.append(f"{full}: [{', '.join(str(v) for v in value)}]")
            else:
                lines.append(f"{full}: {value}")

    walk(config)
    return "\n".join(lines)