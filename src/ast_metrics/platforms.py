"""Mapping of the running platform to the release assets of the analyzer.

Named `platforms`, not `platform`: the standard library owns that name and a
sibling module would shadow it inside this package.
"""

import platform as _platform
import sys

# Names used by the release assets of ast-metrics/ast-metrics:
# ast-metrics_Linux_x86_64, ast-metrics_Darwin_arm64, ast-metrics_Windows_x86_64.exe
OPERATING_SYSTEMS = {
    "linux": "Linux",
    "darwin": "Darwin",
    "win32": "Windows",
    "cygwin": "Windows",
    "msys": "Windows",
}

ARCHITECTURES = {
    "x86_64": "x86_64",
    "amd64": "x86_64",
    "arm64": "arm64",
    "aarch64": "arm64",
}

PUBLISHED = {
    "Linux": ["x86_64", "arm64"],
    "Darwin": ["x86_64", "arm64"],
    "Windows": ["x86_64"],
}


class Platform:
    def __init__(self, system, machine):
        self.os = OPERATING_SYSTEMS.get(system, system)
        self.architecture = ARCHITECTURES.get(machine.lower(), machine)

    @classmethod
    def current(cls):
        return cls(sys.platform, _platform.machine())

    def is_windows(self):
        return self.os == "Windows"

    def is_supported(self):
        return self.architecture in PUBLISHED.get(self.os, [])

    def asset_name(self):
        """Name of the release asset for this platform, which is also the name
        the binary keeps in the cache."""
        if not self.is_supported():
            raise UnsupportedPlatform(self.unsupported_message())
        suffix = ".exe" if self.is_windows() else ""
        return "ast-metrics_{}_{}{}".format(self.os, self.architecture, suffix)

    def unsupported_message(self):
        supported = "; ".join(
            "{} ({})".format(os_name, ", ".join(architectures))
            for os_name, architectures in PUBLISHED.items()
        )
        return (
            "No AST Metrics binary is published for {} / {}.\n"
            "Supported platforms: {}.\n"
            "If you build the binary yourself, point the bridge at it with "
            "AST_METRICS_BINARY=/path/to/ast-metrics."
        ).format(self.os, self.architecture, supported)


class UnsupportedPlatform(Exception):
    pass
