"""HTTP on the standard library: redirects, proxies, a timeout, a progress
callback. urllib honours HTTP_PROXY, HTTPS_PROXY and NO_PROXY on its own, which
is what most CI runners behind a proxy rely on."""

import json
import urllib.error
import urllib.request

USER_AGENT = "ast-metrics/ast-metrics (pip bridge)"
TIMEOUT = 120
CHUNK = 256 * 1024


class DownloadError(Exception):
    pass


def open_url(url):
    """Returns the response of a successful GET, redirects already followed."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
    try:
        return urllib.request.urlopen(request, timeout=TIMEOUT)
    except urllib.error.HTTPError as error:
        raise DownloadError(
            "{} responded with HTTP {}.\n"
            "Check that this version exists, or pin another one with AST_METRICS_VERSION.".format(url, error.code)
        )
    except (urllib.error.URLError, OSError) as error:
        raise DownloadError(
            "Could not download from {}: {}.\n"
            "Check your network access and any proxy settings (HTTP_PROXY and HTTPS_PROXY are honoured).\n"
            "On an air-gapped machine, install the binary yourself and set "
            "AST_METRICS_BINARY=/path/to/ast-metrics.".format(url, getattr(error, "reason", error))
        )


def stream_to(response, stream, on_progress=None):
    """Streams the response into `stream`, reporting progress in steps of five
    percent when the server announces a length. Returns the bytes written."""
    total = 0
    try:
        total = int(response.headers.get("Content-Length") or 0)
    except ValueError:
        total = 0
    written = 0
    reported = -1
    while True:
        chunk = response.read(CHUNK)
        if not chunk:
            break
        stream.write(chunk)
        written += len(chunk)
        if on_progress and total > 0:
            percentage = written * 100 // total
            if percentage >= reported + 5:
                reported = percentage - (percentage % 5)
                on_progress(reported)
    return written


def read_json(url):
    with open_url(url) as response:
        return json.loads(response.read().decode("utf-8"))


def copy_to_file(response, path, on_progress=None):
    with open(path, "wb") as stream:
        return stream_to(response, stream, on_progress)


