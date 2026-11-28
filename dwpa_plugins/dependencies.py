"""Dependencies engine: detect and parse project dependency files.

Supports:
- requirements.txt, setup.py, pyproject.toml  (Python)
- package.json                                   (JavaScript / Node)
- Cargo.toml                                     (Rust)
- Gemfile                                        (Ruby)
- go.mod                                         (Go)
- composer.json                                  (PHP)

`tomllib` (stdlib, 3.11+) is used for TOML files; a lightweight fallback
parser handles `requirements.txt` line-by-line.
"""

import os
import json
import re
from collections import defaultdict

from dwpa_core.engine_base import BaseEngine, register


# Map filename → (ecosystem_label, parser_key)
_DEP_FILES: dict[str, tuple[str, str]] = {
    "requirements.txt":      ("python", "requirements_txt"),
    "requirements-dev.txt":  ("python", "requirements_txt"),
    "setup.py":              ("python", "setup_py"),
    "pyproject.toml":        ("python", "pyproject_toml"),
    "package.json":          ("javascript", "package_json"),
    "Cargo.toml":            ("rust", "cargo_toml"),
    "Cargo.lock":            ("rust", "cargo_toml"),
    "Gemfile":               ("ruby", "generic"),
    "go.mod":                ("go", "go_mod"),
    "composer.json":         ("php", "composer_json"),
}


def _parse_requirements(content: str) -> list[dict]:
    """Parse a requirements.txt-style file into a list of {name, spec} dicts."""
    deps: list[dict] = []
    for raw in content.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("-"):
            continue
        # Strip inline comments
        line = line.split("  #", 1)[0].strip()
        # Extract name and version spec
        m = re.match(r"^([A-Za-z0-9_.\-]+)\s*(.*)$", line)
        if m:
            name = m.group(1)
            spec = m.group(2).strip()
            deps.append({"name": name, "spec": spec})
    return deps


def _parse_package_json(content: str) -> dict:
    """Parse package.json and return {runtime: [...], dev: [...]}.
    Each entry is {name, version}.
    """
    result: dict = {"runtime": [], "dev": []}
    try:
        data = json.loads(content)
        for pkg, ver in (data.get("dependencies") or {}).items():
            result["runtime"].append({"name": pkg, "version": ver})
        for pkg, ver in (data.get("devDependencies") or {}).items():
            result["dev"].append({"name": pkg, "version": ver})
    except json.JSONDecodeError:
        pass
    return result


def _parse_pyproject_toml(content: str) -> list[dict]:
    """Parse pyproject.toml [project.dependencies] list."""
    deps: list[dict] = []
    try:
        import tomllib
        data = tomllib.loads(content)
        raw = data.get("project", {}).get("dependencies", [])
        for item in raw:
            m = re.match(r"^([A-Za-z0-9_.\-]+)\s*(.*)$", str(item))
            if m:
                deps.append({"name": m.group(1), "spec": m.group(2).strip()})
    except Exception:
        pass
    return deps


def _parse_cargo_toml(content: str) -> dict:
    """Parse Cargo.toml [dependencies] and [dev-dependencies]."""
    result: dict = {"runtime": [], "dev": []}
    try:
        import tomllib
        data = tomllib.loads(content)
        for pkg, spec in (data.get("dependencies") or {}).items():
            if isinstance(spec, dict):
                result["runtime"].append({"name": pkg, "version": spec.get("version", "")})
            else:
                result["runtime"].append({"name": pkg, "version": str(spec)})
        for pkg, spec in (data.get("dev-dependencies") or {}).items():
            if isinstance(spec, dict):
                result["dev"].append({"name": pkg, "version": spec.get("version", "")})
            else:
                result["dev"].append({"name": pkg, "version": str(spec)})
    except Exception:
        pass
    return result


def _parse_composer_json(content: str) -> dict:
    """Parse composer.json require / require-dev sections."""
    result: dict = {"runtime": [], "dev": []}
    try:
        data = json.loads(content)
        for pkg, ver in (data.get("require") or {}).items():
            if pkg != "php":  # skip PHP version constraint
                result["runtime"].append({"name": pkg, "version": ver})
        for pkg, ver in (data.get("require-dev") or {}).items():
            result["dev"].append({"name": pkg, "version": ver})
    except json.JSONDecodeError:
        pass
    return result


def _parse_go_mod(content: str) -> list[dict]:
    """Extract require lines from go.mod."""
    deps: list[dict] = []
    in_require_block = False
    for raw in content.splitlines():
        line = raw.strip()
        if line.startswith("require ("):
            in_require_block = True
            continue
        if in_require_block and line == ")":
            in_require_block = False
            continue
        if in_require_block:
            m = re.match(r"^([\w\-]+)\s+(.+)$", line)
            if m:
                deps.append({"name": m.group(1), "version": m.group(2)})
    return deps


_PARSERS: dict[str, object] = {
    "requirements_txt": _parse_requirements,
    "package_json":     _parse_package_json,
    "pyproject_toml":   _parse_pyproject_toml,
    "cargo_toml":       _parse_cargo_toml,
    "composer_json":    _parse_composer_json,
    "go_mod":           _parse_go_mod,
    "setup_py":         lambda c: [],   # no structured extraction for now
    "generic":          lambda c: [],
}


@register("dependencies")
class DependenciesEngine(BaseEngine):
    """Engine that detects and parses project dependency files."""

    def analyze(self, path: str) -> dict:
        root = os.path.abspath(path)
        # ecosystem → parsed structure
        found: dict[str, dict] = {}

        for dirpath, _dirnames, filenames in os.walk(root):
            for fname in filenames:
                entry = _DEP_FILES.get(fname)
                if entry is None:
                    continue
                ecosystem, parser_key = entry
                fpath = os.path.join(dirpath, fname)
                try:
                    with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()
                except OSError:
                    continue

                parsed = _PARSERS.get(parser_key)
                result = parsed(content) if callable(parsed) else []

                # Merge: if ecosystem already seen, combine package lists
                if ecosystem in found:
                    self._merge(found[ecosystem], result)
                else:
                    found[ecosystem] = self._normalise(result)

        # Build findings
        dependency_types: dict[str, object] = {}
        all_packages: list[dict] = []
        if not found:
            dependency_types["none"] = "No dependency files detected"
        else:
            for eco, data in found.items():
                dependency_types[eco] = data
                pkgs = data.get("runtime", []) if isinstance(data, dict) else data
                all_packages.extend(pkgs)

        ecosystems = sorted(found.keys())

        findings = {
            "dependency_types": dependency_types,
            "ecosystems": ecosystems,
            "package_count": len(all_packages),
        }
        return {
            "engine": "dependencies",
            "version": self.version(),
            "findings": findings,
            "metadata": {},
        }

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _normalise(result) -> dict:
        """Normalise a parser's return value into a consistent dict shape.

        Parsers return either:
        - list[dict]  → {"runtime": [...], "dev": []}
        - dict        → pass through
        """
        if isinstance(result, dict):
            return result
        if isinstance(result, list):
            return {"runtime": result, "dev": []}
        return {"runtime": [], "dev": []}

    @staticmethod
    def _merge(target: dict, source: dict) -> None:
        target["runtime"].extend(source.get("runtime", []))
        target["dev"].extend(source.get("dev", []))
