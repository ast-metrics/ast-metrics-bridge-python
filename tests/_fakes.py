"""Fakes shared by the test suite, so no test ever touches the network.

Not a test_*.py file on purpose: unittest discover only collects modules
matching its pattern, so this helper is inert to the runner and only ever
imported explicitly.
"""


class FakeResponse:
    """Minimal stand-in for what urllib.request.urlopen() returns: a context
    manager exposing `.headers` (dict-like, with `.get`) and `.read(n)`.

    `chunks` is the exact sequence of byte strings successive `.read(n)`
    calls hand back, regardless of `n` -- that is what lets tests pick the
    chunk boundaries instead of the real CHUNK size (256 KiB) picking them.
    """

    def __init__(self, chunks, headers=None):
        self._chunks = list(chunks)
        self.headers = headers or {}

    def read(self, n=-1):
        if self._chunks:
            return self._chunks.pop(0)
        return b""

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False
