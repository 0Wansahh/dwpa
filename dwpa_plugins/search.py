"""SearchEngine — find functions, classes, variables, and symbols."""

import os
import re
from typing import Any

from dwpa_core.engine_base import BaseEngine, register

# Regex patterns for each symbol type
_SYMBOL_PATTERNS: dict[str, re.Pattern] = {
    "function": re.compile(r"^\s*(?:def|async\s+def|function)\s+(\w+)\s*\(", re.MULTILINE),
    "class": re.compile(r"^\s*class\s+(\w+)\s*(?:\(|$)", re.MULTILINE),
    "variable": re.compile(r"^\s*(?:const|let|var)\s+(\w+)", re.MULTILINE),
}

# Language-specific extensions to scan
_SCANNABLE_EXTS = {
    ".py", ".js", ".ts", ".jsx", ".tsx", ".go", ".rs", ".java", ".c", ".cpp", ".h",
}

# System directories to skip
_SKIP_DIRS = {"__pycache__", ".git", ".venv", "venv", "node_modules", ".tox", ".mypy_cache", ".pytest_cache"}

# Max results per file
_MAX_RESULTS_PER_FILE = 100


@register("search")
class SearchEngine(BaseEngine):
    """Engine that searches for functions, classes, variables, and symbols."""

    def analyze(self, path: str) -> dict[str, Any]:
        root = path
        results: list[dict[str, str]] = []
        total_matches = 0

        for dirpath, dirnames, filenames in os.walk(root):
            # Skip system directories in-place
            dirnames[:] = [d for d in dirnames if d not in _SKIP_DIRS]

            for filename in filenames:
                ext = os.path.splitext(filename)[1]
                if ext not in _SCANNABLE_EXTS:
                    continue

                filepath = os.path.join(dirpath, filename)
                rel_path = os.path.relpath(filepath, root)

                try:
                    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                        content = f.read()
                except (OSError, UnicodeDecodeError):
                    continue

                found_in_file: list[dict[str, str]] = []
                for line_no, line in enumerate(content.splitlines(), start=1):
                    # Function match
                    if m := _SYMBOL_PATTERNS["function"].match(line):
                        found_in_file.append({
                            "file": rel_path,
                            "line": str(line_no),
                            "type": "function",
                            "name": m.group(1),
                            "context": line.strip(),
                        })
                    # Class match
                    if m := _SYMBOL_PATTERNS["class"].match(line):
                        found_in_file.append({
                            "file": rel_path,
                            "line": str(line_no),
                            "type": "class",
                            "name": m.group(1),
                            "context": line.strip(),
                        })
                    # Variable match
                    if m := _SYMBOL_PATTERNS["variable"].match(line):
                        found_in_file.append({
                            "file": rel_path,
                            "line": str(line_no),
                            "type": "variable",
                            "name": m.group(1),
                            "context": line.strip(),
                        })

                    if len(found_in_file) >= _MAX_RESULTS_PER_FILE:
                        break

                results.extend(found_in_file)
                total_matches += len(found_in_file)

        return {
            "engine": "search",
            "findings": {
                "total_matches": total_matches,
                "results": results,
            },
            "metadata": {"root": root, "patterns_scanned": 3},
        }
