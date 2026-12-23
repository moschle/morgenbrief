from __future__ import annotations

import time
import urllib.error
import urllib.request

LIMIT = 20_000_000


def fetch(url: str, timeout: int = 20) -> bytes:
    """Load an http(s) address; one more try if the network or the server stumbles."""
    if url.startswith("webcal://"):
        url = "https://" + url[len("webcal://"):]
    if not url.startswith(("http://", "https://")):
        raise ValueError("only http and https addresses are allowed")
    request = urllib.request.Request(url, headers={"User-Agent": "morgenbrief/1.0"})
    for attempt in (1, 2):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as r:
                data = r.read(LIMIT + 1)
            if len(data) > LIMIT:
                raise ValueError("answer too large")
            return data
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if attempt == 2 or (isinstance(e, urllib.error.HTTPError) and e.code < 500):
                raise
            time.sleep(2)
    raise AssertionError
