"""Base engine for DWPA analyzers.

This module defines the BaseEngine abstract base class that all
project analyzers must subclass. Each engine focuses on a single
concern (language detection, structure, metrics, issues, dependencies)
and returns a structured dict.

Also provides a `register` decorator for engine classes.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any


# Global registry of engine classes
_engine_registry: dict[str, type] = {}


def register(name: str | None = None):
    """Decorator to register an engine class in the global registry.

    Usage::
        @register("myengine")
        class MyEngine(BaseEngine):
            ...

        @register()  # uses cls.__name__ as key
        class MyEngine(BaseEngine):
            ...
    """
    def decorator(cls):
        key = name if name else cls.__name__
        _engine_registry[key] = cls
        return cls
    return decorator


def get_registered(name: str) -> type | None:
    """Return an engine class by its registered name."""
    return _engine_registry.get(name)


class BaseEngine(ABC):
    """Abstract base class for DWPA engines.

    Subclasses must implement `analyze(path) -> dict` returning
    {engine, version, findings, metadata}.
    """

    @abstractmethod
    def analyze(self, path: str) -> Dict[str, Any]:
        """Analyze the given project path and return findings.

        Args:
            path: Absolute or relative path to the project root.

        Returns:
            A dict with keys: engine (str), version (str),
            findings (dict), metadata (dict).
        """
        ...  # pragma: no cover

    def version(self) -> str:
        """Return the engine schema version."""
        return "1.0.0"