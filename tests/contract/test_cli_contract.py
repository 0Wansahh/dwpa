"""Contract tests for DWPA's stable public API.

These tests lock down the public contract that consumers rely on:
- The 9 stable CLI subcommands and their names.
- The engine result shape: {engine, version, findings, metadata}.
- The `analyze` command ending with "Full analysis complete".
- The `--format`/`--output` flags on report and analyze.

If any of these tests fail, the change is a breaking change to the
public contract and must be versioned accordingly.
"""

import json
import os
import sys

import pytest

from dwpa_cli.__main__ import ENGINES, build_parser, main
from dwpa_core.engine_base import BaseEngine, get_registered, register

STABLE_SUBCOMMANDS = [
    "scan",
    "languages",
    "analyze",
    "structure",
    "dependencies",
    "metrics",
    "issues",
    "report",
    "config",
]

EXPECTED_KEYS = {"engine", "version", "findings", "metadata"}
SCHEMA_VERSION = "1.0.0"


class TestCLIContract:
    def test_nine_stable_subcommands(self):
        parser = build_parser()
        subparsers = [
            a for a in parser._actions
            if getattr(a, "choices", None) and isinstance(a.choices, dict)
        ]
        assert subparsers, "No subparsers found"
        choices = subparsers[0].choices
        assert isinstance(choices, dict)
        actual = set(choices.keys())
        assert set(STABLE_SUBCOMMANDS) <= actual, f"Missing: {set(STABLE_SUBCOMMANDS) - actual}"
        assert len(STABLE_SUBCOMMANDS) == 9

    def test_engines_mapping_has_all_subcommands(self):
        for cmd in STABLE_SUBCOMMANDS:
            if cmd in ("analyze", "report", "config"):
                continue
            assert cmd in ENGINES, f"{cmd} missing from ENGINES"

    def test_each_engine_is_baseengine(self):
        for cmd, engine_cls in ENGINES.items():
            if engine_cls is None:
                continue
            assert issubclass(engine_cls, BaseEngine), f"{cmd} is not a BaseEngine subclass"


class TestEngineResultContract:
    @pytest.mark.parametrize("engine_name", [
        "structure", "languages", "dependencies", "metrics", "issues",
    ])
    def test_result_shape(self, engine_name, sample_project):
        inst = ENGINES[engine_name]()
        result = inst.analyze(sample_project)
        assert isinstance(result, dict)
        assert EXPECTED_KEYS <= set(result.keys()), f"{engine_name} missing {EXPECTED_KEYS - set(result)}"
        assert result["version"] == SCHEMA_VERSION
        assert isinstance(result["findings"], dict)

    def test_engine_name_matches(self, sample_project):
        # scan is an alias for structure, so the canonical engine name is
        # "structure"; all other subcommands map 1:1 to their engine name.
        expected_name = {"scan": "structure"}.get
        for engine_name, engine_cls in ENGINES.items():
            if engine_cls is None or engine_name in ("analyze", "report", "config"):
                continue
            result = engine_cls().analyze(sample_project)
            assert result["engine"] == expected_name(engine_name, engine_name)


class TestAnalyzeFooter:
    def test_analyze_ends_with_full_complete(self, sample_project, capsys):
        rc = main(["analyze", sample_project])
        assert rc == 0
        out = capsys.readouterr().out
        assert out.rstrip().endswith("Full analysis complete")

    def test_analyze_contains_all_engines(self, sample_project, capsys):
        main(["analyze", sample_project])
        out = capsys.readouterr().out
        for eng in ["structure", "languages", "dependencies", "metrics", "issues"]:
            assert eng.title() in out


class TestFormatFlags:
    def test_report_json_is_valid(self, sample_project, capsys):
        rc = main(["report", sample_project, "--format", "json"])
        assert rc == 0
        out = capsys.readouterr().out
        parsed = json.loads(out)
        assert parsed["report_type"] == "dwpa_project_report"
        assert parsed["schema_version"] == SCHEMA_VERSION
        assert "engines" in parsed

    def test_report_html_has_doctype(self, sample_project, capsys):
        rc = main(["report", sample_project, "--format", "html"])
        assert rc == 0
        out = capsys.readouterr().out
        assert out.startswith("<!DOCTYPE html>")

    def test_analyze_output_to_file(self, sample_project, tmp_path):
        out_file = tmp_path / "report.json"
        rc = main(["analyze", sample_project, "--format", "json", "--output", str(out_file)])
        assert rc == 0
        assert out_file.exists()
        parsed = json.loads(out_file.read_text())
        assert parsed["report_type"] == "dwpa_project_report"


class TestRegistryContract:
    def test_register_decorator_works(self):
        @register("contract_test_engine")
        class ContractTestEngine(BaseEngine):
            def analyze(self, path):
                return {"engine": "contract_test", "version": "1.0.0",
                        "findings": {}, "metadata": {}}

        assert get_registered("contract_test_engine") is ContractTestEngine
