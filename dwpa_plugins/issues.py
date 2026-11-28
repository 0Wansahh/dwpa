from dwpa_core.engine_base import BaseEngine, register


# English descriptions for each issue type, shown to the user
_ISSUE_DESC = {
    "todo": "todo comment found — Unresolved TODO comment in the code",
    "print_statement": "print_statement detected — Debug print statement (possible debug artifact)",
}


@register("issues")
class IssuesEngine(BaseEngine):
    """Engine that scans for common code issues and anti-patterns."""

    def analyze(self, path: str) -> dict:
        import os

        root = os.path.abspath(path)
        issues: list[dict[str, str]] = []

        for dirpath, _dirnames, filenames in os.walk(root):
            for fname in filenames:
                fpath = os.path.join(dirpath, fname)
                try:
                    with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()
                    lines = content.splitlines()
                    for i, line in enumerate(lines, start=1):
                        normalized = line.strip()
                        # Strip leading comment markers for pattern detection
                        # TODO comments
                        todo_clean = normalized
                        for prefix in ["#", "//", "/*"]:
                            if todo_clean.startswith(prefix):
                                todo_clean = todo_clean[len(prefix):].strip()
                                break
                        if todo_clean.upper().startswith("TODO"):
                            issues.append({
                                "type": "todo",
                                "file": fname,
                                "line": i,
                                "message": _ISSUE_DESC["todo"],
                                "code_line": normalized,
                            })
                        # print statements (language-specific heuristics)
                        if "__builtins__" not in normalized and any(
                            kw in normalized.lower()
                            for kw in ["print(", "console.log", "System.out.println"]
                        ):
                            # Skip import statements
                            if not normalized.startswith("import ") and not normalized.startswith("from "):
                                issues.append({
                                    "type": "print_statement",
                                    "file": fname,
                                    "line": i,
                                    "message": _ISSUE_DESC["print_statement"],
                                    "code_line": normalized,
                                })
                        # Large files (more than 100 lines in single file)
                        # We'll flag at file level
                except Exception:
                    pass

        # Flag files with many issues
        issue_by_file: dict[str, int] = {}
        for issue in issues:
            fname = issue["file"]
            issue_by_file[fname] = issue_by_file.get(fname, 0) + 1

        # Flag files with > 5 issues as "complex"
        complex_files: list[str] = [
            f for f, count in issue_by_file.items() if count > 5
        ]

        findings = {
            "issues": issues[:50],  # limit to first 50
            "issue_count": len(issues),
            "complex_files": complex_files,
        }
        return {
            "engine": "issues",
            "version": self.version(),
            "findings": findings,
            "metadata": {},
        }