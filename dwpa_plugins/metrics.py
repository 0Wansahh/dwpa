"""Metrics engine: compute code volume statistics for a project.

Metrics produced:
- total_lines / code_lines / blank_lines
- total_files
- language_distribution (file count per language group)
- file_counts_by_ext (file count per extension)
- largest_files: top-5 files by line count
- avg_lines_per_file
"""

import os
from collections import Counter

from dwpa_core.engine_base import BaseEngine, register

_MAX_LARGEST = 5


@register("metrics")
class MetricsEngine(BaseEngine):
    """Engine that computes code metrics: LOC, file counts, per-language stats."""

    def analyze(self, path: str) -> dict:
        root = os.path.abspath(path)

        loc_total = 0
        blank_total = 0
        code_total = 0
        file_counts: Counter[str] = Counter()
        lang_counts: Counter[str] = Counter()
        lang_lines: Counter[str] = Counter()
        file_sizes: list[tuple[str, int]] = []  # (relpath, line_count)

        for dirpath, _dirnames, filenames in os.walk(root):
            for fname in filenames:
                fpath = os.path.join(dirpath, fname)
                ext = os.path.splitext(fname)[1].lower()
                rel = os.path.relpath(fpath, root)
                lang = self._ext_to_lang(ext)

                try:
                    with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                        lines = f.read().splitlines()
                except OSError:
                    file_counts[ext or "unknown"] += 1
                    lang_counts["unknown"] += 1
                    continue

                line_count = len(lines)
                blank = sum(1 for ln in lines if not ln.strip())
                code = line_count - blank

                loc_total += line_count
                blank_total += blank
                code_total += code
                file_counts[ext] += 1
                lang_counts[lang] += 1
                lang_lines[lang] += line_count
                file_sizes.append((rel, line_count))

        # Top-N largest files
        file_sizes.sort(key=lambda x: x[1], reverse=True)
        largest = [
            {"path": p, "lines": n}
            for p, n in file_sizes[:_MAX_LARGEST]
            if n > 0
        ]

        total_files = sum(file_counts.values())
        avg_lines = round(loc_total / total_files, 1) if total_files else 0

        findings = {
            "total_lines": loc_total,
            "code_lines": code_total,
            "blank_lines": blank_total,
            "total_files": total_files,
            "language_distribution": dict(lang_counts),
            "lines_by_language": dict(lang_lines),
            "file_counts_by_ext": dict(file_counts),
            "largest_files": largest,
            "avg_lines_per_file": avg_lines,
        }
        return {
            "engine": "metrics",
            "version": self.version(),
            "findings": findings,
            "metadata": {},
        }

    # ------------------------------------------------------------------

    @staticmethod
    def _ext_to_lang(ext: str) -> str:
        mapping: dict[str, str] = {
            ".py": "python",
            ".js": "javascript",
            ".ts": "typescript",
            ".jsx": "javascript",
            ".tsx": "typescript",
            ".java": "java",
            ".c": "c",
            ".cpp": "cpp",
            ".h": "c",
            ".hpp": "cpp",
            ".rb": "ruby",
            ".php": "php",
            ".go": "go",
            ".rs": "rust",
            ".css": "css",
            ".html": "html",
            ".json": "json",
            ".yaml": "yaml",
            ".yml": "yaml",
            ".md": "markdown",
            ".toml": "toml",
            ".ini": "ini",
            ".txt": "text",
        }
        return mapping.get(ext, "other")
