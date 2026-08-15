"""`python -m ast_metrics` behaves exactly like the `ast-metrics` command."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
