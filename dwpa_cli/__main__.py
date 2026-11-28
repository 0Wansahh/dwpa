#!/usr/bin/env python3
"""DWPA — DWan Project Analyzer CLI.

Usage:
    python -m dwpa <command> [path]

Stable subcommands (9 total, do not add/remove without care):
    scan              → show folder tree
    languages         → detect languages used
    analyze           → full analysis (runs all engines), ends with "Full analysis complete"
    structure         → show project structure (alias for scan)
    dependencies      → analyze dependencies
    metrics           → show code metrics
    issues            → scan common issues
    report            → generate full report
    config            → show/edit configuration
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
}

# Import the actual engine classes we have so far
from dwpa_plugins.structure import StructureEngine  # noqa: F811
from dwpa_plugins.languages import LanguagesEngine  # noqa: F811
from dwpa_plugins.dependencies import DependenciesEngine  # noqa: F811
from dwpa_plugins.metrics import MetricsEngine  # noqa: F811
from dwpa_plugins.issues import IssuesEngine  # noqa: F811

ENGINES["scan"] = StructureEngine
ENGINES["structure"] = StructureEngine
ENGINES["languages"] = LanguagesEngine
ENGINES["dependencies"] = DependenciesEngine
ENGINES["metrics"] = MetricsEngine
ENGINES["issues"] = IssuesEngine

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