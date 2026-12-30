"""Polite HTTP client: one session per thread, pauses, retries on network errors and 5xx."""

import logging
import threading
import time

import requests

from . import config

log = logging.getLogger(__name__)
_local = threading.local()


def _session() -> requests.Session:
    if not hasattr(_local, "session"):
        _local.session = requests.Session()
        _local.session.headers["User-Agent"] = config.USER_AGENT
        _local.last = 0.0
    return _local.session


def head(url: str) -> requests.Response:
    time.sleep(config.HTTP_DELAY)
    return _session().head(url, timeout=config.HTTP_TIMEOUT, allow_redirects=True)


def get(url: str, **kwargs) -> requests.Response:
    """GET with retries. A 4xx answer is returned to the caller: a dead link is a fact to record, not an error."""
    session = _session()
    last_error: Exception | None = None
    for attempt in range(1, config.HTTP_RETRIES + 1):
        wait = config.HTTP_DELAY - (time.monotonic() - _local.last)
        if wait > 0:
            time.sleep(wait)
        try:
            response = session.get(url, timeout=config.HTTP_TIMEOUT, **kwargs)
            _local.last = time.monotonic()
            if response.status_code >= 500 or response.status_code == 429:
                raise requests.HTTPError(f"HTTP {response.status_code}", response=response)
            return response
        except requests.RequestException as error:
            last_error = error
            _local.last = time.monotonic()
            if attempt < config.HTTP_RETRIES:
                log.warning("%s: %s, retry %d", url, error, attempt)
                time.sleep(2**attempt)
    raise RuntimeError(f"cannot load {url}: {last_error}")
