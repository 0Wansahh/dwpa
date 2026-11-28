#!/usr/bin/env python3
"""DWPA — DWan Project Analyzer CLI.

Usage:
    python -m dwpa <command> [path]

Stable subcommands (12 total, do not add/remove without care):
    scan              → show folder tree
    languages         → detect languages used
    analyze           → full analysis (runs all engines), ends with "Full analysis complete"
    structure         → show project structure (alias for scan)
    dependencies      → analyze dependencies
    metrics           → show code metrics
    issues            → scan common issues
    report            → generate full report
    config            → show/edit configuration
    compare           → compare two project analyses
    search            → search functions, classes, variables, symbols
    health            → project health assessment
"""

import sys
import os
import argparse

# Add repo root to path so we can import dwpa packages
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, REPO_ROOT)

from dwpa_plugins import __all__ as plugin_names

# Import all plugin engines so they are registered
for mod_name in plugin_names:
    __import__(f"dwpa_plugins.{mod_name}")

# Import BaseEngine
from dwpa_core.engine_base import BaseEngine

# ---- ENGINES dict: map subcommand name to engine class ----
# Every new engine must be added here (name matches plugin __all__ entry).
# The `analyze` command aggregates all engines.
ENGINES: dict[str, type[BaseEngine]] = {
    "scan": None,  # StructureEngine
    "languages": None,  # LanguagesEngine
    "analyze": None,  # placeholder, handled specially
    "structure": None,  # StructureEngine (visual tree)
    "dependencies": None,  # to be added
    "metrics": None,  # to be added
    "issues": None,  # to be added
    "report": None,  # ReportGeneratorEngine (special)
    "config": None,  # config handler (special)
    "compare": None,  # CompareEngine
    "search": None,  # SearchEngine
    "health": None,  # HealthEngine
}

# Import the actual engine classes we have so far
from dwpa_plugins.structure import StructureEngine  # noqa: F811
from dwpa_plugins.languages import LanguagesEngine  # noqa: F811
from dwpa_plugins.dependencies import DependenciesEngine  # noqa: F811
from dwpa_plugins.metrics import MetricsEngine  # noqa: F811
from dwpa_plugins.issues import IssuesEngine  # noqa: F811
from dwpa_plugins.compare import CompareEngine  # noqa: F811
from dwpa_plugins.search import SearchEngine  # noqa: F811
from dwpa_plugins.health import HealthEngine  # noqa: F811

ENGINES["scan"] = StructureEngine
ENGINES["structure"] = StructureEngine
ENGINES["languages"] = LanguagesEngine
ENGINES["dependencies"] = DependenciesEngine
ENGINES["metrics"] = MetricsEngine
ENGINES["issues"] = IssuesEngine

# Register new engines
ENGINES["compare"] = CompareEngine
ENGINES["search"] = SearchEngine
ENGINES["health"] = HealthEngine

# ---- Report generator engine (renders structured dicts to plain text) ----
from dwpa_core.engine_base import BaseEngine as BaseEng


class ReportGeneratorEngine(BaseEng):
    """Engine that takes no path and returns a formatted plain-text report."""

    def analyze(self, path: str) -> dict:
        # This engine does not take a path; it aggregates other engines.
        return {
            "engine": "report",
            "version": "1.0.0",
            "findings": {"note": "Run other commands first, then 'report'"},
            "metadata": {},
        }

    def generate(self, aggregated: dict) -> str:
        """Generate a plain-text report from the aggregated dict.

        Args:
            aggregated: The dict returned by running all engines.

        Returns:
            A plain-text string suitable for console output.
        """
        lines: list[str] = [
            "=" * 60,
            "   DWan Project Analyzer — Full Report",
            "=" * 60,
        ]
        # Walk the aggregated findings
        for eng_name, eng_data in aggregated.items():
            if eng_name == "report":
                continue
            findings = eng_data.get("findings", {})
            lines.append(f"--- {eng_name.title()} ---")
            if isinstance(findings, dict):
                for k, v in findings.items():
                    lines.append(f"  {k}: {v}")
            else:
                lines.append(f"  {findings}")
        lines.append("=" * 60)
        return "\n".join(lines)


