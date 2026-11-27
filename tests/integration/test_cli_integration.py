"""Integration tests for DWPA CLI.

These run the CLI as a subprocess (like a real user would) against a
sample project, verifying end-to-end behavior without calling main()
in-process. This catches issues that in-process tests miss, such as
argument wiring, exit codes, and the packaged binary path.
"""

import os
import subprocess
import sys

import pytest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

# The PyInstaller binary, if present, is the production entry point.
BINARY = os.path.join(REPO_ROOT, "dwpa_cli", "dist", "dwpa")

# Fall back to `python -m dwpa` for a source-level run.
PYTHON = sys.executable


def run_cli(args, cwd=None):
    """Run the DWPA CLI (binary if built, else python -m dwpa)."""
    if os.path.exists(BINARY):
        return subprocess.run([BINARY] + args, capture_output=True, text=True, cwd=cwd)
    return subprocess.run([PYTHON, "-m", "dwpa"] + args, capture_output=True, text=True, cwd=cwd)


class TestCLIInvocation:
    def test_help_exits_zero(self):
        res = run_cli(["--help"])
        assert res.returncode == 0

    def test_version_subcommands_listed(self):
        res = run_cli(["--help"])
        assert res.returncode == 0
        for cmd in ["scan", "languages", "analyze", "structure", "dependencies",
                    "metrics", "issues", "report", "config"]:
            assert cmd in res.stdout


class TestCLICommands:
    @pytest.mark.parametrize("cmd", ["scan", "languages", "structure", "dependencies", "metrics", "issues"])
    def test_basic_commands_exit_zero(self, cmd, sample_project):
        res = run_cli([cmd, sample_project])
        assert res.returncode == 0, f"{cmd} failed: {res.stderr}"

    def test_analyze_full_complete(self, sample_project):
        res = run_cli(["analyze", sample_project])
        assert res.returncode == 0
        assert res.stdout.rstrip().endswith("Full analysis complete")

    def test_report_text(self, sample_project):
        res = run_cli(["report", sample_project])
        assert res.returncode == 0
        assert "DWan Project Analyzer" in res.stdout

    def test_report_json(self, sample_project):
        res = run_cli(["report", sample_project, "--format", "json"])
        assert res.returncode == 0
        assert '"report_type": "dwpa_project_report"' in res.stdout

    def test_report_html(self, sample_project):
        res = run_cli(["report", sample_project, "--format", "html"])
        assert res.returncode == 0
        assert res.stdout.startswith("<!DOCTYPE html>")

    def test_missing_path_uses_cwd(self, sample_project, monkeypatch):
        # Run from inside the project dir with no path arg -> defaults to "."
        res = run_cli(["scan"], cwd=sample_project)
        assert res.returncode == 0
        assert "app.py" in res.stdout

    def test_invalid_command_returns_error(self):
        res = run_cli(["nonexistent_command"])
        # argparse errors exit non-zero
        assert res.returncode != 0
