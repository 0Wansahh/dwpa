"""Unit tests for DWPA report format renderers."""

import json
import pytest

from dwpa_core.report_formats import render, render_text, render_json, render_html


@pytest.fixture
def sample_aggregated():
    return {
        "structure": {
            "engine": "structure",
            "version": "1.0.0",
            "findings": {
                "tree": ["project", "src", "main.py"],
                "file_count": 3,
            },
            "metadata": {},
        },
        "metrics": {
            "engine": "metrics",
            "version": "1.0.0",
            "findings": {
                "total_lines": 100,
                "total_files": 3,
                "language_distribution": {"python": 2, "markdown": 1},
            },
            "metadata": {},
        },
        "issues": {
            "engine": "issues",
            "version": "1.0.0",
            "findings": {
                "issues": [
                    {"type": "todo", "file": "main.py", "line": 5, "message": "# TODO: fix"},
                ],
                "issue_count": 1,
            },
            "metadata": {},
        },
    }


class TestRenderText:
    def test_contains_all_engine_names(self, sample_aggregated):
        result = render(sample_aggregated, "text")
        assert "Structure" in result
        assert "Metrics" in result
        assert "Issues" in result

    def test_contains_schema_version(self, sample_aggregated):
        result = render(sample_aggregated, "text")
        assert "Schema: 1.0.0" in result

    def test_is_string(self, sample_aggregated):
        result = render(sample_aggregated, "text")
        assert isinstance(result, str)


class TestRenderJson:
    def test_valid_json(self, sample_aggregated):
        result = render(sample_aggregated, "json")
        parsed = json.loads(result)
        assert parsed["report_type"] == "dwpa_project_report"
        assert "engines" in parsed

    def test_contains_all_engines(self, sample_aggregated):
        result = render(sample_aggregated, "json")
        parsed = json.loads(result)
        assert "structure" in parsed["engines"]
        assert "metrics" in parsed["engines"]
        assert "issues" in parsed["engines"]

    def test_schema_version(self, sample_aggregated):
        result = render(sample_aggregated, "json")
        parsed = json.loads(result)
        assert parsed["schema_version"] == "1.0.0"

    def test_finding_data_preserved(self, sample_aggregated):
        result = render(sample_aggregated, "json")
        parsed = json.loads(result)
        assert parsed["engines"]["metrics"]["findings"]["total_lines"] == 100


class TestRenderHtml:
    def test_contains_html_tags(self, sample_aggregated):
        result = render(sample_aggregated, "html")
        assert "<html" in result
        assert "</html>" in result
        assert "<section" in result

    def test_contains_engine_sections(self, sample_aggregated):
        result = render(sample_aggregated, "html")
        assert 'data-engine="Structure"' in result
        assert 'data-engine="Metrics"' in result
        assert 'data-engine="Issues"' in result

    def test_contains_summary(self, sample_aggregated):
        result = render(sample_aggregated, "html")
        assert "Engines Run" in result

    def test_is_valid_html(self, sample_aggregated):
        result = render(sample_aggregated, "html")
        assert result.startswith("<!DOCTYPE html>")


class TestRenderDispatch:
    def test_default_is_text(self, sample_aggregated):
        result = render(sample_aggregated)
        assert "DWan Project Analyzer" in result

    def test_invalid_format_defaults_to_text(self, sample_aggregated):
        result = render(sample_aggregated, "yaml")
        assert "DWan Project Analyzer" in result

    def test_empty_aggregated(self):
        result = render({}, "text")
        assert "DWan Project Analyzer" in result
        result_json = render({}, "json")
        parsed = json.loads(result_json)
        assert parsed["engines"] == {}
