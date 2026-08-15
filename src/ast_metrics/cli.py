"""The `ast-metrics` command installed by pip.

Every argument is passed through untouched: this package is a way to install
the analyzer, not a wrapper around its command line. `ast-metrics --help`
documents everything.
"""

import sys

from .binary import BinaryError, BinaryProvider
from .download import DownloadError
from .platforms import UnsupportedPlatform
from .runner import StartupError, run


def main(argv=None):
    args = sys.argv[1:] if argv is None else list(argv)
    try:
        binary = BinaryProvider().resolve()
        return run(binary, args)
    except (BinaryError, DownloadError, UnsupportedPlatform, StartupError) as error:
        sys.stderr.write(str(error) + "\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
