import io
import os
import sys
import unittest
import urllib.error
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from ast_metrics.download import DownloadError, open_url, stream_to

from _fakes import FakeResponse


class StreamToTests(unittest.TestCase):
    def test_writes_everything_and_returns_the_byte_count(self):
        response = FakeResponse([b"abc", b"def", b"gh"], headers={"Content-Length": "8"})
        buffer = io.BytesIO()

        written = stream_to(response, buffer)

        self.assertEqual(written, 8)
        self.assertEqual(buffer.getvalue(), b"abcdefgh")

    def test_reports_every_five_percent_step_when_chunks_line_up(self):
        # 20 chunks of one byte each: every chunk lands on an exact 5% step.
        response = FakeResponse([b"x"] * 20, headers={"Content-Length": "20"})
        reported = []

        stream_to(response, io.BytesIO(), on_progress=reported.append)

        self.assertEqual(reported, list(range(5, 101, 5)))

    def test_reports_only_the_steps_actually_crossed(self):
        # 30, 70, 120, 950, 1000 bytes written so far -> 3%, 7%, 12%, 95%, 100%.
        chunks = [b"x" * 30, b"x" * 40, b"x" * 50, b"x" * 830, b"x" * 50]
        response = FakeResponse(chunks, headers={"Content-Length": "1000"})
        reported = []

        stream_to(response, io.BytesIO(), on_progress=reported.append)

        self.assertEqual(reported, [5, 10, 95, 100])

    def test_never_reports_zero(self):
        # reported starts at -1, so the first call needs percentage >= 4:
        # 0% itself is never announced.
        response = FakeResponse([b"x"], headers={"Content-Length": "1000000"})
        reported = []

        stream_to(response, io.BytesIO(), on_progress=reported.append)

        self.assertEqual(reported, [])

    def test_does_not_report_without_a_content_length(self):
        response = FakeResponse([b"x" * 10, b"y" * 10], headers={})
        reported = []

        stream_to(response, io.BytesIO(), on_progress=reported.append)

        self.assertEqual(reported, [])

    def test_does_not_report_when_no_callback_is_given(self):
        response = FakeResponse([b"x" * 10], headers={"Content-Length": "10"})

        # must not raise for lack of an on_progress callback
        written = stream_to(response, io.BytesIO())

        self.assertEqual(written, 10)


class OpenUrlTests(unittest.TestCase):
    def test_http_error_becomes_a_download_error_naming_the_version_variable(self):
        error = urllib.error.HTTPError("http://example.invalid/asset", 404, "Not Found", None, None)

        with patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(DownloadError) as ctx:
                open_url("http://example.invalid/asset")

        message = str(ctx.exception)
        self.assertIn("404", message)
        self.assertIn("AST_METRICS_VERSION", message)

    def test_url_error_becomes_a_download_error_naming_the_proxy_variable(self):
        error = urllib.error.URLError("Name or service not known")

        with patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(DownloadError) as ctx:
                open_url("http://example.invalid/asset")

        message = str(ctx.exception)
        self.assertIn("HTTP_PROXY", message)


if __name__ == "__main__":
    unittest.main()
