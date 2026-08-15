"""AST Metrics for Python: installs the analyzer through pip and runs it.

The analyzer itself is a single Go binary, released by ast-metrics/ast-metrics.
This package downloads it once, keeps it in a cache, and passes the command line
through untouched.
"""

from .version import PINNED_VERSION

__all__ = ["PINNED_VERSION"]
__version__ = PINNED_VERSION.lstrip("v")
