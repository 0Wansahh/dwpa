from dwpa_core.engine_base import BaseEngine, register


@register("dependencies")
class DependenciesEngine(BaseEngine):
    """Engine that analyzes project dependency files (requirements.txt, package.json, etc.)."""

    # Map filename patterns to dependency type
    DEP_FILES: dict[str, str] = {
        "requirements.txt": "python",
        "requirements-dev.txt": "python",
        "setup.py": "python",
        "pyproject.toml": "python",
        "environment.yml": "conda",
        "package.json": "javascript",
        "Gemfile": "ruby",
        "composer.json": "php",
        "go.mod": "go",
        "Cargo.toml": "rust",
        "Cargo.lock": "rust",
        "pom.xml": "java",
        "build.gradle": "java",
        "package.swift": "swift",
    }

    def analyze(self, path: str) -> dict:
        import os

        root = os.path.abspath(path)
        found_deps: dict[str, str] = {}

        for dirpath, _dirnames, filenames in os.walk(root):
            for fname in filenames:
                fpath = os.path.join(dirpath, fname)
                rel = os.path.relpath(fpath, root)
                # Check against known dependency filenames
                for pattern, dep_type in self.DEP_FILES.items():
                    if fname == pattern or fpath.endswith("/" + pattern):
                        # Read the file to extract package names/versions
                        try:
                            with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                                content = f.read()
                            # Simple extraction: first non-empty line or key
                            packages = self._extract_packages(content)
                            if packages:
                                found_deps[dep_type] = packages
                        except Exception:
                            # If we can't read it, just note the file type
                            found_deps[dep_type] = f"file: {fname}"
                        break  # only match first pattern

        if not found_deps:
            found_deps["none"] = "no dependency files found"

        findings = {"dependency_types": found_deps}
        return {
            "engine": "dependencies",
            "version": self.version(),
            "findings": findings,
            "metadata": {},
        }

    def _extract_packages(self, content: str) -> str | None:
        """Simple package extraction from dependency file content."""
        lines = content.splitlines()
        deps: list[str] = []
        for line in lines:
            line = line.strip()
            # Skip comments and empty lines
            if not line or line.startswith("#"):
                continue
            # Python: strip version specifiers
            if line and not line.startswith(("-r", "--")):
                # Keep just the package name before version operators
                for sep in ["==", ">=", "<=", "~=", "!="]:
                    if sep in line:
                        line = line.split(sep)[0]
                        break
                deps.append(line.strip())
        if not deps:
            return None
        return "; ".join(deps) if len(deps) > 1 else deps[0]