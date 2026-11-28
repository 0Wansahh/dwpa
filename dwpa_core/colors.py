"""ANSI color helpers for DWPA CLI output.

All color methods return the original string unchanged when the scheme
is disabled (i.e. ``ColorScheme(enabled=False)``), so the codebase stays
safe when the user has not opted in to colored output.
"""

_RESET = "\033[0m"
_BOLD = "\033[1m"
_DIM = "\033[2m"
_RED = "\033[31m"
_GREEN = "\033[32m"
_YELLOW = "\033[33m"
_BLUE = "\033[34m"
_MAGENTA = "\033[35m"
_CYAN = "\033[36m"


class ColorScheme:
    """Applies ANSI colors to text; no-op when disabled."""

    def __init__(self, enabled: bool = False):
        self.enabled = enabled

    def _wrap(self, text: str, code: str) -> str:
        if not self.enabled or not code:
            return text
        return f"{code}{text}{_RESET}"

    def bold(self, text: str) -> str:
        return self._wrap(text, _BOLD)

    def dim(self, text: str) -> str:
        return self._wrap(text, _DIM)

    def red(self, text: str) -> str:
        return self._wrap(text, _RED)

    def green(self, text: str) -> str:
        return self._wrap(text, _GREEN)

    def yellow(self, text: str) -> str:
        return self._wrap(text, _YELLOW)

    def blue(self, text: str) -> str:
        return self._wrap(text, _BLUE)

    def magenta(self, text: str) -> str:
        return self._wrap(text, _MAGENTA)

    def cyan(self, text: str) -> str:
        return self._wrap(text, _CYAN)
