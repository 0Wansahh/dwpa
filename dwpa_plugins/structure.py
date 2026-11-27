from dwpa_core.engine_base import BaseEngine, register


@register("structure")
class StructureEngine(BaseEngine):
    """Engine that returns a visual text tree of the project folder."""

    def analyze(self, path: str) -> dict:
        import os

        root = os.path.abspath(path)
        tree_lines: list[str] = []

        for dirpath, dirnames, filenames in os.walk(root):
            # Sort for deterministic output
            dirnames.sort()
            filenames.sort()
            # Compute relative depth
            rel = os.path.relpath(dirpath, root)
            if rel == ".":
                prefix = ""
            else:
                prefix = "  " + "  " * (rel.count(os.sep) - 1) + "├── "
            tree_lines.append(prefix + os.path.basename(dirpath))
            for fname in filenames:
                tree_lines.append(prefix + "├── " + fname)

        # Remove the last entry's "├──" and replace with "└──" for the last item
        # (Simplified: just return raw lines; ReportGeneratorEngine will format)
        findings = {"tree": tree_lines}
        return {
            "engine": "structure",
            "version": self.version(),
            "findings": findings,
            "metadata": {},
        }