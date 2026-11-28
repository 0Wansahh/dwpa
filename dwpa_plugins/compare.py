"""CompareEngine — compare two project analyses."""

from typing import Any

from dwpa_core.engine_base import BaseEngine, register


@register("compare")
class CompareEngine(BaseEngine):
    """Engine that compares findings from two project analyses."""

    def analyze(self, path: str) -> dict[str, Any]:
        # path will be set via the two positional args; we override in CLI.
        return {"engine": "compare", "findings": {}, "metadata": {}}

    @staticmethod
    def compare(findings_a: dict, findings_b: dict, label_a: str = "Project A", label_b: str = "Project B") -> dict[str, Any]:
        """Compare two engine results and return differences.

        Args:
            findings_a: Results dict from first project.
            findings_b: Results dict from second project.
            label_a: Label for first project.
            label_b: Label for second project.

        Returns:
            Dict with differences and common findings.
        """
        differences: list[str] = []
        common: list[str] = []

        all_keys = set(list(findings_a.get("findings", {}).keys()) + list(findings_b.get("findings", {}).keys()))
        for key in all_keys:
            val_a = findings_a.get("findings", {}).get(key)
            val_b = findings_b.get("findings", {}).get(key)

            if val_a == val_b:
                common.append(f"{key} (same in both: {val_a})")
            else:
                differences.append(f"{key}:\n  {label_a}: {val_a}\n  {label_b}: {val_b}")

        return {
            "engine": "compare",
            "findings": {
                "differences": differences,
                "common": common,
                "diff_count": len(differences),
                "common_count": len(common),
            },
            "metadata": {"label_a": label_a, "label_b": label_b},
        }
