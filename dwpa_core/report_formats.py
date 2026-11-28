"""Report format renderers for DWPA.

Provides three renderers:
- text: plain-text formatted output
- json: structured JSON
- html: HTML page with summary and sections
"""

import json
import html
import datetime
from typing import Any


SCHEMA_VERSION = "1.0.0"


def format_findings_text(findings: dict[str, Any], indent: str = "  ") -> list[str]:
    """Render an engine's findings dict to a list of indented text lines.

    A `tree` value (a list of pre-formatted lines) is printed verbatim so the
    structure engine's output reads like the `tree` command; other lists
    become bullets and dicts become nested `key: value` pairs.
    """
    lines: list[str] = []
    if not isinstance(findings, dict):
        return [f"{indent}{findings}"]
    for key, value in findings.items():
        if key == "tree" and isinstance(value, list):
            lines.extend(f"{indent}{line}" for line in value)
        elif key == "issues" and isinstance(value, list):
            # Special rendering for issues: [file:line] message
            lines.append(f"{indent}{key} ({len(value)} items):")
            for item in value[:20]:
                item_type = item.get("type", "")
                fname = item.get("file", "")
                lineno = item.get("line", "")
                msg = item.get("message", "")
                code = item.get("code_line", "")
                if code:
                    lines.append(f"{indent}  - [{fname}:{lineno}] {msg}: `{code}`")
                else:
                    lines.append(f"{indent}  - [{fname}:{lineno}] {msg}")
            if len(value) > 20:
                lines.append(f"{indent}  ... and {len(value) - 20} more")
        elif isinstance(value, dict):
            lines.append(f"{indent}{key}:")
            for sub, val in value.items():
                lines.append(f"{indent}  {sub}: {val}")
        elif isinstance(value, list):
            if not value:
                lines.append(f"{indent}{key}: (none)")
            else:
                lines.append(f"{indent}{key} ({len(value)} items):")
                for item in value[:20]:
                    if isinstance(item, dict):
                        compact = ", ".join(f"{k}={v}" for k, v in item.items())
                        lines.append(f"{indent}  - {compact}")
                    else:
                        lines.append(f"{indent}  - {item}")
            if len(value) > 20:
                lines.append(f"{indent}  ... and {len(value) - 20} more")
        else:
            lines.append(f"{indent}{key}: {value}")
    return lines


def render_text(aggregated: dict[str, Any], schema_version: str = SCHEMA_VERSION) -> str:
    """Render aggregated engine results as plain text."""
    lines: list[str] = [
        "=" * 60,
        "   DWan Project Analyzer — Full Report",
        f"   Generated: {datetime.datetime.now().isoformat()}",
        f"   Schema: {schema_version}",
        "=" * 60,
    ]

    for eng_name, eng_data in aggregated.items():
        lines.append(f"\n--- {eng_name.title()} ---")
        lines.extend(format_findings_text(eng_data.get("findings", {})))

    lines.append("\n" + "=" * 60)
    return "\n".join(lines)


def render_json(aggregated: dict[str, Any], schema_version: str = SCHEMA_VERSION) -> str:
    """Render aggregated engine results as JSON."""
    payload = {
        "report_type": "dwpa_project_report",
        "schema_version": schema_version,
        "generated_at": datetime.datetime.now().isoformat(),
        "engines": {},
    }

    for eng_name, eng_data in aggregated.items():
        payload["engines"][eng_name] = {
            "engine": eng_data.get("engine", eng_name),
            "version": eng_data.get("version", "1.0.0"),
            "findings": eng_data.get("findings", {}),
            "metadata": eng_data.get("metadata", {}),
        }

    return json.dumps(payload, indent=2, ensure_ascii=False)


