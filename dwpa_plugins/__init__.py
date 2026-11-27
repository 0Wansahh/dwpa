from dwpa_core.engine_base import BaseEngine

__all__ = []


def register(name: str, engine_cls):
    """Register an engine class under *name*."""
    globals()[name] = engine_cls
    __all__.append(name)


# Import all engine modules so they are available from the package.
# Add new engine files here (one file per engine) and they will be
# automatically re-exported via the import loop below.