import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from ast_metrics.platforms import Platform, UnsupportedPlatform


class AssetNameTests(unittest.TestCase):
    def test_linux_x86_64(self):
        self.assertEqual(Platform("linux", "x86_64").asset_name(), "ast-metrics_Linux_x86_64")

    def test_darwin_arm64(self):
        self.assertEqual(Platform("darwin", "arm64").asset_name(), "ast-metrics_Darwin_arm64")

    def test_windows_amd64_maps_to_x86_64_with_exe_suffix(self):
        self.assertEqual(Platform("win32", "AMD64").asset_name(), "ast-metrics_Windows_x86_64.exe")

    def test_aarch64_maps_to_arm64(self):
        self.assertEqual(Platform("linux", "aarch64").asset_name(), "ast-metrics_Linux_arm64")

    def test_cygwin_and_msys_are_treated_as_windows(self):
        self.assertTrue(Platform("cygwin", "x86_64").is_windows())
        self.assertTrue(Platform("msys", "x86_64").is_windows())
        self.assertEqual(Platform("cygwin", "x86_64").asset_name(), "ast-metrics_Windows_x86_64.exe")


class UnsupportedPlatformTests(unittest.TestCase):
    def test_windows_arm64_is_not_published(self):
        self.assertFalse(Platform("win32", "arm64").is_supported())

    def test_asset_name_raises_and_names_the_workaround(self):
        platform = Platform("win32", "arm64")
        with self.assertRaises(UnsupportedPlatform) as ctx:
            platform.asset_name()
        message = str(ctx.exception)
        self.assertIn("Windows", message)
        self.assertIn("arm64", message)
        self.assertIn("AST_METRICS_BINARY", message)

    def test_unknown_platform_is_reported_as_given_rather_than_guessed(self):
        platform = Platform("aix", "ppc64")
        self.assertEqual(platform.os, "aix")
        self.assertEqual(platform.architecture, "ppc64")
        self.assertFalse(platform.is_supported())


class CurrentPlatformTests(unittest.TestCase):
    def test_current_does_not_raise(self):
        platform = Platform.current()
        self.assertIsInstance(platform, Platform)


if __name__ == "__main__":
    unittest.main()
