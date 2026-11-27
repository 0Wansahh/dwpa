from dwpa_core.engine_base import BaseEngine, register


@register("languages")
class LanguagesEngine(BaseEngine):
    """Engine that detects programming languages used in the project."""

    # File extension -> language name mapping
    EXT_MAP: dict[str, str] = {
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
        ".rs": "rust",
        ".go": "go",
        ".rb": "ruby",
        ".php": "php",
        ".sh": "bash",
        ".css": "css",
        ".html": "html",
        ".scss": "scss",
        ".less": "less",
        ".json": "json",
        ".yaml": "yaml",
        ".yml": "yaml",
        ".md": "markdown",
        ".toml": "toml",
        ".dockerfile": "dockerfile",
    }

    def analyze(self, path: str) -> dict:
        import os
        from collections import Counter

        root = os.path.abspath(path)
        ext_counts: Counter[str] = Counter()

        for dirpath, _dirnames, filenames in os.walk(root):
            for fname in filenames:
                ext = os.path.splitext(fname)[1].lower()
                if ext:
                    language = self.EXT_MAP.get(ext)
                    if language:
                        ext_counts[language] += 1

        # If no known extensions found, mark as "unknown"
        if not ext_counts:
            ext_counts["unknown"] = 1

        findings = {"language_counts": dict(ext_counts)}
        return {
            "engine": "languages",
            "version": self.version(),
            "findings": findings,
            "metadata": {},
        }