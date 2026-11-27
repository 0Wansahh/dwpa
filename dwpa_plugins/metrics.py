from dwpa_core.engine_base import BaseEngine, register


@register("metrics")
class MetricsEngine(BaseEngine):
    """Engine that computes code metrics: LOC, file counts, per-language stats."""

    def analyze(self, path: str) -> dict:
        import os
        from collections import Counter

        root = os.path.abspath(path)
        loc_total = 0
        file_counts: Counter[str] = Counter()
        lang_counts: Counter[str] = Counter()

        for dirpath, _dirnames, filenames in os.walk(root):
            # Count lines using splitlines() to avoid trailing newline issue
            for fname in filenames:
                fpath = os.path.join(dirpath, fname)
                ext = os.path.splitext(fname)[1].lower()
                try:
                    with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()
                    lines = content.splitlines()
                    line_count = len(lines)
                    loc_total += line_count
                    file_counts[ext] += 1
                    # Map extension to language group
                    lang = self._ext_to_lang(ext)
                    lang_counts[lang] += 1
                except Exception:
                    # If can't read, just count the file
                    file_counts[ext or "unknown"] += 1
                    lang_counts["unknown"] += 1

        findings = {
            "total_lines": loc_total,
            "total_files": sum(file_counts.values()),
            "language_distribution": dict(lang_counts),
            "file_counts_by_ext": dict(file_counts),
        }
        return {
            "engine": "metrics",
            "version": self.version(),
            "findings": findings,
            "metadata": {},
        }

    def _ext_to_lang(self, ext: str) -> str:
        mapping = {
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
        }
        return mapping.get(ext, "other")