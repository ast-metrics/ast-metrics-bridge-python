"""Resolving, downloading and caching the analyzer binary."""

import os
import sys
import tempfile

from .download import DownloadError, copy_to_file, open_url, read_json
from .platforms import Platform
from .version import PINNED_VERSION

REPOSITORY = "ast-metrics/ast-metrics"

# A truncated download, an HTML error page or a Git LFS pointer are all far
# below this. The real binary weighs tens of megabytes.
MINIMUM_SIZE = 1048576


class BinaryError(Exception):
    pass


class BinaryProvider:
    def __init__(self, platform=None, env=None, output=None):
        self.platform = platform or Platform.current()
        self.env = os.environ if env is None else env
        self.output = sys.stderr if output is None else output

    def resolve(self):
        """Absolute path to a runnable analyzer, downloading it once if needed."""
        provided = self.env.get("AST_METRICS_BINARY")
        if provided:
            return self.validate_provided_binary(provided)

        version = self.version()
        destination = self.cached_path(version)
        if self.is_runnable(destination):
            return destination

        self.download(self.download_url(version), destination, version)
        return destination

    def validate_provided_binary(self, provided):
        if not os.path.exists(provided):
            raise BinaryError('AST_METRICS_BINARY points to "{}", which does not exist.'.format(provided))
        if not self.is_runnable(provided):
            raise BinaryError(
                'AST_METRICS_BINARY points to "{}", which is not executable.\n'
                "Try: chmod +x {}".format(provided, provided)
            )
        return provided

    def is_runnable(self, candidate):
        if not os.path.isfile(candidate):
            return False
        if self.platform.is_windows():
            return True
        return os.access(candidate, os.X_OK)

    def version(self):
        requested = self.env.get("AST_METRICS_VERSION")
        if not requested:
            return PINNED_VERSION
        if requested == "latest":
            return self.resolve_latest_version()
        return requested

    def resolve_latest_version(self):
        url = "https://api.github.com/repos/{}/releases/latest".format(REPOSITORY)
        try:
            release = read_json(url)
        except (DownloadError, ValueError) as error:
            raise BinaryError(
                "Could not read the latest AST Metrics release from {}.\n"
                "Pin a version instead, with AST_METRICS_VERSION={}.\n{}".format(url, PINNED_VERSION, error)
            )
        tag = release.get("tag_name") if isinstance(release, dict) else None
        if not tag:
            raise BinaryError(
                "The GitHub API did not return a release tag for {}.\n"
                "Pin a version instead, with AST_METRICS_VERSION={}.".format(REPOSITORY, PINNED_VERSION)
            )
        return tag

    def download_url(self, version):
        return "https://github.com/{}/releases/download/{}/{}".format(
            REPOSITORY, version, self.platform.asset_name()
        )

    def cached_path(self, version):
        directory = os.path.join(self.cache_directory(), version)
        os.makedirs(directory, mode=0o700, exist_ok=True)
        return os.path.join(directory, self.platform.asset_name())

    def cache_directory(self):
        if self.env.get("AST_METRICS_CACHE_DIR"):
            return self.env["AST_METRICS_CACHE_DIR"]
        if self.env.get("XDG_CACHE_HOME"):
            return os.path.join(self.env["XDG_CACHE_HOME"], "ast-metrics")
        if self.env.get("HOME"):
            return os.path.join(self.env["HOME"], ".cache", "ast-metrics")
        if self.env.get("LOCALAPPDATA"):
            return os.path.join(self.env["LOCALAPPDATA"], "ast-metrics")
        return os.path.join(tempfile.gettempdir(), "ast-metrics-" + self.user_identifier())

    def user_identifier(self):
        if hasattr(os, "getuid"):
            return str(os.getuid())
        user = self.env.get("USER") or self.env.get("USERNAME")
        if not user:
            return "shared"
        return "".join(c if c.isalnum() or c in "_.-" else "_" for c in user)

    def download(self, url, destination, version):
        """Written to a temporary file next to the destination, then renamed:
        two parallel runs (a matrix build sharing a cache, say) never see a
        half written binary."""
        self.write(
            "Downloading AST Metrics {} for {} {}...".format(version, self.platform.os, self.platform.architecture)
        )
        temporary = "{}.download.{}".format(destination, os.getpid())
        try:
            with open_url(url) as response:
                written = copy_to_file(response, temporary, lambda p: self.write("  {}%".format(p)))
        except DownloadError:
            self.discard(temporary)
            raise
        except OSError as error:
            self.discard(temporary)
            raise BinaryError('Could not write the downloaded binary to "{}": {}'.format(temporary, error))

        if written < MINIMUM_SIZE:
            self.discard(temporary)
            raise BinaryError(
                "The download from {} returned {} bytes, which is not a valid binary.\n"
                "Check that this version exists, or pin another one with AST_METRICS_VERSION.".format(url, written)
            )

        try:
            if not self.platform.is_windows():
                os.chmod(temporary, 0o755)
            os.replace(temporary, destination)
        except OSError as error:
            self.discard(temporary)
            raise BinaryError('Could not install the downloaded binary as "{}": {}'.format(destination, error))

        self.write("Done ({} MB).".format(round(written / 1048576)))

    @staticmethod
    def discard(temporary):
        try:
            os.unlink(temporary)
        except OSError:
            pass

    def write(self, message):
        if self.output:
            self.output.write(message + "\n")
            self.output.flush()