def render_html(aggregated: dict[str, Any], schema_version: str = SCHEMA_VERSION) -> str:
    """Render aggregated engine results as an HTML page."""
    generated = datetime.datetime.now().isoformat()

    engine_sections = []
    for eng_name, eng_data in aggregated.items():
        findings = eng_data.get("findings", {})
        version = eng_data.get("version", "1.0.0")
        eng_title = html.escape(eng_name.title())
        findings_html = _findings_to_html(findings)
        engine_sections.append(f"""
        <section class="engine" data-engine="{eng_title}" data-version="{version}">
          <h2>{eng_title}</h2>
          {findings_html}
        </section>""")

    engines_html = "\n".join(engine_sections)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>DWPA Project Report</title>
  <style>
    :root {{
      --primary: #2c3e50;
      --success: #27ae60;
      --warning: #f39c12;
      --danger: #e74c3c;
      --bg: #f9f9f9;
      --card-bg: #fff;
      --border: #e0e0e0;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: #333;
      padding: 20px;
    }}
    .header {{
      background: var(--primary);
      color: white;
      padding: 20px;
      border-radius: 8px;
      margin-bottom: 20px;
    }}
    .header h1 {{ font-size: 1.5em; }}
    .header p {{ opacity: 0.8; font-size: 0.9em; }}
    .summary {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
      gap: 12px;
      margin-bottom: 20px;
    }}
    .summary-card {{
      background: var(--card-bg);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 15px;
      text-align: center;
    }}
    .summary-card .value {{
      font-size: 2em;
      font-weight: bold;
      color: var(--primary);
    }}
    .summary-card .label {{
      font-size: 0.8em;
      color: #666;
      margin-top: 4px;
    }}
    .engine {{
      background: var(--card-bg);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 20px;
      margin-bottom: 16px;
    }}
    .engine h2 {{
      color: var(--primary);
      border-bottom: 2px solid var(--border);
      padding-bottom: 8px;
      margin-bottom: 12px;
    }}
    dl {{
      display: grid;
      grid-template-columns: auto 1fr;
      gap: 4px 12px;
    }}
    dt {{ font-weight: 600; }}
    dd {{ color: #555; }}
    pre {{
      background: #f5f5f5;
      border: 1px solid var(--border);
      border-radius: 4px;
      padding: 10px;
      overflow-x: auto;
      font-size: 0.9em;
    }}
    .badge {{
      display: inline-block;
      padding: 2px 8px;
      border-radius: 10px;
      font-size: 0.75em;
      font-weight: 600;
    }}
    .badge-info {{ background: #e7f3ff; color: #1890ff; }}
    .badge-warning {{ background: #fff3cd; color: #856404; }}
    .badge-danger {{ background: #f8d7da; color: #721c24; }}
  </style>
</head>
<body>
  <div class="header">
    <h1>DWPA Project Report</h1>
    <p>Generated: {generated} &nbsp;|&nbsp; Schema v{schema_version}</p>
  </div>

  <div class="summary">
    <div class="summary-card">
      <div class="value">{len(aggregated)}</div>
      <div class="label">Engines Run</div>
    </div>
  </div>

  {engines_html}

  <footer style="text-align:center; color:#999; font-size:0.8em; margin-top:20px;">
    DWPA — DWan Project Analyzer
  </footer>
</body>
</html>"""


def _findings_to_html(findings: Any) -> str:
    """Convert findings dict to HTML."""
    if not findings:
        return "<p>No findings.</p>"
    if not isinstance(findings, dict):
        return f"<pre>{html.escape(str(findings))}</pre>"

    parts = []
    for k, v in findings.items():
        key_html = html.escape(str(k))
        if k == "tree" and isinstance(v, list):
            tree_text = "\n".join(str(line) for line in v)
            parts.append(f"<pre class='tree'>{html.escape(tree_text)}</pre>")
        elif isinstance(v, dict):
            inner = "".join(f"<li><strong>{html.escape(str(sk))}:</strong> {html.escape(str(sv))}</li>" for sk, sv in v.items())
            parts.append(f"<details><summary>{key_html}</summary><ul>{inner}</ul></details>")
        elif isinstance(v, list):
            items = "".join(f"<li>{html.escape(str(item))}</li>" for item in v[:30])
            more = f"<li>... and {len(v) - 30} more</li>" if len(v) > 30 else ""
            parts.append(f"<details><summary>{key_html} ({len(v)})</summary><ul>{items}{more}</ul></details>")
        else:
            parts.append(f"<div><strong>{key_html}:</strong> {html.escape(str(v))}</div>")
    return "\n".join(parts)


def render(aggregated: dict[str, Any], fmt: str = "text") -> str:
    """Dispatch to the correct renderer.

    Args:
        aggregated: Dict of engine results.
        fmt: One of 'text', 'json', 'html'.

    Returns:
        Formatted report string.
    """
    renderers = {
        "text": render_text,
        "json": render_json,
        "html": render_html,
    }
    renderer = renderers.get(fmt, render_text)
    return renderer(aggregated)