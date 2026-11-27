"""Unit tests for DWPA engines.

Each engine gets its own test class that exercises the `analyze()`
method with a known fixture directory.
"""

import os
import tempfile
import pytest

from dwpa_plugins.structure import StructureEngine
from dwpa_plugins.languages import LanguagesEngine
from dwpa_plugins.dependencies import DependenciesEngine
from dwpa_plugins.metrics import MetricsEngine
from dwpa_plugins.issues import IssuesEngine


# Create a temporary project fixture for all engine tests
@pytest.fixture
def tmp_project():
    """Return a path to a temporary directory with sample files."""
    with tempfile.TemporaryDirectory() as tmp:
        # Create some files and dirs
        os.makedirs(os.path.join(tmp, "src"))
        os.makedirs(os.path.join(tmp, "tests"))
        open(os.path.join(tmp, "src", "main.py"), "w").write("print('hello')\n# TODO: fix this\n")
        open(os.path.join(tmp, "src", "utils.py"), "w").write("")
        open(os.path.join(tmp, "tests", "test_main.py"), "w").write("")
        open(os.path.join(tmp, "README.md"), "w").write("# Project")
        open(os.path.join(tmp, "requirements.txt"), "w").write("requests>=2.0\n")
        open(os.path.join(tmp, "package.json"), "w").write('{"name": "test"}')
        yield tmp


class TestStructureEngine:
    """Unit tests for the StructureEngine."""

    def test_basic_tree(self, tmp_project):
        engine = StructureEngine()
        result = engine.analyze(tmp_project)
        assert result["engine"] == "structure"
        findings = result["findings"]["tree"]
        # Should contain at least src, tests, README
        tree_str = "\n".join(findings)
        assert "src" in tree_str
        assert "tests" in tree_str
        assert "README.md" in tree_str

    def test_empty_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = StructureEngine()
            result = engine.analyze(tmp)
            assert result["engine"] == "structure"


class TestLanguagesEngine:
    """Unit tests for the LanguagesEngine."""

    def test_detects_python_and_markdown(self, tmp_project):
        engine = LanguagesEngine()
        result = engine.analyze(tmp_project)
        assert result["engine"] == "languages"
        lc = result["findings"]["language_counts"]
        # Python files + markdown should be detected
        assert "python" in lc
        assert "markdown" in lc

    def test_unknown_extensions(self):
        with tempfile.TemporaryDirectory() as tmp:
            open(os.path.join(tmp, "weird.xyz"), "w").write("")
            engine = LanguagesEngine()
            result = engine.analyze(tmp)
            lc = result["findings"]["language_counts"]
            assert "unknown" in lc


class TestDependenciesEngine:
    """Unit tests for the DependenciesEngine."""

    def test_detects_python_and_js(self, tmp_project):
        engine = DependenciesEngine()
        result = engine.analyze(tmp_project)
        assert result["engine"] == "dependencies"
        dt = result["findings"]["dependency_types"]
        assert "python" in dt
        assert "javascript" in dt

    def test_no_deps(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = DependenciesEngine()
            result = engine.analyze(tmp)
            dt = result["findings"]["dependency_types"]
            assert "none" in dt


class TestMetricsEngine:
    """Unit tests for the MetricsEngine."""

    def test_counts_lines(self, tmp_project):
        engine = MetricsEngine()
        result = engine.analyze(tmp_project)
        assert result["engine"] == "metrics"
        findings = result["findings"]
        assert findings["total_lines"] > 0
        assert findings["total_files"] >= 5

    def test_language_distribution(self, tmp_project):
        engine = MetricsEngine()
        result = engine.analyze(tmp_project)
        ld = result["findings"]["language_distribution"]
        assert "python" in ld
        assert "markdown" in ld

    def test_empty_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = MetricsEngine()
            result = engine.analyze(tmp)
            assert result["findings"]["total_lines"] == 0


class TestIssuesEngine:
    """Unit tests for the IssuesEngine."""

    def test_detects_print_statements(self, tmp_project):
        engine = IssuesEngine()
        result = engine.analyze(tmp_project)
        assert result["engine"] == "issues"
        issues = result["findings"]["issues"]
        print_issues = [i for i in issues if i["type"] == "print_statement"]
        assert len(print_issues) > 0

    def test_detects_todo(self, tmp_project):
        engine = IssuesEngine()
        result = engine.analyze(tmp_project)
        issues = result["findings"]["issues"]
        todo_issues = [i for i in issues if i["type"] == "todo"]
        assert len(todo_issues) > 0

    def test_no_issues_in_clean_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            open(os.path.join(tmp, "clean.py"), "w").write("x = 1\n")
            engine = IssuesEngine()
            result = engine.analyze(tmp)
            assert result["findings"]["issue_count"] == 0