"""HealthEngine — project health assessment."""

from typing import Any

from dwpa_core.engine_base import BaseEngine, register


@register("health")
class HealthEngine(BaseEngine):
    """Engine that assesses overall project health based on multiple factors."""

    def analyze(self, path: str) -> dict[str, Any]:
        # Placeholder - actual logic will be in the CLI handler
        return {
            "engine": "health",
            "findings": {
                "score": 0,
                "status": "unknown",
                "checks": {},
            },
            "metadata": {"root": path},
        }

    @staticmethod
    def assess(engines: dict[str, dict], root: str) -> dict[str, Any]:
        """Assess project health from aggregated engine results.

        Args:
            engines: Dict of engine name -> result dict.
            root: Project root path.

        Returns:
            Health assessment dict with score and status.
        """
        checks: dict[str, dict[str, Any]] = {}
        total_score = 0
        max_score = 0

        # 1. Issues check
        issues = engines.get("issues", {}).get("findings", {})
        issue_count = len(issues.get("issues", []))
        if issue_count == 0:
            checks["issues"] = {"status": "pass", "detail": "No issues found", "score": 10, "max": 10}
        elif issue_count < 5:
            checks["issues"] = {"status": "warn", "detail": f"{issue_count} minor issues", "score": 7, "max": 10}
        elif issue_count < 20:
            checks["issues"] = {"status": "warn", "detail": f"{issue_count} issues found", "score": 4, "max": 10}
        else:
            checks["issues"] = {"status": "fail", "detail": f"{issue_count} issues found", "score": 1, "max": 10}
        total_score += checks["issues"]["score"]
        max_score += 10

        # 2. Dependencies check
        deps = engines.get("dependencies", {}).get("findings", {})
        dep_types = deps.get("dependency_types", {})
        if not dep_types or "none" in dep_types:
            checks["dependencies"] = {"status": "pass", "detail": "No dependencies declared", "score": 5, "max": 10}
        else:
            dep_count = deps.get("package_count", 0)
            if dep_count < 10:
                checks["dependencies"] = {"status": "pass", "detail": f"{dep_count} dependencies", "score": 10, "max": 10}
            elif dep_count < 30:
                checks["dependencies"] = {"status": "warn", "detail": f"{dep_count} dependencies", "score": 6, "max": 10}
            else:
                checks["dependencies"] = {"status": "warn", "detail": f"{dep_count} dependencies — many", "score": 3, "max": 10}
        total_score += checks["dependencies"]["score"]
        max_score += 10

        # 3. Code metrics check
        metrics = engines.get("metrics", {}).get("findings", {})
        largest = metrics.get("largest_files", [])
        if not largest:
            checks["metrics"] = {"status": "pass", "detail": "No large files", "score": 10, "max": 10}
        else:
            largest_name = largest[0].get("file", "unknown")
            largest_lines = largest[0].get("lines", 0)
            if largest_lines < 500:
                checks["metrics"] = {"status": "pass", "detail": f"Largest file: {largest_name} ({largest_lines} lines)", "score": 8, "max": 10}
            elif largest_lines < 2000:
                checks["metrics"] = {"status": "warn", "detail": f"Largest file: {largest_name} ({largest_lines} lines)", "score": 5, "max": 10}
            else:
                checks["metrics"] = {"status": "fail", "detail": f"Largest file: {largest_name} ({largest_lines} lines)", "score": 2, "max": 10}
        total_score += checks["metrics"]["score"]
        max_score += 10

        # 4. Languages check
        langs = engines.get("languages", {}).get("findings", {})
        lang_count = len(langs.get("languages", {}))
        if lang_count == 0:
            checks["languages"] = {"status": "warn", "detail": "No languages detected", "score": 3, "max": 10}
        elif lang_count <= 3:
            checks["languages"] = {"status": "pass", "detail": f"{lang_count} language(s)", "score": 10, "max": 10}
        elif lang_count <= 8:
            checks["languages"] = {"status": "pass", "detail": f"{lang_count} languages", "score": 7, "max": 10}
        else:
            checks["languages"] = {"status": "warn", "detail": f"{lang_count} languages — polyglot", "score": 5, "max": 10}
        total_score += checks["languages"]["score"]
        max_score += 10

        # 5. Structure check
        structure = engines.get("scan", {}).get("findings", {})
        file_count = structure.get("file_count", 0)
        if file_count == 0:
            checks["structure"] = {"status": "fail", "detail": "No files found", "score": 0, "max": 10}
        elif file_count < 100:
            checks["structure"] = {"status": "pass", "detail": f"{file_count} files", "score": 10, "max": 10}
        elif file_count < 500:
            checks["structure"] = {"status": "pass", "detail": f"{file_count} files", "score": 7, "max": 10}
        else:
            checks["structure"] = {"status": "warn", "detail": f"{file_count} files — large project", "score": 5, "max": 10}
        total_score += checks["structure"]["score"]
        max_score += 10

        score_pct = int((total_score / max_score) * 100) if max_score else 0

        if score_pct >= 85:
            status = "healthy"
        elif score_pct >= 60:
            status = "fair"
        elif score_pct >= 40:
            status = "poor"
        else:
            status = "critical"

        return {
            "engine": "health",
            "findings": {
                "score": score_pct,
                "status": status,
                "checks": checks,
            },
            "metadata": {"root": root, "total_score": total_score, "max_score": max_score},
        }
