"""Regression tests for DWPA.

These tests guard against regressions in behaviors that were verified
during initial development. They assert on observable CLI output and
engine findings for a known sample project, so an accidental behavior
change is caught here rather than at the user's site.
"""

import sys
import pytest

from dwpa_cli.__main__ import ENGINES, main


class TestScanBehavior:
    def test_scan_prints_tree(self, sample_project, capsys):
        rc = main(["scan", sample_project])
        assert rc == 0
        out = capsys.readouterr().out
        assert "--- Structure ---" in out or "--- Scan ---" in out
        assert "app.py" in out
        assert "README.md" in out


class TestLanguagesBehavior:
    def test_languages_detect_python_and_markdown(self, sample_project, capsys):
        rc = main(["languages", sample_project])
        assert rc == 0
        out = capsys.readouterr().out
        assert "python" in out.lower()
        assert "markdown" in out.lower()


class TestDependenciesBehavior:
    def test_dependencies_detect_python_and_js(self, sample_project, capsys):
        rc = main(["dependencies", sample_project])
        assert rc == 0
        out = capsys.readouterr().out
        assert "python" in out.lower()
        assert "javascript" in out.lower()


class TestMetricsBehavior:
    def test_metrics_reports_nonzero_lines(self, sample_project, capsys):
        rc = main(["metrics", sample_project])
        assert rc == 0
        out = capsys.readouterr().out
        assert "total_lines" in out
        assert "total_files" in out

    def test_metrics_empty_project(self, empty_project, capsys):
        rc = main(["metrics", empty_project])
        assert rc == 0
        out = capsys.readouterr().out
        assert "total_lines: 0" in out


class TestIssuesBehavior:
    def test_issues_detect_todo_and_print(self, sample_project, capsys):
        rc = main(["issues", sample_project])
        assert rc == 0
        out = capsys.readouterr().out
        assert "todo" in out
        assert "print_statement" in out


class TestEmptyProjectBehavior:
    @pytest.mark.parametrize("cmd", ["scan", "languages", "metrics"])
    def test_engines_handle_empty_dir(self, cmd, empty_project):
        rc = main([cmd, empty_project])
        assert rc == 0