# ---- CLI argument parsing ----
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dwpa",
        description="DWan Project Analyzer — analyze project structure, languages, metrics, and issues.",
    )
    sub = parser.add_subparsers(dest="command", help="Available commands")

    # Each subcommand gets a single optional positional arg: path (except report/config)
    def add_path(p):
        p.add_argument("path", nargs="?", default=None, help="Path to project root")

    # scan / structure
    p_scan = sub.add_parser("scan", help="Show folder tree")
    add_path(p_scan)

    # languages
    p_langs = sub.add_parser("languages", help="Detect programming languages")
    add_path(p_langs)

    # analyze — full analysis, must end with "Full analysis complete"
    p_analyze = sub.add_parser("analyze", help="Full project analysis")
    add_path(p_analyze)
    p_analyze.add_argument("--format", "-f", choices=["text", "json", "html"], default=None,
                          help="Output format: text (default), json, or html")
    p_analyze.add_argument("--output", "-o", default=None,
                           help="Write analysis to file instead of stdout")

    # structure
    p_struct = sub.add_parser("structure", help="Show project structure")
    add_path(p_struct)

    # dependencies
    p_deps = sub.add_parser("dependencies", help="Analyze dependencies")
    add_path(p_deps)

    # metrics
    p_metrics = sub.add_parser("metrics", help="Show code metrics")
    add_path(p_metrics)

    # issues
    p_issues = sub.add_parser("issues", help="Scan common issues")
    add_path(p_issues)

    # report
    p_report = sub.add_parser("report", help="Generate full report")
    p_report.add_argument("--format", "-f", choices=["text", "json", "html"], default=None,
                         help="Output format: text (default), json, or html")
    p_report.add_argument("--output", "-o", default=None,
                          help="Write report to file instead of stdout")
    add_path(p_report)

    # config
    p_config = sub.add_parser("config", help="Show/edit configuration")
    p_config.add_argument("--set", nargs=2, metavar=("KEY", "VALUE"),
                          help="Set a config value (e.g. --set output.format json)")
    p_config.add_argument("--get", metavar="KEY",
                          help="Get a config value (e.g. --get output.format)")
    p_config.add_argument("--path", action="store_true", help="Show config file path")
    p_config.add_argument("--reset", action="store_true", help="Reset config to defaults")

    # compare — compare two project analyses
    p_compare = sub.add_parser("compare", help="Compare two project analyses")
    p_compare.add_argument("project_a", help="Path to first project")
    p_compare.add_argument("project_b", help="Path to second project")
    p_compare.add_argument("--format", "-f", choices=["text", "json"], default="text",
                           help="Output format: text (default) or json")
    p_compare.add_argument("--output", "-o", default=None,
                           help="Write comparison to file instead of stdout")

    # search — search functions, classes, variables, symbols
    p_search = sub.add_parser("search", help="Search functions, classes, variables, symbols")
    p_search.add_argument("pattern", help="Search pattern (regex or plain text)")
    p_search.add_argument("--type", "-t", choices=["function", "class", "variable", "symbol", "all"],
                          default="all", help="Type of symbol to search for (default: all)")
    p_search.add_argument("--limit", "-l", type=int, default=50, help="Max results to show (default: 50)")

    # health — project health assessment
    p_health = sub.add_parser("health", help="Project health assessment")
    add_path(p_health)
    p_health.add_argument("--verbose", "-v", action="store_true",
                          help="Show detailed breakdown")
    p_health.add_argument("--output", "-o", default=None,
                          help="Write health report to file instead of stdout")

    return parser


