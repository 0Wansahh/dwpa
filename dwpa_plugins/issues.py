"""Issues engine: scan for common code issues and anti-patterns.

Checks performed:
- TODO / FIXME / HACK comments
- print / debug statements
- Long lines (> 120 chars)
- Mixed tab-and-space indentation
- Trailing whitespace
"""

import os
import re

from dwpa_core.engine_base import BaseEngine, register


# English descriptions for each issue type
_ISSUE_DESC: dict[str, str] = {
    "todo":                "todo comment found — Unresolved TODO/FIXME comment in the code",
    "print_statement":     "print_statement detected — Debug print statement (possible debug artifact)",
    "long_line":           "long line — line exceeds 120 characters",
    "mixed_indentation":   "mixed tabs and spaces — file uses both tabs and spaces for indentation",
    "trailing_whitespace": "trailing whitespace — line ends with space or tab characters",
}

_LONG_LINE_THRESHOLD = 120
_MAX_REPORTED = 50


# Patterns that indicate a TODO/FIXME/HACK comment
_TODO_RE = re.compile(
    r"^\s*(?:#\s*|//\s*|/\*\s*|<!--\s*|;?\s*|\*)?(?:TODO|FIXME|HACK|XXX)\b",
    re.IGNORECASE,
)

# Keywords that indicate a print/debug statement
_PRINT_KEYWORDS = ("print(", "console.log", "system.out.println", "println(")


@register("issues")
class IssuesEngine(BaseEngine):
    """Engine that scans for common code issues and anti-patterns."""

    def analyze(self, path: str) -> dict:
        root = os.path.abspath(path)
        issues: list[dict[str, str]] = []
        complex_files: set[str] = set()
        file_tab_usage: dict[str, dict] = {}  # fname → {"has_tab": bool, "has_space": bool}

        for dirpath, _dirnames, filenames in os.walk(root):
            # Skip __pycache__ and other system directories
            _dirnames[:] = [d for d in _dirnames if d != "__pycache__"]
            for fname in filenames:
                fpath = os.path.join(dirpath, fname)
                rel = os.path.relpath(fpath, root)
                try:
                    with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                        lines = f.read().splitlines()
                except (OSError, UnicodeDecodeError):
                    continue

                file_tab_usage[rel] = {"has_tab": False, "has_space": False}

                for i, raw in enumerate(lines, start=1):
                    normalized = raw.rstrip()

                    # ---- TODO / FIXME / HACK ----
                    if _TODO_RE.match(normalized):
                        issues.append({
                            "type": "todo",
                            "file": rel,
                            "line": i,
                            "message": _ISSUE_DESC["todo"],
                            "code_line": normalized,
                        })

                    # ---- print / debug statements ----
                    if self._is_print(normalized):
                        issues.append({
                            "type": "print_statement",
                            "file": rel,
                            "line": i,
                            "message": _ISSUE_DESC["print_statement"],
                            "code_line": normalized,
                        })

                    # ---- long line ----
                    if len(raw) > _LONG_LINE_THRESHOLD:
                        issues.append({
                            "type": "long_line",
                            "file": rel,
                            "line": i,
                            "message": _ISSUE_DESC["long_line"],
                            "code_line": normalized[:60] + "…" if len(normalized) > 60 else normalized,
                        })

                    # ---- trailing whitespace ----
                    if raw != normalized:  # raw had trailing chars that rstrip removed
                        issues.append({
                            "type": "trailing_whitespace",
                            "file": rel,
                            "line": i,
                            "message": _ISSUE_DESC["trailing_whitespace"],
                            "code_line": "",
                        })

                    # track indentation style
                    if raw and raw[0] == "\t":
                        file_tab_usage[rel]["has_tab"] = True
                    elif raw.startswith("  ") or (raw and raw[0] == " " and len(raw.lstrip()) > 0):
                        file_tab_usage[rel]["has_space"] = True

                # ---- mixed indentation (file-level) ----
                usage = file_tab_usage[rel]
                if usage["has_tab"] and usage["has_space"]:
                    issues.append({
                        "type": "mixed_indentation",
                        "file": rel,
                        "line": 0,
                        "message": _ISSUE_DESC["mixed_indentation"],
                        "code_line": "",
                    })

        # Flag files with > 5 issues as "complex"
        issue_by_file: dict[str, int] = {}
        for issue in issues:
            fname = issue["file"]
            issue_by_file[fname] = issue_by_file.get(fname, 0) + 1
        complex_files = {f for f, c in issue_by_file.items() if c > 5}

        findings = {
            "issues": issues[:_MAX_REPORTED],
            "issue_count": len(issues),
            "complex_files": sorted(complex_files),
        }
        return {
            "engine": "issues",
            "version": self.version(),
            "findings": findings,
            "metadata": {},
        }

    # ------------------------------------------------------------------

    @staticmethod
    def _is_print(line: str) -> bool:
        """Return True if the line contains a print/debug statement."""
        if line.startswith(("import ", "from ")):
            return False
        lower = line.lower()
        return any(kw in lower for kw in _PRINT_KEYWORDS)
