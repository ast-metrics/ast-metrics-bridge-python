import os
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from ast_metrics.binary import MINIMUM_SIZE, BinaryError, BinaryProvider
from ast_metrics.platforms import Platform
from ast_metrics.version import PINNED_VERSION

from _fakes import FakeResponse

LINUX = Platform("linux", "x86_64")
RUNNING_AS_ROOT = hasattr(os, "getuid") and os.getuid() == 0


def provider(env, platform=None):
    return BinaryProvider(platform=platform or LINUX, env=env, output=None)


class CacheDirectoryTests(unittest.TestCase):
    def test_prefers_ast_metrics_cache_dir(self):
        env = {"AST_METRICS_CACHE_DIR": "/explicit", "XDG_CACHE_HOME": "/xdg", "HOME": "/home/user"}
        self.assertEqual(provider(env).cache_directory(), "/explicit")

    def test_then_falls_back_to_xdg_cache_home(self):
        env = {"XDG_CACHE_HOME": "/xdg", "HOME": "/home/user", "LOCALAPPDATA": "/local"}
        self.assertEqual(provider(env).cache_directory(), os.path.join("/xdg", "ast-metrics"))

    def test_then_falls_back_to_home_dot_cache(self):
        env = {"HOME": "/home/user", "LOCALAPPDATA": "/local"}
        self.assertEqual(provider(env).cache_directory(), os.path.join("/home/user", ".cache", "ast-metrics"))

    def test_then_falls_back_to_localappdata(self):
        env = {"LOCALAPPDATA": "/local"}
        self.assertEqual(provider(env).cache_directory(), os.path.join("/local", "ast-metrics"))

    def test_finally_falls_back_to_a_tmp_directory(self):
        directory = provider({}).cache_directory()
        self.assertTrue(directory.startswith(tempfile.gettempdir()))
        self.assertIn("ast-metrics", directory)


class VersionTests(unittest.TestCase):
    def test_defaults_to_the_pinned_version(self):
        self.assertEqual(provider({}).version(), PINNED_VERSION)

    def test_an_explicit_version_wins(self):
        self.assertEqual(provider({"AST_METRICS_VERSION": "v9.9.9"}).version(), "v9.9.9")

    def test_latest_is_resolved_through_read_json(self):
        with patch("ast_metrics.binary.read_json", return_value={"tag_name": "v1.2.3"}) as mocked:
            self.assertEqual(provider({"AST_METRICS_VERSION": "latest"}).version(), "v1.2.3")
        mocked.assert_called_once()

    def test_latest_without_a_tag_name_raises_a_clean_error(self):
        with patch("ast_metrics.binary.read_json", return_value={}):
            with self.assertRaises(BinaryError) as ctx:
                provider({"AST_METRICS_VERSION": "latest"}).version()
        self.assertIn("AST_METRICS_VERSION", str(ctx.exception))
        self.assertIn(PINNED_VERSION, str(ctx.exception))


class DownloadUrlTests(unittest.TestCase):
    def test_matches_the_release_asset_for_the_platform(self):
        self.assertEqual(
            provider({}).download_url(PINNED_VERSION),
            "https://github.com/ast-metrics/ast-metrics/releases/download/{}/ast-metrics_Linux_x86_64".format(
                PINNED_VERSION
            ),
        )


class ProvidedBinaryTests(unittest.TestCase):
    def test_missing_binary_raises(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = os.path.join(directory, "nope")
            with self.assertRaises(BinaryError) as ctx:
                provider({"AST_METRICS_BINARY": missing}).resolve()
            self.assertIn("does not exist", str(ctx.exception))

    @unittest.skipIf(os.name == "nt", "permission bits are not meaningful on Windows")
    @unittest.skipIf(RUNNING_AS_ROOT, "root can execute a file with no execute bit set")
    def test_non_executable_binary_raises(self):
        with tempfile.TemporaryDirectory() as directory:
            binary = os.path.join(directory, "ast-metrics")
            with open(binary, "w") as stream:
                stream.write("not executable")
            os.chmod(binary, 0o644)

            with self.assertRaises(BinaryError) as ctx:
                provider({"AST_METRICS_BINARY": binary}).resolve()
            self.assertIn("chmod +x", str(ctx.exception))

    def test_executable_binary_is_returned_as_is(self):
        with tempfile.TemporaryDirectory() as directory:
            binary = os.path.join(directory, "ast-metrics")
            with open(binary, "w") as stream:
                stream.write("#!/bin/sh\n")
            os.chmod(binary, 0o755)

            self.assertEqual(provider({"AST_METRICS_BINARY": binary}).resolve(), binary)


class DownloadTests(unittest.TestCase):
    def test_installs_a_downloaded_binary_executable_and_without_leftovers(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = os.path.join(directory, "ast-metrics_Linux_x86_64")
            body = b"x" * (MINIMUM_SIZE + 1)
            response = FakeResponse([body], headers={"Content-Length": str(len(body))})

            with patch("ast_metrics.binary.open_url", return_value=response):
                provider({}).download("http://example.invalid/asset", destination, "v0.0.0-test")

            self.assertTrue(os.path.exists(destination))
            self.assertEqual(os.listdir(directory), [os.path.basename(destination)], "no .download.* leftover")
            if os.name != "nt":
                self.assertEqual(stat.S_IMODE(os.stat(destination).st_mode), 0o755)

    def test_refuses_a_response_smaller_than_the_minimum_size(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = os.path.join(directory, "ast-metrics_Linux_x86_64")
            body = b"404: Not Found"
            response = FakeResponse([body], headers={"Content-Length": str(len(body))})

            with patch("ast_metrics.binary.open_url", return_value=response):
                with self.assertRaises(BinaryError) as ctx:
                    provider({}).download("http://example.invalid/asset", destination, "v0.0.0-test")

            self.assertIn("not a valid binary", str(ctx.exception))
            self.assertFalse(os.path.exists(destination))
            self.assertEqual(os.listdir(directory), [], "nothing is left in the cache")

    def test_resolve_does_not_redownload_an_already_cached_binary(self):
        with tempfile.TemporaryDirectory() as directory:
            env = {"AST_METRICS_CACHE_DIR": directory}
            cached_path = provider(env).cached_path(PINNED_VERSION)
            with open(cached_path, "w") as stream:
                stream.write("#!/bin/sh\n")
            os.chmod(cached_path, 0o755)

            def boom(url):
                raise AssertionError("open_url must not be called when the binary is already cached")

            with patch("ast_metrics.binary.open_url", side_effect=boom):
                resolved = provider(env).resolve()

            self.assertEqual(resolved, cached_path)


if __name__ == "__main__":
    unittest.main()