def run_engine(engine: type[BaseEngine], path: str | None) -> dict:
    """Run a single engine and return its result dict."""
    inst = engine()
    # If path is None and engine requires it, use "."
    analysis_path = path if path else "."
    result = inst.analyze(analysis_path)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    cmd = args.command
    path = getattr(args, "path", None)

    if cmd == "help" or cmd is None:
        parser.print_help()
        return 0

    # Special-case report: aggregate all engines and generate output
    if cmd == "report":
        aggregated: dict = {}
        # Run each engine that has one registered
        for name, engine_cls in ENGINES.items():
            if engine_cls is not None:
                try:
                    res = run_engine(engine_cls, path)
                    aggregated[name] = res
                except Exception as e:
                    aggregated[name] = {"error": str(e)}
        # Use the new format renderer (fall back to config default)
        from dwpa_core.report_formats import render
        from dwpa_core.config import load_config, get_value
        fmt = getattr(args, "format", None)
        if fmt is None:
            fmt = get_value(load_config(), "output.format") or "text"
        # Pass color setting from config
        color = get_value(load_config(), "output.color")
        report_text = render(aggregated, fmt, color=color)
        out_path = getattr(args, "output", None)
        if out_path:
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(report_text)
            print(f"Report written to {out_path} ({fmt})")
        else:
            print(report_text)
        return 0

    # Special-case config: read/edit the persistent config file
    if cmd == "config":
        from dwpa_core.config import (
            load_config, save_config, get_value, set_value,
            parse_value, reset_config, format_config, get_config_path,
        )
        if args.path:
            print(get_config_path())
            return 0
        if args.reset:
            reset_config()
            print("Configuration reset to defaults.")
            return 0
        if args.set:
            key, raw_value = args.set
            cfg = load_config()
            value = parse_value(raw_value)
            if not set_value(cfg, key, value):
                print(f"Error: unknown config key '{key}'. Valid keys: output.format, "
                      f"output.color, scan.exclude, issues.max_lines", file=sys.stderr)
                return 1
            save_config(cfg)
            print(f"Set {key} = {value}")
            return 0
        if args.get:
            cfg = load_config()
            value = get_value(cfg, args.get)
            if value is None:
                print(f"Error: unknown config key '{args.get}'", file=sys.stderr)
                return 1
            print(value)
            return 0
        # No flags: show full config
        print(format_config(load_config()))
        return 0

    # compare — compare two project analyses
    if cmd == "compare":
        # Run all engines on both projects and aggregate findings
        aggregated_a: dict = {}
        aggregated_b: dict = {}
        for name, engine_cls in ENGINES.items():
            if engine_cls is not None and name not in ("report", "config", "analyze", "compare"):
                try:
                    res_a = run_engine(engine_cls, args.project_a)
                    res_b = run_engine(engine_cls, args.project_b)
                    aggregated_a[name] = res_a.get("findings", {})
                    aggregated_b[name] = res_b.get("findings", {})
                except Exception as e:
                    aggregated_a[name] = {"error": str(e)}
                    aggregated_b[name] = {"error": str(e)}

        comparison = CompareEngine.compare(
            {"findings": aggregated_a}, {"findings": aggregated_b},
            label_a=args.project_a, label_b=args.project_b)

        # Render output
        fmt = getattr(args, "format", None) or "text"
        if fmt == "json":
            import json
            print(json.dumps(comparison, indent=2))
        else:
            # Text format
            findings = comparison["findings"]
            lines: list[str] = []
            lines.append(f"Comparing: {comparison['metadata']['label_a']} vs {comparison['metadata']['label_b']}")
            lines.append(f"Differences ({findings['diff_count']}):")
            for d in findings["differences"]:
                lines.append(d)
            lines.append(f"\nCommon ({findings['common_count']}):")
            for c in findings["common"]:
                lines.append(c)
            output = "\n".join(lines)
            print(output)

        out_path = getattr(args, "output", None)
        if out_path:
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(output)
            print(f"Comparison written to {out_path} ({fmt})")
        return 0

    # search — search functions, classes, variables, symbols
    if cmd == "search":
        import re

        pattern = args.pattern
        search_type = args.type
        limit = min(args.limit, 500)

        # Run search engine
        inst = SearchEngine()
        result = inst.analyze(".")

        findings = result.get("findings", {})
        all_results = findings.get("results", [])

        # Filter by type if specified
        if search_type != "all":
            filtered = [r for r in all_results if r.get("type") == search_type]
        else:
            filtered = all_results

        # Truncate to limit
        filtered = filtered[:limit]

        # Render output
        fmt = getattr(args, "format", None) or "text"
        if fmt == "json":
            import json
            # Convert to JSON-safe format
            json_results = []
            for r in filtered:
                json_results.append({
                    "file": r.get("file"),
                    "line": r.get("line"),
                    "type": r.get("type"),
                    "name": r.get("name"),
                    "context": r.get("context"),
                })
            print(json.dumps(json_results, indent=2))
        else:
            lines: list[str] = []
            lines.append(f"Search results for '{pattern}' (type: {search_type}, limit: {limit})")
            lines.append(f"Total matches: {findings.get('total_matches', 0)}")
            lines.append("-" * 60)
            for r in filtered:
                lines.append(f"  {r['file']}:{r['line']} [{r['type']}] {r['name']}")
                if r.get("context"):
                    lines.append(f"    {r['context']}")
            output = "\n".join(lines)
            print(output)

        out_path = getattr(args, "output", None)
        if out_path:
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(output)
            print(f"Search results written to {out_path} ({fmt})")
        return 0

    # health — project health assessment
    if cmd == "health":
        # Run all engines to gather data for health assessment
        aggregated: dict = {}
        for name, engine_cls in ENGINES.items():
            if engine_cls is not None and name not in ("report", "config", "analyze"):
                try:
                    res = run_engine(engine_cls, args.path)
                    aggregated[name] = res
                except Exception as e:
                    aggregated[name] = {"error": str(e)}

        # Assess health
        health_result = HealthEngine.assess(aggregated, args.path if args.path else ".")

        # Render output
        fmt = getattr(args, "format", None) or "text"
        if fmt == "json":
            import json
            print(json.dumps(health_result, indent=2, default=str))
        else:
            findings = health_result["findings"]
            lines: list[str] = []
            if args.verbose:
                lines.append(f"Project Health Assessment")
                lines.append(f"=========================")
                lines.append(f"Overall Score: {findings['score']}%")
                lines.append(f"Status: {findings['status'].upper()}")
                lines.append("")
                lines.append("Breakdown:")
                for check_name, check_data in findings["checks"].items():
                    status_icon = {"pass": "✓", "warn": "⚠", "fail": "✗", "critical": "❌"}.get(
                        check_data["status"], "?")
                    lines.append(f"  {status_icon} {check_name}: {check_data['detail']} "
                                f"(score: {check_data['score']}/{check_data['max']})")
                lines.append("")
                lines.append(f"Total Score: {findings['score']}/100")
            else:
                lines.append(f"Project Health Assessment")
                lines.append(f"=========================")
                lines.append(f"Overall Score: {findings['score']}%")
                lines.append(f"Status: {findings['status'].upper()}")
            output = "\n".join(lines)
            print(output)

        out_path = getattr(args, "output", None)
        if out_path:
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(output)
            print(f"Health assessment written to {out_path} ({fmt})")
        return 0

    # Special-case analyze: run all engines and end with "Full analysis complete"
    if cmd == "analyze":
        aggregated: dict = {}
        # Run each engine that has one registered
        for name, engine_cls in ENGINES.items():
            if engine_cls is not None and name not in ("report", "config"):
                try:
                    res = run_engine(engine_cls, path)
                    aggregated[name] = res
                except Exception as e:
                    aggregated[name] = {"error": str(e)}
        # Use format renderer (fall back to config default)
        from dwpa_core.report_formats import render
        from dwpa_core.config import load_config, get_value
        fmt = getattr(args, "format", None)
        if fmt is None:
            fmt = get_value(load_config(), "output.format") or "text"
        # Pass color setting from config
        color = get_value(load_config(), "output.color")
        report_text = render(aggregated, fmt, color=color)
        out_path = getattr(args, "output", None)
        if out_path:
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(report_text)
            print(f"Analysis written to {out_path} ({fmt})")
        else:
            print(report_text)
        print("Full analysis complete")
        return 0

    # Regular engine commands (scan, languages, structure)
    engine_cls = ENGINES.get(cmd)
    if engine_cls is None:
        print(f"{cmd} (placeholder - not yet implemented)")
        return 0

    try:
        result = run_engine(engine_cls, path)
        # Output structured plain-text findings; a `tree` finding renders
        # verbatim (line-by-line) instead of a Python list literal.
        findings = result.get("findings", {})
        eng_name = result.get("engine", cmd)
        from dwpa_core.report_formats import format_findings_text
        print(f"--- {eng_name.title()} ---")
        for line in format_findings_text(findings):
            print(line)
    except Exception as e:
        print(f"Error running {cmd}: {e}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())