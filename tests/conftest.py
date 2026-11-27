"""Shared fixtures for DWPA integration, regression, and contract tests.

Provides a realistic sample project tree so CLI-level tests exercise the
same code paths a real user would.
"""

import os
import sys
import tempfile

import pytest

# Make repo root importable regardless of where pytest is invoked.
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)


def _write(path: str, content: str = "") -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


@pytest.fixture
def sample_project():
    """Create a small but realistic project and yield its root path.

    Structure:
        src/app.py           (python, print + TODO + import)
        src/utils/helper.py  (python, clean)
        tests/test_app.py    (python, clean)
        requirements.txt     (python deps)
        package.json         (js deps)
        README.md            (markdown)
    """
    with tempfile.TemporaryDirectory() as tmp:
        _write(os.path.join(tmp, "src", "app.py"),
               "import requests\n\n\ndef main():\n    print('hello')\n    # TODO: implement\n    return 0\n")
        _write(os.path.join(tmp, "src", "utils", "helper.py"), "def helper():\n    return 1\n")
        _write(os.path.join(tmp, "tests", "test_app.py"), "def test_main():\n    assert True\n")
        _write(os.path.join(tmp, "requirements.txt"), "requests>=2.0\nflask==3.0\n")
        _write(os.path.join(tmp, "package.json"), '{"name": "sample", "dependencies": {"react": "^18"}}')
        _write(os.path.join(tmp, "README.md"), "# Sample Project\n\nDemo for DWPA tests.\n")
        yield tmp


@pytest.fixture
def empty_project():
    """An empty directory (no files)."""
    with tempfile.TemporaryDirectory() as tmp:
        yield tmp
