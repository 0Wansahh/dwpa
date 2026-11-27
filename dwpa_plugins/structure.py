"""Structure engine: visual tree of the project folder."""
import os

from dwpa_core.engine_base import BaseEngine, register


@register("structure")
class StructureEngine(BaseEngine):
    """Engine that returns a `tree`-command style text tree of the project."""

    # Directories that are skipped when building the tree: VCS, caches,
    # build output, and virtual environments.
    EXCLUDED = {
        ".git", ".hg", ".svn",
        "node_modules", "__pycache__", ".pytest_cache", ".mypy_cache",
        ".tox", ".nox", ".idea", ".vscode",
        ".venv", "venv", "env", ".env",
        "dist", "build",
    }

    def analyze(self, path: str) -> dict:
        root = os.path.abspath(path)
        lines: list[str] = []
        lines.append(os.path.basename(root) or os.path.sep)
        self._walk(root, "", lines)
        file_count, dir_count = self._count(root)

        findings = {
            "tree": lines,
            "file_count": file_count,
            "dir_count": dir_count,
        }
        return {
            "engine": "structure",
            "version": self.version(),
            "findings": findings,
            "metadata": {},
        }

    def _walk(self, dirpath: str, prefix: str, out: list[str]) -> None:
        """Append tree lines for one directory and recurse into its children.

        Uses the classic `tree` connector scheme: non-last entries get
        `├──` and the last entry gets `└──`; each level's continuation
        prefix is `│   ` (still has children below) or `    ` (last child).
        """
        try:
            entries = sorted(os.listdir(dirpath))
        except OSError:
            return
        entries = [e for e in entries if e not in self.EXCLUDED]
        total = len(entries)
        for i, name in enumerate(entries):
            full = os.path.join(dirpath, name)
            is_dir = os.path.isdir(full)
            last = i == total - 1
            connector = "└── " if last else "├── "
            out.append(prefix + connector + name + ("/" if is_dir else ""))
            if is_dir:
                extension = "    " if last else "│   "
                self._walk(full, prefix + extension, out)

    def _count(self, root: str) -> tuple[int, int]:
        """Return (file_count, dir_count) below `root`, skipping excluded dirs."""
        files = dirs = 0
        for _dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in self.EXCLUDED]
            dirs += len(dirnames)
            files += len(filenames)
        return files, dirs
