import io
import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from ast_metrics.binary import BinaryError
from ast_metrics.cli import main


class ResolveFailureTests(unittest.TestCase):
    def test_binary_error_is_written_to_stderr_and_returns_1(self):
        with patch("ast_metrics.cli.BinaryProvider") as provider_cls:
            provider_cls.return_value.resolve.side_effect = BinaryError("boom")
            stderr = io.StringIO()

            with patch("sys.stderr", stderr):
                code = main(["--version"])

        self.assertEqual(code, 1)
        self.assertIn("boom", stderr.getvalue())


class SuccessTests(unittest.TestCase):
    def test_returns_the_exit_code_of_run(self):
        with patch("ast_metrics.cli.BinaryProvider") as provider_cls, patch(
            "ast_metrics.cli.run", return_value=42
        ) as run_mock:
            provider_cls.return_value.resolve.return_value = "/path/to/ast-metrics"

            code = main(["--version"])

        self.assertEqual(code, 42)
        run_mock.assert_called_once_with("/path/to/ast-metrics", ["--version"])

    def test_argv_is_passed_through_untouched(self):
        with patch("ast_metrics.cli.BinaryProvider") as provider_cls, patch(
            "ast_metrics.cli.run", return_value=0
        ) as run_mock:
            provider_cls.return_value.resolve.return_value = "/bin/true"

            main(["a", "--flag", "b c"])

        run_mock.assert_called_once_with("/bin/true", ["a", "--flag", "b c"])

    def test_defaults_to_sys_argv_when_argv_is_not_given(self):
        with patch("ast_metrics.cli.BinaryProvider") as provider_cls, patch(
            "ast_metrics.cli.run", return_value=0
        ) as run_mock, patch("sys.argv", ["ast-metrics", "--help"]):
            provider_cls.return_value.resolve.return_value = "/bin/true"

            code = main()

        self.assertEqual(code, 0)
        run_mock.assert_called_once_with("/bin/true", ["--help"])


if __name__ == "__main__":
    unittest.main()
